"""Tests gegen ein nachgebautes Fremdsystem (httpx MockTransport), ohne Netzwerk. Alle Werte erfunden."""
from __future__ import annotations

import pytest

from glossary_api import app as A
from shared.fremd_testhilfe import FakeFremd, alle_endpunkte, einrichten, lesen_schreibt_nicht, schreiben_gesperrt

ENV = {"API_KEY": "k", "TOKEN": "gls_erfunden"}
K = {"X-API-Key": "k"}


@pytest.fixture
def fake():
    return FakeFremd(token_pfad="/gibt-es-nicht")


@pytest.fixture
def client(monkeypatch, fake):
    for k in ("SCHREIBEN", "BASE_URL", "TOKEN"):
        monkeypatch.delenv(A.PRAEFIX + k, raising=False)
    return einrichten(monkeypatch, A, ENV, fake)


def test_ohne_api_key(client, fake):
    assert client.get("/api/v1/status").status_code == 401
    assert client.get("/api/v1/status", headers=K).json()["konfiguriert"] is True
    assert fake.aufrufe == []


def test_lesen_schreibt_nicht(client, fake):
    assert lesen_schreibt_nicht(client, A.ENDPUNKTE, fake) == 13


def test_schreiben_gesperrt(client, fake):
    schreiben_gesperrt(client, A.ENDPUNKTE, fake)


def test_alle_endpunkte(monkeypatch, client, fake):
    monkeypatch.setenv(A.PRAEFIX + "SCHREIBEN", "1")
    alle_endpunkte(client, A.ENDPUNKTE, fake)


def test_token_geht_mit(client, fake):
    client.get("/api/v1/entry", headers=K)
    assert fake.fachaufrufe()[-1].headers["Authorization"] == "Bearer " + ENV["TOKEN"]


def test_lesen_ohne_token(monkeypatch, fake):
    monkeypatch.delenv(A.PRAEFIX + "TOKEN", raising=False)
    c = einrichten(monkeypatch, A, {"API_KEY": "k"}, fake)
    assert c.get("/api/v1/terms?q=VSA", headers=K).status_code == 200
    assert "Authorization" not in fake.fachaufrufe()[-1].headers
