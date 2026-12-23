"""Connector-Server (#52): alle APIs aus apis/ in einem Prozess, je API unter eigenem Pfad.

    /escola/…   Escola-API        /cmi/…        CMI-API          /slplaner/…     SL-Planer-API
    /deepsign/… Deepsign-API      /clicktime/…  ClickTime-API    /entra/…        Entra-API
    /jamf/…     Jamf-API          /epost/…      ePost-API        /inventory360/… Inventory360-API
    /lmvz/…     LMVZ-API          /ida/…        IDA-API          /glossary/…     Glossary-API
    /sbb/…      SBB-API           /geoadmin/…   GeoAdmin-API     /schulferien/…  Schulferien-API
    /confluence/… Confluence-API
    /health     Zustand (ohne Zugangsdaten)

Ein Worker, weil die Escola-Sitzung im Speicher liegt. Zugangsdaten und Schalter jeder API kommen wie lokal aus den
Umgebungsvariablen (<PRÄFIX>API_KEY, <PRÄFIX>SCHREIBEN …), nie aus dem Repository.

Eine API ohne <PRÄFIX>API_KEY wird nicht eingebunden (404 unter ihrem Pfad, /health nennt sie unter
``ohne_schluessel``). Nur für lokale Versuche abschaltbar mit CONNECTORS_KEY_PFLICHT=0 (#239).

    uvicorn connectors_server:app --host 0.0.0.0 --port 8080 --workers 1 --no-access-log
"""
from __future__ import annotations

import importlib
import json
import logging
import os
import sys
from pathlib import Path

from fastapi import FastAPI

REPO = Path(os.environ.get("CONNECTORS_REPO", Path(__file__).resolve().parent.parent))
if str(REPO) not in sys.path:
    sys.path.append(str(REPO))
from shared.vertrag import einrichten as vertrag_einrichten  # noqa: E402
from shared.zugang import ohne_schluessel, schluessel_pflicht  # noqa: E402

log = logging.getLogger("connectors_server")


def api_liste() -> list[tuple[str, Path, dict]]:
    """(Name, Ordner, api.json) aller APIs ohne Vorlagen (Ordner mit _). CONNECTORS_APIS=escola,cmi schränkt ein."""
    nur = {n.strip() for n in os.environ.get("CONNECTORS_APIS", "").split(",") if n.strip()}
    aus = []
    for datei in sorted((REPO / "apis").glob("*/api.json")):
        ordner = datei.parent
        if ordner.name.startswith("_") or (nur and ordner.name not in nur):
            continue
        aus.append((ordner.name, ordner, json.loads(datei.read_text(encoding="utf-8"))))
    return aus


def create_app() -> FastAPI:
    server = FastAPI(title="EduKSX-Connectors", docs_url=None, redoc_url=None, openapi_url=None)
    geladen: dict[str, dict] = {}
    apis = api_liste()
    # Ohne <NAME>_API_KEY wäre eine API für alle im Netz offen: der Server bindet sie nicht ein (#239).
    ausgelassen = sorted(ohne_schluessel([n for n, _, _ in apis])) if schluessel_pflicht() else []
    for name in ausgelassen:
        log.warning("API %s nicht eingebunden: %sAPI_KEY fehlt", name, name.upper() + "_")
    for name, ordner, info in apis:
        if name in ausgelassen:
            continue
        if str(ordner) not in sys.path:
            sys.path.insert(0, str(ordner))
        modul = importlib.import_module(f"{name}_api.app")
        server.mount(f"/{name}", modul.app)
        geladen[name] = {"pfad": f"/{name}", "version": getattr(modul.app, "version", ""), "titel": info.get("titel", name)}

    @server.get("/health")
    def health() -> dict:
        return {"status": "ok", "apis": geladen, "ohne_schluessel": ausgelassen}

    # Gemeinsamer Vertrag (#247): der Server vergibt die request_id, protokolliert und führt das Abruflimit
    # (#248, CONNECTORS_LIMIT_PRO_MINUTE); /health bleibt sein eigenes
    vertrag_einrichten(server, "connectors", health=False)
    return server


app = create_app()
