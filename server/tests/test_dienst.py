"""Öffentlicher Dienst (``server/dienst``): Anmeldung, Sitzungen, Rechte, Basisdienste. Ohne Netzwerk, alles erfunden."""
from __future__ import annotations

import base64
import json
import logging
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, parse_qsl

import httpx
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dienst import app as dienst_app  # noqa: E402
from dienst import anmeldung, basis, intern  # noqa: E402
from dienst.app import create_app  # noqa: E402
from dienst.speicher import Speicher  # noqa: E402
from shared import ausgehend, katalog  # noqa: E402
from shared.sitzung import Sitzung, aktuell  # noqa: E402

APIS_ORDNER = Path(__file__).resolve().parents[2] / "apis"
PASSWORT = "sehr-geheimes-Passwort-1"
GUID = "11111111-2222-4333-8444-555555555555"
FORMULAR = '<form action="{}" method="post"><input type="hidden" name="{}" value="t1"><input type="password" name="p"></form>'


class Uhr:
    def __init__(self) -> None:
        self.zeit = 1_000_000.0

    def __call__(self) -> float:
        return self.zeit


# ----------------------------------------------------------------------------------------------- Nachgebaute Systeme
class Escola:
    """Anmeldung mit 2FA, Personenlisten sind leer, Dokumente einer erfundenen Person 650."""

    def __init__(self, zwei_faktor: bool = True) -> None:
        self.zwei_faktor = zwei_faktor
        self.sitzungen: dict[str, str] = {}
        self.abgemeldet = 0
        self.wach = 0
        self.dateien = [{"folderFileId": 900, "name": "alt", "extension": "pdf"}]

    def __call__(self, r: httpx.Request) -> httpx.Response:
        assert r.url.host == "schule.example"
        sid = dict(t.split("=", 1) for t in r.headers.get("cookie", "").split("; ") if "=" in t).get("PHPSESSID", "")
        pfad = r.url.path
        ordner = {"id": 63, "name": "Dokumente", "path": [{"id": 63, "name": "Dokumente"}], "folders": [],
                  "files": self.dateien}
        if pfad == "/escola/login":
            sid = f"sid{len(self.sitzungen)}"
            self.sitzungen[sid] = "neu"
            return httpx.Response(200, html="<title>Escola - Login</title>", headers={"set-cookie": f"PHPSESSID={sid}; path=/"})
        if pfad == "/login.php":
            if PASSWORT.encode() not in r.content:
                return httpx.Response(200, json={"success": False, "errorMessage": "Benutzername oder Passwort falsch"})
            self.sitzungen[sid] = "2fa" if self.zwei_faktor else "ok"
            return httpx.Response(200, json={"success": True, "twoFactorRequired": self.zwei_faktor, "redirectUrl": "admin.php"})
        if pfad.endswith("/logged-in-person"):
            return httpx.Response(200, json={"data": {"twoFactorMethods": [{"id": "totp", "label": "App", "preselected": True}]}})
        if pfad.endswith("/two-factor/method"):
            return httpx.Response(200, json={})
        if pfad.endswith("/two-factor/verification"):
            if json.loads(r.content)["code"] != "123456":
                return httpx.Response(422, json={"message": "Code falsch"})
            self.sitzungen[sid] = "ok"
            return httpx.Response(200, json={"data": {"success": True}})
        if pfad.endswith("/session/keep-alive"):
            self.wach += 1
            return httpx.Response(200, json={})
        if self.sitzungen.get(sid) != "ok":
            return httpx.Response(302, headers={"location": "/escola/login"})
        if pfad == "/admin.php" and b"logout" in r.url.query:
            self.abgemeldet += 1
            return httpx.Response(200)
        if pfad == "/admin.php":
            return httpx.Response(200, html="<title>Escola</title> unifiedClassOrWorkgroupChooser")
        if pfad.endswith("/students/650"):
            return httpx.Response(200, json={"data": {"rootFolderId": 63}})
        if pfad.endswith("/650/folders/63"):
            return httpx.Response(200, json={"data": ordner})
        if pfad.endswith("/650/folders/63/files"):
            self.dateien.append({"folderFileId": 901, "name": "neu", "extension": "pdf"})
            return httpx.Response(200, json={"data": {"folderFileId": 901}})
        if pfad.endswith("/650/folder-files/900"):
            return httpx.Response(200, content=b"<script>x</script>", headers={
                "content-type": "text/html", "content-disposition": 'inline; filename="alt.html"', "set-cookie": "a=b"})
        return httpx.Response(404)


class CmiWeb:
    """Anmeldung über die Weboberfläche von CMI und Suche nach Kontakten."""

    def __init__(self) -> None:
        self.passwoerter = 0

    def __call__(self, r: httpx.Request) -> httpx.Response:
        assert r.url.host.endswith(".cmicloud.ch")
        if r.url.path == "/config.json":
            return httpx.Response(200, json={"auth": {"issuer": "https://login.cmicloud.ch", "clientId": "webClient"},
                                             "apiBaseUrl": "https://proxy.cmicloud.ch/schule/webapiprivate/api"})
        if r.url.path == "/connect/authorize":
            self.zustand = r.url.params["state"]
            return httpx.Response(302, headers={"location": "https://login.cmicloud.ch/Account/Login"})
        if r.url.path == "/Account/Login" and r.method == "GET":
            return httpx.Response(200, html=FORMULAR.format("/Account/Login", "__RequestVerificationToken"))
        if r.url.path == "/Account/Login":
            f = parse_qs(r.content.decode())
            assert f["__RequestVerificationToken"] == ["t1"]
            self.passwoerter += 1
            if f["Password"] != [PASSWORT]:
                return httpx.Response(200, html=FORMULAR.format("/Account/Login", "__RequestVerificationToken"))
            return httpx.Response(302, headers={"location": "https://schule.cmicloud.ch/#/security/signin?_&access_token="
                                                            f"cmi-token&expires_in=3600&state={self.zustand}"})
        assert r.headers["authorization"] == "Bearer cmi-token" and PASSWORT.encode() not in r.content
        if r.url.path.endswith("/ExecuteFacetedSearch"):
            return httpx.Response(200, json={"totalCount": 1, "hits": [GUID], "entities": {GUID: {
                "guid": GUID, "name": "Muster", "vorname": "Lea", "email": "lea.muster@schule.example"}}})
        return httpx.Response(404)


def slplaner(r: httpx.Request) -> httpx.Response:
    if r.url.path == "/my/users/sign_in" and r.method == "GET":
        return httpx.Response(200, html=FORMULAR.format("/my/users/sign_in", "authenticity_token"),
                              headers={"set-cookie": "_s=vor; path=/"})
    if r.url.path == "/my/users/sign_in":
        f = parse_qs(r.content.decode())
        if f["user[password]"] != [PASSWORT] or f["authenticity_token"] != ["t1"]:
            return httpx.Response(422, html=FORMULAR.format("/my/users/sign_in", "authenticity_token"))
        return httpx.Response(303, headers={"location": "/my", "set-cookie": "_s=angemeldet; path=/"})
    if "_s=angemeldet" not in r.headers.get("cookie", ""):
        return httpx.Response(302, headers={"location": "/my/users/sign_in"})
    if r.url.path == "/personen":
        return httpx.Response(200, json=[{"id": 7, "name": "Beispiel", "vorname": "Beat"}])
    return httpx.Response(404)


class Entra:
    def __init__(self) -> None:
        self.neu: dict = {}

    def __call__(self, r: httpx.Request) -> httpx.Response:
        if r.url.host == "login.microsoftonline.com":
            ok = parse_qs(r.content.decode())["client_secret"] == [PASSWORT]
            return httpx.Response(200 if ok else 401, json={"access_token": "graph", "expires_in": 3600} if ok else {})
        assert r.headers["authorization"] == "Bearer graph"
        if r.url.path == "/v1.0/users" and r.method == "POST":
            self.neu = json.loads(r.content)
            return httpx.Response(201, json={"id": GUID})
        if r.url.path == "/v1.0/users":
            if r.url.params.get("$skiptoken") == "seite2":
                return httpx.Response(200, json={"value": [{"id": "2", "displayName": "Beat Beispiel", "accountEnabled": False}]})
            return httpx.Response(200, json={
                "value": [{"id": "1", "givenName": "Lea", "surname": "Muster", "displayName": "Lea Muster",
                           "mail": "lea.muster@schule.example", "accountEnabled": True}],
                "@odata.nextLink": "https://graph.microsoft.com/v1.0/users?$skiptoken=seite2"})
        return httpx.Response(404)


# ----------------------------------------------------------------------------------------------- Aufbau
@pytest.fixture
def uhr() -> Uhr:
    return Uhr()


@pytest.fixture
def client(uhr: Uhr, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setattr(anmeldung, "TRANSPORT", {})
    # Zugänge des Connector-Servers: dürfen in keiner Sitzung wirken
    for name in ("SLPLANER_TOKEN", "ENTRA_CLIENT_SECRET", "CMI_TOKEN", "ESCOLA_COOKIE", "JAMF_CLIENT_SECRET"):
        monkeypatch.setenv(name, "zugang-des-servers")
    for name in ("SCHREIBEN", "LOESCHEN", "DOKUMENTE"):
        monkeypatch.setenv("ESCOLA_" + name, "1")
        monkeypatch.setenv("ENTRA_" + name, "1")
    monkeypatch.setenv("DIENST_LIMIT_PRO_MINUTE", "100000")  # das Limit selbst prüft shared/tests/test_vertrag.py
    monkeypatch.setenv("DIENST_ANMELDUNGEN_PRO_MINUTE", "50")
    monkeypatch.setenv("DIENST_CONNECTORS", "alle")
    monkeypatch.setenv("DIENST_FREIGABEN", "*")
    return TestClient(create_app(Speicher(uhr=uhr)), base_url="https://dienst.example", raise_server_exceptions=False)


def system(name: str, handler) -> None:
    anmeldung.TRANSPORT[name] = httpx.MockTransport(handler)


def anmelden(client: TestClient, connector: str, zugang: dict | None = None, **mehr) -> httpx.Response:
    return client.post("/api/v1/sessions", json={"connector": connector, "zugang": zugang or {}, **mehr})


def kopf(r: httpx.Response) -> dict[str, str]:
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


ESCOLA = {"base_url": "https://schule.example", "benutzer": "lea", "passwort": PASSWORT}
ENTRA = {"tenant_id": GUID, "client_id": "app", "client_secret": PASSWORT}


# ----------------------------------------------------------------------------------------------- Verzeichnis
def test_verzeichnis_nennt_alle_apis_des_repositorys(client: TestClient) -> None:
    d = client.get("/api/v1/connectors").json()["connectors"]
    apis = {p.parent.name for p in (Path(__file__).resolve().parents[2] / "apis").glob("[!_]*/api.json")}
    assert {c["name"] for c in d} == apis == set(basis.DIENSTE)
    for c in d:
        assert c["anmeldung"] and c["titel"]
        e = client.get(f"/api/v1/connectors/{c['name']}/endpoints").json()
        assert e["anzahl"] > 0
        assert all(x["path"].startswith(f"/{c['name']}/api/v1/") for x in e["endpunkte"])
        assert not [x for x in e["endpunkte"] if "/auth/" in x["path"] or "/import-lists" in x["path"] or x["path"].endswith("/webhook")]
        assert client.get(f"/api/v1/connectors/{c['name']}/openapi.json").status_code == 200
    assert client.get("/api/v1/connectors/unbekannt").status_code == 404
    assert client.get("/openapi.json").status_code == 200


# ----------------------------------------------------------------------------------------------- Zugang
def test_ohne_token_ist_keine_api_erreichbar(client: TestClient) -> None:
    for name in anmeldung.CONNECTORS:
        assert client.get(f"/{name}/api/v1/status").status_code == 401
        assert client.get(f"/{name}/api/v1/status", headers={"X-API-Key": "sitzung"}).status_code == 401
        for pfad in ("docs", "openapi.json", "plugin.json", "login", "testseite", "health", "up"):
            assert client.get(f"/{name}/{pfad}").status_code == 404, pfad
    assert client.get("/api/v1/services").status_code == 401
    assert client.get("/api/v1/services/users", headers={"Authorization": "Bearer eks_falsch"}).status_code == 401


def test_modus_normal_sperrt_alle_endpunkte_und_erweitert_oeffnet_nur_den_eigenen_connector(client: TestClient) -> None:
    h = kopf(anmelden(client, "sbb"))
    assert client.get("/sbb/api/v1/status", headers=h).status_code == 403
    assert client.patch("/api/v1/sessions/current", headers=h, json={"modus": "erweitert"}).json()["basis"] == "/sbb/api/v1"
    r = client.get("/sbb/api/v1/status", headers=h)
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store" and "sandbox" in r.headers["content-security-policy"]
    assert client.get("/escola/api/v1/status", headers=h).status_code == 403
    assert client.get("/sbb/docs", headers=h).status_code == 404
    assert aktuell() is None


def test_zugaenge_des_servers_gelten_in_keiner_sitzung(client: TestClient) -> None:
    gesehen: list[httpx.Request] = []

    def jamf(r: httpx.Request) -> httpx.Response:
        gesehen.append(r)
        return httpx.Response(200, json={"access_token": "t", "expires_in": 600, "results": []})

    system("jamf", jamf)
    r = anmelden(client, "jamf", {"base_url": "https://jamf.example", "client_id": "a"})
    assert r.status_code == 400 and "Client-Secret" in r.json()["detail"]
    h = kopf(anmelden(client, "jamf", {"base_url": "https://jamf.example", "client_id": "a", "client_secret": "b"}, modus="erweitert"))
    assert client.get("/jamf/api/v1/version", headers=h).status_code == 200
    assert client.patch("/jamf/api/v1/mobile-devices/1", headers=h, json={}).status_code == 403
    assert not any(b"zugang-des-servers" in q.content or "zugang-des-servers" in str(q.headers) for q in gesehen)


def test_zwei_personen_sehen_nur_ihre_eigene_sitzung(client: TestClient) -> None:
    entra = Entra()
    system("entra", entra)
    system("slplaner", slplaner)
    a = kopf(anmelden(client, "entra", ENTRA, modus="erweitert"))
    b = kopf(anmelden(client, "slplaner", {"benutzer": "beat", "passwort": PASSWORT}))
    assert client.get("/api/v1/services/users", headers=b).json()["personen"][0]["nachname"] == "Beispiel"
    assert client.get("/entra/api/v1/users", headers=b).status_code == 403
    assert client.get("/entra/api/v1/users", headers=a).status_code == 200
    assert client.delete("/api/v1/sessions/current", headers=b).status_code == 204
    assert client.get("/api/v1/sessions/current", headers=b).status_code == 401
    assert client.get("/api/v1/sessions/current", headers=a).status_code == 200


# ----------------------------------------------------------------------------------------------- Escola
def test_escola_mit_zweitem_schritt_dokumenten_und_abmelden(client: TestClient, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    e = Escola()
    system("escola", e)
    r = anmelden(client, "escola", ESCOLA, rechte=["dokumente", "schreiben"], modus="erweitert")
    h = kopf(r)
    assert r.json()["status"] == "2fa_erforderlich" and r.json()["methode"] == "totp"
    assert client.get("/api/v1/services/documents?person=650", headers=h).status_code == 401
    assert client.get("/escola/api/v1/classes", headers=h).status_code == 401
    assert client.post("/api/v1/sessions/current/2fa", headers=h, json={"code": "000000"}).status_code == 401
    assert client.post("/api/v1/sessions/current/2fa", headers=h, json={"code": "123 456"}).json()["status"] == "angemeldet"
    assert client.post("/api/v1/sessions/current/2fa", headers=h, json={"code": "123456"}).status_code == 409

    d = client.get("/api/v1/services/documents?person=650", headers=h).json()
    assert d["dokumente"][0]["id"] == "900" and d["dokumente"][0]["name"] == "alt.pdf"
    assert client.get("/api/v1/services/documents", headers=h).status_code == 400
    r = client.get("/api/v1/services/documents/900/content?person=650", headers=h)
    assert r.content == b"<script>x</script>" and r.headers["content-disposition"].startswith("attachment")
    assert "set-cookie" not in r.headers
    datei = {"datei": ("C:\\Ordner\\neu.pdf", b"%PDF-1.7", "application/pdf")}
    p = client.post("/api/v1/services/documents?person=650&probelauf=true", headers=h, files=datei)
    assert p.status_code == 200 and p.json()["probelauf"] is True and len(e.dateien) == 1
    p = client.post("/api/v1/services/documents?person=650", headers=h, files=datei)
    assert p.status_code == 201 and p.json()["id"] == "901" and p.json()["name"] == "neu.pdf"

    assert client.get("/escola/api/v1/students/650/documents", headers=h).status_code == 200
    assert client.post("/escola/api/v1/auth/login", headers=h, json={}).status_code == 404
    assert client.delete("/escola/api/v1/students/650/documents/900?probelauf=false", headers=h).status_code == 403
    assert client.delete("/api/v1/sessions/current", headers=h).status_code == 204
    assert e.abgemeldet == 1
    assert PASSWORT not in caplog.text and "lea" not in caplog.text and "eks_" not in caplog.text


def test_escola_ohne_rechte_liest_keine_dokumente_und_schreibt_nicht(client: TestClient) -> None:
    system("escola", Escola(zwei_faktor=False))
    h = kopf(anmelden(client, "escola", ESCOLA, modus="erweitert"))
    assert client.get("/api/v1/services/documents?person=650", headers=h).status_code == 403
    assert client.get("/escola/api/v1/students/650/documents", headers=h).status_code == 403
    person = {"vorname": "Lea", "nachname": "Muster", "art": "schueler", "geschlecht": "w", "schulhaus": "Schule"}
    assert client.post("/api/v1/services/users", headers=h, json=person).status_code == 403
    assert client.post("/api/v1/services/users?probelauf=true", headers=h, json=person).json()["angelegt"] is False
    assert client.patch("/api/v1/sessions/current", headers=h, json={"rechte": ["schreiben"]}).status_code == 403


def test_zu_viele_falsche_codes_beenden_die_sitzung(client: TestClient) -> None:
    system("escola", Escola())
    h = kopf(anmelden(client, "escola", ESCOLA))
    codes = [client.post("/api/v1/sessions/current/2fa", headers=h, json={"code": "000000"}).status_code for _ in range(7)]
    assert codes == [401] * 5 + [429, 401]


# ----------------------------------------------------------------------------------------------- CMI, SL-Planer, Entra
def test_cmi_web_anmeldung_und_kontakte(client: TestClient) -> None:
    cmi = CmiWeb()
    system("cmi", cmi)
    zugang = {"mandant": "schule", "benutzer": "lea", "passwort": PASSWORT}
    assert anmelden(client, "cmi", {**zugang, "passwort": "falsch"}).json()["detail"] == "Benutzername oder Passwort ist falsch"
    assert anmelden(client, "cmi", {**zugang, "mandant": "boese.example/"}).status_code == 400
    r = anmelden(client, "cmi", zugang)
    h = kopf(r)
    assert "cmi-token" not in r.text and cmi.passwoerter == 2
    d = client.get("/api/v1/services/users?q=Muster", headers=h).json()
    assert d["personen"] == [{"id": GUID, "vorname": "Lea", "nachname": "Muster", "anzeige": "Muster Lea",
                              "email": "lea.muster@schule.example", "gruppe": None, "art": None, "aktiv": None}]
    assert client.get("/api/v1/services/users", headers=h).status_code == 400


def test_cmi_dokumente_vom_kontakt_aus(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    """Kontakt → Dossier → Dokumente: ein Dossier öffnet sich direkt, mehrere stehen zur Wahl."""
    dossiers = [f"0000000{n}-0000-4000-8000-000000000000" for n in (1, 2)]
    vorhanden = dossiers[:1]
    abgelegt: list[str] = []

    async def json_(self, methode: str, pfad: str, abfrage=None, body=None, inhalt=b"", art=""):
        for d in dossiers:
            if pfad == f"/api/v1/dossiers/{d}/documents":
                if methode == "POST":
                    abgelegt.append(d)
                    return {"guid": GUID}
                return [{"guid": GUID, "displayName": "Zeugnis"}]
        if pfad == f"/api/v1/contacts/{GUID}/dossiers":
            return [{"dossier_guid": d, "dossiertitel": f"Dossier {d[7]}"} for d in vorhanden]
        if pfad == f"/api/v1/classes/{GUID}/students":
            return [{"lernendendossier": dossiers[0], "name": "Muster", "vorname": "Lea", "klassenstufe": "2. Klasse"}]
        raise intern.Antwort(404, {"detail": "nicht gefunden"})

    system("cmi", CmiWeb())
    h = kopf(anmelden(client, "cmi", {"mandant": "schule", "benutzer": "lea", "passwort": PASSWORT},
                      rechte=["dokumente", "schreiben"]))
    monkeypatch.setattr(intern.Rufer, "json", json_)
    pfad, datei = f"/api/v1/services/documents?person={GUID}", {"datei": ("a.pdf", b"%PDF", "application/pdf")}

    d = client.get(pfad, headers=h).json()
    assert d["ordner"]["id"] == dossiers[0] and [x["name"] for x in d["dokumente"]] == ["Zeugnis"]
    assert client.post(pfad, headers=h, files=datei).status_code == 201 and abgelegt == dossiers[:1]

    vorhanden.append(dossiers[1])
    d = client.get(pfad, headers=h).json()
    assert d["dokumente"] == [] and [x["id"] for x in d["unterordner"]] == dossiers
    assert client.get(f"{pfad}&ordner={dossiers[1]}", headers=h).json()["ordner"]["id"] == dossiers[1]
    r = client.post(pfad, headers=h, files=datei)
    assert r.status_code == 409 and dossiers[1] in r.json()["detail"] and len(abgelegt) == 1

    direkt = f"/api/v1/services/documents?person={dossiers[1]}"
    assert client.get(direkt, headers=h).json()["dokumente"][0]["id"] == GUID
    assert client.post(direkt, headers=h, files=datei).status_code == 201 and abgelegt[-1] == dossiers[1]
    assert client.get(f"/api/v1/services/documents?person={GUID[:-1]}9", headers=h).status_code == 404

    m = client.get(f"/api/v1/services/groups/{GUID}/members", headers=h).json()["personen"]
    assert [(x["id"], x["nachname"], x["gruppe"]) for x in m] == [(dossiers[0], "Muster", "2. Klasse")]


def test_passwort_bleibt_nach_dem_transparenten_login_nicht_im_speicher(client: TestClient) -> None:
    system("escola", Escola(zwei_faktor=False))
    system("cmi", CmiWeb())
    system("slplaner", slplaner)
    kopf(anmelden(client, "escola", ESCOLA))
    kopf(anmelden(client, "cmi", {"mandant": "schule", "benutzer": "lea", "passwort": PASSWORT}))
    kopf(anmelden(client, "slplaner", {"benutzer": "lea", "passwort": PASSWORT}))
    for e in client.app.state.speicher._e.values():
        assert PASSWORT not in str(e.sitzung._werte) and PASSWORT not in repr(e.sitzung)


def confluence(r: httpx.Request) -> httpx.Response:
    p, frage = r.url.path, r.url.params
    if r.url.host == "api.media.atlassian.com":
        assert "authorization" not in r.headers
        return httpx.Response(200, content=b"%PDF", headers={"content-type": "application/pdf"})
    assert r.url.host == "schule.atlassian.net"
    if r.headers["authorization"] != "Basic " + base64.b64encode(f"lea@schule.example:{PASSWORT}".encode()).decode():
        return httpx.Response(401)
    person = {"accountId": "a1", "displayName": "Lea Muster", "email": ""}
    if p.endswith("/user/current"):
        return httpx.Response(200, json=person)
    if p.endswith("/search/user"):
        assert frage["cql"] == 'user.fullname~"mus ter"'
        return httpx.Response(200, json={"results": [{"user": person}], "_links": {}})
    if p.endswith("/v2/spaces"):
        if frage.get("cursor") == "zwei":
            return httpx.Response(200, json={"results": [{"id": "8", "name": "Schulleitung"}], "_links": {}})
        return httpx.Response(200, json={"results": [{"id": "7", "name": "ICT"}],
                                         "_links": {"next": "/wiki/api/v2/spaces?limit=250&cursor=zwei"}})
    if p.endswith("/spaces/7/pages"):
        assert frage["depth"] == "root"
        return httpx.Response(200, json={"results": [{"id": "70", "title": "Drucker"}], "_links": {}})
    if p.endswith("/pages/70"):
        return httpx.Response(200, json={"id": "70", "title": "Drucker"})
    if p.endswith("/pages/70/direct-children"):
        return httpx.Response(200, json={"results": [{"id": "71", "title": "Toner"}], "_links": {}})
    if p.endswith("/pages/70/attachments"):
        return httpx.Response(200, json={"results": [{"id": "att9", "title": "Anleitung.pdf", "pageId": "70"}], "_links": {}})
    if p.endswith("/attachments/att9"):
        return httpx.Response(200, json={"id": "att9", "title": "Anleitung.pdf", "pageId": "70"})
    if p.endswith("/content/70/child/attachment/att9/download"):
        return httpx.Response(302, headers={"location": "https://api.media.atlassian.com/file/9"})
    if p.endswith("/content/70/child/attachment") and r.method == "POST":
        assert b'filename="neu.pdf"' in r.content and b'name="minorEdit"' in r.content
        return httpx.Response(200, json={"results": [{"id": "att10", "title": "neu.pdf"}]})
    return httpx.Response(404)


def test_unlesbare_antwort_ist_kein_interner_fehler(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from sbb_api import app as sbb

    monkeypatch.setattr(sbb.fa, "transport", httpx.MockTransport(lambda r: httpx.Response(200, json="Wartung")))
    r = client.get("/api/v1/services/connections?von=A&nach=B", headers=kopf(anmelden(client, "sbb", {})))
    assert r.status_code == 502 and r.json()["detail"] == "Das Fremdsystem hat fehlerhaft geantwortet."


def test_confluence_bereiche_seiten_und_anhaenge(client: TestClient) -> None:
    system("confluence", confluence)
    zugang = {"seite": "schule", "benutzer": "lea@schule.example", "token": PASSWORT}
    assert anmelden(client, "confluence", {**zugang, "token": "falsch"}).status_code == 401
    assert anmelden(client, "confluence", {**zugang, "seite": "boese.example/"}).status_code == 400
    h = kopf(anmelden(client, "confluence", zugang, rechte=["dokumente", "schreiben"]))
    pfad = "/api/v1/services/documents"

    def ordner(o: str = "") -> dict:
        return client.get(pfad, params={"ordner": o} if o else {}, headers=h).json()

    assert [u["id"] for u in ordner()["unterordner"]] == ["bereich:7", "bereich:8"]
    assert ordner("bereich:7")["unterordner"] == [{"id": "70", "name": "Drucker"}]
    d = ordner("70")
    assert d["unterordner"] == [{"id": "71", "name": "Toner"}] and d["dokumente"][0]["name"] == "Anleitung.pdf"
    r = client.get(f"{pfad}/att9/content", headers=h)
    assert r.content == b"%PDF" and r.headers["content-disposition"] == 'attachment; filename="Anleitung.pdf"'
    datei = {"datei": ("neu.pdf", b"%PDF", "application/pdf")}
    assert client.post(pfad, headers=h, files=datei).status_code == 400
    assert client.post(f"{pfad}?ordner=70&probelauf=true", headers=h, files=datei).json()["abgelegt"] is False
    assert client.post(f"{pfad}?ordner=70", headers=h, files=datei).json()["id"] == "att10"
    p = client.get("/api/v1/services/users", params={"q": 'mus"ter'}, headers=h).json()["personen"]
    assert (p[0]["id"], p[0]["anzeige"]) == ("a1", "Lea Muster")


def test_entra_folgeseiten_und_person_anlegen(client: TestClient) -> None:
    e = Entra()
    system("entra", e)
    h = kopf(anmelden(client, "entra", ENTRA, rechte=["schreiben"]))
    d = client.get("/api/v1/services/users", headers=h).json()
    assert [(p["id"], p["aktiv"]) for p in d["personen"]] == [("1", True), ("2", False)]
    assert client.get("/api/v1/services/users?q=beispiel", headers=h).json()["anzahl"] == 1
    assert client.get("/api/v1/services/users?limit=1", headers=h).json()["gekuerzt"] is True
    neu = {"vorname": "Lea", "nachname": "Muster", "email": "lea.muster@schule.example"}
    r = client.post("/api/v1/services/users?probelauf=true", headers=h, json=neu)
    assert r.status_code == 200 and not e.neu and "startpasswort" not in r.json()
    r = client.post("/api/v1/services/users", headers=h, json=neu)
    assert r.status_code == 201 and r.json()["id"] == GUID
    assert r.json()["startpasswort"] == e.neu["passwordProfile"]["password"]
    assert client.get("/api/v1/services/devices", headers=h).status_code == 501


# ----------------------------------------------------------------------------------------------- Eingaben und Grenzen
@pytest.mark.parametrize("adresse", ["http://schule.example", "https://127.0.0.1", "https://localhost", "https://a@schule.example",
                                     "https://schule.example:8443", "https://schule.example/?x=1", "https://[::1]", "ftp://x.example",
                                     "https://schule.example/../x", "https://2130706433"])
def test_unerlaubte_adressen(client: TestClient, adresse: str) -> None:
    assert anmelden(client, "escola", {**ESCOLA, "base_url": adresse}).status_code == 400


def test_interne_adresse_hinter_einem_namen_wird_gesperrt(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from shared import ausgehend
    monkeypatch.setenv("CONNECTORS_INTERNE_ZIELE", "schule.example")
    monkeypatch.setattr(ausgehend.GeprueftesZiel.__init__, "__defaults__", (lambda h, p: ["10.0.0.5"], httpx.HTTPTransport))
    r = anmelden(client, "escola", ESCOLA)
    assert r.status_code == 400 and r.json()["detail"] == "Diese Adresse ist nicht erlaubt"


@pytest.mark.parametrize("liste", ["", " , ", "andere.example", "cmi", "cmi:schule.example", "schule.example.boese.example"])
def test_ohne_freigabe_geht_nichts_ans_fremdsystem(client: TestClient, monkeypatch: pytest.MonkeyPatch, liste: str) -> None:
    system("escola", lambda r: pytest.fail("Aufruf trotz fehlender Freigabe"))
    monkeypatch.setenv("DIENST_FREIGABEN", liste)
    r = anmelden(client, "escola", ESCOLA)
    assert r.status_code == 403 and r.json()["detail"] == "Diese Schule ist hier noch nicht freigegeben"
    assert anmelden(client, "sbb").status_code == 201  # ohne Personendaten braucht es keine Freigabe


def test_freigaben_je_system(monkeypatch: pytest.MonkeyPatch) -> None:
    def frei(connector: str, art: str, **werte: str) -> bool:
        a = next(a for a in anmeldung.CONNECTORS[connector].arten if a.id == art)
        return anmeldung.freigegeben(connector, a, werte)

    monkeypatch.setenv("DIENST_FREIGABEN", f".jamfcloud.com, www.schule.example,CMI:Schule,entra:{GUID.upper()},confluence:schule,"
                                           "clicktime:1234,epost:m1,deepsign:c1")
    assert frei("escola", "web", base_url="https://www.schule.example") and not frei("escola", "web", base_url="https://schule.example")
    assert frei("jamf", "api", base_url="https://schule.jamfcloud.com")
    assert not frei("jamf", "api", base_url="https://jamfcloud.com.boese.example")
    assert not frei("jamf", "api", base_url="https://boesejamfcloud.com")
    assert frei("cmi", "web", mandant="schule") and not frei("cmi", "web", mandant="andere")
    assert frei("entra", "app", tenant_id=GUID) and frei("confluence", "token", seite="schule") and frei("clicktime", "api", kunde="1234")
    assert frei("epost", "api", mandant="m1", base_url="https://api.epost.ch")
    assert not frei("epost", "schluessel", base_url="https://api.epost.ch"), "ohne Mandant nur mit Freigabe des ganzen Systems"
    assert frei("deepsign", "api", client_id="c1") and not frei("lmvz", "token", digital_token="x") and frei("lmvz", "ohne")
    monkeypatch.setenv("DIENST_FREIGABEN", "lmvz")
    assert frei("lmvz", "token", digital_token="x") and not frei("cmi", "web", mandant="schule")


def test_vorgabe_nur_systeme_ohne_personendaten(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DIENST_CONNECTORS")
    c = TestClient(create_app(), base_url="https://dienst.example")
    assert {x["name"] for x in c.get("/api/v1/connectors").json()["connectors"]} == {"sbb", "schulferien", "geoadmin", "glossary"}
    assert anmelden(c, "escola", ESCOLA).status_code == 404 and c.get("/escola/api/v1/status").status_code in (401, 404)


def test_betreiberin_steht_im_verzeichnis(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    assert client.get("/api/v1/connectors").json()["betrieb"] == {"betreiber": None, "kontakt": None}
    monkeypatch.setenv("DIENST_BETREIBER", "Schule Beispiel, 8000 Musterort")
    assert client.get("/api/v1/connectors").json()["betrieb"]["betreiber"] == "Schule Beispiel, 8000 Musterort"


def test_fehler_wiederholen_keine_zugangsdaten(client: TestClient) -> None:
    for body in ({"connector": "escola", "zugang": {"passwort": PASSWORT}, "zuviel": PASSWORT},
                 {"connector": "escola", "zugang": PASSWORT}, {"connector": "escola", "zugang": {"passwort": [PASSWORT]}},
                 {"connector": "escola", "zugang": {**ESCOLA, "rolle": "x"}}):
        r = client.post("/api/v1/sessions", json=body)
        assert r.status_code in (400, 422) and PASSWORT not in r.text
    assert anmelden(client, "sbb", rechte=["schreiben"]).status_code == 400
    assert anmelden(client, "sbb", art="gibtesnicht").status_code == 400
    assert anmelden(client, "gibtesnicht").status_code == 404


def test_fehlversuche_sperren_das_konto_nicht_andere(client: TestClient, uhr: Uhr) -> None:
    system("escola", Escola(zwei_faktor=False))
    falsch = {**ESCOLA, "passwort": "falsch"}
    assert [anmelden(client, "escola", falsch).status_code for _ in range(6)] == [401] * 5 + [429]
    assert anmelden(client, "escola", ESCOLA).status_code == 429
    assert anmelden(client, "escola", {**ESCOLA, "benutzer": "beat"}).status_code == 201
    uhr.zeit += 16 * 60
    assert anmelden(client, "escola", ESCOLA).status_code == 201


def test_bremse_laesst_sich_nicht_mit_anderer_schreibweise_umgehen(client: TestClient) -> None:
    system("escola", Escola(zwei_faktor=False))
    falsch = {**ESCOLA, "passwort": "falsch"}
    arten = [{}, {"benutzer": " LEA "}, {"base_url": "schule.example/"}, {"base_url": "HTTPS://Schule.example:443"},
             {"schulmail_domain": "schule.example"}, {"schuleinheiten": "1:Nord"}]
    assert [anmelden(client, "escola", {**falsch, **m}).status_code for m in arten] == [401] * 5 + [429]


def test_gleichzeitige_versuche_zaehlen_schon_vor_der_antwort(client: TestClient) -> None:
    bremse = client.app.state.bremse
    offen = [bremse.versuch("konto") for _ in range(bremse.fehlversuche)]
    for v in offen:
        assert bremse.gesperrt("konto") == 0
        v.__enter__()
    assert bremse.gesperrt("konto") > 0 and bremse.gesperrt("anderes") == 0
    for v in offen:
        v.__exit__(None, None, None)
    assert bremse.gesperrt("konto") == 0 and not bremse._laufend


def test_falsche_codes_zaehlen_je_konto_ueber_neue_anmeldungen(client: TestClient, uhr: Uhr) -> None:
    system("escola", Escola())
    a, b = kopf(anmelden(client, "escola", ESCOLA)), kopf(anmelden(client, "escola", ESCOLA))

    def code(h: dict[str, str], wert: str = "000000") -> int:
        return client.post("/api/v1/sessions/current/2fa", headers=h, json={"code": wert}).status_code

    assert [code(a) for _ in range(3)] + [code(b) for _ in range(3)] == [401] * 5 + [429]
    assert code(b, "123456") == 429 and anmelden(client, "escola", ESCOLA).status_code == 429
    uhr.zeit += 16 * 60
    assert code(kopf(anmelden(client, "escola", ESCOLA)), "123456") == 200


def test_methode_waehlen_ist_begrenzt(client: TestClient) -> None:
    system("escola", Escola())
    h = kopf(anmelden(client, "escola", ESCOLA))
    codes = [client.post("/api/v1/sessions/current/2fa/method", headers=h, json={"methode": "totp"}).status_code for _ in range(6)]
    assert codes == [200] * 5 + [429]  # jede Wahl kann bei Escola eine SMS auslösen


def test_dateien_nimmt_der_dienst_nur_mit_passender_sitzung_an(client: TestClient) -> None:
    gross = {"datei": ("a.pdf", b"x" * 3_000_000, "application/pdf")}
    assert client.post("/api/v1/services/documents", files=gross).status_code == 401
    h = kopf(anmelden(client, "sbb", modus="erweitert"))
    assert client.post("/api/v1/services/documents", headers=h, files=gross).status_code == 413
    assert client.post("/sbb/api/v1/status", headers=h, content=b"x" * 3_000_000).status_code == 413


def test_hochgeladene_datei_beruehrt_die_platte_nicht(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    import tempfile
    monkeypatch.setattr(tempfile, "TemporaryFile", lambda *_, **__: pytest.fail("Datei auf der Platte"))
    system("escola", Escola(zwei_faktor=False))
    h = kopf(anmelden(client, "escola", ESCOLA, rechte=["dokumente", "schreiben"]))
    r = client.post("/api/v1/services/documents", params={"person": "650", "probelauf": "true"}, headers=h,
                    files={"datei": ("a.pdf", b"%PDF-1.4" + b"x" * 3_000_000, "application/pdf")})
    assert r.status_code == 200 and r.json()["groesse"] == 3_000_008


def test_gleichzeitige_anfragen_vermischen_keine_sitzungen(client: TestClient) -> None:
    """Jede Person sieht unter Last nur Daten, die mit dem eigenen Token gelesen wurden."""
    import time
    from concurrent.futures import ThreadPoolExecutor

    def planer(r: httpx.Request) -> httpx.Response:
        wer = r.headers["authorization"]
        time.sleep(0.01)
        return httpx.Response(200, json=[{"id": 1, "name": wer.removeprefix("Bearer "), "vorname": "x"}])
    system("slplaner", planer)
    namen = [f"token-{i}" for i in range(6)]
    koepfe = {n: kopf(anmelden(client, "slplaner", {"base_url": "https://plan.example", "token": n}, art="token",
                               modus="erweitert")) for n in namen}

    def lesen(i: int) -> bool:
        n = namen[i % 6]
        pfad = "/slplaner/api/v1/persons" if i % 4 < 2 else "/api/v1/services/users"
        r = client.get(pfad, headers=koepfe[n])
        assert r.status_code == 200 and n in r.text, (pfad, r.status_code, r.text[:200])
        return not any(x in r.text for x in namen if x != n)

    with ThreadPoolExecutor(12) as t:
        assert all(t.map(lesen, range(120)))


def test_protokoll_ohne_zugangsdaten_und_token(client: TestClient, caplog: pytest.LogCaptureFixture,
                                               monkeypatch: pytest.MonkeyPatch) -> None:
    """Auch bei gesprächigster Einstellung und eingeschalteten Fehlertexten."""
    from shared import vertrag
    monkeypatch.setenv(vertrag.SCHALTER_FEHLERTEXT, vertrag._heute().isoformat())
    caplog.set_level(0)
    system("escola", Escola())
    r = anmelden(client, "escola", {**ESCOLA, "benutzer": "lea.geheim"}, modus="erweitert")
    h = kopf(r)
    client.post("/api/v1/sessions/current/2fa", headers=h, json={"code": "123456"})
    client.get("/escola/api/v1/status", headers=h)
    anmelden(client, "escola", {**ESCOLA, "benutzer": "lea.geheim", "passwort": "auch-geheim"})

    def stoerung(_: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(f"https://schule.example/?token={PASSWORT}")
    system("entra", stoerung)
    assert anmelden(client, "entra", ENTRA).status_code == 502
    client.delete("/api/v1/sessions/current", headers=h)
    text = "\n".join(e.getMessage() + str(e.exc_info or "") for e in caplog.records)
    assert "Anmeldung escola" in text
    for wert in (PASSWORT, "auch-geheim", "lea.geheim", r.json()["token"], "123456", "sid0"):
        assert wert not in text


def test_sitzung_laeuft_ab_und_wird_wach_gehalten(client: TestClient, uhr: Uhr) -> None:
    e = Escola(zwei_faktor=False)
    system("escola", e)
    sp: Speicher = client.app.state.speicher
    h = kopf(anmelden(client, "escola", ESCOLA))
    sp.halten()
    assert e.wach == 0
    uhr.zeit += 29 * 60
    sp.halten()
    assert e.wach == 1 and sp.aufraeumen() == 0
    assert client.get("/api/v1/sessions/current", headers=h).status_code == 200
    uhr.zeit += 31 * 60
    assert sp.aufraeumen() == 1 and len(sp) == 0 and e.abgemeldet == 1
    assert client.get("/api/v1/sessions/current", headers=h).status_code == 401
    h = kopf(anmelden(client, "sbb"))
    for _ in range(17):
        uhr.zeit += 29 * 60
        letzter = client.get("/api/v1/sessions/current", headers=h).status_code
    assert letzter == 401  # spätestens nach 8 Stunden, auch bei ständiger Nutzung


def test_wartender_zweiter_schritt_laeuft_nach_zehn_minuten_ab(client: TestClient, uhr: Uhr) -> None:
    system("escola", Escola())
    h = kopf(anmelden(client, "escola", ESCOLA))
    uhr.zeit += 11 * 60
    assert client.post("/api/v1/sessions/current/2fa", headers=h, json={"code": "123456"}).status_code == 401


def test_hoechstzahl_der_sitzungen(client: TestClient) -> None:
    client.app.state.speicher.je_absender = 2
    kopf(anmelden(client, "sbb"))
    h = kopf(anmelden(client, "sbb"))
    assert anmelden(client, "sbb").status_code == 429
    client.delete("/api/v1/sessions/current", headers=h)
    kopf(anmelden(client, "sbb"))


def test_gleichzeitige_anfragen_je_sitzung(client: TestClient) -> None:
    sp: Speicher = client.app.state.speicher
    r = anmelden(client, "sbb", modus="erweitert")
    h = kopf(r)
    s = sp.holen(r.json()["token"])
    assert all(sp.betreten(s) for _ in range(sp.gleichzeitig))
    assert client.get("/sbb/api/v1/status", headers=h).status_code == 429
    for _ in range(sp.gleichzeitig):
        sp.verlassen(s)
    assert client.get("/sbb/api/v1/status", headers=h).status_code == 200
    assert next(iter(sp._e.values())).offene == 0


def test_zu_grosse_anfrage(client: TestClient) -> None:
    r = client.post("/api/v1/sessions", content=b'{"connector": "' + b"x" * 300_000 + b'"}', headers={"content-type": "application/json"})
    assert r.status_code == 413 and r.headers["content-type"] == "application/problem+json"


def test_unerreichbares_system(client: TestClient) -> None:
    def weg(r: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("intern.schule.example nicht erreichbar")
    system("escola", weg)
    r = anmelden(client, "escola", ESCOLA)
    assert r.status_code == 502 and "intern" not in r.text and len(client.app.state.speicher) == 0


# ----------------------------------------------------------------------------------------------- Oberfläche
def test_oberflaeche_mit_strenger_richtlinie(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<!doctype html><title>Oberfläche</title>", encoding="utf-8")
    (tmp_path / "schema.js").write_text("1", encoding="utf-8")
    (tmp_path / "assets" / "index-abc.js").write_text("1", encoding="utf-8")
    (tmp_path / "geheim.txt").write_text("nein", encoding="utf-8")
    monkeypatch.setattr(dienst_app, "OBERFLAECHE", tmp_path)
    c = TestClient(dienst_app.create_app())
    for pfad in ("/", "/systeme/escola", "/sitemap", "/datenschutz", "/rechtliches"):
        r = c.get(pfad)
        assert r.status_code == 200 and "Oberfläche" in r.text and r.headers["cache-control"] == "no-cache"
        assert "script-src 'self'" in r.headers["content-security-policy"] and "unsafe" not in r.headers["content-security-policy"]
    assert c.get("/schema.js").headers["cache-control"] == "no-cache"
    assert "immutable" in c.get("/assets/index-abc.js").headers["cache-control"]
    assert c.get("/geheim.txt").status_code == 404


def test_ohne_gebaute_oberflaeche_laeuft_die_schnittstelle(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(dienst_app, "OBERFLAECHE", tmp_path)
    c = TestClient(dienst_app.create_app())
    assert c.get("/").status_code == 404 and c.get("/api/v1/connectors").status_code == 200


def test_oberflaeche_behaelt_keine_token_im_browser() -> None:
    quellen = list((dienst_app.HIER.parent / "oberflaeche").glob("src/*.ts*"))
    assert quellen
    for datei in quellen:
        text = datei.read_text(encoding="utf-8")
        assert not re.search(r"localStorage|sessionStorage|document\.cookie|innerHTML|dangerouslySet", text), datei.name


@pytest.mark.parametrize(("wert", "stufe"), [("", "beta"), ("rc", "rc"), ("stabil", "stabil"), ("<b>", "beta")])
def test_stufe_des_builds(client: TestClient, monkeypatch: pytest.MonkeyPatch, wert: str, stufe: str) -> None:
    monkeypatch.setenv("DIENST_STUFE", wert)
    assert client.get("/api/v1/connectors").json()["stufe"] == stufe


# ----------------------------------------------------------------------------------------------- Rechte über alle Endpunkte
ZUGANG_DIREKT = {"BASE_URL": "https://schule.example", "SCHULEINHEITEN": "1:A", "MANDANT": "schule", "TOKEN": "t",
                 "DIGITAL_TOKEN": "t", "CLIENT_ID": "a", "CLIENT_SECRET": "b", "BENUTZER": "c", "PASSWORT": "d", "SEITE": "schule",
                 "TENANT_ID": GUID, "FIRMA": "f1"}


@pytest.mark.parametrize("name", sorted(anmeldung.CONNECTORS))
def test_ohne_recht_schreibt_kein_endpunkt(client: TestClient, monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    """Jeder schreibende Endpunkt jeder API antwortet einer nur lesenden Sitzung mit 403 und ruft nichts auf."""
    gerufen: list[str] = []

    def fern(_: object, r: httpx.Request) -> httpx.Response:
        gerufen.append(f"{r.method} {r.url.path}")
        return httpx.Response(200, json={})

    monkeypatch.setattr(ausgehend.GeprueftesZiel, "handle_request", fern)
    offen = []
    for e in client.get(f"/api/v1/connectors/{name}/endpoints").json()["endpunkte"]:
        if e["method"] == "GET" or e.get("effect") == "read" or "/original/" in e["path"]:
            continue  # Originalpfade: test_original_nur_mit_recht
        s = Sitzung(name, anmeldung.CONNECTORS[name].arten[0].id, ZUGANG_DIREKT, [], "erweitert")
        if name == "escola":
            from escola_api.client import EscolaClient, EscolaConfig
            s.setzen("client", EscolaClient(EscolaConfig(base_url="https://schule.example/", schuleinheiten={1: "A"})))
        s.status = "angemeldet"
        token = client.app.state.speicher.anlegen(s, "test")
        felder = e.get("form") or []
        senden: dict = {"content": b"%PDF-1.4"}
        if e.get("body") is not None:
            senden = {"json": e["body"]}
        elif felder:
            senden = {"files": {f["name"]: ("a.pdf", b"%PDF-1.4", "application/pdf") for f in felder if f.get("type") == "file"},
                      "data": {f["name"]: "{}" for f in felder if f.get("type") != "file"}}
        pfad = re.sub(r"\{[^}]+\}", GUID if name in ("cmi", "entra", "epost", "ida") else "1",
                      e["path"].replace("{day}", "A"))
        abfrage = {p["name"]: p.get("example") or p.get("default") or "1" for p in e.get("params") or []
                   if p.get("in") == "query" and p.get("required")}
        if e.get("probelauf"):
            abfrage["probelauf"] = "false"
        if e["path"].endswith("/persons") and isinstance(e.get("body"), dict):
            senden = {"json": {**e["body"], "rolle": "lehrperson"}}
        gerufen.clear()
        r = client.request(e["method"], pfad, params=abfrage, headers={"Authorization": f"Bearer {token}"}, **senden)
        if r.status_code != 403 or gerufen:
            offen.append((e["method"], e["path"], r.status_code, r.text[:150], list(gerufen)))
        client.delete("/api/v1/sessions/current", headers={"Authorization": f"Bearer {token}"})
    assert not offen, "\n".join(map(str, offen))


ORIGINAL = sorted(p.parent.parent.name for p in APIS_ORDNER.glob("*/*/schnittstelle.tsv"))


def original_auswahl(name: str, hoechstens: int = 250) -> list[tuple[katalog.Aufruf, str]]:
    """Offizielle Aufrufe eines Systems mit eingesetzten Werten, gleichmässig über die Liste verteilt und jedes Recht dabei."""
    alle = katalog.schnittstelle(APIS_ORDNER / name / f"{name}_api" / "schnittstelle.tsv").aufrufe
    je_recht: dict[tuple[str, str], list[katalog.Aufruf]] = {}
    for a in alle:
        je_recht.setdefault((a.methode, a.recht), []).append(a)
    auswahl = dict.fromkeys([a for g in je_recht.values() for a in g[:3]] + alle[::max(1, len(alle) // hoechstens)])
    return [(a, f"/{name}{katalog.WURZEL}/" + re.sub(r"\{[^{}]+\}", "1", a.pfad.lstrip("/"))) for a in auswahl]


@pytest.mark.parametrize("name", ORIGINAL)
def test_original_nur_mit_recht(client: TestClient, monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    """Eine Sitzung ohne Rechte erreicht unter den Originalpfaden nur, was allein «lesen» braucht."""
    gerufen: list[str] = []

    def fern(_: object, r: httpx.Request) -> httpx.Response:
        gerufen.append(r.method)
        return httpx.Response(200, json={"access_token": "t", "expires_in": 3600})

    monkeypatch.setattr(ausgehend.GeprueftesZiel, "handle_request", fern)
    s = Sitzung(name, anmeldung.CONNECTORS[name].arten[0].id, ZUGANG_DIREKT, [], "erweitert")
    s.status = "angemeldet"
    h = {"Authorization": f"Bearer {client.app.state.speicher.anlegen(s, 'test')}"}
    client.get(f"/{name}/api/v1/original/gibt-es-nicht", headers=h)
    offen = []
    for a, pfad in original_auswahl(name):
        gerufen.clear()
        r = client.request(a.methode, pfad, headers=h, **({} if a.methode in ("GET", "DELETE") else {"json": {}}))
        if a.rechte == {"lesen"}:
            if not gerufen or r.status_code >= 400:
                offen.append((a.methode, a.pfad, r.status_code, r.text[:150]))
        elif r.status_code != 403 or gerufen:
            offen.append((a.methode, a.pfad, a.recht, r.status_code, r.text[:150]))
    assert not offen, "\n".join(map(str, offen[:20]))


def test_epost_findet_den_mandanten_selbst(client: TestClient) -> None:
    firmen = [{"company_name": "Schule Muster", "tenant_id": "m1", "company_id": "f1"}]
    formulare: list[dict[str, str]] = []

    def epost(r: httpx.Request) -> httpx.Response:
        f = dict(parse_qsl(r.content.decode()))
        formulare.append(f)
        if f["password"] != PASSWORT:
            return httpx.Response(401)
        return httpx.Response(200, json=firmen if r.url.path == "/core/latest/tenants" else {"access_token": "t", "expires_in": 60})

    system("epost", epost)
    zugang = {"umgebung": "https://api.epost.ch", "benutzer": "lea", "passwort": PASSWORT}
    h = kopf(anmelden(client, "epost", zugang))
    assert formulare[-1]["tenant_id"] == "m1" and formulare[-1]["company_id"] == "f1"
    assert client.get("/epost/api/v1/overview/tenants", headers=h).status_code == 403, "nur im erweiterten Modus"
    firmen.append({"company_name": "Schule Beispiel", "tenant_id": "m2", "company_id": "f2"})
    r = anmelden(client, "epost", zugang)
    assert r.status_code == 409 and "Schule Beispiel: Mandant m2, Firma f2" in r.text
    kopf(anmelden(client, "epost", {**zugang, "mandant": "m2"}))
    assert formulare[-1]["company_id"] == "f2"
    assert anmelden(client, "epost", {**zugang, "mandant": "m9"}).status_code == 400
    assert anmelden(client, "epost", {**zugang, "passwort": "falsch"}).status_code == 401


def test_escola_stundenplan_abgleich_loescht_nur_mit_recht_und_nie_alles(client: TestClient) -> None:
    from escola_api.client import EscolaClient, EscolaConfig

    pfad = "/escola/api/v1/classes/1/timetable/matching?probelauf=false"
    eintrag = {"tag": "A", "lektion_id": 1, "fach_id": 2}
    for rechte, eintraege, status in ((["schreiben"], [eintrag], 403), (["schreiben", "loeschen"], [], 400)):
        s = Sitzung("escola", "web", ZUGANG_DIREKT, rechte, "erweitert")
        s.setzen("client", EscolaClient(EscolaConfig(base_url="https://schule.example/", schuleinheiten={1: "A"})))
        s.status = "angemeldet"
        k = {"Authorization": f"Bearer {client.app.state.speicher.anlegen(s, 'test')}"}
        r = client.post(pfad, json={"eintraege": eintraege, "loeschen": True}, headers=k)
        assert r.status_code == status, r.text


def test_verzeichnis_der_offiziellen_api(client: TestClient) -> None:
    pfad = "/api/v1/connectors/{}/original"
    alle = client.get(pfad.format("entra"), params={"anzahl": 5}).json()
    assert len(alle["aufrufe"]) == 5 and alle["treffer"] > 1000
    treffer = client.get(pfad.format("entra"), params={"suche": "groups members", "methode": "GET"}).json()
    assert 0 < treffer["treffer"] < alle["treffer"]
    assert all(a["methode"] == "GET" for a in treffer["aufrufe"])
    assert client.get(pfad.format("entra"), params={"ab": 10**6}).json()["aufrufe"] == []
    for name in ("cmi", "gibt-es-nicht"):
        assert client.get(pfad.format(name)).status_code == 404
    assert client.get("/api/v1/connectors/entra").json()["original"] is True


def test_escola_adressliste_geht_ohne_schreibrecht(client: TestClient) -> None:
    from escola_api.client import EscolaClient, EscolaConfig

    s = Sitzung("escola", "web", ZUGANG_DIREKT, [], "erweitert")
    s.setzen("client", EscolaClient(EscolaConfig(base_url="https://schule.example/", schuleinheiten={1: "A"})))
    s.status = "angemeldet"
    k = {"Authorization": f"Bearer {client.app.state.speicher.anlegen(s, 'test')}"}
    liste = "Name;Vorname;E-Mail Geschäft;Rollen\nMuster;Anna;anna@schule.example;Lehrpersonen\n".encode()
    pfad = "/escola/api/v1/employees/address-list?dateiname=a.csv"
    assert client.post(pfad, content=liste).status_code == 401
    r = client.post(pfad, content=liste, headers=k)
    assert r.status_code == 200 and r.json()["personen"][0]["last_name"] == "Muster", r.text


def test_escola_personen_liste_und_alles(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from escola_api.client import EscolaClient
    leute = [{"id": i, "nachname": f"Muster{i}", "vorname": "Lea", "klasse_id": 92, "klasse": "A1a", "schulhaus": "Nord"} for i in range(1, 31)]
    gelesen: list[tuple] = []

    def komplett(self, pid, kategorie, gesundheit, sensibel, zeugnisse, dokumente):
        gelesen.append((pid, gesundheit, sensibel, zeugnisse, dokumente))
        if pid == 2:
            raise KeyError("Person 2 nicht gefunden oder nicht sichtbar")
        return {"id": pid, "felder": {"email": f"p{pid}@schule.example"}, "abschnitte": {}, "ausgeblendet": [], "fehler": {}}
    monkeypatch.setattr(EscolaClient, "schueler", lambda *_a, **_k: leute)
    monkeypatch.setattr(EscolaClient, "person_komplett", komplett)
    system("escola", Escola(zwei_faktor=False))
    h = kopf(anmelden(client, "escola", ESCOLA, rechte=["dokumente"]))

    def holen(**p):
        return client.get("/api/v1/services/users", headers=h, params={"art": "schueler", **p})
    liste = holen().json()
    assert liste["anzahl"] == 30 and "alles" not in liste["personen"][0] and gelesen == []
    d = holen(umfang="alles", limit=3).json()
    assert d["anzahl"] == 30 and d["gekuerzt"] and [p["id"] for p in d["personen"]] == ["1", "2", "3"]
    assert d["personen"][0]["email"] == "p1@schule.example" and d["personen"][0]["alles"]["abschnitte"] == {}
    assert d["personen"][1]["alles"] is None and d["personen"][1]["fehler"]
    assert gelesen[0] == (1, False, False, False, True)  # nur die Rechte dieser Sitzung, nicht die des Servers
    assert len(holen(umfang="alles", limit=500).json()["personen"]) == 25
    rest = holen(umfang="alles", ab=28).json()
    assert [p["id"] for p in rest["personen"]] == ["29", "30"] and not rest["gekuerzt"]
    assert holen(umfang="alles", q="Muster30").json()["anzahl"] == 1
    dienste = {x["id"]: x for x in client.get("/api/v1/services", headers=h).json()["dienste"]}
    assert dienste["users.list"]["umfang"] == ["liste", "alles"]


def test_umfang_alles_nur_wo_es_ihn_gibt(client: TestClient) -> None:
    system("slplaner", slplaner)
    h = kopf(anmelden(client, "slplaner", {"base_url": "https://plan.example", "benutzer": "lea", "passwort": PASSWORT}))
    assert client.get("/api/v1/services/users", headers=h, params={"umfang": "alles"}).status_code == 501
    assert client.get("/api/v1/services/users", headers=h).status_code == 200
