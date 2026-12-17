"""Tests gegen eine nachgebaute ePost/KLARA-Plattform (httpx MockTransport), ohne Netzwerk und ohne Zugangsdaten.

Pfade und Anmeldung wie im Intranet-Plugin «ePost» 0.3 (sek-intranet, plugins/Epost, Prototyp): Password-Grant an
{base}/core/latest/token mit tenant_id und company_id, alternativ API-Schlüssel in X-API-KEY. Vorgabe ist die
Testumgebung der Post. Alle Werte erfunden; es wird nichts versendet.
"""
from __future__ import annotations

import pytest

from epost_api import app as A
from shared.fremd_testhilfe import FakeFremd, alle_endpunkte, einrichten, lesen_schreibt_nicht, schreiben_gesperrt

ENV = {"BENUTZER": "dienst@sekbuelach.example", "PASSWORT": "geheim-4", "MANDANT": "t-1", "FIRMA": "c-1",
       "API_KEY": "k"}
K = {"X-API-Key": "k"}


@pytest.fixture
def fake():
    return FakeFremd(token_pfad="/core/latest/token")


@pytest.fixture
def client(monkeypatch, fake):
    for k in ("SCHREIBEN", "LOESCHEN", "VERSAND", "BASE_URL", "API_SCHLUESSEL"):
        monkeypatch.delenv(A.PRAEFIX + k, raising=False)
    return einrichten(monkeypatch, A, ENV, fake)


def test_testumgebung_und_password_grant(client, fake):
    assert client.get("/api/v1/letters/inbox/count", headers=K).status_code == 200
    tok = fake.aufrufe[0]
    assert str(tok.url) == "https://api-test.klara-epost.tech/core/latest/token"
    assert b"grant_type=password" in tok.content and b"tenant_id=t-1" in tok.content and b"company_id=c-1" in tok.content
    assert fake.fachaufrufe()[-1].url.path == "/epost/v2/letters/inbox/count"


def test_api_schluessel_statt_anmeldung(monkeypatch, fake):
    c = einrichten(monkeypatch, A, {"API_SCHLUESSEL": "ak-77", "API_KEY": "k"}, fake)
    for k in ("BENUTZER", "PASSWORT", "MANDANT", "FIRMA"):
        monkeypatch.delenv(A.PRAEFIX + k, raising=False)
    A.fa.zuruecksetzen()
    assert c.get("/api/v1/letters", headers=K).status_code == 200
    assert fake.token_abrufe == 0 and fake.fachaufrufe()[-1].headers["X-API-KEY"] == "ak-77"


def test_lesen_schreibt_nicht(client, fake):
    assert lesen_schreibt_nicht(client, A.ENDPUNKTE, fake) == 22


def test_schreiben_gesperrt(client, fake):
    schreiben_gesperrt(client, A.ENDPUNKTE, fake)


def test_versand_braucht_eigenen_schalter(monkeypatch, client, fake):
    monkeypatch.setenv(A.PRAEFIX + "SCHREIBEN", "1")
    for pfad in ("/api/v1/delivery", "/api/v1/synchronous-delivery", "/api/v1/single-document-delivery"):
        r = client.post(pfad, files={"datei": ("brief.pdf", b"%PDF", "application/pdf")}, headers=K)
        assert r.status_code == 403 and "EPOST_VERSAND" in r.text
    assert fake.fachaufrufe() == []


def test_alle_endpunkte(monkeypatch, client, fake):
    for k in ("SCHREIBEN", "LOESCHEN", "VERSAND"):
        monkeypatch.setenv(A.PRAEFIX + k, "1")
    alle_endpunkte(client, A.ENDPUNKTE, fake)
