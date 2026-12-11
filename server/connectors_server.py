"""Connector-Server (#52): alle APIs aus apis/ in einem Prozess, je API unter eigenem Pfad.

    /escola/…   Escola-API        /cmi/…        CMI-API          /slplaner/…     SL-Planer-API
    /deepsign/… Deepsign-API      /clicktime/…  ClickTime-API    /entra/…        Entra-API
    /jamf/…     Jamf-API          /epost/…      ePost-API        /inventory360/… Inventory360-API
    /lmvz/…     LMVZ-API          /health       Zustand (ohne Zugangsdaten)

Ein Worker, weil die Escola-Sitzung im Speicher liegt. Zugangsdaten und Schalter jeder API kommen wie lokal aus den
Umgebungsvariablen (<PRÄFIX>API_KEY, <PRÄFIX>SCHREIBEN …), nie aus dem Repository.

    uvicorn connectors_server:app --host 0.0.0.0 --port 8080 --workers 1
"""
from __future__ import annotations

import importlib
import json
import os
import sys
from pathlib import Path

from fastapi import FastAPI

REPO = Path(os.environ.get("CONNECTORS_REPO", Path(__file__).resolve().parent.parent))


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
    for name, ordner, info in api_liste():
        if str(ordner) not in sys.path:
            sys.path.insert(0, str(ordner))
        modul = importlib.import_module(f"{name}_api.app")
        server.mount(f"/{name}", modul.app)
        geladen[name] = {"pfad": f"/{name}", "version": getattr(modul.app, "version", ""), "titel": info.get("titel", name)}

    @server.get("/health")
    def health() -> dict:
        return {"status": "ok", "apis": geladen}

    return server


app = create_app()
