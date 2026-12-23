"""Tests gegen einen nachgebauten LMVZ-Shop und LMVZ Digital (httpx MockTransport), ohne Netzwerk.

Pfade wie im Intranet-Plugin «LMVZ» 0.2 (sek-intranet, plugins/Lmvz; LMVZ Digital aus einer Aufzeichnung mit dem
API-Recorder, Oktober 2026). Shop ohne Anmeldung, LMVZ Digital mit Token in «Authorization». Alle Werte erfunden.
"""
from __future__ import annotations

import httpx
import pytest

from lmvz_api import app as A
from shared.fremd_testhilfe import FakeFremd, alle_endpunkte, einrichten, lesen_schreibt_nicht, schreiben_gesperrt

ENV = {"DIGITAL_TOKEN": "tok-lmvz-5", "API_KEY": "k"}
K = {"X-API-Key": "k"}


@pytest.fixture
def fake():
    return FakeFremd(token_pfad="/gibt-es-nicht")


@pytest.fixture
def client(monkeypatch, fake):
    for k in ("SCHREIBEN", "SHOP_URL", "DIGITAL_URL"):
        monkeypatch.delenv(A.PRAEFIX + k, raising=False)
    return einrichten(monkeypatch, A, ENV, fake)


def test_token_nur_an_digital(client, fake):
    fake.antwort = lambda req: httpx.Response(200, text="<html>Shop</html>", headers={"content-type": "text/html"}) \
        if req.url.host == "shop.lmvz.ch" else None
    r = client.get("/api/v1/shop/articles/New-Inspiration/New-Inspiration-3-Workbook-7334", headers=K)
    assert r.status_code == 200 and "Shop" in r.text and r.headers["content-type"].startswith("text/html")
    shop = fake.fachaufrufe()[-1]
    assert shop.url.path == "/de/Katalog/New-Inspiration/New-Inspiration-3-Workbook-7334.html"
    assert "Authorization" not in shop.headers
    client.get("/api/v1/digital/school/4711", headers=K)
    dig = fake.fachaufrufe()[-1]
    assert dig.url.host == "digital.lmvz.ch" and dig.headers["Authorization"] == "Bearer tok-lmvz-5"


def test_shop_ohne_token(monkeypatch, fake):
    monkeypatch.delenv(A.PRAEFIX + "DIGITAL_TOKEN", raising=False)
    c = einrichten(monkeypatch, A, {"API_KEY": "k"}, fake)
    assert c.get("/api/v1/shop", headers=K).status_code == 200
    r = c.get("/api/v1/digital/school/4711", headers=K)
    assert r.status_code == 401 and "LMVZ_DIGITAL_TOKEN" in r.text


def test_lesen_schreibt_nicht(client, fake):
    assert lesen_schreibt_nicht(client, A.ENDPUNKTE, fake) == 15


def test_schreiben_gesperrt(client, fake):
    schreiben_gesperrt(client, A.ENDPUNKTE, fake)


def test_alle_endpunkte(monkeypatch, client, fake):
    monkeypatch.setenv(A.PRAEFIX + "SCHREIBEN", "1")
    alle_endpunkte(client, A.ENDPUNKTE, fake)


def test_passwort_funktion_gilt_als_schreibend():
    """Zweck unklar (keine Doku): Teil des Umfangs, aber nie versehentlich auslösbar."""
    [e] = [e for e in A.ENDPUNKTE if "password" in e["fremd"]]
    assert e["effect"] == "write" and e["danger"]
