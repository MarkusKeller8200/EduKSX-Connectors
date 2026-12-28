"""Modus «alles» der Personen: sämtliche Daten je Person, Rechte, Teilfehler und Ausschnitte."""
import json

import httpx
import pytest

from test_personen import FakePersonen, fx, make

HEALTH = ('<table><tr><td>Allergien</td><td><input type="text" value="Erfunden" '
          """onchange="save_field('F1','allergies','P1', 650)"></td></tr></table>""")
ROLLE = '<input id="role_13" type="checkbox" checked><label for="role_13">Schüler:innen</label><input id="role_25" type="checkbox"><label for="role_25">Hausdienst</label>'

GESCHWISTER = ("""<div><div class="alert">Hier werden Personen angezeigt, bei welchen …</div><table class="niceTableNarrow"><tr><td>
<div class="bigger-font-size"><img src="/x.jpg">Muster Lia<a onclick="goto_person(9001,154);"></a></div>
<div class="smaller-font-size">Klasse H_B2b</div></td><td><div>Schwester von sus</div><div><strong>Alter</strong>: 14 Jahre</div>
<div><strong>Eltern/Bezugspersonen:</strong><div>– Beispiel Beat (Vater)</div><div>– Beispiel Eva (Mutter)</div></div></td></tr>
<tr><td><div class="bigger-font-size">Muster Jan</div></td><td><div>Bruder von sus</div>
<div><strong>Eltern/Bezugspersonen:</strong><div>– Beispiel Beat (Vater)</div></div></td></tr></table></div>""")


class FakeAlles(FakePersonen):
    """Wie FakePersonen, dazu Rollen, Bezugspersonen, Schullaufbahn, Arbeitsgruppen, Absenzen."""

    def __init__(self, kaputt=(), **kw):
        super().__init__(**kw)
        self.kaputt = set(kaputt)
        self.pages |= {"health": HEALTH, "rollen": ROLLE, "siblings": GESCHWISTER}

    def __call__(self, req):
        p = req.url.path
        for k in self.kaputt:
            if k in p:
                return httpx.Response(500)
        if p.endswith("getGuardianReferenceStructsRpc.php"):
            return httpx.Response(200, json=[{"guardian": {"id": 653, "displayName": "Beispiel Beat", "isActive": True},
                                              "relationship": {"id": 1, "descriptionOfRelationship": "Vater",
                                                               "custodianType": "legal_guardian"}}])
        if p.endswith("getGuardianReferenceStructsAtGuardianSideRpc.php"):
            return httpx.Response(200, json=[])
        if p.endswith("getSchoolCareer.php"):
            return httpx.Response(200, json={"timeline": [{"schoolyear": 2026, "schoolyearLabel": "2026/27", "entries": [
                {"module": "Klasse", "title": "H_A1a", "dateFrom": "2026-08-01", "dateTo": "2027-07-31", "editId": 5}]}]})
        if p.endswith(("workgroups/application.php", "assignments.php", "ajax_functions_workgroups.php")):
            return httpx.Response(200, json={"workgroups": []})
        if p.endswith("/absence-semesters"):
            return httpx.Response(200, json={"options": [{"value": 20261, "text": "1. Semester"}, {"value": 20262, "text": "2. Semester"}]})
        if "/escola/api/absences/selects/" in p:
            return httpx.Response(200, json={"options": []})
        if p.endswith("/students/650/absences"):
            return httpx.Response(200, json=[{"id": int(req.url.params["semester"]), "typeString": "Arzt"}])
        if p.endswith("/escola/api/person/devices"):
            return httpx.Response(200, json={"status": 200, "data": [
                {"id": "geheim-1", "type": "web", "platform": "Windows", "browser": "Firefox", "version": None,
                 "lastActiveAt": "2026-12-01T08:00:00+01:00", "currentlyActive": False}]})
        if p.endswith("/escola/api/web-authn/credentials"):
            return httpx.Response(200, json={"status": 200, "data": [
                {"internalId": "geheim-2", "name": "Schlüssel A", "usageCount": 3, "lastUsedAt": None}]})
        if p.endswith("/escola/api/telephony/entries"):
            return httpx.Response(200, json={"status": 200, "data": {
                "absences": [{"id": 1, "title": "Weiterbildung", "start": "2026-12-07", "end": "2026-12-08",
                              "visibleForEmployees": True, "visibleForStudentsAndGuardians": False}],
                "presences": [{"id": 2, "rrule": "RRULE:FREQ=WEEKLY;BYDAY=MO,FR;BYHOUR=7;BYMINUTE=30;BYSECOND=0", "length": 600,
                               "isActive": True}]}})
        if p.endswith("/global/students/650"):
            return httpx.Response(200, json={"data": {"rootFolderId": 63}})
        if p.endswith("/650/folders/63"):
            return httpx.Response(200, json={"data": {"id": 63, "name": "Dokumente", "path": [{"name": "Dokumente"}],
                                                      "files": [{"folderFileId": 900, "name": "Brief"}]}})
        return super().__call__(req)


@pytest.fixture
def rechte(monkeypatch):
    for n in ("GESUNDHEIT", "SENSIBEL_ZEIGEN", "ZEUGNISSE", "DOKUMENTE"):
        monkeypatch.setenv("ESCOLA_" + n, "1")


def test_schueler_mit_allen_rechten(monkeypatch, rechte):
    fake = FakeAlles(edit_mode=False)
    d = make(monkeypatch, fake).get("/api/v1/persons/650/complete").json()
    assert d["fehler"] == {} and d["ausgeblendet"] == [] and d["art"] == "schueler"
    assert d["felder"]["ahv"] == "756.0000.0000.00" and d["felder"]["allergies"] == "Erfunden"
    assert [r["name"] for r in d["rollen"]] == ["Schüler:innen"]
    assert d["klasse"] == {"klasse_id": 92, "klasse": "H_A1a", "schulhaus": "Hinterbirch"}
    assert d["bezugspersonen"][0]["name"] == "Beispiel Beat" and d["schullaufbahn"][0]["titel"] == "H_A1a"
    assert [(a["semester"], a["art"]) for a in d["absenzen"]] == [("1. Semester", "Arzt"), ("2. Semester", "Arzt")]
    assert d["dokumente"][0]["name"] == "Brief" and d["zeugnisse"] == [] and "kinder" not in d
    assert d["nicht_gelesen"] == ["sync"]
    assert fake.writes == [] and fake.edit_mode is False  # nur gelesen, Bearbeitungsmodus wie vorher


def test_erreichbarkeit_geraete_und_passkeys(monkeypatch):
    r = make(monkeypatch, FakeAlles()).get("/api/v1/persons/650/complete")
    d = r.json()
    assert d["fehler"] == {}
    assert d["geraete"] == [{"typ": "web", "system": "Windows", "programm": "Firefox", "version": None,
                             "zuletzt_aktiv": "2026-12-01T08:00:00+01:00", "gerade_aktiv": False}]
    assert d["passkeys"] == [{"name": "Schlüssel A", "anzahl_nutzungen": 3, "zuletzt_benutzt": None}]
    assert d["erreichbarkeit"]["abwesenheiten"][0]["titel"] == "Weiterbildung"
    assert d["erreichbarkeit"]["zeitplaene"] == [{"tage": ["Montag", "Freitag"], "von": "07:30", "bis": "17:30", "aktiv": True}]
    assert "geheim" not in r.text  # Kennungen der Geräte und Passkeys kommen nie heraus


def test_geschwister(monkeypatch):
    d = make(monkeypatch, FakeAlles()).get("/api/v1/persons/650/complete").json()
    assert d["geschwister"] == [
        {"id": 9001, "name": "Muster Lia", "klasse": "H_B2b", "beziehung": "Schwester von sus", "alter": 14,
         "bezugspersonen": ["Beispiel Beat (Vater)", "Beispiel Eva (Mutter)"]},
        {"id": None, "name": "Muster Jan", "klasse": None, "beziehung": "Bruder von sus", "alter": None,
         "bezugspersonen": ["Beispiel Beat (Vater)"]}]


def test_reiter_ohne_antwort_steht_in_fehler(monkeypatch):
    d = make(monkeypatch, FakeAlles(kaputt=["person/devices"])).get("/api/v1/persons/650/complete").json()
    assert set(d["fehler"]) == {"geraete"} and d["geraete"] is None and d["passkeys"]


def test_ohne_rechte_ausgeblendet_statt_verschwiegen(monkeypatch):
    for n in ("GESUNDHEIT", "SENSIBEL_ZEIGEN", "ZEUGNISSE", "DOKUMENTE"):
        monkeypatch.setenv("ESCOLA_" + n, "0")
    r = make(monkeypatch, FakeAlles()).get("/api/v1/persons/650/complete")
    d = r.json()
    assert d["ausgeblendet"] == ["Gesundheit & Ernährung", "AHV-Nummer und Bankverbindung", "Zeugnisse", "Dokumente"]
    assert "Erfunden" not in r.text and "756.0000" not in r.text and "dokumente" not in d and "zeugnisse" not in d


def test_teilfehler_haelt_den_rest_nicht_auf(monkeypatch):
    d = make(monkeypatch, FakeAlles(kaputt=["getSchoolCareer"])).get("/api/v1/persons/650/complete").json()
    assert set(d["fehler"]) == {"schullaufbahn"} and d["schullaufbahn"] is None
    assert d["bezugspersonen"] and d["felder"]["vorname"] == "sus"


def test_andere_person_hat_kinder_statt_klasse(monkeypatch):
    fake = FakeAlles()
    fake.pages["name"] = fx("person_name.html").replace("student_number", "titel")
    d = make(monkeypatch, fake).get("/api/v1/persons/649/complete").json()
    assert d["art"] == "person" and d["kinder"] == [] and "klasse" not in d and "schullaufbahn" not in d


def test_unbekannte_person_und_abgelaufene_sitzung(monkeypatch):
    assert make(monkeypatch, FakeAlles()).get("/api/v1/persons/9999/complete").status_code == 404

    class Abgelaufen(FakeAlles):
        def __call__(self, req):
            if "getSchoolCareer" in req.url.path:
                return httpx.Response(302, headers={"location": "/escola/login"})
            return super().__call__(req)
    # nie als «Teilfehler» verstecken: Die Person muss sich neu anmelden
    assert make(monkeypatch, Abgelaufen()).get("/api/v1/persons/650/complete").status_code == 503


def test_listen_mit_umfang(monkeypatch):
    api = make(monkeypatch, FakeAlles())
    assert "abschnitte" not in api.get("/api/v1/students").json()[0]  # Vorgabe bleibt die einfache Liste
    r = api.get("/api/v1/students", params={"umfang": "alles"})
    assert r.headers["X-Total-Count"] == "1" and r.json()[0]["bezugspersonen"] and r.json()[0]["nachname"] == "sus"
    r = api.get("/api/v1/persons", params={"umfang": "alles", "ab": 0, "anzahl": 1})
    assert r.headers["X-Total-Count"] == "2" and [p["id"] for p in r.json()] == [135]
    assert "person" in r.json()[0]["fehler"]  # nicht lesbar, die übrigen kommen trotzdem
    assert [p["id"] for p in api.get("/api/v1/persons", params={"umfang": "alles", "ab": 1}).json()] == [649]
    assert api.get("/api/v1/persons", params={"umfang": "alles", "anzahl": 26}).status_code == 422
    csv = api.get("/api/v1/persons", params={"umfang": "alles", "format": "csv"}).text.splitlines()
    assert len(csv) == 3 and "personalien.geburtstag" in csv[0] and "fehler" in csv[0]
    assert json.loads(api.get("/api/v1/persons/650/complete").text)["id"] == 650
