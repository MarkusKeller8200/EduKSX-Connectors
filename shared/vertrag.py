"""Gemeinsamer Vertrag aller APIs und des Connector-Servers (#247): Fehlerformat, ``request_id``, ``/up``, ``/health``.

Eine Stelle, damit sich alle APIs gleich verhalten, ohne dass jede ihre Fehlerbehandlung umbauen muss. ``einrichten``
legt eine schlanke ASGI-Schicht um die App:

- **request_id:** Jede Antwort trägt ``X-Request-Id``. Ein mitgeschickter Wert wird übernommen, wenn er unbedenklich ist
  (8–64 Zeichen aus Buchstaben, Ziffern, ``.``, ``_``, ``-``), sonst entsteht ein neuer. Der Wert steht im Protokoll
  (Logger ``connectors.anfrage``: Methode, Pfad ohne Abfrageteil, Status) – nie Schlüssel, Kopfzeilen oder Inhalte.
- **Fehlerformat:** JSON-Fehler (Status ab 400) kommen als ``application/problem+json`` (RFC 9457) mit ``type``,
  ``title``, ``status`` und ``request_id``. Alle bisherigen Felder bleiben erhalten, insbesondere ``detail``; bestehende
  Abnehmer lesen weiter wie bisher.
- **/up:** lebt der Prozess? Ohne Schlüssel, ohne Zugriff auf das Fremdsystem: ``{"status": "ok"}``.
- **/health:** Zustand der API ohne Zugangsdaten: ``{"status": "ok", "name": …, "version": …}``. Ebenfalls ohne
  Schlüssel; Einzelheiten (Schalter, Zähler) bleiben hinter dem Schlüssel unter ``/status``.

Nur Standardbibliothek; die App selbst kommt von FastAPI/Starlette (ASGI).
"""
from __future__ import annotations

import json
import logging
import re
import uuid
from http import HTTPStatus

KOPFZEILE = "X-Request-Id"
FEHLERTYP = "application/problem+json"
_ERLAUBT = re.compile(r"^[A-Za-z0-9._-]{8,64}$")
_SCOPE = "eduksx_request_id"
_GRENZE = 1_000_000  # grössere Fehlerantworten werden unverändert durchgereicht

log = logging.getLogger("connectors.anfrage")


def request_id(mitgeschickt: str | None) -> str:
    """Übernimmt einen unbedenklichen mitgeschickten Wert, sonst entsteht ein neuer."""
    if mitgeschickt and _ERLAUBT.match(mitgeschickt):
        return mitgeschickt
    return uuid.uuid4().hex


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


class Vertrag:
    """ASGI-Schicht: ``/up``, ``/health``, ``X-Request-Id`` und einheitliches Fehlerformat."""

    def __init__(self, app, name: str, version: str = "", health: bool = True):
        self.app = app
        self.name = name
        self.version = version
        self.health = health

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
        # Pfad innerhalb dieser App (eingebundene Apps sehen ihren Teil nach dem Einbindepfad)
        pfad = scope.get("path", "")
        wurzel = scope.get("root_path", "")
        lokal = pfad[len(wurzel):] if wurzel and pfad.startswith(wurzel) else pfad
        if scope.get("method") in ("GET", "HEAD") and (lokal == "/up" or (self.health and lokal == "/health")):
            inhalt = {"status": "ok"} if lokal == "/up" else {"status": "ok", "name": self.name, "version": self.version}
            await self._json(send, 200, inhalt, rid, "application/json", scope.get("method") == "HEAD")
            if aussen:
                log.info("%s %s %s %s", rid, scope.get("method"), pfad, 200)
            return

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
        finally:
            if aussen:
                log.info("%s %s %s %s", rid, scope.get("method"), pfad, zustand["status"])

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
    async def _json(send, status: int, inhalt: dict, rid: str, art: str, ohne_inhalt: bool = False) -> None:
        roh = json.dumps(inhalt, ensure_ascii=False).encode("utf-8")
        await send({"type": "http.response.start", "status": status, "headers": [
            (b"content-type", art.encode()), (b"content-length", str(len(roh)).encode()),
            (b"cache-control", b"no-store"), (KOPFZEILE.lower().encode(), rid.encode())]})
        await send({"type": "http.response.body", "body": b"" if ohne_inhalt else roh})


def einrichten(app, name: str, version: str = "", health: bool = True):
    """Legt den Vertrag um eine FastAPI-App. ``health=False`` für Apps mit eigenem ``/health`` (Connector-Server)."""
    app.add_middleware(Vertrag, name=name, version=version, health=health)
    return app
