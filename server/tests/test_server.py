"""Connector-Server (#52): alle APIs unter ihrem Pfad, /health ohne Zugangsdaten."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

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
