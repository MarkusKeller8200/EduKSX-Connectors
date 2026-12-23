"""Tests gegen ein nachgebautes Fremdsystem (httpx MockTransport), ohne Netzwerk. Alle Werte erfunden."""
from __future__ import annotations

import pytest

from sbb_api import app as A
from shared.fremd_testhilfe import FakeFremd, alle_endpunkte, einrichten, lesen_schreibt_nicht

ENV = {"API_KEY": "k"}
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
    assert lesen_schreibt_nicht(client, A.ENDPUNKTE, fake) == 6


def test_nur_lesend(client):
    assert all(e["methode"] == "GET" for e in A.ENDPUNKTE)


def test_alle_endpunkte(monkeypatch, client, fake):
    monkeypatch.setenv(A.PRAEFIX + "SCHREIBEN", "1")
    alle_endpunkte(client, A.ENDPUNKTE, fake)


def test_offene_daten_gehen_an_data_sbb(client, fake):
    client.get("/api/v1/open-data/haltestelle-haltekante/records?limit=1", headers=K)
    client.get("/api/v1/connections", params={"from": "Bülach", "to": "Zürich HB", "via": "Kloten|Oerlikon"}, headers=K)
    daten, fahrplan = fake.fachaufrufe()
    assert daten.url.host == "data.sbb.ch" and fahrplan.url.host == "transport.opendata.ch"
    assert fahrplan.url.params.get_list("via") == ["Kloten", "Oerlikon"]


def test_pflichtangaben(client, fake):
    assert client.get("/api/v1/connections?from=Bülach", headers=K).status_code == 422
    assert fake.fachaufrufe() == []
