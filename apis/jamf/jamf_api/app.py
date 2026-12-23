"""Jamf-API: iPads und Macs aus Jamf Pro für Intranet und weitere EduKSX-Module.

Übernommen aus dem Intranet-Plugin «Jamf Pro» 1.0 (sek-intranet, plugins/Jamf): Version, Mobilgeräte, Computer,
Gerät zuweisen, MDM-Befehl. Anmeldung OAuth 2 Client Credentials (API-Rollen und -Clients), Token nur im Speicher.

Lesen ist immer erlaubt. Schreiben nur mit JAMF_SCHREIBEN=1 und API-Key, mit ``?probelauf=true``. MDM-Befehle nur
aus der Liste JAMF_MDM_ERLAUBT (Vorgabe DEVICE_INFORMATION = Inventar aktualisieren) – nie Löschen/Sperren.
Protokolle ohne Personendaten. Regeln: docs/konventionen.md.

Start:  uvicorn jamf_api.app:app --port 8086
"""
from __future__ import annotations

import json
import logging
import sys
from pathlib import Path
from typing import Any

HIER = Path(__file__).resolve().parent
if str(HIER.parents[2]) not in sys.path:
    sys.path.append(str(HIER.parents[2]))
from fastapi import HTTPException  # noqa: E402

from jamf_api import ablaeufe  # noqa: E402
from shared import katalog  # noqa: E402
from shared.fremd_api import Anmeldung, FremdApi, Umgebung, Verbindung, app_bauen, endpunkte_laden  # noqa: E402

PRAEFIX = "JAMF_"
INFO = json.loads((HIER.parent / "api.json").read_text(encoding="utf-8"))
VERSION = INFO["version"]
log = logging.getLogger("jamf_api")
for _n in ("httpx", "httpcore"):
    logging.getLogger(_n).setLevel(logging.WARNING)


def verbindung() -> Verbindung:
    env = Umgebung(PRAEFIX)
    return Verbindung(base_url=env("BASE_URL"), timeout=float(env("TIMEOUT", "60")), user_agent="eduksx-jamf-api",
                      anmeldung=Anmeldung(art="client_credentials",
                                          token_url=env("TOKEN_PFAD", "/api/v1/oauth/token"),
                                          client_id=env("CLIENT_ID"), client_secret=env("CLIENT_SECRET")))


GESPERRT = {"ERASE_DEVICE", "DEVICE_LOCK", "CLEAR_PASSCODE", "DELETE_USER", "UNLOCK_USER_ACCOUNT", "SHUT_DOWN_DEVICE",
            "RESTART_DEVICE", "ENABLE_LOST_MODE", "DISABLE_LOST_MODE", "CLEAR_RESTRICTIONS_PASSWORD"}


def _mdm_pruefen(_params: dict, body: dict) -> None:
    liste = Umgebung(PRAEFIX)("MDM_ERLAUBT", "DEVICE_INFORMATION").split(",")
    erlaubt = {t.strip().upper() for t in liste if t.strip()}
    typ = str((body.get("commandData") or {}).get("commandType", "")).upper()
    if not typ or typ in GESPERRT or typ not in erlaubt:
        raise HTTPException(403, f"MDM-Befehl «{typ or '?'}» nicht erlaubt "
                                 f"(JAMF_MDM_ERLAUBT: {', '.join(sorted(erlaubt))})")


def _original_pruefen(a: katalog.Aufruf, _teile: list[str], inhalt: Any) -> frozenset[str]:
    """MDM-Befehle unter dem Originalpfad: Sperren, Löschen und Ähnliches nur mit dem Recht «loeschen»."""
    if a.methode != "POST" or a.pfad != "/api/v2/mdm/commands":
        return frozenset()
    befehl = inhalt.get("commandData") if isinstance(inhalt, dict) else None
    typ = str(befehl.get("commandType", "")).upper() if isinstance(befehl, dict) else ""
    return frozenset({"loeschen"}) if not typ or typ in GESPERRT else frozenset()


PRUEFUNGEN = {"mdm-command": _mdm_pruefen}


ENDPUNKTE = endpunkte_laden(HIER / "endpunkte.json")
THEMEN = [
    {
        "name": "Status",
        "description": "Version, Einrichtung und Schalter der API."
    },
    {
        "name": "Mobilgeräte",
        "description": "iPads: Übersicht, Details, Zuweisung."
    },
    {
        "name": "Computer",
        "description": "Macs (Inventar)."
    },
    {
        "name": "MDM",
        "description": "MDM-Befehle (nur erlaubte Typen)."
    }
]
fa = FremdApi(praefix=PRAEFIX, system="Jamf Pro", verbindung=verbindung, log=log, pruefungen=PRUEFUNGEN)
app = app_bauen(fa, ENDPUNKTE, "Jamf-API", VERSION, INFO["plugin"]["beschreibung"], THEMEN)
ablaeufe.einbinden(app, fa)
katalog.einbinden(app, fa, HIER / "schnittstelle.tsv", pruefung=_original_pruefen)


# Plugin-Beschreibung für Testplattform und Intranet (GET /plugin.json, #42)
def _plugin_json_einbinden(app) -> None:
    try:
        from shared.plugin_export import einbinden
    except ImportError:
        return
    einbinden(app, HIER.parent)


_plugin_json_einbinden(app)
