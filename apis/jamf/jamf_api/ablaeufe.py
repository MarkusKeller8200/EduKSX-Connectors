"""Abläufe aus mehreren Jamf-Aufrufen, übernommen aus dem Intranet-Plugin: Geräte einer Person, Übersicht der iPads,
Inventar anstossen, iPad zuweisen, Anzahl Geräte."""
from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException, Path as Pfad, Query
from pydantic import BaseModel, ConfigDict, Field

from shared.fremd_api import FremdApi, saetze, teil

THEMEN = [{"name": "Auswertungen", "description": "Geräte einer Person, Übersicht, Anzahl; iPad per Seriennummer zuweisen."}]
IPADS, MACS = "/api/v2/mobile-devices/detail", "/api/v1/computers-inventory"
SERIE = Pfad(..., pattern=r"^[A-Za-z0-9-]{1,40}$", description="Seriennummer", examples=["DMPTEST0001"])


class Zuweisung(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(..., pattern=r"^[^@\s]+@[^@\s]+$", max_length=254, examples=["lea.muster@sekbuelach.example"])
    name: str = Field(..., min_length=1, max_length=200, examples=["Lea Muster"])
    username: str | None = Field(None, max_length=254, description="leer = Teil der E-Mail vor dem @")


def _feld(d: dict, *namen: str) -> Any:
    for n in namen:
        w: Any = d
        for t in n.split("."):
            w = w.get(t) if isinstance(w, dict) else None
        if w not in (None, ""):
            return w
    return None


def rsql(wert: str) -> str:
    return '"' + wert.replace("\\", "\\\\").replace('"', '\\"') + '"'


def einbinden(app: FastAPI, fa: FremdApi) -> None:
    app.openapi_tags = [*(app.openapi_tags or []), *THEMEN]

    def seiten(pfad: str, abschnitte: tuple[str, ...], filter_: str, sortierung: str, hoechstens: int) -> list[dict]:
        aus: list[dict] = []
        for seite in range(1000):
            abfrage = [("section", a) for a in abschnitte] + [("page", seite), ("page-size", 100), ("sort", sortierung)]
            d = fa.holen("GET", pfad, abfrage=abfrage + ([("filter", filter_)] if filter_ else []))
            zeilen = saetze(d)
            aus += zeilen
            if not zeilen or len(aus) >= min(hoechstens, int((d or {}).get("totalCount") or 0)):
                break
        return aus[:hoechstens]

    def ipads(filter_: str = "", hoechstens: int = 200) -> list[dict]:
        return [{"type": "iPad", "id": str(_feld(d, "mobileDeviceId", "id") or ""), "management_id": _feld(d, "managementId", "general.managementId"),
                 "name": _feld(d, "general.displayName", "name"), "serial": _feld(d, "hardware.serialNumber", "serialNumber"),
                 "user": _feld(d, "userAndLocation.realName", "userAndLocation.username"), "os": _feld(d, "general.osVersion"),
                 "last": _feld(d, "general.lastInventoryUpdateDate"), "managed": _feld(d, "general.managed")}
                for d in seiten(IPADS, ("GENERAL", "HARDWARE", "USER_AND_LOCATION"), filter_, "displayName:asc", hoechstens)]

    def macs(filter_: str = "", hoechstens: int = 200) -> list[dict]:
        return [{"type": "Mac", "id": str(d.get("id") or ""), "management_id": _feld(d, "general.managementId"),
                 "name": _feld(d, "general.name"), "serial": _feld(d, "hardware.serialNumber"),
                 "user": _feld(d, "userAndLocation.realname", "userAndLocation.username"), "os": _feld(d, "operatingSystem.version"),
                 "last": _feld(d, "general.lastContactTime", "general.reportDate"), "managed": _feld(d, "general.remoteManagement.managed")}
                for d in seiten(MACS, ("GENERAL", "HARDWARE", "OPERATING_SYSTEM", "USER_AND_LOCATION"), filter_, "general.name:asc", hoechstens)]

    def nach_serie(serie: str) -> dict:
        treffer = ipads("serialNumber==" + rsql(serie))
        if not treffer:
            raise HTTPException(404, "Kein iPad mit dieser Seriennummer in Jamf")
        return treffer[0]

    @app.get("/api/v1/overview/persons/{person}/devices", tags=["Auswertungen"], summary="Geräte einer Person (iPads und Macs)",
             openapi_extra={"x-eduksx": {"id": "person-devices", "personendaten": True, "note": "Zum Beispiel beim Austritt: Was ist noch zugewiesen?"}})
    def geraete(person: str = Pfad(..., max_length=254, description="E-Mail oder Benutzername in Jamf", examples=["lea.muster@sekbuelach.example"])) -> dict:
        mail, wert = "@" in person, rsql(person)
        liste = ipads(("emailAddress==" if mail else "username==") + wert) + macs(("userAndLocation.email==" if mail else "userAndLocation.username==") + wert)
        return {"count": len(liste), "devices": liste}

    @app.get("/api/v1/overview/mobile-devices", tags=["Auswertungen"], summary="Übersicht der iPads (alle Seiten)",
             openapi_extra={"x-eduksx": {"id": "overview-mobile-devices", "personendaten": True}})
    def uebersicht(filter: str = Query("", max_length=1000, description="RSQL-Filter von Jamf", examples=["managed==true"]),
                   limit: int = Query(500, ge=1, le=5000, description="höchstens so viele Geräte")) -> dict:
        liste = ipads(filter.strip(), limit)
        return {"count": len(liste), "devices": liste}

    @app.get("/api/v1/overview/counts", tags=["Auswertungen"], summary="Anzahl iPads, verwaltete iPads und Macs",
             openapi_extra={"x-eduksx": {"id": "overview-counts"}})
    def anzahl() -> dict:
        def zahl(pfad: str, filter_: str = "") -> int | None:
            d = fa.holen("GET", pfad, abfrage={"page-size": 1, **({"filter": filter_} if filter_ else {})})
            return d.get("totalCount") if isinstance(d, dict) else None
        return {"mobile_devices": zahl(IPADS), "managed_mobile_devices": zahl(IPADS, "managed==true"), "computers": zahl(MACS)}

    @app.post("/api/v1/overview/mobile-devices/{serial}/refresh", tags=["Auswertungen"], summary="Inventar eines iPads neu abfragen",
              openapi_extra={"x-eduksx": {"id": "mobile-device-refresh", "danger": True, "note": "Neue Daten erscheinen, sobald das Gerät sich meldet."}})
    def auffrischen(serial: str = SERIE, probelauf: bool = Query(False, description="nur suchen, nichts senden")) -> dict:
        if not probelauf:
            fa.schreib_check()
        g = nach_serie(serial)
        if not g["management_id"]:
            raise HTTPException(409, "Jamf nennt keine managementId; ist das Gerät verwaltet?")
        if not probelauf:
            fa.holen("POST", "/api/v2/mdm/commands", body={"clientData": [{"managementId": g["management_id"]}],
                                                           "commandData": {"commandType": "DEVICE_INFORMATION"}})
        return {"probelauf": probelauf, "gesendet": not probelauf, "device": {"id": g["id"], "name": g["name"]}}

    @app.put("/api/v1/overview/mobile-devices/{serial}/user", tags=["Auswertungen"], summary="iPad einer Person zuweisen",
             openapi_extra={"x-eduksx": {"id": "mobile-device-assign", "danger": True, "personendaten": True,
                                         "note": "Ob es die Person gibt, prüft der Abnehmer; Jamf nimmt jede Angabe an."}})
    def zuweisen(body: Zuweisung, serial: str = SERIE, probelauf: bool = Query(False, description="nur Plan zeigen, nichts ändern")) -> dict:
        if not probelauf:
            fa.schreib_check()
        g = nach_serie(serial)
        ort = {"username": body.username or body.email.partition("@")[0], "realName": body.name, "emailAddress": body.email}
        if not probelauf:
            fa.holen("PATCH", f"/api/v2/mobile-devices/{teil(g['id'])}", "/api/v2/mobile-devices/{id}", body={"location": ort})
        return {"probelauf": probelauf, "geaendert": not probelauf, "device": {"id": g["id"], "name": g["name"]}, "vorher": g["user"], "location": ort}
