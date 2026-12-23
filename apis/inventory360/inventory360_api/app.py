"""Inventory360-API: Hardware-Inventar aus Inventory360 (enteksystems, API 2.0) für Intranet und weitere Module.

Übernommen aus dem Intranet-Plugin «Inventory360» 1.1 (sek-intranet, plugins/Inventory360): alle lesenden Endpunkte
der API-2.0-Referenz und zwei schreibende (Hardware bzw. Software ändern). Anmeldung mit einem Token in der Kopfzeile
«Authorization» (laut Referenz ohne «Bearer»).

Lesen ist immer erlaubt. Schreiben nur mit INVENTORY360_SCHREIBEN=1 und API-Key, mit ``?probelauf=true``.
Protokolle ohne Personendaten. Regeln: docs/konventionen.md.

Start:  uvicorn inventory360_api.app:app --port 8087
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
from shared.fremd_api import Anmeldung, FremdApi, Umgebung, Verbindung, app_bauen, endpunkte_laden  # noqa: E402

PRAEFIX = "INVENTORY360_"
INFO = json.loads((HIER.parent / "api.json").read_text(encoding="utf-8"))
VERSION = INFO["version"]
log = logging.getLogger("inventory360_api")
for _n in ("httpx", "httpcore"):
    logging.getLogger(_n).setLevel(logging.WARNING)


def verbindung() -> Verbindung:
    env = Umgebung(PRAEFIX)
    return Verbindung(base_url=env("BASE_URL"), timeout=float(env("TIMEOUT", "60")),
                      user_agent="eduksx-inventory360-api",
                      anmeldung=Anmeldung(art="kopfzeile", token=env("TOKEN"), token_name="token",
                                          kopfzeile=env("TOKEN_KOPFZEILE", "Authorization"),
                                          praefix=env("TOKEN_PRAEFIX", "none")))


ENDPUNKTE = endpunkte_laden(HIER / "endpunkte.json")
THEMEN = [
    {
        "name": "Status",
        "description": "Version, Einrichtung und Schalter der API."
    },
    {
        "name": "Hardware",
        "description": "Inventar durchsuchen, Gerät nach Inventarnummer, Discovery, Dateien."
    },
    {
        "name": "Stammdaten",
        "description": "Kategorien, Typen, Basismodelle."
    },
    {
        "name": "Software und Lizenzen",
        "description": "Software und Lizenzen."
    },
    {
        "name": "Verträge und Material",
        "description": "Verträge, Leasing, Bestellungen, Material, Wartungen, Inventuren."
    },
    {
        "name": "Standorte und Organisation",
        "description": "Standorte, Gebäude, Räume, Organisationen, Kostenstellen."
    },
    {
        "name": "Personen",
        "description": "Benutzer und Mitarbeitende."
    },
    {
        "name": "Instanz",
        "description": "Zustand, Einstellungen, eigene Felder, Zugang, Version."
    }
]
fa = FremdApi(praefix=PRAEFIX, system="Inventory360", verbindung=verbindung, log=log)
app = app_bauen(fa, ENDPUNKTE, "Inventory360-API", VERSION, INFO["plugin"]["beschreibung"], THEMEN)
katalog.einbinden(app, fa, HIER / "schnittstelle.tsv")


# Plugin-Beschreibung für Testplattform und Intranet (GET /plugin.json, #42)
def _plugin_json_einbinden(app) -> None:
    try:
        from shared.plugin_export import einbinden
    except ImportError:
        return
    einbinden(app, HIER.parent)


_plugin_json_einbinden(app)
