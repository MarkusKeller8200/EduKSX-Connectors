"""Client für die REST-API von Deepsign (DeepCloud AG) – digitale Unterschriften.

Grundlage: öffentliche Doku https://apidocs.deepcloud.swiss/deepsign-api-docs/ (abgerufen 2026-12-04/05, Schemas erneut 2026-12-29):

- Basis `https://api.sign.deepbox.swiss/api/v1`, Bearer-Token aus dem DeepCloud-Keycloak
  (`POST https://deepcloud.swiss/auth/realms/sso/protocol/openid-connect/token`, `grant_type=password` mit
  Service-User sowie Partner-`client_id`/`client_secret`)
- `POST /documents/file` (multipart: `data` JSON, `file` PDF ≤ 40 MB) → Entwurf (`documentStatus` draft)
- `POST /documents/{id}/signees` (`signeeType`, `email`, `signOrder`, `language`, `fileSignatureFields` {fileId:
  {autographPositions: [{pageNumber, x, y, width, height}]}}) → `signeeId`, `signStatus` on-hold
- `PUT /documents/{id}/start` → 204; `PUT /documents/{id}/withdraw` → 204 (nur gestartete);
  `DELETE /documents/{id}` → 204 (löscht Entwurf, unterschrieben, zurückgezogen und abgelehnt, sofern
  `documentPolicy.canDelete`; ein laufendes Dokument wird dabei nur zurückgezogen)
- `GET /documents/{id}` → `documentStatus` (draft, in-progress, signed, withdrawn, rejected), `signeeGroups[].signees`
  (veraltet `signees`), `documentPolicy`, `files[].fileUrl` bzw. veraltet `documentUrl` (ohne Anmeldung abrufbar, etwa 1 Minute gültig, danach 403)
- `POST /documents/{id}/signees/{signeeId}/resend-invitation` → 204
- `GET /overview` (`offset`, `limit`, `order`, `filterDocumentStatus`, `filterSignStatus`)
- Webhook: `callbackUrl`, `callbackSecret`, `callbackEventTypes` (signee-completed, document-completed) im `data`
  beim Hochladen; Deepsign sendet POST mit Kopfzeile `X-DeepSign-Signature-256` (HMAC-SHA256 über den Rohtext),
  ohne Wiederholung.

Schutz der Personendaten: Der Client protokolliert nur Methode, Pfad (mit Dokument-/Signee-ID) und Statuscode –
nie Inhalte, E-Mail-Adressen, Zugangsdaten oder die `documentUrl`. Zugangsdaten und Token leben nur im Speicher.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
import time
from dataclasses import dataclass, field
from typing import Any

import httpx

import sys as _sys
from pathlib import Path as _Path

if str(_Path(__file__).resolve().parents[3]) not in _sys.path:
    _sys.path.append(str(_Path(__file__).resolve().parents[3]))
from shared import ausgehend  # noqa: E402
from shared.vertrag import aktuelle_id, ohne_werte  # noqa: E402

log = logging.getLogger("deepsign_api")
# httpx/httpcore protokollieren sonst jede URL – auch die documentUrl mit ihrem Zugriffsschlüssel → nur Warnungen
for _name in ("httpx", "httpcore"):
    logging.getLogger(_name).setLevel(logging.WARNING)

BASIS_URL = "https://api.sign.deepbox.swiss/api/v1"
TOKEN_URL = "https://deepcloud.swiss/auth/realms/sso/protocol/openid-connect/token"
MAX_BYTES = 40 * 1024 * 1024
EREIGNISSE = ("signee-completed", "document-completed")


class AnmeldungFehlt(RuntimeError):
    """Deepsign bzw. Keycloak lehnt die Anmeldung ab oder sie ist nicht eingerichtet."""


class NichtGefunden(RuntimeError):
    """Deepsign meldet 404."""


class ZuVieleAnfragen(RuntimeError):
    """Deepsign meldet 429 (Polling-Grenze)."""


class DeepsignFehler(RuntimeError):
    """Deepsign lehnt eine Anfrage ab (400/409/5xx) – Text aus `message`/`detail`, ohne Personendaten der Eingabe."""

    def __init__(self, status: int, text: str):
        super().__init__(text)
        self.status = status


@dataclass
class DeepsignConfig:
    base_url: str = BASIS_URL
    token_url: str = TOKEN_URL
    client_id: str = ""
    client_secret: str = ""
    benutzer: str = ""       # Service-User der Schule
    passwort: str = ""
    timeout: float = 60.0

    @property
    def vollstaendig(self) -> bool:
        return bool(self.base_url and self.token_url and self.client_id and self.client_secret and self.benutzer
                    and self.passwort)


@dataclass
class Zaehler:
    lesen: int = 0
    schreiben: int = 0
    pfade: list[str] = field(default_factory=list)


class DeepsignClient:
    def __init__(self, cfg: DeepsignConfig, transport: httpx.BaseTransport | None = None):
        self.cfg = cfg
        self.zaehler = Zaehler()
        self._token = ""
        self._token_bis = 0.0
        ziel = ausgehend.transport(transport)  # prüft auch die documentUrl aus der Antwort (#298)
        self._http = httpx.Client(base_url=cfg.base_url.rstrip("/") + "/", timeout=cfg.timeout, transport=ziel,
                                  headers={"Accept": "application/json", "User-Agent": "eduksx-deepsign-api"},
                                  event_hooks={"request": [self._zaehlen]})
        # eigener Client ohne Basis-URL und ohne Anmeldung (Token-Abruf, documentUrl)
        self._frei = httpx.Client(timeout=cfg.timeout, transport=ziel, follow_redirects=False)

    # ------------------------------------------------------------ Grundlagen

    @property
    def konfiguriert(self) -> bool:
        return self.cfg.vollstaendig

    def _zaehlen(self, req: httpx.Request) -> None:
        if req.method == "GET":
            self.zaehler.lesen += 1
        else:
            self.zaehler.schreiben += 1
            self.zaehler.pfade.append(f"{req.method} {req.url.path}")

    def _zugriffstoken(self) -> str:
        if self._token and time.time() < self._token_bis:
            return self._token
        if not self.konfiguriert:
            raise AnmeldungFehlt("Deepsign ist nicht eingerichtet (Client und Service-User in .env setzen)")
        r = self._frei.post(self.cfg.token_url, data={
            "grant_type": "password", "client_id": self.cfg.client_id, "client_secret": self.cfg.client_secret,
            "username": self.cfg.benutzer, "password": self.cfg.passwort})
        log.info("%s Anmeldung DeepCloud → %s", aktuelle_id(), r.status_code)
        if r.status_code != 200:
            raise AnmeldungFehlt(f"Anmeldung bei DeepCloud fehlgeschlagen ({r.status_code})")
        d = ausgehend.objekt(r.json())
        if not d.get("access_token"):
            raise AnmeldungFehlt("DeepCloud hat kein Zugriffstoken geliefert")
        self._token = d["access_token"]
        self._token_bis = time.time() + int(d.get("expires_in") or 300) - 30
        return self._token

    def abmelden(self) -> None:
        self._token, self._token_bis = "", 0.0

    def anmeldung_pruefen(self) -> None:
        self._zugriffstoken()

    def close(self) -> None:
        self.abmelden()
        self._http.close()
        self._frei.close()

    def _senden(self, methode: str, pfad: str, erneut: bool = True, **kw) -> httpx.Response:
        kw.setdefault("headers", {})["Authorization"] = f"Bearer {self._zugriffstoken()}"
        r = self._http.request(methode, pfad.lstrip("/"), **kw)
        log.info("%s %s /%s → %s", aktuelle_id(), methode, ohne_werte(pfad.lstrip("/")), r.status_code)
        if r.status_code == 401 and erneut:  # Token abgelaufen → einmal neu anmelden
            self.abmelden()
            return self._senden(methode, pfad, erneut=False, **kw)
        if r.status_code == 401:
            self.abmelden()
            raise AnmeldungFehlt("Deepsign lehnt den Zugang ab (401)")
        # 403 heisst laut Doku «für dieses Dokument nicht erlaubt» (documentPolicy/policy), nicht «falsch angemeldet»
        if r.status_code == 404:
            raise NichtGefunden(pfad)
        if r.status_code == 429:
            raise ZuVieleAnfragen("Deepsign: zu viele Anfragen (Polling höchstens alle 15 Minuten)")
        if r.status_code >= 400:
            raise DeepsignFehler(r.status_code, _fehlertext(r))
        return r

    # ------------------------------------------------------------ Lesen

    def dokument(self, dokument_id: str) -> dict:
        return ausgehend.objekt(self._senden("GET", f"documents/{dokument_id}").json())

    def uebersicht(self, **params: Any) -> dict:
        r = self._senden("GET", "overview", params={k: v for k, v in params.items() if v is not None})
        return ausgehend.objekt(r.json())

    def pdf(self, details: dict) -> bytes:
        """PDF über die kurzlebige `files[0].fileUrl` (früher `documentUrl`) aus frisch gelesenen Details (`dokument`). Die URL wird nur hier
        verwendet, nie zurückgegeben, gespeichert oder protokolliert."""
        dateien = [d for d in details.get("files") or [] if isinstance(d, dict)]
        url = (dateien[0].get("fileUrl") if dateien else None) or details.get("documentUrl")
        if not url:
            raise DeepsignFehler(502, "Deepsign liefert keine Adresse für das PDF")
        r = self._frei.get(url)  # ohne Authorization (laut Doku)
        log.info("%s GET documentUrl → %s", aktuelle_id(), r.status_code)
        if r.status_code == 403:
            raise DeepsignFehler(409, "PDF-Link von Deepsign abgelaufen – erneut abrufen")
        if r.status_code != 200:
            raise DeepsignFehler(502, f"PDF bei Deepsign nicht abrufbar ({r.status_code})")
        return r.content

    # ------------------------------------------------------------ Schreiben

    def hochladen(self, dateiname: str, inhalt: bytes, daten: dict) -> dict:
        files = {"data": (None, json.dumps(daten), "application/json"),
                 "file": (dateiname, inhalt, "application/pdf")}
        return self._senden("POST", "documents/file", files=files).json()

    def unterzeichnende_hinzufuegen(self, dokument_id: str, signee: dict) -> dict:
        return self._senden("POST", f"documents/{dokument_id}/signees", json=signee).json()

    def beobachtende_hinzufuegen(self, dokument_id: str, email: str) -> None:
        self._senden("POST", f"documents/{dokument_id}/observers", json={"email": email, "isAdmin": False, "language": "de"})

    def starten(self, dokument_id: str) -> None:
        self._senden("PUT", f"documents/{dokument_id}/start")

    def zurueckziehen(self, dokument_id: str) -> None:
        self._senden("PUT", f"documents/{dokument_id}/withdraw")

    def loeschen(self, dokument_id: str) -> None:
        self._senden("DELETE", f"documents/{dokument_id}")

    def erinnern(self, dokument_id: str, signee_id: str) -> None:
        self._senden("POST", f"documents/{dokument_id}/signees/{signee_id}/resend-invitation")


# ---------------------------------------------------------------- Webhook

def signatur_berechnen(geheimnis: str, rohtext: bytes) -> str:
    return hmac.new(geheimnis.encode("utf-8"), rohtext, hashlib.sha256).hexdigest()


def signatur_gueltig(geheimnis: str, rohtext: bytes, kopfzeile: str | None) -> bool:
    """`X-DeepSign-Signature-256` prüfen: HMAC-SHA256 über den Rohtext, als Hex ohne Präfix (Doku «Webhook
    Callbacks»). Ein Präfix «sha256=» wird toleriert."""
    if not geheimnis or not kopfzeile:
        return False
    wert = kopfzeile.strip()
    if wert.lower().startswith("sha256="):
        wert = wert[7:]
    return hmac.compare_digest(signatur_berechnen(geheimnis, rohtext), wert.lower())


def _fehlertext(r: httpx.Response) -> str:
    try:
        d = r.json()
    except ValueError:
        return f"Deepsign meldet {r.status_code}"
    if isinstance(d, dict):
        return str(d.get("message") or d.get("detail") or d.get("title") or d.get("error_description")
                   or d.get("error") or f"Deepsign meldet {r.status_code}")[:300]
    return f"Deepsign meldet {r.status_code}"
