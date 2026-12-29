"""Kante des öffentlichen Dienstes: prüft Sitzung und Rechte, bevor eine Anfrage eine der APIs erreicht.

Jede API liegt unter ``/<connector>/api/v1/…`` und ist nur mit dem Sitzungstoken dieses Connectors im Modus «erweitert»
erreichbar. Alles andere unter ``/<connector>/`` (Dokumentation, Testseiten, eigene Anmeldung der API) gibt es hier nicht.
"""
from __future__ import annotations

import json
import re
from collections.abc import Awaitable, Callable, Iterable
from typing import Any
from urllib.parse import parse_qs

from shared.sitzung import Sitzung, mit

from .anmeldung import CONNECTORS
from .speicher import Speicher

KOERPER_GRENZE = 50 * 1024 * 1024
FORMULAR_GRENZE = 256 * 1024
JSON_GRENZE = 2 * 1024 * 1024  # Connectors ohne Dokumente
ORIGINAL = "/api/v1/original"
ABLAGE = "/api/v1/services/documents"
# Anmeldung und Webhooks der einzelnen APIs: hier übernimmt der Dienst bzw. es gibt keinen eigenen Server.
# Klassenlisten (Escola, #386) gibt es nur am internen Server mit eigenem Schlüssel
GESPERRT = re.compile(r"^/api/v1/(?:auth|webhook|events|import-lists)(?:/|$)")
_DATEIEN = {"documents", "document", "content", "thumbnail", "report-cards", "file", "files", "attachments"}
_ENTFERNT = {b"authorization", b"x-api-key", b"x-escola-session", b"cookie", b"origin"}
KOPFZEILEN = [
    (b"cache-control", b"no-store"), (b"x-content-type-options", b"nosniff"), (b"referrer-policy", b"no-referrer"),
    (b"x-frame-options", b"DENY"), (b"content-security-policy", b"default-src 'none'; frame-ancestors 'none'; sandbox"),
]


class Abgewiesen(RuntimeError):
    def __init__(self, status: int, text: str):
        super().__init__(text)
        self.status = status


def bearer(kopf: Iterable[tuple[bytes, bytes]]) -> str:
    for k, v in kopf:
        if k.lower() == b"authorization":
            text = v.decode("latin-1")
            return text[7:].strip() if text[:7].lower() == "bearer " else ""
    return ""


def darf(s: Sitzung, methode: str, pfad: str, abfrage: str = "") -> None:
    """Rechte, die für alle Connectors gleich gelten; die feineren Schalter prüft jede API selbst."""
    if s.status != "angemeldet":
        raise Abgewiesen(401, "Die Anmeldung ist noch nicht abgeschlossen (zweiter Schritt fehlt)")
    if GESPERRT.match(pfad):
        raise Abgewiesen(404, "Diesen Endpunkt gibt es im öffentlichen Dienst nicht")
    probelauf = parse_qs(abfrage).get("probelauf", [""]) == ["true"]
    if methode == "DELETE" and "loeschen" not in s.rechte and not probelauf:
        raise Abgewiesen(403, "Diese Sitzung darf nicht löschen (Recht «loeschen» bei der Anmeldung wählen)")
    if pfad.startswith(ORIGINAL):
        return  # Rechte je Aufruf stehen in der Schnittstellenliste und gelten dort (shared/katalog.py)
    if "dokumente" in CONNECTORS[s.connector].rechte and "dokumente" not in s.rechte \
            and _DATEIEN & set(pfad.split("/")):
        raise Abgewiesen(403, "Diese Sitzung darf keine Dokumente lesen oder ablegen "
                              "(Recht «dokumente» bei der Anmeldung wählen)")


class _ZuGross(RuntimeError):
    pass


class Kante:
    """ASGI-Schicht innerhalb des gemeinsamen Vertrags (``shared/vertrag.py``)."""

    def __init__(self, app: Any, speicher: Speicher, apis: Iterable[str]):
        self.app = app
        self.speicher = speicher
        self.apis = frozenset(apis)

    async def __call__(self, scope: dict, receive: Callable, send: Callable) -> None:
        if scope["type"] != "http":
            if scope["type"] == "lifespan":
                await self.app(scope, receive, send)
            return
        pfad: str = scope["path"]
        name, _, rest = pfad.lstrip("/").partition("/")
        ist_api = name in self.apis
        gesendet = False

        async def senden(n: dict) -> None:
            nonlocal gesendet
            if n["type"] == "http.response.start":
                gesendet = True
                kopf = [(k, v) for k, v in n.get("headers", []) if k.lower() != b"set-cookie"]
                da = {k.lower() for k, _ in kopf}
                if ist_api:  # Inhalte der Fremdsysteme nie als Seite dieses Dienstes ausführen
                    fest = {k for k, _ in KOPFZEILEN}
                    kopf, da = [(k, v) for k, v in kopf if k.lower() not in fest], set()
                n = {**n, "headers": kopf + [(k, v) for k, v in KOPFZEILEN if k not in da]}
            await send(n)

        ablage = not ist_api and pfad == ABLAGE and scope["method"] == "POST"
        grenze = FORMULAR_GRENZE
        if ist_api:
            grenze = KOERPER_GRENZE if "dokumente" in CONNECTORS[name].rechte else JSON_GRENZE
        menge = 0

        async def lesen() -> dict:
            nonlocal menge
            n = await receive()
            if n["type"] == "http.request":
                menge += len(n.get("body", b""))
                if menge > grenze:
                    raise _ZuGross
            return n

        s: Sitzung | None = None
        try:
            if ablage:  # Dateien erst entgegennehmen, wenn die Sitzung feststeht; sonst füllen Unbekannte den Speicher
                wer = self.speicher.holen(bearer(scope["headers"]))
                if wer is None or wer.status != "angemeldet":
                    raise Abgewiesen(401, "Sitzungstoken fehlt oder ist abgelaufen (POST /api/v1/sessions)")
                if "dokumente" in CONNECTORS[wer.connector].rechte:
                    grenze = KOERPER_GRENZE
            laenge = next((v for k, v in scope["headers"] if k.lower() == b"content-length"), b"0")
            if not laenge.isdigit() or int(laenge) > grenze:
                raise _ZuGross
            if not ist_api:
                await self.app(scope, lesen, senden)
                return
            s = self._pruefen(scope, name, "/" + rest)
            innen = {**scope, "headers": [(k, v) for k, v in scope["headers"] if k.lower() not in _ENTFERNT]}
            with mit(s):
                await self.app(innen, lesen, senden)
                if "route" in innen:  # Pfad-Muster für das Protokoll des Vertrags
                    scope.update({k: innen[k] for k in ("route", "root_path") if k in innen})
        except _ZuGross:
            if not gesendet:
                await self._fehler(senden, 413, f"Die Anfrage ist zu gross (höchstens {grenze // 1024} KB)")
        except Abgewiesen as e:
            await self._fehler(senden, e.status, str(e))
        finally:
            if s is not None:
                self.speicher.verlassen(s)

    def _pruefen(self, scope: dict, name: str, pfad: str) -> Sitzung:
        if not pfad.startswith("/api/v1/"):
            raise Abgewiesen(404, "Not Found")
        s = self.speicher.holen(bearer(scope["headers"]))
        if s is None:
            raise Abgewiesen(401, "Sitzungstoken fehlt oder ist abgelaufen (POST /api/v1/sessions)")
        if s.connector != name:
            raise Abgewiesen(403, f"Dieses Sitzungstoken gehört zu «{s.connector}»")
        if s.modus != "erweitert":
            raise Abgewiesen(403, "Alle Endpunkte gibt es nur im Modus «erweitert» "
                                  "(PATCH /api/v1/sessions/current); im Modus «normal» gelten die Basisdienste")
        darf(s, scope["method"], pfad, scope.get("query_string", b"").decode("latin-1"))
        if not self.speicher.betreten(s):
            raise Abgewiesen(429, "Zu viele gleichzeitige Anfragen in dieser Sitzung")
        return s

    @staticmethod
    async def _fehler(send: Callable[[dict], Awaitable[None]], status: int, text: str) -> None:
        kopf = [(b"content-type", b"application/json")]
        if status == 401:
            kopf.append((b"www-authenticate", b"Bearer"))
        if status == 429:
            kopf.append((b"retry-after", b"2"))
        await send({"type": "http.response.start", "status": status, "headers": kopf})
        await send({"type": "http.response.body", "body": json.dumps({"detail": text}, ensure_ascii=False).encode()})
