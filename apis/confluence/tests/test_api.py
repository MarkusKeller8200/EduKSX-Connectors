"""Tests gegen ein nachgebautes Fremdsystem (httpx MockTransport), ohne Netzwerk. Alle Werte erfunden."""
from __future__ import annotations

import base64

import httpx
import pytest

from confluence_api import app as A
from shared.fremd_testhilfe import FakeFremd, alle_endpunkte, einrichten, lesen_schreibt_nicht, schreiben_gesperrt

ENV = {"API_KEY": "k", "SEITE": "schule", "BENUTZER": "lea@schule.example", "TOKEN": "tok-1"}
K = {"X-API-Key": "k"}
DATEI = "/api/v1/pages/12345/attachments/att1/content"


@pytest.fixture
def fake():
    return FakeFremd(token_pfad="/gibt-es-nicht")


@pytest.fixture
def client(monkeypatch, fake):
    for k in ("SCHREIBEN", "LOESCHEN"):
        monkeypatch.delenv(A.PRAEFIX + k, raising=False)
    return einrichten(monkeypatch, A, ENV, fake)


def test_ohne_api_key(client, fake):
    assert client.get("/api/v1/status").status_code == 401
    assert client.get("/api/v1/status", headers=K).json()["konfiguriert"] is True
    assert fake.aufrufe == []


def test_lesen_schreibt_nicht(client, fake):
    assert lesen_schreibt_nicht(client, A.ENDPUNKTE, fake) == sum(e["methode"] == "GET" for e in A.ENDPUNKTE)


def test_schreiben_gesperrt(client, fake):
    schreiben_gesperrt(client, A.ENDPUNKTE, fake)


def test_alle_endpunkte(monkeypatch, client, fake):
    monkeypatch.setenv(A.PRAEFIX + "SCHREIBEN", "1")
    monkeypatch.setenv(A.PRAEFIX + "LOESCHEN", "1")
    alle_endpunkte(client, A.ENDPUNKTE, fake)


def test_anmeldung_geht_nur_an_atlassian(monkeypatch, client, fake):
    client.get("/api/v1/spaces", headers=K)
    r = fake.fachaufrufe()[-1]
    assert r.url.host == "schule.atlassian.net"
    assert r.headers["Authorization"] == "Basic " + base64.b64encode(b"lea@schule.example:tok-1").decode()
    monkeypatch.setenv(A.PRAEFIX + "SEITE", "boese.example/x")
    A.fa.zuruecksetzen()
    assert client.get("/api/v1/spaces", headers=K).status_code == 501 and len(fake.aufrufe) == 1


def test_hochladen_mit_formularfeld_und_kopfzeile(monkeypatch, client, fake):
    monkeypatch.setenv(A.PRAEFIX + "SCHREIBEN", "1")
    r = client.post("/api/v1/pages/12345/attachments", headers=K, files={"datei": ("a.pdf", b"%PDF", "application/pdf")})
    assert r.status_code == 200
    gesendet = fake.fachaufrufe()[-1]
    assert gesendet.headers["X-Atlassian-Token"] == "nocheck"
    assert b'name="minorEdit"' in gesendet.content and b'name="file"; filename="a.pdf"' in gesendet.content


def test_herunterladen_folgt_der_umleitung_ohne_anmeldung(client, fake):
    def antwort(r: httpx.Request) -> httpx.Response | None:
        if r.url.path.endswith("/download"):
            return httpx.Response(302, headers={"location": "https://api.media.atlassian.com/file/1?token=t"})
        if r.url.host == "api.media.atlassian.com":
            return httpx.Response(200, content=b"%PDF", headers={"content-type": "application/pdf"})
        return None

    fake.antwort = antwort
    r = client.get(DATEI, headers=K)
    assert r.status_code == 200 and r.content == b"%PDF"
    assert "authorization" in fake.aufrufe[0].headers and "authorization" not in fake.aufrufe[1].headers


@pytest.mark.parametrize("ziel", ["https://boese.example/x", "http://api.media.atlassian.com/x",
                                  "https://atlassian.com.boese.example/x", "https://boeseatlassian.com/x"])
def test_herunterladen_folgt_keiner_fremden_umleitung(client, fake, ziel):
    fake.antwort = lambda r: httpx.Response(302, headers={"location": ziel})
    assert client.get(DATEI, headers=K).status_code == 502 and len(fake.aufrufe) == 1
