"""Gemeinsame Tests für Durchreiche-APIs (shared/fremd_api.py): ein nachgebautes Fremdsystem und Prüfungen, die für
jede API gleich gelten. Ohne Netzwerk (httpx MockTransport), nur erfundene Werte."""
from __future__ import annotations

import json
import re
from typing import Callable

import httpx
from fastapi.testclient import TestClient

from shared.fremd_api import PARAM, schreibend


class FakeFremd:
    """Antwortet auf jede Anfrage mit JSON; Token-Abruf liefert ein Token. Merkt sich alle Anfragen."""

    def __init__(self, token_pfad: str = "token", antwort: Callable[[httpx.Request], httpx.Response] | None = None):
        self.aufrufe: list[httpx.Request] = []
        self.token_abrufe = 0
        self.token_pfad = token_pfad
        self.antwort = antwort
        self.abgelaufen = False  # nächster Aufruf → 401 (Token abgelaufen)

    def __call__(self, req: httpx.Request) -> httpx.Response:
        self.aufrufe.append(req)
        if req.method == "POST" and req.url.path.endswith(self.token_pfad):
            self.token_abrufe += 1
            return httpx.Response(200, json={"access_token": f"tok-{self.token_abrufe}", "expires_in": 3600})
        if self.abgelaufen:
            self.abgelaufen = False
            return httpx.Response(401, json={"message": "expired"})
        if self.antwort:
            r = self.antwort(req)
            if r is not None:
                return r
        if req.method == "DELETE":
            return httpx.Response(204)
        return httpx.Response(200, json={"pfad": req.url.path, "methode": req.method,
                                         "abfrage": [list(x) for x in req.url.params.multi_items()]})

    def fachaufrufe(self) -> list[httpx.Request]:
        return [r for r in self.aufrufe if not r.url.path.endswith(self.token_pfad)]

    def schreibaufrufe(self) -> list[httpx.Request]:
        return [r for r in self.fachaufrufe() if r.method != "GET"]


def einrichten(monkeypatch, modul, env: dict[str, str], fake: FakeFremd) -> TestClient:
    for k, v in env.items():
        monkeypatch.setenv(modul.PRAEFIX + k, v)
    modul.fa.transport = httpx.MockTransport(fake)
    modul.fa.zuruecksetzen()
    return TestClient(modul.app)


def beispielwert(e: dict, name: str) -> str:
    for p in e.get("params") or []:
        if p["name"] == name and p.get("example"):
            return str(p["example"]).split("|")[0]
    return "x1"


def aufruf_pfad(e: dict) -> tuple[str, str]:
    """(Connector-Pfad, erwarteter Fremdpfad) mit Beispielwerten."""
    pfad, fremd = e["pfad"], e["fremd"]
    for name in PARAM.findall(pfad):
        w = re.sub(r"[^\w.@,:-]", "", beispielwert(e, name)) or "x1"
        pfad = pfad.replace("{" + name + "}", w)
        fremd = fremd.replace("{" + name + "}", w)
    return pfad, fremd


def pflicht_abfrage(e: dict) -> dict[str, str]:
    """Beispielwerte für verlangte Abfrageparameter (ausser denen im Pfad)."""
    im_pfad = PARAM.findall(e["pfad"])
    return {p["name"]: beispielwert(e, p["name"]) for p in e.get("params") or []
            if p.get("required") and p["name"] not in im_pfad}


def alle_endpunkte(client: TestClient, endpunkte: list[dict], fake: FakeFremd, basis_pfad: str = "",
                   hosts: dict[str, str] | None = None, bodies: dict[str, object] | None = None) -> None:
    """Jeder Endpunkt erreicht den richtigen Fremdpfad mit der richtigen Methode (Schreiben erlaubt)."""
    for e in endpunkte:
        if bodies and e["id"] in bodies:
            e = {**e, "body": bodies[e["id"]]}
        pfad, fremd = aufruf_pfad(e)
        vorher = len(fake.fachaufrufe())
        kw: dict = {}
        if e.get("datei"):
            kw["files"] = {"datei": ("test.pdf", b"%PDF-1.7 test", "application/pdf")}
            if e["datei"].get("daten") and e.get("body") is not None:
                kw["data"] = {"daten": json.dumps(e["body"])}
        elif "body" in e:
            kw["json"] = e["body"]
        r = client.request(e["methode"], pfad, params=pflicht_abfrage(e) or None, headers={"X-API-Key": "k"}, **kw)
        assert r.status_code == 200, (e["id"], r.status_code, r.text)
        neu = fake.fachaufrufe()[vorher:]
        assert len(neu) == 1, (e["id"], len(neu))
        req = neu[0]
        assert req.method == e["methode"], e["id"]
        basis = (hosts or {}).get(e.get("host") or "", basis_pfad)
        erwartet = basis.rstrip("/") + fremd
        assert req.url.raw_path.decode().split("?")[0] == erwartet, (e["id"], req.url.raw_path, erwartet)
        if e.get("datei"):
            assert b"multipart/form-data" in req.headers.get("content-type", "").encode(), e["id"]


def lesen_schreibt_nicht(client: TestClient, endpunkte: list[dict], fake: FakeFremd) -> int:
    """Zentrale Prüfung: lesende Endpunkte lösen keinen Schreibaufruf aus. Gibt die Zahl der Lese-Endpunkte zurück."""
    n = 0
    lesend_post = 0
    for e in endpunkte:
        if schreibend(e):
            continue
        lesend_post += e["methode"] != "GET"
        pfad, _ = aufruf_pfad(e)
        kw = {"json": e["body"]} if "body" in e and not e.get("datei") else {}
        if e.get("datei"):
            kw = {"files": {"datei": ("t.pdf", b"%PDF", "application/pdf")}}
        r = client.request(e["methode"], pfad, params=pflicht_abfrage(e) or None, headers={"X-API-Key": "k"}, **kw)
        assert r.status_code == 200, (e["id"], r.text)
        n += 1
    # nur die als lesend markierten POST (Suche, Prüfung) gehen nicht als GET hinaus
    assert len(fake.schreibaufrufe()) == lesend_post
    assert all(r.method == "POST" for r in fake.schreibaufrufe())
    return n


def schreiben_gesperrt(client: TestClient, endpunkte: list[dict], fake: FakeFremd) -> None:
    """Ohne SCHREIBEN=1: jeder schreibende Endpunkt → 403, mit ?probelauf=true → Plan, nichts gesendet."""
    for e in endpunkte:
        if not schreibend(e):
            continue
        pfad, _ = aufruf_pfad(e)
        kw: dict = {}
        if e.get("datei"):
            kw["files"] = {"datei": ("t.pdf", b"%PDF", "application/pdf")}
        elif "body" in e:
            kw["json"] = e["body"]
        r = client.request(e["methode"], pfad, headers={"X-API-Key": "k"}, **kw)
        assert r.status_code == 403, (e["id"], r.status_code)
        r = client.request(e["methode"], pfad + "?probelauf=true", headers={"X-API-Key": "k"}, **kw)
        assert r.status_code == 200 and r.json()["probelauf"] is True, (e["id"], r.text)
    assert fake.fachaufrufe() == []
