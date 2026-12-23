"""ePost-API: ePost Communication Platform der Schweizerischen Post (KLARA Public API) für Intranet und weitere Module.

Übernommen aus dem Intranet-Plugin «ePost» 0.3 (sek-intranet, plugins/Epost, Prototyp): Versand (eLetter, E-Mail,
SMS, Brief), Versandstatus und Monitoring, Identitätsabgleich, eigener Briefkasten, ePost Sign. Anmeldung mit dem
KLARA-Konto (Password-Grant an /core/latest/token mit Mandant und Firma) oder einem API-Schlüssel (X-API-KEY).
Vorgabe ist die **Testumgebung** der Post.

Lesen ist immer erlaubt. Schreiben nur mit EPOST_SCHREIBEN=1 und API-Key, Löschen zusätzlich mit EPOST_LOESCHEN=1,
Versand zusätzlich mit EPOST_VERSAND=1 (Mitteilungen an Personen nur nach Freigabe, AGENTS.md). Jeder schreibende
Aufruf kennt ``?probelauf=true``. Protokolle ohne Personendaten. Regeln: docs/konventionen.md.

Start:  uvicorn epost_api.app:app --port 8088
"""
from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
if str(HIER.parents[2]) not in sys.path:
    sys.path.append(str(HIER.parents[2]))
from fastapi import HTTPException  # noqa: E402

from epost_api import ablaeufe  # noqa: E402
from shared import katalog  # noqa: E402
from shared.fremd_api import Anmeldung, FremdApi, Umgebung, Verbindung, app_bauen, endpunkte_laden  # noqa: E402

PRAEFIX = "EPOST_"
INFO = json.loads((HIER.parent / "api.json").read_text(encoding="utf-8"))
VERSION = INFO["version"]
log = logging.getLogger("epost_api")
for _n in ("httpx", "httpcore"):
    logging.getLogger(_n).setLevel(logging.WARNING)

TESTUMGEBUNG = "https://api-test.klara-epost.tech"


def verbindung() -> Verbindung:
    env = Umgebung(PRAEFIX)
    return Verbindung(base_url=env("BASE_URL", TESTUMGEBUNG), timeout=float(env("TIMEOUT", "60")),
                      user_agent="eduksx-epost-api",
                      anmeldung=Anmeldung(art="passwort", token_url=env("TOKEN_PFAD", "/core/latest/token"),
                                          benutzer=env("BENUTZER"), passwort=env("PASSWORT"),
                                          formular={"tenant_id": env("MANDANT"), "company_id": env("FIRMA")},
                                          token=env("API_SCHLUESSEL"), kopfzeile="X-API-KEY"))


VERSAND = ("deliveries", "synchronous-deliveries", "single-file-deliveries")


def _versand_pruefen(params: dict, _body: dict) -> None:
    if not params.get("_probelauf") and not Umgebung(PRAEFIX).an("VERSAND"):
        raise HTTPException(403, "Versand ist gesperrt (EPOST_VERSAND=1 erst nach Freigabe mit Testempfänger)")


PRUEFUNGEN = {i: _versand_pruefen for i in VERSAND}


ENDPUNKTE = endpunkte_laden(HIER / "endpunkte.json")
THEMEN = [
    {
        "name": "Status",
        "description": "Version, Einrichtung und Schalter der API."
    },
    {
        "name": "Versand",
        "description": "Versand erstellen (gesperrt bis Vertrag), Status, Monitoring, Vorschau Kanäle und Preise."
    },
    {
        "name": "Identitätsabgleich",
        "description": "Abgleich von Empfänger:innen mit ePost-Konten."
    },
    {
        "name": "Briefkasten",
        "description": "Eigener ePost-Briefkasten der Schule."
    },
    {
        "name": "Signatur",
        "description": "ePost Sign: Signaturprozesse und Verrechnung."
    }
]
fa = FremdApi(praefix=PRAEFIX, system="ePost", verbindung=verbindung, log=log, pruefungen=PRUEFUNGEN)
app = app_bauen(fa, ENDPUNKTE, "ePost-API", VERSION, INFO["plugin"]["beschreibung"], THEMEN)
ablaeufe.einbinden(app, fa)
katalog.einbinden(app, fa, HIER / "schnittstelle.tsv")


# Plugin-Beschreibung für Testplattform und Intranet (GET /plugin.json, #42)
def _plugin_json_einbinden(app) -> None:
    try:
        from shared.plugin_export import einbinden
    except ImportError:
        return
    einbinden(app, HIER.parent)


_plugin_json_einbinden(app)
