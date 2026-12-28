"""Planung des Schuljahreswechsels über die Weboberfläche (#366). Nachbau nach der Aufzeichnung vom 28.12.2026
(ERKUNDUNG.md), ohne Netzwerk, alle Personen und GUIDs erfunden."""
from __future__ import annotations

import json
import re
import time
import uuid

import httpx
import pytest
from fastapi.testclient import TestClient

from cmi_api import app as A
from cmi_api import web
from cmi_api.client import CMIClient, CMIConfig

API = "https://proxy.cmicloud.ch/schule/webapiprivate/api"


def _g() -> str:
    return uuid.uuid4().hex  # die Oberfläche liefert GUIDs ohne Bindestriche


def _tag(text: str) -> dict:
    return {"precision": "Day", "text": text, "value": f"{text[6:]}-{text[3:5]}-{text[:2]}T00:00:00"}


class FakeWeb:
    def __init__(self) -> None:
        self.o: dict[str, dict] = {}
        self.aktionen: list[dict] = []
        self.ablehnen = False
        self.verschlucken = False
        self.sj, self.sj_alt = _g(), _g()
        self.lb = self.neu("schullaufbahn", vonBis={"start": _tag("01.08.2026"), "end": _tag("31.07.2027")}, schuljahr=[self.sj_alt])
        self.dossier = self.neu("Lernendendossier", titel="_TEST_Schueler", schluesselFremdsystem="E1",
                                schullaufbahneintraege=[self.lb], schuljahreswechsel=[])
        self.sammel = self.neu("Sammelklassendossier", titel="TEST_Sammelklasse 2027/28")
        self.sammel2 = self.neu("Sammelklassendossier", titel="TEST_Sammelklasse_B 2027/28")
        self.klasse = self.neu("Schulklassendossier", titel="TEST_A2a", displayName="TEST_A2a 2027/28", schuljahr=[self.sj])
        self.klasse_alt = self.neu("Schulklassendossier", titel="TEST_A1b", displayName="TEST_A1b 2026/27",
                                   schuljahr=[self.sj_alt])
        for k in (self.klasse, self.klasse_alt):
            self.neu("Teilklasse", titel="2. SST", schulklassendossier=[k])

    def neu(self, typ: str, **felder) -> str:
        g = _g()
        self.o[g] = {"guid": g, "typeKey": typ[0].lower() + typ[1:], "objVersion": 0, **felder}
        return g

    def wechsel(self) -> list[dict]:
        return [self.o[g] for g in self.o[self.dossier]["schuljahreswechsel"]]

    def _aktion(self, b: dict) -> dict:
        self.aktionen.append(b)
        z, i = b.get("state") or {}, b.get("stepIndex")
        umteilung = b["actionId"] == web.UMTEILUNG[0]
        schritte = (["klasseneinteilungsoptionWizardOptionChoice", "schuljahr umteilungPer",
                     "planungSammelklassendossier", "klassenumteilungSummaryTakeNotice"] if umteilung else ["schulklassendossier"])
        nr = 0 if i is None else i + 1
        if self.ablehnen and nr == len(schritte):
            nr -= 1  # Ablehnung: HTTP 200, gleicher Schritt
        if nr < len(schritte):
            return {"wizard": {"state": z, "steps": [{"definitions": {n: {} for n in f.split()}, "executeButtonCaption": "Weiter"}
                                                     for f in schritte[:nr + 1]]}}
        if not self.verschlucken:
            if umteilung:
                assert b["actionArguments"] == self.lb and z["klassenumteilungSummaryTakeNotice"] is True
                w = self.neu("schuljahreswechselLernender", vonBis={"start": _tag(z["umteilungPer"]), "end": _tag(z["umteilungPer"])},
                             grund={"text": "Umteilung"}, status={"text": "In Bearbeitung"},
                             berechnetesSchulklassendossier=z["planungSammelklassendossier"],
                             definitivesSchulklassendossier=[], schuljahr=[self.sj_alt])
                self.o[self.dossier]["schuljahreswechsel"].append(w)
            else:
                self.o[b["actionArguments"]]["definitivesSchulklassendossier"] = z["schulklassendossier"]
        return {"progressInfoToken": _g()}

    def __call__(self, r: httpx.Request) -> httpx.Response:
        name = r.url.path.rsplit("/", 1)[-1]
        b = json.loads(r.content) if r.content else {}
        if name == "GetProgressInfo":
            return httpx.Response(200, json={"state": "Complete"})  # ohne GUID
        if name == "ExecuteAction":
            return httpx.Response(200, json=self._aktion(b))
        if name == "GetEntities":
            return httpx.Response(200, json={"entities": [self.o[g] for g in b["entitiesToLoad"] if g in self.o]})
        assert name == "ExecuteFacetedSearch"
        typ = re.match(r"\((\w+) WHERE", b["tentaQl"]).group(1).lower()
        t = [o for o in self.o.values() if o["typeKey"].lower() == typ]
        return httpx.Response(200, json={"totalCount": len(t), "hits": [x["guid"] for x in t], "entities": t})


@pytest.fixture
def cmi(monkeypatch):
    f = FakeWeb()
    c = web.CMIWebClient(CMIConfig(base_url=API, mandant="schule", token="tok"), httpx.MockTransport(f))
    c.gueltig_bis(time.time() + 600)
    monkeypatch.setattr(A, "_client", c)
    monkeypatch.setattr(A, "API_KEY", "key")
    monkeypatch.setattr(A, "SCHREIBEN", True)
    monkeypatch.setattr(A, "E", A.Einstellungen(schueler_typ="Lernendendossier", klasse_typ="Schulklassendossier"))
    return f


def senden(cmi, probelauf=False, status=200, ab="2027-08-01", **p):
    r = TestClient(A.app, headers={"X-API-Key": "key"}).post(
        "/api/v1/classes/plan" + ("?probelauf=true" if probelauf else ""),
        json={"schuljahr": cmi.sj, "ab": ab, "planungen": [
            {"fremdkey": "E1", "sammelklasse": "TEST_Sammelklasse 2027/28", **p}]})
    assert r.status_code == status, r.text
    return r.json()


def test_probelauf_zeigt_plan_und_aendert_nichts(cmi) -> None:
    p = senden(cmi, probelauf=True, planklasse="TEST_A2a 2027/28")["planungen"][0]
    assert p["aktion"] == "eintragen_und_zuplanen" and p["fremdkey"] == "E1" and p["schuljahr"] == cmi.sj
    assert p["sammelklasse_titel"] == "TEST_Sammelklasse 2027/28" and p["planklasse_titel"] == "TEST_A2a 2027/28"
    assert cmi.aktionen == [] and cmi.wechsel() == []


def test_nur_eintragen_dann_zuplanen_dann_unveraendert(cmi) -> None:
    r = senden(cmi)
    assert r["vollstaendig"] and r["planungen"][0]["aktion"] == "eintragen"
    # Zustand des letzten Schritts wie aufgezeichnet
    assert cmi.aktionen[-1] == {
        "contextId": web.UMTEILUNG[1], "actionId": web.UMTEILUNG[0], "actionArguments": cmi.lb, "stepIndex": 3,
        "state": {"klasseneinteilungsoptionWizardOptionChoice": ["planungSchuljahreswechsel"], "schuljahr": [cmi.sj],
                  "umteilungPer": "01.08.2027", "planungSammelklassendossier": [cmi.sammel],
                  "klassenumteilungSummaryTakeNotice": True}}
    assert cmi.wechsel()[0]["definitivesSchulklassendossier"] == []
    r = senden(cmi, planklasse=cmi.klasse)
    assert r["vollstaendig"] and r["planungen"][0]["aktion"] == "zuplanen"
    assert len(cmi.wechsel()) == 1 and cmi.wechsel()[0]["definitivesSchulklassendossier"] == [cmi.klasse]
    vorher = len(cmi.aktionen)
    assert senden(cmi, planklasse="TEST_A2a 2027/28")["planungen"][0]["aktion"] == "unveraendert"
    assert senden(cmi)["planungen"][0]["aktion"] == "unveraendert" and len(cmi.aktionen) == vorher


def test_beides_in_einem_aufruf(cmi) -> None:
    r = senden(cmi, planklasse="TEST_A2a 2027/28")
    assert [s["schritt"] for s in r["planungen"][0]["schritte"]] == ["eintragen", "planklasse_zuweisen"]
    assert r["vollstaendig"] and cmi.wechsel()[0]["definitivesSchulklassendossier"] == [cmi.klasse]


def test_andere_planung_wird_nie_ueberschrieben(cmi) -> None:
    senden(cmi)
    vorher = len(cmi.aktionen)
    senden(cmi, status=409, sammelklasse=cmi.sammel2)
    assert len(cmi.aktionen) == vorher and len(cmi.wechsel()) == 1


@pytest.mark.parametrize("p", [{"fremdkey": "E404"}, {"sammelklasse": "gibt es nicht"}, {"planklasse": "TEST_A1b 2026/27"},
                               {"sammelklasse": "f" * 32}, {"ab": "2029-08-01"}])
def test_prueft_vor_dem_schreiben(cmi, p) -> None:
    senden(cmi, status=400, **p)
    assert cmi.aktionen == []


def test_klasse_statt_sammelklasse_wird_abgelehnt(cmi) -> None:
    senden(cmi, status=400, sammelklasse=cmi.klasse)
    assert cmi.aktionen == []


def test_ablehnung_und_fehlendes_ergebnis_sind_409(cmi) -> None:
    cmi.ablehnen = True
    assert senden(cmi, status=409)["vollstaendig"] is False and cmi.wechsel() == []
    cmi.ablehnen, cmi.verschlucken = False, True
    r = senden(cmi, status=409, planklasse="TEST_A2a 2027/28")
    assert [s["ok"] for s in r["planungen"][0]["schritte"]] == [False]  # keine Planklasse ohne Eintrag


def test_offizielle_api_501_und_schreibschutz_403(cmi, monkeypatch) -> None:
    monkeypatch.setattr(A, "SCHREIBEN", False)
    senden(cmi, status=403)
    monkeypatch.setattr(A, "_client", CMIClient(CMIConfig(base_url=API, mandant="schule", token="tok")))
    senden(cmi, status=501, probelauf=True)
