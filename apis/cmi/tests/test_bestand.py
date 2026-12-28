"""Gesammelt lesen: Klassen, SuS, Mitarbeitende. Nachbau nach der Aufzeichnung vom 28.12.2026, alle Angaben erfunden."""
from __future__ import annotations

import json
import re
import time
import uuid

import httpx
import pytest
from fastapi.testclient import TestClient

from cmi_api import app as A
from cmi_api import bestand, web
from cmi_api.client import CMIClient, CMIConfig

TAG = "2026-10-01"


def _tag(t: str | None) -> dict | None:
    return {"precision": "Day", "text": t, "value": f"{t}T00:00:00"} if t else None


def _zr(von: str | None, bis: str | None) -> dict:
    return {"start": _tag(von), "end": _tag(bis)}


class FakeWeb:
    def __init__(self) -> None:
        self.o: dict[str, dict] = {}
        self.geladen: list[list[str]] = []
        self.w, self.m = self.neu("geschlecht", displayName="weiblich"), self.neu("geschlecht", displayName="männlich")
        self.privat = self.neu("adressart", displayName="Privatadresse")
        self.lp = self.person("Personaldossier", "Beispiel", "Bea", self.w, anstellungen=[], bemerkung="intern")
        self.alt = self.person("Personaldossier", "Ehemals", "Emil", self.m, geschaeftsstatus={"value": 3, "text": "Abgeschlossen"})
        anst = self.neu("personalanstellung", personaldossier=[self.lp], displayName="Anstellung 80%")
        self.o[self.lp]["anstellungen"] = [anst]
        verantwortlich = self.neu("klassenzuteilungLehrperson", personalanstellung=[anst], hatKlassenverantwortung=True,
                                  zuteilungsfunktion={"value": 1, "text": "Klassenlehrperson"}, vonBis=_zr("2026-08-01", "2027-07-31"))
        frueher = self.neu("klassenzuteilungLehrperson", personalanstellung=[anst], hatKlassenverantwortung=False,
                           vonBis=_zr("2026-08-01", "2026-08-31"))
        self.lea = self.person("Lernendendossier", "Muster", "Lea", self.w)
        self.tim = self.person("Lernendendossier", "Muster", "Tim", self.m)
        self.weg = self.person("Lernendendossier", "Weg", "Willi", self.m)
        self.a = self.klasse("2a 2026/27", [(self.lea, "2027-07-31"), (self.tim, "2027-07-31"), (self.weg, "2026-08-31")],
                             computedBestand="2 (1m, 1w)", klassenzuteilungenLehrpersonen=[verantwortlich, frueher])
        self.x = self.klasse("Extern 2026/27", [], typ="ExternesSchulklassendossier", computedBestand="")
        self.vorjahr = self.klasse("1a 2025/26", [(self.lea, "2026-07-31")], computedBestand="1 (1w)")
        mutter = self.neu("kontakt", name="Muster", vorname="Mia", natel="079 000 00 00", sozialversNr="756.0", geburtsdatum=_zr("1980-01-01", "1980-01-01"),
                          adressen=[self.adresse("Testweg 1")], displayName="Muster Mia")
        lea = self.o[self.o[self.lea]["person"][0]]
        bez = self.neu("beziehung", beziehungsart=[self.neu("beziehungsart", displayName="Mutter")], mitSorgerecht=True,
                       personA=[lea["guid"]], personB=[mutter])
        self.o[self.lea]["bezugspersonen"] = [bez]
        lea |= {"beziehungenA": [bez], "sozialversNr": "756.1", "access": {"invisibleFields": ["geheim"]}, "geheim": "nie zeigen",
                "medizinischeInformationen": [self.neu("medizinischerinformationseintrag", beschreibung="Nussallergie")]}

    def neu(self, typ: str, **felder) -> str:
        g = uuid.uuid4().hex
        self.o[g] = {"guid": g, "typeKey": typ[0].lower() + typ[1:], "typeName": typ, "objVersion": 0, **felder}
        return g

    def adresse(self, strasse: str) -> str:
        return self.neu("adresse", strasse=strasse, pLZ="8180", ort="Bülach", adressart=[self.privat])

    def person(self, typ: str, name: str, vorname: str, geschlecht: str, **dossier) -> str:
        k = self.neu("kontakt", name=name, vorname=vorname, email=f"{vorname.lower()}@example.org", geschlecht=[geschlecht],
                     geburtsdatum=_zr("2012-03-04", "2012-03-04"), adressen=[self.adresse("Testweg 1")], displayName=f"{name} {vorname}")
        return self.neu(typ, **{"displayName": f"{name} {vorname}", "titel": f"{name} {vorname}", "person": [k], "ende": _zr(None, None),
                                "geschaeftsstatus": {"value": 1, "text": "In Bearbeitung"}, **dossier})

    def klasse(self, titel: str, sus: list[tuple[str, str]], typ: str = "Schulklassendossier", **felder) -> str:
        jahr = titel[-7:-3]
        z = [self.neu("klassenzuteilungLernende", schullaufbahn=[self.neu("schullaufbahn", lernendedossier=[d])],
                      vonBis=_zr(f"{jahr}-08-01", bis)) for d, bis in sus]
        return self.neu(typ, **{"displayName": titel, "titel": titel[:-8], "klassenzuteilungenLernende": z,
                                "standort": [self.neu("schulstandort", displayName="Testhaus")], "teilklassen": [],
                                "klassenzuteilungenLehrpersonen": [], **felder})

    def __call__(self, r: httpx.Request) -> httpx.Response:
        name, b = r.url.path.rsplit("/", 1)[-1], json.loads(r.content)
        if name == "GetEntities":
            self.geladen.append(b["entitiesToLoad"])
            return httpx.Response(200, json={"entities": [self.o[g] for g in b["entitiesToLoad"] if g in self.o]})
        assert name == "ExecuteFacetedSearch", "nur lesende Aufrufe"
        typ = re.match(r"\((\w+) WHERE", b["tentaQl"]).group(1).lower()
        t = [o for o in self.o.values() if o["typeKey"].lower() == typ]
        teil = [{k: o[k] for k in ("guid", "displayName", "titel", "ende", "geschaeftsstatus") if k in o} for o in t[b["skip"]:b["skip"] + 100]]
        return httpx.Response(200, json={"totalCount": len(t), "hits": [x["guid"] for x in teil], "entities": teil})


@pytest.fixture
def cmi(monkeypatch):
    f = FakeWeb()
    c = web.CMIWebClient(CMIConfig(base_url="https://proxy.cmicloud.ch/schule/webapiprivate/api", mandant="schule", token="tok"),
                         httpx.MockTransport(f))
    c.gueltig_bis(time.time() + 600)
    monkeypatch.setattr(A, "_client", c)
    monkeypatch.setattr(A, "API_KEY", "key")
    monkeypatch.setattr(A, "SCHUETZENSWERT", False)
    monkeypatch.setattr(A, "E", A.Einstellungen(schueler_typ="Lernendendossier", personal_typ="Personaldossier",
                                               klasse_typ="Schulklassendossier", klasse_extern_typ="ExternesSchulklassendossier"))
    return f


def holen(pfad: str, status: int = 200, **p):
    r = TestClient(A.app, headers={"X-API-Key": "key"}).get("/api/v1/" + pfad, params=p)
    assert r.status_code == status, r.text
    return r.json()


def test_klassen_mit_lehrperson_und_bestand(cmi) -> None:
    a, x = holen("classes/overview", schuljahr="2026/27")
    assert (a["titel"], a["schuljahr"], a["standort"]) == ("2a 2026/27", "2026/27", "Testhaus")
    assert (a["anzahl"], a["maedchen"], a["knaben"], a["ohne_angabe"]) == (2, 1, 1, 0)
    assert x["typ"] == "ExternesSchulklassendossier" and x["anzahl"] == 0  # ohne Bestand aus CMI selbst gezählt
    assert [k["titel"] for k in holen("classes/overview", schuljahr="2026/27", extern=False)] == ["2a 2026/27"]


def test_stichtag_zaehlt_zuteilungen_und_lehrpersonen(cmi) -> None:
    a = holen("classes/overview", stichtag=TAG)[0]
    assert (a["anzahl"], a["maedchen"], a["knaben"]) == (2, 1, 1) and a["klassenlehrpersonen"] == "Beispiel Bea"
    assert a["lehrpersonen"] == [{"name": "Beispiel Bea", "klassenverantwortung": True, "funktion": "Klassenlehrperson",
                                  "personaldossier": cmi.lp}]
    frueh = holen("classes/overview", stichtag="2026-08-15")[0]
    assert frueh["anzahl"] == 3 and len(frueh["lehrpersonen"]) == 2


def test_sus_mit_kontakt_eltern_und_ohne_schuetzenswertes(cmi) -> None:
    r = holen("students", stichtag=TAG)
    assert r["total"] == 2 and r["naechster_skip"] is None
    lea = r["personen"][0]
    assert lea["klasse"] == {"guid": cmi.a, "titel": "2a 2026/27", "von": "2026-08-01", "bis": "2027-07-31"}
    k = lea["kontakt"]
    assert (k["vorname"], k["geburtsdatum"], k["geschlecht"], k["email"]) == ("Lea", "2012-03-04", ["weiblich"], "lea@example.org")
    assert k["adressen"][0]["plz"] == "8180" and k["adressen"][0]["adressart"] == ["Privatadresse"]
    bez, = lea["dossier"]["bezugspersonen"]
    assert bez["beziehungsart"] == ["Mutter"] and bez["mitSorgerecht"] is True and "beziehungenA" not in k
    assert bez["kontakt"]["natel"] == "079 000 00 00" and bez["kontakt"]["adressen"][0]["strasse"] == "Testweg 1"
    assert "geburtsdatum" not in bez["kontakt"]
    assert lea["geschuetzt"] == ["medizinischeInformationen", "sozialversNr"]
    text = json.dumps(r)
    assert not any(x in text for x in ("756.", "Nussallergie", "nie zeigen"))
    medizin = cmi.o[cmi.o[cmi.lea]["person"][0]]["medizinischeInformationen"][0]
    assert all(medizin not in paket for paket in cmi.geladen)  # gar nicht erst bei CMI gefragt


def test_schuetzenswertes_nur_mit_recht_ausgeblendetes_nie(cmi, monkeypatch) -> None:
    monkeypatch.setattr(A, "SCHUETZENSWERT", True)
    r = holen("students", stichtag=TAG)
    k = r["personen"][0]["kontakt"]
    assert k["sozialversNr"] == "756.1" and k["medizinischeInformationen"][0]["beschreibung"] == "Nussallergie"
    assert r["personen"][0]["geschuetzt"] == [] and "nie zeigen" not in json.dumps(r) and "756.0" not in json.dumps(r)


def test_einzelne_klassen_und_seiten(cmi) -> None:
    r = holen("students", klasse=[cmi.a, cmi.a], stichtag=TAG, take=1)
    assert r["total"] == 2 and r["naechster_skip"] == 1 and r["personen"][0]["kontakt"]["vorname"] == "Lea"
    r = holen("students", klasse=cmi.a, stichtag=TAG, take=1, skip=1)
    assert r["naechster_skip"] is None and r["personen"][0]["kontakt"]["vorname"] == "Tim"
    holen("students", 400, klasse="2a")
    holen("students", 404, klasse=uuid.uuid4().hex)
    holen("students", 404, klasse=cmi.lea)


def test_mitarbeitende(cmi, monkeypatch) -> None:
    r = holen("employees", stichtag=TAG)
    bea, = r["personen"]
    assert bea["kontakt"]["email"] == "bea@example.org" and bea["geschuetzt"] == ["anstellungen", "bemerkung"]
    assert set(bea["dossier"]) == {"titel", "guid", "ende", "geschaeftsstatus"} and "intern" not in json.dumps(r)
    assert holen("employees", alle=True)["total"] == 2
    monkeypatch.setattr(A, "SCHUETZENSWERT", True)
    bea, = holen("employees", stichtag=TAG)["personen"]
    assert bea["dossier"]["bemerkung"] == "intern" and len(bea["dossier"]["anstellungen"]) == 1 and bea["geschuetzt"] == []


def test_laedt_in_paketen_und_jedes_objekt_einmal(cmi) -> None:
    for i in range(250):
        cmi.person("Personaldossier", f"Test{i:03}", "Toni", cmi.m)
    assert holen("employees", take=500, stichtag=TAG)["total"] == 251
    alle = [g for paket in cmi.geladen for g in paket]
    assert len(alle) == len(set(alle)) and len(cmi.geladen) < 15 and max(map(len, cmi.geladen)) <= 100


def test_fehlende_zuteilungen_sind_ein_fehler_keine_leere_klasse(cmi) -> None:
    del cmi.o[cmi.a]["klassenzuteilungenLernende"]
    holen("students", 502, stichtag=TAG)


def test_nur_ueber_die_weboberflaeche(cmi, monkeypatch) -> None:
    monkeypatch.setattr(A, "_client", CMIClient(CMIConfig(mandant="schule", token="tok"), httpx.MockTransport(lambda r: httpx.Response(500))))
    for pfad in ("classes/overview", "students", "employees"):
        holen(pfad, 501)


@pytest.mark.parametrize("text,soll", [("21 (10m, 11w)", (21, 11, 10, 0)), ("1 (1w)", (1, 1, 0, 0)), ("3 (1m)", (3, 0, 1, 2)), ("0", (0, 0, 0, 0))])
def test_bestand_aus_cmi(text, soll) -> None:
    assert tuple(bestand.bestand(text).values()) == soll


def test_schuljahr_wechselt_im_august() -> None:
    from datetime import date
    assert bestand.schuljahr_am(date(2027, 7, 31)) == "2026/27" and bestand.schuljahr_am(date(2027, 8, 1)) == "2027/28"
