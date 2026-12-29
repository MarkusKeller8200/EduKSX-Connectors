"""Klassenlisten für EduKSX-Registry (#386) mit nachgebautem Escola. Alle Personen sind erfunden."""
import json
import threading
import time
from urllib.parse import parse_qs

import httpx
import pytest
from escola_api import auth as A
from escola_api import klassenliste as KL
from escola_api.app import create_app
from escola_api.client import EscolaClient, EscolaConfig, SessionAbgelaufen, Zeitlimit
from fastapi.testclient import TestClient

HAUPT, LISTE = {"X-API-Key": "hauptschluessel"}, {"X-API-Key": "listenschluessel"}
SCHULEN = "musterhausen=https://escola.musterhausen.example/|1:Dorf; beispielwil=https://escola.beispielwil.example/"
KLASSEN = "/api/v1/import-lists/classes"
AUFTRAG = {"klassen": [601], "stufe": 6, "spalten": ["S_Name", "Stufe"]}
GEHEIM = "Interner Escola-Text"


def feld(titel, name, wert):
    return (f'<tr><td>{titel}</td><td><input type="text" value="{wert}" '
            f"""onblur="save_field('V2$a$b$c==','{name}','V2$d$e$f==',1,0);"></td></tr>""")


# Reiter -> [(Beschriftung, Feldname, Wert)]
def person(name, vorname, **reiter):
    return {"name": [("Name", "name", name), ("Vorname", "vorname", vorname)], **reiter}


PERSONEN = {
    1: person("Muster", "Mia", personalien=[("AHV-Nummer", "ahv", "756.0000.0000.01"), ("Heimatort", "heimatort", "Musterhausen")],
              privat=[("Natel", "natel", "079 000 00 01")], health=[("Allergien allgemein", "feld_x", "Nüsse")]),
    2: person("Muster", "Max", personalien=[("AHV-Nummer", "ahv", "756.0000.0000.02"), ("Heimatort", "heimatort", "")],
              privat=[("Natel", "natel", "")], health=[("Allergien allgemein", "feld_x", "")]),
    3: person("Beispiel", "Bea", personalien=[("AHV-Nummer", "ahv", "756.0000.0000.03")], privat=[], health=[]),
    11: person("Muster", "Anna", privat=[("Natel", "natel", "079 000 00 11")]),
    12: person("Muster", "Peter", privat=[("Natel", "natel", "079 000 00 12")]),
    13: person("Muster", "Paul", privat=[("Natel", "natel", "079 000 00 13")]),
}
ELTERN = {1: [(11, "Mutter", "sorgeberechtigt"), (12, "Vater", "nicht sorgeberechtigt"), (13, "Grossvater", "sorgeberechtigt")],
          2: [(11, "Mutter", "sorgeberechtigt")], 3: []}


class Escola(EscolaClient):
    """Klassen, Schullaufbahn und Bezugspersonen als Daten; Personenseiten laufen über den nachgebauten HTTP-Verkehr."""

    def __init__(self, stoerung=None):
        super().__init__(EscolaConfig(base_url="https://x/"), transport=httpx.MockTransport(self.antwort))
        self.edit, self.gewaehlt, self.verlauf, self.stoerung = False, None, [], stoerung
        self.formular = {601: "6", 602: "mixclass", 603: "5"}
        self.kinder = {601: [1, 2], 602: [3, 4, 5], 603: [6]}
        self.kindstufe = {3: "6. Klasse", 4: "5. Klasse", 5: ""}
        self.eltern = ELTERN

    def _klassen_nur(self, refresh=False):
        return [{"id": i, "name": n, "schulhaus": "Dorf", "typ": "Klasse", "klassenlehrperson": "Lea Lehr"}
                for i, n in ((601, "6a"), (602, "5/6b"), (603, "5c"))]

    def _klassen_formular(self, kid):
        return [("real_class_0", self.formular[kid])], {}

    def schueler_der_klasse(self, k, schuljahr=0):
        return [{"id": i, "nachname": "", "vorname": ""} for i in self.kinder[k["id"]]]

    def _sj_start(self):
        return 2026

    def schullaufbahn(self, pid):
        return [{"schuljahr": 2026, "von": None, "bis": None, "felder": {"Jahrgangsstufe": self.kindstufe[pid]}}]

    def bezugspersonen(self, pid):
        return [{"person_id": p, "funktion": f, "sorgerecht": s} for p, f, s in self.eltern[pid]]

    def antwort(self, req):
        f = {k: v[0] for k, v in parse_qs(req.content.decode()).items()}
        seite = req.url.path.rsplit("/", 1)[-1]
        if seite == "ajax_functions_persons.php":
            assert set(f) == {"type", "edit_mode"} and f["type"] == "1", "nur die Ansicht darf umgestellt werden"
            self.edit = f["edit_mode"] == "1"
            self.verlauf.append(("ansicht", self.edit))
            return httpx.Response(200, text="")
        if seite == "show_reiter.php":
            self.gewaehlt = int(f["active_person"])
            return httpx.Response(200, text="<ul>" + "".join(f'<li id="li_{r}">{r}</li>' for r in PERSONEN[self.gewaehlt]) + "</ul>")
        assert seite == "show_person_details.php", seite
        reiter = f["active_section"]
        self.verlauf.append((self.gewaehlt, reiter))
        if self.stoerung and self.gewaehlt == self.stoerung[0]:
            raise self.stoerung[1]
        zeilen = "".join(feld(*x) for x in PERSONEN[self.gewaehlt][reiter]) if self.edit else ""
        return httpx.Response(200, text=f'<input type="checkbox" id="edit_mode" {"checked" if self.edit else ""}>'
                                        f"<table>{zeilen}</table>" + " " * 300)


def reiter_von(c, pid):
    return {r for p, r in c.verlauf if p == pid}


# ---------------------------------------------------------------- Klassen und Stufen
def test_klassen_mit_mischklasse_und_unklarer_stufe():
    assert KL.klassen(Escola(), 6) == {"klassen": [
        {"id": 601, "name": "6a", "schulhaus": "Dorf", "lehrperson": "Lea Lehr", "stufen": [6], "anzahl": 2},
        {"id": 602, "name": "5/6b", "schulhaus": "Dorf", "lehrperson": "Lea Lehr", "stufen": [5, 6], "anzahl": 1},
    ], "klassen_mit_unklarer_stufe": 1, "klassen_ohne_kinder": 0}


@pytest.mark.parametrize(("text", "stufe"), [("6", 6), ("6. Klasse", 6), ("1. Sek", 9), ("9", 9), ("2. Kindergarten", 0),
                                              ("mixclass", None), ("", None), (None, None), ("7", None), ("5./6. Klasse", None)])
def test_stufe_aus_text(text, stufe):
    assert KL.stufe_aus_text(text) == stufe


# ---------------------------------------------------------------- Liste
def test_liste_zweier_klassen_nur_mit_sorgeberechtigten():
    c = Escola()
    spalten = ["S_Name", "S_Vorname", "Klasse", "Stufe", "Escola-ID", "A_Name", "A_Vorname", "A_Mobile", "A_Beziehung", "A_Sorgeberechtigt", "B_Vorname"]
    r = KL.liste(c, [601, 602], 6, spalten)
    assert r["spalten"] == spalten
    assert r["zeilen"] == [
        ["Muster", "Mia", "6a", "6", "1", "Muster", "Anna", "079 000 00 11", "Mutter", "Ja", "Paul"],
        ["Muster", "Max", "6a", "6", "2", "Muster", "Anna", "079 000 00 11", "Mutter", "Ja", ""],
        ["Beispiel", "Bea", "5/6b", "6", "3", "", "", "", "", "", ""]]
    assert r["weggelassen"] == ["1 Kind ohne Stufe", "1 Person ohne bestätigtes Sorgerecht"]
    assert "Peter" not in json.dumps(r) and not reiter_von(c, 12)  # nicht einmal gelesen
    assert not {4, 5, 6} & {p for p, _ in c.verlauf}               # andere Stufen auch nicht
    assert sum(v == (11, "privat") for v in c.verlauf) == 1        # Mutter zweier Kinder nur einmal
    assert [v for v in c.verlauf if v[0] == "ansicht"] == [("ansicht", True), ("ansicht", False)] and c.edit is False


def test_nur_verlangte_reiter_und_werte():
    c = Escola()
    r = KL.liste(c, [601], 6, ["S_Name", "S_Heimatort", "Stufe"])
    assert reiter_von(c, 1) == {"name", "personalien"} and "756" not in json.dumps(r)
    c = Escola()
    r = KL.liste(c, [601], 6, ["S_AHV-Nummer", "Allergien", "Medikamente", "S_Anrede", "Stufe"])
    assert r["zeilen"] == [["756.0000.0000.01", "Nüsse", "6"], ["756.0000.0000.02", "", "6"]]
    assert r["spalten"] == ["S_AHV-Nummer", "Allergien", "Stufe"] and r["weggelassen"] == ["Medikamente", "S_Anrede"]


def test_teilweise_fehlendes_feld_wird_gemeldet():
    r = KL.liste(Escola(), [601, 602], 6, ["Allergien", "Stufe"])
    assert r["spalten"] == ["Allergien", "Stufe"] and "Allergien (bei 1 Kind nicht lesbar)" in r["weggelassen"]


def test_hoechstens_zwei_sorgeberechtigte():
    c = Escola()
    c.eltern = {1: [(i, "Mutter", "sorgeberechtigt") for i in (11, 12, 13)], 2: []}
    assert KL.liste(c, [601], 6, ["A_Name", "Stufe"])["weggelassen"] == ["1 weitere sorgeberechtigte Person (nur 2 je Kind)"]


def test_ansicht_bleibt_an_wenn_sie_an_war():
    c = Escola()
    c.edit = True
    KL.liste(c, [601], 6, ["S_Name", "Stufe"])
    assert c.edit is True and not [v for v in c.verlauf if v[0] == "ansicht"]


@pytest.mark.parametrize(("ausnahme", "status", "code"), [
    (httpx.ConnectError(GEHEIM), 502, "escola_fehler"), (httpx.ReadTimeout(GEHEIM), 504, "zeitlimit"),
    (SessionAbgelaufen(GEHEIM), 503, "sitzung_abgelaufen"), (ValueError(GEHEIM), 502, "antwort_unerwartet")])
def test_fehler_statt_teilliste(ausnahme, status, code, caplog):
    c = Escola(stoerung=(2, ausnahme))
    with pytest.raises(KL.ListenFehler) as e:
        KL.liste(c, [601], 6, ["S_Name", "Stufe"])
    assert (e.value.status, e.value.code) == (status, code) and GEHEIM not in caplog.text
    assert c.edit is False and c.frist is None
    assert KL.liste(Escola(), [601], 6, ["S_Name", "Stufe"])["zeilen"]  # Platz ist wieder frei


def test_keine_stille_teilliste():
    c = Escola()
    c.kinder[602] = []
    with pytest.raises(KL.ListenFehler, match="antwort_unerwartet"):
        KL.liste(c, [601, 602], 6, ["S_Name", "Stufe"])
    assert KL.klassen(c, 6)["klassen_ohne_kinder"] == 1

    def fehlerseite(req):
        if req.url.path.endswith("show_persons_of_group.php"):
            return httpx.Response(200, text="Bitte laden Sie die Seite neu.")
        return httpx.Response(200, text="ok")
    c = Escola()
    c._http._transport = httpx.MockTransport(fehlerseite)
    c.schueler_der_klasse = lambda k: EscolaClient.schueler_der_klasse(c, k)
    for abruf in (lambda: KL.klassen(c, 6), lambda: KL.liste(c, [601], 6, ["S_Name"])):
        with pytest.raises(KL.ListenFehler, match="antwort_unerwartet"):
            abruf()


def test_luecke_bei_einer_bezugsperson_wird_gemeldet(monkeypatch):
    monkeypatch.setitem(PERSONEN[13], "privat", [])
    r = KL.liste(Escola(), [601], 6, ["A_Mobile", "B_Mobile", "Stufe"])
    assert r["spalten"] == ["A_Mobile", "B_Mobile", "Stufe"] and r["weggelassen"][0] == "B_Mobile (bei 1 Person nicht lesbar)"


def test_kein_fehlertext_im_protokoll_auch_mit_schalter(monkeypatch, caplog):
    import datetime as dt
    monkeypatch.setenv("CONNECTORS_FEHLERTEXT_PROTOKOLL", (dt.date.today() + dt.timedelta(days=2)).isoformat())
    with pytest.raises(KL.ListenFehler):
        KL.liste(Escola(stoerung=(2, RuntimeError("Erika Erfunden ist ausgetreten"))), [601], 6, ["S_Name"])
    assert "RuntimeError" in caplog.text and "Erfunden" not in caplog.text


def test_abmelden_wartet_auf_laufenden_abruf():
    aufrufe = []
    def escola(req):
        aufrufe.append(str(req.url))
        return httpx.Response(200, text="ok")
    sp = A.SessionSpeicher(EscolaConfig(base_url="https://x/"), transport=httpx.MockTransport(escola))
    token, s = sp.neu(zweck=KL.ZWECK, hoechstens_sek=900)
    bereit, ende = threading.Event(), threading.Event()
    def abruf():
        with s.client._lock:
            bereit.set()
            ende.wait(5)
    t = threading.Thread(target=abruf)
    t.start()
    bereit.wait(5)
    s.bis = 0
    assert sp.get(token) is None and sp.anzahl() == 0 and not aufrufe and not s.client._http.is_closed
    ende.set()
    t.join()
    for _ in range(100):
        if s.client._http.is_closed:
            break
        time.sleep(0.02)
    assert s.client._http.is_closed and "logout" in aufrufe[0]
    assert A.keep_alive(s.client) is False  # beendet den Hintergrund-Thread nicht


def test_frist_bricht_ab_und_stellt_ansicht_zurueck(monkeypatch):
    monkeypatch.setattr(KL, "FRIST_SEKUNDEN", 0.2)
    c = Escola()
    alt = c.antwort
    def langsam(req):
        time.sleep(0.06)
        return alt(req)
    c._http._transport = httpx.MockTransport(langsam)
    with pytest.raises(KL.ListenFehler) as e:
        KL.liste(c, [601], 6, ["S_Name", "Stufe"])
    assert (e.value.status, e.value.code) == (504, "zeitlimit") and c.edit is False


def test_zeitlimit_kuerzt_wartezeit():
    c = EscolaClient(EscolaConfig(base_url="https://x/"), transport=httpx.MockTransport(lambda r: httpx.Response(200)))
    c.frist = time.monotonic() + 5
    assert c._http.get("a").request.extensions["timeout"]["read"] <= 5
    c.frist = time.monotonic() - 1
    with pytest.raises(Zeitlimit):
        c._http.get("a")


def test_obergrenze_gleichzeitig(monkeypatch):
    monkeypatch.setattr(KL, "_platz", threading.BoundedSemaphore(1))
    with KL._platz, pytest.raises(KL.ListenFehler, match="ausgelastet"):
        KL.klassen(Escola(), 6)
    c, bereit, ende = Escola(), threading.Event(), threading.Event()
    def halten():
        with c._lock:
            bereit.set()
            ende.wait(5)
    t = threading.Thread(target=halten)
    t.start()
    bereit.wait(5)
    try:
        with pytest.raises(KL.ListenFehler, match="abruf_laeuft"):
            KL.klassen(c, 6)
    finally:
        ende.set()
        t.join()


def test_unbekannte_spalte_klasse_und_fehlende_rechte(monkeypatch):
    for spalten in (["S_Passwort"], ["S_Name", "S_Name"]):
        c = Escola()
        with pytest.raises(KL.ListenFehler, match="spalte_nicht_erlaubt"):
            KL.liste(c, [601], 6, spalten)
        assert not c.zaehler
    with pytest.raises(KL.ListenFehler, match="klasse_unbekannt"):
        KL.liste(Escola(), [601, 999], 6, ["S_Name"])
    monkeypatch.setitem(PERSONEN[1], "name", [])
    with pytest.raises(KL.ListenFehler, match="rechte_fehlen"):
        KL.liste(Escola(), [601], 6, ["S_Name"])


# Spalten aus EduKSX-Registry, app/Escola/Lists/EscolaListColumns.php (Stand 28.12.2026)
REGISTRY_KIND = """S_Name S_Vorname S_Geburtsdatum Escola-ID S_AHV-Nummer S_Geschlecht S_Nationalität S_Erstsprache S_Umgangssprache
S_Anrede S_Titel S_Rufname S_Vornamen S_E-Mail S_Telefon_mobil S_Telefon_privat S_Adressart S_Strasse S_PLZ S_Ort S_Land
S_Herkunftsland S_Heimatort S_Zuzugsdatum S_Bildverwendung Schulhaus Klasse Klassenlehrplan Abteilung Lehrplanstatus Lehrperson
Externe_Schule Eintrittsdatum Eintritt_Kindergarten Schulort_Vorjahr BISTA-Code Notfallnummer_1 Notfallperson_1 Notfallnummer_2
Notfallperson_2 ISR Konfession Beschwerden Allergien Medikamente Bemerkungen Ernährungsform Schweinefleisch-Verzicht
Lebensmittel-Allergien Bemerkungen_Ernährung KLP_Name KLP_Vorname KLP_Telefon KLP_E-Mail Stufe"""
REGISTRY_BEZUG = """Beziehung Name Vorname E-Mail Mobile Anrede Titel Rufname Vornamen Geschlecht Geburtsdatum Telefon_privat
Telefon_Geschäft E-Mail_Geschäft c/o Strasse PLZ Ort Adressart Sorgeberechtigt Korrespondenzberechtigt"""


def test_spalten_decken_vertrag_mit_registry():
    kind = {t if t.startswith(("S_",)) and "_" not in t[2:] else (t[:2] + t[2:].replace("_", " ") if t.startswith("S_")
            else t.replace("_", " ")) for t in REGISTRY_KIND.split()}
    bezug = {f"{p}_{t.replace('_', ' ')}" for p in "AB" for t in REGISTRY_BEZUG.split()}
    assert kind | bezug == KL.SPALTEN


# ---------------------------------------------------------------- Schulen
def test_schulen_nur_https_und_gueltige_kuerzel(caplog):
    s = KL.schulen(SCHULEN + "; http=http://a.example/; Gross=https://b.example/; x@y=https://c.example/; "
                             "kto=https://u:p@d.example/; port=https://e.example:8443/; musterhausen=https://f.example/; leer=; kaputt")
    assert {k: v.base_url for k, v in s.items()} == {"musterhausen": "https://escola.musterhausen.example/",
                                                     "beispielwil": "https://escola.beispielwil.example/"}
    assert s["musterhausen"].schuleinheiten == {1: "Dorf"} and s["beispielwil"].schuleinheiten == {1: ""}
    assert "Eintrag 3" in caplog.text and "example" not in caplog.text
    assert KL.schulen("") == {}


# ---------------------------------------------------------------- Anmeldung und Schlüssel
class Login:
    """Nur die Anmeldung; merkt sich jede angefragte Adresse."""

    def __init__(self, antwort=None):
        self.antwort = antwort or {"success": True, "redirectUrl": "admin.php"}
        self.aufrufe = []

    def __call__(self, req):
        self.aufrufe.append((req.url.host, req.url.path, req.url.query.decode()))
        if isinstance(self.antwort, Exception):
            raise self.antwort
        if req.url.path == "/login.php":
            return httpx.Response(200, json=self.antwort)
        return httpx.Response(200, text="ok")


@pytest.fixture
def umgebung(monkeypatch):
    for k, v in {"ESCOLA_API_KEY": "hauptschluessel", "ESCOLA_LISTEN_API_KEY": "listenschluessel", "ESCOLA_SCHULEN": SCHULEN,
                 "ESCOLA_COOKIE": "PHPSESSID=dienstkonto", "ESCOLA_BASE_URL": "https://eigene.example/"}.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(A, "_ist_angemeldet", lambda c: True)
    return monkeypatch


def app(fake=None):
    fake = fake or Login()
    return TestClient(create_app(transport=httpx.MockTransport(fake))), fake


def anmelden(t, **mehr):
    return t.post("/api/v1/auth/login", headers=LISTE, json={"benutzername": "u", "passwort": "p", "schule": "musterhausen",
                                                              "zweck": "klassenliste", **mehr})


def test_login_mit_kuerzel(umgebung):
    t, fake = app()
    r = anmelden(t, dauer_stunden=24)
    assert r.status_code == 200 and r.json()["status"] == "angemeldet"
    assert {h for h, _, _ in fake.aufrufe} == {"escola.musterhausen.example"}
    umgebung.setattr(KL, "klassen", lambda c, stufe: {"adresse": str(c._http.base_url), "stufe": stufe})
    k = t.get(KLASSEN, headers={**LISTE, "X-Escola-Session": r.json()["session"]})
    assert k.json() == {"adresse": "https://escola.musterhausen.example/", "stufe": 6} and k.headers["cache-control"] == "no-store"


@pytest.mark.parametrize(("mehr", "status", "code"), [
    ({"schule": "unbekannt"}, 404, "schule_unbekannt"), ({"schule": None}, 404, "schule_unbekannt"),
    ({"schule": "https://fremd.example/"}, 404, "schule_unbekannt"), ({"zweck": None}, 403, "zweck_nicht_erlaubt"),
    ({"zweck": "alles"}, 422, "anfrage_ungueltig"), ({"benutzername": None}, 422, "anfrage_ungueltig")])
def test_login_abgelehnt_ohne_anfrage(umgebung, mehr, status, code):
    t, fake = app()
    r = anmelden(t, passwort="streng-geheim", **mehr)
    assert (r.status_code, r.json()["fehler"]) == (status, code)
    assert "streng-geheim" not in r.text and "fremd" not in r.text and not fake.aufrufe


@pytest.mark.parametrize(("antwort", "status", "code"), [
    ({"success": False, "errorMessage": GEHEIM}, 401, "anmeldung_fehlgeschlagen"),
    ({"success": True, "passwordUpdateRequired": True}, 409, "passwort_aenderung_noetig"),
    (httpx.ConnectError(GEHEIM), 502, "escola_fehler")])
def test_login_fehler_nur_als_code(umgebung, antwort, status, code):
    t, _ = app(Login(antwort))
    r = anmelden(t)
    assert (r.status_code, r.json()["fehler"]) == (status, code) and GEHEIM not in r.text and "session" not in r.json()


def test_schluessel_sind_getrennt(umgebung):
    """Der Schlüssel für Listen öffnet nichts anderes, der Hauptschlüssel keine Listen. Geprüft an jeder Route."""
    t, _ = app()
    session = anmelden(t).json()["session"]
    geprueft = 0
    for route in t.app.routes:
        for methode in getattr(route, "methods", None) or ():
            if not route.path.startswith("/api/v1/") or methode in ("HEAD", "OPTIONS"):
                continue
            pfad = route.path.replace("{", "").replace("}", "")
            pfad = "/".join("1" if a and b != a else b for a, b in zip(route.path.split("/"), pfad.split("/")))
            liste = route.path in KL.PFADE
            if not liste and not route.path.startswith("/api/v1/auth/"):
                r = t.request(methode, pfad, headers={**LISTE, "X-Escola-Session": session}, json={})
                assert r.status_code == 403 and r.json()["fehler"] == "nicht_erlaubt", (methode, route.path, r.status_code)
                geprueft += 1
            if liste:
                r = t.request(methode, pfad, headers={**HAUPT, "X-Escola-Session": session}, json=AUFTRAG)
                assert r.status_code == 403
    assert geprueft > 50


def test_sitzungen_sind_getrennt(umgebung):
    t, _ = app()
    liste = anmelden(t).json()["session"]
    haupt = t.post("/api/v1/auth/login", headers=HAUPT, json={"benutzername": "u", "passwort": "p"}).json()["session"]
    assert t.get("/api/v1/auth/status", headers={**HAUPT, "X-Escola-Session": liste}).status_code == 401
    assert t.get("/api/v1/classes", headers={**HAUPT, "X-Escola-Session": liste}).status_code == 401
    for s in (haupt, "unbekannt", ""):
        r = t.get(KLASSEN, headers={**LISTE, "X-Escola-Session": s})
        assert (r.status_code, r.json()["fehler"]) == (401, "sitzung_abgelaufen")
    assert t.get(KLASSEN, headers=LISTE).status_code == 401  # nie das Dienstkonto aus ESCOLA_COOKIE
    assert t.get(KLASSEN).status_code == 401


def test_zweck_nur_mit_eigenem_schluessel(umgebung):
    t, fake = app()
    for mehr in ({"zweck": "klassenliste", "schule": "musterhausen"}, {"schule": "musterhausen"}):
        r = t.post("/api/v1/auth/login", headers=HAUPT, json={"benutzername": "u", "passwort": "p", **mehr})
        assert r.status_code == 403
    assert not fake.aufrufe


@pytest.mark.parametrize("wert", ["", "hauptschluessel"])
def test_ohne_eigenen_schluessel_ausgeschaltet(umgebung, wert):
    umgebung.setenv("ESCOLA_LISTEN_API_KEY", wert)
    t, _ = app()
    for k in (HAUPT, {"X-API-Key": wert}):
        assert t.get(KLASSEN, headers=k).status_code in (401, 403)


def test_auch_ohne_hauptschluessel_gesperrt(umgebung):
    umgebung.setenv("ESCOLA_API_KEY", "")  # Entwicklung: alles offen, Listen trotzdem nicht
    t, _ = app()
    assert t.get(KLASSEN).status_code == 403


def test_sitzung_endet_nach_15_minuten(umgebung):
    t, fake = app()
    umgebung.setattr(KL, "klassen", lambda c, stufe: {})
    kopf = {**LISTE, "X-Escola-Session": anmelden(t).json()["session"]}
    start = time.time()
    umgebung.setattr(A.time, "time", lambda: start + 14 * 60)
    assert t.get(KLASSEN, headers=kopf).status_code == 200
    umgebung.setattr(A.time, "time", lambda: start + 15 * 60 + 5)  # Nutzung verlängert nicht
    assert t.get(KLASSEN, headers=kopf).status_code == 401
    assert "logout" in fake.aufrufe[-1][2]


def test_zweiter_faktor_nur_codes(umgebung):
    t, _ = app()
    kopf = {**LISTE, "X-Escola-Session": anmelden(t).json()["session"]}
    def falsch(*_):
        raise A.LoginFehler(GEHEIM)
    umgebung.setattr(A, "zwei_faktor_code", falsch)
    umgebung.setattr(A, "app_status", lambda c, tok: {"status": "ausstehend", "escola": GEHEIM})
    r = t.post("/api/v1/auth/2fa", headers=kopf, json={"code": "000000"})
    assert (r.status_code, r.json()["fehler"]) == (401, "code_ungueltig") and GEHEIM not in r.text
    assert t.get("/api/v1/auth/2fa/app/abc", headers=kopf).json() == {"status": "ausstehend"}


def test_zweiter_faktor_netzfehler_als_code(umgebung):
    t, fake = app()
    kopf = {**LISTE, "X-Escola-Session": anmelden(t).json()["session"]}
    fake.antwort = httpx.ConnectError(GEHEIM)
    for methode, pfad, body in (("GET", "2fa/methods", None), ("POST", "2fa", {"code": "1"}), ("POST", "2fa/resend", None),
                                ("POST", "2fa/method", {"methode": "sms"}), ("POST", "2fa/app", None), ("GET", "2fa/app/abc", None)):
        r = t.request(methode, f"/api/v1/auth/{pfad}", headers=kopf, json=body)
        assert (r.status_code, r.json().get("fehler")) == (502, "escola_fehler") and GEHEIM not in r.text, pfad


def test_liste_ueber_http(umgebung):
    t, _ = app()
    kopf = {**LISTE, "X-Escola-Session": anmelden(t).json()["session"]}
    umgebung.setattr(A.SessionSpeicher, "get", lambda self, tok: A.Sitzung(Escola(), status="angemeldet", zweck=KL.ZWECK))
    r = t.post("/api/v1/import-lists", headers=kopf, json=AUFTRAG)
    assert r.json()["zeilen"] == [["Muster", "6"], ["Muster", "6"]] and r.headers["cache-control"] == "no-store"
    for falsch in ({"klassen": []}, {"stufe": 5}, {"stufe": "geheim"}, {"klassen": list(range(1, 102))}):
        r = t.post("/api/v1/import-lists", headers=kopf, json={**AUFTRAG, **falsch})
        assert r.status_code == 422 and r.json()["fehler"] == "anfrage_ungueltig" and "geheim" not in r.text
    r = t.post("/api/v1/import-lists", headers=kopf, json={**AUFTRAG, "spalten": ["Passwort"]})
    assert r.status_code == 422 and r.json()["fehler"] == "spalte_nicht_erlaubt" and "Passwort" not in r.text
