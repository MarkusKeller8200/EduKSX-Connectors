"""Gemeinsamer Vertrag (#247): request_id, Fehlerformat, /up und /health."""
from __future__ import annotations

import json
import logging
from datetime import date, timedelta
import sys
from pathlib import Path

import httpx
import pytest
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from shared import ausgehend, vertrag  # noqa: E402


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
    # #259: Pfad-Muster der Route samt Einbindepfad, nie der eingesetzte Wert oder der Abfrageteil
    assert zeilen[0] == f"{r.headers['x-request-id']} GET /probe/dinge/{{nr}} 401"
    assert "geheim" not in zeilen[0]
    caplog.clear()
    with caplog.at_level(logging.INFO, logger="connectors.anfrage"):
        client.get("/probe/gibt-es-nicht/4711")
        client.get("/probe/up")
        client.get("/4711/up")
        client.get("/max.muster/health")
    assert [z.getMessage().split(" ", 1)[1] for z in caplog.records] == [
        f"GET {vertrag.OHNE_ROUTE} 404", "GET /probe/up 200", f"GET {vertrag.OHNE_ROUTE} 404", f"GET {vertrag.OHNE_ROUTE} 404"]
    assert client.get("/probe/health").json()["name"] == "probe"
    assert client.get("/probe/up").json() == {"status": "ok"}
    assert client.get("/up").json() == {"status": "ok"}
    assert client.get("/health").status_code == 404, "der Server führt sein eigenes /health"


def test_fehler_in_eingebundener_api_im_gemeinsamen_format(caplog) -> None:
    """Ohne eigene Antwort der inneren Schicht käme «Internal Server Error» als Text, auch bei Störungen am Fremdsystem."""
    api = FastAPI()
    vertrag.einrichten(api, "probe", "1.0.0")

    adresse = "https://fremd.example/Muster"

    @api.get("/langsam")
    def langsam() -> None:
        raise httpx.ReadTimeout(adresse)

    server = FastAPI()
    server.mount("/probe", api)
    vertrag.einrichten(server, "connectors", health=False)
    with caplog.at_level(logging.INFO, logger="connectors.anfrage"):
        r = TestClient(server).get("/probe/langsam")
    assert r.status_code == 504 and r.headers["content-type"] == vertrag.FEHLERTYP
    assert r.json()["request_id"] == r.headers["x-request-id"] and "Muster" not in r.text + caplog.text
    assert [z.levelname for z in caplog.records] == ["ERROR", "INFO"]


# ------------------------------------------------------------------------------- Schlüssel und Abruflimit (#248)
def _api_mit_umgebung(monkeypatch, aktuell: str = "neu-und-lang-genug", vorher: str = "") -> TestClient:
    """API «probe», die ihren Schlüssel wie die echten APIs selbst prüft (X-API-Key gegen PROBE_API_KEY)."""
    monkeypatch.setenv("PROBE_API_KEY", aktuell)
    if vorher:
        monkeypatch.setenv("PROBE_API_KEY_VORHER", vorher)
    else:
        monkeypatch.delenv("PROBE_API_KEY_VORHER", raising=False)

    def pruefen(x_api_key: str = Header(default="")) -> None:
        if x_api_key != aktuell:
            raise HTTPException(401, "X-API-Key fehlt oder ist falsch")

    app = FastAPI(dependencies=[Depends(pruefen)])

    @app.get("/ding")
    def ding() -> dict:
        return {"ok": True}

    return TestClient(vertrag.einrichten(app, "probe", "1.0.0"))


def test_bearer_gilt_zusaetzlich_zu_x_api_key(monkeypatch) -> None:
    client = _api_mit_umgebung(monkeypatch)
    assert client.get("/ding", headers={"X-API-Key": "neu-und-lang-genug"}).status_code == 200
    assert client.get("/ding", headers={"Authorization": "Bearer neu-und-lang-genug"}).status_code == 200
    assert client.get("/ding", headers={"Authorization": "bearer neu-und-lang-genug"}).status_code == 200
    assert client.get("/ding", headers={"Authorization": "Bearer falsch"}).status_code == 401
    assert client.get("/ding", headers={"Authorization": "Basic neu-und-lang-genug"}).status_code == 401
    assert client.get("/ding").status_code == 401


def test_vorgaenger_schluessel_gilt_bis_er_entfernt_wird(monkeypatch, caplog) -> None:
    client = _api_mit_umgebung(monkeypatch, vorher="alt-und-lang-genug")
    with caplog.at_level(logging.WARNING, logger="connectors.anfrage"):
        assert client.get("/ding", headers={"X-API-Key": "alt-und-lang-genug"}).status_code == 200
        assert client.get("/ding", headers={"Authorization": "Bearer alt-und-lang-genug"}).status_code == 200
    assert client.get("/ding", headers={"X-API-Key": "neu-und-lang-genug"}).status_code == 200
    text = " ".join(z.getMessage() for z in caplog.records)
    assert "Vorgänger-Schlüssel von probe verwendet" in text
    assert "alt-und-lang-genug" not in text and "neu-und-lang-genug" not in text

    monkeypatch.delenv("PROBE_API_KEY_VORHER")
    assert client.get("/ding", headers={"X-API-Key": "alt-und-lang-genug"}).status_code == 401


def test_leerer_vorgaenger_oeffnet_nichts(monkeypatch) -> None:
    client = _api_mit_umgebung(monkeypatch, vorher="")
    monkeypatch.setenv("PROBE_API_KEY_VORHER", "")
    assert client.get("/ding", headers={"X-API-Key": ""}).status_code == 401
    assert client.get("/ding", headers={"Authorization": "Bearer "}).status_code == 401


def test_abruflimit_je_api_und_schluessel_mit_retry_after(monkeypatch) -> None:
    monkeypatch.setenv("PROBE_API_KEY", "richtig")
    zeit = [600.0]
    server = FastAPI()
    server.mount("/probe", _api())
    server.add_middleware(vertrag.Vertrag, name="connectors", health=False, limit=3, uhr=lambda: zeit[0])
    client = TestClient(server)
    kopf = {"X-API-Key": "richtig"}
    assert [client.get("/probe/dinge/1", headers=kopf).status_code for _ in range(3)] == [200, 200, 200]
    r = client.get("/probe/dinge/1", headers=kopf)
    assert r.status_code == 429 and r.headers["content-type"] == vertrag.FEHLERTYP
    assert r.headers["retry-after"] == "60" and r.json()["request_id"] == r.headers["x-request-id"]
    # ungültiger Schlüssel (zählt je Absender) und andere API zählen getrennt; /up bleibt erreichbar
    assert client.get("/probe/dinge/1", headers={"X-API-Key": "anderer"}).status_code == 401
    assert client.get("/andere/x", headers=kopf).status_code == 404
    assert client.get("/up").status_code == 200
    zeit[0] += 60
    assert client.get("/probe/dinge/1", headers=kopf).status_code == 200


def test_limit_aus_umgebung() -> None:
    assert vertrag.limit_aus_umgebung({}) == 120
    assert vertrag.limit_aus_umgebung({"CONNECTORS_LIMIT_PRO_MINUTE": "0"}) == 0
    assert vertrag.limit_aus_umgebung({"CONNECTORS_LIMIT_PRO_MINUTE": " 30 "}) == 30
    assert vertrag.limit_aus_umgebung({"CONNECTORS_LIMIT_PRO_MINUTE": "viel"}) == 120, "ein Tippfehler hebt das Limit nicht auf"
    assert vertrag.limit_aus_umgebung({"CONNECTORS_LIMIT_PRO_MINUTE": "-5"}) == 120
    assert vertrag.limit_aus_umgebung({"CONNECTORS_LIMIT_PRO_MINUTE": ""}) == 120


def test_abruflimit_auch_fuer_einzeln_gestartete_api(monkeypatch) -> None:
    """#298: Die Kennung ist die API selbst; wechselnde Pfade öffnen kein neues Kontingent."""
    monkeypatch.setenv("CONNECTORS_LIMIT_PRO_MINUTE", "2")
    monkeypatch.setenv("PROBE_API_KEY", "richtig")
    monkeypatch.setattr(vertrag.time, "time", lambda: 600.0)
    client = TestClient(_api())
    kopf = {"X-API-Key": "richtig"}
    assert [client.get(p, headers=kopf).status_code for p in ("/dinge/1", "/konflikt", "/text")] == [200, 409, 429]
    assert client.get("/dinge/1").status_code == 401, "ohne gültigen Schlüssel zählt der Absender"
    assert client.get("/up").status_code == 200


def test_eingebundene_api_zaehlt_nicht_doppelt(monkeypatch) -> None:
    monkeypatch.setenv("CONNECTORS_LIMIT_PRO_MINUTE", "2")
    monkeypatch.setenv("PROBE_API_KEY", "richtig")
    api = _api()
    monkeypatch.setenv("CONNECTORS_LIMIT_PRO_MINUTE", "4")
    monkeypatch.setattr(vertrag.time, "time", lambda: 600.0)
    server = FastAPI()
    server.mount("/probe", api)
    vertrag.einrichten(server, "connectors", health=False)
    client = TestClient(server, headers={"X-API-Key": "richtig"})
    assert [client.get("/probe/dinge/1").status_code for _ in range(5)] == [200, 200, 200, 200, 429]


def test_abruflimit_begrenzt_die_zahl_der_kennungen() -> None:
    limit = vertrag.Abruflimit(1, uhr=lambda: 0.0)
    limit.HOECHSTENS = 2
    assert limit.pruefen("a") == 0 and limit.pruefen("b") == 0
    assert limit.pruefen("c") == 0, "erste weitere Kennung zählt im gemeinsamen Zähler"
    assert limit.pruefen("d") == 60, "weitere teilen sich den Zähler"
    assert len(limit.zaehler) == 3


def test_allgemeine_meldung_nach_aussen_einzelheiten_nur_im_protokoll(caplog) -> None:
    """#264–#278: Texte des Fremdsystems und unerwartete Fehler verlassen die API nicht."""
    app = FastAPI()

    @app.get("/x")
    def x():  # synchron: läuft im Arbeits-Thread, die request_id muss dort ankommen
        try:
            raise RuntimeError("Transfer fehlgeschlagen:  Muster Beispiel,\n intern-7")
        except RuntimeError as e:
            raise HTTPException(409, vertrag.allgemein(409, e, "transfer"))

    client = TestClient(vertrag.einrichten(app, "probe", "1.0.0"))
    with caplog.at_level(logging.WARNING, logger="connectors.anfrage"):
        r = client.get("/x", headers={"X-Request-Id": "abcdef123456"})
    assert r.status_code == 409
    assert "Muster" not in r.text and "intern-7" not in r.text
    assert r.json()["detail"].startswith(vertrag.ALLGEMEIN[409])
    assert r.json()["request_id"] == "abcdef123456"
    zeile = next(m for m in caplog.messages if "Fehler 409" in m)
    assert zeile == "abcdef123456 Fehler 409 transfer RuntimeError"  # #259: Vorgabe ohne Text
    assert vertrag.allgemein(418, "x").startswith(vertrag.ALLGEMEIN[500])


def test_fehlertext_nur_mit_schalter(monkeypatch, caplog) -> None:
    """#259: Der maskierte Text steht nur mit gültigem Ablaufdatum im Schalter im Protokoll."""
    fehler = RuntimeError("HTTP 500: Muster Beispiel 4711123")
    with caplog.at_level(logging.WARNING, logger="connectors.anfrage"):
        monkeypatch.delenv(vertrag.SCHALTER_FEHLERTEXT, raising=False)
        vertrag.allgemein(502, fehler, "probe")
        monkeypatch.setenv(vertrag.SCHALTER_FEHLERTEXT, vertrag._heute().isoformat())
        vertrag.allgemein(502, fehler, "probe")
    aus, an = caplog.messages[-2:]
    assert aus.endswith("Fehler 502 probe RuntimeError") and "Muster" not in aus
    assert an.endswith("RuntimeError: HTTP 500: Muster Beispiel ‹zahl›")


def test_schalter_ist_technisch_befristet(monkeypatch, caplog) -> None:
    """#291: Der Schalter trägt ein Ablaufdatum, höchstens sieben Tage voraus; ``1`` schaltet nichts ein."""
    heute = date(2026, 12, 18)
    for wert, erwartet in (("2026-12-18", True), ("2026-12-25", True), ("2026-12-26", False), ("2026-12-17", False),
                           ("1", False), ("true", False), ("2026-13-40", False), ("", False)):
        monkeypatch.setenv(vertrag.SCHALTER_FEHLERTEXT, wert)
        assert (vertrag.fehlertext_bis(heute) is not None) is erwartet, wert
    with caplog.at_level(logging.WARNING, logger="connectors.anfrage"):
        monkeypatch.setenv(vertrag.SCHALTER_FEHLERTEXT, "1")
        vertrag.einrichten(FastAPI(), "probe")
        monkeypatch.setenv(vertrag.SCHALTER_FEHLERTEXT, (vertrag._heute() + timedelta(days=2)).isoformat())
        vertrag.einrichten(FastAPI(), "probe")
    assert "wirkt nicht" in caplog.messages[-2] and "gilt bis und mit" in caplog.messages[-1]


def test_pfad_an_das_fremdsystem_als_muster() -> None:
    assert vertrag.ohne_werte("documents/0f8fad5b-d9cb-469f-a165-70867728950e/signees/42?x=1") == \
        "documents/{id}/signees/{id}"
    assert vertrag.ohne_werte("users/AbCdEf0123456789xyz/status") == "users/{id}/status"
    assert vertrag.ohne_werte("api/v1/documents") == "api/v1/documents"
    assert vertrag.ohne_werte("users/max.muster@schule.example/AB12/a%20b") == "users/{id}/{id}/{id}"


def test_unerwarteter_fehler_ohne_text_im_protokoll(monkeypatch, caplog) -> None:
    """#259: Eine unbehandelte Ausnahme erreicht uvicorn nicht; im Protokoll stehen Art und Stelle, kein Text."""
    monkeypatch.delenv(vertrag.SCHALTER_FEHLERTEXT, raising=False)
    app = FastAPI()

    @app.get("/dinge/{nr}")
    def ding(nr: int):
        raise RuntimeError("https://fremd.example/personen/4711 Muster Beispiel")

    client = TestClient(vertrag.einrichten(app, "probe", "1.0.0"), raise_server_exceptions=False)
    with caplog.at_level(logging.INFO, logger="connectors.anfrage"):
        r = client.get("/dinge/7")
    assert r.status_code == 500 and "Muster" not in r.text
    text = "\n".join(caplog.messages)
    assert "Fehler 500 /dinge/{nr} RuntimeError" in text and "test_vertrag.py" in text
    assert "fremd.example" not in text.replace('raise RuntimeError("https://fremd.example', "")
    assert caplog.messages[-1].endswith("GET /dinge/{nr} 500")


@pytest.mark.parametrize(("fehler", "status"), [
    (httpx.ReadTimeout("https://fremd.example/4711"), 504),
    (httpx.ConnectError("https://fremd.example/4711"), 503),
    (httpx.RemoteProtocolError("https://fremd.example/4711"), 502),
    (ausgehend.UnerwarteteAntwort("JSON-Objekt erwartet, erhalten: list"), 502),
    (json.JSONDecodeError("Muster Beispiel", "x", 0), 502),
    (KeyError("eigener Fehler"), 500),
])
def test_stoerung_am_fremdsystem_ist_kein_interner_fehler(fehler: Exception, status: int) -> None:
    """#317: Zu langsam, nicht erreichbar oder unlesbar ist 502 bis 504; 500 bleibt für Fehler im Connector."""
    app = FastAPI()

    @app.get("/ding")
    def ding():
        raise fehler

    r = TestClient(vertrag.einrichten(app, "probe", "1.0.0"), raise_server_exceptions=False).get("/ding")
    assert r.status_code == status == r.json()["status"] and r.json()["detail"] == vertrag.ALLGEMEIN[status]
    assert "fremd.example" not in r.text and "Muster" not in r.text


@pytest.mark.parametrize("roh", [
    "Client error '401' for url 'https://fremd.example/state?token=GEHEIM&x=1'", "Authorization: Bearer GEHEIM-1",
    "Token eyJGEHEIM.eyJGEHEIM.abc abgelehnt", "Sitzung eks_GEHEIM", "Schlüssel GEHEIM0a1b2c3d4e5f6g7h8i9j0k ungültig"])
def test_protokolltext_ohne_token(roh: str) -> None:
    assert "GEHEIM" not in vertrag.maskiert(roh)


def test_absender_fasst_ipv6_netze_zusammen() -> None:
    a = vertrag.absender
    assert a("2001:db8:1:2::1") == a("2001:db8:1:2:ffff::9") != a("2001:db8:1:3::1")
    assert a("::ffff:192.0.2.7") == a("192.0.2.7") == "192.0.2.7" != a("192.0.2.8")
    assert a("testclient") == "testclient" and a(None) == "?"


def test_protokolltext_ist_maskiert_und_gekuerzt() -> None:
    """Auflage Datenschutz: Kennungen von Personen gehen nicht im Klartext ins Protokoll."""
    roh = ("Person 4711123 max.muster@schule.example  geb. 01.02.2010 / 2010-02-01, AHV 756.1234.5678.97, "
           "Objekt 0f8fad5b-d9cb-469f-a165-70867728950e " + "x" * 400)
    aus = vertrag.maskiert(roh)
    for wert in ("4711123", "max.muster", "01.02.2010", "2010-02-01", "756.1234", "0f8fad5b"):
        assert wert not in aus
    assert "‹email›" in aus and "‹ahv›" in aus and "‹guid›" in aus and "‹datum›" in aus and "‹zahl›" in aus
    assert len(aus) == vertrag.PROTOKOLL_LAENGE
