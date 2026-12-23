"""SBB-API: Haltestellen, Verbindungen und Abfahrtstafeln des Schweizer öffentlichen Verkehrs sowie offene Daten der SBB.

Quelle: transport.opendata.ch (Opendata.ch, inoffizielle Fahrplan-Schnittstelle mit Limit je Tag) und data.sbb.ch
(offene Daten der SBB, Bedingungen: https://data.sbb.ch/conditions). Nur lesend. Protokolle ohne Personendaten.
Regeln: docs/konventionen.md.

Start:  uvicorn sbb_api.app:app --port 8091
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

PRAEFIX = "SBB_"
INFO = json.loads((HIER.parent / "api.json").read_text(encoding="utf-8"))
VERSION = INFO["version"]
log = logging.getLogger("sbb_api")
for _n in ("httpx", "httpcore"):
    logging.getLogger(_n).setLevel(logging.WARNING)


def verbindung() -> Verbindung:
    env = Umgebung(PRAEFIX)
    return Verbindung(base_url=env("BASE_URL", "https://transport.opendata.ch"), timeout=float(env("TIMEOUT", "30")),
                      hosts={"daten": env("DATEN_URL", "https://data.sbb.ch")}, user_agent="eduksx-sbb-api")


ENDPUNKTE = endpunkte_laden(HIER / "endpunkte.json")
THEMEN = [
    {"name": "Status", "description": "Version, Einrichtung und Schalter der API."},
    {"name": "Fahrplan", "description": "Haltestellen, Verbindungen, Abfahrten."},
    {"name": "Offene Daten", "description": "Datensätze der SBB (data.sbb.ch)."},
]
fa = FremdApi(praefix=PRAEFIX, system="SBB und öffentlicher Verkehr", verbindung=verbindung, log=log)
app = app_bauen(fa, ENDPUNKTE, "SBB-API", VERSION, INFO["plugin"]["beschreibung"], THEMEN)
katalog.einbinden(app, fa, HIER / "schnittstelle.tsv")
einbinden(app, HIER.parent)  # GET /plugin.json für Testplattform und Intranet (#42)
