"""Confluence-API: Bereiche, Seiten, Anhänge und Suche im Wiki (Confluence Cloud von Atlassian).

Quelle: öffentliche Beschreibung von Atlassian (REST v2, für Suche, Gruppen und Dateien v1). Lesen ist immer erlaubt.
Schreiben nur mit CONFLUENCE_SCHREIBEN=1 und API-Key, Löschen zusätzlich mit CONFLUENCE_LOESCHEN=1 (Papierkorb, nie
endgültig), beides mit ``?probelauf=true``. Protokolle ohne Personendaten. Regeln: docs/konventionen.md.

Start:  uvicorn confluence_api.app:app --port 8097
"""
from __future__ import annotations

import base64
import json
import logging
import re
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
if str(HIER.parents[2]) not in sys.path:
    sys.path.append(str(HIER.parents[2]))
from shared import katalog  # noqa: E402
from shared.fremd_api import Anmeldung, FremdApi, Umgebung, Verbindung, app_bauen, endpunkte_laden  # noqa: E402
from shared.plugin_export import einbinden  # noqa: E402

PRAEFIX = "CONFLUENCE_"
INFO = json.loads((HIER.parent / "api.json").read_text(encoding="utf-8"))
VERSION = INFO["version"]
log = logging.getLogger("confluence_api")
for _n in ("httpx", "httpcore"):
    logging.getLogger(_n).setLevel(logging.WARNING)


def verbindung() -> Verbindung:
    env = Umgebung(PRAEFIX)
    seite, benutzer, token = env("SEITE").lower(), env("BENUTZER"), env("TOKEN")
    # nur Adressen von Atlassian: Konto und Token gehen an keinen anderen Server
    basis = f"https://{seite}.atlassian.net" if re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", seite) else ""
    anmeldung = base64.b64encode(f"{benutzer}:{token}".encode()).decode() if benutzer and token else ""
    return Verbindung(base_url=basis, basis_name="seite", timeout=float(env("TIMEOUT", "30")),
                      user_agent="eduksx-confluence-api", pflicht={"benutzer": benutzer},
                      kopfzeilen={"X-Atlassian-Token": "nocheck"},  # verlangt Atlassian beim Hochladen
                      anmeldung=Anmeldung(art="kopfzeile", token=anmeldung, praefix="Basic", token_name="token"))


ENDPUNKTE = endpunkte_laden(HIER / "endpunkte.json")
THEMEN = [
    {"name": "Status", "description": "Version, Einrichtung und Schalter der API."},
    {"name": "Suche", "description": "Volltext und Filter mit CQL."},
    {"name": "Bereiche", "description": "Bereiche (Spaces) des Wikis."},
    {"name": "Seiten", "description": "Seiten lesen, anlegen, ändern."},
    {"name": "Anhänge", "description": "Dateien an Seiten."},
    {"name": "Kommentare", "description": "Kommentare zu Seiten."},
    {"name": "Personen", "description": "Personen mit Zugang zum Wiki."},
    {"name": "Gruppen", "description": "Gruppen und ihre Mitglieder."},
]
fa = FremdApi(praefix=PRAEFIX, system="Confluence", verbindung=verbindung, log=log)
app = app_bauen(fa, ENDPUNKTE, "Confluence-API", VERSION, INFO["plugin"]["beschreibung"], THEMEN)
katalog.einbinden(app, fa, HIER / "schnittstelle.tsv",
                  umleitung=next(e["umleitung"] for e in ENDPUNKTE if e.get("umleitung")))
einbinden(app, HIER.parent)  # GET /plugin.json für Testplattform und Intranet (#42)
