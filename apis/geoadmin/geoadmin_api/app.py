"""GeoAdmin-API: Adressen, Orte, Gemeinden und Höhen aus den Geodaten des Bundes.

Quelle: api3.geo.admin.ch (swisstopo, ohne Anmeldung; Beschreibung: https://docs.geo.admin.ch, Bedingungen:
https://www.geo.admin.ch/en/general-terms-of-use-fsdi). Nur lesend. Protokolle ohne Personendaten. Regeln:
docs/konventionen.md.

Start:  uvicorn geoadmin_api.app:app --port 8095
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

PRAEFIX = "GEOADMIN_"
INFO = json.loads((HIER.parent / "api.json").read_text(encoding="utf-8"))
VERSION = INFO["version"]
log = logging.getLogger("geoadmin_api")
for _n in ("httpx", "httpcore"):
    logging.getLogger(_n).setLevel(logging.WARNING)


HOSTS = {"daten": "https://data.geo.admin.ch", "wms": "https://wms.geo.admin.ch", "wmts": "https://wmts.geo.admin.ch",
         "vektor": "https://vectortiles.geo.admin.ch", "gelaende": "https://3d.geo.admin.ch"}


def verbindung() -> Verbindung:
    env = Umgebung(PRAEFIX)
    return Verbindung(base_url=env("BASE_URL", "https://api3.geo.admin.ch"), timeout=float(env("TIMEOUT", "30")),
                      user_agent="eduksx-geoadmin-api", hosts=HOSTS)


ENDPUNKTE = endpunkte_laden(HIER / "endpunkte.json")
THEMEN = [
    {"name": "Status", "description": "Version, Einrichtung und Schalter der API."},
    {"name": "Suche", "description": "Adressen, Orte, Postleitzahlen."},
    {"name": "Karte", "description": "Angaben an einem Punkt, Höhe."},
]
fa = FremdApi(praefix=PRAEFIX, system="GeoAdmin", verbindung=verbindung, log=log)
app = app_bauen(fa, ENDPUNKTE, "GeoAdmin-API", VERSION, INFO["plugin"]["beschreibung"], THEMEN)
katalog.einbinden(app, fa, HIER / "schnittstelle.tsv")
einbinden(app, HIER.parent)  # GET /plugin.json für Testplattform und Intranet (#42)
