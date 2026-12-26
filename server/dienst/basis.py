"""Basisdienste (Modus «normal»): gleiche Aufrufe für alle Fremdsysteme, mit einheitlichen Feldern.

Je Connector steht in ``DIENSTE``, welche Dienste es gibt. Jeder Dienst ruft die eingebundene API über ``Rufer`` auf;
Rechte, Prüfungen und Fehler sind damit dieselben wie im Modus «erweitert». Was ein System nicht kann, fehlt hier und
ergibt ``501``. Ausgegeben werden nur die Felder, die ein Dienst nennt, nie der ganze Datensatz.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import secrets
from collections.abc import Awaitable, Callable, Iterable
from typing import Any
from urllib.parse import parse_qs, urlsplit

from pydantic import BaseModel, ConfigDict, Field

from shared.ausgehend import objekt

from .intern import Antwort, Rufer, teil
from .kante import Abgewiesen

HOECHSTENS = 5000


# ----------------------------------------------------------------------------------------------- Eingaben
class PersonNeu(BaseModel):
    """Neue Person; welche Angaben nötig sind, nennt ``GET /api/v1/services``."""
    model_config = ConfigDict(extra="forbid")
    vorname: str = Field(..., min_length=1, max_length=100, examples=["Lea"])
    nachname: str = Field(..., min_length=1, max_length=100, examples=["Muster"])
    art: str = Field("person", pattern=r"^(person|schueler|mitarbeitende)$", description="person, schueler, mitarbeitende")
    email: str | None = Field(None, max_length=254, examples=["lea.muster@schule.example"])
    geschlecht: str | None = Field(None, pattern=r"^[wmd]$", description="w, m oder d (Escola)")
    schulhaus: str | None = Field(None, max_length=100, description="Escola")
    klasse_id: int | None = Field(None, description="Escola, nur Schüler:innen")
    rolle: str | None = Field(None, max_length=60, description="Escola, z. B. lehrperson")
    fremdkey: str | None = Field(None, max_length=100, description="Schlüssel im Quellsystem (CMI)")
    abteilung: str | None = Field(None, max_length=60, description="Nummer der Abteilung (ClickTime)")
    nummer: int | None = Field(None, description="Personalnummer (ClickTime)")
    startpasswort: str | None = Field(None, max_length=128, description="Entra; leer = der Dienst erzeugt eines")
    organisation: str | None = Field(None, max_length=60, description="Organisations-ID (LMVZ)")
    trotz_duplikat: bool = Field(False, description="auch anlegen, wenn Escola mögliche Duplikate meldet")


class Datei(BaseModel):
    name: str
    art: str
    inhalt: bytes


# ----------------------------------------------------------------------------------------------- Hilfen
def _feld(e: Any, *namen: str) -> Any:
    for n in namen:
        w: Any = e
        for t in n.split("."):
            w = w.get(t) if isinstance(w, dict) else None
        if w not in (None, "", [], {}):
            return w
    return None


def _liste(d: Any) -> list[dict]:
    """Liste aus einer Antwort, deren Hülle je System anders heisst."""
    if isinstance(d, dict):
        for k in ("value", "results", "data", "items", "content", "dokumente", "letters", "elements", "benutzer", "users"):
            if isinstance(d.get(k), list):
                d = d[k]
                break
        else:
            d = next((v for v in d.values() if isinstance(v, list) and v and isinstance(v[0], dict)), [])
    return [x for x in d or [] if isinstance(x, dict)]


def _text(v: Any) -> str | None:
    if isinstance(v, dict):
        v = _feld(v, "name", "displayName", "bezeichnung", "text", "value")
    return None if v is None or isinstance(v, (dict, list)) else str(v)


def _person(e: dict, art: str | None = None) -> dict:
    vorname = _text(_feld(e, "vorname", "first_name", "firstName", "firstname", "givenName", "person.vorname"))
    nachname = _text(_feld(e, "nachname", "last_name", "lastName", "lastname", "surname", "name", "person.name"))
    anzeige = _text(_feld(e, "displayName", "full_name", "fullName", "display_name")) \
        or " ".join(t for t in (nachname, vorname) if t)
    aktiv = _feld(e, "aktiv", "active", "accountEnabled", "enabled")
    if aktiv is None and isinstance(_text(e.get("inaktiv")), str):
        aktiv = not e["inaktiv"]
    if aktiv is None:
        for k in ("aktiv", "active", "accountEnabled", "enabled"):
            if e.get(k) is False:
                aktiv = False
    return {"id": _text(_feld(e, "id", "guid", "employee_no", "personId", "userId", "ulmUserId", "person_id")),
            "vorname": vorname, "nachname": nachname, "anzeige": anzeige or None,
            "email": _text(_feld(e, "email", "mail", "userPrincipalName", "emailAddress", "schulmail", "email2")),
            "gruppe": _text(_feld(e, "klasse", "department", "department_number", "abteilung")),
            "art": art, "aktiv": aktiv if isinstance(aktiv, bool) else None}


def _gruppe(e: dict) -> dict:
    return {"id": _text(_feld(e, "id", "guid", "department_number", "number", "tagId", "nr")),
            "name": _text(_feld(e, "name", "displayName", "titel", "bezeichnung", "department_name", "label", "description")),
            "art": _text(_feld(e, "typ", "type")), "ort": _text(_feld(e, "schulhaus", "standort"))}


def _dokument(e: dict, ordner: str | None = None) -> dict:
    name = _text(_feld(e, "titel", "displayName", "documentName", "name", "fileName", "title", "subject"))
    endung = _text(e.get("extension"))
    return {"id": _text(_feld(e, "folderFileId", "id", "guid", "dokument_id", "letterId", "letter-id", "letter_id")),
            "name": f"{name}.{endung}" if name and endung else name, "ordner": _text(e.get("ordner")) or ordner,
            "datum": _text(_feld(e, "dokumentdatum", "erstellt", "createdAt", "created_at", "receivedDate", "date")),
            "status": _text(_feld(e, "status", "readStatus", "read-status"))}


def _geraet(e: dict) -> dict:
    return {"id": _text(_feld(e, "mobileDeviceId", "id", "inventorynumber")),
            "name": _text(_feld(e, "general.displayName", "general.name", "displayName", "name")),
            "seriennummer": _text(_feld(e, "hardware.serialNumber", "serialNumber", "serialnumber", "serial_number")),
            "modell": _text(_feld(e, "hardware.model", "model", "deviceType", "hwtype", "type")),
            "inventarnummer": _text(_feld(e, "inventorynumber", "general.assetTag")),
            "zuletzt": _text(_feld(e, "general.lastInventoryUpdateDate", "general.lastContactTime", "general.reportDate"))}


def _filtern(zeilen: Iterable[dict], q: str | None) -> list[dict]:
    worte = (q or "").lower().split()
    return [z for z in zeilen
            if all(w in " ".join(str(v) for v in z.values() if isinstance(v, str)).lower() for w in worte)]


def _pflicht(p: PersonNeu, *namen: str) -> None:
    fehlt = [n for n in namen if getattr(p, n) in (None, "")]
    if fehlt:
        raise Abgewiesen(400, "Für dieses System fehlen: " + ", ".join(fehlt))


def _angelegt(e: Any, p: PersonNeu, probelauf: bool, **mehr: Any) -> dict:
    d = _feld(e, "person", "kontakt") if isinstance(e, dict) else None
    d = d if isinstance(d, dict) else e if isinstance(e, dict) else {}
    kennung = _text(_feld(d, "id", "guid", "employee_no", "person_id", "personId", "member.id"))
    return {"probelauf": probelauf, "angelegt": not probelauf, "id": None if probelauf else kennung,
            "vorname": p.vorname, "nachname": p.nachname, **mehr}


def _darf_schreiben(r: Rufer) -> None:
    if "schreiben" not in r.s.rechte:
        raise Abgewiesen(403, "Diese Sitzung darf nur lesen (Recht «schreiben» bei der Anmeldung wählen)")


# ----------------------------------------------------------------------------------------------- Escola
async def _escola_personen(r: Rufer, q: str | None, art: str | None) -> list[dict]:
    aus: list[dict] = []
    if art in (None, "schueler"):
        aus += [_person(e, "schueler") for e in _liste(await r.json("GET", "/api/v1/students"))]
    if art != "schueler":
        bekannt = {p["id"] for p in aus}
        rolle = {"rolle": "lehrperson"} if art == "mitarbeitende" else None
        aus += [p for e in _liste(await r.json("GET", "/api/v1/persons", rolle))
                if (p := _person(e, art or "person"))["id"] not in bekannt]
    return _filtern(aus, q)


async def _escola_personen_alles(r: Rufer, zeilen: list[dict]) -> list[dict]:
    """Modus «alles»: zu jeder Zeile der einfachen Liste sämtliche Daten; eine fehlerhafte Person hält die übrigen nicht auf."""
    aus = []
    for z in zeilen:
        try:
            d = await r.json("GET", f"/api/v1/persons/{teil(z['id'])}/complete")
        except Antwort as e:
            if e.status in (401, 403, 503):  # Sitzung beendet: gilt für alle, nicht nur für diese Person
                raise
            meldung = e.inhalt.get("detail") if isinstance(e.inhalt, dict) else None
            aus.append({**z, "alles": None, "fehler": str(meldung or "Die Person liess sich nicht lesen")})
            continue
        email = _text(_feld(d, "felder.email", "felder.email_privat"))
        aus.append({**z, "email": email, "alles": {k: v for k, v in d.items() if k != "felder"}})
    return aus


async def _escola_person_neu(r: Rufer, p: PersonNeu, probelauf: bool) -> dict:
    _pflicht(p, "geschlecht", "schulhaus")
    if p.art != "schueler":
        _pflicht(p, "rolle")
    body: dict[str, Any] = {"nachname": p.nachname, "vorname": p.vorname, "geschlecht": p.geschlecht,
                            "schulhaus": p.schulhaus, "trotz_duplikat": p.trotz_duplikat}
    if p.art == "schueler":
        body["klasse_id"] = p.klasse_id
        pfad = "/api/v1/students"
    else:
        body["rolle"] = p.rolle
        pfad = "/api/v1/persons"
    if probelauf:  # diese Endpunkte kennen keinen Probelauf: nur die Eingaben prüfen
        return _angelegt({}, p, True, hinweis="Eingaben vollständig. Duplikate prüft Escola erst beim Anlegen.")
    return _angelegt(await r.json("POST", pfad, body=body), p, False)


async def _escola_gruppen(r: Rufer, q: str | None) -> list[dict]:
    return _filtern([_gruppe(e) for e in _liste(await r.json("GET", "/api/v1/classes"))], q)


async def _escola_mitglieder(r: Rufer, gruppe: str) -> list[dict]:
    if not gruppe.isdigit():
        raise Abgewiesen(400, "Ungültige Kennung")
    return [_person(e, "schueler") for e in _liste(await r.json("GET", "/api/v1/students", {"klasse_id": gruppe}))]


async def _escola_dokumente(r: Rufer, person: str | None, ordner: str | None) -> dict:
    d = await r.json("GET", f"/api/v1/students/{teil(person)}/documents", {"ordner_id": ordner})
    pfad = " / ".join(str(x) for x in d.get("pfad") or [])
    return {"ordner": {"id": _text(d.get("id")), "name": d.get("name"), "pfad": pfad},
            "unterordner": [{"id": _text(u.get("id")), "name": u.get("name")} for u in d.get("unterordner") or []],
            "dokumente": [_dokument(f, pfad) for f in d.get("dateien") or []]}


async def _escola_datei(r: Rufer, dokument: str, person: str | None) -> tuple[bytes, str, str]:
    return await r.datei(f"/api/v1/students/{teil(person)}/documents/{teil(dokument)}")


async def _escola_ablegen(r: Rufer, d: Datei, person: str | None, ordner: str | None, titel: str | None,
                          probelauf: bool) -> dict:
    if not ordner:
        ordner = (await _escola_dokumente(r, person, None))["ordner"]["id"]
    e = await r.json("POST", f"/api/v1/students/{teil(person)}/documents/{teil(ordner)}",
                     {"dateiname": d.name, "probelauf": probelauf}, inhalt=d.inhalt, art=d.art)
    return {"id": _text(e.get("datei_id")), "ordner": e.get("ordner"), "name": e.get("datei")}


# ----------------------------------------------------------------------------------------------- CMI
async def _cmi_personen(r: Rufer, q: str | None, art: str | None) -> list[dict]:
    if not q or len(q.strip()) < 2:
        raise Abgewiesen(400, "CMI: Bitte einen Nachnamen angeben (q)")
    name, _, vorname = q.strip().partition(" ")
    frage = {"email": q.strip()} if "@" in q else {"name": name, "vorname": vorname.strip()}
    return [_person(e, art) for e in _liste(await r.json("GET", "/api/v1/contacts", frage))]


async def _cmi_person_neu(r: Rufer, p: PersonNeu, probelauf: bool) -> dict:
    _pflicht(p, "fremdkey")
    e = await r.json("POST", "/api/v1/contacts", {"probelauf": probelauf}, {
        "fremdkey": p.fremdkey, "name": p.nachname, "vorname": p.vorname, "email": p.email, "subjektart": "Natürlich"})
    return _angelegt(e, p, probelauf)


async def _cmi_gruppen(r: Rufer, q: str | None) -> list[dict]:
    return _filtern([_gruppe({**e, "typ": "Klassendossier"}) for e in _liste(await r.json("GET", "/api/v1/classes"))], q)


async def _cmi_mitglieder(r: Rufer, gruppe: str) -> list[dict]:
    """``id`` ist das Lernendendossier: Damit lassen sich die Dokumente der Schüler:in gleich auflisten."""
    return [{**_person({**e, "id": e.get("lernendendossier")}, "schueler"), "gruppe": _text(e.get("klassenstufe"))}
            for e in _liste(await r.json("GET", f"/api/v1/classes/{teil(gruppe)}/students"))]


async def _cmi_dossiers(r: Rufer, kontakt: str | None) -> list[dict]:
    """Dossiers eines Kontakts. Leer, wenn die GUID kein Kontakt ist (z. B. selbst ein Dossier)."""
    try:
        zeilen = _liste(await r.json("GET", f"/api/v1/contacts/{teil(kontakt)}/dossiers"))
    except Antwort as e:
        if e.status == 404:
            return []
        raise
    dossiers = {z["dossier_guid"]: _text(_feld(z, "dossiertitel", "dossiertyp")) or "Dossier"
                for z in zeilen if z.get("dossier_guid")}
    return [{"id": g, "name": n} for g, n in dossiers.items()]


async def _cmi_dokumente(r: Rufer, person: str | None, ordner: str | None) -> dict:
    """``person`` ist die GUID eines Dossiers oder eines Kontakts. Bei einem Kontakt mit mehreren Dossiers kommen
    diese als ``unterordner`` zurück; ``ordner`` wählt dann das Dossier."""
    dossier = ordner or person
    fehler: Antwort | None = None
    try:
        zeilen = _liste(await r.json("GET", f"/api/v1/dossiers/{teil(dossier)}/documents"))
    except Antwort as e:
        if e.status != 404 or ordner:
            raise
        zeilen, fehler = [], e
    unterordner: list[dict] = []
    if not zeilen and not ordner:  # leer oder unbekannt: vielleicht die GUID eines Kontakts
        gefunden = await _cmi_dossiers(r, person)
        if len(gefunden) == 1:
            return {**await _cmi_dokumente(r, person, gefunden[0]["id"]), "ordner": {**gefunden[0], "pfad": gefunden[0]["name"]}}
        if fehler and not gefunden:
            raise fehler
        unterordner = gefunden
    return {"ordner": {"id": None if unterordner else dossier, "name": None, "pfad": ""}, "unterordner": unterordner,
            "dokumente": [_dokument(e) for e in zeilen]}


async def _cmi_datei(r: Rufer, dokument: str, person: str | None) -> tuple[bytes, str, str]:
    return await r.datei(f"/api/v1/documents/{teil(dokument)}/content")


def _multipart(datei: Datei, felder: dict[str, str | None]) -> tuple[bytes, str]:
    grenze = "eduksx" + secrets.token_hex(12)
    teile = []
    for k, v in felder.items():
        if v:
            teile.append(f'--{grenze}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    name = re.sub(r'[\r\n"\\]', "_", datei.name)
    art = re.sub(r"[^\w/+.;=-]", "", datei.art) or "application/octet-stream"
    teile.append(f'--{grenze}\r\nContent-Disposition: form-data; name="datei"; filename="{name}"\r\n'
                 f"Content-Type: {art}\r\n\r\n".encode() + datei.inhalt + b"\r\n")
    return b"".join(teile) + f"--{grenze}--\r\n".encode(), f"multipart/form-data; boundary={grenze}"


async def _cmi_ablegen(r: Rufer, d: Datei, person: str | None, ordner: str | None, titel: str | None,
                       probelauf: bool) -> dict:
    dossiers = await _cmi_dossiers(r, person)
    if len(dossiers) > 1:
        raise Abgewiesen(409, "Dieser Kontakt hat mehrere Dossiers, bitte die GUID des Dossiers als «person» angeben: "
                         + ", ".join(f"{d['name']} ({d['id']})" for d in dossiers))
    dossier = dossiers[0]["id"] if dossiers else person
    guid = ordner if ordner and re.fullmatch(r"[0-9a-fA-F-]{36}", ordner) else None
    inhalt, art = _multipart(d, {"titel": titel, "ordner_guid": guid, "ordner": None if guid else ordner})
    e = await r.json("POST", f"/api/v1/dossiers/{teil(dossier)}/documents", {"probelauf": probelauf}, None, inhalt, art)
    return {"id": _text(_feld(e, "guid", "dokument.guid", "id")), "name": titel or d.name,
            "ordner": dossiers[0]["name"] if dossiers else None}


# ----------------------------------------------------------------------------------------------- übrige Systeme
async def _slplaner_personen(r: Rufer, q: str | None, art: str | None) -> list[dict]:
    return _filtern([_person(e, "mitarbeitende") for e in _liste(await r.json("GET", "/api/v1/persons"))], q)


async def _slplaner_dokumente(r: Rufer, person: str | None, ordner: str | None) -> dict:
    return {"dokumente": [_dokument(e) for e in _liste(await r.json("GET", f"/api/v1/persons/{teil(person)}/documents"))]}


async def _slplaner_datei(r: Rufer, dokument: str, person: str | None) -> tuple[bytes, str, str]:
    return await r.datei(f"/api/v1/documents/{teil(dokument)}/pdf")


async def _entra_seiten(r: Rufer, pfad: str, abfrage: dict[str, Any]) -> list[dict]:
    aus: list[dict] = []
    marke = None
    for _ in range(10):
        d = await r.json("GET", pfad, {**abfrage, "$top": 999, **({"$skiptoken": marke} if marke else {})})
        aus += _liste(d)
        marke = parse_qs(urlsplit(str(objekt(d).get("@odata.nextLink") or "")).query).get("$skiptoken", [None])[0]
        if not marke or len(aus) >= HOECHSTENS:
            break
    return aus


_ENTRA_FELDER = "id,displayName,givenName,surname,mail,userPrincipalName,department,accountEnabled"


async def _entra_personen(r: Rufer, q: str | None, art: str | None) -> list[dict]:
    return _filtern([_person(e, art) for e in await _entra_seiten(r, "/api/v1/users", {"$select": _ENTRA_FELDER})], q)


def _passwort() -> str:
    zeichen = "abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "-".join("".join(secrets.choice(zeichen) for _ in range(5)) for _ in range(4)) + "!2Aa"


async def _entra_person_neu(r: Rufer, p: PersonNeu, probelauf: bool) -> dict:
    _pflicht(p, "email")
    erzeugt = p.startpasswort or _passwort()
    lokal = str(p.email).partition("@")[0]
    e = await r.json("POST", "/api/v1/users", {"probelauf": probelauf}, {
        "accountEnabled": True, "displayName": f"{p.vorname} {p.nachname}", "givenName": p.vorname,
        "surname": p.nachname, "mailNickname": re.sub(r"[^A-Za-z0-9._-]", "", lokal) or "person",
        "userPrincipalName": p.email,
        "passwordProfile": {"forceChangePasswordNextSignIn": True, "password": erzeugt}})
    mehr = {} if probelauf or p.startpasswort else {"startpasswort": erzeugt}
    return _angelegt(e, p, probelauf, **mehr)


async def _entra_gruppen(r: Rufer, q: str | None) -> list[dict]:
    return _filtern([_gruppe(e) for e in await _entra_seiten(r, "/api/v1/groups", {})], q)


async def _entra_mitglieder(r: Rufer, gruppe: str) -> list[dict]:
    return [_person(e) for e in await _entra_seiten(r, f"/api/v1/groups/{teil(gruppe)}/members",
                                                    {"$select": _ENTRA_FELDER})]


async def _clicktime_personen(r: Rufer, q: str | None, art: str | None) -> list[dict]:
    return _filtern([_person(e, "mitarbeitende") for e in _liste(await r.json("GET", "/api/v1/employees"))], q)


async def _clicktime_person_neu(r: Rufer, p: PersonNeu, probelauf: bool) -> dict:
    _pflicht(p, "nummer", "email", "abteilung")
    e = await r.json("POST", "/api/v1/employees", {"probelauf": probelauf}, [{
        "employee_no": p.nummer, "first_name": p.vorname, "last_name": p.nachname, "email": p.email,
        "username": p.email, "department_number": p.abteilung}])
    for x in e if isinstance(e, list) else [e]:  # Sammelaufruf: ein Fehler kann auch in einer Antwort mit 200 stehen
        if isinstance(x, dict) and _feld(x, "error", "errors"):
            raise Abgewiesen(409, "ClickTime hat die Person nicht angelegt, bitte die Angaben prüfen")
    return {**_angelegt({}, p, probelauf), "id": None if probelauf else str(p.nummer)}


async def _clicktime_gruppen(r: Rufer, q: str | None) -> list[dict]:
    return _filtern([_gruppe(e) for e in _liste(await r.json("GET", "/api/v1/departments"))], q)


async def _inventory_personen(r: Rufer, q: str | None, art: str | None) -> list[dict]:
    return _filtern([_person(e, art) for e in _liste(await r.json("GET", "/api/v1/users", {"search": q}))], None)


async def _inventory_geraete(r: Rufer, q: str | None) -> list[dict]:
    return [_geraet(e) for e in _liste(await r.json("GET", "/api/v1/hardware", {"search": q, "per_page": 500}))]


async def _jamf_geraete(r: Rufer, q: str | None) -> list[dict]:
    aus: list[dict] = []
    for pfad in ("/api/v1/mobile-devices", "/api/v1/computers"):
        for seite in range(20):
            d = await r.json("GET", pfad, [("section", "GENERAL|HARDWARE"), ("page", seite), ("page-size", 200)])
            neu = _liste(d)
            aus += [{**_geraet(e), "art": "Computer" if pfad.endswith("computers") else "Mobilgerät"} for e in neu]
            if len(neu) < 200:
                break
    return _filtern(aus, q)


def _org(wert: str | None) -> str:
    if not wert or not wert.isdigit():
        raise Abgewiesen(400, "LMVZ: Bitte die Organisations-ID angeben (organisation)")
    return wert


async def _lmvz_personen(r: Rufer, q: str | None, art: str | None, organisation: str | None = None) -> list[dict]:
    return _filtern([_person(e, art) for e in _liste(await r.json(
        "GET", f"/api/v1/digital/school/{_org(organisation)}/users", {"size": 2000}))], q)


async def _lmvz_gruppen(r: Rufer, q: str | None, organisation: str | None = None) -> list[dict]:
    d = await r.json("POST", "/api/v1/digital/groups", None, {
        "tagFilterData": {"organizationId": int(_org(organisation))},
        "orderAndPage": {"sorting": [], "offset": 0, "limit": 500}})
    return _filtern([_gruppe(e) for e in _liste(d)], q)


async def _lmvz_person_neu(r: Rufer, p: PersonNeu, probelauf: bool) -> dict:
    _pflicht(p, "email", "organisation")
    e = await r.json("POST", f"/api/v1/digital/school/{_org(p.organisation)}/users", {"probelauf": probelauf}, {
        "orgRole": "", "firstName": p.vorname, "lastName": p.nachname, "userName": p.email, "email": p.email,
        "student": p.art == "schueler", "passwordSelfManaged": False, "mailConfirmed": False, "idpAlias": "",
        "validateUniqueMail": True, "simplifiedLogin": True})
    return _angelegt(e, p, probelauf)


async def _epost_dokumente(r: Rufer, person: str | None, ordner: str | None) -> dict:
    return {"dokumente": [_dokument(e) for e in _liste(await r.json(
        "GET", "/api/v1/letters", {"limit": 100, "letter-folder": ordner}))]}


async def _epost_datei(r: Rufer, dokument: str, person: str | None) -> tuple[bytes, str, str]:
    return await r.datei(f"/api/v1/letters/{teil(dokument)}/content")


async def _deepsign_dokumente(r: Rufer, person: str | None, ordner: str | None) -> dict:
    return {"dokumente": [_dokument(e) for e in _liste(await r.json("GET", "/api/v1/documents", {"limit": 100}))]}


async def _deepsign_datei(r: Rufer, dokument: str, person: str | None) -> tuple[bytes, str, str]:
    return await r.datei(f"/api/v1/documents/{teil(dokument)}/signed")


def _deepsign_titel(dateiname: str) -> str:
    """Titel aus dem Dateinamen; Deepsign verlangt mindestens drei Zeichen."""
    ohne = re.sub(r"\.pdf$", "", dateiname, flags=re.I).strip()
    return ohne if len(ohne) >= 3 else f"Dokument {ohne}".strip()


async def _deepsign_ablegen(r: Rufer, d: Datei, person: str | None, ordner: str | None, titel: str | None,
                            probelauf: bool) -> dict:
    """Entwurf zur Unterschrift; ``person`` = E-Mail der unterzeichnenden Person. Gestartet wird nichts."""
    if not person or "@" not in person:
        raise Abgewiesen(400, "Deepsign: Bitte die E-Mail der unterzeichnenden Person angeben (person)")
    auftrag = json.dumps({"titel": titel or _deepsign_titel(d.name),
                          "unterzeichnende": [{"email": person}], "starten": False}, ensure_ascii=False)
    inhalt, art = _multipart(d, {"auftrag": auftrag})
    e = await r.json("POST", "/api/v1/documents", {"probelauf": probelauf}, None, inhalt, art)
    return {"id": _text(e.get("dokument_id")), "name": e.get("titel"), "status": "entwurf"}


# ----------------------------------------------------------------------------------------------- Confluence
def _cql(wert: str) -> str:
    return re.sub(r'["\\\\]', " ", wert).strip()


async def _confluence_seiten(r: Rufer, pfad: str, abfrage: dict[str, Any]) -> list[dict]:
    """Alle Einträge einer Liste der REST-API v2 (Marke der nächsten Seite in ``_links.next``)."""
    aus: list[dict] = []
    marke = None
    for _ in range(20):
        d = await r.json("GET", pfad, {**abfrage, "limit": 250, "cursor": marke})
        aus += _liste(d)
        marke = parse_qs(urlsplit(str(_feld(d, "_links.next") or "")).query).get("cursor", [None])[0]
        if not marke or len(aus) >= HOECHSTENS:
            break
    return aus


async def _confluence_reihe(r: Rufer, pfad: str, abfrage: dict[str, Any]) -> list[dict]:
    """Alle Einträge einer Liste der REST-API v1 (``start`` und ``limit``)."""
    aus: list[dict] = []
    for _ in range(50):
        d = await r.json("GET", pfad, {**abfrage, "start": len(aus), "limit": 100})
        neu = _liste(d)
        aus += neu
        if not neu or not _feld(d, "_links.next") or len(aus) >= HOECHSTENS:
            break
    return aus


def _confluence_person(e: dict) -> dict:
    e = e["user"] if isinstance(e.get("user"), dict) else e
    return {**_person({"displayName": _feld(e, "displayName", "publicName"), "email": e.get("email")}),
            "id": _text(e.get("accountId"))}


async def _confluence_personen(r: Rufer, q: str | None, art: str | None) -> list[dict]:
    cql = f'user.fullname~"{_cql(q)}"' if q and _cql(q) else "type=user"
    return [_confluence_person(e) for e in await _confluence_reihe(r, "/api/v1/users/search", {"cql": cql})]


async def _confluence_gruppen(r: Rufer, q: str | None) -> list[dict]:
    return _filtern([_gruppe(e) for e in await _confluence_reihe(r, "/api/v1/groups", {})], q)


async def _confluence_mitglieder(r: Rufer, gruppe: str) -> list[dict]:
    return [_confluence_person(e) for e in await _confluence_reihe(r, f"/api/v1/groups/{teil(gruppe)}/members", {})]


async def _confluence_dokumente(r: Rufer, person: str | None, ordner: str | None) -> dict:
    """Ohne ``ordner`` die Bereiche, mit ``bereich:<ID>`` dessen oberste Seiten, mit einer Seiten-ID deren Anhänge und
    Unterseiten."""
    if not ordner:
        return {"ordner": {"id": None, "name": "Bereiche", "pfad": ""}, "dokumente": [], "unterordner": [
            {"id": f"bereich:{s.get('id')}", "name": s.get("name")}
            for s in await _confluence_seiten(r, "/api/v1/spaces", {"status": "current"})]}
    def seiten(liste: list[dict]) -> list[dict]:
        return [{"id": _text(s.get("id")), "name": s.get("title")} for s in liste]

    if ordner.startswith("bereich:"):
        bereich = teil(ordner.removeprefix("bereich:"))
        return {"ordner": {"id": ordner, "name": None, "pfad": ""}, "dokumente": [], "unterordner": seiten(
            await _confluence_seiten(r, f"/api/v1/spaces/{bereich}/pages", {"depth": "root", "sort": "title"}))}
    seite = await r.json("GET", f"/api/v1/pages/{teil(ordner)}")
    titel = _text(_feld(seite, "title"))
    return {"ordner": {"id": ordner, "name": titel, "pfad": titel or ""},
            "unterordner": seiten(await _confluence_seiten(r, f"/api/v1/pages/{teil(ordner)}/children", {})),
            "dokumente": [_dokument(e, titel) for e in
                          await _confluence_seiten(r, f"/api/v1/pages/{teil(ordner)}/attachments", {})]}


async def _confluence_datei(r: Rufer, dokument: str, person: str | None) -> tuple[bytes, str, str]:
    d = await r.json("GET", f"/api/v1/attachments/{teil(dokument)}")
    seite = _text(_feld(d, "pageId", "blogPostId"))
    if not seite:
        raise Abgewiesen(404, "Dieser Anhang gehört zu keiner Seite")
    inhalt, art, name = await r.datei(f"/api/v1/pages/{teil(seite)}/attachments/{teil(dokument)}/content")
    titel = re.sub(r"[^\w. ()-]", "_", _text(_feld(d, "title")) or "anhang", flags=re.A)
    return inhalt, art, name or f'attachment; filename="{titel}"'


async def _confluence_ablegen(r: Rufer, d: Datei, person: str | None, ordner: str | None, titel: str | None,
                              probelauf: bool) -> dict:
    if not ordner or not ordner.isdigit():
        raise Abgewiesen(400, "Confluence: Bitte die ID der Seite angeben (ordner)")
    inhalt, art = _multipart(d, {})
    e = await r.json("POST", f"/api/v1/pages/{ordner}/attachments", {"probelauf": probelauf}, None, inhalt, art)
    neu = (_liste(e) or [{}])[0] if not probelauf else {}
    return {"id": _text(neu.get("id")), "name": d.name}


# ----------------------------------------------------------------------------------------------- Nachschlagen
async def _sbb_verbindungen(r: Rufer, **w: Any) -> list[dict]:
    if not w.get("von") or not w.get("nach"):
        raise Abgewiesen(400, "Bitte Start und Ziel angeben (von, nach)")
    d = await r.json("GET", "/api/v1/connections", {"from": w["von"], "to": w["nach"], "date": w.get("datum"),
                                                    "time": w.get("zeit"), "limit": 6})
    return [{"von": _text(_feld(v, "from.station.name")), "ab": _feld(v, "from.departure"),
             "gleis": _feld(v, "from.platform"), "nach": _text(_feld(v, "to.station.name")),
             "an": _feld(v, "to.arrival"), "dauer": v.get("duration"), "umsteigen": v.get("transfers"),
             "linien": v.get("products") or []} for v in objekt(d or {}).get("connections") or []]


async def _ferien(r: Rufer, **w: Any) -> list[dict]:
    jahr = w.get("jahr") or dt.date.today().year
    kanton = str(w.get("kanton") or "ZH").upper()
    if not re.fullmatch(r"[A-Z]{2}", kanton):
        raise Abgewiesen(400, "Kanton: zwei Buchstaben, z. B. ZH")
    frage = {"countryIsoCode": "CH", "subdivisionCode": f"CH-{kanton}", "languageIsoCode": "DE",
             "validFrom": f"{jahr}-01-01", "validTo": f"{jahr}-12-31"}
    aus = []
    for pfad, art in (("/api/v1/school-holidays", "Schulferien"), ("/api/v1/public-holidays", "Feiertag")):
        for e in _liste(await r.json("GET", pfad, frage)):
            namen = e.get("name") or []
            name = next((n.get("text") for n in namen if n.get("language") == "DE"), None) if isinstance(namen, list) else namen
            aus.append({"name": name, "von": e.get("startDate"), "bis": e.get("endDate"), "art": art})
    return sorted(aus, key=lambda z: str(z["von"]))


async def _adressen(r: Rufer, **w: Any) -> list[dict]:
    if not w.get("q"):
        raise Abgewiesen(400, "Bitte einen Suchtext angeben (q)")
    d = await r.json("GET", "/api/v1/search", {"searchText": w["q"], "type": "locations", "origins": "address,zipcode,gg25",
                                               "limit": 20, "sr": "2056"})
    return [{"name": re.sub(r"<[^>]*>", "", str(_feld(e, "attrs.label") or "")), "art": _feld(e, "attrs.origin"),
             "breite": _feld(e, "attrs.lat"), "laenge": _feld(e, "attrs.lon")} for e in _liste(d)]


async def _begriffe(r: Rufer, **w: Any) -> list[dict]:
    return [{"id": _text(_feld(e, "slug", "id")), "name": _text(_feld(e, "display_label", "name")),
             "abkuerzung": _text(_feld(e, "abbreviation", "official_abbreviation")),
             "beschreibung": _text(_feld(e, "short_description", "description")), "url": _text(e.get("url"))}
            for e in _liste(await r.json("GET", "/api/v1/terms", {"q": w.get("q")}))]


# ----------------------------------------------------------------------------------------------- Verzeichnis
Fn = Callable[..., Awaitable[Any]]
DIENSTE: dict[str, dict[str, Fn]] = {
    "escola": {"users.list": _escola_personen, "users.create": _escola_person_neu, "groups.list": _escola_gruppen,
               "groups.members": _escola_mitglieder, "documents.list": _escola_dokumente,
               "documents.download": _escola_datei, "documents.upload": _escola_ablegen},
    "cmi": {"users.list": _cmi_personen, "users.create": _cmi_person_neu, "groups.list": _cmi_gruppen,
            "groups.members": _cmi_mitglieder, "documents.list": _cmi_dokumente, "documents.download": _cmi_datei, "documents.upload": _cmi_ablegen},
    "slplaner": {"users.list": _slplaner_personen, "documents.list": _slplaner_dokumente,
                 "documents.download": _slplaner_datei},
    "entra": {"users.list": _entra_personen, "users.create": _entra_person_neu, "groups.list": _entra_gruppen,
              "groups.members": _entra_mitglieder},
    "clicktime": {"users.list": _clicktime_personen, "users.create": _clicktime_person_neu,
                  "groups.list": _clicktime_gruppen},
    "inventory360": {"users.list": _inventory_personen, "devices.list": _inventory_geraete},
    "jamf": {"devices.list": _jamf_geraete},
    "lmvz": {"users.list": _lmvz_personen, "users.create": _lmvz_person_neu, "groups.list": _lmvz_gruppen},
    "epost": {"documents.list": _epost_dokumente, "documents.download": _epost_datei},
    "deepsign": {"documents.list": _deepsign_dokumente, "documents.download": _deepsign_datei,
                 "documents.upload": _deepsign_ablegen},
    "confluence": {"documents.list": _confluence_dokumente, "documents.download": _confluence_datei,
                   "documents.upload": _confluence_ablegen, "users.list": _confluence_personen,
                   "groups.list": _confluence_gruppen, "groups.members": _confluence_mitglieder},
    "sbb": {"connections.list": _sbb_verbindungen},
    "schulferien": {"holidays.list": _ferien},
    "geoadmin": {"addresses.list": _adressen},
    "glossary": {"terms.list": _begriffe},
    "ida": {},
}
AUFRUFE = {
    "users.list": ("GET", "/api/v1/services/users", "Personen auflisten"),
    "users.create": ("POST", "/api/v1/services/users", "Person anlegen"),
    "groups.list": ("GET", "/api/v1/services/groups", "Klassen und Gruppen auflisten"),
    "groups.members": ("GET", "/api/v1/services/groups/{id}/members", "Mitglieder einer Gruppe"),
    "documents.list": ("GET", "/api/v1/services/documents", "Dokumente auflisten"),
    "documents.download": ("GET", "/api/v1/services/documents/{id}/content", "Dokument herunterladen"),
    "documents.upload": ("POST", "/api/v1/services/documents", "Dokument hochladen"),
    "devices.list": ("GET", "/api/v1/services/devices", "Geräte auflisten"),
    "connections.list": ("GET", "/api/v1/services/connections", "Verbindungen suchen"),
    "holidays.list": ("GET", "/api/v1/services/holidays", "Schulferien und Feiertage"),
    "addresses.list": ("GET", "/api/v1/services/addresses", "Adressen und Orte suchen"),
    "terms.list": ("GET", "/api/v1/services/terms", "Begriffe nachschlagen"),
}
RECHT = {"users.create": ("schreiben",), "documents.list": ("dokumente",), "documents.download": ("dokumente",),
         "documents.upload": ("dokumente", "schreiben")}
PFLICHT: dict[tuple[str, str], tuple[str, ...]] = {
    ("escola", "users.create"): ("geschlecht", "schulhaus", "rolle"), ("cmi", "users.create"): ("fremdkey",),
    ("entra", "users.create"): ("email",), ("clicktime", "users.create"): ("nummer", "email", "abteilung"),
    ("lmvz", "users.create"): ("email", "organisation"), ("lmvz", "users.list"): ("organisation",),
    ("lmvz", "groups.list"): ("organisation",), ("cmi", "users.list"): ("q",),
    ("escola", "documents.list"): ("person",), ("escola", "documents.download"): ("person",),
    ("escola", "documents.upload"): ("person",), ("cmi", "documents.list"): ("person",),
    ("cmi", "documents.upload"): ("person",), ("slplaner", "documents.list"): ("person",),
    ("deepsign", "documents.upload"): ("person",), ("confluence", "documents.upload"): ("ordner",),
    ("geoadmin", "addresses.list"): ("q",),
    ("sbb", "connections.list"): ("von", "nach"),
}
PERSON_HINWEIS = {"escola": "ID der Schüler:in", "cmi": "GUID des Kontakts oder Dossiers", "slplaner": "ID der Person",
                  "deepsign": "E-Mail der unterzeichnenden Person"}


def verzeichnis(connector: str, rechte: Iterable[str] | None = None, art: str = "") -> list[dict]:
    """Basisdienste eines Connectors; mit ``rechte`` auch, ob diese Sitzung sie verwenden darf. Leer, wenn der
    Anmeldeweg ``art`` keine bietet."""
    from .anmeldung import CONNECTORS

    if any(a.id == art and not a.basisdienste for a in CONNECTORS[connector].arten):
        return []
    aus = []
    for name in DIENSTE.get(connector, {}):
        methode, pfad, titel = AUFRUFE[name]
        noetig = [x for x in RECHT.get(name, ()) if x in CONNECTORS[connector].rechte]
        if connector == "slplaner" and name.startswith("documents."):
            noetig = ["schuetzenswert"]
        d: dict[str, Any] = {"id": name, "methode": methode, "pfad": pfad, "titel": titel, "rechte": noetig,
                             "pflicht": list(PFLICHT.get((connector, name), ()))}
        if name == "users.list":
            d["umfang"] = ["liste", "alles"] if connector in ALLES else ["liste"]
        if name.startswith("documents.") and connector in PERSON_HINWEIS:
            d["person"] = PERSON_HINWEIS[connector]
        if rechte is not None:
            d["erlaubt"] = set(noetig) <= set(rechte)
        aus.append(d)
    return aus


# Systeme mit dem Modus «alles» bei «Personen auflisten»; je Aufruf höchstens so viele Personen
ALLES: dict[str, Callable[[Rufer, list[dict]], Awaitable[list[dict]]]] = {"escola": _escola_personen_alles}
ALLES_HOECHSTENS = 25


def dienst(connector: str, name: str) -> Fn:
    fn = DIENSTE.get(connector, {}).get(name)
    if fn is None:
        raise Abgewiesen(501, f"«{AUFRUFE[name][2]}» gibt es für diesen Connector nicht (GET /api/v1/services)")
    return fn
