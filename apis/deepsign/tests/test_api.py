"""Tests gegen ein nachgebautes Deepsign (httpx MockTransport), ohne Netzwerk, ohne Mails/SMS, ohne Zugangsdaten.

Das Fake bildet Pfade und Datenformen aus der öffentlichen Doku nach (apidocs.deepcloud.swiss/deepsign-api-docs,
abgerufen 2026-12-05, Schemas erneut 2026-12-29): Password-Grant am Keycloak, `POST /documents/file` (multipart `data` + `file`) → draft,
`POST /documents/{id}/signees` → `signeeId`/on-hold, `PUT …/start|withdraw` → 204, `DELETE` nach `documentPolicy.canDelete`,
`GET /documents/{id}` mit `signeeGroups`, `files[].fileUrl` (ohne Anmeldung, kurzlebig), `resend-invitation` → 204, `GET /overview`
mit `documents`/`size`, Webhook mit `X-DeepSign-Signature-256` (HMAC-SHA256).
Nicht belegt und deshalb angenommen (ZU PRÜFEN): `fileUrl` liefert nach dem Abschluss das signierte PDF, `canDelete`
bei unterschriebenen Dokumenten, Antwort 404 nach dem Löschen.
Alle Adressen sind erfunden.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
import re
import uuid

import httpx
import pytest
from fastapi.testclient import TestClient

from deepsign_api import app as A
from deepsign_api.client import DeepsignClient, DeepsignConfig

PDF = b"%PDF-1.7\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF"
SIGNIERT = b"%PDF-1.7\n% signiert\n%%EOF"
MAIL_KLP = "klp.muster@sekbuelach.example"
MAIL_ELTERN = "eltern.muster@example.org"
WH = "WH-GEHEIM-3"


class FakeDeepsign:
    def __init__(self):
        self.docs: dict[str, dict] = {}
        self.dateien: dict[str, bytes] = {}
        self.aufrufe: list[httpx.Request] = []
        self.token_abrufe = 0
        self.fehler_bei_signee: int | None = None   # n-ter Signee-Aufruf scheitert
        self.signee_aufrufe = 0
        self.start_ignorieren = False
        self.loeschen_verboten = False
        self.token_gueltig = "tok-1"
        self.daten_upload: dict | None = None
        self.dateiname_upload: str | None = None

    # ---------------------------------------------------------- Testdaten
    def neu(self, status="in-progress", signees=None) -> str:
        i = str(uuid.uuid4())
        self.docs[i] = {"documentId": i, "documentName": "Test.pdf", "documentStatus": status,
                        "creationTime": "2026-12-05T08:00:00Z", "signees": signees or []}
        self.dateien[i] = PDF
        return i

    def signee(self, status="pending", order=1, email=MAIL_ELTERN) -> dict:
        return {"signeeId": str(uuid.uuid4()), "email": email, "signStatus": status, "signOrder": order}

    def schreibaufrufe(self):
        return [r for r in self.aufrufe if r.url.host == "ds.test" and r.method != "GET"]

    # ---------------------------------------------------------- HTTP
    def __call__(self, req: httpx.Request) -> httpx.Response:
        self.aufrufe.append(req)
        if req.url.host == "login.test":
            self.token_abrufe += 1
            form = dict(x.split("=", 1) for x in req.content.decode().split("&"))
            if form.get("grant_type") != "password" or form.get("password") != "PW-GEHEIM-1":
                return httpx.Response(401, json={"error": "invalid_grant"})
            return httpx.Response(200, json={"access_token": self.token_gueltig, "expires_in": 300})
        if req.url.host == "files.test":
            if "Authorization" in req.headers:
                return httpx.Response(400)
            i = req.url.params.get("doc")
            return httpx.Response(200, content=self.dateien[i]) if req.url.params.get("t") == "gueltig" \
                else httpx.Response(403)
        if req.headers.get("Authorization") != f"Bearer {self.token_gueltig}":
            return httpx.Response(401, json={"error": "Unauthorized"})
        pfad = req.url.path.split("/api/v1/", 1)[1]
        m = req.method
        if pfad == "documents/file" and m == "POST":
            grenze = req.headers["content-type"].split("boundary=")[1].encode()
            for teil in req.content.split(b"--" + grenze):
                if b'name="data"' in teil:
                    self.daten_upload = json.loads(teil.split(b"\r\n\r\n", 1)[1].rsplit(b"\r\n", 1)[0])
                if b'name="file"' in teil:
                    self.dateiname_upload = re.search(rb'filename="([^"]+)"', teil).group(1).decode()
            i = self.neu(status="draft")
            self.docs[i]["documentName"] = self.dateiname_upload
            return httpx.Response(200, json={"documentId": i, "documentStatus": "draft",
                                             "files": [{"fileId": "datei-1"}]})
        if pfad == "overview" and m == "GET":
            st = req.url.params.get("filterDocumentStatus")
            docs = [d for d in self.docs.values() if not st or d["documentStatus"] == st]
            return httpx.Response(200, json={"documents": docs, "size": len(docs),
                                             "pagination": {"offset": 0, "limit": 50}})
        teile = pfad.split("/")
        d = self.docs.get(teile[1]) if len(teile) > 1 else None
        if d is None:
            return httpx.Response(404, json={"message": "not found"})
        if len(teile) == 2 and m == "GET":
            gruppen = [{"signeeGroupId": f"g{n}", "signOrder": n, "signees": [s for s in d["signees"] if s["signOrder"] == n]}
                       for n in sorted({s["signOrder"] for s in d["signees"]})]
            return httpx.Response(200, json={
                **{k: v for k, v in d.items() if k != "signees"}, "signeeGroups": gruppen,
                "files": [{"fileId": "datei-1", "fileUrl": f"https://files.test/x?doc={d['documentId']}&t=gueltig"}]})
        if len(teile) == 2 and m == "DELETE":
            if self.loeschen_verboten:
                return httpx.Response(403, json={"error": "Forbidden", "message": "Not allowed"})
            if d["documentStatus"] == "in-progress":  # Deepsign zieht laufende Dokumente nur zurück
                d["documentStatus"] = "withdrawn"
                return httpx.Response(204)
            del self.docs[teile[1]]
            return httpx.Response(204)
        if teile[2:] == ["signees"] and m == "POST":
            self.signee_aufrufe += 1
            if self.fehler_bei_signee == self.signee_aufrufe:
                return httpx.Response(400, json={"message": "Invalid signee"})
            body = json.loads(req.content)
            s = {"signeeId": str(uuid.uuid4()), "email": body["email"], "signStatus": "on-hold",
                 "signOrder": body.get("signOrder"), "felder": body["fileSignatureFields"]}
            assert body["signeeType"] == "sign"
            d["signees"].append(s)
            return httpx.Response(200, json={"signeeId": s["signeeId"], "signStatus": "on-hold"})
        if teile[2:] == ["observers"] and m == "POST":
            d.setdefault("observers", []).append(json.loads(req.content)["email"])
            return httpx.Response(201, json={"observerId": "b1"})
        if teile[2:] == ["start"] and m == "PUT":
            if not self.start_ignorieren:
                d["documentStatus"] = "in-progress"
                for s in d["signees"]:
                    s["signStatus"] = "pending"
            return httpx.Response(204)
        if teile[2:] == ["withdraw"] and m == "PUT":
            d["documentStatus"] = "withdrawn"
            return httpx.Response(204)
        if len(teile) == 5 and teile[2] == "signees" and teile[4] == "resend-invitation" and m == "POST":
            return httpx.Response(204) if any(s["signeeId"] == teile[3] for s in d["signees"]) \
                else httpx.Response(404)
        return httpx.Response(405)


@pytest.fixture
def fake(monkeypatch):
    f = FakeDeepsign()
    cfg = DeepsignConfig(base_url="https://ds.test/api/v1", token_url="https://login.test/token",
                         client_id="cid", client_secret="CS-GEHEIM-2", benutzer="svc", passwort="PW-GEHEIM-1")
    monkeypatch.setattr(A, "_client", DeepsignClient(cfg, transport=httpx.MockTransport(f)))
    monkeypatch.setattr(A, "API_KEY", "key")
    monkeypatch.setattr(A, "SCHREIBEN", True)
    monkeypatch.setattr(A, "LOESCHEN", True)
    monkeypatch.setattr(A, "WEBHOOK_URL", "")
    monkeypatch.setattr(A, "WEBHOOK_SECRET", WH)
    A._status_cache.clear()
    A._ereignisse.clear()
    return f


@pytest.fixture
def api():
    return TestClient(A.app, headers={"X-API-Key": "key"})


def auftrag(**mehr) -> str:
    a = {"titel": "Übertrittsformular Sek Bülach – Ref. 3F2A", "referenz": "3f2a9c1e",
         "unterzeichnende": [
             {"email": MAIL_KLP, "reihenfolge": 1,
              "position": {"seite": 2, "x": 60, "y": 700, "breite": 180, "hoehe": 50}},
             {"email": MAIL_ELTERN, "reihenfolge": 2}]}
    a.update(mehr)
    return json.dumps(a)


def anlegen(api, inhalt=PDF, probelauf=False, **mehr):
    return api.post("/api/v1/documents" + ("?probelauf=true" if probelauf else ""),
                    files={"datei": ("x.pdf", inhalt, "application/pdf")}, data={"auftrag": auftrag(**mehr)})


# ================================================================ Grundlagen

def test_ohne_api_key_401(fake):
    assert TestClient(A.app).get("/api/v1/status").status_code == 401


def test_status_ohne_geheimnisse(fake, api):
    s = api.get("/api/v1/status").json()
    assert s["konfiguriert"] and s["schreiben"] and s["webhook"]["geheimnis"] is True
    text = json.dumps(s)
    assert "GEHEIM" not in text


def test_nicht_eingerichtet_501(monkeypatch, api):
    monkeypatch.setattr(A, "_client", DeepsignClient(DeepsignConfig()))
    assert api.get("/api/v1/documents/abc").status_code == 501


def test_token_password_grant_und_zwischengespeichert(fake, api):
    i = fake.neu()
    api.get(f"/api/v1/documents/{i}")
    api.get("/api/v1/documents")
    assert fake.token_abrufe == 1
    login = next(r for r in fake.aufrufe if r.url.host == "login.test")
    assert b"grant_type=password" in login.content and b"username=svc" in login.content


def test_token_abgelaufen_wird_einmal_erneuert(fake, api):
    i = fake.neu()
    api.get("/api/v1/documents")
    fake.token_gueltig = "tok-2"  # Deepsign lehnt das alte Token ab
    assert api.get(f"/api/v1/documents/{i}").status_code == 200
    assert fake.token_abrufe == 2


# ================================================================ Anlegen

def test_anlegen_probelauf_sendet_nichts(fake, api, monkeypatch):
    monkeypatch.setattr(A, "SCHREIBEN", False)
    r = anlegen(api, probelauf=True)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["probelauf"] and d["dateiname"] == "Übertrittsformular Sek Bülach – Ref. 3F2A.pdf"
    assert d["sha256"] == hashlib.sha256(PDF).hexdigest()
    assert d["aufrufe"] == ["POST /documents/file"] + ["POST /documents/{id}/signees"] * 2
    assert MAIL_KLP not in r.text and MAIL_ELTERN not in r.text  # Antwort ohne E-Mail-Adressen
    assert fake.aufrufe == []


def test_anlegen_schreiben_aus_403(fake, api, monkeypatch):
    monkeypatch.setattr(A, "SCHREIBEN", False)
    assert anlegen(api).status_code == 403
    assert fake.aufrufe == []


def test_schreiben_ohne_api_key_403(fake, monkeypatch):
    monkeypatch.setattr(A, "API_KEY", "")
    assert anlegen(TestClient(A.app)).status_code == 403


def test_anlegen_mit_unterzeichnenden_und_kontrolle(fake, api):
    r = anlegen(api)
    assert r.status_code == 201, r.text
    d = r.json()
    assert d["vollstaendig"] and d["status"] == "entwurf"
    assert [s["schritt"] for s in d["schritte"]] == ["hochladen", "unterzeichnende", "unterzeichnende", "kontrolle"]
    doc = fake.docs[d["dokument_id"]]
    assert fake.daten_upload == {"initiatorAliasName": "Sekundarschule Bülach", "sendMail": "others",
                                 "signatureMode": "advanced", "jurisdiction": "zertes", "scanPredefined": False,
                                 "visualSignatureRequirement": "optional"}
    assert fake.dateiname_upload.endswith("Ref. 3F2A.pdf")
    assert doc["signees"][0]["felder"] == {"datei-1": {"autographPositions": [
        {"pageNumber": 2, "x": 60, "y": 700, "width": 180, "height": 50}]}}
    assert doc["signees"][1]["felder"] == {}
    assert [s["signOrder"] for s in doc["signees"]] == [1, 2]
    assert MAIL_KLP not in r.text


def test_anlegen_und_starten(fake, api):
    d = anlegen(api, starten=True).json()
    assert d["vollstaendig"] and d["status"] == "zur_unterschrift"
    assert fake.docs[d["dokument_id"]]["documentStatus"] == "in-progress"


def test_anlegen_mit_nachricht_und_beobachtenden(fake, api):
    d = anlegen(api, nachricht="Bitte bis Freitag.", beobachtende=["sekretariat@sekbuelach.example"], modus="timestamp").json()
    assert d["vollstaendig"] and d["beobachtende"] == 1
    assert fake.docs[d["dokument_id"]]["observers"] == ["sekretariat@sekbuelach.example"]
    assert fake.daten_upload["comment"] == "Bitte bis Freitag." and fake.daten_upload["signatureMode"] == "timestamp"
    assert anlegen(api, beobachtende=["keine-adresse"]).status_code == 400


def test_anlegen_mit_webhook(fake, api):
    anlegen(api, webhook_url="https://registry.example/webhooks/deepsign/abc")
    assert fake.daten_upload["callbackUrl"] == "https://registry.example/webhooks/deepsign/abc"
    assert fake.daten_upload["callbackSecret"] == WH
    assert fake.daten_upload["callbackEventTypes"] == ["signee-completed", "document-completed"]


def test_webhook_ohne_geheimnis_oder_http_abgelehnt(fake, api, monkeypatch):
    assert anlegen(api, webhook_url="http://registry.example/x").status_code == 400
    monkeypatch.setattr(A, "WEBHOOK_SECRET", "")
    assert anlegen(api, webhook_url="https://registry.example/x").status_code == 400
    assert fake.aufrufe == []


@pytest.mark.parametrize("inhalt,mehr", [
    (b"kein pdf", {}),
    (b"", {}),
    (PDF, {"titel": "Formular lea@example.org"}),
    (PDF, {"titel": "Formular 756.1234.5678.97"}),
    (PDF, {"unterzeichnende": [{"email": MAIL_KLP}, {"email": MAIL_KLP.upper()}]}),
    (PDF, {"unterzeichnende": [{"email": "keine-mail"}]}),
])
def test_anlegen_ungueltig_400_ohne_aufruf(fake, api, inhalt, mehr):
    r = anlegen(api, inhalt=inhalt, **mehr)
    assert r.status_code == 400, r.text
    assert fake.aufrufe == []


def test_anlegen_modell_fehler_422_ohne_eingabewerte(fake, api):
    r = anlegen(api, modus="timestamp", unterzeichnende=[{"email": MAIL_KLP, "reihenfolge": 0}])
    assert r.status_code == 422
    assert MAIL_KLP not in r.text
    assert fake.aufrufe == []


def test_anlegen_zu_gross(fake, api, monkeypatch):
    monkeypatch.setattr(A, "MAX_BYTES", 10)
    assert anlegen(api).status_code == 400


def test_anlegen_fehler_bei_signee_baut_entwurf_zurueck(fake, api):
    fake.fehler_bei_signee = 2
    r = anlegen(api)
    assert r.status_code == 409
    d = r.json()
    assert not d["vollstaendig"]
    assert d["schritte"][-1] == {"schritt": "rueckbau_entwurf_geloescht", "ok": True}
    assert fake.docs == {}  # kein halber Entwurf bei Deepsign


def test_start_nicht_uebernommen_409(fake, api):
    fake.start_ignorieren = True
    r = anlegen(api, starten=True)
    assert r.status_code == 409
    assert r.json()["schritte"][-1]["ok"] is False


# ================================================================ Lesen

def test_status_ohne_personendaten_und_ohne_url(fake, api):
    i = fake.neu(signees=[fake.signee("signed", 1, MAIL_KLP), fake.signee("pending", 2)])
    r = api.get(f"/api/v1/documents/{i}")
    d = r.json()
    assert d["status"] == "zur_unterschrift"
    assert [u["status"] for u in d["unterzeichnende"]] == ["unterschrieben", "eingeladen"]
    assert "@" not in r.text and "files.test" not in r.text and "documentUrl" not in r.text


def test_status_polling_hoechstens_alle_15_minuten(fake, api):
    i = fake.neu()
    assert api.get(f"/api/v1/documents/{i}").json()["zwischengespeichert"] is False
    d = api.get(f"/api/v1/documents/{i}").json()
    assert d["zwischengespeichert"] is True and "naechste_abfrage_ab" in d
    assert sum(1 for r in fake.aufrufe if r.url.path.endswith(i)) == 1


def test_uebersicht(fake, api):
    fake.neu("signed")
    fake.neu("in-progress")
    d = api.get("/api/v1/documents?status=signed").json()
    assert d["anzahl"] == 1 and d["dokumente"][0]["status"] == "unterschrieben"
    assert fake.aufrufe[-1].url.params["filterDocumentStatus"] == "signed"


def test_unbekanntes_dokument_404_und_ungueltige_id_400(fake, api):
    assert api.get("/api/v1/documents/gibt-es-nicht").status_code == 404
    assert api.get("/api/v1/documents/a%20b").status_code == 400


def test_lesen_loest_keine_schreibaufrufe_aus(fake, api):
    i = fake.neu("signed", [fake.signee("signed")])
    api.get("/api/v1/status")
    api.get("/api/v1/documents")
    api.get(f"/api/v1/documents/{i}")
    api.get(f"/api/v1/documents/{i}/signed")
    api.get("/api/v1/events")
    assert fake.schreibaufrufe() == []


# ================================================================ Signiertes PDF

def test_signiertes_pdf(fake, api):
    i = fake.neu("signed", [fake.signee("signed")])
    fake.dateien[i] = SIGNIERT
    r = api.get(f"/api/v1/documents/{i}/signed")
    assert r.status_code == 200 and r.content == SIGNIERT
    assert r.headers["cache-control"] == "no-store"
    assert r.headers["x-sha256"] == hashlib.sha256(SIGNIERT).hexdigest()
    download = next(x for x in fake.aufrufe if x.url.host == "files.test")
    assert "Authorization" not in download.headers


def test_signiertes_pdf_nur_wenn_unterschrieben(fake, api):
    assert api.get(f"/api/v1/documents/{fake.neu('in-progress')}/signed").status_code == 409


def test_signiertes_pdf_nur_mit_api_key(fake, monkeypatch):
    monkeypatch.setattr(A, "API_KEY", "")
    assert TestClient(A.app).get(f"/api/v1/documents/{fake.neu('signed')}/signed").status_code == 403


# ================================================================ Starten, erinnern, zurückziehen, löschen

def test_starten_probelauf_und_echt(fake, api):
    i = fake.neu("draft", [fake.signee("on-hold")])
    r = api.post(f"/api/v1/documents/{i}/start?probelauf=true")
    assert r.status_code == 200 and r.json()["probelauf"]
    assert fake.schreibaufrufe() == []
    d = api.post(f"/api/v1/documents/{i}/start").json()
    assert d["vollstaendig"] and d["status"] == "zur_unterschrift"


def test_starten_nur_entwurf_mit_unterzeichnenden(fake, api):
    assert api.post(f"/api/v1/documents/{fake.neu('in-progress')}/start").status_code == 409
    assert api.post(f"/api/v1/documents/{fake.neu('draft')}/start").status_code == 409


def test_erinnern_nur_offene(fake, api):
    offen = fake.signee("pending", 2)
    i = fake.neu("in-progress", [fake.signee("signed", 1, MAIL_KLP), offen])
    p = api.post(f"/api/v1/documents/{i}/remind?probelauf=true").json()
    assert p["erinnern"] == [offen["signeeId"]]
    assert fake.schreibaufrufe() == []
    d = api.post(f"/api/v1/documents/{i}/remind").json()
    assert d["vollstaendig"] and len(d["schritte"]) == 1
    assert fake.schreibaufrufe()[0].url.path.endswith(f"/signees/{offen['signeeId']}/resend-invitation")


def test_erinnern_einzelne_person_und_fehler(fake, api, monkeypatch):
    fertig = fake.signee("signed")
    i = fake.neu("in-progress", [fertig])
    assert api.post(f"/api/v1/documents/{i}/remind?signee_id={fertig['signeeId']}").status_code == 409
    assert api.post(f"/api/v1/documents/{fake.neu('signed')}/remind").status_code == 409
    monkeypatch.setattr(A, "SCHREIBEN", False)
    assert api.post(f"/api/v1/documents/{i}/remind").status_code == 403


def test_zurueckziehen(fake, api):
    i = fake.neu("in-progress", [fake.signee()])
    assert api.post(f"/api/v1/documents/{i}/withdraw?probelauf=true").json()["probelauf"]
    assert fake.docs[i]["documentStatus"] == "in-progress"
    d = api.post(f"/api/v1/documents/{i}/withdraw").json()
    assert d["vollstaendig"] and d["status"] == "zurueckgezogen"
    assert api.post(f"/api/v1/documents/{i}/withdraw").status_code == 409


def test_loeschen_braucht_schalter(fake, api, monkeypatch):
    i = fake.neu("withdrawn")
    monkeypatch.setattr(A, "LOESCHEN", False)
    assert api.delete(f"/api/v1/documents/{i}").status_code == 403
    assert api.delete(f"/api/v1/documents/{i}?probelauf=true").status_code == 200
    assert i in fake.docs


def test_loeschen_mit_kontrolle(fake, api):
    i = fake.neu("withdrawn")
    d = api.delete(f"/api/v1/documents/{i}").json()
    assert d["geloescht"] and d["vollstaendig"]
    assert i not in fake.docs


def test_loeschen_laufend_409_ohne_aufruf(fake, api):
    assert api.delete(f"/api/v1/documents/{fake.neu('in-progress')}").status_code == 409
    assert fake.schreibaufrufe() == []


def test_loeschen_unterschrieben_nach_document_policy(fake, api):
    i = fake.neu("signed")
    fake.docs[i]["documentPolicy"] = {"canDelete": False}
    assert api.delete(f"/api/v1/documents/{i}").status_code == 409 and fake.schreibaufrufe() == []
    fake.docs[i]["documentPolicy"] = {"canDelete": True}
    assert api.delete(f"/api/v1/documents/{i}").json()["geloescht"] and i not in fake.docs


def test_403_von_deepsign_ist_kein_anmeldefehler(fake, api):
    i = fake.neu("signed")
    fake.loeschen_verboten = True
    r = api.delete(f"/api/v1/documents/{i}")
    assert r.status_code == 400 and "Deepsign" in r.json()["detail"] and i in fake.docs
    api.get("/api/v1/documents")
    assert fake.token_abrufe == 1  # Token bleibt gültig


def test_zurueckziehen_entwurf_oder_nicht_erlaubt_409(fake, api):
    assert api.post(f"/api/v1/documents/{fake.neu('draft')}/withdraw").status_code == 409
    i = fake.neu("in-progress")
    fake.docs[i]["documentPolicy"] = {"canWithdraw": False}
    assert api.post(f"/api/v1/documents/{i}/withdraw").status_code == 409
    assert fake.schreibaufrufe() == []


def test_erinnern_nur_eingeladene(fake, api):
    gesperrt = {**fake.signee("pending", 1), "policy": {"canResendInvitation": False}}
    eingeladen = {**fake.signee("in-progress", 1), "policy": {"canResendInvitation": True}}
    rest = [fake.signee(s, 2) for s in ("on-hold", "approved", "obsolete")]
    i = fake.neu("in-progress", [gesperrt, eingeladen, *rest])
    assert api.post(f"/api/v1/documents/{i}/remind?probelauf=true").json()["erinnern"] == [eingeladen["signeeId"]]
    assert api.post(f"/api/v1/documents/{i}/remind?signee_id={rest[0]['signeeId']}").status_code == 409
    assert api.post(f"/api/v1/documents/{fake.neu('in-progress', [fake.signee('on-hold')])}/remind").status_code == 409


def test_veraltetes_feld_signees_als_rueckfall():
    z = A._zusammenfassung({"documentStatus": "signed", "signees": [
        {"signeeId": "s1", "signOrder": 1, "signStatus": "signed"}]})
    assert z["unterzeichnende"] == [{"signee_id": "s1", "reihenfolge": 1, "status": "unterschrieben",
                                     "status_deepsign": "signed"}]


def test_webhook_beispiel_aus_der_doku():
    # Vorgehen wie im Python-Beispiel der Doku: Hex ohne Präfix über den Rohtext
    from deepsign_api.client import signatur_gueltig
    roh = b'{"eventType": "document-completed"}'
    kopf = hmac.new(b"DBFF5B904FFA4EEF9CE03597D0664822", roh, hashlib.sha256).hexdigest()
    assert signatur_gueltig("DBFF5B904FFA4EEF9CE03597D0664822", roh, kopf)


# ================================================================ Webhook

def _signiert(body: bytes, geheimnis=WH) -> dict:
    return {"X-DeepSign-Signature-256": hmac.new(geheimnis.encode(), body, hashlib.sha256).hexdigest(),
            "Content-Type": "application/json"}


def test_webhook_gueltig_ohne_api_key_macht_cache_ungueltig(fake, api):
    i = fake.neu("in-progress", [fake.signee()])
    api.get(f"/api/v1/documents/{i}")
    fake.docs[i]["documentStatus"] = "signed"
    body = json.dumps({"eventType": "document-completed", "documentId": i,
                       "timestamp": "2026-12-05T09:00:00Z"}).encode()
    r = TestClient(A.app).post("/api/v1/webhook", content=body, headers=_signiert(body))
    assert r.status_code == 200, r.text
    assert api.get(f"/api/v1/documents/{i}").json()["status"] == "unterschrieben"
    e = api.get(f"/api/v1/events?dokument_id={i}").json()
    assert e[0]["ereignis"] == "document-completed"


def test_webhook_signatur_ungueltig_401(fake):
    body = json.dumps({"eventType": "document-completed", "documentId": "abc"}).encode()
    c = TestClient(A.app)
    assert c.post("/api/v1/webhook", content=body, headers=_signiert(body, "falsch")).status_code == 401
    assert c.post("/api/v1/webhook", content=body).status_code == 401
    assert c.post("/api/v1/webhook", content=body + b" ", headers=_signiert(body)).status_code == 401
    assert len(A._ereignisse) == 0


def test_webhook_mit_praefix_und_unbekanntes_ereignis(fake):
    c = TestClient(A.app)
    body = json.dumps({"eventType": "signee-completed", "documentId": "abc", "signeeId": "s1"}).encode()
    h = _signiert(body)
    h["X-DeepSign-Signature-256"] = "sha256=" + h["X-DeepSign-Signature-256"]
    assert c.post("/api/v1/webhook", content=body, headers=h).status_code == 200
    body = json.dumps({"eventType": "anderes", "documentId": "abc"}).encode()
    assert c.post("/api/v1/webhook", content=body, headers=_signiert(body)).status_code == 400


def test_webhook_ohne_geheimnis_501(fake, monkeypatch):
    monkeypatch.setattr(A, "WEBHOOK_SECRET", "")
    assert TestClient(A.app).post("/api/v1/webhook", content=b"{}").status_code == 501


# ================================================================ Protokoll

def test_protokoll_ohne_personendaten(fake, api, caplog):
    caplog.set_level(logging.DEBUG)
    i = anlegen(api, starten=True).json()["dokument_id"]
    fake.docs[i]["documentStatus"] = "signed"
    A._status_cache.clear()
    api.get(f"/api/v1/documents/{i}/signed")
    body = json.dumps({"eventType": "document-completed", "documentId": i}).encode()
    TestClient(A.app).post("/api/v1/webhook", content=body, headers=_signiert(body))
    text = caplog.text
    assert "deepsign_api" in text  # es wird protokolliert …
    for verboten in (MAIL_KLP, MAIL_ELTERN, "@", "files.test", "t=gueltig", "GEHEIM", "tok-1",
                     "document-completed"):
        assert verboten not in text, verboten


# ================================================================ Plugin-Beschreibung

def test_plugin_beschreibung(fake, api):
    m = api.get("/plugin.json").json()
    e = {f"{x['method']} {x['path']}": x for x in m["service"]["endpoints"]}
    assert e["POST /api/v1/documents"]["danger"] and e["POST /api/v1/documents"]["probelauf"]
    assert e["DELETE /api/v1/documents/{document_id}"]["permission"] == "DEEPSIGN_LOESCHEN=1"
    assert not e["POST /api/v1/webhook"].get("danger")
    assert m["version"] == A.VERSION


# ================================================================ Direkte Endpunkte (#228)
from shared.fremd_testhilfe import (FakeFremd, alle_endpunkte, einrichten as _einrichten,  # noqa: E402
                                    lesen_schreibt_nicht, schreiben_gesperrt)


class _Direkt:
    """Modul-Ersatz für die Testhilfe: Präfix, FremdApi und App der Deepsign-API."""
    PRAEFIX = A.PRAEFIX
    fa = A.direkt
    app = A.app


DIREKT_ENV = {"CLIENT_ID": "partner", "CLIENT_SECRET": "geheim-5", "BENUTZER": "service@sekbuelach.example",
              "PASSWORT": "pw-5", "API_KEY": "k", "BASE_URL": "https://ds.test/api/v1",
              "TOKEN_URL": "https://kc.test/auth/realms/sso/protocol/openid-connect/token",
              "KONTO_URL": "https://konto.test/api/v1"}


@pytest.fixture
def direkt(monkeypatch):
    fake = FakeFremd(token_pfad="/protocol/openid-connect/token")
    for k in ("SCHREIBEN", "LOESCHEN"):
        monkeypatch.delenv(A.PRAEFIX + k, raising=False)
    monkeypatch.setattr(A, "API_KEY", "k")
    return _einrichten(monkeypatch, _Direkt, DIREKT_ENV, fake), fake


def test_direkt_lesen_schreibt_nicht(direkt):
    c, fake = direkt
    assert lesen_schreibt_nicht(c, A.ENDPUNKTE_DIREKT, fake) == 16


def test_direkt_schreiben_gesperrt(direkt):
    c, fake = direkt
    schreiben_gesperrt(c, A.ENDPUNKTE_DIREKT, fake)


def test_direkt_alle_endpunkte(monkeypatch, direkt):
    c, fake = direkt
    monkeypatch.setenv(A.PRAEFIX + "SCHREIBEN", "1")
    monkeypatch.setenv(A.PRAEFIX + "LOESCHEN", "1")
    alle_endpunkte(c, A.ENDPUNKTE_DIREKT, fake, "/api/v1", hosts={"account": "/api/v1"})


def test_direkt_konto_host_mit_token(direkt):
    c, fake = direkt
    assert c.get("/api/v1/account", headers={"X-API-Key": "k"}).status_code == 200
    tok, req = fake.aufrufe[0], fake.fachaufrufe()[-1]
    assert tok.url.host == "kc.test" and b"grant_type=password" in tok.content and b"client_id=partner" in tok.content
    assert req.url.host == "konto.test" and req.url.path == "/api/v1/users/me"
    assert req.headers["Authorization"] == "Bearer tok-1"


def test_direkt_umschlag_datei_multipart(monkeypatch, direkt):
    c, fake = direkt
    monkeypatch.setenv(A.PRAEFIX + "SCHREIBEN", "1")
    r = c.post("/api/v1/documents/3f1c2a9e-5b7d-4e2a-9c61-1d2e3f4a5b6c/files", headers={"X-API-Key": "k"},
               files={"datei": ("b.pdf", b"%PDF-1.7 x", "application/pdf")}, data={"daten": '{"scanPredefined": true}'})
    assert r.status_code == 200
    req = fake.fachaufrufe()[-1]
    assert b'name="file"; filename="b.pdf"' in req.content and b'name="data"' in req.content
    assert b'{"scanPredefined": true}' in req.content


# ================================================================ Auf der DeepSign-Seite vorbereiten

@pytest.fixture
def deepsign_seite(monkeypatch):
    antworten = {
        "/available-modes": {"timestamp": {}, "advanced": {"zertes": ["ras", "did"]}},
        "/users/me/available-authority-services": {"ras": {"available": True}, "did": {"available": False}},
        "/users/me/seals": [{"sealId": "s1", "displayName": "Schule"}]}

    def fern(r):
        pfad = r.url.path.split("/api/v1")[-1]
        if pfad.endswith("/document-access-url"):
            return httpx.Response(200, json="https://sign.example/d?t=1")
        return httpx.Response(200, json=antworten.get(pfad, {"access_token": "t", "expires_in": 60}))

    for n, w in (("CLIENT_ID", "cid"), ("CLIENT_SECRET", "s"), ("BENUTZER", "b"), ("PASSWORT", "p")):
        monkeypatch.setenv("DEEPSIGN_" + n, w)
    monkeypatch.setenv("DEEPSIGN_SCHREIBEN", "1")
    monkeypatch.setattr(A.direkt, "transport", httpx.MockTransport(fern))
    A.direkt.zuruecksetzen()
    yield
    A.direkt.zuruecksetzen()


def test_vorbereiten_liefert_link(fake, api, deepsign_seite):
    r = api.post("/api/v1/documents/prepare", files={"datei": ("Formular.pdf", PDF, "application/pdf")}, data={"modus": "timestamp"})
    assert r.status_code == 201 and r.json()["link"] == "https://sign.example/d?t=1" and r.headers["cache-control"] == "no-store"
    assert fake.daten_upload["documentName"] == "Formular" and fake.docs[r.json()["dokument_id"]]["documentStatus"] == "draft"
    n = len(fake.schreibaufrufe())
    r = api.post("/api/v1/documents/prepare?probelauf=true", files={"datei": ("Formular.pdf", PDF, "application/pdf")})
    assert r.status_code == 200 and len(fake.schreibaufrufe()) == n
    assert api.post("/api/v1/documents/prepare", files={"datei": ("a.txt", b"x", "text/plain")}).status_code == 400


def test_service_benutzer_und_angebot(fake, api, deepsign_seite):
    assert api.get("/api/v1/service-user/link?umgebung=test").json()["link"] == \
        "https://admin.int.deepcloud.swiss/third-party-connection/?response_type=service_account&client_id=cid&response_mode=copy_paste"
    d = api.get("/api/v1/overview/signature-options").json()
    assert [(m["mode"], m["identification"]) for m in d["modes"]] == [("timestamp", []), ("advanced", ["MobileID", "DeepID"])]
    assert [x["available"] for x in d["identification"]["qualified"]] == [True, False] and d["seals"][0]["name"] == "Schule"
