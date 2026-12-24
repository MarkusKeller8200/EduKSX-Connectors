"""Entra-API: Personen und Gruppen aus Microsoft Entra ID (Microsoft Graph v1.0) für Intranet und weitere EduKSX-Module.

Übernommen aus dem Intranet-Plugin «Microsoft 365 / Entra ID» 1.0 (sek-intranet, plugins/Entra): Organisation,
Benutzer, Gruppen und Mitglieder, Mitglied hinzufügen. Anmeldung OAuth 2 Client Credentials am Tenant (App-
Registrierung mit Anwendungsberechtigungen), Token nur im Speicher. Im öffentlichen Service auch mit dem Microsoft-Konto
einer Person (``server/dienst/microsoft.py``).

Lesen ist immer erlaubt. Schreiben (Mitglied hinzufügen) nur mit ENTRA_SCHREIBEN=1 und API-Key, mit
``?probelauf=true``. Protokolle ohne Personendaten. Regeln: docs/konventionen.md.

Start:  uvicorn entra_api.app:app --port 8085
"""
from __future__ import annotations

import json
import logging
import re
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
if str(HIER.parents[2]) not in sys.path:
    sys.path.append(str(HIER.parents[2]))
from fastapi import HTTPException  # noqa: E402

from entra_api import ablaeufe  # noqa: E402
from shared import katalog  # noqa: E402
from shared.fremd_api import Anmeldung, FremdApi, Umgebung, Verbindung, app_bauen, endpunkte_laden  # noqa: E402

PRAEFIX = "ENTRA_"
INFO = json.loads((HIER.parent / "api.json").read_text(encoding="utf-8"))
VERSION = INFO["version"]
log = logging.getLogger("entra_api")
for _n in ("httpx", "httpcore"):
    logging.getLogger(_n).setLevel(logging.WARNING)

GRAPH = "https://graph.microsoft.com/v1.0"


def verbindung() -> Verbindung:
    env = Umgebung(PRAEFIX)
    tenant = env("TENANT_ID")
    return Verbindung(base_url=env("BASE_URL", GRAPH), timeout=float(env("TIMEOUT", "60")),
                      user_agent="eduksx-entra-api", pflicht={"tenant_id": tenant},
                      anmeldung=Anmeldung(art="konto" if env("ANMELDEWEG") == "konto" else "client_credentials",
                                          token_url=f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token",
                                          scope="https://graph.microsoft.com/.default",
                                          client_id=env("CLIENT_ID"), client_secret=env("CLIENT_SECRET")))


ODATA = re.compile(r"^https://graph\.microsoft\.com/v1\.0/directoryObjects/[0-9a-fA-F-]{36}$")


def _mitglied_pruefen(_params: dict, body: dict) -> None:
    """Nur ein Verweis auf ein Verzeichnisobjekt dieses Graph (keine fremden Adressen)."""
    if not ODATA.match(str(body.get("@odata.id", ""))):
        raise HTTPException(400, "Body braucht «@odata.id»: https://graph.microsoft.com/v1.0/directoryObjects/<Objekt-ID>")


PRUEFUNGEN = {"group-add-member": _mitglied_pruefen}


ENDPUNKTE = endpunkte_laden(HIER / "endpunkte.json")
THEMEN = [
    {
        "name": "Status",
        "description": "Version, Einrichtung und Schalter der API."
    },
    {
        "name": "Organisation",
        "description": "Tenant und Kennzahlen."
    },
    {
        "name": "Benutzer",
        "description": "Personen nachschlagen, Gruppen einer Person."
    },
    {
        "name": "Gruppen",
        "description": "Gruppen, Mitglieder, Mitglied hinzufügen."
    }
]
fa = FremdApi(praefix=PRAEFIX, system="Microsoft Entra", verbindung=verbindung, log=log, pruefungen=PRUEFUNGEN)
app = app_bauen(fa, ENDPUNKTE, "Entra-API", VERSION, INFO["plugin"]["beschreibung"], THEMEN)
ablaeufe.einbinden(app, fa)
katalog.einbinden(app, fa, HIER / "schnittstelle.tsv", umleitung=[".sharepoint.com", ".sharepoint-df.com", ".microsoft.com", ".office.com",
                             ".windows.net"])


# Plugin-Beschreibung für Testplattform und Intranet (GET /plugin.json, #42)
def _plugin_json_einbinden(app) -> None:
    try:
        from shared.plugin_export import einbinden
    except ImportError:
        return
    einbinden(app, HIER.parent)


_plugin_json_einbinden(app)
