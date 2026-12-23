"""Aufruf einer eingebundenen API aus dem Dienst heraus: ohne Netzwerk, mit der Sitzung der Person und deren Rechten."""
from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from typing import Any
from urllib.parse import quote, urlencode

from shared.sitzung import Sitzung, mit
from shared.vertrag import aktuelle_id

from .kante import Abgewiesen, darf


class Antwort(RuntimeError):
    """Fehlerantwort einer API; der Dienst gibt Status und Text unverändert weiter."""

    def __init__(self, status: int, inhalt: Any):
        super().__init__(str(status))
        self.status = status
        self.inhalt = inhalt


def teil(wert: Any) -> str:
    """Wert für einen Pfadabschnitt."""
    text = str(wert)
    if not text or text in (".", "..") or "/" in text or "\\" in text:
        raise Abgewiesen(400, "Ungültige Kennung")
    return quote(text, safe="@")


class Rufer:
    def __init__(self, app: Any, s: Sitzung):
        self.app = app
        self.s = s

    async def roh(self, methode: str, pfad: str, abfrage: Mapping[str, Any] | Iterable[tuple[str, Any]] | None = None,
                  inhalt: bytes = b"", art: str = "") -> tuple[int, dict[str, str], bytes]:
        """(Status, Kopfzeilen, Inhalt). ``pfad`` enthält Werte nur über ``teil``."""
        from urllib.parse import unquote

        paare = list(abfrage.items() if isinstance(abfrage, Mapping) else abfrage or [])
        text = urlencode([(k, str(v).lower() if isinstance(v, bool) else str(v)) for k, v in paare
                          if v not in (None, "")])
        darf(self.s, methode, unquote(pfad), text)
        kopf = [(b"accept", b"application/json, */*;q=0.5"), (b"content-length", str(len(inhalt)).encode())]
        if art:
            kopf.append((b"content-type", art.encode("latin-1", "replace")))
        scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": methode,
                 "scheme": "https", "path": unquote(pfad), "raw_path": pfad.encode("ascii"), "root_path": "",
                 "query_string": text.encode("ascii"), "headers": kopf, "client": ("dienst", 0),
                 "server": ("dienst", 443), "eduksx_request_id": aktuelle_id()}
        zustand: dict[str, Any] = {"status": 500, "kopf": {}, "teile": [], "gelesen": False}

        async def receive() -> dict:
            if zustand["gelesen"]:
                return {"type": "http.disconnect"}
            zustand["gelesen"] = True
            return {"type": "http.request", "body": inhalt, "more_body": False}

        async def send(n: dict) -> None:
            if n["type"] == "http.response.start":
                zustand["status"] = n["status"]
                zustand["kopf"] = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in n.get("headers", [])}
            elif n["type"] == "http.response.body":
                zustand["teile"].append(n.get("body", b""))

        with mit(self.s):
            await self.app(scope, receive, send)
        return zustand["status"], zustand["kopf"], b"".join(zustand["teile"])

    async def json(self, methode: str, pfad: str, abfrage: Any = None, body: Any = None,
                   inhalt: bytes = b"", art: str = "") -> Any:
        if body is not None:
            inhalt, art = json.dumps(body, ensure_ascii=False).encode(), "application/json"
        status, _kopf, daten = await self.roh(methode, pfad, abfrage, inhalt, art)
        try:
            d = json.loads(daten) if daten else None
        except ValueError:
            d = None
        if status >= 400:
            raise Antwort(status, d if isinstance(d, dict) else {"detail": "Die Schnittstelle meldet einen Fehler"})
        return d

    async def datei(self, pfad: str, abfrage: Any = None) -> tuple[bytes, str, str]:
        """(Inhalt, Medientyp, Content-Disposition)"""
        status, kopf, daten = await self.roh("GET", pfad, abfrage)
        if status >= 400:
            try:
                d = json.loads(daten)
            except ValueError:
                d = {"detail": "Die Datei liess sich nicht laden"}
            raise Antwort(status, d)
        return daten, kopf.get("content-type", "application/octet-stream"), kopf.get("content-disposition", "")
