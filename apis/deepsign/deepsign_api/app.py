"""Deepsign-API: digitale Unterschriften (AES nach ZertES) über Deepsign (DeepCloud AG) für registry und weitere
EduKSX-Module.

Ablauf: PDF mit Unterzeichnenden und Unterschriftsfeldern hochladen (Entwurf) → starten → Status verfolgen (Webhook
und Polling höchstens alle 15 Minuten) → signiertes PDF holen → bei Deepsign löschen bzw. zurückziehen.

Lesen ist immer erlaubt. Schreiben nur mit DEEPSIGN_SCHREIBEN=1 und API-Key, Löschen zusätzlich mit
DEEPSIGN_LOESCHEN=1; jeder schreibende Aufruf kennt `?probelauf=true` und liest danach zur Kontrolle neu.
Protokolle enthalten keine Personendaten (keine Namen, E-Mail-Adressen, Mobilnummern, keine documentUrl).
Regeln: docs/konventionen.md.

Start:  uvicorn deepsign_api.app:app --port 8083
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import sys
import time
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from urllib.parse import urlencode

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Query, Request, Response, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, ValidationError

from .client import (EREIGNISSE, MAX_BYTES, AnmeldungFehlt, DeepsignClient, DeepsignConfig, DeepsignFehler,
                     NichtGefunden, ZuVieleAnfragen, signatur_gueltig)

if str(Path(__file__).resolve().parents[3]) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parents[3]))
from shared import sitzung  # noqa: E402

PRAEFIX = "DEEPSIGN_"
VERSION = json.loads((Path(__file__).resolve().parent.parent / "api.json").read_text(encoding="utf-8"))["version"]
log = logging.getLogger("deepsign_api")


def _env(name: str, standard: str = "") -> str:
    s = sitzung.aktuell("deepsign")
    if s:  # öffentlicher Dienst: Angaben der angemeldeten Person statt der Umgebung
        return s.wert(name, standard)
    return os.environ.get(PRAEFIX + name, standard)


API_KEY = _env("API_KEY")

# Gemeinsame Prüfung des API-Keys (shared/zugang.py, #239)
import sys as _sys_zugang  # noqa: E402

if str(Path(__file__).resolve().parents[3]) not in _sys_zugang.path:
    _sys_zugang.path.append(str(Path(__file__).resolve().parents[3]))
from shared.vertrag import einrichten as vertrag_einrichten  # noqa: E402
from shared.zugang import FEHLERTEXT, schluessel_stimmt  # noqa: E402
SCHREIBEN = _env("SCHREIBEN", "0") == "1"
LOESCHEN = _env("LOESCHEN", "0") == "1"
ABSENDER = _env("ABSENDER", "Sekundarschule Bülach")      # initiatorAliasName (in den Einladungen sichtbar)
MAIL = _env("MAIL", "others")                              # sendMail: all | others | none
WEBHOOK_URL = _env("WEBHOOK_URL")                          # Vorgabe für callbackUrl (leer = kein Webhook)
WEBHOOK_SECRET = _env("WEBHOOK_SECRET")                    # callbackSecret, prüft auch POST /api/v1/webhook
WEBHOOK_PFAD = "/api/v1/webhook"                            # einzige Route ohne API-Key (HMAC-Signatur)
POLL_SEKUNDEN = int(float(_env("POLL_MINUTEN", "15")) * 60)

STATUS_DE = {"draft": "entwurf", "in-progress": "zur_unterschrift", "signed": "unterschrieben",
             "withdrawn": "zurueckgezogen", "rejected": "abgelehnt"}
SIGNEE_DE = {"on-hold": "wartet", "pending": "eingeladen", "in-progress": "in_bearbeitung",
             "signed": "unterschrieben", "rejected": "abgelehnt"}
AHV = re.compile(r"756[.\s]?\d{4}[.\s]?\d{4}[.\s]?\d{2}")
MAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
ID_RE = re.compile(r"^[A-Za-z0-9-]{1,64}$")


def config_aus_env() -> DeepsignConfig:
    cfg = DeepsignConfig(client_id=_env("CLIENT_ID"), client_secret=_env("CLIENT_SECRET"),
                         benutzer=_env("BENUTZER"), passwort=_env("PASSWORT"), timeout=float(_env("TIMEOUT", "60")))
    if _env("BASE_URL"):
        cfg.base_url = _env("BASE_URL")
    if _env("TOKEN_URL"):
        cfg.token_url = _env("TOKEN_URL")
    return cfg


_client: DeepsignClient | None = None
# Zwischenspeicher je Dokument: (Zeitpunkt, Zusammenfassung) – Polling höchstens alle POLL_SEKUNDEN
_status_cache: dict[str, tuple[float, dict]] = {}
_ereignisse: deque[dict] = deque(maxlen=1000)


def _cache() -> dict[str, tuple[float, dict]]:
    """Zwischenspeicher; im öffentlichen Dienst je Sitzung getrennt."""
    s = sitzung.aktuell("deepsign")
    return s.objekt("status_cache", dict) if s else _status_cache


def client() -> DeepsignClient:
    global _client
    s = sitzung.aktuell("deepsign")
    if s:
        c = s.objekt("client", lambda: DeepsignClient(config_aus_env()))
        if not c.konfiguriert:
            raise HTTPException(501, "Deepsign: bei der Anmeldung fehlen Angaben")
        return c
    if _client is None:
        _client = DeepsignClient(config_aus_env())
    if not _client.konfiguriert:
        raise HTTPException(501, f"Deepsign nicht eingerichtet ({PRAEFIX}CLIENT_ID, {PRAEFIX}CLIENT_SECRET, "
                                 f"{PRAEFIX}BENUTZER, {PRAEFIX}PASSWORT in .env setzen, siehe .env.example)")
    return _client


def api_key_pruefen(request: Request, x_api_key: str | None = Header(None)):
    # Deepsign kennt den API-Key nicht; dort gilt die HMAC-Signatur. Verglichen wird die getroffene Route, nicht der
    # Pfad der Anfrage: im Connector-Server steht davor noch /deepsign (#263).
    if getattr(request.scope.get("route"), "path", None) == WEBHOOK_PFAD:
        return
    if sitzung.aktuell("deepsign"):
        return  # der Dienst hat das Sitzungstoken geprüft
    if not schluessel_stimmt(API_KEY, x_api_key):
        raise HTTPException(401, FEHLERTEXT)


def schreib_check(probelauf: bool = False):
    if probelauf:
        return
    if sitzung.aktuell("deepsign"):
        if not sitzung.schalter("deepsign", "SCHREIBEN", False):
            raise HTTPException(403, "Diese Sitzung darf nur lesen (Recht «schreiben» bei der Anmeldung wählen)")
        return
    if not SCHREIBEN:
        raise HTTPException(403, f"Schreiben ist deaktiviert ({PRAEFIX}SCHREIBEN=1 setzen)")
    if not API_KEY:
        raise HTTPException(403, f"Zum Schreiben muss {PRAEFIX}API_KEY gesetzt sein")


def versand_check() -> None:
    """Einladungen gehen an Dritte: Im öffentlichen Dienst braucht das ein eigenes Recht."""
    if sitzung.aktuell("deepsign") and not sitzung.schalter("deepsign", "VERSAND", False):
        raise HTTPException(403, "Diese Sitzung darf nichts versenden (Recht «versand» bei der Anmeldung wählen)")


def _id_pruefen(dokument_id: str) -> str:
    if not ID_RE.match(dokument_id):
        raise HTTPException(400, "ungültige Dokument-ID")
    return dokument_id


THEMEN = [
    {"name": "Status", "description": "Version, Einrichtung und Schalter der API."},
    {"name": "Dokumente", "description": "PDF zur Unterschrift hochladen, Status lesen, signiertes PDF holen."},
    {"name": "Unterschrift", "description": "Starten, erinnern, zurückziehen und löschen bei Deepsign."},
    {"name": "Webhook", "description": "Benachrichtigungen von Deepsign (HMAC-geprüft) und deren Abruf."},
]

app = FastAPI(title="Deepsign-API", version=VERSION, dependencies=[Depends(api_key_pruefen)], openapi_tags=THEMEN,
              description="Deepsign (DeepCloud AG): PDFs fortgeschritten (AES, ZertES) unterschreiben lassen. "
                          "Schreiben mit `?probelauf=true` testen. Nicht live geprüft.")
# Gemeinsamer Vertrag (#247): X-Request-Id, Fehler als problem+json, /up und /health ohne Schlüssel
vertrag_einrichten(app, "deepsign", VERSION)


@app.exception_handler(AnmeldungFehlt)
def _anmeldung(_, e):
    return JSONResponse({"detail": str(e)}, status_code=401)


@app.exception_handler(NichtGefunden)
def _fehlt(_, e):
    return JSONResponse({"detail": "Bei Deepsign nicht gefunden"}, status_code=404)


@app.exception_handler(ZuVieleAnfragen)
def _zu_viele(_, e):
    return JSONResponse({"detail": str(e)}, status_code=429, headers={"Retry-After": str(POLL_SEKUNDEN)})


@app.exception_handler(DeepsignFehler)
def _ds_fehler(_, e: DeepsignFehler):
    status = 409 if e.status == 409 else 502 if e.status >= 500 else 400
    return JSONResponse({"detail": f"Deepsign: {e}", "status_deepsign": e.status}, status_code=status)


# ================================================================ Modelle

class Position(BaseModel):
    seite: int = Field(1, ge=1, description="Seite (ab 1)", examples=[1])
    x: float = Field(..., ge=0, description="Abstand vom linken Rand in Punkten",
                     examples=[60])
    y: float = Field(..., ge=0, description="Abstand vom unteren Rand in Punkten", examples=[95])
    breite: float = Field(..., gt=0, examples=[180])
    hoehe: float = Field(..., gt=0, examples=[50])


class Unterzeichnende(BaseModel):
    email: str = Field(..., max_length=254, description="E-Mail für die Einladung (nur erfundene in Tests)",
                       examples=["lea.muster@sekbuelach.example"])
    reihenfolge: int = Field(1, ge=1, le=50, description="signOrder: kleinere zuerst, gleiche parallel",
                             examples=[1])
    position: Position | None = Field(None, description="Unterschriftsfeld (autographPositions); leer = Deepsign "
                                                        "bzw. vordefinierte Felder")


class Auftrag(BaseModel):
    titel: str = Field(..., min_length=3, max_length=120,
                       description="Neutraler Titel ohne Namen (wird Dateiname und Dokumentname bei Deepsign)",
                       examples=["Übertrittsformular Sek Bülach – Ref. 3F2A"])
    referenz: str | None = Field(None, max_length=64, description="Eigene Referenz (z. B. UUID aus registry), "
                                                                  "nur in der Antwort", examples=["3f2a9c1e"])
    modus: Literal["timestamp", "advanced", "qualified"] = Field(
        "advanced", description="signatureMode: timestamp = einfach, advanced = fortgeschritten (AES), qualified = qualifiziert")
    rechtsraum: Literal["zertes", "eidas"] = Field("zertes", description="jurisdiction")
    unterzeichnende: list[Unterzeichnende] = Field(..., min_length=1, max_length=20)
    beobachtende: list[str] = Field([], max_length=20, description="E-Mails, die das Dokument zur Kenntnis erhalten",
                                    examples=[["sekretariat@sekbuelach.example"]])
    nachricht: str | None = Field(None, max_length=2000, description="Text in der Einladung",
                                  examples=["Bitte bis Ende Monat unterschreiben."])
    starten: bool = Field(False, description="nach dem Anlegen gleich starten (Einladungen gehen hinaus)")
    vordefinierte_felder: bool = Field(False, description="scanPredefined: Unterschriftsfelder im PDF verwenden")
    webhook_url: str | None = Field(None, description="callbackUrl (https), übersteuert DEEPSIGN_WEBHOOK_URL",
                                    examples=["https://registry.example/webhooks/deepsign/abc"])


AUFTRAG_BEISPIEL = json.dumps({
    "titel": "Übertrittsformular Sek Bülach – Ref. 3F2A", "referenz": "3f2a9c1e", "modus": "advanced",
    "rechtsraum": "zertes", "starten": False,
    "unterzeichnende": [
        {"email": "klp.muster@sekbuelach.example", "reihenfolge": 1,
         "position": {"seite": 2, "x": 60, "y": 95, "breite": 180, "hoehe": 50}},
        {"email": "lea.muster@example.org", "reihenfolge": 2,
         "position": {"seite": 2, "x": 300, "y": 95, "breite": 180, "hoehe": 50}}]}, ensure_ascii=False)


# ================================================================ Hilfen

def _signees(d: dict) -> list[dict]:
    """Unterzeichnende aus ``signeeGroups[].signees``; ``signees`` am Dokument ist bei Deepsign veraltet (Rückfall)."""
    gruppen = [g for g in d.get("signeeGroups") or [] if isinstance(g, dict)]
    if not gruppen:
        return [s for s in d.get("signees") or [] if isinstance(s, dict)]
    return [{**s, "signOrder": g.get("signOrder") if s.get("signOrder") is None else s["signOrder"]}
            for g in gruppen for s in g.get("signees") or [] if isinstance(s, dict)]


def _erlaubt(d: dict | None, recht: str) -> bool:
    """``documentPolicy`` von Deepsign; nur ein ausdrückliches Nein sperrt."""
    policy = (d or {}).get("documentPolicy")
    return not (isinstance(policy, dict) and policy.get(recht) is False)


def _zusammenfassung(d: dict) -> dict:
    """Details von Deepsign ohne Personendaten und ohne documentUrl."""
    status = d.get("documentStatus")
    unterzeichnende = []
    for s in _signees(d):
        ss = s.get("signStatus")
        unterzeichnende.append({"signee_id": s.get("signeeId"), "reihenfolge": s.get("signOrder"),
                                "status": SIGNEE_DE.get(ss, ss), "status_deepsign": ss})
    return {"dokument_id": d.get("documentId"), "titel": d.get("documentName"), "status": STATUS_DE.get(status, status),
            "status_deepsign": status, "erstellt": d.get("creationTime"), "unterzeichnende": unterzeichnende}


def _lesen(dokument_id: str, frisch: bool = True) -> tuple[dict, dict | None]:
    """Zusammenfassung (und bei frischem Lesen die Details). Ohne `frisch` aus dem Zwischenspeicher, solange
    jünger als POLL_SEKUNDEN und kein Webhook dazwischenkam."""
    jetzt = time.time()
    if not frisch and dokument_id in _cache():
        zeit, z = _cache()[dokument_id]
        if jetzt - zeit < POLL_SEKUNDEN:
            return {**z, "zwischengespeichert": True, "gelesen": _iso(zeit),
                    "naechste_abfrage_ab": _iso(zeit + POLL_SEKUNDEN)}, None
    d = client().dokument(dokument_id)
    z = _zusammenfassung(d)
    _cache()[dokument_id] = (jetzt, z)
    return {**z, "zwischengespeichert": False, "gelesen": _iso(jetzt)}, d


def _iso(t: float) -> str:
    return datetime.fromtimestamp(t, timezone.utc).isoformat(timespec="seconds")


def _dateiname(titel: str) -> str:
    name = re.sub(r"[\\/:*?\"<>|\r\n\t]+", " ", titel).strip()
    return re.sub(r"\s+", " ", name)[:120] + ".pdf"


def _auftrag_lesen(text: str) -> Auftrag:
    try:
        return Auftrag.model_validate_json(text)
    except ValidationError as e:
        # nur Ort und Art des Fehlers, nie die Eingabewerte (E-Mail-Adressen) zurückgeben
        raise HTTPException(422, [{"loc": list(f["loc"]), "msg": f["msg"]} for f in e.errors()])


def _auftrag_pruefen(a: Auftrag, inhalt: bytes) -> list[str]:
    f = []
    if not inhalt:
        f.append("PDF fehlt oder ist leer")
    elif not inhalt.startswith(b"%PDF-"):
        f.append("Datei ist kein PDF")
    if len(inhalt) > MAX_BYTES:
        f.append("PDF grösser als 40 MB (Grenze von Deepsign)")
    if "@" in a.titel or AHV.search(a.titel):
        f.append("Titel muss neutral sein (keine E-Mail-Adresse, keine AHV-Nummer)")
    if a.referenz is not None and not ID_RE.match(a.referenz):
        f.append("referenz: nur Buchstaben, Ziffern und Bindestrich")
    mails = [u.email.strip().lower() for u in a.unterzeichnende]
    if any(not MAIL_RE.match(m) for m in mails):
        f.append("unterzeichnende: ungültige E-Mail-Adresse")
    if any(not MAIL_RE.match(m.strip().lower()) for m in a.beobachtende):
        f.append("beobachtende: ungültige E-Mail-Adresse")
    if len(set(mails)) != len(mails):
        f.append("unterzeichnende: gleiche E-Mail-Adresse mehrfach")
    url = a.webhook_url or _webhook_vorgabe()
    if url and not url.startswith("https://"):
        f.append("webhook_url muss mit https:// beginnen")
    if url and sitzung.aktuell("deepsign"):
        f.append("webhook_url gibt es im öffentlichen Dienst nicht")
    elif url and not WEBHOOK_SECRET:
        f.append(f"Webhook verlangt {PRAEFIX}WEBHOOK_SECRET")
    return f


def _webhook_vorgabe() -> str:
    return "" if sitzung.aktuell("deepsign") else WEBHOOK_URL


def _absender() -> str:
    """Absendername der Einladung; im öffentlichen Dienst nie der Name unserer Schule als Vorgabe."""
    s = sitzung.aktuell("deepsign")
    return s.wert("ABSENDER", "EduKSX") if s else ABSENDER


def _daten(a: Auftrag) -> dict:
    """`data`-Teil für POST /documents/file."""
    d = {"initiatorAliasName": _absender(), "sendMail": MAIL, "signatureMode": a.modus, "jurisdiction": a.rechtsraum,
         "scanPredefined": a.vordefinierte_felder, "visualSignatureRequirement": "optional",
         **({"comment": a.nachricht} if a.nachricht else {})}
    url = a.webhook_url or _webhook_vorgabe()
    if url:
        d.update(callbackUrl=url, callbackSecret=WEBHOOK_SECRET, callbackEventTypes=list(EREIGNISSE))
    return d


def _signee(u: Unterzeichnende, datei_id: str | None) -> dict:
    """Unterschriftsfelder gelten je Datei des Dokuments (``files[].fileId`` aus der Antwort beim Hochladen)."""
    felder: dict = {}
    if u.position:
        if not datei_id:
            raise DeepsignFehler(502, "Deepsign nennt keine fileId, das Unterschriftsfeld lässt sich nicht setzen")
        p = u.position
        felder[datei_id] = {"autographPositions": [
            {"pageNumber": p.seite, "x": p.x, "y": p.y, "width": p.breite, "height": p.hoehe}]}
    return {"signeeType": "sign", "email": u.email.strip(), "signOrder": u.reihenfolge, "language": "de",
            "fileSignatureFields": felder}


def _schritt(name: str, ok: bool, **mehr) -> dict:
    return {"schritt": name, "ok": ok, **mehr}


# ================================================================ Status

@app.get("/api/v1/status", tags=["Status"], summary="Version, eingerichtet ja/nein, Schalter, Anzahl Aufrufe")
def status():
    c = client() if sitzung.aktuell("deepsign") else _client
    z = c.zaehler if c else None
    return {"ok": True, "version": VERSION, "konfiguriert": (c.cfg if c else config_aus_env()).vollstaendig,
            "schreiben": sitzung.schalter("deepsign", "SCHREIBEN", SCHREIBEN),
            "loeschen": sitzung.schalter("deepsign", "LOESCHEN", LOESCHEN), "api_key": bool(API_KEY),
            "webhook": {"url_vorgabe": bool(WEBHOOK_URL), "geheimnis": bool(WEBHOOK_SECRET)},
            "poll_minuten": POLL_SEKUNDEN / 60, "mail": MAIL,
            "aufrufe": {"lesen": z.lesen, "schreiben": z.schreiben} if z else {"lesen": 0, "schreiben": 0}}


# ================================================================ Dokumente

@app.post("/api/v1/documents", tags=["Dokumente"], status_code=201,
          summary="PDF zur Unterschrift anlegen (Entwurf, Unterzeichnende, optional starten)",
          openapi_extra={"x-eduksx": {"note": "Legt bei Deepsign einen Entwurf an und fügt die Unterzeichnenden "
                                              "hinzu; mit «starten» gehen die Einladungen per E-Mail hinaus. Scheitert "
                                              "ein Schritt, wird der Entwurf wieder gelöscht."}})
def dokument_anlegen(datei: UploadFile = File(..., description="PDF, höchstens 40 MB, ohne AHV-Nummer"),
                     auftrag: str = Form(..., description="Auftrag als JSON (titel, unterzeichnende, …)",
                                         examples=[AUFTRAG_BEISPIEL]),
                     probelauf: bool = Query(False, description="nur prüfen, nichts an Deepsign senden"),
                     _=Depends(schreib_check)):
    a = _auftrag_lesen(auftrag)
    inhalt = datei.file.read(MAX_BYTES + 1)
    fehler = _auftrag_pruefen(a, inhalt)
    if fehler:
        raise HTTPException(400, {"meldung": "Eingabe ungültig – nichts an Deepsign gesendet", "fehler": fehler})
    plan = {"titel": a.titel, "dateiname": _dateiname(a.titel), "referenz": a.referenz, "bytes": len(inhalt),
            "sha256": hashlib.sha256(inhalt).hexdigest(), "modus": a.modus, "rechtsraum": a.rechtsraum,
            "webhook": bool(a.webhook_url or _webhook_vorgabe()), "starten": a.starten,
            "unterzeichnende": [{"nr": i + 1, "reihenfolge": u.reihenfolge, "position": bool(u.position)}
                                for i, u in enumerate(a.unterzeichnende)], "beobachtende": len(a.beobachtende)}
    aufrufe = ["POST /documents/file"] + ["POST /documents/{id}/signees"] * len(a.unterzeichnende) \
        + ["POST /documents/{id}/observers"] * len(a.beobachtende)
    if a.starten:
        aufrufe += ["PUT /documents/{id}/start", "GET /documents/{id}"]
    if probelauf:
        return JSONResponse({"probelauf": True, **plan, "aufrufe": aufrufe}, status_code=200)

    if a.starten:
        versand_check()
    c = client()
    d = c.hochladen(plan["dateiname"], inhalt, _daten(a))
    dok_id = str(d.get("documentId") or "")
    if not dok_id:
        raise HTTPException(502, "Deepsign hat keine documentId zurückgegeben")
    schritte = [_schritt("hochladen", True, dokument_id=dok_id)]
    datei_id = next((str(x["fileId"]) for x in d.get("files") or [] if isinstance(x, dict) and x.get("fileId")), None)
    ergebnis = []

    def abbruch(schritt: str, nr: int, e: Exception) -> JSONResponse:
        schritte.append(_schritt(schritt, False, nr=nr, fehler=str(e)))
        schritte.append(_rueckbau(c, dok_id))
        return JSONResponse({"probelauf": False, "vollstaendig": False, **plan, "dokument_id": dok_id,
                             "schritte": schritte}, status_code=409)

    for i, u in enumerate(a.unterzeichnende):
        try:
            s = c.unterzeichnende_hinzufuegen(dok_id, _signee(u, datei_id))
        except (DeepsignFehler, NichtGefunden) as e:
            return abbruch("unterzeichnende", i + 1, e)
        ergebnis.append({"nr": i + 1, "signee_id": s.get("signeeId"), "reihenfolge": u.reihenfolge,
                         "status": SIGNEE_DE.get(s.get("signStatus"), s.get("signStatus"))})
        schritte.append(_schritt("unterzeichnende", True, nr=i + 1))
    for i, mail in enumerate(a.beobachtende):
        try:
            c.beobachtende_hinzufuegen(dok_id, mail.strip())
        except (DeepsignFehler, NichtGefunden) as e:
            return abbruch("beobachtende", i + 1, e)
        schritte.append(_schritt("beobachtende", True, nr=i + 1))
    antwort = {"probelauf": False, **plan, "dokument_id": dok_id, "unterzeichnende": ergebnis}
    if a.starten:
        schritte += _starten(c, dok_id)
    else:
        z, _ = _lesen(dok_id)
        ok = z["status_deepsign"] == "draft"
        schritte.append(_schritt("kontrolle", ok, status=z["status"]))
    antwort.update(status=_cache()[dok_id][1]["status"], schritte=schritte,
                   vollstaendig=all(s["ok"] for s in schritte))
    log.info("Dokument angelegt (%d Unterzeichnende, gestartet: %s)", len(ergebnis), a.starten)  # ohne Kennung (#259)
    return JSONResponse(antwort, status_code=201 if antwort["vollstaendig"] else 409)


def _rueckbau(c: DeepsignClient, dok_id: str) -> dict:
    """Halben Entwurf bei Deepsign wieder löschen (Entwürfe lassen sich löschen; sonst löscht Deepsign nach 7 Tagen)."""
    try:
        c.loeschen(dok_id)
        _cache().pop(dok_id, None)
        return _schritt("rueckbau_entwurf_geloescht", True)
    except (DeepsignFehler, NichtGefunden) as e:
        return _schritt("rueckbau_entwurf_geloescht", False, fehler=str(e))


def _starten(c: DeepsignClient, dok_id: str) -> list[dict]:
    c.starten(dok_id)
    z, _ = _lesen(dok_id)
    ok = z["status_deepsign"] in ("in-progress", "signed")
    return [_schritt("starten", True), _schritt("kontrolle", ok, status=z["status"])]


@app.get("/api/v1/documents", tags=["Dokumente"], summary="Dokumente bei Deepsign (Übersicht, ohne Personendaten)")
def dokumente(status: Literal["draft", "in-progress", "signed", "withdrawn", "rejected"] | None = Query(
                  None, description="filterDocumentStatus"),
              offset: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=100)):
    d = client().uebersicht(offset=offset, limit=limit, order="creationTime desc", filterDocumentStatus=status)
    liste = d.get("documents") if isinstance(d, dict) else d
    return {"anzahl": d.get("size") if isinstance(d, dict) else None, "offset": offset, "limit": limit,
            "dokumente": [{"dokument_id": x.get("documentId"), "titel": x.get("documentName"),
                           "status": STATUS_DE.get(x.get("documentStatus"), x.get("documentStatus")),
                           "status_deepsign": x.get("documentStatus"), "erstellt": x.get("creationTime")}
                          for x in liste or []]}


@app.get("/api/v1/documents/{document_id}", tags=["Dokumente"],
         summary="Status eines Dokuments und seiner Unterzeichnenden",
         description="Liest bei Deepsign höchstens alle 15 Minuten (DEEPSIGN_POLL_MINUTEN), sonst aus dem "
                     "Zwischenspeicher; ein gültiger Webhook macht den Zwischenspeicher ungültig. Ohne E-Mail-Adressen "
                     "und ohne documentUrl.")
def dokument_status(document_id: str):
    z, _ = _lesen(_id_pruefen(document_id), frisch=False)
    return z


@app.get("/api/v1/documents/{document_id}/signed", tags=["Dokumente"], summary="Signiertes PDF herunterladen",
         response_class=Response,
         openapi_extra={"x-eduksx": {"note": "Nur bei Status «unterschrieben». Antwort mit Cache-Control: no-store "
                                             "und Prüfsumme in X-Sha256; Deepsign löscht 14 Tage nach der letzten "
                                             "Statusänderung.", "permission": "DEEPSIGN_API_KEY gesetzt"}})
def signiert(document_id: str):
    if not API_KEY and not sitzung.aktuell("deepsign"):
        raise HTTPException(403, f"Signierte PDFs nur mit gesetztem {PRAEFIX}API_KEY")
    z, d = _lesen(_id_pruefen(document_id))
    if z["status_deepsign"] != "signed":
        raise HTTPException(409, f"Dokument ist nicht unterschrieben (Status {z['status']})")
    inhalt = client().pdf(d or {})
    if not inhalt.startswith(b"%PDF-"):
        raise HTTPException(502, "Deepsign hat kein PDF geliefert")
    sha = hashlib.sha256(inhalt).hexdigest()
    return Response(inhalt, media_type="application/pdf", headers={
        "Cache-Control": "no-store", "X-Sha256": sha,
        "Content-Disposition": f'attachment; filename="signiert-{document_id}.pdf"'})


# ================================================================ Unterschrift

@app.post("/api/v1/documents/{document_id}/start", tags=["Unterschrift"], summary="Unterschriftsprozess starten",
          openapi_extra={"x-eduksx": {"note": "Deepsign verschickt die Einladungen an die Unterzeichnenden."}})
def starten(document_id: str, probelauf: bool = Query(False), _=Depends(schreib_check)):
    _id_pruefen(document_id)
    z, _d = _lesen(document_id)
    if z["status_deepsign"] != "draft":
        raise HTTPException(409, f"Nur Entwürfe lassen sich starten (Status {z['status']})")
    if not z["unterzeichnende"]:
        raise HTTPException(409, "Dokument hat keine Unterzeichnenden")
    if probelauf:
        return {"probelauf": True, "dokument_id": document_id, "status": z["status"],
                "unterzeichnende": len(z["unterzeichnende"]),
                "aufrufe": ["PUT /documents/{id}/start", "GET /documents/{id}"]}
    versand_check()
    schritte = _starten(client(), document_id)
    antwort = {"probelauf": False, "dokument_id": document_id, "status": _cache()[document_id][1]["status"],
               "schritte": schritte, "vollstaendig": all(s["ok"] for s in schritte)}
    return antwort if antwort["vollstaendig"] else JSONResponse(antwort, status_code=409)


@app.post("/api/v1/documents/{document_id}/remind", tags=["Unterschrift"],
          summary="Einladung erneut senden (alle Offenen oder eine Person)",
          openapi_extra={"x-eduksx": {"note": "Deepsign sendet erneut E-Mails an Unterzeichnende."}})
def erinnern(document_id: str, signee_id: str | None = Query(None, description="nur diese Person (signee_id)"),
             probelauf: bool = Query(False), _=Depends(schreib_check)):
    _id_pruefen(document_id)
    z, _d = _lesen(document_id)
    if z["status_deepsign"] != "in-progress":
        raise HTTPException(409, f"Erinnern nur bei laufender Unterschrift (Status {z['status']})")
    # nur Eingeladene: wer noch wartet (on-hold), hat keine Einladung; «approved» und «obsolete» sind erledigt
    gesperrt = {s.get("signeeId") for s in _signees(_d or {})
                if isinstance(s.get("policy"), dict) and s["policy"].get("canResendInvitation") is False}
    offen = [u for u in z["unterzeichnende"]
             if u["status_deepsign"] in ("pending", "in-progress") and u["signee_id"] not in gesperrt]
    if signee_id:
        if not ID_RE.match(signee_id):
            raise HTTPException(400, "ungültige signee_id")
        offen = [u for u in offen if u["signee_id"] == signee_id]
        if not offen:
            raise HTTPException(409, "Diese Person lässt sich nicht erinnern (noch nicht eingeladen oder erledigt)")
    if not offen:
        raise HTTPException(409, "Niemand zu erinnern (noch nicht eingeladen oder erledigt)")
    ziele = [u["signee_id"] for u in offen if u["signee_id"]]
    if probelauf:
        return {"probelauf": True, "dokument_id": document_id, "erinnern": ziele,
                "aufrufe": ["POST /documents/{id}/signees/{signeeId}/resend-invitation"] * len(ziele)}
    versand_check()
    c = client()
    schritte = []
    for sid in ziele:
        try:
            c.erinnern(document_id, sid)
            schritte.append(_schritt("erinnern", True, signee_id=sid))
        except (DeepsignFehler, NichtGefunden) as e:
            schritte.append(_schritt("erinnern", False, signee_id=sid, fehler=str(e)))
    antwort = {"probelauf": False, "dokument_id": document_id, "schritte": schritte,
               "vollstaendig": all(s["ok"] for s in schritte)}
    return antwort if antwort["vollstaendig"] else JSONResponse(antwort, status_code=409)


@app.post("/api/v1/documents/{document_id}/withdraw", tags=["Unterschrift"], summary="Unterschriftsprozess zurückziehen",
          openapi_extra={"x-eduksx": {"note": "Endgültig: ein zurückgezogenes Dokument lässt sich nicht neu starten."}})
def zurueckziehen(document_id: str, probelauf: bool = Query(False), _=Depends(schreib_check)):
    _id_pruefen(document_id)
    z, _d = _lesen(document_id)
    if z["status_deepsign"] == "draft":
        raise HTTPException(409, "Entwürfe lassen sich nicht zurückziehen, sondern löschen (DELETE)")
    if z["status_deepsign"] != "in-progress":
        raise HTTPException(409, f"Zurückziehen nur bei laufender Unterschrift (Status {z['status']})")
    if not _erlaubt(_d, "canWithdraw"):
        raise HTTPException(409, "Deepsign erlaubt das Zurückziehen dieses Dokuments nicht")
    if probelauf:
        return {"probelauf": True, "dokument_id": document_id, "status": z["status"],
                "aufrufe": ["PUT /documents/{id}/withdraw", "GET /documents/{id}"]}
    client().zurueckziehen(document_id)
    z2, _d = _lesen(document_id)
    ok = z2["status_deepsign"] == "withdrawn"
    antwort = {"probelauf": False, "dokument_id": document_id, "status": z2["status"],
               "schritte": [_schritt("zurueckziehen", True), _schritt("kontrolle", ok, status=z2["status"])],
               "vollstaendig": ok}
    return antwort if ok else JSONResponse(antwort, status_code=409)


@app.delete("/api/v1/documents/{document_id}", tags=["Unterschrift"], summary="Dokument bei Deepsign löschen",
            openapi_extra={"x-eduksx": {"permission": "DEEPSIGN_LOESCHEN=1",
                                        "note": "Entwürfe, unterschriebene, zurückgezogene und abgelehnte Dokumente, "
                                                "sofern Deepsign es erlaubt; laufende zuerst zurückziehen. "
                                                "Unterschriebene erst nach dem Abholen löschen."}})
def loeschen(document_id: str, probelauf: bool = Query(False), _=Depends(schreib_check)):
    _id_pruefen(document_id)
    if not probelauf and not sitzung.schalter("deepsign", "LOESCHEN", LOESCHEN):
        raise HTTPException(403, f"Löschen ist deaktiviert ({PRAEFIX}LOESCHEN=1 setzen)")
    z, _d = _lesen(document_id)
    if z["status_deepsign"] == "in-progress":
        raise HTTPException(409, "Laufende Unterschrift zuerst zurückziehen")
    if not _erlaubt(_d, "canDelete"):
        raise HTTPException(409, "Deepsign erlaubt das Löschen dieses Dokuments nicht")
    if probelauf:
        return {"probelauf": True, "dokument_id": document_id, "status": z["status"],
                "aufrufe": ["DELETE /documents/{id}", "GET /documents/{id}"]}
    c = client()
    c.loeschen(document_id)
    _cache().pop(document_id, None)
    try:
        c.dokument(document_id)
        ok = False
    except NichtGefunden:
        ok = True
    antwort = {"probelauf": False, "dokument_id": document_id, "geloescht": ok,
               "schritte": [_schritt("loeschen", True), _schritt("kontrolle", ok)], "vollstaendig": ok}
    return antwort if ok else JSONResponse(antwort, status_code=409)


# ================================================================ Webhook

@app.post(WEBHOOK_PFAD, tags=["Webhook"], summary="Benachrichtigung von Deepsign empfangen (HMAC-geprüft)",
          openapi_extra={"x-eduksx": {"effect": "read", "danger": False,
                                      "note": "Wird von Deepsign aufgerufen (ohne X-API-Key). Prüft "
                                              "X-DeepSign-Signature-256; speichert nur Ereignis, Dokument- und "
                                              "Signee-ID; protokolliert keine Inhalte."}})
async def webhook(request: Request, x_deepsign_signature_256: str | None = Header(None)):
    if not WEBHOOK_SECRET:
        raise HTTPException(501, f"Webhook nicht eingerichtet ({PRAEFIX}WEBHOOK_SECRET setzen)")
    roh = await request.body()
    if len(roh) > 16 * 1024:
        raise HTTPException(413, "zu gross")
    if not signatur_gueltig(WEBHOOK_SECRET, roh, x_deepsign_signature_256):
        log.warning("Webhook mit ungültiger Signatur abgewiesen")
        raise HTTPException(401, "Signatur ungültig")
    try:
        d = json.loads(roh)
    except ValueError:
        raise HTTPException(400, "kein JSON")
    ereignis, dok_id = d.get("eventType"), str(d.get("documentId") or "")
    if ereignis not in EREIGNISSE or not ID_RE.match(dok_id):
        raise HTTPException(400, "unbekanntes Ereignis")
    sid = d.get("signeeId")
    _cache().pop(dok_id, None)  # nächste Statusabfrage liest frisch
    _ereignisse.append({"ereignis": ereignis, "dokument_id": dok_id,
                        "signee_id": str(sid) if sid and ID_RE.match(str(sid)) else None,
                        "zeit_deepsign": str(d.get("timestamp") or "")[:40] or None, "eingang": _iso(time.time())})
    log.info("Webhook angenommen")
    return {"ok": True}


@app.get("/api/v1/events", tags=["Webhook"], summary="Empfangene Webhook-Ereignisse (nur im Arbeitsspeicher)")
def ereignisse(seit: str | None = Query(None, description="nur Ereignisse ab diesem Zeitpunkt (ISO, UTC)",
                                        examples=["2026-12-05T08:00:00+00:00"]),
               dokument_id: str | None = Query(None)):
    if sitzung.aktuell("deepsign"):
        return []  # Webhooks gehören zum eigenen Server, nicht zu einer Sitzung des öffentlichen Dienstes
    return [e for e in _ereignisse
            if (not seit or e["eingang"] >= seit) and (not dokument_id or e["dokument_id"] == dokument_id)]


# ================================================================ Direkte Endpunkte (#228)
# Die übrigen Endpunkte des Intranet-Plugins «DeepSign» 0.8.2 (Konto, Umschläge, Gruppen und Reihenfolge, Beobachtende,
# Anhänge, Hash- und Datei-Signatur, Siegel) als Durchreiche über shared/fremd_api.py – gleiche Anmeldung und Schalter
# (DEEPSIGN_SCHREIBEN, DEEPSIGN_LOESCHEN, API-Key, ?probelauf=true). Die fachlichen Endpunkte oben bleiben der Weg für
# den Ablauf «PDF zur Unterschrift»; die direkten sind für Sonderfälle und die Testplattform.
import sys as _sys  # noqa: E402

if str(Path(__file__).resolve().parents[3]) not in _sys.path:
    _sys.path.append(str(Path(__file__).resolve().parents[3]))
from shared import katalog  # noqa: E402
from shared.fremd_api import Anmeldung, FremdApi, Verbindung, endpunkte_laden, saetze  # noqa: E402

KONTO_URL = "https://deepcloud.swiss/api/v1"


def _direkt_verbindung() -> Verbindung:
    cfg = config_aus_env()
    return Verbindung(base_url=cfg.base_url, hosts={"account": _env("KONTO_URL", KONTO_URL)}, timeout=cfg.timeout,
                      user_agent="eduksx-deepsign-api",
                      anmeldung=Anmeldung(art="passwort", token_url=cfg.token_url, client_id=cfg.client_id,
                                          client_secret=cfg.client_secret, benutzer=cfg.benutzer,
                                          passwort=cfg.passwort, hosts=("", "account")))


ENDPUNKTE_DIREKT = endpunkte_laden(Path(__file__).resolve().parent / "endpunkte.json")
THEMEN += [
    {"name": "Konto",
     "description": "Service-Benutzer, Profil, Signaturstufen, Identifikation, Siegel, eigene Unterschrift."},
    {"name": "Dokumente (direkt)",
     "description": "Unterzeichnende, Gruppen, Reihenfolge, Beobachtende, Dateien und Anhänge."},
    {"name": "Service-Signatur", "description": "Hash und Datei selbst signieren oder versiegeln."},
]
direkt = FremdApi(praefix=PRAEFIX, system="Deepsign", verbindung=_direkt_verbindung, log=log)
direkt.routen(app, ENDPUNKTE_DIREKT)
katalog.einbinden(app, direkt, Path(__file__).resolve().parent / "schnittstelle.tsv")


# ================================================================ Auf der DeepSign-Seite vorbereiten

def _seite_link(dokument_id: str) -> str:
    """Kurzlebiger Link auf die DeepSign-Seite; die Antwort ist die Adresse als Text oder JSON-Zeichenkette."""
    url = direkt.holen("POST", f"/documents/{dokument_id}/document-access-url",
                       "/documents/{document_id}/document-access-url", roh=True).strip(' \n\r\t"').replace("\\/", "/")
    if not url.startswith("https://"):
        raise HTTPException(502, "Deepsign hat keinen Link geliefert")
    return url


@app.post("/api/v1/documents/prepare", tags=["Dokumente"], status_code=201,
          summary="PDF als Entwurf hochladen und Link zur DeepSign-Seite holen",
          openapi_extra={"x-eduksx": {"id": "document-prepare", "danger": True,
                                      "note": "Unterzeichnende, Felder und Start setzt die Person dann bei DeepSign. Der Link gilt "
                                              "etwa 5 Minuten und gibt volle Kontrolle über das Dokument: nicht weitergeben."}})
def vorbereiten(datei: UploadFile = File(..., description="PDF, höchstens 40 MB, ohne AHV-Nummer"),
                titel: str = Form("", max_length=120, description="neutraler Titel ohne Namen; leer = Dateiname"),
                nachricht: str = Form("", max_length=2000, description="Text in der Einladung"),
                modus: Literal["timestamp", "advanced", "qualified"] = Form("advanced"),
                rechtsraum: Literal["zertes", "eidas"] = Form("zertes"),
                probelauf: bool = Query(False, description="nur prüfen, nichts an Deepsign senden"), _=Depends(schreib_check)):
    inhalt = datei.file.read(MAX_BYTES + 1)
    name = titel.strip() or re.sub(r"\.pdf$", "", datei.filename or "", flags=re.I).strip()
    fehler = [t for ok, t in ((inhalt.startswith(b"%PDF-"), "Datei ist kein PDF"), (len(inhalt) <= MAX_BYTES, "PDF grösser als 40 MB (Grenze von Deepsign)"),
                              (len(name) >= 3, "Titel fehlt"), ("@" not in name and not AHV.search(name), "Titel muss neutral sein (keine E-Mail-Adresse, keine AHV-Nummer)")) if not ok]
    if fehler:
        raise HTTPException(400, {"meldung": "Eingabe ungültig – nichts an Deepsign gesendet", "fehler": fehler})
    if probelauf:
        return JSONResponse({"probelauf": True, "titel": name, "bytes": len(inhalt), "geaendert": False}, status_code=200)
    d = client().hochladen(_dateiname(name), inhalt, {
        "documentName": name, "initiatorAliasName": _absender(), "sendMail": MAIL, "signatureMode": modus, "jurisdiction": rechtsraum,
        "visualSignatureRequirement": "optional", **({"comment": nachricht.strip()} if nachricht.strip() else {})})
    dok_id = str(d.get("documentId") or "")
    if not ID_RE.match(dok_id):
        raise HTTPException(502, "Deepsign hat keine documentId zurückgegeben")
    try:
        link, hinweis = _seite_link(dok_id), None
    except HTTPException as f:  # der Entwurf besteht schon: ID nicht verlieren
        link, hinweis = None, f"Entwurf angelegt, aber kein Link: {f.detail}. Später mit POST /api/v1/documents/{{id}}/edit-link holen."
    return JSONResponse({"probelauf": False, "dokument_id": dok_id, "status": "entwurf", "link": link, "hinweis": hinweis},
                        status_code=201, headers={"Cache-Control": "no-store"})


@app.get("/api/v1/service-user/link", tags=["Konto"], summary="Link, um in DeepAdmin einen Service-Benutzer zu erstellen",
         openapi_extra={"x-eduksx": {"id": "service-user-link", "note": "Mit dem DeepCloud-Konto der Schule anmelden und den Zugriff bestätigen. "
                                                                        "Benutzername und Passwort zeigt DeepAdmin nur einmal."}})
def service_benutzer(umgebung: Literal["produktion", "test"] = Query("produktion")) -> dict:
    kunde = config_aus_env().client_id
    if not kunde:
        raise HTTPException(409, "Zuerst die Client-ID von DeepCloud eintragen")
    admin = "https://admin.int.deepcloud.swiss" if umgebung == "test" else "https://admin.deepcloud.swiss"
    return {"link": f"{admin}/third-party-connection/?" + urlencode(
        {"response_type": "service_account", "client_id": kunde, "response_mode": "copy_paste"})}


@app.get("/api/v1/overview/signature-options", tags=["Konto"], summary="Signaturstufen, Identifikation und Siegel, lesbar zusammengestellt",
         openapi_extra={"x-eduksx": {"id": "overview-signature-options"}})
def signatur_angebot(jurisdiction: Literal["zertes", "eidas"] = Query("zertes")) -> dict:
    stufen_de = {"timestamp": "Einfach (Zeitstempel)", "advanced": "Fortgeschritten", "qualified": "Qualifiziert"}
    dienst_de = {"ras": "MobileID", "did": "DeepID"}
    raum_de = {"zertes": "Schweiz (ZertES)", "eidas": "EU (eIDAS)"}
    stufen = []
    angebot = direkt.holen("GET", "/available-modes")
    for stufe, raeume in (angebot if isinstance(angebot, dict) else {}).items():
        for raum, dienste in (raeume.items() if isinstance(raeume, dict) and raeume else [(None, [])]):
            stufen.append({"mode": stufe, "name": stufen_de.get(stufe, stufe), "jurisdiction": raum, "jurisdiction_name": raum_de.get(raum or "", raum),
                           "identification": [dienst_de.get(x, x) for x in dienste or [] if isinstance(x, str)]})
    identifikation = {}
    for stufe in ("advanced", "qualified"):
        d = direkt.holen("GET", "/users/me/available-authority-services", abfrage={"signatureMode": stufe, "jurisdiction": jurisdiction})
        identifikation[stufe] = [{"service": s, "name": dienst_de.get(s, s), "available": not (isinstance(i, dict) and i.get("available") is False)}
                                 for s, i in (d if isinstance(d, dict) else {}).items()]
    siegel = [{"id": s.get("sealId"), "key": s.get("sealKey"), "name": s.get("displayName") or s.get("name")}
              for s in saetze(direkt.holen("GET", "/users/me/seals"), "seals")]
    return {"modes": stufen, "identification": identifikation, "seals": siegel}


# Plugin-Beschreibung für Testplattform und Intranet (GET /plugin.json, #42). Fehlt shared/ (z. B. im Docker-Image),
# entfällt /plugin.json; die Testplattform erzeugt die Beschreibung dann selbst aus /openapi.json.
def _plugin_json_einbinden(app) -> None:
    import sys
    wurzel = str(Path(__file__).resolve().parents[3])
    if wurzel not in sys.path:
        sys.path.append(wurzel)
    try:
        from shared.plugin_export import einbinden
    except ImportError:
        return
    einbinden(app, Path(__file__).resolve().parents[1])


_plugin_json_einbinden(app)
