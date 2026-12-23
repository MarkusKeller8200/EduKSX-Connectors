"""Schulferien-API: Schulferien und Feiertage je Kanton und Bezirk.

Quelle: OpenHolidays API (https://www.openholidaysapi.org, offenes Gemeinschaftsprojekt, ohne Anmeldung). Nur lesend.
Protokolle ohne Personendaten. Regeln: docs/konventionen.md.

Start:  uvicorn schulferien_api.app:app --port 8094
"""
from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
if str(HIER.parents[2]) not in sys.path:
    sys.path.append(str(HIER.parents[2]))
from shared import katalog  # noqa: E402
from shared.fremd_api import FremdApi, Umgebung, Verbindung, app_bauen, endpunkte_laden  # noqa: E402
from shared.plugin_export import einbinden  # noqa: E402

PRAEFIX = "SCHULFERIEN_"
INFO = json.loads((HIER.parent / "api.json").read_text(encoding="utf-8"))
VERSION = INFO["version"]
log = logging.getLogger("schulferien_api")
for _n in ("httpx", "httpcore"):
    logging.getLogger(_n).setLevel(logging.WARNING)


def verbindung() -> Verbindung:
    env = Umgebung(PRAEFIX)
    return Verbindung(base_url=env("BASE_URL", "https://openholidaysapi.org"), timeout=float(env("TIMEOUT", "30")),
                      user_agent="eduksx-schulferien-api")


ENDPUNKTE = endpunkte_laden(HIER / "endpunkte.json")
THEMEN = [
    {"name": "Status", "description": "Version, Einrichtung und Schalter der API."},
    {"name": "Kalender", "description": "Schulferien und Feiertage."},
    {"name": "Listen", "description": "Länder, Kantone, Sprachen."},
]
fa = FremdApi(praefix=PRAEFIX, system="OpenHolidays", verbindung=verbindung, log=log)
app = app_bauen(fa, ENDPUNKTE, "Schulferien-API", VERSION, INFO["plugin"]["beschreibung"], THEMEN)
katalog.einbinden(app, fa, HIER / "schnittstelle.tsv")
einbinden(app, HIER.parent)  # GET /plugin.json für Testplattform und Intranet (#42)
