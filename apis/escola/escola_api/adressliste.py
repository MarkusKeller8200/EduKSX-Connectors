"""Adressliste der Mitarbeitenden aus Escola lesen (Datei-Export .xlsx oder .csv), ohne Zugriff auf Escola.

Die Datei wird nur im Arbeitsspeicher gelesen und nicht abgelegt. Übernommen werden ausschliesslich die Spalten
in `SPALTEN`; alles andere wird verworfen. Private Angaben nur auf ausdrücklichen Wunsch.
"""
from __future__ import annotations

import csv
import io
import posixpath
import re
import zipfile
from typing import Any

from lxml import etree

MAX_BYTES = 5 * 1024 * 1024
MAX_ENTPACKT = 50 * 1024 * 1024
MAX_ZEILEN = 5000
MAX_SPALTEN = 500

# Spalte in Escola -> Feld in der Antwort
SPALTEN = {
    "Title": "title", "Vorname": "first_name", "Name": "last_name", "Abkürzung": "short",
    "E-Mail Geschäft": "email", "Funktion": "function", "Abteilung (Firma/Schule)": "department",
    "Telefon Geschäft": "phone", "Telefon 2 Geschäft": "phone2", "Mobiltelefon Geschäft": "mobile",
    "Strasse Geschäft": "office_street", "PLZ Geschäft": "office_zip", "Ort Geschäft": "office_city",
    "Eintritt": "entry_date", "Austritt": "exit_date", "Escola-ID": "escola_id", "Fremd-ID": "external_id",
    "Benutzername": "username",
}
PRIVATE_SPALTEN = {
    "E-Mail privat": "private_email", "Telefon": "private_phone", "Mobiltelefon": "private_mobile",
    "Strasse": "private_street", "PLZ": "private_zip", "Ort": "private_city",
    "Notfall-Telefon: Person": "emergency_name", "Notfall-Telefon: Nummer": "emergency_phone",
}
PFLICHT = ("Name", "Vorname", "E-Mail Geschäft", "Rollen")
# Rollen, die nicht zum Personal der Schule gehören
BEHOERDEN = {"Schulbehörden-Mitglieder", "RPK"}


class DateiFehler(ValueError):
    """Die Datei lässt sich nicht als Adressliste lesen."""


def _xml(roh: bytes) -> Any:
    # keine Entitäten und kein Netz: Die Datei stammt von aussen
    leser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, huge_tree=False)
    try:
        wurzel = etree.fromstring(roh, leser)
    except etree.XMLSyntaxError:
        raise DateiFehler("Die Excel-Datei konnte nicht gelesen werden.") from None
    if wurzel.getroottree().docinfo.doctype:
        raise DateiFehler("Die Excel-Datei konnte nicht gelesen werden.")
    return wurzel


def _spalte(bezug: str) -> int:
    nummer = 0
    for zeichen in re.sub(r"[^A-Z]", "", bezug.upper())[:4]:
        nummer = nummer * 26 + ord(zeichen) - 64
    return max(0, nummer - 1)


def _text(knoten: Any) -> str:
    """Text eines Eintrags; formatierte Texte bestehen aus mehreren Läufen, Lautschrift (rPh) zählt nicht."""
    return "".join(t.text or "" for t in knoten.iterfind("{*}t")) + \
        "".join(t.text or "" for t in knoten.iterfind("{*}r/{*}t"))


def _xlsx(inhalt: bytes) -> list[list[str]]:
    try:
        archiv = zipfile.ZipFile(io.BytesIO(inhalt))
    except zipfile.BadZipFile:
        raise DateiFehler("Die Excel-Datei ist beschädigt oder keine .xlsx-Datei.") from None
    rest = MAX_ENTPACKT

    def lesen(name: str) -> bytes | None:
        nonlocal rest
        try:
            with archiv.open(name) as f:
                roh = f.read(rest + 1)
        except KeyError:
            return None
        except (zipfile.BadZipFile, RuntimeError, NotImplementedError, OSError, EOFError, ValueError):
            raise DateiFehler("Die Excel-Datei ist beschädigt oder verschlüsselt.") from None
        if len(roh) > rest:
            raise DateiFehler("Die Excel-Datei ist entpackt zu gross.")
        rest -= len(roh)
        return roh

    with archiv:
        blatt = "xl/worksheets/sheet1.xml"
        mappe, verweise = lesen("xl/workbook.xml"), lesen("xl/_rels/workbook.xml.rels")
        if mappe and verweise:
            erstes = _xml(mappe).find("{*}sheets/{*}sheet")
            kennung = next((w for k, w in erstes.attrib.items() if k.endswith("}id")), None) if erstes is not None else None
            for v in _xml(verweise):
                if kennung and v.get("Id") == kennung and v.get("Target"):
                    blatt = posixpath.normpath(posixpath.join("/xl", v.get("Target"))).lstrip("/")
        texte = lesen("xl/sharedStrings.xml")
        geteilt = [_text(si) for si in _xml(texte).iterfind("{*}si")] if texte else []
        roh = lesen(blatt)
    if roh is None:
        raise DateiFehler("Keine Tabelle in der Excel-Datei gefunden.")

    def wert(zelle: Any) -> str:
        art = zelle.get("t", "n")
        if art == "inlineStr":
            innen = zelle.find("{*}is")
            return _text(innen) if innen is not None else ""
        v = zelle.findtext("{*}v") or ""
        if art == "s":
            return geteilt[int(v)] if v.isdecimal() and int(v) < len(geteilt) else ""
        return ("ja" if v == "1" else "nein") if art == "b" else v

    tabelle: list[list[str]] = []
    for zeile in _xml(roh).iterfind("{*}sheetData/{*}row"):
        zellen: dict[int, str] = {}
        naechste = 0
        for zelle in zeile.iterfind("{*}c"):
            nummer = _spalte(zelle.get("r")) if zelle.get("r") else naechste
            naechste = nummer + 1
            if nummer < MAX_SPALTEN:
                zellen[nummer] = wert(zelle)
        if zellen:
            tabelle.append([zellen.get(i, "") for i in range(max(zellen) + 1)])
            if len(tabelle) > MAX_ZEILEN + 1:
                break
    return tabelle


def _csv(inhalt: bytes) -> list[list[str]]:
    try:
        text = inhalt.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = inhalt.decode("cp1252", errors="replace")
    kopf = text.lstrip().split("\n", 1)[0]
    trenner = max(";,\t", key=kopf.count)
    tabelle: list[list[str]] = []
    try:
        for zeile in csv.reader(io.StringIO(text, newline=""), delimiter=trenner):
            if zeile:
                tabelle.append(zeile)
            if len(tabelle) > MAX_ZEILEN + 1:
                break
    except csv.Error:
        raise DateiFehler("Die CSV-Datei konnte nicht gelesen werden.") from None
    return tabelle


def _funktion(rollen: list[str], schulhaeuser: list[str]) -> str | None:
    """Funktion aus der ersten Rolle, die kein Administrationsrecht ist, ohne den Namen des Schulhauses."""
    for rolle in rollen:
        if "dministrator" in rolle:
            continue
        for haus in schulhaeuser:
            rolle = rolle.replace(haus, "")
        if rolle.strip():
            return " ".join(rolle.split())
    return None


def lesen(inhalt: bytes, dateiname: str, privat: bool = False, behoerden: bool = False,
          schulhaeuser: list[str] | None = None) -> dict[str, Any]:
    """Personen aus der Adressliste. Zeilen ohne Geschäfts-E-Mail und reine Behördenrollen werden gezählt, nicht gelesen."""
    if len(inhalt) > MAX_BYTES:
        raise DateiFehler(f"Die Datei ist grösser als {MAX_BYTES // 1024 // 1024} MB.")
    endung = dateiname.rsplit(".", 1)[-1].lower() if "." in dateiname else ""
    if endung not in ("xlsx", "csv", "txt"):
        raise DateiFehler("Nur Excel (.xlsx) oder CSV-Dateien.")
    tabelle = _xlsx(inhalt) if endung == "xlsx" else _csv(inhalt)
    if not tabelle:
        raise DateiFehler("Die Datei enthält keine Tabelle.")
    if len(tabelle) > MAX_ZEILEN + 1:
        raise DateiFehler(f"Mehr als {MAX_ZEILEN} Zeilen, bitte aufteilen.")
    kopf = [k.strip() for k in tabelle[0]]
    fehlt = [s for s in PFLICHT if s not in kopf]
    if fehlt:
        raise DateiFehler("Das sieht nicht nach einer Escola-Adressliste aus. Es fehlen die Spalten: " + ", ".join(fehlt) + ".")
    felder = SPALTEN | (PRIVATE_SPALTEN if privat else {})
    gelesen = {*felder, "Rollen", "aktiv/inaktiv"}
    haeuser = [h.strip() for h in schulhaeuser or [] if h.strip()]

    personen, ohne_email, behoerde, zeilen = [], 0, 0, 0
    for roh in tabelle[1:]:
        zeile = {name: roh[i].strip() for i, name in enumerate(kopf) if name in gelesen and i < len(roh)}
        if not any(zeile.values()):
            continue
        zeilen += 1
        rollen = [r.strip() for r in zeile.get("Rollen", "").split(",") if r.strip()]
        if not behoerden and rollen and BEHOERDEN.issuperset(rollen):
            behoerde += 1
            continue
        if not zeile.get("E-Mail Geschäft"):
            ohne_email += 1
            continue
        person: dict[str, Any] = {feld: zeile.get(spalte) or None for spalte, feld in felder.items()}
        person["function"] = person["function"] or _funktion(rollen, haeuser)
        person["phone"] = person["phone"] or person["mobile"]
        person["roles"] = rollen
        person["schools"] = [h for h in haeuser if any(h in r for r in rollen)]
        person["active"] = zeile.get("aktiv/inaktiv", "").lower() != "inaktiv"
        personen.append(person)
    return {"personen": personen, "anzahl": len(personen), "zeilen": zeilen, "ohne_email": ohne_email,
            "behoerden_ausgelassen": behoerde, "spalten_verworfen": sum(1 for k in kopf if k and k not in gelesen)}
