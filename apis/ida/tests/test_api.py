"""Tests gegen ein nachgebautes Fremdsystem (httpx MockTransport), ohne Netzwerk. Alle Werte erfunden."""
from __future__ import annotations

import pytest

from ida_api import app as A
from shared.fremd_testhilfe import FakeFremd, alle_endpunkte, einrichten, lesen_schreibt_nicht, schreiben_gesperrt

ENV = {"API_KEY": "k", "BASE_URL": "https://ida.schule.example", "TOKEN": "tok-ida-1"}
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
    assert lesen_schreibt_nicht(client, A.ENDPUNKTE, fake) == 4


def test_schreiben_gesperrt(client, fake):
    schreiben_gesperrt(client, A.ENDPUNKTE, fake)


def test_alle_endpunkte(monkeypatch, client, fake):
    monkeypatch.setenv(A.PRAEFIX + "SCHREIBEN", "1")
    alle_endpunkte(client, A.ENDPUNKTE, fake)


def test_token_geht_mit(client, fake):
    client.get("/api/v1/reachable", headers=K)
    assert fake.fachaufrufe()[-1].headers["Authorization"] == "Bearer " + ENV["TOKEN"]
