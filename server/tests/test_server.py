"""Connector-Server (#52): alle APIs unter ihrem Pfad, /health ohne Zugangsdaten."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

os.environ["CONNECTORS_KEY_PFLICHT"] = "0"  # die allgemeinen Tests laufen ohne API-Keys; die Pflicht prüft der Test unten
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import connectors_server  # noqa: E402

APIS = ["clicktime", "cmi", "deepsign", "entra", "epost", "escola", "inventory360", "jamf", "lmvz", "slplaner"]


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(connectors_server.app)


def test_health_listet_alle_apis(client: TestClient) -> None:
    r = client.get("/health")
    assert r.status_code == 200
    daten = r.json()
    assert sorted(daten["apis"]) == APIS
    assert "key" not in r.text.lower()


@pytest.mark.parametrize("name", APIS)
def test_plugin_beschreibung_je_api(client: TestClient, name: str) -> None:
    r = client.get(f"/{name}/plugin.json")
    assert r.status_code == 200
    assert r.json()["id"] == f"eduksx-{name}"


def test_keine_vorlage_und_keine_doku_auf_der_wurzel(client: TestClient) -> None:
    assert client.get("/_vorlage/plugin.json").status_code == 404
    assert client.get("/docs").status_code == 404


def test_api_ohne_schluessel_wird_nicht_eingebunden(monkeypatch: pytest.MonkeyPatch) -> None:
    """#239: Mit Schlüsselpflicht (Vorgabe) fehlt jede API, deren <NAME>_API_KEY nicht gesetzt ist."""
    monkeypatch.delenv("CONNECTORS_KEY_PFLICHT")
    for name in APIS:
        monkeypatch.delenv(f"{name.upper()}_API_KEY", raising=False)
    monkeypatch.setenv("LMVZ_API_KEY", "nur-fuer-den-test")
    streng = TestClient(connectors_server.create_app())

    daten = streng.get("/health").json()
    assert sorted(daten["apis"]) == ["lmvz"]
    assert daten["ohne_schluessel"] == [n for n in APIS if n != "lmvz"]
    assert "nur-fuer-den-test" not in streng.get("/health").text
    assert streng.get("/escola/plugin.json").status_code == 404
    assert streng.get("/lmvz/plugin.json").status_code == 401
    assert streng.get("/lmvz/plugin.json", headers={"X-API-Key": "nur-fuer-den-test"}).status_code == 200


def test_ohne_pflicht_sind_alle_apis_da(client: TestClient) -> None:
    assert client.get("/health").json()["ohne_schluessel"] == []

