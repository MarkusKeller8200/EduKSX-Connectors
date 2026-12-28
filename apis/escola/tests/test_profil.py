"""Antworten gegen das Profil «escola-dossier» (EduKSX-Architektur, #285); erfundene Daten, nachgebautes Escola."""
from test_ag_app_absenzen import FakeDocs, _docs_api  # lädt die App und damit shared/
from test_auth import PW, setup  # noqa: F401  (Fixture)

from shared import profil  # noqa: E402

P = "escola-dossier"


def test_beschreibung(monkeypatch):
    assert profil.abweichungen(P, _docs_api(monkeypatch, FakeDocs()).get("/plugin.json").json()) == []


def test_anmeldung(setup):  # noqa: F811
    _, api = setup
    r = api.post("/api/v1/auth/login", json={"benutzername": "max", "passwort": PW}).json()
    assert r["status"] == "2fa_erforderlich" and profil.abweichungen(P, r, "login_result") == []
    ok = api.post("/api/v1/auth/2fa", headers={"X-Escola-Session": r["session"]}, json={"code": "123456"}).json()
    assert ok["status"] == "angemeldet" and profil.abweichungen(P, ok, "login_result") == []


def test_ordner_und_ablage(monkeypatch):
    api = _docs_api(monkeypatch, FakeDocs())
    for ordner in ({}, {"ordner_id": 65}):
        r = api.get("/api/v1/students/650/documents", params=ordner).json()
        assert profil.abweichungen(P, r, "folder") == []
    for probelauf in (True, False):
        angaben = {"dateiname": "neu.pdf", "probelauf": probelauf}
        assert profil.abweichungen(P, angaben, "upload_query") == []
        r = api.post("/api/v1/students/650/documents/65", params=angaben, content=b"%PDF neu",
                     headers={"content-type": "application/pdf"}).json()
        assert r["probelauf"] is probelauf and profil.abweichungen(P, r, "upload_result") == []
