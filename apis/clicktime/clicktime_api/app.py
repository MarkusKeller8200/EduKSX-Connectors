"""ClickTime-API: Zeiterfassung ClickTime (Schweiz, API V3) für Intranet und weitere EduKSX-Module.

Übernommen aus dem Intranet-Plugin «ClickTime» 0.16 (sek-intranet, plugins/Clicktime, produktiv): dieselben 52
Endpunkte, hier mit deutschen Pfaden. Anmeldung OAuth 2 Client Credentials (Token 1 Stunde, nur im Speicher), Basis
``https://login2.clicktime.ch/api/v3/customers/{kunde}``. Filter wie bei ClickTime als ``filters=feld::OP::wert``
(mehrfach oder mit «|» getrennt).

Lesen ist immer erlaubt. Schreiben nur mit CLICKTIME_SCHREIBEN=1 und API-Key, Löschen zusätzlich mit
CLICKTIME_LOESCHEN=1; jeder schreibende Aufruf kennt ``?probelauf=true``. Protokolle ohne Personendaten.
Regeln: docs/konventionen.md.

Start:  uvicorn clicktime_api.app:app --port 8084
"""
from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
if str(HIER.parents[2]) not in sys.path:
    sys.path.append(str(HIER.parents[2]))
from clicktime_api import ablaeufe  # noqa: E402
from shared.fremd_api import Anmeldung, FremdApi, Umgebung, Verbindung, app_bauen, endpunkte_laden  # noqa: E402

PRAEFIX = "CLICKTIME_"
INFO = json.loads((HIER.parent / "api.json").read_text(encoding="utf-8"))
VERSION = INFO["version"]
BASIS = "https://login2.clicktime.ch/api/v3/customers/{kunde}"
TOKEN_URL = "https://login.clicktime.ch/auth/realms/openapi/protocol/openid-connect/token"
log = logging.getLogger("clicktime_api")
for _n in ("httpx", "httpcore"):
    logging.getLogger(_n).setLevel(logging.WARNING)


def verbindung() -> Verbindung:
    env = Umgebung(PRAEFIX)
    kunde = env("KUNDE")
    basis = env("BASE_URL") or (BASIS.format(kunde=kunde) if kunde else "")
    return Verbindung(base_url=basis, timeout=float(env("TIMEOUT", "60")), user_agent="eduksx-clicktime-api",
                      basis_name="kunde",
                      anmeldung=Anmeldung(art="client_credentials", token_url=env("TOKEN_URL", TOKEN_URL),
                                          client_id=env("CLIENT_ID"), client_secret=env("CLIENT_SECRET")))


ENDPUNKTE = endpunkte_laden(HIER / "endpunkte.json")
THEMEN = [
    {"name": "Status", "description": "Version, Einrichtung und Schalter der API."},
    {"name": "Organisation", "description": "Abteilungen, Vorgesetzte, Feiertagskalender."},
    {"name": "Mitarbeitende", "description": "Mitarbeitende, Anstellungen, Rollen und Berechtigungsgruppen."},
    {"name": "Zeiten", "description": "Buchungen, Genehmigungen, Kumulative, Salden, Spesen."},
    {"name": "Projekte und Aufträge", "description": "Projekte, Tätigkeiten, Kunden, Adressen, Aufträge, Termine."},
]
fa = FremdApi(praefix=PRAEFIX, system="ClickTime", verbindung=verbindung, log=log)
app = app_bauen(fa, ENDPUNKTE, "ClickTime-API", VERSION, INFO["plugin"]["beschreibung"], THEMEN)
ablaeufe.einbinden(app, fa)


# Plugin-Beschreibung für Testplattform und Intranet (GET /plugin.json, #42)
def _plugin_json_einbinden(app) -> None:
    try:
        from shared.plugin_export import einbinden
    except ImportError:
        return
    einbinden(app, HIER.parent)


_plugin_json_einbinden(app)
