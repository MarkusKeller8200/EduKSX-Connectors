"""LMVZ-API: Lehrmittelverlag Zürich (inoffiziell) – Webshop und LMVZ Digital – für Intranet und weitere Module.

Übernommen aus dem Intranet-Plugin «LMVZ» 0.2 (sek-intranet, plugins/Lmvz). Der LMVZ bietet **keine offizielle
Schnittstelle**: Shop-Seiten (öffentlich, HTML) und die interne REST-Schnittstelle von LMVZ Digital stammen aus einer
Aufzeichnung mit dem API-Recorder und können sich ohne Vorwarnung ändern. LMVZ Digital braucht ein Zugriffstoken aus
dem angemeldeten Browser (läuft nach kurzer Zeit ab); es geht nur an digital.lmvz.ch, nie an den Shop.

Lesen ist immer erlaubt. Schreiben nur mit LMVZ_SCHREIBEN=1 und API-Key, mit ``?probelauf=true``. Die Funktion
«Passwort» (Zweck unklar) wird nicht angeboten. Protokolle ohne Personendaten. Regeln: docs/konventionen.md.

Start:  uvicorn lmvz_api.app:app --port 8089
"""
from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
if str(HIER.parents[2]) not in sys.path:
    sys.path.append(str(HIER.parents[2]))
from lmvz_api import ablaeufe  # noqa: E402
from shared.fremd_api import Anmeldung, FremdApi, Umgebung, Verbindung, app_bauen, endpunkte_laden  # noqa: E402

PRAEFIX = "LMVZ_"
INFO = json.loads((HIER.parent / "api.json").read_text(encoding="utf-8"))
VERSION = INFO["version"]
log = logging.getLogger("lmvz_api")
for _n in ("httpx", "httpcore"):
    logging.getLogger(_n).setLevel(logging.WARNING)


def verbindung() -> Verbindung:
    env = Umgebung(PRAEFIX)
    return Verbindung(base_url=env("SHOP_URL", "https://shop.lmvz.ch"), timeout=float(env("TIMEOUT", "60")),
                      user_agent="eduksx-lmvz-api", hosts={"digital": env("DIGITAL_URL", "https://digital.lmvz.ch")},
                      anmeldung=Anmeldung(art="kopfzeile", token=env("DIGITAL_TOKEN"), token_name="LMVZ_DIGITAL_TOKEN",
                                          kopfzeile=env("TOKEN_KOPFZEILE", "Authorization"),
                                          praefix=env("TOKEN_PRAEFIX", "Bearer"), hosts=("digital",), optional=True))


ENDPUNKTE = endpunkte_laden(HIER / "endpunkte.json")
THEMEN = [
    {
        "name": "Status",
        "description": "Version, Einrichtung und Schalter der API."
    },
    {
        "name": "Shop",
        "description": "Öffentliche Artikelseiten (HTML)."
    },
    {
        "name": "LMVZ Digital",
        "description": "Lizenzen, Benutzer, Gruppen und Beitrittscodes der Schule (inoffiziell)."
    }
]
fa = FremdApi(praefix=PRAEFIX, system="LMVZ", verbindung=verbindung, log=log)
app = app_bauen(fa, ENDPUNKTE, "LMVZ-API", VERSION, INFO["plugin"]["beschreibung"], THEMEN)
ablaeufe.einbinden(app, fa)


# Plugin-Beschreibung für Testplattform und Intranet (GET /plugin.json, #42)
def _plugin_json_einbinden(app) -> None:
    try:
        from shared.plugin_export import einbinden
    except ImportError:
        return
    einbinden(app, HIER.parent)


_plugin_json_einbinden(app)
