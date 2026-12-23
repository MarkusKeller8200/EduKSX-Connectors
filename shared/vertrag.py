"""Gemeinsamer Vertrag aller APIs und des Connector-Servers (#247): Fehlerformat, ``request_id``, ``/up``, ``/health``.

Eine Stelle, damit sich alle APIs gleich verhalten, ohne dass jede ihre Fehlerbehandlung umbauen muss. ``einrichten``
legt eine schlanke ASGI-Schicht um die App:

- **request_id:** Jede Antwort trägt ``X-Request-Id``. Ein mitgeschickter Wert wird übernommen, wenn er unbedenklich ist
  (8–64 Zeichen aus Buchstaben, Ziffern, ``.``, ``_``, ``-``), sonst entsteht ein neuer. Der Wert steht im Protokoll
  (Logger ``connectors.anfrage``: Methode, Pfad-Muster der Route, Status) – nie Schlüssel, Kopfzeilen, Inhalte oder
  eingesetzte Werte wie Kennungen (#259). Texte von Fehlern stehen nur da, solange
  ``CONNECTORS_FEHLERTEXT_PROTOKOLL`` ein gültiges Ablaufdatum trägt (#291).
- **Fehlerformat:** JSON-Fehler (Status ab 400) kommen als ``application/problem+json`` (RFC 9457) mit ``type``,
  ``title``, ``status`` und ``request_id``. Alle bisherigen Felder bleiben erhalten, insbesondere ``detail``; bestehende
  Abnehmer lesen weiter wie bisher.
- **/up:** lebt der Prozess? Ohne Schlüssel, ohne Zugriff auf das Fremdsystem: ``{"status": "ok"}``.
- **/health:** Zustand der API ohne Zugangsdaten: ``{"status": "ok", "name": …, "version": …}``. Ebenfalls ohne
  Schlüssel; Einzelheiten (Schalter, Zähler) bleiben hinter dem Schlüssel unter ``/api/v1/status``.

- **Schlüssel (#248):** Neben ``X-API-Key`` gilt ``Authorization: Bearer <Schlüssel>``. Für den Wechsel sind zwei
  Schlüssel gleichzeitig gültig: ``<NAME>_API_KEY`` (aktuell) und ``<NAME>_API_KEY_VORHER`` (Vorgänger). Die Schicht
  übersetzt beides an der Kante in die Kopfzeile ``X-API-Key`` mit dem aktuellen Schlüssel; geprüft wird weiterhin in der
  API selbst (eine Stelle, Vergleich in konstanter Zeit). Die Nutzung des Vorgängers steht im Protokoll, nie der Wert.
- **Abruflimit (#248, #298):** je API für den gültigen Schlüssel, sonst je Absender, feste Minute,
  ``CONNECTORS_LIMIT_PRO_MINUTE`` (Vorgabe 120, ``0`` = aus, Ungültiges = Vorgabe). Darüber ``429`` mit
  ``Retry-After``. Es gilt am Connector-Server und für jede einzeln gestartete API; gezählt wird nur in der äussersten
  Schicht. Der Zähler lebt im Prozess; mehrere Prozesse zählen getrennt.

Nur Standardbibliothek; die App selbst kommt von FastAPI/Starlette (ASGI).
"""
from __future__ import annotations

import contextvars
import hmac
import ipaddress
import json
import logging
import os
import re
import sys
import time
import traceback
import uuid
from datetime import date, datetime, timedelta
from http import HTTPStatus

KOPFZEILE = "X-Request-Id"
FEHLERTYP = "application/problem+json"
_ERLAUBT = re.compile(r"^[A-Za-z0-9._-]{8,64}$")
_SCOPE = "eduksx_request_id"
_GRENZE = 1_000_000  # grössere Fehlerantworten werden unverändert durchgereicht

log = logging.getLogger("connectors.anfrage")
_AKTUELL: contextvars.ContextVar[str] = contextvars.ContextVar("eduksx_request_id", default="-")

# Allgemeine Meldungen für Fehler, deren Einzelheiten nicht nach aussen gehören (#264–#278): Antworten des
# Fremdsystems und unerwartete Fehler können interne Angaben oder Personendaten enthalten.
ALLGEMEIN = {
    400: "Die Anfrage ist ungültig.",
    401: "Die Anmeldung ist fehlgeschlagen.",
    404: "Der Eintrag wurde nicht gefunden.",
    409: "Das Fremdsystem hat die Anfrage nicht übernommen.",
    500: "Interner Fehler.",
    502: "Das Fremdsystem hat fehlerhaft geantwortet.",
    503: "Das Fremdsystem ist zurzeit nicht erreichbar.",
    504: "Das Fremdsystem hat nicht rechtzeitig geantwortet.",
}


def request_id(mitgeschickt: str | None) -> str:
    """Übernimmt einen unbedenklichen mitgeschickten Wert, sonst entsteht ein neuer."""
    if mitgeschickt and _ERLAUBT.match(mitgeschickt):
        return mitgeschickt
    return uuid.uuid4().hex


_MASKEN = (
    # Zugangsdaten zuerst: Abfrageteil einer Adresse, Anmeldekopf, JWT und andere lange Zeichenfolgen aus Buchstaben und Ziffern
    (re.compile(r"(?<=[\w/])\?[^\s'\"<>]*=[^\s'\"<>]*"), "?‹abfrage›"),
    (re.compile(r"\b(Bearer|Basic)\s+[\w.~+/=-]+", re.I), r"\1 ‹token›"),
    (re.compile(r"\beyJ[\w-]+(?:\.[\w-]*)*|\beks_[\w-]+"), "‹token›"),
    (re.compile(r"(?<![\w-])(?![0-9a-fA-F]{8}-)(?=[\w-]*\d)(?=[\w-]*[A-Za-z])[\w-]{24,}"), "‹token›"),
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "‹email›"),
    (re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b"), "‹guid›"),
    (re.compile(r"\b756[.\s]?\d{4}[.\s]?\d{4}[.\s]?\d{2}\b"), "‹ahv›"),
    (re.compile(r"\b\d{1,2}\.\d{1,2}\.\d{2,4}\b|\b\d{4}-\d{2}-\d{2}\b"), "‹datum›"),
    (re.compile(r"\d{4,}"), "‹zahl›"),
)
PROTOKOLL_LAENGE = 200


def maskiert(text: str) -> str:
    """Text für das Protokoll: Token, Abfrageteile von Adressen, E-Mail-Adressen, GUIDs, AHV-Nummern, Daten
    und längere Ziffernfolgen ersetzt, Leerraum zusammengezogen, auf ``PROTOKOLL_LAENGE`` Zeichen gekürzt. Namen erkennt die Maske nicht."""
    aus = " ".join(text.split())
    for muster, ersatz in _MASKEN:
        aus = muster.sub(ersatz, aus)
    return aus[:PROTOKOLL_LAENGE]


SCHALTER_FEHLERTEXT = "CONNECTORS_FEHLERTEXT_PROTOKOLL"
OHNE_ROUTE = "(keine Route)"


FEHLERTEXT_TAGE = 7  # so weit darf das Ablaufdatum höchstens in der Zukunft liegen (#291)


def _heute() -> date:
    """Heutiges Datum in der Zeitzone der Schule (wie die Testplattform DEV); ohne Zeitzonendaten das des Servers."""
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo("Europe/Zurich")).date()
    except Exception:  # keine tzdata im Image
        return date.today()


def fehlertext_bis(heute: date | None = None) -> date | None:
    """Ablaufdatum des Schalters für die Fehlersuche (#291) oder ``None``, wenn er nicht wirkt. Der Schalter trägt
    ein Datum ``JJJJ-MM-TT``; er gilt bis und mit diesem Tag und nur, wenn das Datum höchstens ``FEHLERTEXT_TAGE``
    Tage voraus liegt. ``1``, ``true``, ein abgelaufenes oder ein zu fernes Datum schalten nichts ein."""
    roh = os.environ.get(SCHALTER_FEHLERTEXT, "").strip()
    try:
        bis = date.fromisoformat(roh) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", roh) else None
    except ValueError:
        bis = None
    heute = heute or _heute()
    return bis if bis and heute <= bis <= heute + timedelta(days=FEHLERTEXT_TAGE) else None


def fehlertext_an() -> bool:
    """Nur dann steht der maskierte Text eines Fehlers im Protokoll (#259): Schalter mit gültigem Ablaufdatum."""
    return fehlertext_bis() is not None


def einzelheiten(text: object) -> str:
    """Anhang für eine Protokollzeile: leer, solange der Schalter aus ist, sonst ``": <maskierter Text>"``."""
    return ": " + maskiert(str(text)) if fehlertext_an() else ""


def aktuelle_id() -> str:
    """``request_id`` der laufenden Anfrage, ausserhalb einer Anfrage ein Strich."""
    return _AKTUELL.get()


def muster(scope) -> str:
    """Pfad-Muster der getroffenen Route samt Einbindepfad, z. B. ``/escola/api/v1/persons/{pid}``; nie der
    konkrete Pfad. Ohne Route (404, abgewiesen vor der Zuordnung) steht ``OHNE_ROUTE``."""
    route = scope.get("route")
    vorlage = getattr(route, "path", None)
    if not isinstance(vorlage, str):
        # /up und /health beantwortet die Schicht selbst (auch die einer eingebundenen API): feste Pfade ohne Werte
        pfad, wurzel = scope.get("path", ""), scope.get("root_path", "") or ""
        return pfad if pfad in (wurzel + "/up", wurzel + "/health") else OHNE_ROUTE
    # eingesetzte Werte im Einbindepfad gibt es nicht: er ist fest; die Vorlage der Route trägt die Platzhalter
    return (scope.get("root_path", "") or "") + vorlage


_FEST = re.compile(r"^(?:v\d+|[A-Za-z][A-Za-z_-]*)$")  # Versionsabschnitt oder reines Wort


def ohne_werte(pfad: str) -> str:
    """Konkreter Pfad eines Aufrufs an ein Fremdsystem als Muster: Nur Abschnitte aus Buchstaben, ``_`` und ``-``
    sowie Versionsabschnitte (``v1``) bleiben stehen; alles andere (Ziffern, GUID, ``.``, ``@``, ``%`` …) wird zu
    ``{id}``, der Abfrageteil fällt weg. Grenze: Ein Wert, der nur aus Buchstaben besteht (z. B. ein Name als
    Pfadabschnitt), bleibt stehen – solche Aufrufe mit dem Muster der Endpunkt-Tabelle protokollieren."""
    teile = pfad.split("?", 1)[0].split("/")
    return "/".join(t if not t or _FEST.match(t) else "{id}" for t in teile)


def allgemein(status: int, fehler: BaseException | str, wo: str = "") -> str:
    """Allgemeine Meldung für die Antwort. Ins Protokoll gehen ``request_id``, Status, Ort und Art der Ausnahme; der
    Text nur maskiert und gekürzt (``maskiert``) und nur, solange der Schalter
    ``CONNECTORS_FEHLERTEXT_PROTOKOLL`` ein gültiges Ablaufdatum trägt (#259, #291).
    Verwendung: ``raise HTTPException(409, allgemein(409, e))``. Ausserhalb einer Anfrage (eigener
    Hintergrund-Thread) steht statt der Nummer ein Strich."""
    art = type(fehler).__name__ if isinstance(fehler, BaseException) else "Meldung"
    log.warning("%s Fehler %s%s %s%s", _AKTUELL.get(), status, f" {wo}" if wo else "", art, einzelheiten(fehler))
    return ALLGEMEIN.get(status, ALLGEMEIN[500]) + " Einzelheiten stehen im Protokoll unter der request_id."


def status_fuer(fehler: BaseException) -> int:
    """HTTP-Status für eine Ausnahme, die keine API selbst behandelt hat: Störungen am Fremdsystem (nicht erreichbar,
    zu langsam, unlesbare oder unerwartete Antwort) sind 502 bis 504, alles andere ist ein Fehler im Connector (500).
    ``httpx`` wird nicht geladen: Stammt die Ausnahme von dort, ist es das schon."""
    httpx = sys.modules.get("httpx")
    if httpx is not None and isinstance(fehler, httpx.HTTPError):
        if isinstance(fehler, httpx.TimeoutException):
            return 504
        return 503 if isinstance(fehler, httpx.ConnectError) else 502
    return 502 if isinstance(fehler, json.JSONDecodeError) else 500


def problem(status: int, inhalt: object, rid: str) -> dict:
    """Fehlerinhalt im Format RFC 9457; bestehende Felder (``detail`` usw.) bleiben, fehlende kommen dazu."""
    aus = dict(inhalt) if isinstance(inhalt, dict) else {"detail": inhalt}
    try:
        titel = HTTPStatus(status).phrase
    except ValueError:
        titel = "Error"
    aus.setdefault("type", "about:blank")
    aus.setdefault("title", titel)
    aus.setdefault("status", status)
    aus["request_id"] = rid
    return aus


LIMIT_VORGABE = 120


def limit_aus_umgebung(umgebung=None) -> int:
    """Abrufe je Minute und Schlüssel; nur ``0`` schaltet aus. Leer, negativ oder keine Zahl = Vorgabe, damit ein
    Tippfehler das Limit nicht aufhebt (#298)."""
    umgebung = os.environ if umgebung is None else umgebung
    try:
        wert = int(str(umgebung.get("CONNECTORS_LIMIT_PRO_MINUTE", "")).strip())
    except ValueError:
        return LIMIT_VORGABE
    return wert if wert >= 0 else LIMIT_VORGABE


def absender(adresse: str | None) -> str:
    """Kennung des Absenders für die Zähler. Bei IPv6 zählt das /64-Netz: So viel erhält ein einzelner Anschluss, der
    sonst für jeden Aufruf eine neue Adresse nehmen könnte."""
    try:
        ip = ipaddress.ip_address((adresse or "").split("%", 1)[0])
    except ValueError:
        return adresse or "?"
    ip = getattr(ip, "ipv4_mapped", None) or ip
    return str(ip) if ip.version == 4 else str(ipaddress.ip_network((ip, 64), strict=False))


def _gleich(a: str, b: str) -> bool:
    return bool(a) and bool(b) and hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))


class Abruflimit:
    """Feste Minute je Kennung. Die Kennung ist ein Etikett (HMAC), der Schlüssel selbst wird nie gespeichert."""

    HOECHSTENS = 10_000  # Kennungen je Minute; begrenzt den Speicher

    def __init__(self, je_minute: int, uhr=time.time):
        self.je_minute = je_minute
        self.uhr = uhr
        self.fenster = 0
        self.zaehler: dict[str, int] = {}

    def pruefen(self, kennung: str) -> int:
        """0 = erlaubt; sonst Sekunden bis zum nächsten Fenster."""
        jetzt = self.uhr()
        fenster = int(jetzt // 60)
        if fenster != self.fenster:
            self.fenster, self.zaehler = fenster, {}
        if kennung not in self.zaehler and len(self.zaehler) >= self.HOECHSTENS:
            kennung = "uebrige"  # sehr viele verschiedene Kennungen in einer Minute teilen sich einen Zähler
        anzahl = self.zaehler.get(kennung, 0) + 1
        self.zaehler[kennung] = anzahl
        return 0 if anzahl <= self.je_minute else max(1, int(60 - jetzt % 60))


class Vertrag:
    """ASGI-Schicht: ``/up``, ``/health``, ``X-Request-Id`` und einheitliches Fehlerformat."""

    def __init__(self, app, name: str, version: str = "", health: bool = True, limit: int = 0, uhr=time.time):
        self.app = app
        self.name = name
        self.version = version
        self.health = health
        self.praefix = name.upper() + "_"
        self.limit = Abruflimit(limit, uhr) if limit > 0 else None

    def _schluessel(self, scope) -> None:
        """``Authorization: Bearer`` und den Vorgänger-Schlüssel in ``X-API-Key`` mit dem aktuellen Schlüssel übersetzen."""
        koepfe = scope.get("headers", [])
        kopf = {k.lower(): v for k, v in koepfe}
        erhalten = kopf.get(b"x-api-key", b"").decode("latin-1")
        if not erhalten:
            bearer = kopf.get(b"authorization", b"").decode("latin-1")
            erhalten = bearer[7:].strip() if bearer[:7].lower() == "bearer " else ""
            if not erhalten:
                return
        aktuell = os.environ.get(self.praefix + "API_KEY", "")
        if _gleich(os.environ.get(self.praefix + "API_KEY_VORHER", ""), erhalten) and aktuell:
            log.warning("%s Vorgänger-Schlüssel von %s verwendet", scope.get(_SCOPE, "-"), self.name)
            erhalten = aktuell
        scope["headers"] = [(k, v) for k, v in koepfe if k.lower() != b"x-api-key"] + [
            (b"x-api-key", erhalten.encode("latin-1", "replace"))]

    def _kennung(self, scope, pfad: str) -> str:
        """Kennung für das Abruflimit: API (am Connector-Server der erste Pfadteil) und «gültiger Schlüssel» bzw.
        Absender."""
        api = self.name if self.health else pfad.strip("/").split("/")[0]  # nur der Server führt /health selbst
        kopf = {k.lower(): v for k, v in scope.get("headers", [])}
        erhalten = kopf.get(b"x-api-key", b"").decode("latin-1")
        if not erhalten:
            bearer = kopf.get(b"authorization", b"").decode("latin-1")
            erhalten = bearer[7:].strip() if bearer[:7].lower() == "bearer " else ""
        # Der Schlüssel selbst wird nie zur Kennung (auch nicht als Prüfwert): gültig oder Absender
        praefix = re.sub(r"[^A-Z0-9]", "_", api.upper()) + "_"
        if erhalten and (_gleich(os.environ.get(praefix + "API_KEY", ""), erhalten)
                         or _gleich(os.environ.get(praefix + "API_KEY_VORHER", ""), erhalten)):
            return api + ":schluessel"
        return api + ":" + absender(str((scope.get("client") or ("?",))[0]))

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        rid = scope.get(_SCOPE)
        aussen = rid is None  # die äusserste Schicht (Server oder einzeln gestartete API) vergibt und protokolliert
        if aussen:
            kopf = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope.get("headers", [])}
            rid = request_id(kopf.get(KOPFZEILE.lower()))
            scope[_SCOPE] = rid
        _AKTUELL.set(rid)  # für allgemein(): gilt für diese Anfrage, auch in den Arbeits-Threads der Endpunkte
        # Pfad innerhalb dieser App (eingebundene Apps sehen ihren Teil nach dem Einbindepfad)
        pfad = scope.get("path", "")
        wurzel = scope.get("root_path", "")
        lokal = pfad[len(wurzel):] if wurzel and pfad.startswith(wurzel) else pfad
        if scope.get("method") in ("GET", "HEAD") and (lokal == "/up" or (self.health and lokal == "/health")):
            inhalt = {"status": "ok"} if lokal == "/up" else {"status": "ok", "name": self.name, "version": self.version}
            await self._json(send, 200, inhalt, rid, "application/json", scope.get("method") == "HEAD")
            if aussen:
                log.info("%s %s %s %s", rid, scope.get("method"), wurzel + lokal, 200)  # fester Pfad
            return

        if self.limit is not None and aussen:  # eingebundene APIs zählt der Server
            warten = self.limit.pruefen(self._kennung(scope, pfad))
            if warten:
                inhalt = problem(429, {"detail": "Zu viele Anfragen; bitte später erneut versuchen."}, rid)
                await self._json(send, 429, inhalt, rid, FEHLERTYP, kopf_dazu=[(b"retry-after", str(warten).encode())])
                if aussen:
                    log.info("%s %s %s %s", rid, scope.get("method"), muster(scope), 429)
                return
        self._schluessel(scope)

        zustand: dict = {"start": None, "teile": [], "status": 0, "fehler_json": False}

        async def senden(nachricht):
            if nachricht["type"] == "http.response.start":
                zustand["status"] = status = nachricht["status"]
                koepfe = [(k, v) for k, v in nachricht.get("headers", []) if k.lower() != KOPFZEILE.lower().encode()]
                koepfe.append((KOPFZEILE.lower().encode(), rid.encode()))
                nachricht = {**nachricht, "headers": koepfe}
                art = next((v.decode("latin-1").lower() for k, v in koepfe if k.lower() == b"content-type"), "")
                if status >= 400 and art.split(";")[0].strip() == "application/json":
                    zustand["fehler_json"] = True
                    zustand["start"] = nachricht  # zurückhalten, bis der Inhalt bekannt ist
                    return
                await send(nachricht)
                return
            if nachricht["type"] == "http.response.body" and zustand["fehler_json"]:
                zustand["teile"].append(nachricht.get("body", b""))
                if nachricht.get("more_body"):
                    return
                await self._fehler_senden(send, zustand, rid)
                return
            await send(nachricht)

        try:
            await self.app(scope, receive, senden)
        except Exception as e:
            # Auch eine eingebundene API antwortet hier selbst: Starlette legt um jede App eine eigene Schicht, die sonst
            # «Internal Server Error» als Text sendet, bevor die äusserste Schicht den Fehler sieht.
            # Unerwarteter Fehler (#259): Stellen im Code ja, Text der Ausnahme nur mit Schalter. Ohne diesen Zweig
            # schriebe uvicorn die Ausnahme samt Text (bei httpx mit Adresse) ins Protokoll.
            stellen = "".join(traceback.format_tb(e.__traceback__)[-6:]).rstrip()
            status = status_fuer(e)
            log.error("%s Fehler %s %s %s%s\n%s", rid, status, muster(scope), type(e).__name__, einzelheiten(e), stellen)
            if not zustand["status"]:
                zustand["status"] = status
                await self._json(send, status, problem(status, {"detail": ALLGEMEIN[status]}, rid), rid, FEHLERTYP)
        finally:
            if aussen:
                log.info("%s %s %s %s", rid, scope.get("method"), muster(scope), zustand["status"])

    async def _fehler_senden(self, send, zustand: dict, rid: str) -> None:
        roh = b"".join(zustand["teile"])
        start = zustand["start"]
        neu = None
        if len(roh) <= _GRENZE:
            try:
                inhalt = json.loads(roh.decode("utf-8")) if roh else {}
                if not (isinstance(inhalt, dict) and inhalt.get("request_id")):  # innere Schicht hat schon umgeformt
                    neu = json.dumps(problem(zustand["status"], inhalt, rid), ensure_ascii=False).encode("utf-8")
            except (ValueError, UnicodeDecodeError):
                neu = None
        if neu is None:
            await send(start)
            await send({"type": "http.response.body", "body": roh})
            return
        koepfe = [(k, v) for k, v in start["headers"] if k.lower() not in (b"content-type", b"content-length")]
        koepfe += [(b"content-type", FEHLERTYP.encode()), (b"content-length", str(len(neu)).encode())]
        await send({**start, "headers": koepfe})
        await send({"type": "http.response.body", "body": neu})

    @staticmethod
    async def _json(send, status: int, inhalt: dict, rid: str, art: str, ohne_inhalt: bool = False,
                    kopf_dazu: list | None = None) -> None:
        roh = json.dumps(inhalt, ensure_ascii=False).encode("utf-8")
        await send({"type": "http.response.start", "status": status, "headers": [
            (b"content-type", art.encode()), (b"content-length", str(len(roh)).encode()),
            (b"cache-control", b"no-store"), (KOPFZEILE.lower().encode(), rid.encode()), *(kopf_dazu or [])]})
        await send({"type": "http.response.body", "body": b"" if ohne_inhalt else roh})


def einrichten(app, name: str, version: str = "", health: bool = True, limit: int | None = None):
    """Legt den Vertrag um eine FastAPI-App. ``health=False`` für Apps mit eigenem ``/health`` (Connector-Server);
    ``limit`` = Abrufe je Minute, ohne Angabe aus ``CONNECTORS_LIMIT_PRO_MINUTE``."""
    if limit is None:
        limit = limit_aus_umgebung()
    app.add_middleware(Vertrag, name=name, version=version, health=health, limit=limit)
    bis = fehlertext_bis()
    if bis:
        log.warning("%s: %s gilt bis und mit %s – Fehlertexte der Fremdsysteme stehen so lange maskiert im Protokoll",
                    name, SCHALTER_FEHLERTEXT, bis.isoformat())
    elif os.environ.get(SCHALTER_FEHLERTEXT, "").strip():
        log.warning("%s: %s wirkt nicht – erwartet wird ein Ablaufdatum JJJJ-MM-TT, höchstens %s Tage voraus",
                    name, SCHALTER_FEHLERTEXT, FEHLERTEXT_TAGE)
    return app
