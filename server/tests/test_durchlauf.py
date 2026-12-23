"""Jedes System einmal ganz durchgespielt, ohne Netzwerk: anmelden, Basisdienste, alle Endpunkte im erweiterten Modus,
abmelden. Das Fremdsystem ist ein Platzhalter mit immer gleicher Antwort; geprüft werden Weg und Fehlerformat, nicht die
Fachlogik (dafür gibt es die Tests je API)."""
from __future__ import annotations

import json
import re
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from test_dienst import GUID, ORIGINAL, PASSWORT, CmiWeb, Escola, client, original_auswahl, slplaner, uhr  # noqa: F401 – Fixtures
from dienst import anmeldung, basis
from shared import ausgehend

APIS = Path(__file__).resolve().parents[2] / "apis"
WEGE = [(c.name, a.id) for c in anmeldung.CONNECTORS.values() for a in c.arten]
EINTRAG = {"id": "1", "name": "Muster", "title": "Muster", "vorname": "Lea", "email": "lea@schule.example", "guid": GUID, "tenant_id": "m1", "company_id": "f1"}
ANGABEN = {"base_url": "https://schule.example", "benutzer": "lea@schule.example", "passwort": PASSWORT,
           "entra_tenant_id": GUID, "tenant_id": GUID}
PERSON = {"vorname": "Mia", "nachname": "Muster", "art": "person", "email": "mia@schule.example", "rolle": "lehrperson",
          "geschlecht": "w", "schulhaus": "A", "fremdkey": "T1", "abteilung": "1", "nummer": 5, "organisation": "7"}


class Fern:
    """Nachgebaute Anmeldung, wo es eine gibt; sonst Token bzw. ein Eintrag in den üblichen Hüllen."""

    def __init__(self, name: str) -> None:
        self.nachbau = {"escola": Escola(), "cmi": CmiWeb(), "slplaner": slplaner}.get(name)
        self.rufe: list[tuple[str, str]] = []

    def __call__(self, r: httpx.Request) -> httpx.Response:
        r.read()
        self.rufe.append((r.method, r.url.path))
        if self.nachbau:
            try:
                antwort = self.nachbau(r)
            except AssertionError:  # der Nachbau kennt nur seinen eigenen Anmeldeweg
                antwort = httpx.Response(404)
            if antwort.status_code != 404 and (not antwort.is_redirect or "ogin" in r.url.path or "sign_in" in r.url.path
                                               or "authorize" in r.url.path):
                return antwort
        if "token" in r.url.path:
            return httpx.Response(200, json={"access_token": "zugriff", "expires_in": 3600})
        huellen = ("data", "items", "results", "value")
        return httpx.Response(200, json={**EINTRAG, "totalCount": 1, **{h: [EINTRAG] for h in huellen}})


def _angaben(c: TestClient, name: str, art: str) -> dict[str, str]:
    felder = next(a for a in c.get(f"/api/v1/connectors/{name}").json()["anmeldung"] if a["id"] == art)["felder"]
    return {f["name"]: ANGABEN.get(f["name"]) or f.get("vorgabe") or f.get("beispiel") or "abc" for f in felder if f["pflicht"]}


@pytest.mark.parametrize(("name", "art"), WEGE)
def test_system_ganz_durchspielen(client: TestClient, monkeypatch: pytest.MonkeyPatch, name: str, art: str) -> None:  # noqa: F811
    fern = Fern(name)
    monkeypatch.setattr(ausgehend.GeprueftesZiel, "handle_request", lambda _, r: fern(r))
    rechte = list(anmeldung.CONNECTORS[name].rechte)
    r = client.post("/api/v1/sessions", json={"connector": name, "art": art, "zugang": _angaben(client, name, art), "rechte": rechte})
    assert r.status_code == 201, r.text
    h = {"Authorization": f"Bearer {r.json()['token']}"}
    if r.json()["status"] == "2fa_erforderlich":
        assert client.post("/api/v1/sessions/current/2fa", headers=h, json={"code": "123456"}).json()["status"] == "angemeldet"

    fehler = []

    def pruefen(r: httpx.Response, was: str) -> None:
        """Fehlerantworten sind erlaubt (Platzhalterdaten), aber immer im gemeinsamen Format und nie «Interner Fehler»."""
        if r.status_code == 500 or (r.status_code >= 400 and r.headers["content-type"] != "application/problem+json"):
            fehler.append(f"{was}: {r.status_code} {r.text[:100]}")

    for d in client.get("/api/v1/services", headers=h).json()["dienste"]:
        assert d["erlaubt"] and d["id"] in basis.DIENSTE[name]
        person = {"escola": "650", "deepsign": "lea@schule.example", "cmi": GUID}.get(name, "1")
        abfrage = {"person": person, "q": "Muster", "organisation": "7", "von": "A", "nach": "B", "probelauf": "true"}
        senden = {} if d["methode"] == "GET" else {"json": PERSON} if d["id"] == "users.create" else {
            "files": {"datei": ("a.pdf", b"%PDF-1.4", "application/pdf")}}
        r = client.request(d["methode"], d["pfad"].replace("{id}", GUID if name in ("cmi", "entra") else "1"), params=abfrage,
                           headers=h, **senden)
        pruefen(r, d["id"])
        if d["id"].endswith(".list"):
            assert r.status_code == 200 or name == "cmi", r.text

    assert client.patch("/api/v1/sessions/current", headers=h, json={"modus": "erweitert"}).status_code == 200
    tabelle = APIS / name / f"{name}_api" / "endpunkte.json"
    fremd = {(e["methode"], f"/{name}{e['pfad']}"): e["fremd"] for e in json.loads(tabelle.read_text("utf-8"))} if tabelle.exists() else {}
    for e in client.get(f"/api/v1/connectors/{name}/endpoints").json()["endpunkte"]:
        werte = {p["name"]: p.get("example") for p in e.get("params") or []}
        if "/original/" in e["path"]:
            continue  # gleich darunter mit echten Aufrufen des Herstellers
        ersatz = {n: str(werte.get(n) or (GUID if name == "cmi" else "1")).replace("/", "") for n in re.findall(r"\{(\w+)\}", e["path"])}
        noetig = {p["name"]: p.get("example") or "1" for p in e.get("params") or [] if p.get("required") and p["name"] not in ersatz}
        formular = e.get("form") or []
        senden = {}
        if e.get("body") is not None:
            senden = {"json": e["body"]}
        elif formular:
            senden = {"files": {f["name"]: ("a.pdf", b"%PDF-1.4", "application/pdf") for f in formular if f.get("type") == "file"},
                      "data": {f["name"]: "{}" for f in formular if f.get("type") != "file"}}
        fern.rufe.clear()
        r = client.request(e["method"], e["path"].format(**ersatz), params=noetig, headers=h, **senden)
        was = f"{e['method']} {e['path']}"
        pruefen(r, was)
        ziel = fremd.get((e["method"], e["path"]))
        if ziel and r.status_code < 300:  # Durchreiche: genau der Aufruf aus der Tabelle
            muster = re.compile(".*" + re.sub(r"\\\{\w+\\\}", "[^/]+", re.escape(ziel.rstrip("/"))) + "/?")
            if not any(m == e["method"] and muster.fullmatch(p) for m, p in fern.rufe):
                fehler.append(f"{was}: ruft {fern.rufe} statt {ziel}")

    for a, pfad in original_auswahl(name, 150) if name in ORIGINAL else ():
        fern.rufe.clear()
        r = client.request(a.methode, pfad, headers=h, **({} if a.methode in ("GET", "DELETE") else {"json": {}}))
        was = f"{a.methode} {a.pfad}"
        pruefen(r, was)
        ziel = "/" + re.sub(r"\{[^{}]+\}", "1", a.pfad.partition("/")[2] if a.host else a.pfad.lstrip("/"))
        if "gesperrt" in a.rechte:
            if r.status_code != 403 or fern.rufe:
                fehler.append(f"{was}: gesperrt, aber {r.status_code}")
        elif r.status_code >= 300 or len(fern.rufe) != 1 or fern.rufe[0][0] != a.methode or not fern.rufe[0][1].rstrip("/").endswith(ziel.rstrip("/")):
            fehler.append(f"{was}: {r.status_code} {r.text[:80]} ruft {fern.rufe}")

    assert not fehler, "\n".join(fehler)
    assert client.delete("/api/v1/sessions/current", headers=h).status_code == 204
    assert client.get("/api/v1/sessions/current", headers=h).status_code == 401
    assert len(client.app.state.speicher) == 0
