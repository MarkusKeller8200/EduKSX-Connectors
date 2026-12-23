"""IDA-API: Personen, Geräte und Lizenzen aus dem Lizenz- und Geräteportal IDA.

Quelle: Intranet-Plugin «IDA» 0.1 (sek-intranet, plugins/Ida). Lesen ist immer erlaubt. Schreiben nur mit
IDA_SCHREIBEN=1 und API-Key, mit ``?probelauf=true``. Protokolle ohne Personendaten. Regeln: docs/konventionen.md.

Start:  uvicorn ida_api.app:app --port 8093
"""
from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
if str(HIER.parents[2]) not in sys.path:
    sys.path.append(str(HIER.parents[2]))
from shared.fremd_api import Anmeldung, FremdApi, Umgebung, Verbindung, app_bauen, endpunkte_laden  # noqa: E402
from shared.plugin_export import einbinden  # noqa: E402

PRAEFIX = "IDA_"
INFO = json.loads((HIER.parent / "api.json").read_text(encoding="utf-8"))
VERSION = INFO["version"]
log = logging.getLogger("ida_api")
for _n in ("httpx", "httpcore"):
    logging.getLogger(_n).setLevel(logging.WARNING)


def verbindung() -> Verbindung:
    env = Umgebung(PRAEFIX)
    return Verbindung(base_url=env("BASE_URL"), timeout=float(env("TIMEOUT", "30")),
                      user_agent="eduksx-ida-api",
                      anmeldung=Anmeldung(art="kopfzeile", token=env("TOKEN"), token_name="token", optional=False))


ENDPUNKTE = endpunkte_laden(HIER / "endpunkte.json")
THEMEN = [
    {"name": "Status", "description": "Version, Einrichtung und Schalter der API."},
    {"name": "Verbindung", "description": "Ist IDA erreichbar?"},
    {"name": "Personen", "description": "Personen und ihre Lizenzen (geplant)."},
    {"name": "Geräte", "description": "Geräte (geplant)."},
    {"name": "Bestellungen", "description": "Lizenzbestellungen (geplant)."},
]
fa = FremdApi(praefix=PRAEFIX, system="IDA", verbindung=verbindung, log=log)
app = app_bauen(fa, ENDPUNKTE, "IDA-API", VERSION, INFO["plugin"]["beschreibung"], THEMEN)
einbinden(app, HIER.parent)  # GET /plugin.json für Testplattform und Intranet (#42)
