"""Tests gegen ein nachgebautes ClickTime (httpx MockTransport), ohne Netzwerk und ohne Zugangsdaten.

Pfade, Methoden und Filter wie im Intranet-Plugin 0.16 (sek-intranet, plugins/Clicktime, gegen ClickTime live geprüft
bis 30.11.2026): Basis …/api/v3/customers/{kunde}, Token per Client Credentials am Keycloak (realm openapi),
Filter `filters=feld::OP::wert` mehrfach. Alle Werte erfunden.
"""
from __future__ import annotations

import logging

import httpx
import pytest

from clicktime_api import app as A
from shared.fremd_testhilfe import FakeFremd, alle_endpunkte, einrichten, lesen_schreibt_nicht, schreiben_gesperrt

BASIS = "/api/v3/customers/4711"
ENV = {"KUNDE": "4711", "CLIENT_ID": "eduksx-test", "CLIENT_SECRET": "geheim-1", "API_KEY": "k"}


@pytest.fixture
def fake():
    return FakeFremd(token_pfad="/protocol/openid-connect/token")


@pytest.fixture
def client(monkeypatch, fake):
    for k in ("SCHREIBEN", "LOESCHEN", "BASE_URL", "TOKEN_URL"):
        monkeypatch.delenv(A.PRAEFIX + k, raising=False)
    return einrichten(monkeypatch, A, ENV, fake)


def test_status_ohne_geheimnisse(client):
    r = client.get("/api/v1/status", headers={"X-API-Key": "k"})
    d = r.json()
    assert d["konfiguriert"] is True and d["schreiben"] is False and d["endpunkte"] == 52
    assert "geheim-1" not in r.text


def test_api_key_pflicht(client):
    assert client.get("/api/v1/departments").status_code == 401


def test_nicht_eingerichtet(monkeypatch, fake):
    for k in ("KUNDE", "BASE_URL"):
        monkeypatch.delenv(A.PRAEFIX + k, raising=False)
    c = einrichten(monkeypatch, A, {"API_KEY": "k"}, fake)
    r = c.get("/api/v1/departments", headers={"X-API-Key": "k"})
    assert r.status_code == 501 and "CLICKTIME_KUNDE" in r.text
    assert fake.aufrufe == []


def test_token_und_filter(client, fake):
    r = client.get("/api/v1/bookings?filters=date::GE::2026-11-01|date::LE::2026-11-30&filters=employee_no::IN::1,2",
                   headers={"X-API-Key": "k"})
    assert r.status_code == 200
    req = fake.fachaufrufe()[-1]
    assert req.url.path == BASIS + "/entries"
    assert req.url.params.get_list("filters") == ["date::GE::2026-11-01", "date::LE::2026-11-30",
                                                  "employee_no::IN::1,2"]
    assert req.headers["Authorization"] == "Bearer tok-1"
    tok = fake.aufrufe[0]
    assert tok.url.host == "login.clicktime.ch" and b"grant_type=client_credentials" in tok.content
    client.get("/api/v1/departments", headers={"X-API-Key": "k"})
    assert fake.token_abrufe == 1  # Token wird wiederverwendet


def test_token_abgelaufen_einmal_neu(client, fake):
    client.get("/api/v1/departments", headers={"X-API-Key": "k"})
    fake.abgelaufen = True
    assert client.get("/api/v1/departments", headers={"X-API-Key": "k"}).status_code == 200
    assert fake.token_abrufe == 2


def test_lesen_schreibt_nicht(client, fake):
    assert lesen_schreibt_nicht(client, A.ENDPUNKTE, fake) == 26


def test_schreiben_gesperrt_und_probelauf(client, fake):
    schreiben_gesperrt(client, A.ENDPUNKTE, fake)


def test_alle_endpunkte(monkeypatch, client, fake):
    monkeypatch.setenv(A.PRAEFIX + "SCHREIBEN", "1")
    monkeypatch.setenv(A.PRAEFIX + "LOESCHEN", "1")
    alle_endpunkte(client, A.ENDPUNKTE, fake, BASIS)


def test_loeschen_braucht_eigenen_schalter(monkeypatch, client, fake):
    monkeypatch.setenv(A.PRAEFIX + "SCHREIBEN", "1")
    r = client.delete("/api/v1/bookings/123", headers={"X-API-Key": "k"})
    assert r.status_code == 403 and "LOESCHEN" in r.text
    assert fake.fachaufrufe() == []


def test_fehler_von_clicktime(client, fake):
    fake.antwort = lambda req: httpx.Response(400, json={"message": "Filter ungültig"})
    r = client.get("/api/v1/employees?filters=x::EQ::1", headers={"X-API-Key": "k"})
    assert r.status_code == 400 and "Filter ungültig" in r.text
    fake.antwort = lambda req: httpx.Response(404, json={})
    assert client.get("/api/v1/employees/99", headers={"X-API-Key": "k"}).status_code == 404


def test_protokoll_ohne_personendaten(client, fake, caplog):
    caplog.set_level(logging.INFO, logger="clicktime_api")
    client.get("/api/v1/employees/4242?", headers={"X-API-Key": "k"})
    client.get("/api/v1/employees?filters=last_name::LIKE::Muster", headers={"X-API-Key": "k"})
    text = caplog.text
    assert "4242" not in text and "Muster" not in text and "geheim-1" not in text and "tok-1" not in text
    assert "GET /employees/{employee_no} → 200" in text


def test_ungueltiger_pfadparameter(client, fake):
    assert client.get("/api/v1/employees/..", headers={"X-API-Key": "k"}).status_code in (400, 404)
    assert fake.fachaufrufe() == []
