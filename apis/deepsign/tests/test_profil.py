"""Antworten gegen das Profil «deepsign-signature» (EduKSX-Architektur, #285); erfundene Daten, nachgebautes Deepsign."""
import json

from test_api import SIGNIERT, anlegen, api, auftrag, fake  # noqa: F401  (Fixtures; lädt die App und damit shared/)

from shared import profil  # noqa: E402

P = "deepsign-signature"


def test_beschreibung(fake, api):  # noqa: F811
    assert profil.abweichungen(P, api.get("/plugin.json").json()) == []


def test_auftrag_und_anlegen(fake, api):  # noqa: F811
    assert profil.abweichungen(P, json.loads(auftrag()), "order") == []
    probe = anlegen(api, probelauf=True)
    assert probe.status_code == 200 and profil.abweichungen(P, probe.json(), "dry_run_result") == []
    echt = anlegen(api)
    assert echt.status_code == 201 and profil.abweichungen(P, echt.json(), "create_result") == []


def test_stand_je_status(fake, api):  # noqa: F811
    for status in ("draft", "in-progress", "signed", "withdrawn"):
        i = fake.neu(status, [fake.signee("signed", 1), fake.signee("pending", 2)])
        assert profil.abweichungen(P, api.get(f"/api/v1/documents/{i}").json(), "status_result") == []


def test_signiertes_pdf(fake, api):  # noqa: F811
    i = fake.neu("signed", [fake.signee("signed")])
    fake.dateien[i] = SIGNIERT
    kopf = api.get(f"/api/v1/documents/{i}/signed").headers
    assert profil.abweichungen(P, {"X-Sha256": kopf["X-Sha256"]}, "signed_headers") == []


def test_probelauf_zurueckziehen_und_loeschen(fake, api):  # noqa: F811
    i = fake.neu("in-progress", [fake.signee("pending")])
    r = api.post(f"/api/v1/documents/{i}/withdraw?probelauf=true")
    assert r.status_code == 200 and profil.abweichungen(P, r.json(), "dry_run_result") == []
    i = fake.neu("draft", [fake.signee("on-hold")])
    r = api.delete(f"/api/v1/documents/{i}?probelauf=true")
    assert r.status_code == 200 and profil.abweichungen(P, r.json(), "dry_run_result") == []
