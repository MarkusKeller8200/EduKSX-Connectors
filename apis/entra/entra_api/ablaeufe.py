"""Abläufe aus mehreren Graph-Aufrufen, übernommen aus dem Intranet-Plugin: Personenliste über alle Seiten, Person mit
Gruppen, in eine Gruppe aufnehmen, Überblick über den Mandanten. Der Abgleich mit dem Intranet bleibt dort."""
from __future__ import annotations

from typing import Any
from urllib.parse import urlsplit

import httpx
from fastapi import FastAPI, HTTPException, Path as Pfad, Query
from pydantic import BaseModel, ConfigDict, Field

from shared.fremd_api import FremdApi, saetze, teil

THEMEN = [{"name": "Auswertungen", "description": "Personenliste über alle Seiten, Person mit Gruppen, Überblick."}]
FELDER = "id,displayName,givenName,surname,mail,userPrincipalName,jobTitle,department,businessPhones,mobilePhone,accountEnabled"
KONSISTENZ = {"ConsistencyLevel": "eventual"}
KENNUNG = r"^[^/\\\s]{1,254}$"


class Mitglied(BaseModel):
    model_config = ConfigDict(extra="forbid")
    person: str = Field(..., pattern=KENNUNG, description="E-Mail (UPN) oder Objekt-ID", examples=["lea.muster@sekbuelach.example"])


def _person(u: dict) -> dict:
    telefone = u.get("businessPhones") or []
    return {"id": u.get("id"), "name": u.get("displayName"), "first_name": u.get("givenName"), "last_name": u.get("surname"),
            "email": u.get("mail") or u.get("userPrincipalName"), "upn": u.get("userPrincipalName"), "function": u.get("jobTitle"),
            "department": u.get("department"), "phone": (telefone[0] if telefone else None) or u.get("mobilePhone"),
            "active": u.get("accountEnabled") is not False}


def einbinden(app: FastAPI, fa: FremdApi) -> None:
    app.openapi_tags = [*(app.openapi_tags or []), *THEMEN]

    def alle_seiten(pfad: str, muster: str, abfrage: dict[str, Any], hoechstens: int, kopf: dict[str, str] | None = None) -> tuple[list[dict], bool]:
        aus: list[dict] = []
        d = fa.holen("GET", pfad, muster, abfrage=abfrage, kopfzeilen=kopf)
        while True:
            aus += saetze(d)
            weiter = d.get("@odata.nextLink") if isinstance(d, dict) else None
            if not isinstance(weiter, str) or len(aus) >= hoechstens:
                return aus[:hoechstens], isinstance(weiter, str) or len(aus) > hoechstens
            basis, ziel = httpx.URL(fa.client().v.base_url), urlsplit(weiter)
            anfang = basis.path.rstrip("/")
            if ziel.scheme != "https" or ziel.hostname != basis.host or not ziel.path.startswith(anfang + "/"):
                raise HTTPException(502, "Microsoft Graph nennt eine unerwartete Adresse für die nächste Seite")
            d = fa.holen("GET", f"{ziel.path[len(anfang):]}?{ziel.query}", muster, kopfzeilen=kopf)

    @app.get("/api/v1/overview/persons", tags=["Auswertungen"], summary="Personenliste über alle Seiten (ganzer Mandant oder eine Gruppe)",
             openapi_extra={"x-eduksx": {"id": "overview-persons", "personendaten": True}})
    def personen(group_id: str = Query("", pattern=r"^([0-9A-Za-z-]{1,64})?$", description="nur Mitglieder dieser Gruppe; leer = alle"),
                 only_enabled: bool = Query(True, description="nur aktive Konten"),
                 limit: int = Query(2000, ge=1, le=20000, description="höchstens so viele Konten lesen")) -> dict:
        abfrage: dict[str, Any] = {"$select": FELDER, "$top": 999}
        if group_id:  # die Einschränkung auf Benutzer (…/microsoft.graph.user) braucht ConsistencyLevel und $count
            liste, mehr = alle_seiten(f"/groups/{teil(group_id)}/members/microsoft.graph.user", "/groups/{id}/members/microsoft.graph.user",
                                      {**abfrage, "$count": "true"}, limit, KONSISTENZ)
        else:
            liste, mehr = alle_seiten("/users", "/users", abfrage, limit)
        leute = [p for u in liste if (p := _person(u))["active"] or not only_enabled]
        return {"read": len(liste), "more": mehr, "count": len(leute), "persons": leute}

    @app.get("/api/v1/overview/persons/{person}", tags=["Auswertungen"], summary="Eine Person mit ihren Gruppen",
             openapi_extra={"x-eduksx": {"id": "overview-person", "personendaten": True}})
    def person_lesen(person: str = Pfad(..., pattern=KENNUNG, description="E-Mail (UPN) oder Objekt-ID", examples=["lea.muster@sekbuelach.example"])) -> dict:
        u = fa.holen("GET", f"/users/{teil(person)}", "/users/{id}", abfrage={"$select": FELDER}, fehlt_ok=True)
        if not isinstance(u, dict):
            raise HTTPException(404, "Diese Person gibt es in Entra nicht")
        gruppen, _ = alle_seiten(f"/users/{teil(person)}/memberOf", "/users/{id}/memberOf", {"$select": "id,displayName", "$top": 999}, 5000)
        return {**_person(u), "groups": [{"id": g.get("id"), "name": g.get("displayName")} for g in gruppen]}

    @app.get("/api/v1/overview/tenant", tags=["Auswertungen"], summary="Mandant mit Anzahl Benutzer und Gruppen",
             openapi_extra={"x-eduksx": {"id": "overview-tenant"}})
    def mandant() -> dict:
        def zahl(pfad: str) -> int | None:
            try:
                text = fa.holen("GET", pfad, kopfzeilen={**KONSISTENZ, "accept": "text/plain"}, roh=True).strip("\ufeff \r\n")
            except HTTPException:  # für die Zählung fehlt die Berechtigung
                return None
            return int(text) if text.isdigit() else None
        org = next(iter(saetze(fa.holen("GET", "/organization"))), {})
        return {"id": org.get("id"), "name": org.get("displayName"), "users": zahl("/users/$count"), "groups": zahl("/groups/$count")}

    @app.post("/api/v1/overview/groups/{id}/members", tags=["Auswertungen"], summary="Person per E-Mail in eine Gruppe aufnehmen",
              openapi_extra={"x-eduksx": {"id": "group-add-person", "danger": True, "personendaten": True}})
    def aufnehmen(body: Mitglied, id: str = Pfad(..., pattern=r"^[0-9A-Za-z-]{1,64}$", description="Objekt-ID der Gruppe"),
                  probelauf: bool = Query(False, description="nur Person suchen, nichts ändern")) -> dict:
        if not probelauf:
            fa.schreib_check()
        u = fa.holen("GET", f"/users/{teil(body.person)}", "/users/{id}", abfrage={"$select": "id"}, fehlt_ok=True)
        if not isinstance(u, dict) or not isinstance(u.get("id"), str):
            raise HTTPException(404, "Diese Person gibt es in Entra nicht")
        if probelauf:
            return {"probelauf": True, "user_id": u["id"], "hinzugefuegt": False}
        try:
            fa.holen("POST", f"/groups/{teil(id)}/members/$ref", "/groups/{id}/members/$ref",
                     body={"@odata.id": f"{fa.client().v.base_url.rstrip('/')}/directoryObjects/{u['id']}"})
        except HTTPException as f:
            if f.status_code == 400 and "already exist" in str(f.detail):
                return {"probelauf": False, "user_id": u["id"], "hinzugefuegt": False, "bereits_mitglied": True}
            if f.status_code == 403:
                raise HTTPException(403, "Microsoft Graph lehnt ab: Berechtigung GroupMember.ReadWrite.All prüfen") from None
            raise
        return {"probelauf": False, "user_id": u["id"], "hinzugefuegt": True, "bereits_mitglied": False}
