"""Schnittstellenlisten (``shared/katalog.py``): vollständig zuordenbar, mit passenden Rechten, und die Durchreiche."""
from __future__ import annotations

import importlib
import re
import sys
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.append(str(REPO))

from shared import katalog  # noqa: E402
from shared.fremd_api import Anmeldung, FremdApi, Verbindung, app_bauen  # noqa: E402
from shared.sitzung import Sitzung, mit  # noqa: E402

LISTEN = sorted(REPO.glob("apis/*/*_api/schnittstelle.tsv"))
# Aufrufe, die Kennwörter oder Schlüssel zeigen: brauchen immer das Recht «schuetzenswert» oder sind gesperrt
GEHEIM = re.compile(r"view-recovery|view-device-lock-pin|local-admin-password/.*/password$|recoveryKeys|deviceLocalCredentials"
                    r"|/addPassword$|client-credentials$|filevault|/oauth/token$|/core/latest/token", re.I)
ZERSTOERT = re.compile(r"^(DELETE .*|POST .*/(erase|unmanage|wipe|retire|permanentDelete|delete-multiple|redact))$")


def test_listen_vorhanden():
    assert {d.parts[-3] for d in LISTEN} == {"confluence", "deepsign", "entra", "epost", "geoadmin", "glossary",
                                              "inventory360", "jamf", "sbb", "schulferien"}


@pytest.mark.parametrize("datei", LISTEN, ids=lambda d: d.parts[-3])
def test_jeder_aufruf_wird_gefunden_und_hat_das_richtige_recht(datei):
    s = katalog.schnittstelle(datei)
    assert s.kopf["quelle"].startswith("https://") and s.kopf["stand"]
    for a in s.aufrufe:
        teile = [re.sub(r"\{([^{}]+)\}", "x1", t) for t in a.pfad.split("/") if t]
        gefunden, _ = s.finden(a.methode, teile)
        assert gefunden is a, f"{a.methode} {a.pfad} führt zu {gefunden}"
        zeile = f"{a.methode} {a.pfad}"
        if a.methode in ("PUT", "PATCH", "DELETE"):
            assert a.rechte & {"schreiben", "gesperrt"}, zeile
        if a.methode == "GET":
            assert not a.rechte & {"schreiben", "loeschen", "versand"}, zeile
        if GEHEIM.search(zeile):
            assert a.rechte & {"schuetzenswert", "gesperrt"}, zeile
        if ZERSTOERT.match(zeile):
            assert a.rechte & {"loeschen", "gesperrt"}, zeile


@pytest.mark.parametrize("datei", LISTEN, ids=lambda d: d.parts[-3])
def test_benannte_endpunkte_stehen_in_der_offiziellen_liste(datei):
    """Die Endpunkte mit deutschem Namen zeigen auf Aufrufe, die es laut Hersteller gibt."""
    name = datei.parts[-3]
    sys.path.insert(0, str(REPO / "apis" / name))
    modul = importlib.import_module(f"{name}_api.app")
    s = katalog.schnittstelle(datei)
    basis = {"deepsign": "/api/v1", "entra": "/v1.0"}.get(name, "")
    # Pfade der Intranet-Plugins, die in der Beschreibung des Herstellers fehlen
    ausnahmen = {"GET /up", "GET /status", "GET /api/2.0/status", "GET /users/me/available-authority-services", "GET /users/me/seals"}
    fehlt = []
    for e in getattr(modul, "ENDPUNKTE", None) or modul.ENDPUNKTE_DIREKT:
        pfad = basis + e["fremd"]
        if e.get("host") == "daten":
            pfad = "/@daten" + pfad
        teile = [re.sub(r"\{([^{}]+)\}", "x1", t) for t in pfad.split("/") if t]
        if s.finden(e["methode"], teile)[0] is None and f"{e['methode']} {e['fremd']}" not in ausnahmen:
            fehlt.append(f"{e['methode']} {e['fremd']}")
    assert not fehlt


# ----------------------------------------------------------------------------------------------- Durchreiche
LISTE = "\n".join(("# Quelle: https://doku.example", "# Stand: 2026-12-23",
                   "GET\t/v1/dinge\tlesen\tListe\t\tfilter\t", "POST\t/v1/dinge\tschreiben\tAnlegen\t\t\tname*",
                   "GET\t/v1/dinge/zahl\tlesen\tAnzahl\t\t\t", "GET\t/v1/dinge/{id}\tlesen\tEines\t\t\t",
                   "DELETE\t/v1/dinge/{id}\tschreiben+loeschen\tLöschen\t\t\t", "GET\t/v1/geheim\tlesen+schuetzenswert\tGeheim\t\t\t",
                   "GET\t/v1/dinge(name='{name}')\tlesen\tNach Name\t\t\t", "POST\t/v1/senden\tschreiben+versand\tSenden\t\t\t",
                   "GET\t/v1/token\tgesperrt\tliefert Token\t\t\t", "GET\t@zwei/datei/{id}\tlesen+dokumente\tDatei\t\t\t"))


@pytest.fixture
def aufbau(tmp_path, monkeypatch):
    datei = tmp_path / "schnittstelle.tsv"
    datei.write_text(LISTE, encoding="utf-8")
    gesehen: list[httpx.Request] = []

    def antwort(r: httpx.Request) -> httpx.Response:
        gesehen.append(r)
        if r.url.path == "/basis/v1/dinge/um":
            return httpx.Response(302, headers={"location": "https://anderswo.example/"})
        return httpx.Response(202, headers={"location": "/v1/vorgang/1"}) if r.method == "POST" else httpx.Response(200, json={"ok": 1})

    import logging
    fa = FremdApi(praefix="PROBE_", system="Probe", log=logging.getLogger("probe"), transport=httpx.MockTransport(antwort),
                  verbindung=lambda: Verbindung("https://eins.example/basis", hosts={"zwei": "https://zwei.example"},
                                                anmeldung=Anmeldung(art="kopfzeile", token="t0k3n")))
    app: FastAPI = app_bauen(fa, [], "Probe", "1", "", [])
    katalog.einbinden(app, fa, datei)
    monkeypatch.setenv("PROBE_API_KEY", "k")
    return TestClient(app, headers={"X-API-Key": "k"}), gesehen


def test_lesen_mit_parametern_und_erlaubten_kopfzeilen(aufbau):
    c, gesehen = aufbau
    r = c.get("/api/v1/original/v1/dinge?filter=a%20b&leer=&probelauf=false",
              headers={"ConsistencyLevel": "eventual", "Cookie": "x=1", "X-Fremd": "1"})
    assert r.status_code == 200
    anfrage = gesehen[0]
    assert str(anfrage.url) == "https://eins.example/basis/v1/dinge?filter=a%20b&leer="
    assert anfrage.headers["consistencylevel"] == "eventual" and anfrage.headers["authorization"] == "Bearer t0k3n"
    assert not {"cookie", "x-fremd", "x-api-key"} & set(anfrage.headers)


def test_festes_vor_platzhalter_und_muster(aufbau):
    c, gesehen = aufbau
    assert c.get("/api/v1/original/v1/dinge/zahl").status_code == 200
    assert c.get("/api/v1/original/v1/dinge(name='A%20B')").status_code == 200
    assert gesehen[1].url.raw_path == b"/basis/v1/dinge(name='A%20B')"
    assert c.get("/api/v1/original/V1/GEHEIM").status_code == 403  # Schreibweise umgeht kein Recht


@pytest.mark.parametrize("pfad,status", [
    ("v1/unbekannt", 404), ("v1/dinge/a%2Fb", 400), ("v1/dinge/..%2Fgeheim", 400), ("v1/dinge/%2e%2e", 400),
    ("v1//dinge", 400), ("v1/dinge/a%0Ab", 404), ("v1/token", 403), ("v1/geheim", 403), ("v1/senden", 405), ("", 404)])
def test_abgewiesen_ohne_aufruf(aufbau, pfad, status):
    c, gesehen = aufbau
    assert c.get("/api/v1/original/" + pfad).status_code == status
    assert not gesehen


def test_schreiben_nur_mit_schalter_probelauf_immer(aufbau, monkeypatch):
    c, gesehen = aufbau
    assert c.post("/api/v1/original/v1/dinge", json={"name": "a"}).status_code == 403
    plan = c.post("/api/v1/original/v1/dinge?probelauf=true&x=1", json={"name": "a"}).json()
    assert plan["probelauf"] and plan["body"] == {"name": "a"} and plan["abfrage"] == [["x", "1"]] and not gesehen
    monkeypatch.setenv("PROBE_SCHREIBEN", "1")
    assert c.post("/api/v1/original/v1/dinge", content=b"{kaputt", headers={"content-type": "application/json"}).status_code == 400
    r = c.post("/api/v1/original/v1/dinge", json={"name": "ä"})
    assert r.json() == {"ok": True, "status": 202, "location": "/v1/vorgang/1"}
    assert gesehen[0].content == '{"name":"ä"}'.encode() and gesehen[0].headers["content-type"] == "application/json"
    assert c.post("/api/v1/original/v1/senden", json={}).status_code == 403  # Versand eigener Schalter
    assert c.delete("/api/v1/original/v1/dinge/1").status_code == 403
    monkeypatch.setenv("PROBE_LOESCHEN", "1")
    assert c.delete("/api/v1/original/v1/dinge/1").status_code == 200


def test_andere_inhalte_unveraendert(aufbau, monkeypatch):
    c, gesehen = aufbau
    monkeypatch.setenv("PROBE_SCHREIBEN", "1")
    c.post("/api/v1/original/v1/dinge", files={"file": ("a.pdf", b"%PDF")})
    assert gesehen[0].headers["content-type"].startswith("multipart/form-data; boundary=") and b"%PDF" in gesehen[0].content
    c.post("/api/v1/original/v1/dinge", content=b"<a/>", headers={"content-type": "application/xml"})
    assert gesehen[1].content == b"<a/>" and gesehen[1].headers["content-type"] == "application/xml"


def test_zweiter_host_ohne_anmeldung_und_umleitung(aufbau):
    c, gesehen = aufbau
    assert c.get("/api/v1/original/@zwei/datei/7").status_code == 200
    assert str(gesehen[0].url) == "https://zwei.example/datei/7" and "authorization" not in gesehen[0].headers
    assert c.get("/api/v1/original/v1/dinge/um").status_code == 502


def test_rechte_der_sitzung(aufbau):
    c, gesehen = aufbau
    for rechte, status in (((), 403), (("schuetzenswert",), 200)):
        with mit(Sitzung("probe", "x", {}, rechte)):
            assert c.get("/api/v1/original/v1/geheim").status_code == status
            assert c.get("/api/v1/original/@zwei/datei/7").status_code == 403  # Recht «dokumente» fehlt
    assert len(gesehen) == 1


def test_verzeichnis(aufbau):
    c, _ = aufbau
    d = c.get("/api/v1/original?suche=dinge&methode=post").json()
    assert d["gesamt"] == 10 and d["treffer"] == 1
    assert d["aufrufe"][0]["felder"] == [{"name": "name", "pflicht": True}]
    assert d["aufrufe"][0]["aufruf"] == "/api/v1/original/v1/dinge"


def test_fehlerhafte_liste():
    for zeile in ("DELETE\t/x\tschreiben\t\t\t\t", "GET\t/x\tlesne\t\t\t\t", "HEAD\t/x\tlesen\t\t\t\t", "GET\tx\tlesen\t\t\t\t"):
        with pytest.raises(ValueError):
            katalog.Schnittstelle(zeile)
    with pytest.raises(ValueError, match="doppelt"):
        katalog.Schnittstelle("GET\t/x/{a}\tlesen\t\t\t\t\nGET\t/x/{b}\tlesen\t\t\t\t")
