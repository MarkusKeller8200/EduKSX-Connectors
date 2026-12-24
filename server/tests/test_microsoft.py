"""Anmeldung mit dem Microsoft-Konto (#326). Microsoft ist nachgestellt, alle Angaben sind erfunden."""
from __future__ import annotations

import base64
import hashlib
import json
import logging
import sys
import time
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from fastapi.testclient import TestClient

HIER = Path(__file__).resolve().parent
sys.path[:0] = [str(HIER), str(HIER.parent), str(HIER.parents[1])]
from dienst import anmeldung, app as dienst_app, microsoft  # noqa: E402
from test_dienst import Uhr, client, kopf, system, uhr  # noqa: E402, F401  (Fixtures)

APP, SCHULE = "11111111-2222-3333-4444-555555555555", "99999999-8888-7777-6666-555555555555"
WEG = "/api/v1/sessions/current/redirect"


class Microsoft:
    """Token-Endpunkt und Graph; prüft PKCE und gibt je Einlösung ein neues Token aus."""

    def __init__(self) -> None:
        self.abdruck = self.nonce = ""
        self.angaben: dict = {}
        self.anfragen: list[dict[str, str]] = []
        self.dauer = 3600
        self.graph_401 = 0

    def beginn(self, adresse: str) -> dict[str, str]:
        a = {k: v[0] for k, v in parse_qs(urlsplit(adresse).query).items()}
        self.abdruck, self.nonce = a["code_challenge"], a["nonce"]
        return a

    def __call__(self, r: httpx.Request) -> httpx.Response:
        if r.url.host == "login.microsoftonline.com":
            d = {k: v[0] for k, v in parse_qs(r.content.decode()).items()}
            self.anfragen.append({**d, "pfad": r.url.path})
            if d["grant_type"] == "authorization_code":
                pruefwert = base64.urlsafe_b64encode(hashlib.sha256(d["code_verifier"].encode()).digest()).rstrip(b"=").decode()
                if d["code"] != "richtiger-code" or pruefwert != self.abdruck:
                    return httpx.Response(400, json={"error": "invalid_grant"})
            elif d["refresh_token"] != f"erneuern-{len(self.anfragen) - 1}":
                return httpx.Response(400, json={"error": "invalid_grant"})
            inhalt = {"aud": APP, "tid": SCHULE, "iss": f"https://login.microsoftonline.com/{SCHULE}/v2.0",
                      "nonce": self.nonce, "exp": time.time() + 3600, **self.angaben}
            mitte = base64.urlsafe_b64encode(json.dumps(inhalt).encode()).rstrip(b"=").decode()
            n = len(self.anfragen)
            return httpx.Response(200, json={"access_token": f"graph-{n}", "refresh_token": f"erneuern-{n}",
                                             "expires_in": self.dauer, "id_token": f"kopf.{mitte}.signatur"})
        assert r.headers["authorization"] == f"Bearer graph-{len(self.anfragen)}"
        if self.graph_401:
            self.graph_401 -= 1
            return httpx.Response(401, json={})
        return httpx.Response(200, json={"value": [{"id": "1", "displayName": "Lea Muster", "accountEnabled": True}]})


@pytest.fixture
def ms(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> Microsoft:  # noqa: F811
    monkeypatch.setenv("DIENST_MICROSOFT_CLIENT_ID", APP)
    monkeypatch.setenv("DIENST_MICROSOFT_CLIENT_SECRET", "geheimnis-der-app")
    monkeypatch.setenv("DIENST_ADRESSE", "https://dienst.example")
    monkeypatch.setenv("DIENST_FREIGABEN", f"entra:{SCHULE}")
    m = Microsoft()
    system("entra", m)
    return m


def beginnen(client: TestClient, ms: Microsoft) -> tuple[dict[str, str], dict[str, str]]:  # noqa: F811
    r = client.post("/api/v1/sessions", json={"connector": "entra", "art": "microsoft", "zugang": {}})
    k = kopf(r)
    assert r.json()["status"] == "weiterleitung_erforderlich"
    return k, ms.beginn(r.json()["weiterleitung"])


def test_ganzer_ablauf(client, ms, caplog):  # noqa: F811
    caplog.set_level(logging.DEBUG)
    k, a = beginnen(client, ms)
    assert (a["response_mode"], a["code_challenge_method"], a["redirect_uri"]) == \
        ("fragment", "S256", "https://dienst.example/anmeldung/microsoft")
    assert client.get("/api/v1/services/users", headers=k).status_code == 401  # noch nicht angemeldet
    r = client.post(WEG, headers=k, json={"code": "richtiger-code", "zustand": a["state"]})
    assert (r.status_code, r.json()["status"]) == (200, "angemeldet")
    assert "graph-" not in r.text and "erneuern" not in r.text
    assert client.get("/api/v1/services/users", headers=k).json()["personen"][0]["anzeige"] == "Lea Muster"
    assert client.delete("/api/v1/sessions/current", headers=k).status_code == 204
    assert client.get("/api/v1/services/users", headers=k).status_code == 401
    for geheim in ("richtiger-code", "geheimnis-der-app", "graph-1", "erneuern-1", a["state"]):
        assert geheim not in caplog.text


def test_token_wird_erneuert_und_mit_der_sitzung_verworfen(client, ms):  # noqa: F811
    k, a = beginnen(client, ms)
    client.post(WEG, headers=k, json={"code": "richtiger-code", "zustand": a["state"]})
    ms.graph_401 = 1
    assert client.get("/api/v1/services/users", headers=k).status_code == 200
    letzte = ms.anfragen[-1]
    assert (letzte["grant_type"], letzte["refresh_token"], letzte["client_secret"]) == ("refresh_token", "erneuern-1", "geheimnis-der-app")
    assert letzte["pfad"] == f"/{SCHULE}/oauth2/v2.0/token"
    ms.graph_401 = 1
    assert client.get("/api/v1/services/users", headers=k).status_code == 200  # auch das neue Refresh-Token zählt


def test_ohne_geheimnis_als_oeffentlicher_client(client, ms, monkeypatch):  # noqa: F811
    monkeypatch.delenv("DIENST_MICROSOFT_CLIENT_SECRET")
    k, a = beginnen(client, ms)
    assert client.post(WEG, headers=k, json={"code": "richtiger-code", "zustand": a["state"]}).status_code == 200
    ms.graph_401 = 1
    assert client.get("/api/v1/services/users", headers=k).status_code == 200
    assert len(ms.anfragen) == 2 and not any("client_secret" in x for x in ms.anfragen)


def test_nicht_freigegebene_schule(client, ms):  # noqa: F811
    andere = SCHULE.replace("9", "8")
    ms.angaben = {"tid": andere, "iss": f"https://login.microsoftonline.com/{andere}/v2.0"}
    k, a = beginnen(client, ms)
    r = client.post(WEG, headers=k, json={"code": "richtiger-code", "zustand": a["state"]})
    assert r.status_code == 403 and "freigegeben" in r.text
    assert client.get("/api/v1/sessions/current", headers=k).status_code == 401


@pytest.mark.parametrize("angaben", [{"aud": SCHULE}, {"nonce": "fremd"}, {"tid": "common"}, {"exp": 1},
                                     {"iss": "https://login.microsoftonline.com/fremd/v2.0"}])
def test_id_token_passt_nicht(client, ms, angaben):  # noqa: F811
    ms.angaben = angaben
    k, a = beginnen(client, ms)
    assert client.post(WEG, headers=k, json={"code": "richtiger-code", "zustand": a["state"]}).status_code == 401
    assert client.get("/api/v1/sessions/current", headers=k).status_code == 401


def test_code_nur_fuer_die_eigene_sitzung(client, ms):  # noqa: F811
    k1, _ = beginnen(client, ms)
    _, a2 = beginnen(client, ms)
    assert client.post(WEG, headers=k1, json={"code": "richtiger-code", "zustand": a2["state"]}).status_code == 400
    assert not ms.anfragen  # Microsoft wird gar nicht gefragt
    assert client.post(WEG, json={"code": "richtiger-code", "zustand": a2["state"]}).status_code == 401


def test_falscher_code_und_zweites_einloesen(client, ms):  # noqa: F811
    k, a = beginnen(client, ms)
    assert client.post(WEG, headers=k, json={"code": "falsch", "zustand": a["state"]}).status_code == 401
    k, a = beginnen(client, ms)
    koerper = {"code": "richtiger-code", "zustand": a["state"]}
    assert client.post(WEG, headers=k, json=koerper).status_code == 200
    assert client.post(WEG, headers=k, json=koerper).status_code == 409
    assert client.get("/api/v1/services/users", headers=k).status_code == 200  # die Sitzung bleibt


@pytest.mark.parametrize("name,wert", [("DIENST_MICROSOFT_CLIENT_ID", ""), ("DIENST_MICROSOFT_CLIENT_ID", "keine-guid"),
                                       ("DIENST_ADRESSE", ""), ("DIENST_ADRESSE", "http://dienst.example"),
                                       ("DIENST_ADRESSE", "https://dienst.example/unter"), ("DIENST_MICROSOFT_MANDANT", "../x")])
def test_ohne_einrichtung_nicht_angeboten(client, ms, monkeypatch, name, wert):  # noqa: F811
    monkeypatch.setenv(name, wert)
    entra = next(c for c in client.get("/api/v1/connectors").json()["connectors"] if c["name"] == "entra")
    assert [a["id"] for a in entra["anmeldung"]] == ["app"]
    r = client.post("/api/v1/sessions", json={"connector": "entra", "art": "microsoft", "zugang": {}})
    assert r.status_code == 400


def test_rueckweg_ist_eine_seite_und_app_bleibt_vorgabe(client, ms):  # noqa: F811
    assert anmeldung.CONNECTORS["entra"].arten[0].id == "app"
    assert microsoft.RUECKWEG in dienst_app.SEITEN  # ausgeliefert wird sie erst mit gebauter Oberfläche
    assert client.post(WEG, headers=kopf(client.post("/api/v1/sessions", json={"connector": "sbb", "zugang": {}})),
                       json={"code": "x", "zustand": "y"}).status_code == 409
