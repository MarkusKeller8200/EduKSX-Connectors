"""Gesammelte Abfragen über die Weboberfläche: Klassen eines Schuljahres, Schüler:innen, Mitarbeitende.

Aufbau der Objekte aufgezeichnet am 28.12.2026 (ERKUNDUNG.md, «Gesammelt lesen»). CMI liefert nur, was die angemeldete Person
sehen darf; Felder, die CMI für sie ausblendet (``access.invisibleFields``), gibt auch dieses Modul nicht aus. Besonders
schützenswerte Felder kommen nur mit dem Recht dazu, sonst stehen unter ``geschuetzt`` nur ihre Namen und sie werden
nicht nachgeladen."""
from __future__ import annotations

import re
from collections.abc import Iterable
from datetime import date
from typing import Any

from .client import CMIFehler, guid_von
from .web import GUID, CMIWebClient

HOECHSTENS = 5000  # Dossiers je Suche

HEIKEL = re.compile(r"medizin|zahlung|konfession|asyl|aufenthalt|behinder|betreuungsbedarf|sozialvers|sonder|sopae|arzt|roentgen|"
                    r"absenz|beurteil|lohn|gesundheit|therapie|disziplin|spezielledossierhinweise", re.I)
# Personaldossier gilt als Ganzes als schützenswert; ohne das Recht bleiben nur diese Felder
PERSONALDOSSIER_OFFEN = {"titel", "beginn", "ende", "geschaeftsstatus"}
TECHNISCH = {"guid", "access", "metas", "iconId", "checkOutInfo_MF", "previewUrl", "editUrl", "downloadUrl", "objVersion", "typeKey",
             "typeName", "displayName", "dokumentVersion", "fileName", "person"}
# Beziehungen, deren Einträge mit allen Feldern kommen; alle anderen Verweise nur mit ihrem Namen
EINTRAEGE = {"adressen", "bezugspersonen", "beziehungenA", "beziehungenB", "notfallkontakte", "kommunikationsDetails",
             "haushaltsmitgliedschaften", "schullaufbahneintraege", "medizinischeInformationen", "zahlungsinformationen",
             "soPaeMassnahmen", "arztuntersuche", "anstellungen", "personalQualifikationen", "personalbeurteilungen", "absenzen"}
NUR_ANZAHL = {"dokumente", "ordner", "aufgaben", "notizen", "dossierkontakte", "beteiligungen"}  # dafür gibt es eigene Endpunkte
# Von einer anderen Person (Eltern, Notfallkontakt) nur, was es zum Erreichen braucht
ANDERE_PERSON = {"anrede", "titel", "name", "vorname", "organisation", "email", "email2", "natel", "telefonPrivat", "telefonGeschaeft",
                 "korrespondenzsprache", "adressen", "computedKorrespondenzadresse", "inaktiv"}


def nackt(guid: Any) -> str:
    return str(guid).replace("-", "").lower()


def verweise(v: Any) -> list[str]:
    """GUIDs in einem Feld; leer, wenn das Feld kein Verweis ist."""
    teile = v if isinstance(v, list) else [v] if isinstance(v, dict) and v.get("guid") else []
    return [g for g in (guid_von(x) for x in teile) if isinstance(g, str) and GUID.fullmatch(g)]


def zeitraum(v: Any) -> tuple[str | None, str | None]:
    def tag(x: Any) -> str | None:
        x = x.get("value") if isinstance(x, dict) else x
        return x[:10] if isinstance(x, str) and re.match(r"\d{4}-\d\d-\d\d", x) else None
    return (tag(v.get("start")), tag(v.get("end"))) if isinstance(v, dict) else (tag(v), None)


def wert(v: Any) -> Any:
    """Zeitangabe bzw. Auswahlfeld lesbar machen."""
    if isinstance(v, dict):
        if "start" in v or "end" in v:
            von, bis = zeitraum(v)
            return von if bis in (None, von) else {"von": von, "bis": bis}
        return v.get("text") or v.get("displayName") or v.get("value")
    return v


def name(o: dict | None) -> str | None:
    return (o.get("displayName") or o.get("titel")) if o else None


def gilt(o: dict, tag: str, feld: str = "vonBis") -> bool:
    von, bis = zeitraum(o.get(feld))
    return (not von or von <= tag) and (not bis or bis >= tag)


def schuljahr_am(tag: date) -> str:
    jahr = tag.year if tag.month >= 8 else tag.year - 1
    return f"{jahr}/{(jahr + 1) % 100:02d}"


class Lader:
    """Lädt jedes Objekt höchstens einmal, immer in Paketen."""

    def __init__(self, c: CMIWebClient, schuetzenswert: bool):
        self.c, self.schuetzenswert = c, schuetzenswert
        self._o: dict[str, dict | None] = {}

    def holen(self, guids: Iterable[str]) -> list[dict]:
        guids = list(guids)
        fehlend = list({nackt(g): g for g in guids if nackt(g) not in self._o}.values())
        for o in self.c.laden(fehlend) if fehlend else []:
            self._o[nackt(o["guid"])] = o
        for g in fehlend:
            self._o.setdefault(nackt(g), None)  # nicht sichtbar für diese Anmeldung
        return [o for o in (self[g] for g in guids) if o]

    def __getitem__(self, guid: str | None) -> dict | None:
        return self._o.get(nackt(guid)) if guid else None

    def folgen(self, objekte: Iterable[dict], *felder: str) -> list[dict]:
        return self.holen(g for o in objekte for f in felder for g in verweise(o.get(f)))

    def gesperrt(self, o: dict, feld: str) -> bool:
        if self.schuetzenswert:
            return False
        if str(o.get("typeKey", "")).lower() == "personaldossier" and feld not in PERSONALDOSSIER_OFFEN:
            return True
        return bool(HEIKEL.search(feld))

    def sichtbar(self, o: dict, nur: set[str] | None = None) -> list[tuple[str, Any]]:
        versteckt = set((o.get("access") or {}).get("invisibleFields") or [])
        return [(f, v) for f, v in o.items() if f not in TECHNISCH and f not in versteckt and (nur is None or f in nur)]

    def nachladen(self, objekte: list[dict], nur: set[str] | None = None) -> None:
        """Alle Verweise laden, die ``felder`` für diese Objekte braucht."""
        self.holen(g for o in objekte for f, v in self.sichtbar(o, nur)
                   if f not in NUR_ANZAHL and not self.gesperrt(o, f) for g in verweise(v))

    def felder(self, o: dict, nur: set[str] | None = None, geschuetzt: set[str] | None = None, tiefe: int = 0,
               ich: str | None = None) -> dict[str, Any]:
        aus: dict[str, Any] = {"guid": o.get("guid")}
        for f, v in self.sichtbar(o, nur):
            if self.gesperrt(o, f):
                if geschuetzt is not None and v not in (None, "", [], False):
                    geschuetzt.add(f)
                continue
            ziele = verweise(v)
            if f in NUR_ANZAHL:
                aus[f] = {"anzahl": len(ziele)}
            elif not ziele:
                aus[f] = v if isinstance(v, list) else wert(v)
            elif f in EINTRAEGE and tiefe < 2:
                aus[f] = [self._eintrag(z, geschuetzt, tiefe + 1, ich) for z in map(self.__getitem__, ziele) if z]
            else:
                aus[f] = [name(z) for z in map(self.__getitem__, ziele) if z]
        return aus

    def _eintrag(self, o: dict, geschuetzt: set[str] | None, tiefe: int, ich: str | None) -> dict[str, Any]:
        aus = self.felder(o, None, geschuetzt, tiefe, ich)
        for f, v in self.sichtbar(o):  # andere Person einer Beziehung bzw. eines Notfallkontakts
            for z in map(self.__getitem__, verweise(v)) if f in aus else ():
                if z and str(z.get("typeKey", "")).lower() == "kontakt":
                    aus.pop(f, None)
                    if nackt(z["guid"]) != ich:
                        aus["kontakt"] = self.felder(z, ANDERE_PERSON, None, tiefe)
        return aus

    def personen(self, dossiers: list[dict]) -> list[dict[str, Any]]:
        """Dossiers mit Kontakt, Adressen, Bezugspersonen und allen übrigen sichtbaren Feldern."""
        personen = self.folgen(dossiers, "person")
        self.nachladen([*dossiers, *personen])
        eintraege = [z for o in [*dossiers, *personen] for f in EINTRAEGE if not self.gesperrt(o, f)
                     for z in map(self.__getitem__, verweise(o.get(f))) if z]
        self.nachladen(eintraege)
        andere = [z for e in eintraege for _, v in self.sichtbar(e) for z in map(self.__getitem__, verweise(v))
                  if z and str(z.get("typeKey", "")).lower() == "kontakt"]
        self.nachladen(andere, ANDERE_PERSON)
        self.nachladen([z for a in andere for z in map(self.__getitem__, verweise(a.get("adressen"))) if z])
        aus = []
        for d in dossiers:
            p = self[guid_von(d.get("person"))]
            geschuetzt: set[str] = set()
            ich = nackt(p["guid"]) if p else None
            dossier = {"titel": name(d), **self.felder(d, None, geschuetzt, 0, ich)}
            kontakt = self.felder(p, None, geschuetzt, 0, ich) if p else None
            if kontakt and dossier.get("bezugspersonen"):  # dieselben Beziehungen stehen schon beim Dossier
                kontakt.pop("beziehungenA", None)
                kontakt.pop("beziehungenB", None)
            aus.append({"dossier_guid": d["guid"], "kontakt_guid": p["guid"] if p else None, "kontakt": kontakt, "dossier": dossier,
                        "geschuetzt": sorted(geschuetzt)})
        return aus


def klassen(lader: Lader, typen: list[str], schuljahr: str) -> list[dict]:
    """Klassendossiers eines Schuljahres («2026/27»), vollständig geladen."""
    gefunden = []
    for typ in typen:
        for k in lader.c.suchen("Geschaeft", lader.c.gleich(typeName=typ), HOECHSTENS):
            titel = name(k) or ""
            jahr = re.search(r"\b\d{4}/\d\d\b", titel)
            beginn = zeitraum(k.get("beginn"))[0]
            # CMI hängt das Schuljahr an den Titel; sonst zählt der Beginn der Klasse
            if (jahr.group() if jahr else schuljahr_am(date.fromisoformat(beginn)) if beginn else None) == schuljahr:
                gefunden.append(k["guid"])
    return sorted(lader.holen(gefunden), key=lambda k: (name(k) or "").lower())


def bestand(text: Any) -> dict[str, int] | None:
    """«21 (10m, 11w)» → Anzahl, Knaben, Mädchen (Form aufgezeichnet 28.12.2026)."""
    if not isinstance(text, str) or not (m := re.match(r"\s*(\d+)", text)):
        return None
    zahl = {b: int(n) for n, b in re.findall(r"(\d+)\s*([mw])\b", text)}
    anzahl, knaben, maedchen = int(m.group(1)), zahl.get("m", 0), zahl.get("w", 0)
    return {"anzahl": anzahl, "maedchen": maedchen, "knaben": knaben, "ohne_angabe": max(anzahl - knaben - maedchen, 0)}


def zuteilungen(lader: Lader, klassen_: list[dict], tag: str) -> list[tuple[dict, dict, dict]]:
    """(Klasse, Klassenzuteilung, Lernendendossier) aller am Stichtag zugeteilten Schüler:innen."""
    if any("klassenzuteilungenLernende" not in k for k in klassen_):  # nie still eine leere Klasse melden
        raise CMIFehler(502, "CMI liefert zu den Klassen keine Zuteilungen der Lernenden")
    lader.folgen(klassen_, "klassenzuteilungenLernende")
    paare = [(k, z) for k in klassen_ for z in map(lader.__getitem__, verweise(k.get("klassenzuteilungenLernende"))) if z and gilt(z, tag)]
    lader.folgen(lader.folgen([z for _, z in paare], "schullaufbahn"), "lernendedossier")
    aus = []
    for k, z in paare:
        d = lader[guid_von((lader[guid_von(z.get("schullaufbahn"))] or {}).get("lernendedossier"))]
        if d:
            aus.append((k, z, d))
    return aus


def gezaehlt(lader: Lader, dossiers: list[dict]) -> dict[str, int]:
    personen = {nackt(p["guid"]): p for p in lader.folgen(dossiers, "person")}
    lader.folgen(personen.values(), "geschlecht")
    texte = [(name(lader[guid_von(p.get("geschlecht"))]) or "").lower() for p in personen.values()]
    m, w = sum(t.startswith("m") for t in texte), sum(t.startswith("w") for t in texte)
    return {"anzahl": len(texte), "maedchen": w, "knaben": m, "ohne_angabe": len(texte) - m - w}


def uebersicht(lader: Lader, klassen_: list[dict], schuljahr: str, tag: str, zaehlen: bool) -> list[dict[str, Any]]:
    lader.folgen(klassen_, "standort", "teilklassen")
    lehr = lader.folgen(klassen_, "klassenzuteilungenLehrpersonen")
    lader.folgen(lader.folgen(lehr, "personalanstellung"), "personaldossier")
    ohne = [k for k in klassen_ if zaehlen or bestand(k.get("computedBestand")) is None]
    je_klasse: dict[str, list[dict]] = {}
    for k, _, d in zuteilungen(lader, ohne, tag):
        je_klasse.setdefault(k["guid"], []).append(d)
    gezaehlte = {k["guid"]: gezaehlt(lader, je_klasse.get(k["guid"], [])) for k in ohne}
    aus = []
    for k in klassen_:
        personen = []
        for z in map(lader.__getitem__, verweise(k.get("klassenzuteilungenLehrpersonen"))):
            if not z or not gilt(z, tag):
                continue
            d = lader[guid_von((lader[guid_von(z.get("personalanstellung"))] or {}).get("personaldossier"))]
            personen.append({"name": name(d) or name(z), "klassenverantwortung": bool(z.get("hatKlassenverantwortung")),
                             "funktion": wert(z.get("zuteilungsfunktion")), "personaldossier": d["guid"] if d else None})
        personen.sort(key=lambda p: (not p["klassenverantwortung"], p["name"] or ""))
        aus.append({"guid": k["guid"], "titel": name(k), "typ": k.get("typeName") or k.get("typeKey"), "schuljahr": schuljahr,
                    "standort": next((name(s) for s in map(lader.__getitem__, verweise(k.get("standort"))) if s), None),
                    "klassenstufen": [name(s) for s in map(lader.__getitem__, verweise(k.get("teilklassen"))) if s],
                    "klassenlehrpersonen": k.get("computedKlassenlehrpersonen")
                    or ", ".join(p["name"] for p in personen if p["klassenverantwortung"] and p["name"]) or None,
                    "lehrpersonen": personen, **(gezaehlte.get(k["guid"]) or bestand(k["computedBestand"]) or {})})
    return aus


def mitarbeitende(lader: Lader, typ: str, tag: str, alle: bool) -> list[str]:
    """GUIDs der Personaldossiers, nach Titel sortiert; ohne ``alle`` nur offene, am Stichtag nicht beendete."""
    treffer = []
    for d in lader.c.suchen("Geschaeft", lader.c.gleich(typeName=typ), HOECHSTENS):
        status = str(wert(d.get("geschaeftsstatus")) or "").replace(" ", "").lower()
        ende = zeitraum(d.get("ende"))[0]
        if alle or (status in ("", "inbearbeitung") and (not ende or ende >= tag)):
            treffer.append((name(d) or "", d["guid"]))
    return [g for _, g in sorted(treffer, key=lambda t: (t[0].lower(), t[1]))]
