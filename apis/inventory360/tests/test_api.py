"""Tests gegen ein nachgebautes Inventory360 (httpx MockTransport), ohne Netzwerk und ohne Zugangsdaten.

Pfade und Anmeldung wie im Intranet-Plugin «Inventory360» 1.1 (sek-intranet, plugins/Inventory360): API 2.0 unter
{base}/api/2.0, Token unverändert in der Kopfzeile «Authorization» (laut Referenz ohne «Bearer»). Alle Werte erfunden.
"""
from __future__ import annotations

import pytest

from inventory360_api import app as A
from shared.fremd_testhilfe import FakeFremd, alle_endpunkte, einrichten, lesen_schreibt_nicht, schreiben_gesperrt

ENV = {"BASE_URL": "https://schule.inventory360.test", "TOKEN": "tok-inv-9", "API_KEY": "k"}
K = {"X-API-Key": "k"}


@pytest.fixture
def fake():
    return FakeFremd(token_pfad="/gibt-es-nicht")


@pytest.fixture
def client(monkeypatch, fake):
    for k in ("SCHREIBEN", "TOKEN_KOPFZEILE", "TOKEN_PRAEFIX"):
        monkeypatch.delenv(A.PRAEFIX + k, raising=False)
    return einrichten(monkeypatch, A, ENV, fake)


def test_token_ohne_bearer(client, fake):
    assert client.get("/api/v1/hardware?search=Beamer", headers=K).status_code == 200
    req = fake.fachaufrufe()[-1]
    assert req.headers["Authorization"] == "tok-inv-9" and req.url.path == "/api/2.0/assets/hardware"


def test_token_mit_praefix(monkeypatch, client, fake):
    monkeypatch.setenv(A.PRAEFIX + "TOKEN_PRAEFIX", "Bearer")
    A.fa.zuruecksetzen()
    client.get("/api/v1/sites", headers=K)
    assert fake.fachaufrufe()[-1].headers["Authorization"] == "Bearer tok-inv-9"


def test_ohne_token_501(monkeypatch, fake):
    monkeypatch.delenv(A.PRAEFIX + "TOKEN", raising=False)
    c = einrichten(monkeypatch, A, {"BASE_URL": "https://x.test", "API_KEY": "k"}, fake)
    monkeypatch.delenv(A.PRAEFIX + "TOKEN", raising=False)
    A.fa.zuruecksetzen()
    r = c.get("/api/v1/hardware", headers=K)
    assert r.status_code == 501 and "INVENTORY360_TOKEN" in r.text


def test_lesen_schreibt_nicht(client, fake):
    assert lesen_schreibt_nicht(client, A.ENDPUNKTE, fake) == 39


def test_schreiben_gesperrt(client, fake):
    schreiben_gesperrt(client, A.ENDPUNKTE, fake)


def test_alle_endpunkte(monkeypatch, client, fake):
    monkeypatch.setenv(A.PRAEFIX + "SCHREIBEN", "1")
    alle_endpunkte(client, A.ENDPUNKTE, fake)


def test_email_im_pfad_kodiert(client, fake):
    assert client.get("/api/v1/users/by-email/lea.muster@sekbuelach.example", headers=K).status_code == 200
    assert fake.fachaufrufe()[-1].url.path == "/api/2.0/users/byEmail/lea.muster@sekbuelach.example"
