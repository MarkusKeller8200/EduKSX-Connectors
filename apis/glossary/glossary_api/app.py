"""Glossary-API: veröffentlichte Begriffe und Abkürzungen der Bildung aus dem EduKSX-Glossary, Vorschläge an die
Moderation.

Quelle: Intranet-Plugin «EduKSX-Glossary» 0.3 (sek-intranet, plugins/EduksxGlossary); Beschreibung:
https://glossary.eduksx.ch/api/docs. Lesen ist immer erlaubt. Schreiben nur mit GLOSSARY_SCHREIBEN=1 und API-Key, mit
``?probelauf=true``. Protokolle ohne Personendaten. Regeln: docs/konventionen.md.

Start:  uvicorn glossary_api.app:app --port 8092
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
from shared.plugin_export import einbinden  # noqa: E402

PRAEFIX = "GLOSSARY_"
INFO = json.loads((HIER.parent / "api.json").read_text(encoding="utf-8"))
VERSION = INFO["version"]
log = logging.getLogger("glossary_api")
for _n in ("httpx", "httpcore"):
    logging.getLogger(_n).setLevel(logging.WARNING)


def verbindung() -> Verbindung:
    env = Umgebung(PRAEFIX)
    return Verbindung(base_url=env("BASE_URL", "https://glossary.eduksx.ch"), timeout=float(env("TIMEOUT", "30")),
                      user_agent="eduksx-glossary-api",
                      anmeldung=Anmeldung(art="kopfzeile" if env("TOKEN") else "keine", token=env("TOKEN"), token_name="token"))


ENDPUNKTE = endpunkte_laden(HIER / "endpunkte.json")
THEMEN = [
    {"name": "Status", "description": "Version, Einrichtung und Schalter der API."},
    {"name": "Begriffe", "description": "Begriffe suchen und lesen."},
    {"name": "Abgleich", "description": "Vollstand und Änderungen."},
    {"name": "Vorschläge", "description": "Vorschläge an die Moderation (Token nötig)."},
]
fa = FremdApi(praefix=PRAEFIX, system="EduKSX-Glossary", verbindung=verbindung, log=log)
app = app_bauen(fa, ENDPUNKTE, "Glossary-API", VERSION, INFO["plugin"]["beschreibung"], THEMEN)
katalog.einbinden(app, fa, HIER / "schnittstelle.tsv")
einbinden(app, HIER.parent)  # GET /plugin.json für Testplattform und Intranet (#42)
