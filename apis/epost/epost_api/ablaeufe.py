"""Abläufe aus dem Intranet-Plugin ePost: Mandanten des Kontos, Posteingang mit Anzahl ungelesener Briefe und
Versandübersicht ohne Angaben zu Empfänger:innen."""
from __future__ import annotations

from typing import Any

import httpx
from fastapi import FastAPI, HTTPException, Query

from shared.fremd_api import FremdApi, FremdClient, saetze
from shared.vertrag import aktuelle_id

THEMEN = [{"name": "Auswertungen", "description": "Mandanten des Kontos, Posteingang, Versandübersicht ohne Empfängerdaten."}]
MANDANTEN = "/core/latest/tenants"
ANZAHL = Query(20, ge=1, le=100, description="höchstens so viele Einträge")


class Abgelehnt(RuntimeError):
    """ePost lehnt Benutzername und Passwort ab."""


def mandanten(c: FremdClient) -> list[dict[str, str]]:
    """Mandanten des angemeldeten Kontos. ePost verlangt dafür Benutzername und Passwort statt eines Tokens; sie gehen
    nur an die feste Adresse der eingestellten Umgebung."""
    a = c.v.anmeldung
    r = c._http.post(c.v.base_url.rstrip("/") + MANDANTEN, data={"username": a.benutzer, "password": a.passwort}, headers={"Accept": "application/json"})
    c.log.info("%s POST %s → %s", aktuelle_id(), MANDANTEN, r.status_code)
    if r.status_code in (400, 401, 403):
        raise Abgelehnt("ePost lehnt Benutzername oder Passwort ab")
    try:
        d = r.json() if r.is_success else None
    except ValueError:
        d = None
    if d is None:
        raise httpx.RemoteProtocolError(f"Mandanten nicht lesbar ({r.status_code})")
    return [{k: str(m.get(k) or "") for k in ("company_name", "tenant_id", "company_id")} for m in saetze(d, "tenants") if m.get("tenant_id")]


def einbinden(app: FastAPI, fa: FremdApi) -> None:
    app.openapi_tags = [*(app.openapi_tags or []), *THEMEN]

    @app.get("/api/v1/overview/tenants", tags=["Auswertungen"], summary="Mandanten und Firmen des Kontos",
             openapi_extra={"x-eduksx": {"id": "overview-tenants"}})
    def liste() -> list[dict]:
        v = fa.verbindung()
        if not (v.anmeldung.benutzer and v.anmeldung.passwort):
            raise HTTPException(409, "Die Mandanten zeigt ePost nur bei einer Anmeldung mit Benutzername und Passwort")
        # auch ohne Mandant und Firma: genau dafür ist dieser Aufruf da
        c = fa.client() if not v.fehlend() else FremdClient(v, fa.log, fa.transport)
        try:
            return mandanten(c)
        except Abgelehnt as f:
            raise HTTPException(401, str(f)) from None
        except httpx.HTTPError as f:
            raise HTTPException(502, f"ePost nicht erreichbar ({type(f).__name__})") from None

    @app.get("/api/v1/overview/inbox", tags=["Auswertungen"], summary="Posteingang mit Anzahl ungelesener Briefe",
             openapi_extra={"x-eduksx": {"id": "overview-inbox", "personendaten": True}})
    def posteingang(limit: int = ANZAHL) -> dict:
        def zahl(d: Any) -> int | None:
            for w in (d, *(d.get(k) for k in ("count", "unreadCount", "total", "unread"))) if isinstance(d, dict) else (d,):
                if isinstance(w, (int, float)) and not isinstance(w, bool):
                    return int(w)
            return None
        briefe = saetze(fa.holen("GET", "/epost/v2/letters", abfrage={"limit": limit, "offset": 0}), "content", "letters")[:limit]
        try:
            ungelesen = zahl(fa.holen("GET", "/epost/v2/letters/inbox/count"))
        except HTTPException:
            ungelesen = None
        return {"unread": ungelesen, "count": len(briefe), "letters": [
            {"id": b.get("id") or b.get("letterId"), "title": b.get("letterTitle"), "received": b.get("receivedDateTime"), "read_status": b.get("readStatus"),
             "file_name": b.get("fileName"), "registered_status": b.get("registeredStatus"), "days_until_deletion": b.get("remainingDayToDelete")} for b in briefe]}

    @app.get("/api/v1/overview/deliveries", tags=["Auswertungen"], summary="Versandübersicht ohne Angaben zu Empfänger:innen",
             openapi_extra={"x-eduksx": {"id": "overview-deliveries"}})
    def sendungen(limit: int = ANZAHL) -> dict:
        zeilen = saetze(fa.holen("GET", "/epost/deliveries/monitoring", abfrage={"limit": limit, "offset": 0, "sort": "DESC"}), "content")[:limit]
        return {"count": len(zeilen), "deliveries": [
            {"id": d.get("deliveryId") or d.get("id"), "title": d.get("documentTitle"), "channel": d.get("channel"), "status": d.get("status"),
             "created": d.get("createdTime"), "delivered": d.get("deliveredTime"), "cost": d.get("cost")} for d in zeilen]}
