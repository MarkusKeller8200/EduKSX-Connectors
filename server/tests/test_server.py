"""Connector-Server (#52): alle APIs unter ihrem Pfad, /health ohne Zugangsdaten."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

os.environ["CONNECTORS_KEY_PFLICHT"] = "0"  # die allgemeinen Tests laufen ohne API-Keys; die Pflicht prüft der Test unten
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import connectors_server  # noqa: E402

APIS = ["clicktime", "cmi", "confluence", "deepsign", "entra", "epost", "escola", "geoadmin", "glossary", "ida", "inventory360", "jamf", "lmvz",
        "sbb", "schulferien", "slplaner"]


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



def test_basis_images_mit_digest_und_in_dependabot() -> None:
    """#305: jede Basis per Digest; COPY --from nur aus eigenen Stufen (Dependabot liest nur FROM)."""
    repo = Path(__file__).resolve().parents[2]
    dependabot = (repo / ".github/dependabot.yml").read_text(encoding="utf-8")
    dateien = [repo / o / "Dockerfile" for o in ("server", "apis/escola", "testplattform-dev")]
    assert sorted(dateien) == sorted(p for p in repo.rglob("Dockerfile") if not {"vendor", "node_modules"} & set(p.parts))
    for datei in dateien:
        text = datei.read_text(encoding="utf-8")
        assert f'"/{datei.parent.relative_to(repo).as_posix()}"' in dependabot, datei
        basis = re.findall(r"^FROM (\S+)(?: AS (\S+))?", text, re.M)
        assert basis and all(re.fullmatch(r"[\w./-]+:[\w.-]+@sha256:[0-9a-f]{64}", b) for b, _ in basis), datei
        assert set(re.findall(r"^COPY --from=(\S+)", text, re.M)) <= {stufe for _, stufe in basis}, datei


def test_compose_images_mit_digest_und_ohne_docker_socket() -> None:
    """#307: fremde Images in compose.yaml per Digest, kein Dienst erhält Zugriff auf Docker."""
    repo = Path(__file__).resolve().parents[2]
    text = (repo / "server/compose.yaml").read_text(encoding="utf-8")
    images = re.findall(r"^\s+image: (\S+)", text, re.M)
    assert images and all(re.fullmatch(r"[\w./-]+:v?\d+\.\d+\.\d+@sha256:[0-9a-f]{64}", i) for i in images), images
    assert "docker.sock" not in text and "providers.docker" not in text
    assert 'package-ecosystem: "docker-compose"' in (repo / ".github/dependabot.yml").read_text(encoding="utf-8")


def test_oeffentlicher_service_ist_aus_und_ohne_zugangsdaten() -> None:
    """#317: läuft nur mit Profil und Adresse, ohne connectors.env und ohne Verbindung zum Connector-Server."""
    repo = Path(__file__).resolve().parents[2]
    text = (repo / "server/compose.yaml").read_text(encoding="utf-8")
    dienst = re.search(r"\n    dienst:\n(.*?)\n\n", text, re.S)
    assert dienst and "profiles: [oeffentlich]" in dienst[1] and "networks: [dienst]" in dienst[1]
    assert "env_file" not in dienst[1] and "ports:" not in dienst[1] and "--workers, '1'" in dienst[1]
    route = (repo / "server/traefik/dienst.yaml").read_text(encoding="utf-8")
    assert '{{ if env "CONNECTORS_DIENST_HOST" }}\nhttp:' in route and route.endswith("{{ end }}\n")
    beispiel = (repo / "server/.env.example").read_text(encoding="utf-8")
    assert not re.search(r"^(COMPOSE_PROFILES|CONNECTORS_DIENST_HOST)=", beispiel, re.M)


def test_deepsign_webhook_ueber_den_server(monkeypatch: pytest.MonkeyPatch) -> None:
    """#263: Der Webhook braucht auch unter /deepsign keinen API-Key, aber eine gültige Signatur; alles andere den Key."""
    from deepsign_api import app as deepsign

    monkeypatch.setattr(deepsign, "API_KEY", "nur-fuer-den-test")
    monkeypatch.setattr(deepsign, "WEBHOOK_SECRET", "geheimnis-fuer-den-test")
    deepsign._ereignisse.clear()
    client = TestClient(connectors_server.create_app())
    body = json.dumps({"eventType": "document-completed", "documentId": "abc"}).encode()
    signatur = hmac.new(b"geheimnis-fuer-den-test", body, hashlib.sha256).hexdigest()
    kopf = {"X-DeepSign-Signature-256": signatur}

    assert client.post("/deepsign/api/v1/webhook", content=body).status_code == 401
    assert client.post("/deepsign/api/v1/webhook", content=body + b" ", headers=kopf).status_code == 401
    # Der API-Key ersetzt die Signatur nicht
    assert client.post("/deepsign/api/v1/webhook", content=body,
                       headers={"X-API-Key": "nur-fuer-den-test"}).status_code == 401
    assert len(deepsign._ereignisse) == 0

    r = client.post("/deepsign/api/v1/webhook", content=body, headers=kopf)
    assert r.status_code == 200, r.text
    assert [e["dokument_id"] for e in deepsign._ereignisse] == ["abc"]
    deepsign._ereignisse.clear()

    # Alle übrigen Endpunkte verlangen den Key, auch mit gültiger Signatur
    geprueft = 0
    for pfad, methoden in deepsign.app.openapi()["paths"].items():
        for methode in methoden:
            if pfad == deepsign.WEBHOOK_PFAD:
                assert methode == "post"
                continue
            ziel = "/deepsign" + re.sub(r"\{[^}]+\}", "abc", pfad)
            assert client.request(methode, ziel, content=body, headers=kopf).status_code == 401, (methode, pfad)
            geprueft += 1
    assert geprueft > 10
    for ziel in ("/deepsign/plugin.json", "/deepsign/api/v1/events?x=/api/v1/webhook"):
        assert client.get(ziel, headers=kopf).status_code == 401, ziel
    for ziel in ("/deepsign/api/v1/webhook/", "/deepsign/api/v1/webhook/abc", "/deepsign/deepsign/api/v1/webhook"):
        assert client.post(ziel, content=body, headers=kopf, follow_redirects=False).status_code != 200, ziel
