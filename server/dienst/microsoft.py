"""Anmeldung mit dem Microsoft-Konto (#326): Authorization Code mit PKCE an Microsoft Entra ID.

Ablauf: ``beginnen`` gibt die Adresse bei Microsoft zurück, die Person meldet sich dort an, Microsoft leitet auf
``/anmeldung/microsoft`` zurück, und das Fenster, in dem die Anmeldung begann, löst den Code mit seinem Sitzungstoken ein
(``abschliessen``).

Der Code kommt im Fragment der Adresse (``response_mode=fragment``) und damit nie in ein Protokoll. Der Dienst löst ihn
bewusst nicht selbst beim Rücksprung ein: Sonst könnte jemand eine Anmeldung beginnen, einer anderen Person den Link
schicken und danach mit deren Konto arbeiten. So reicht nur derselbe Browser den Code weiter (``oberflaeche/src/microsoft.tsx``).

Einrichten: ``DIENST_MICROSOFT_CLIENT_ID``, ``DIENST_ADRESSE`` und je nach App-Registrierung ``DIENST_MICROSOFT_CLIENT_SECRET``.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import json
import logging
import os
import re
import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlencode, urlsplit

import httpx

from shared import ausgehend
from shared.sitzung import Sitzung

log = logging.getLogger("connectors.dienst")
RUECKWEG = "/anmeldung/microsoft"
WARTET = "weiterleitung_erforderlich"
LOGIN = "https://login.microsoftonline.com"
# «.default» = genau die delegierten Berechtigungen der App-Registrierung; offline_access für die Erneuerung
SCOPE = "https://graph.microsoft.com/.default openid offline_access"
GUID = re.compile(r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}")


class Abgelehnt(RuntimeError):
    def __init__(self, text: str, status: int = 401):
        super().__init__(text)
        self.status = status


@dataclass(frozen=True)
class Einrichtung:
    client_id: str
    client_secret: str = field(repr=False)
    mandant: str
    ruecksprung: str


def einrichtung() -> Einrichtung | None:
    """Angaben der App-Registrierung des Dienstes; ``None`` = dieser Anmeldeweg wird nicht angeboten."""
    def env(name: str) -> str:
        return os.environ.get(f"DIENST_{name}", "").strip()

    client_id, mandant = env("MICROSOFT_CLIENT_ID").lower(), env("MICROSOFT_MANDANT").lower() or "organizations"
    if not client_id:
        return None
    adresse = env("ADRESSE").rstrip("/")
    try:
        t = urlsplit(adresse)
        sicher = t.scheme == "https" or (t.scheme == "http" and t.hostname == "localhost")
        gueltig = sicher and bool(t.hostname) and not (t.path or t.query or t.fragment or t.username)
    except ValueError:
        gueltig = False
    if not gueltig or not GUID.fullmatch(client_id) or not (mandant == "organizations" or GUID.fullmatch(mandant)):
        log.warning("Anmeldung mit Microsoft-Konto ist nicht richtig eingerichtet (DIENST_ADRESSE, DIENST_MICROSOFT_…)")
        return None
    return Einrichtung(client_id, env("MICROSOFT_CLIENT_SECRET"), mandant, adresse + RUECKWEG)


def beginnen(s: Sitzung) -> dict[str, Any]:
    e = einrichtung()
    if e is None:
        raise Abgelehnt("Die Anmeldung mit Microsoft-Konto ist hier nicht eingerichtet", 400)
    pruefer, zustand, nonce = secrets.token_urlsafe(64), secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    s.setzen("microsoft", (e, pruefer, zustand, nonce))
    abdruck = base64.urlsafe_b64encode(hashlib.sha256(pruefer.encode()).digest()).rstrip(b"=").decode()
    return {"status": WARTET, "weiterleitung": f"{LOGIN}/{e.mandant}/oauth2/v2.0/authorize?" + urlencode({
        "client_id": e.client_id, "response_type": "code", "redirect_uri": e.ruecksprung, "response_mode": "fragment",
        "scope": SCOPE, "state": zustand, "nonce": nonce, "code_challenge": abdruck, "code_challenge_method": "S256",
        "prompt": "select_account"})}


def _angaben(id_token: Any, e: Einrichtung, nonce: str) -> str:
    """Mandant aus dem ID-Token. Es kommt über TLS direkt von Microsoft, darum genügt die Prüfung des Inhalts
    (OpenID Connect Core 3.1.3.7, Punkt 6)."""
    try:
        mitte = str(id_token).split(".")[1]
        d = json.loads(base64.urlsafe_b64decode(mitte + "=" * (-len(mitte) % 4)))
        tid = str(d["tid"]).lower()
        gut = (d["aud"] == e.client_id and secrets.compare_digest(str(d["nonce"]).encode(), nonce.encode())
               and GUID.fullmatch(tid) is not None and d["iss"] == f"{LOGIN}/{tid}/v2.0" and float(d["exp"]) > time.time() - 300)
    except (IndexError, KeyError, TypeError, ValueError, binascii.Error):
        gut = False
    if not gut:
        raise Abgelehnt("Die Antwort von Microsoft ist ungültig. Bitte neu anmelden")
    return tid


def abschliessen(s: Sitzung, code: str, zustand: str, frei: Callable[[str], bool],
                 transport: httpx.BaseTransport | None = None) -> None:
    """Löst den Code ein und richtet den Graph-Client der Sitzung ein. Jeder Beginn lässt sich nur einmal abschliessen."""
    offen = s.objekt("microsoft", lambda: None)
    s.setzen("microsoft", None)
    if s.status != WARTET or offen is None:
        raise Abgelehnt("Diese Sitzung wartet auf keine Anmeldung bei Microsoft", 409)
    e, pruefer, erwartet, nonce = offen
    if not secrets.compare_digest(zustand.encode(), erwartet.encode()):
        raise Abgelehnt("Diese Anmeldung gehört nicht zu dieser Sitzung. Bitte neu anmelden", 400)
    daten = {"grant_type": "authorization_code", "client_id": e.client_id, "code": code, "redirect_uri": e.ruecksprung,
             "code_verifier": pruefer, "scope": SCOPE}
    if e.client_secret:
        daten["client_secret"] = e.client_secret
    with httpx.Client(timeout=30, transport=ausgehend.transport(transport), follow_redirects=False) as c:
        r = c.post(f"{LOGIN}/{e.mandant}/oauth2/v2.0/token", data=daten, headers={"Accept": "application/json"})
    log.info("Microsoft: Code eingelöst → %s", r.status_code)
    try:
        d = r.json() if r.status_code == 200 else {}
    except ValueError:
        d = {}
    if r.status_code >= 500:
        raise Abgelehnt("Microsoft ist zurzeit nicht erreichbar", 502)
    if not isinstance(d, dict) or not isinstance(d.get("access_token"), str) or not d["access_token"]:
        raise Abgelehnt("Microsoft hat die Anmeldung nicht bestätigt. Bitte neu anmelden")
    tid = _angaben(d.get("id_token"), e, nonce)
    if not frei(tid):
        raise Abgelehnt("Diese Schule ist hier noch nicht freigegeben", 403)

    from entra_api import app as entra
    from shared.fremd_api import FremdClient

    s.werte_setzen(TENANT_ID=tid, CLIENT_ID=e.client_id, CLIENT_SECRET=e.client_secret, ANMELDEWEG="konto")
    v = entra.verbindung()
    v.anmeldung.erneuern = str(d.get("refresh_token") or "")
    client = FremdClient(v, entra.fa.log, transport or entra.fa.transport)
    client.token_setzen(d["access_token"], d.get("expires_in"))
    s.setzen("fremd", client)
    s.status = "angemeldet"
