"""Abläufe aus mehreren Aufrufen (``apis/*/…_api/ablaeufe.py``), übernommen aus den Intranet-Plugins, gegen nachgebaute
Fremdsysteme. Ohne Netzwerk, alle Werte erfunden."""
from __future__ import annotations

import importlib
import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from shared import zeit  # noqa: E402
from shared.fremd_testhilfe import FakeFremd, einrichten  # noqa: E402
from shared.pdf import Pdf, breite  # noqa: E402

APIS = Path(__file__).resolve().parents[2] / "apis"
SCHLUESSEL = {"X-API-Key": "k"}
ZUGANG = {
    "clicktime": {"KUNDE": "4711", "CLIENT_ID": "c", "CLIENT_SECRET": "s"},
    "jamf": {"BASE_URL": "https://jamf.example", "CLIENT_ID": "c", "CLIENT_SECRET": "s"},
    "entra": {"TENANT_ID": "t", "CLIENT_ID": "c", "CLIENT_SECRET": "s"},
    "lmvz": {"DIGITAL_TOKEN": "tok"},
    "epost": {"BENUTZER": "schule", "PASSWORT": "geheim-1", "MANDANT": "m1", "FIRMA": "f1"},
}


def aufbauen(monkeypatch: pytest.MonkeyPatch, name: str, antwort, schreiben: bool = True) -> tuple[TestClient, FakeFremd]:
    sys.path.insert(0, str(APIS / name))
    modul = importlib.import_module(f"{name}_api.app")
    fake = FakeFremd(antwort=antwort)
    c = einrichten(monkeypatch, modul, {**ZUGANG[name], "API_KEY": "k", "SCHREIBEN": "1" if schreiben else "0"}, fake)
    c.headers.update(SCHLUESSEL)
    return c, fake


def inhalt(r: httpx.Request):
    return json.loads(r.content)


# ----------------------------------------------------------------------------------------------- Hilfen
def test_schweizer_zeit() -> None:
    def ortszeit(*t: int) -> str:
        return zeit.schweiz(datetime(*t, tzinfo=timezone.utc)).strftime("%d.%m. %H:%M")
    assert ortszeit(2026, 1, 15, 12) == "15.01. 13:00" and ortszeit(2026, 7, 15, 22, 30) == "16.07. 00:30"
    assert ortszeit(2026, 3, 29, 0, 59) == "29.03. 01:59" and ortszeit(2026, 3, 29, 1) == "29.03. 03:00"
    assert ortszeit(2026, 10, 25, 0, 59) == "25.10. 02:59" and ortszeit(2026, 10, 25, 1) == "25.10. 02:00"


def test_pdf_ist_gueltig_und_kuerzt() -> None:
    p = Pdf("Titel (1)")
    p.text(50, 50, "Müller (\\) «Zürich»")
    p.text(50, 70, "W" * 50, hoechstens=60)
    p.seite()
    roh = p.ausgabe()
    assert roh.startswith(b"%PDF-1.4") and roh.endswith(b"%%EOF\n") and b"/Count 2" in roh
    assert "Müller \\(\\\\\\) «Zürich»".encode("cp1252") in roh
    anfang = int(roh.rsplit(b"startxref\n", 1)[1].split(b"\n")[0])
    assert roh[anfang:anfang + 4] == b"xref"
    for i, zeile in enumerate(roh[anfang:].split(b"\n")[3:10], 1):
        assert roh[int(zeile[:10]):].startswith(b"%d 0 obj" % i)
    assert b"W" * 50 not in roh and breite("ii", 10) < breite("WW", 10)


# ----------------------------------------------------------------------------------------------- ClickTime
class ClickTime:
    def __init__(self) -> None:
        self.buchungen = [
            {"number": 11, "employee_no": 3, "day": "2026-11-02", "time_from": "08:00:00", "time_to": "12:00:00", "hours": "4.00",
             "entry_type_name": {"de": "Arbeitszeit"}, "entry_type_type": "work", "notes": "privat"},
            {"number": 12, "employee_no": 3, "day": "2026-11-03", "time_from": None, "time_to": None, "hours": 8.4,
             "entry_type_number": 20, "entry_type_name": {"de": "Ferien"}},
            {"number": 13, "employee_no": 3, "day": "2026-11-04", "hours": 1, "deleted": True},
            {"number": 14, "employee_no": 4, "day": "2026-11-02", "time_from": "09:00", "time_to": "10:00", "hours": 1, "entry_type_name": "Arbeitszeit"}]
        self.rechte_genehmigung = True

    def __call__(self, r: httpx.Request) -> httpx.Response | None:
        pfad, f = r.url.path.split("/customers/4711")[-1], dict(x.rsplit("::", 1) for x in r.url.params.get_list("filters"))
        if r.method != "GET":
            return httpx.Response(200, json=[{"employee_no": 9}] if pfad == "/employees" else [])
        nur = f.get("employee_no::IN")
        daten = {
            "/employees": [{"employee_no": 3, "first_name": "Lea", "last_name": "Muster", "email": "Lea.Muster@schule.example", "username": "lea", "department_number": "SEK"},
                           {"employee_no": 4, "first_name": "Max", "last_name": "Beispiel", "email": "max@schule.example", "batch_number": "77"}],
            "/departments": [{"number": "SEK", "name": {"de": "Sekundarschule"}}, {"number": "LEER", "name": "Leer"}],
            "/departments/SEK/managers": [{"employee_no": 4, "first_name": "Max", "last_name": "Beispiel"}],
            "/employees/3/roles": [{"name": "Lehrperson"}],
            "/public-holiday-calendars": [{"year": 2026, "days": [{"day": "2026-11-05", "name": {"de": "Schulfest"}}]}],
            "/balances": [{"employee_no": 3, "name": "Ferien", "value": "12.5", "unit": "Tage"}]}
        if pfad == "/entries":
            return httpx.Response(200, json=[b for b in self.buchungen if f["day::GE"] <= b["day"] <= f["day::LE"] and nur in (None, str(b["employee_no"]))])
        if pfad == "/approvals":
            if not self.rechte_genehmigung:
                return httpx.Response(403)
            return httpx.Response(200, json=[
                {"number": 11, "approved_1_at": "2026-11-20", "approved_1_by": "Max", "final_approver_level": 2, "last_update": "2026-11-20"},
                {"number": 12, "approved_1_at": "2026-11-20", "final_approver_level": 1, "last_update": "2026-11-20"},
                {"number": 12, "approved_1_at": "2026-11-20", "final_approver_level": 1, "last_update": "2026-11-21", "deleted": True}])
        if pfad == "/cumulatives":
            if f.get("entry_type::IN") == "0":  # ClickTime liefert die Nummer teils nicht: der Filter findet dann nichts
                return httpx.Response(200, json=[])
            von, bis = date.fromisoformat(f["valid_from::EQ"]), date.fromisoformat(f["valid_to::EQ"])
            soll = 8.4 if von == bis and von.weekday() < 5 else 0 if von == bis else 176.4
            return httpx.Response(200, json=[{"employee_no": 3, "cumulative_values": [
                {"entry_type_name": {"de": "Sollzeit"}, "hours": soll}, {"entry_type_number": 20, "entry_type_name": "Ferien", "hours": 8.4}]}])
        return httpx.Response(200, json=daten.get(pfad, []))


def test_clicktime_monatsblatt(monkeypatch: pytest.MonkeyPatch) -> None:
    ct = ClickTime()
    c, _ = aufbauen(monkeypatch, "clicktime", ct)
    d = c.get("/api/v1/overview/months/2026-11?person=lea.muster@schule.example").json()
    assert d["approvals_available"] and d["holidays"] == {"2026-11-05": "Schulfest"} and len(d["employees"]) == 1
    p = d["employees"][0]
    assert (p["name"], p["hours"], p["target"], p["approved"]) == ("Lea Muster", 12.4, 176.4, {"yes": 0, "partly": 1, "of": 2})
    assert [(b["type_name"], b["approval"], b["approval_level"]) for b in p["entries"]] == [
        ("Arbeitszeit", "Teilweise genehmigt", "1/2"), ("Ferien", "Offen", "")]  # zurückgenommene Genehmigung zählt nicht
    assert p["balances"] == [{"name": "Ferien", "value": 12.5, "unit": "Tage"}]
    assert "2026-11-04" in p["gaps"] and not {"2026-11-02", "2026-11-05", "2026-11-07"} & set(p["gaps"])
    ct.rechte_genehmigung = False
    d = c.get("/api/v1/overview/months/2026-11").json()
    assert d["approvals_available"] is False and [p["employee_no"] for p in d["employees"]] == ["3", "4"] and d["employees"][0]["approved"] is None
    r = c.get("/api/v1/overview/months/2026-11/sheet?person=3")
    assert r.headers["content-type"] == "application/pdf" and "monatsblatt-2026-11-3.pdf" in r.headers["content-disposition"]
    assert b"Monatsblatt 11.2026" in r.content and b"Schulfest" in r.content and b"privat" not in r.content
    assert c.get("/api/v1/overview/months/2026-11?person=99").status_code == 404
    assert c.get("/api/v1/overview/months/2026-13").status_code == 422


def test_clicktime_aenderungen_seit_einem_stand(monkeypatch: pytest.MonkeyPatch) -> None:
    ct = ClickTime()
    c, fake = aufbauen(monkeypatch, "clicktime", ct, schreiben=False)
    stand = c.get("/api/v1/overview/months/2026-11/snapshot").json()
    assert "privat" not in json.dumps(stand)
    unveraendert = c.post("/api/v1/overview/months/2026-11/changes", json={"employees": stand["employees"]}).json()
    assert unveraendert["changes"] == []
    ct.buchungen[0]["hours"] = 5
    ct.buchungen[1]["deleted"] = True
    ct.buchungen.append({"number": 15, "employee_no": 4, "day": "2026-11-09", "hours": 2, "entry_type_name": "Arbeitszeit"})
    d = c.post("/api/v1/overview/months/2026-11/changes", json={"employees": stand["employees"]}).json()
    assert d["counts"] == {"neu": 1, "geändert": 1, "gelöscht": 1}
    assert [(x["number"], x["change"]) for x in d["changes"]] == [("11", "geändert"), ("12", "gelöscht"), ("15", "neu")]
    assert d["changes"][0]["before"] == "4.00 h 08:00–12:00 (Arbeitszeit)"
    assert not fake.schreibaufrufe()


def test_clicktime_uebersichten(monkeypatch: pytest.MonkeyPatch) -> None:
    c, _ = aufbauen(monkeypatch, "clicktime", ClickTime())
    leute = c.get("/api/v1/overview/employees").json()
    assert leute[0]["department"] == "Sekundarschule" and leute[0]["managers"] == [{"employee_no": "4", "name": "Max Beispiel"}] and leute[1]["managers"] == []
    assert c.get("/api/v1/overview/employees/3").json()["roles"] == [{"name": "Lehrperson"}]
    d = c.get("/api/v1/overview/targets?month=2026-11&person=3").json()["employees"][0]
    assert d["days"]["2026-11-02"] == 8.4 and d["days"]["2026-11-01"] == 0 and d["sum"] == d["month"] == 176.4 and d["matches"]
    assert c.get("/api/v1/overview/balances?date=2026-11-30&person=3").json()["employees"][0]["balances"][0]["value"] == 12.5
    monkeypatch.setattr(zeit, "schweiz", lambda: datetime(2026, 12, 10, 8, 5, tzinfo=timezone.utc))
    arten = c.get("/api/v1/overview/booking-types").json()
    assert {"name": "Ferien", "number": "20", "category": None} in arten and {"name": "Arbeitszeit", "number": None, "category": "work"} in arten


def test_clicktime_stempeln(monkeypatch: pytest.MonkeyPatch) -> None:
    ct = ClickTime()
    c, fake = aufbauen(monkeypatch, "clicktime", ct)
    monkeypatch.setattr(zeit, "schweiz", lambda: datetime(2026, 12, 10, 8, 5, tzinfo=timezone.utc))
    assert c.get("/api/v1/stamping/3").json()["eingestempelt"] is False
    assert c.post("/api/v1/stamping/3/out").status_code == 409
    assert c.post("/api/v1/stamping/3/in?probelauf=true").json()["body"][0]["time_from"] == "08:05:00" and not fake.schreibaufrufe()
    assert c.post("/api/v1/stamping/3/in", json={"entry_type_number": 1000}).json() == {"eingestempelt": True, "zeit": "08:05"}
    [neu] = inhalt(fake.schreibaufrufe()[-1])
    assert neu == {"day": "2026-12-10", "time_from": "08:05:00", "time_to": None, "time_zone": "Europe/Zurich", "employee_no": 3, "notes": "", "entry_type_number": 1000}
    ct.buchungen.append({**neu, "number": 50, "entry_type_name": {"de": "Arbeitszeit"}})
    assert c.get("/api/v1/stamping/3").json() == {"eingestempelt": True, "seit": "08:05", "number": "50"}
    assert c.post("/api/v1/stamping/3/in").status_code == 409
    monkeypatch.setattr(zeit, "schweiz", lambda: datetime(2026, 12, 10, 11, 35, tzinfo=timezone.utc))
    assert c.post("/api/v1/stamping/3/out").json()["zeit"] == "11:35"
    r = fake.schreibaufrufe()[-1]
    assert r.method == "PUT" and inhalt(r)[0]["hours"] == 3.5 and inhalt(r)[0]["number"] == 50 and "entry_type_name" not in inhalt(r)[0]
    r = c.put("/api/v1/stamping/3/bookings/11", json={"day": "2026-11-02", "time_from": "08:00", "time_to": "11:00"})
    assert r.json()["geaendert"] and inhalt(fake.schreibaufrufe()[-1])[0]["notes"] == "privat"
    assert c.put("/api/v1/stamping/3/bookings/14", json={"day": "2026-11-02", "hours": 1}).status_code == 404, "gehört einer anderen Person"


def test_clicktime_person_ohne_dublette_anlegen(monkeypatch: pytest.MonkeyPatch) -> None:
    c, fake = aufbauen(monkeypatch, "clicktime", ClickTime())
    neu = {"first_name": "Mia", "last_name": "Neu", "email": "mia@schule.example"}
    d = c.post("/api/v1/employees/single", json={**neu, "email": "LEA.muster@schule.example"}).json()
    assert d["angelegt"] is False and d["vorhanden"]["employee_no"] == "3" and d["gleich"] == ["email"]
    assert c.post("/api/v1/employees/single", json={**neu, "batch_number": "77"}).json()["gleich"] == ["batch_number"]
    assert not fake.schreibaufrufe()
    assert c.post("/api/v1/employees/single", json=neu).json() == {"angelegt": True, "employee_no": "9", "probelauf": False}
    assert inhalt(fake.schreibaufrufe()[-1]) == [{**neu, "username": "mia@schule.example"}]


# ----------------------------------------------------------------------------------------------- Jamf
def jamf(r: httpx.Request) -> httpx.Response | None:
    if r.method != "GET":
        return httpx.Response(201, json=[{"id": "1"}])
    f, seite = r.url.params.get("filter", ""), int(r.url.params.get("page", 0))
    if r.url.path == "/api/v2/mobile-devices/detail":
        gesamt = 1 if f.startswith(("email", "serial")) else 3 if "managed" in f else 150
        if "FEHLT" in f:
            return httpx.Response(200, json={"totalCount": 0, "results": []})
        zeilen = [{"mobileDeviceId": str(i), "general": {"displayName": f"iPad {i}", "managementId": f"m{i}"}, "hardware": {"serialNumber": f"S{i}"},
                   "userAndLocation": {"username": "lea"}} for i in range(seite * 100, min(gesamt, (seite + 1) * 100))]
        return httpx.Response(200, json={"totalCount": gesamt, "results": zeilen})
    return httpx.Response(200, json={"totalCount": 1, "results": [{"id": "9", "general": {"name": "Mac 9"}, "hardware": {"serialNumber": "C9"}}]})


def test_jamf(monkeypatch: pytest.MonkeyPatch) -> None:
    c, fake = aufbauen(monkeypatch, "jamf", jamf)
    d = c.get("/api/v1/overview/persons/lea.muster@schule.example/devices").json()
    assert [(g["type"], g["serial"]) for g in d["devices"]] == [("iPad", "S0"), ("Mac", "C9")]
    a, b = fake.fachaufrufe()
    assert a.url.params["filter"] == 'emailAddress=="lea.muster@schule.example"' and a.url.params.get_list("section") == ["GENERAL", "HARDWARE", "USER_AND_LOCATION"]
    assert b.url.params["filter"] == 'userAndLocation.email=="lea.muster@schule.example"'
    c.get('/api/v1/overview/persons/le"a/devices')
    assert fake.fachaufrufe()[-1].url.params["filter"] == 'userAndLocation.username=="le\\"a"'
    assert c.get("/api/v1/overview/mobile-devices").json()["count"] == 150 and c.get("/api/v1/overview/mobile-devices?limit=20").json()["count"] == 20
    assert c.get("/api/v1/overview/counts").json() == {"mobile_devices": 150, "managed_mobile_devices": 3, "computers": 1}
    assert not fake.schreibaufrufe()
    assert c.post("/api/v1/overview/mobile-devices/S0/refresh").json()["gesendet"]
    assert inhalt(fake.schreibaufrufe()[-1]) == {"clientData": [{"managementId": "m0"}], "commandData": {"commandType": "DEVICE_INFORMATION"}}
    zuweisung = {"email": "lea.muster@schule.example", "name": "Lea Muster"}
    assert c.put("/api/v1/overview/mobile-devices/S0/user?probelauf=true", json=zuweisung).json()["geaendert"] is False and len(fake.schreibaufrufe()) == 1
    assert c.put("/api/v1/overview/mobile-devices/S0/user", json=zuweisung).json()["geaendert"]
    assert inhalt(fake.schreibaufrufe()[-1]) == {"location": {"username": "lea.muster", "realName": "Lea Muster", "emailAddress": "lea.muster@schule.example"}}
    assert c.put("/api/v1/overview/mobile-devices/FEHLT/user", json=zuweisung).status_code == 404


# ----------------------------------------------------------------------------------------------- Entra
def entra(r: httpx.Request) -> httpx.Response | None:
    p = r.url.path.removeprefix("/v1.0")
    if p.endswith("/$count"):
        return httpx.Response(200, text="\ufeff42") if p == "/users/$count" else httpx.Response(403)
    if r.method == "POST":
        return httpx.Response(400, json={"error": {"message": "One or more added object references already exist"}}) if "voll" in p else httpx.Response(204)
    if p == "/users":
        if "$skiptoken" in r.url.params:
            weiter = {"@odata.nextLink": "https://boese.example/v1.0/users?x=1"} if r.url.params["$skiptoken"] == "boese" else {}
            return httpx.Response(200, json={"value": [{"id": "u2", "displayName": "Max", "accountEnabled": False}], **weiter})
        return httpx.Response(200, json={"value": [{"id": "u1", "displayName": "Lea Muster", "mail": "lea@schule.example", "businessPhones": ["044"]}],
                                         "@odata.nextLink": "https://graph.microsoft.com/v1.0/users?$skiptoken=a%2Bb"})
    if p == "/organization":
        return httpx.Response(200, json={"value": [{"id": "o", "displayName": "Schule Muster"}]})
    if "/groups/" in p:
        assert r.headers["consistencylevel"] == "eventual" and r.url.params["$count"] == "true"
        return httpx.Response(200, json={"value": [{"id": "u1", "displayName": "Lea Muster"}]})
    if p.endswith("/memberOf"):
        return httpx.Response(200, json={"value": [{"id": "g1", "displayName": "ICT"}]})
    return httpx.Response(200, json={"id": "u1", "displayName": "Lea Muster"}) if p == "/users/lea@schule.example" else httpx.Response(404)


def test_entra(monkeypatch: pytest.MonkeyPatch) -> None:
    c, fake = aufbauen(monkeypatch, "entra", entra)
    d = c.get("/api/v1/overview/persons").json()
    assert (d["read"], d["count"], d["more"]) == (2, 1, False) and d["persons"][0]["phone"] == "044"
    assert fake.fachaufrufe()[-1].url.params["$skiptoken"] == "a+b"
    assert c.get("/api/v1/overview/persons?only_enabled=false").json()["count"] == 2
    d = c.get("/api/v1/overview/persons?limit=1").json()
    assert (d["read"], d["more"]) == (1, True)
    assert c.get("/api/v1/overview/persons?group_id=g1").json()["count"] == 1
    assert c.get("/api/v1/overview/persons/lea@schule.example").json()["groups"] == [{"id": "g1", "name": "ICT"}]
    assert c.get("/api/v1/overview/persons/weg@schule.example").status_code == 404
    assert c.get("/api/v1/overview/tenant").json() == {"id": "o", "name": "Schule Muster", "users": 42, "groups": None}
    person = {"person": "lea@schule.example"}
    assert c.post("/api/v1/overview/groups/g1/members", json=person).json()["hinzugefuegt"]
    assert inhalt(fake.schreibaufrufe()[-1]) == {"@odata.id": "https://graph.microsoft.com/v1.0/directoryObjects/u1"}
    assert c.post("/api/v1/overview/groups/voll/members", json=person).json()["bereits_mitglied"]


def test_entra_folgt_keiner_fremden_adresse(monkeypatch: pytest.MonkeyPatch) -> None:
    c, fake = aufbauen(monkeypatch, "entra", lambda r: httpx.Response(200, json={"value": [], "@odata.nextLink": "https://boese.example/v1.0/users?x=1"}))
    assert c.get("/api/v1/overview/persons").status_code == 502
    assert {r.url.host for r in fake.fachaufrufe()} == {"graph.microsoft.com"}


# ----------------------------------------------------------------------------------------------- LMVZ
SEITE = """<html><head><meta content="Beispielband &amp; mehr" property="og:title"><meta property="product:price:amount" content="24.50">
<script>var x = "9780000000000";</script></head><body><dl><dt>ISBN</dt><dd>978-3-0000-0000-0</dd><dt>Artikelnummer</dt><dd>123456.00</dd></dl></body></html>"""


def test_lmvz(monkeypatch: pytest.MonkeyPatch) -> None:
    def lmvz(r: httpx.Request) -> httpx.Response | None:
        if r.url.host == "shop.lmvz.ch":
            assert "authorization" not in r.headers
            return httpx.Response(200, html=SEITE) if "Beispiel" in r.url.path else httpx.Response(404)
        assert r.url.path == "/rest/lizenzpakete/overview/orgId/12"
        return httpx.Response(200, json={"licenseOverviewOneYearEP": [
            {"fullMediaName": "Beispiel 1", "numSlotsPurchased": 30, "numSlotsAssigned": 25, "numSlotsAvailableTotal": 5, "licenseKey": "GEHEIM"}]})
    c, fake = aufbauen(monkeypatch, "lmvz", lmvz, schreiben=False)
    r = c.get("/api/v1/overview/schools/12/licenses?view=overview")
    assert (r.json()["assigned"], r.json()["available"]) == (25, 5) and "GEHEIM" not in r.text
    gut = "https://shop.lmvz.ch/de/Katalog/Reihe/Beispiel-123.html"
    d = c.post("/api/v1/overview/articles", json={"urls": [gut, gut, "https://shop.lmvz.ch/de/Katalog/Reihe/weg.html", "https://boese.example/de/Katalog/a/b.html",
                                                           "http://shop.lmvz.ch/de/Katalog/a/b.html", "https://shop.lmvz.ch/de/Katalog/a/%2e%2e.html"]}).json()
    assert d["articles"][0] == {"url": gut, "found": True, "title": "Beispielband & mehr", "article_number": "123456.00", "isbn": "978-3-0000-0000-0",
                                "price": "24.50", "product_id": "123"}
    assert d["articles"][1]["found"] is False and len(d["skipped"]) == 2 and {x.url.host for x in fake.aufrufe} == {"shop.lmvz.ch", "digital.lmvz.ch"}
    assert c.get("/api/v1/digital/users/password").status_code == 403, "Zweck unklar: gilt als schreibend"


# ----------------------------------------------------------------------------------------------- ePost
def test_epost(monkeypatch: pytest.MonkeyPatch) -> None:
    def epost(r: httpx.Request) -> httpx.Response | None:
        p = r.url.path
        if p == "/core/latest/tenants":
            assert b"password=geheim-1" in r.content
            return httpx.Response(200, json=[{"company_name": "Schule Muster", "tenant_id": "m1", "company_id": "f1", "iban": "x"}])
        if p.endswith("/count"):
            return httpx.Response(200, json=3)
        if p.endswith("/letters"):
            return httpx.Response(200, json={"content": [{"id": "b1", "letterTitle": "Rechnung", "readStatus": "UNREAD"}]})
        return httpx.Response(200, json={"content": [{"deliveryId": "d1", "status": "DELIVERED", "unhashedCredentials": {"name": "Lea"}, "cost": 1.2}]})
    c, _ = aufbauen(monkeypatch, "epost", epost, schreiben=False)
    assert c.get("/api/v1/overview/tenants").json() == [{"company_name": "Schule Muster", "tenant_id": "m1", "company_id": "f1"}]
    assert (c.get("/api/v1/overview/inbox").json() | {"letters": 0}) == {"unread": 3, "count": 1, "letters": 0}
    r = c.get("/api/v1/overview/deliveries")
    assert r.json()["deliveries"][0]["id"] == "d1" and "Lea" not in r.text
    monkeypatch.delenv("EPOST_MANDANT")
    assert c.get("/api/v1/overview/tenants").status_code == 200, "dafür braucht es noch keinen Mandanten"
