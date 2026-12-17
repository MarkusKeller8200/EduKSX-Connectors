"""Tests gegen ein nachgebautes Jamf Pro (httpx MockTransport), ohne Netzwerk und ohne Zugangsdaten.

Pfade und Anmeldung wie im Intranet-Plugin «Jamf Pro» 1.0 (sek-intranet, plugins/Jamf): Client Credentials an
{base}/api/v1/oauth/token, Mobilgeräte über /api/v2/mobile-devices/detail mit RSQL-Filter. Alle Werte erfunden.
"""
from __future__ import annotations

import pytest

from jamf_api import app as A
from shared.fremd_testhilfe import FakeFremd, alle_endpunkte, einrichten, lesen_schreibt_nicht, schreiben_gesperrt

ENV = {"BASE_URL": "https://schule.jamf.test", "CLIENT_ID": "c", "CLIENT_SECRET": "geheim-3", "API_KEY": "k"}
K = {"X-API-Key": "k"}


@pytest.fixture
def fake():
    return FakeFremd(token_pfad="/api/v1/oauth/token")


@pytest.fixture
def client(monkeypatch, fake):
    for k in ("SCHREIBEN", "MDM_ERLAUBT", "TOKEN_PFAD"):
        monkeypatch.delenv(A.PRAEFIX + k, raising=False)
    return einrichten(monkeypatch, A, ENV, fake)


def test_token_relativ_zur_instanz(client, fake):
    r = client.get('/api/v1/mobile-devices?filter=emailAddress=="lea.muster@sekbuelach.example"', headers=K)
    assert r.status_code == 200
    assert str(fake.aufrufe[0].url) == "https://schule.jamf.test/api/v1/oauth/token"
    req = fake.fachaufrufe()[-1]
    assert req.url.params["section"] == "GENERAL" and req.url.params["page-size"] == "100"
    assert req.headers["Authorization"] == "Bearer tok-1"


def test_lesen_schreibt_nicht(client, fake):
    assert lesen_schreibt_nicht(client, A.ENDPUNKTE, fake) == 5


def test_schreiben_gesperrt(client, fake):
    schreiben_gesperrt(client, A.ENDPUNKTE, fake)


def test_alle_endpunkte(monkeypatch, client, fake):
    monkeypatch.setenv(A.PRAEFIX + "SCHREIBEN", "1")
    alle_endpunkte(client, A.ENDPUNKTE, fake)


@pytest.mark.parametrize("typ", ["ERASE_DEVICE", "DEVICE_LOCK", "CLEAR_PASSCODE", "", "RESTART_DEVICE"])
def test_gefaehrliche_mdm_befehle_gesperrt(monkeypatch, client, fake, typ):
    monkeypatch.setenv(A.PRAEFIX + "SCHREIBEN", "1")
    monkeypatch.setenv(A.PRAEFIX + "MDM_ERLAUBT", "DEVICE_INFORMATION,ERASE_DEVICE,DEVICE_LOCK")
    body = {"clientData": [{"managementId": "m-1"}], "commandData": {"commandType": typ}}
    assert client.post("/api/v1/mdm-commands", json=body, headers=K).status_code == 403
    assert fake.fachaufrufe() == []


def test_inventar_aktualisieren_erlaubt(monkeypatch, client, fake):
    monkeypatch.setenv(A.PRAEFIX + "SCHREIBEN", "1")
    body = {"clientData": [{"managementId": "m-1"}], "commandData": {"commandType": "DEVICE_INFORMATION"}}
    assert client.post("/api/v1/mdm-commands", json=body, headers=K).status_code == 200
    assert fake.fachaufrufe()[-1].url.path == "/api/v2/mdm/commands"
