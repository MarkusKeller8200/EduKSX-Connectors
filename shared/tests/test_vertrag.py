"""Gemeinsamer Vertrag (#247): request_id, Fehlerformat, /up und /health."""
from __future__ import annotations

import logging
import sys
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from shared import vertrag  # noqa: E402


def _pruefen(x_api_key: str = Header(default="")) -> None:
    if x_api_key != "richtig":
        raise HTTPException(401, "X-API-Key fehlt oder ist falsch")


def _api() -> FastAPI:
    app = FastAPI(dependencies=[Depends(_pruefen)])

    @app.get("/dinge/{nr}")
    def ding(nr: int) -> dict:
        if nr == 404:
            raise HTTPException(404, "nicht gefunden")
        return {"nr": nr}

    @app.get("/konflikt")
    def konflikt():
        return JSONResponse({"detail": "schon vergeben", "personen": [1, 2]}, status_code=409)

    @app.get("/text")
    def text():
        return JSONResponse("kein Objekt", status_code=502)

    return vertrag.einrichten(app, "probe", "1.2.3")


def test_up_und_health_ohne_schluessel() -> None:
    client = TestClient(_api())
    assert client.get("/up").json() == {"status": "ok"}
    r = client.get("/health")
    assert r.status_code == 200 and r.json() == {"status": "ok", "name": "probe", "version": "1.2.3"}
    assert r.headers["cache-control"] == "no-store"
    assert client.head("/up").status_code == 200


def test_fehler_als_problem_json_mit_detail_und_request_id() -> None:
    client = TestClient(_api())
    r = client.get("/dinge/1")
    assert r.status_code == 401
    assert r.headers["content-type"] == vertrag.FEHLERTYP
    daten = r.json()
    assert daten["detail"] == "X-API-Key fehlt oder ist falsch"
    assert daten["status"] == 401 and daten["title"] == "Unauthorized" and daten["type"] == "about:blank"
    assert daten["request_id"] == r.headers["x-request-id"]


def test_bestehende_felder_bleiben_und_pruef_fehler_behalten_die_liste() -> None:
    client = TestClient(_api(), headers={"X-API-Key": "richtig"})
    daten = client.get("/konflikt").json()
    assert daten["detail"] == "schon vergeben" and daten["personen"] == [1, 2] and daten["status"] == 409
    r = client.get("/dinge/abc")
    assert r.status_code == 422 and isinstance(r.json()["detail"], list) and r.json()["request_id"]
    assert client.get("/text").json()["detail"] == "kein Objekt"
    assert client.get("/dinge/404").json()["title"] == "Not Found"


def test_erfolg_bleibt_unveraendert_und_traegt_die_request_id() -> None:
    client = TestClient(_api(), headers={"X-API-Key": "richtig"})
    r = client.get("/dinge/7")
    assert r.json() == {"nr": 7} and r.headers["content-type"] == "application/json"
    assert len(r.headers["x-request-id"]) == 32


def test_mitgeschickte_request_id_nur_wenn_unbedenklich() -> None:
    client = TestClient(_api(), headers={"X-API-Key": "richtig"})
    assert client.get("/dinge/7", headers={"X-Request-Id": "auftrag-2026.12_17"}).headers["x-request-id"] == "auftrag-2026.12_17"
    for schlecht in ("kurz", "mit leerzeichen", "x" * 65, "zeile\tumbruch"):
        neu = client.get("/dinge/7", headers={"X-Request-Id": schlecht}).headers["x-request-id"]
        assert neu != schlecht and len(neu) == 32


def test_eingebundene_api_uebernimmt_die_request_id_und_protokoll_ohne_schluessel(caplog) -> None:
    server = FastAPI()
    server.mount("/probe", _api())
    vertrag.einrichten(server, "connectors", health=False)
    client = TestClient(server)
    with caplog.at_level(logging.INFO, logger="connectors.anfrage"):
        r = client.get("/probe/dinge/1?geheim=wert", headers={"X-API-Key": "falsch-und-geheim"})
    assert r.status_code == 401 and r.json()["request_id"] == r.headers["x-request-id"]
    zeilen = [z.getMessage() for z in caplog.records]
    assert len(zeilen) == 1, "nur die äusserste Schicht protokolliert"
    assert r.headers["x-request-id"] in zeilen[0] and "/probe/dinge/1" in zeilen[0] and "401" in zeilen[0]
    assert "geheim" not in zeilen[0]
    assert client.get("/probe/health").json()["name"] == "probe"
    assert client.get("/probe/up").json() == {"status": "ok"}
    assert client.get("/up").json() == {"status": "ok"}
    assert client.get("/health").status_code == 404, "der Server führt sein eigenes /health"
