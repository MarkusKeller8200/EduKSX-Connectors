"""Öffentlicher Dienst der EduKSX-Connectors (Konzept: ``docs/KONZEPT-OEFFENTLICHER-SERVICE.md``).

    GET  /                               Oberfläche
    GET  /api/v1/connectors              Verzeichnis: Anmeldewege, Rechte, Basisdienste
    POST /api/v1/sessions                Anmeldung am Fremdsystem → Sitzungstoken
    …    /api/v1/sessions/current        Zustand, Modus, zweiter Schritt, Abmelden
    …    /api/v1/services/…              Basisdienste (Modus «normal»)
    …    /<connector>/api/v1/…           alle Endpunkte des Connectors (Modus «erweitert»)

Der Dienst hat keine eigenen Zugänge, keine Datenbank und schreibt keine Dateien. Zugangsdaten aus der Umgebung des
Connector-Servers gelten hier nie (``shared/sitzung.py``). Genau ein Prozess, weil die Sitzungen im Speicher liegen:

    uvicorn dienst.app:app --host 0.0.0.0 --port 8080 --workers 1 --no-access-log
"""
import asyncio
import hashlib
import hmac
import importlib
import json
import logging
import os
import re
import secrets
import sys
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager, contextmanager
from pathlib import Path
from typing import Annotated, Any, Literal

from fastapi import Depends, FastAPI, File, HTTPException, Query, Request, Response, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from starlette.formparsers import MultiPartParser

HIER = Path(__file__).resolve().parent
from shared import katalog  # noqa: E402
from shared.plugin_export import manifest  # noqa: E402
from shared.sitzung import RECHTE, Sitzung  # noqa: E402
from shared.vertrag import Abruflimit, absender as absender_kennung, einrichten as vertrag_einrichten  # noqa: E402

from . import REPO, VERSION, basis, microsoft  # noqa: E402
from .anmeldung import CONNECTORS, OHNE_PERSONENDATEN, AnmeldeFehler, anmelden, konto as kontokennung, weiterleitung, zwei_faktor  # noqa: E402
from .intern import Antwort, Rufer  # noqa: E402
from .kante import KOERPER_GRENZE, Abgewiesen, Kante, bearer  # noqa: E402
from .speicher import Speicher, ZuVieleSitzungen  # noqa: E402

log = logging.getLogger("connectors.dienst")
# Hochgeladene Dateien bleiben im Arbeitsspeicher; Starlette legt sie sonst ab 1 MB im Temp-Ordner ab
MultiPartParser.spool_max_size = KOERPER_GRENZE
# Gebaute Oberfläche (Quelle: server/oberflaeche, Bau im Dockerfile oder mit «npm run build»), nicht im Repository
OBERFLAECHE = HIER / "seite"
SEITEN = ("/", "/systeme/{name}", "/sitemap", "/datenschutz", "/rechtliches", microsoft.RUECKWEG)  # Wege der Oberfläche, alle index.html
ARTEN = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".svg": "image/svg+xml", ".woff2": "font/woff2"}
STUFEN = ("alpha", "beta", "rc", "stabil")
# «data:» nur für Bilder: die Modul-Symbole im Fenster «Erscheinungsbild» (@eduksx/ui ab 0.16)
SEITEN_CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; "
              "form-action 'none'; base-uri 'none'; frame-ancestors 'none'")
RECHTE_TEXT = {
    "dokumente": "Dokumente lesen und herunterladen",
    "schreiben": "Einträge anlegen und ändern",
    "loeschen": "Einträge löschen",
    "versand": "Briefe und Einladungen an Dritte senden",
    "schuetzenswert": "Besonders schützenswerte Daten zeigen (Gesundheit, Zeugnisse, Personaldossier)",
}
Modus = Literal["normal", "erweitert"]


def _zahl(name: str, vorgabe: int) -> int:
    """Ganze Zahl ab 1 aus der Umgebung; Ungültiges ergibt die Vorgabe, damit ein Tippfehler keine Grenze aufhebt."""
    text = os.environ.get(name, "").strip()
    return int(text) if text.isdecimal() and int(text) > 0 else vorgabe


def links() -> dict[str, str]:
    """Links der Fusszeile (EduKSX-UI, Guideline 4.1). Für Datenschutz und Rechtliches gibt es eingebaute Seiten; der
    Betrieb kann eigene nennen (nur https)."""
    quelle = "https://github.com/MarkusKeller8200/EduKSX-Connectors"
    aus = {"versionen": f"{quelle}/blob/main/CHANGELOG.md", "hilfe": f"{quelle}/blob/main/docs/OEFFENTLICHER-SERVICE.md", "quellcode": quelle, "fehler": f"{quelle}/issues/new/choose"}
    for name in ("hilfe", "datenschutz", "rechtliches"):
        wert = os.environ.get(f"DIENST_{name.upper()}_URL", "").strip()
        if wert.startswith("https://"):
            aus[name] = wert
    return aus


def stufe() -> str:
    """Stufe des Builds für den Stempel hinter der Version; ohne gültige Angabe «beta», bis es ein Release gibt."""
    wert = os.environ.get("DIENST_STUFE", "").strip().lower()
    return wert if wert in STUFEN else "beta"


def betrieb() -> dict[str, str | None]:
    """Wer den Dienst betreibt; steht auf den Seiten Datenschutz und Rechtliches. Ohne Angabe gelten sie als Entwurf."""
    return {n: os.environ.get(f"DIENST_{n.upper()}", "").strip()[:200] or None for n in ("betreiber", "kontakt")}


# ----------------------------------------------------------------------------------------------- Eingaben
class Anmeldung(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    connector: str = Field(..., max_length=40, examples=["escola"])
    art: str | None = Field(None, max_length=40, description="Anmeldeweg; leer = der erste", examples=["web"])
    zugang: dict[str, Any] = Field(default_factory=dict, max_length=20, description="Felder des Anmeldewegs",
                                   examples=[{"benutzer": "<Benutzername>", "passwort": "<Passwort>"}])
    modus: Modus = Field("normal", description="normal = Basisdienste, erweitert = zusätzlich alle Endpunkte")
    rechte: list[Literal["dokumente", "schreiben", "loeschen", "versand", "schuetzenswert"]] = Field(
        default_factory=list, max_length=5, description="Was die Sitzung ausser Lesen darf; später nur kürzbar")


class Aenderung(BaseModel):
    model_config = ConfigDict(extra="forbid")
    modus: Modus | None = None
    rechte: list[str] | None = Field(None, max_length=5, description="Neue, kleinere Auswahl")


class Code(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    code: str = Field(..., pattern=r"^[0-9 ]{4,12}$")


class Rueckkehr(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    code: str = Field(..., min_length=1, max_length=8000)
    zustand: str = Field(..., min_length=1, max_length=200, description="Wert «state» aus der Adresse")


class Methode(BaseModel):
    model_config = ConfigDict(extra="forbid")
    methode: str = Field(..., pattern=r"^[a-z0-9-]{2,30}$", examples=["totp"])


CODE = ":code"  # eigener Zähler für den zweiten Schritt: falsche Passwörter anderer sperren ihn nicht


class Bremse:
    """Bremst Anmeldeversuche je Absender und Fehlversuche je Konto, damit niemand hier Passwörter durchprobiert."""

    FENSTER = 15 * 60

    def __init__(self, je_minute: int, fehlversuche: int, uhr: Any):
        self.absender = Abruflimit(je_minute, uhr)
        self.fehlversuche = fehlversuche
        self.uhr = uhr
        self._schluessel = secrets.token_bytes(32)
        self._konten: dict[str, tuple[float, int]] = {}
        self._laufend: dict[str, int] = {}

    def konto(self, a: Anmeldung) -> str:
        """Etikett des Kontos ohne lesbaren Benutzernamen; leer bei Anmeldewegen ohne Konto."""
        kennung = kontokennung(a.connector, a.art, a.zugang)
        return hmac.new(self._schluessel, kennung.encode("utf-8", "replace"), hashlib.sha256).hexdigest() if kennung else ""

    def gesperrt(self, konto: str) -> int:
        seit, anzahl = self._konten.get(konto, (0.0, 0))
        rest = int(seit + self.FENSTER - self.uhr())
        if anzahl >= self.fehlversuche and rest > 0:
            return max(1, rest)
        # Laufende Versuche zählen mit, sonst liessen sich mit gleichzeitigen Anfragen mehr Passwörter prüfen
        return 5 if (anzahl if rest > 0 else 0) + self._laufend.get(konto, 0) >= self.fehlversuche else 0

    @contextmanager
    def versuch(self, konto: str) -> Iterator[None]:
        """Zählt einen Versuch, solange das Fremdsystem noch nicht geantwortet hat."""
        self._laufend[konto] = self._laufend.get(konto, 0) + 1
        try:
            yield
        finally:
            self._laufend[konto] -= 1
            if not self._laufend[konto]:
                del self._laufend[konto]

    def fehlversuch(self, konto: str) -> None:
        jetzt = self.uhr()
        if len(self._konten) > 10_000:
            self._konten = {k: v for k, v in self._konten.items() if v[0] + self.FENSTER > jetzt}
        seit, anzahl = self._konten.get(konto, (jetzt, 0))
        self._konten[konto] = (seit, anzahl + 1) if seit + self.FENSTER > jetzt else (jetzt, 1)

    def erfolg(self, konto: str) -> None:
        self._konten.pop(konto, None)


def _absender(request: Request) -> str:
    return absender_kennung(request.client.host if request.client else None)


def apis_laden() -> dict[str, tuple[Any, dict]]:
    """Name → (App, api.json) der eingebundenen Connectors: ``DIENST_CONNECTORS`` (Namen oder ``alle``), sonst nur
    die Systeme ohne Personendaten."""
    nur = {n.strip().lower() for n in os.environ.get("DIENST_CONNECTORS", "").split(",") if n.strip()} or set(OHNE_PERSONENDATEN)
    aus = {}
    for name in CONNECTORS:
        ordner = REPO / "apis" / name
        if name not in nur and "alle" not in nur:
            continue
        if str(ordner) not in sys.path:
            sys.path.insert(0, str(ordner))
        aus[name] = (importlib.import_module(f"{name}_api.app").app,
                     json.loads((ordner / "api.json").read_text(encoding="utf-8")))
    return aus


def create_app(speicher: Speicher | None = None) -> FastAPI:
    apis = apis_laden()
    speicher = speicher if speicher is not None else Speicher(
        leerlauf=_zahl("DIENST_LEERLAUF_MINUTEN", 30) * 60, hoechstens=_zahl("DIENST_SITZUNG_STUNDEN", 8) * 3600,
        anzahl=_zahl("DIENST_SITZUNGEN", 2000), je_absender=_zahl("DIENST_SITZUNGEN_JE_ABSENDER", 50))
    bremse = Bremse(_zahl("DIENST_ANMELDUNGEN_PRO_MINUTE", 10), _zahl("DIENST_FEHLVERSUCHE", 5), speicher.uhr)

    @asynccontextmanager
    async def ablauf(_: FastAPI) -> AsyncIterator[None]:
        speicher.starten()
        yield
        await run_in_threadpool(speicher.alle_beenden)

    app = FastAPI(
        title="EduKSX-Connectors – öffentlicher Dienst", version=VERSION, docs_url=None, redoc_url=None, lifespan=ablauf,
        openapi_url="/openapi.json", description=(
            "Alle Schnittstellen über eine API: am Fremdsystem anmelden (`POST /api/v1/sessions`), danach mit dem "
            "Sitzungstoken (`Authorization: Bearer …`) die Basisdienste oder im Modus «erweitert» jeden Endpunkt des "
            "Connectors unter `/<connector>/api/v1/…` verwenden. Es wird nichts gespeichert."),
        openapi_tags=[{"name": "Verzeichnis", "description": "Was es gibt."},
                      {"name": "Sitzung", "description": "Anmelden, zweiter Schritt, Abmelden."},
                      {"name": "Basisdienste", "description": "Gleiche Aufrufe für alle Systeme."}])
    app.state.speicher = speicher
    app.state.bremse = bremse
    beschreibungen: dict[str, list[dict]] = {}

    # ------------------------------------------------------------------------------------------- Fehler
    @app.exception_handler(Abgewiesen)
    async def _abgewiesen(_: Request, e: Abgewiesen) -> JSONResponse:
        return JSONResponse({"detail": str(e)}, status_code=e.status)

    @app.exception_handler(AnmeldeFehler)
    async def _anmeldefehler(_: Request, e: AnmeldeFehler) -> JSONResponse:
        return JSONResponse({"detail": str(e)}, status_code=e.status)

    @app.exception_handler(Antwort)
    async def _antwort(_: Request, e: Antwort) -> JSONResponse:
        return JSONResponse({k: v for k, v in e.inhalt.items() if k != "request_id"}, status_code=e.status)

    @app.exception_handler(RequestValidationError)
    async def _eingabe(_: Request, e: RequestValidationError) -> JSONResponse:
        """Wie FastAPI, aber ohne die gesendeten Werte: Darin könnten Zugangsdaten stehen."""
        return JSONResponse({"detail": [{k: f[k] for k in ("type", "loc", "msg") if k in f} for f in e.errors()]},
                            status_code=422)

    # ------------------------------------------------------------------------------------------- Sitzung holen
    async def wartende(request: Request) -> Sitzung:
        s = speicher.holen(bearer(request.scope["headers"]))
        if s is None:
            raise HTTPException(401, "Sitzungstoken fehlt oder ist abgelaufen (POST /api/v1/sessions)",
                                {"WWW-Authenticate": "Bearer"})
        return s

    async def belegt(s: Annotated[Sitzung, Depends(wartende)]) -> AsyncIterator[Sitzung]:
        if not speicher.betreten(s):
            raise HTTPException(429, "Zu viele gleichzeitige Anfragen in dieser Sitzung", {"Retry-After": "2"})
        try:
            yield s
        finally:
            speicher.verlassen(s)

    Wartend = Annotated[Sitzung, Depends(wartende)]
    Belegt = Annotated[Sitzung, Depends(belegt)]

    def zustand(s: Sitzung) -> dict[str, Any]:
        d = {"connector": s.connector, "art": s.art, "status": s.status, "modus": s.modus, "rechte": sorted(s.rechte),
             **speicher.endet(s)}
        if s.modus == "erweitert":
            d["basis"] = f"/{s.connector}/api/v1"
        return d

    # ------------------------------------------------------------------------------------------- Verzeichnis
    def connector_info(name: str) -> dict[str, Any]:
        c, info = CONNECTORS[name], apis[name][1]
        p = info["plugin"]
        return {
            "name": name, "titel": str(info["titel"]).removesuffix("-API"), "version": info["version"],
            "beschreibung": p.get("beschreibung"), "datenhinweis": p.get("data_notice"), "stand": p.get("status"),
            "hinweis": c.hinweis or None, "rechte": [{"id": r, "text": RECHTE_TEXT[r]} for r in c.rechte],
            "anmeldung": [{"id": a.id, "titel": a.titel, "hinweis": a.hinweis or None, "zwei_faktor": a.zwei_faktor, "basisdienste": a.basisdienste,
                           "felder": [f.beschreibung() for f in a.felder]} for a in c.wege],
            "original": hasattr(apis[name][0].state, "schnittstelle"), "basisdienste": basis.verzeichnis(name)}

    def bekannt(name: str) -> str:
        if name not in apis:
            raise HTTPException(404, "Diesen Connector gibt es nicht")
        return name

    @app.get("/api/v1/connectors", tags=["Verzeichnis"], summary="Alle Connectors mit Anmeldewegen und Basisdiensten")
    async def connectors() -> dict:
        return {"dienst": VERSION, "stufe": stufe(), "links": links(), "betrieb": betrieb(), "connectors": [connector_info(n) for n in apis]}

    @app.get("/api/v1/connectors/{name}", tags=["Verzeichnis"], summary="Ein Connector")
    async def connector(name: str) -> dict:
        return connector_info(bekannt(name))

    @app.get("/api/v1/connectors/{name}/endpoints", tags=["Verzeichnis"],
             summary="Alle Endpunkte eines Connectors (Modus «erweitert»)")
    async def endpunkte(name: str) -> dict:
        bekannt(name)
        if name not in beschreibungen:
            m = manifest(apis[name][0].openapi(), apis[name][1])
            beschreibungen[name] = [
                {k: v for k, v in e.items() if not k.startswith("x-") and k != "permission"}
                | {"path": f"/{name}{e['path']}"} for e in m["service"]["endpoints"] if not _gesperrt(e["path"])]
        return {"connector": name, "anzahl": len(beschreibungen[name]), "endpunkte": beschreibungen[name]}

    @app.get("/api/v1/connectors/{name}/original", tags=["Verzeichnis"],
             summary="Alle offiziellen Aufrufe eines Herstellers suchen (Originalpfade, Modus «erweitert»)")
    def original(name: str, suche: str = Query("", max_length=200, description="Wörter aus Pfad oder Titel"),
                 methode: str = Query("", pattern=r"^(GET|POST|PUT|PATCH|DELETE)?$"),
                 recht: str = Query("", pattern=r"^[a-z]{0,20}$"), ab: int = Query(0, ge=0),
                 anzahl: int = Query(100, ge=1, le=1000)) -> dict:
        datei = getattr(apis[bekannt(name)][0].state, "schnittstelle", None)
        if datei is None:
            raise HTTPException(404, "Für dieses System gibt es keine offizielle Beschreibung")
        d = katalog.schnittstelle(datei).suchen(suche, methode, recht, ab, anzahl)
        return {**d, "aufrufe": [a | {"aufruf": f"/{name}{a['aufruf']}"} for a in d["aufrufe"]]}

    @app.get("/api/v1/connectors/{name}/openapi.json", tags=["Verzeichnis"], summary="OpenAPI eines Connectors")
    async def openapi_connector(name: str) -> dict:
        spec = apis[bekannt(name)][0].openapi()
        return {**spec, "servers": [{"url": f"/{name}"}], "security": [{"sitzung": []}],
                "paths": {p: v for p, v in spec["paths"].items() if not _gesperrt(p)},
                "components": {**spec.get("components", {}),
                               "securitySchemes": {"sitzung": {"type": "http", "scheme": "bearer"}}}}

    # ------------------------------------------------------------------------------------------- Sitzung
    @app.post("/api/v1/sessions", tags=["Sitzung"], status_code=201,
              summary="Am Fremdsystem anmelden und ein Sitzungstoken erhalten",
              description="Benutzername und Passwort gehen an das Fremdsystem und werden nicht gespeichert. `status` ist "
                          "`angemeldet` oder `2fa_erforderlich` (dann `POST /api/v1/sessions/current/2fa`)"
                          " oder `weiterleitung_erforderlich` (dann `weiterleitung` im Browser öffnen). Das Token "
                          "steht nur in dieser Antwort.")
    async def neu(a: Anmeldung, request: Request) -> dict:
        bekannt(a.connector)
        absender = _absender(request)
        warten = bremse.absender.pruefen(absender)
        konto = bremse.konto(a)
        warten = warten or (max(bremse.gesperrt(konto), bremse.gesperrt(konto + CODE)) if konto else 0)
        if warten:
            raise HTTPException(429, "Zu viele Anmeldeversuche, bitte später erneut versuchen",
                                {"Retry-After": str(warten)})
        try:
            speicher.platz(absender)
            with bremse.versuch(konto):
                s, art, ergebnis = await run_in_threadpool(anmelden, a.connector, a.art, a.zugang, list(a.rechte), a.modus)
            s.setzen("konto", konto)
            token = speicher.anlegen(s, absender, art.abmelden, art.halten)
        except ZuVieleSitzungen as e:
            raise HTTPException(429, str(e), {"Retry-After": "60"}) from None
        except AnmeldeFehler as e:
            if e.status == 401 and konto:
                bremse.fehlversuch(konto)
            log.info("Anmeldung %s: abgelehnt (%s)", a.connector, e.status)
            raise
        if s.status == "angemeldet":
            bremse.erfolg(konto)
        log.info("Anmeldung %s: %s", a.connector, s.status)
        return {"token": token, **zustand(s), **{k: v for k, v in ergebnis.items() if k != "status"}}

    @app.get("/api/v1/sessions/current", tags=["Sitzung"], summary="Zustand der Sitzung")
    async def aktuell(s: Wartend) -> dict:
        return zustand(s)

    @app.patch("/api/v1/sessions/current", tags=["Sitzung"],
               summary="Modus wechseln oder Rechte abgeben (mehr Rechte nur mit neuer Anmeldung)")
    async def aendern(b: Aenderung, s: Wartend) -> dict:
        if b.rechte is not None:
            if not set(b.rechte) <= s.rechte:
                raise HTTPException(403, "Rechte lassen sich nur abgeben; für mehr Rechte bitte neu anmelden")
            s.rechte = frozenset(b.rechte)
        if b.modus:
            s.modus = b.modus
        return zustand(s)

    @app.delete("/api/v1/sessions/current", tags=["Sitzung"], status_code=204, summary="Abmelden")
    async def beenden(request: Request, _: Wartend) -> Response:
        await run_in_threadpool(speicher.beenden, bearer(request.scope["headers"]))
        return Response(status_code=204)

    async def zweiter_schritt(request: Request, s: Sitzung, schritt: str, wert: str = "") -> dict:
        if schritt in ("code", "erneut", "app", "methode"):  # Codes nicht durchprobieren, keine Flut von Nachrichten
            versuche = s.objekt("zf_versuche", dict)
            versuche[schritt] = versuche.get(schritt, 0) + 1
            if versuche[schritt] > 5:
                await run_in_threadpool(speicher.beenden, bearer(request.scope["headers"]))
                raise HTTPException(429, "Zu viele Versuche, bitte neu anmelden")
        if schritt != "code":
            r = await run_in_threadpool(zwei_faktor, s, schritt, wert)
        else:  # je Konto zählen: eine neue Anmeldung gibt keine neuen Versuche
            konto = s.objekt("konto", str) + CODE
            warten = bremse.gesperrt(konto)
            if warten:
                raise HTTPException(429, "Zu viele falsche Codes, bitte später erneut versuchen", {"Retry-After": str(warten)})
            try:
                with bremse.versuch(konto):
                    r = await run_in_threadpool(zwei_faktor, s, schritt, wert)
            except AnmeldeFehler as e:
                if e.status == 401:
                    bremse.fehlversuch(konto)
                raise
            bremse.erfolg(konto)
        return {**zustand(s), **{k: v for k, v in r.items() if k in ("methode", "methoden")}}

    @app.post("/api/v1/sessions/current/2fa", tags=["Sitzung"], summary="Zweiter Schritt: Code bestätigen")
    async def zf_code(b: Code, request: Request, s: Belegt) -> dict:
        return await zweiter_schritt(request, s, "code", b.code)

    @app.post("/api/v1/sessions/current/2fa/method", tags=["Sitzung"], summary="Zweiter Schritt: Methode wählen")
    async def zf_methode(b: Methode, request: Request, s: Belegt) -> dict:
        return await zweiter_schritt(request, s, "methode", b.methode)

    @app.post("/api/v1/sessions/current/2fa/resend", tags=["Sitzung"], summary="Zweiter Schritt: Code erneut senden")
    async def zf_erneut(request: Request, s: Belegt) -> dict:
        return await zweiter_schritt(request, s, "erneut")

    @app.post("/api/v1/sessions/current/2fa/app", tags=["Sitzung"], summary="Zweiter Schritt: Bestätigung in der App anfordern")
    async def zf_app(request: Request, s: Belegt) -> dict:
        return await zweiter_schritt(request, s, "app")

    @app.get("/api/v1/sessions/current/2fa/app", tags=["Sitzung"], summary="Zweiter Schritt: Ist in der App bestätigt?")
    async def zf_app_status(request: Request, s: Belegt) -> dict:
        return await zweiter_schritt(request, s, "app_status")

    @app.post("/api/v1/sessions/current/redirect", tags=["Sitzung"],
              summary="Rückkehr von Microsoft: Code einlösen (nur aus dem Browser, in dem die Anmeldung begann)")
    async def rueckkehr(b: Rueckkehr, request: Request, s: Belegt) -> dict:
        try:
            await run_in_threadpool(weiterleitung, s, b.code, b.zustand)
        except AnmeldeFehler as e:
            log.info("Anmeldung %s: abgelehnt (%s)", s.connector, e.status)
            if s.status == microsoft.WARTET:  # der Code gilt nur einmal, ein zweiter Versuch beginnt von vorn
                await run_in_threadpool(speicher.beenden, bearer(request.scope["headers"]))
            raise
        log.info("Anmeldung %s: %s", s.connector, s.status)
        return zustand(s)

    # ------------------------------------------------------------------------------------------- Basisdienste
    def rufer(s: Belegt) -> Rufer:
        if s.status != "angemeldet":
            raise HTTPException(401, "Die Anmeldung ist noch nicht abgeschlossen (zweiter Schritt fehlt)")
        return Rufer(apis[s.connector][0], s)

    R = Annotated[Rufer, Depends(rufer)]
    Q = Annotated[str | None, Query(max_length=200, description="Suchtext")]
    Grenze = Annotated[int, Query(ge=1, le=basis.HOECHSTENS)]
    Kennung = Annotated[str | None, Query(max_length=200)]

    def liste(s: Sitzung, name: str, zeilen: list[dict], limit: int, **mehr: Any) -> dict:
        return {"connector": s.connector, "anzahl": len(zeilen), "gekuerzt": len(zeilen) > limit, **mehr,
                name: zeilen[:limit]}

    @app.get("/api/v1/services", tags=["Basisdienste"], summary="Basisdienste dieser Sitzung")
    async def dienste(s: Wartend) -> dict:
        return {"connector": s.connector, "dienste": basis.verzeichnis(s.connector, s.rechte, s.art)}

    @app.get("/api/v1/services/users", tags=["Basisdienste"], summary="Personen auflisten")
    async def personen(r: R, q: Q = None, limit: Grenze = 500,
                       art: Annotated[Literal["person", "schueler", "mitarbeitende"] | None, Query()] = None,
                       organisation: Annotated[Kennung, Query(description="nur LMVZ")] = None,
                       umfang: Annotated[Literal["liste", "alles"], Query(
                           description="liste = einfache Liste; alles = je Person sämtliche Daten (nur Escola, "
                                       f"höchstens {basis.ALLES_HOECHSTENS} je Aufruf)")] = "liste",
                       ab: Annotated[int, Query(ge=0, description="ab welcher Person der Liste")] = 0) -> dict:
        """Mit `umfang=alles` steht je Person unter `alles`, was das System liefert und die Sitzung lesen darf. Jede Person
        wird einzeln gelesen; für grosse Listen mit `ab` und `limit` in Teilen abrufen, bis `gekuerzt` falsch ist."""
        fn = basis.dienst(r.s.connector, "users.list")
        mehr = {"organisation": organisation} if r.s.connector == "lmvz" else {}
        if umfang == "alles" and r.s.connector not in basis.ALLES:
            raise HTTPException(501, "«umfang=alles» gibt es für diesen Connector nicht")
        zeilen = await fn(r, q, art, **mehr)
        if umfang == "alles":
            limit = min(limit, basis.ALLES_HOECHSTENS)
        teil = zeilen[ab:ab + limit]
        if umfang == "alles":
            teil = await basis.ALLES[r.s.connector](r, teil)
        return {"connector": r.s.connector, "anzahl": len(zeilen), "gekuerzt": len(zeilen) > ab + limit, "umfang": umfang,
                "personen": teil}

    @app.post("/api/v1/services/users", tags=["Basisdienste"], status_code=201, summary="Person anlegen")
    async def person_neu(p: basis.PersonNeu, r: R, response: Response,
                         probelauf: Annotated[bool, Query(description="nur prüfen, nichts anlegen")] = False) -> dict:
        fn = basis.dienst(r.s.connector, "users.create")
        if probelauf:
            response.status_code = 200
        else:
            basis._darf_schreiben(r)
        return {"connector": r.s.connector, **await fn(r, p, probelauf)}

    @app.get("/api/v1/services/groups", tags=["Basisdienste"], summary="Klassen und Gruppen auflisten")
    async def gruppen(r: R, q: Q = None, limit: Grenze = 500,
                      organisation: Annotated[Kennung, Query(description="nur LMVZ")] = None) -> dict:
        fn = basis.dienst(r.s.connector, "groups.list")
        mehr = {"organisation": organisation} if r.s.connector == "lmvz" else {}
        return liste(r.s, "gruppen", await fn(r, q, **mehr), limit)

    @app.get("/api/v1/services/groups/{gruppe}/members", tags=["Basisdienste"], summary="Mitglieder einer Gruppe")
    async def mitglieder(gruppe: str, r: R, limit: Grenze = 500) -> dict:
        return liste(r.s, "personen", await basis.dienst(r.s.connector, "groups.members")(r, gruppe), limit)

    PersonBezug = Annotated[Kennung, Query(description="wem das Dokument gehört: Person, Kontakt oder Dossier (CMI) oder "
                                                       "unterzeichnende Person (Deepsign), siehe /api/v1/services")]

    def bezug(r: Rufer, name: str, person: str | None) -> None:
        if "person" in basis.PFLICHT.get((r.s.connector, name), ()) and not person:
            raise HTTPException(400, f"Bitte «person» angeben: {basis.PERSON_HINWEIS[r.s.connector]}")

    @app.get("/api/v1/services/documents", tags=["Basisdienste"], summary="Dokumente auflisten")
    async def dokumente(r: R, person: PersonBezug = None, limit: Grenze = 500,
                        ordner: Annotated[Kennung, Query(description="Ordner-ID (Escola, ePost), Dossier (CMI), Bereich oder Seite (Confluence)")] = None) -> dict:
        fn = basis.dienst(r.s.connector, "documents.list")
        bezug(r, "documents.list", person)
        d = await fn(r, person, ordner)
        return liste(r.s, "dokumente", d.pop("dokumente"), limit, **d)

    @app.get("/api/v1/services/documents/{dokument}/content", tags=["Basisdienste"], summary="Dokument herunterladen",
             response_class=Response)
    async def dokument(dokument: str, r: R, person: PersonBezug = None) -> Response:
        fn = basis.dienst(r.s.connector, "documents.download")
        bezug(r, "documents.download", person)
        inhalt, art, name = await fn(r, dokument, person)
        # immer als Datei: ein HTML-Dokument soll nie als Seite dieses Dienstes laufen
        name = re.sub(r"^\s*inline", "attachment", name, flags=re.I) if name else 'attachment; filename="dokument"'
        return Response(inhalt, media_type=art, headers={"Content-Disposition": name})

    @app.post("/api/v1/services/documents", tags=["Basisdienste"], status_code=201, summary="Dokument hochladen")
    async def ablegen(r: R, response: Response, datei: Annotated[UploadFile, File()], person: PersonBezug = None,
                      ordner: Annotated[Kennung, Query(description="Ordner-ID, Pfad (CMI) oder Seite (Confluence)")] = None,
                      titel: Annotated[Kennung, Query()] = None,
                      probelauf: Annotated[bool, Query(description="nur prüfen, nichts ablegen")] = False) -> dict:
        fn = basis.dienst(r.s.connector, "documents.upload")
        bezug(r, "documents.upload", person)
        if probelauf:
            response.status_code = 200
        else:
            basis._darf_schreiben(r)
        name = re.split(r"[/\\]", datei.filename or "")[-1].strip() or "dokument"
        inhalt = await datei.read()
        if not inhalt:
            raise HTTPException(400, "Die Datei ist leer")
        d = basis.Datei(name=name, art=datei.content_type or "application/octet-stream", inhalt=inhalt)
        e = await fn(r, d, person, ordner, titel, probelauf)
        return {"connector": r.s.connector, "probelauf": probelauf, "abgelegt": not probelauf, "groesse": len(inhalt),
                **{**e, "id": None if probelauf else e.get("id")}}

    @app.get("/api/v1/services/devices", tags=["Basisdienste"], summary="Geräte auflisten")
    async def geraete(r: R, q: Q = None, limit: Grenze = 500) -> dict:
        return liste(r.s, "geraete", await basis.dienst(r.s.connector, "devices.list")(r, q), limit)

    @app.get("/api/v1/services/connections", tags=["Basisdienste"], summary="Verbindungen des öffentlichen Verkehrs")
    async def verbindungen(r: R, von: Q = None, nach: Q = None,
                           datum: Annotated[str | None, Query(pattern=r"^\d{4}-\d{2}-\d{2}$")] = None,
                           zeit: Annotated[str | None, Query(pattern=r"^\d{2}:\d{2}$")] = None) -> dict:
        fn = basis.dienst(r.s.connector, "connections.list")
        return liste(r.s, "verbindungen", await fn(r, von=von, nach=nach, datum=datum, zeit=zeit), 500)

    @app.get("/api/v1/services/holidays", tags=["Basisdienste"], summary="Schulferien und Feiertage eines Kantons")
    async def ferien(r: R, kanton: Annotated[str, Query(pattern=r"^[A-Za-z]{2}$")] = "ZH",
                     jahr: Annotated[int | None, Query(ge=2015, le=2100)] = None) -> dict:
        fn = basis.dienst(r.s.connector, "holidays.list")
        return liste(r.s, "termine", await fn(r, kanton=kanton, jahr=jahr), 500)

    @app.get("/api/v1/services/addresses", tags=["Basisdienste"], summary="Adressen und Orte in der Schweiz suchen")
    async def adressen(r: R, q: Q = None) -> dict:
        return liste(r.s, "adressen", await basis.dienst(r.s.connector, "addresses.list")(r, q=q), 500)

    @app.get("/api/v1/services/terms", tags=["Basisdienste"], summary="Begriffe des Bildungswesens nachschlagen")
    async def begriffe(r: R, q: Q = None) -> dict:
        return liste(r.s, "begriffe", await basis.dienst(r.s.connector, "terms.list")(r, q=q), 500)

    # ------------------------------------------------------------------------------------------- Oberfläche
    def seite(datei: Path, fest: bool) -> Any:
        """Eine Datei der gebauten Oberfläche; Dateien mit Prüfsumme im Namen (`assets/`) darf der Browser behalten."""
        async def liefern() -> Response:
            return Response(await asyncio.to_thread(datei.read_bytes), media_type=ARTEN[datei.suffix], headers={
                "Content-Security-Policy": SEITEN_CSP,
                "Cache-Control": "public, max-age=31536000, immutable" if fest else "no-cache"})
        return liefern

    if os.environ.get("DIENST_OBERFLAECHE", "1").strip() != "0":
        if (OBERFLAECHE / "index.html").is_file():
            for pfad in SEITEN:
                app.add_api_route(pfad, seite(OBERFLAECHE / "index.html", False), methods=["GET"], include_in_schema=False)
            for datei in OBERFLAECHE.rglob("*"):
                if datei.suffix in ARTEN and datei.name != "index.html":
                    app.add_api_route("/" + datei.relative_to(OBERFLAECHE).as_posix(), seite(datei, datei.parent != OBERFLAECHE),
                                      methods=["GET"], include_in_schema=False)
        else:
            log.warning("Oberfläche ist nicht gebaut (server/oberflaeche: npm ci, npm run build); die Schnittstelle läuft ohne sie")

    for name, (teil_app, _) in apis.items():
        app.mount(f"/{name}", teil_app)

    app.add_middleware(Kante, speicher=speicher, apis=apis)
    vertrag_einrichten(app, "dienst", VERSION, limit=_zahl("DIENST_LIMIT_PRO_MINUTE", 300))
    return app


def _gesperrt(pfad: str) -> bool:
    from .kante import GESPERRT
    return bool(GESPERRT.match(pfad)) or not pfad.startswith("/api/v1/")


assert set(RECHTE_TEXT) == set(RECHTE)
app = create_app()
