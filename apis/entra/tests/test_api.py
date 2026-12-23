"""Tests gegen ein nachgebautes Microsoft Graph (httpx MockTransport), ohne Netzwerk und ohne Zugangsdaten.

Pfade und Anmeldung wie im Intranet-Plugin «Microsoft 365 / Entra ID» 1.0 (sek-intranet, plugins/Entra):
Client Credentials an login.microsoftonline.com/{tenant}/oauth2/v2.0/token mit Scope graph/.default, Basis
https://graph.microsoft.com/v1.0. Alle Werte erfunden.
"""
from __future__ import annotations

import logging

import pytest

from entra_api import app as A
from shared.fremd_testhilfe import FakeFremd, alle_endpunkte, einrichten, lesen_schreibt_nicht, schreiben_gesperrt

ENV = {"TENANT_ID": "00000000-0000-4000-8000-000000000001", "CLIENT_ID": "app-1", "CLIENT_SECRET": "geheim-2",
       "API_KEY": "k"}
OBJ = "https://graph.microsoft.com/v1.0/directoryObjects/11111111-2222-4333-8444-555555555555"
K = {"X-API-Key": "k"}


@pytest.fixture
def fake():
    return FakeFremd(token_pfad="/oauth2/v2.0/token")


@pytest.fixture
def client(monkeypatch, fake):
    for k in ("SCHREIBEN", "LOESCHEN", "BASE_URL"):
        monkeypatch.delenv(A.PRAEFIX + k, raising=False)
    return einrichten(monkeypatch, A, ENV, fake)


def test_status(client):
    d = client.get("/api/v1/status", headers=K).json()
    assert d["konfiguriert"] is True and d["endpunkte"] == 10 and "geheim-2" not in str(d)


def test_tenant_fehlt(monkeypatch, fake):
    monkeypatch.delenv(A.PRAEFIX + "TENANT_ID", raising=False)
    c = einrichten(monkeypatch, A, {"CLIENT_ID": "a", "CLIENT_SECRET": "b", "API_KEY": "k"}, fake)
    monkeypatch.delenv(A.PRAEFIX + "TENANT_ID", raising=False)
    A.fa.zuruecksetzen()
    r = c.get("/api/v1/organization", headers=K)
    assert r.status_code == 501 and "ENTRA_TENANT_ID" in r.text


def test_token_mit_scope_und_odata_parameter(client, fake):
    r = client.get("/api/v1/users?$select=displayName,mail&$top=5&$filter=startswith(displayName,'Lea')", headers=K)
    assert r.status_code == 200
    tok = fake.aufrufe[0]
    assert tok.url.host == "login.microsoftonline.com" and ENV["TENANT_ID"] in tok.url.path
    assert b"scope=https%3A%2F%2Fgraph.microsoft.com%2F.default" in tok.content
    req = fake.fachaufrufe()[-1]
    assert req.url.host == "graph.microsoft.com" and req.url.path == "/v1.0/users"
    assert req.url.params["$top"] == "5" and req.url.params["$select"] == "displayName,mail"


def test_lesen_schreibt_nicht(client, fake):
    assert lesen_schreibt_nicht(client, A.ENDPUNKTE, fake) == 7


def test_schreiben_gesperrt(client, fake):
    schreiben_gesperrt(client, A.ENDPUNKTE, fake)


def test_alle_endpunkte(monkeypatch, client, fake):
    monkeypatch.setenv(A.PRAEFIX + "SCHREIBEN", "1")
    alle_endpunkte(client, A.ENDPUNKTE, fake, "/v1.0", bodies={"group-add-member": {"@odata.id": OBJ}})


def test_mitglied_nur_verzeichnisobjekt(monkeypatch, client, fake):
    monkeypatch.setenv(A.PRAEFIX + "SCHREIBEN", "1")
    for falsch in ({}, {"@odata.id": "https://boese.example/x"}, {"@odata.id": OBJ + "/../x"}):
        assert client.post("/api/v1/groups/g1/members", json=falsch, headers=K).status_code == 400
    assert fake.fachaufrufe() == []
    r = client.post("/api/v1/groups/g1/members", json={"@odata.id": OBJ}, headers=K)
    assert r.status_code == 200 and fake.fachaufrufe()[-1].url.path == "/v1.0/groups/g1/members/$ref"


def test_protokoll_ohne_personendaten(client, caplog):
    caplog.set_level(logging.INFO, logger="entra_api")
    client.get("/api/v1/users/lea.muster@sekbuelach.example", headers=K)
    assert "lea.muster" not in caplog.text and "GET /users/{id} → 200" in caplog.text
