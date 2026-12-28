#!/usr/bin/env python3
"""Stundenplan-PDF → Tabelle: Klassen-Stundenpläne aus dem Stundenplaner in eine Zeile pro Lektion umwandeln (#336, WF-16).

Aufruf:  python3 stundenplan2escola.py PDF-oder-Ordner … [--lektionen lektionen.json] [--zuordnung zuordnung.json]
Regeln:  ../../STUNDENPLAN-PDF.md. Läuft nur lokal; PDFs und Ausgabe enthalten Personendaten und gehören nie ins Repo.

Gezählt wird nur, was sichtbar ist: Text und Blöcke werden in der Reihenfolge ausgewertet, in der das PDF sie zeichnet.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import statistics
import sys
from dataclasses import dataclass, field
from pathlib import Path

from pdfminer.converter import PDFPageAggregator
from pdfminer.layout import LTChar, LTCurve, LTFigure, LTImage
from pdfminer.pdfinterp import PDFPageInterpreter, PDFResourceManager
from pdfminer.pdfpage import PDFPage
from pdfminer.pdftypes import resolve1

TAGE = ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag")
TAG_CODE = dict(zip(TAGE, "ABCDE"))
MINUTEN = 45
SCHULHAUS = {"M": "Mettmenriet", "H": "Hinterbirch"}
RAUM = {"M": re.compile(r"^[A-Z]{1,2}-(?:\d(?:\.\d{0,2})?)?$"),
        "H": re.compile(r"^[A-Z]\d{3}(?:,[A-Z]\d{3})*,?$")}
KLASSE = re.compile(r"(?<![A-Za-z0-9])(?:([MH])_)?([ABC]\d[a-z])(?![A-Za-z0-9])")
ZEIT = re.compile(r"(?<!\d)([01]?\d|2[0-3])[:.]([0-5]\d)(?![\d.])")
VERSION = re.compile(r"Version\D{0,12}(\d{1,2})\.(\d{1,2})\.(\d{4}|\d{2})")
SPALTEN = ("Schulhaus", "Klasse", "Klassenlehrperson", "Wochentag", "Lektionsstart", "Lektionsende", "Lektions-ID", "Fach",
           "Fach (Bezeichnung)", "Lehrperson (Kürzel)", "Lehrperson", "Zimmer", "Art", "Semester", "Hinweis")


@dataclass
class Form:
    """Rechteck im PDF, y von oben nach unten; `nr` = Reihenfolge beim Zeichnen."""
    nr: float
    x0: float
    y0: float
    x1: float
    y1: float
    art: str = "flaeche"  # flaeche | bild
    grau: bool = False

    def enthaelt(self, x: float, y: float) -> bool:
        return self.x0 <= x <= self.x1 and self.y0 <= y <= self.y1


@dataclass
class Zeichen:
    nr: int
    text: str
    x0: float
    x1: float
    y: float
    hoehe: float
    fett: bool

    @property
    def x(self) -> float:
        return (self.x0 + self.x1) / 2


@dataclass
class Wort:
    text: str
    x0: float
    x1: float
    y: float
    hoehe: float
    fett: bool


@dataclass
class Eintrag:
    tag: str
    von: str
    bis: str
    fach: str = ""
    lehrpersonen: list[str] = field(default_factory=list)
    zimmer: list[str] = field(default_factory=list)
    wahlfach: bool = False
    semester: str = ""
    hinweise: list[str] = field(default_factory=list)

    def schluessel(self) -> tuple:
        return (self.tag, self.von, self.fach, tuple(self.lehrpersonen), tuple(self.zimmer), self.semester)


@dataclass
class Plan:
    quelle: str
    haus: str = ""  # M | H
    klasse: str = ""
    klassenlehrperson: str = ""
    version: dt.date | None = None
    eintraege: list[Eintrag] = field(default_factory=list)
    faecher: dict[str, str] = field(default_factory=dict)
    lehrpersonen: dict[str, str] = field(default_factory=dict)
    hinweise: list[str] = field(default_factory=list)


# ------------------------------------------------------------------ PDF lesen
def _farbe_grau(farbe) -> bool:
    try:
        werte = [float(x) for x in (farbe if isinstance(farbe, (tuple, list)) else [farbe])]
    except (TypeError, ValueError):
        return False
    if len(werte) == 4:  # CMYK: grau, wenn nur Schwarz
        return max(werte[:3]) < 0.05
    return max(werte) - min(werte) < 0.05


def _weiss(farbe) -> bool:
    try:
        werte = [float(x) for x in (farbe if isinstance(farbe, (tuple, list)) else [farbe])]
    except (TypeError, ValueError):
        return False
    return max(werte) < 0.03 if len(werte) == 4 else min(werte) > 0.97


def _seite_lesen(layout, anmerkungen) -> tuple[list[Zeichen], list[Form]]:
    zeichen: list[Zeichen] = []
    formen: list[Form] = []
    hoehe = layout.height
    nr = 0

    def lauf(obj):
        nonlocal nr
        for o in obj:
            if isinstance(o, LTFigure):
                lauf(o)
                continue
            nr += 1
            if isinstance(o, LTChar):
                zeichen.append(Zeichen(nr, o.get_text(), o.x0, o.x1, hoehe - (o.y0 + o.y1) / 2, o.y1 - o.y0,
                                       bool(re.search(r"bold|black|heavy|semibold", o.fontname, re.I))))
            elif isinstance(o, LTImage):
                formen.append(Form(nr, o.x0, hoehe - o.y1, o.x1, hoehe - o.y0, "bild"))
            elif isinstance(o, LTCurve) and o.fill:  # LTRect ist eine LTCurve
                farbe = o.non_stroking_color
                formen.append(Form(nr, o.x0, hoehe - o.y1, o.x1, hoehe - o.y0, "flaeche",
                                   _farbe_grau(farbe) and not _weiss(farbe)))

    lauf(layout)
    for a in anmerkungen:  # Anmerkungen liegen immer zuoberst
        a = resolve1(a) or {}
        art, recht = getattr(resolve1(a.get("Subtype")), "name", ""), resolve1(a.get("Rect"))
        if art in ("Link", "Popup", "Widget") or not recht or len(recht) != 4:
            continue
        x0, y0, x1, y1 = (float(resolve1(v)) for v in recht)
        nr += 1
        formen.append(Form(nr, min(x0, x1), hoehe - max(y0, y1), max(x0, x1), hoehe - min(y0, y1), "bild"))
    flaeche = layout.width * hoehe
    formen = [f for f in formen if f.art != "bild" or (f.x1 - f.x0) * (f.y1 - f.y0) < 0.5 * flaeche]
    return zeichen, formen


def _sichtbar(z: Zeichen, formen: list[Form]) -> bool:
    return not any(f.nr > z.nr and f.enthaelt(z.x, z.y) for f in formen)


def _zeilen(zeichen: list[Zeichen], luecke: float = 0.25) -> list[list[Wort]]:
    """Zeichen zu Zeilen und Wörtern zusammensetzen; ein Wort endet an der Lücke und am Wechsel fett/normal."""
    zeilen: list[list[Zeichen]] = []
    for z in sorted(zeichen, key=lambda z: z.y):
        if zeilen and abs(statistics.fmean(c.y for c in zeilen[-1]) - z.y) <= 0.4 * z.hoehe:
            zeilen[-1].append(z)
        else:
            zeilen.append([z])
    out = []
    for zeile in zeilen:
        woerter: list[Wort] = []
        getrennt = True
        for z in sorted(zeile, key=lambda z: z.x0):
            if not z.text.strip():
                getrennt = True
                continue
            w = woerter[-1] if woerter else None
            if getrennt or w is None or z.x0 - w.x1 > luecke * z.hoehe or z.fett != w.fett:
                woerter.append(Wort(z.text, z.x0, z.x1, z.y, z.hoehe, z.fett))
            else:
                w.text, w.x1 = w.text + z.text, max(w.x1, z.x1)
            getrennt = False
        if woerter:
            out.append(woerter)
    return out


def _text(woerter: list[Wort]) -> str:
    return " ".join(w.text for w in woerter)


# ------------------------------------------------------------------ Raster
def _minuten(zeit: str) -> int:
    h, m = re.split(r"[:.]", zeit)
    return int(h) * 60 + int(m)


def _uhr(minuten: int) -> str:
    return f"{minuten // 60:02d}:{minuten % 60:02d}"


@dataclass
class Raster:
    spalten: list[tuple[str, float]]  # Tag, Mitte
    breite: float
    zeilen: list[tuple[str, str, float, float]]  # von, bis, oben, unten
    kopf: float

    @property
    def unten(self) -> float:
        return self.zeilen[-1][3]

    @property
    def zeilenhoehe(self) -> float:
        return statistics.median(z[3] - z[2] for z in self.zeilen)

    def tag(self, x: float) -> str | None:
        tag, mitte = min(self.spalten, key=lambda s: abs(s[1] - x))
        return tag if abs(mitte - x) <= 0.55 * self.breite else None


def _raster(zeilen: list[list[Wort]]) -> Raster | None:
    kopf = next((t for t in ([w for w in z if w.text.strip(".:") in TAGE] for z in zeilen) if len(t) >= 3), None)
    if not kopf:
        return None
    spalten = [(w.text.strip(".:"), (w.x0 + w.x1) / 2) for w in kopf]
    breite = statistics.median(b[1] - a[1] for a, b in zip(spalten, spalten[1:]))
    links, oben = spalten[0][1] - 0.5 * breite, max(w.y for w in kopf)
    zeiten: list[tuple[int, float]] = []
    je_zeile: list[tuple[int, int, float]] = []
    for z in zeilen:
        w = [x for x in z if (x.x0 + x.x1) / 2 < links and x.y > oben]
        gefunden = [int(h) * 60 + int(m) for h, m in ZEIT.findall(_text(w))]
        if len(gefunden) == 2:
            je_zeile.append((*gefunden, w[0].y))
        elif len(gefunden) == 1:
            zeiten.append((gefunden[0], w[0].y))
    if not je_zeile and zeiten:
        paare = list(zip(zeiten[::2], zeiten[1::2]))
        if len(zeiten) % 2 == 0 and all(b[0] - a[0] == MINUTEN for a, b in paare):
            je_zeile = [(a[0], b[0], (a[1] + b[1]) / 2) for a, b in paare]
        else:
            je_zeile = [(t, t + MINUTEN, y) for t, y in zeiten]
    je_zeile.sort(key=lambda z: z[2])
    if len(je_zeile) < 2:
        return None
    halb = statistics.median(b[2] - a[2] for a, b in zip(je_zeile, je_zeile[1:])) / 2
    return Raster(spalten, breite, [(_uhr(a), _uhr(b), y - halb, y + halb) for a, b, y in je_zeile], oben)


# ------------------------------------------------------------------ Titel und Legende
def _titel(plan: Plan, zeilen: list[list[Wort]], raster: Raster, datei: str) -> None:
    kopf = [_text(z) for z in zeilen if z[0].y < raster.kopf - 1]
    alles = "\n".join(kopf)
    if m := VERSION.search(alles):
        t, mo, j = (int(x) for x in m.groups())
        try:
            plan.version = dt.date(j + 2000 if j < 100 else j, mo, t)
        except ValueError:
            plan.hinweise.append("Versionsdatum im PDF ist ungültig")
    for text in (*kopf, datei.replace("_", " ").replace(" ", "  ")):
        if m := KLASSE.search(text):
            plan.klasse = m.group(2)
            plan.haus = m.group(1) or plan.haus
            if text in kopf and not re.search(r"Klassenlehrp|Klassenlehrer", alles):
                rest = VERSION.split(text[m.end():])[0]
                plan.klassenlehrperson = rest.strip(" –-:,()|")
            break
    if m := re.search(r"Klassenlehr(?:person(?:en)?|er(?:in)?)\s*:?\s*([^\n]+)", alles):
        plan.klassenlehrperson = VERSION.split(m.group(1))[0].strip(" –-:,()|")


def _legende(plan: Plan, zeilen: list[list[Wort]], raster: Raster) -> None:
    koepfe: list[tuple[str, float, float]] = []
    for z in (z for z in zeilen if z[0].y > raster.unten):
        zellen: list[list[Wort]] = []
        for w in z:
            if zellen and w.x0 - zellen[-1][-1].x1 <= 1.2 * w.hoehe:
                zellen[-1].append(w)
            else:
                zellen.append([w])
        # Kürzel und Bezeichnung können als Tabellenspalten weit auseinander stehen
        i = 0
        while i < len(zellen):
            c = zellen[i]
            wort = c[0].text.strip(":")
            if len(c) == 1 and wort in ("Fächer", "Lehrer", "Lehrpersonen", "Lehrerinnen"):
                koepfe.append(("faecher" if wort == "Fächer" else "lehrpersonen", c[0].x0, c[0].y))
                i += 1
                continue
            nur_kuerzel = len(c) == 1 or (len(c) == 2 and re.fullmatch(r"\d", c[1].text))
            if nur_kuerzel and i + 1 < len(zellen) and zellen[i + 1][0].text.strip(":") not in ("Fächer", "Lehrer"):
                c = c + zellen[i + 1]
                i += 1
            i += 1
            offen = [k for k in koepfe if k[2] < c[0].y - 1]
            if not offen or len(c) < 2:
                continue
            unterste = max(k[2] for k in offen)
            reihe = [k for k in offen if unterste - k[2] < 2]
            kopf = max((k for k in reihe if k[1] <= c[0].x0 + 5), key=lambda k: k[1], default=reihe[0])
            n = 2 if len(c) > 2 and re.fullmatch(r"\d", c[1].text) else 1  # «xGmA 1 Bezeichnung»
            getattr(plan, kopf[0]).setdefault(_text(c[:n]), _text(c[n:]))


# ------------------------------------------------------------------ Blöcke
def _kuerzel(texte: list[str]) -> list[str]:
    return [t for t in re.split(r"[\s,/;+]+", " ".join(texte)) if t]


def _zuordnen(e: Eintrag, woerter: list[Wort], haus: str) -> None:
    """Lehrpersonen, Zimmer und Semester aus den nicht fetten Wörtern eines Eintrags."""
    rest = []
    for w in woerter:
        t = w.text
        if haus == "M" and t in ("S1", "S2"):
            e.semester = " / ".join(sorted({*filter(None, e.semester.split(" / ")), t}))
        elif haus == "M" and t == "SS":
            e.zimmer.append(t)
            e.hinweise.append("«SS» vermutlich Singsaal, keine Lehrperson")
        elif RAUM[haus].match(t.rstrip(",") if haus == "M" else t):
            teile = [r for r in t.split(",") if r]
            e.zimmer += teile
            if haus == "H" and t.endswith(",") and w is woerter[-1]:
                e.hinweise.append("Zimmer im PDF abgeschnitten, weitere Räume fehlen")
            if haus == "M" and teile[0].endswith((".", "-")):
                e.hinweise.append("Zimmer im PDF abgeschnitten")
        else:
            rest.append(t)
    e.lehrpersonen += _kuerzel(rest)


def _gruppen_m(zeilen: list[list[Wort]]) -> list[tuple[str, list[Wort]]]:
    """Mettmenriet: Fach (fett), darunter Lehrpersonen und Zimmer; Halbklassen nebeneinander."""
    gruppen: list[dict] = []
    for z in zeilen:
        fette: list[list[Wort]] = []
        for w in (w for w in z if w.fett):
            if fette and w.x0 - fette[-1][-1].x1 < 0.8 * w.hoehe:
                fette[-1].append(w)
            else:
                fette.append([w])
        for f in fette:
            gruppen.append({"fach": _text(f), "x0": f[0].x0, "mitte": (f[0].x0 + f[-1].x1) / 2, "y": f[0].y, "woerter": []})
        for w in (w for w in z if not w.fett):
            darueber = [g for g in gruppen if g["y"] <= w.y + 1]
            if not darueber:
                gruppen.append({"fach": "", "x0": w.x0, "mitte": (w.x0 + w.x1) / 2, "y": w.y, "woerter": [w]})
                continue
            unterste = max(g["y"] for g in darueber)
            reihe = [g for g in darueber if unterste - g["y"] < 2]
            min(reihe, key=lambda g: min(abs(g["mitte"] - (w.x0 + w.x1) / 2), abs(g["x0"] - w.x0)))["woerter"].append(w)
    return [(g["fach"], g["woerter"]) for g in gruppen]


def _gruppen_h(zeilen: list[list[Wort]]) -> list[tuple[str, list[Wort]]]:
    """Hinterbirch: je Zeile Fach (fett), Lehrperson, Zimmer; eine Zeile ohne fettes Fach gehört zur Zeile darüber."""
    gruppen: list[tuple[str, list[Wort]]] = []
    for z in zeilen:
        fett, rest = [w for w in z if w.fett], [w for w in z if not w.fett]
        if fett or not gruppen:
            gruppen.append((_text(fett), rest))
        else:
            gruppen[-1][1].extend(rest)
    return gruppen


def _seite(layout, anmerkungen, quelle: str, datei: str) -> Plan:
    plan = Plan(quelle)
    zeichen, formen = _seite_lesen(layout, anmerkungen)
    sichtbar = [z for z in zeichen if _sichtbar(z, formen)]
    zeilen = _zeilen(sichtbar)
    raster = _raster(zeilen)
    if raster is None:
        plan.hinweise.append("Kein Stundenplan erkannt (Wochentage oder Zeiten fehlen), Seite übersprungen")
        return plan
    _titel(plan, zeilen, raster, datei)
    _legende(plan, zeilen, raster)
    rh = raster.zeilenhoehe
    oben, unten = raster.zeilen[0][2], raster.unten
    bloecke = [f for f in formen if f.art == "flaeche" and f.y1 - f.y0 >= 0.5 * rh
               and 0.1 * raster.breite <= f.x1 - f.x0 <= 1.2 * raster.breite
               and oben - 0.5 * rh <= (f.y0 + f.y1) / 2 <= unten + 0.5 * rh and raster.tag((f.x0 + f.x1) / 2)]
    inhalt: dict[int, list[Zeichen]] = {}
    lose = 0
    for z in sichtbar:
        if not (oben <= z.y <= unten and raster.tag(z.x)) or not z.text.strip():
            continue
        unter = [i for i, b in enumerate(bloecke) if b.nr < z.nr and b.enthaelt(z.x, z.y)]
        if unter:
            inhalt.setdefault(max(unter, key=lambda i: bloecke[i].nr), []).append(z)
        else:
            lose += 1
    if lose:
        plan.hinweise.append("Text im Raster ausserhalb der Blöcke, von Hand prüfen")
    im_raster = [_zeilen(z) for z in inhalt.values()]
    if not plan.haus:
        zahl = {h: sum(bool(re.match(r"^[A-Z]{1,2}-\d" if h == "M" else r"^[A-Z]\d{3}", w.text))
                       for b in im_raster for z in b for w in z) for h in "MH"}
        plan.haus = "M" if zahl["M"] > zahl["H"] else "H" if zahl["H"] else ""
    if not plan.haus:
        plan.hinweise.append("Schulhaus nicht erkannt (keine Zimmer im bekannten Muster), Seite übersprungen")
        return plan
    if plan.klasse:
        plan.klasse = f"{plan.haus}_{plan.klasse}"
    else:
        plan.hinweise.append("Klasse nicht erkannt")
        plan.klasse = f"{plan.haus}_?"

    for i, zs in sorted(inhalt.items(), key=lambda t: (bloecke[t[0]].x0, bloecke[t[0]].y0)):
        b = bloecke[i]
        tag = raster.tag((b.x0 + b.x1) / 2)
        lektionen = []
        for von, bis, y0, y1 in raster.zeilen:
            if min(b.y1, y1) - max(b.y0, y0) < 0.5 * (y1 - y0):
                continue
            mx, my = (b.x0 + b.x1) / 2, (max(b.y0, y0) + min(b.y1, y1)) / 2
            if any(f.nr > b.nr and f.enthaelt(mx, my) and f.x1 - f.x0 >= 0.6 * (b.x1 - b.x0)
                   and f.y1 - f.y0 >= 0.4 * rh for f in formen):
                continue  # an dieser Stelle liegt etwas darüber
            lektionen.append((von, bis))
        if not lektionen:
            plan.hinweise.append(f"{tag}: Block mit Text ohne passende Lektion, von Hand prüfen")
            continue
        for fach, woerter in (_gruppen_m if plan.haus == "M" else _gruppen_h)(_zeilen(zs)):
            e = Eintrag(tag, "", "", fach, wahlfach=fach.startswith("x") if plan.haus == "H" else b.grau)
            _zuordnen(e, woerter, plan.haus)
            for von, bis in lektionen:
                plan.eintraege.append(Eintrag(tag, von, bis, e.fach, list(e.lehrpersonen), list(e.zimmer), e.wahlfach,
                                              e.semester, list(e.hinweise)))
    for f in (f for f in formen if f.art == "bild"):
        tag = raster.tag((f.x0 + f.x1) / 2)
        for von, bis, y0, y1 in raster.zeilen:
            if tag and min(f.y1, y1) - max(f.y0, y0) >= 0.5 * min(y1 - y0, f.y1 - f.y0):
                plan.eintraege.append(Eintrag(tag, von, bis, hinweise=["Feld als Bild eingefügt, im PDF ablesen und ergänzen"]))
    return plan


def lesen(pfad: Path) -> list[Plan]:
    """Alle Klassenpläne eines PDFs (eine Seite = ein Plan)."""
    mittel = PDFResourceManager()
    geraet = PDFPageAggregator(mittel, laparams=None)  # ohne Layoutanalyse: Reihenfolge = Zeichenreihenfolge
    leser = PDFPageInterpreter(mittel, geraet)
    out = []
    with pfad.open("rb") as f:
        for i, seite in enumerate(PDFPage.get_pages(f), 1):
            leser.process_page(seite)
            out.append(_seite(geraet.get_result(), resolve1(seite.annots) or [], f"{pfad.name}, Seite {i}", pfad.stem))
    return out


# ------------------------------------------------------------------ zusammenführen und prüfen
def _neueste(plaene: list[Plan]) -> list[Plan]:
    """Je Klasse nur die neueste Version; Abweichungen zu älteren melden."""
    je_klasse: dict[str, list[Plan]] = {}
    for p in plaene:
        je_klasse.setdefault(p.klasse if not p.klasse.endswith("?") else f"{p.klasse} {p.quelle}", []).append(p)
    out = []
    for ps in je_klasse.values():
        ps.sort(key=lambda p: p.version or dt.date.min, reverse=True)
        neu = ps[0]
        for alt in ps[1:]:
            a, n = {e.schluessel() for e in alt.eintraege}, {e.schluessel() for e in neu.eintraege}
            stand = [p.version.strftime("%d.%m.%Y") if p.version else "ohne Datum" for p in (neu, alt)]
            text = f"Mehrere Versionen: verwendet {neu.quelle} ({stand[0]}), nicht {alt.quelle} ({stand[1]}); "
            text += f"{len(n - a)} Einträge neu oder geändert, {len(a - n)} entfallen" if a != n else "Inhalt gleich"
            if neu.version == alt.version and a != n:
                text += ". Gleicher Stand, bitte von Hand entscheiden"
            neu.hinweise.append(text)
        out.append(neu)
    return sorted(out, key=lambda p: p.klasse)


def _name_aus_klp(kuerzel: str, klp: str) -> str:
    for person in re.split(r"\s*(?:/|,|&| und )\s*", klp):
        t = person.split()
        if len(t) >= 2 and kuerzel.lower() in ((t[0][:2] + t[-1][:2]).lower(), (t[-1][:2] + t[0][:2]).lower()):
            return person
    return ""


def zusammenfuehren(plaene: list[Plan]) -> tuple[list[dict], list[tuple[str, str, str]]]:
    """Zeilen für die Tabelle und Hinweise (Klasse, Quelle, Text) aus allen gelesenen Plänen."""
    hinweise = [(p.klasse, p.quelle, h) for p in plaene if not p.eintraege for h in p.hinweise or ["Keine Einträge gefunden"]]
    legende: dict[tuple[str, str], dict[str, str]] = {}
    for p in plaene:  # gemeinsame Legende je Schulhaus: einzelne sind am Seitenende abgeschnitten
        for art in ("faecher", "lehrpersonen"):
            ziel = legende.setdefault((p.haus, art), {})
            for k, v in getattr(p, art).items():
                if len(v) > len(ziel.get(k, "")):
                    ziel[k] = v
    plaene = _neueste([p for p in plaene if p.eintraege])
    voll = {}
    for p in plaene:
        for e in p.eintraege:
            if e.fach and e.lehrpersonen and not e.hinweise:
                voll.setdefault((p.haus, e.tag, e.von, tuple(e.lehrpersonen)), []).append((p.klasse, e))
    zeilen = []
    for p in plaene:
        hinweise += [(p.klasse, p.quelle, h) for h in p.hinweise]
        faecher, lps = legende[p.haus, "faecher"], legende[p.haus, "lehrpersonen"]
        for e in sorted(p.eintraege, key=lambda e: (TAGE.index(e.tag), e.von)):
            bezeichnung = faecher.get(e.fach, "")
            if e.fach and p.haus == "M" and e.wahlfach:
                _ergaenzen(e, voll.get((p.haus, e.tag, e.von, tuple(e.lehrpersonen)), []), faecher)
                bezeichnung = faecher.get(e.fach, "")
            if e.fach and not bezeichnung:
                moeglich = [k for k in faecher if k.startswith(e.fach + " ")]
                if len(moeglich) == 1:
                    bezeichnung = faecher[moeglich[0]]
                else:
                    e.hinweise.append(f"Fach «{e.fach}» nicht eindeutig: {', '.join(sorted(moeglich))}" if moeglich
                                      else f"Fach «{e.fach}» fehlt in der Legende oder ist abgeschnitten")
            namen = []
            for k in e.lehrpersonen:
                name = lps.get(k, "")
                if not name and (name := _name_aus_klp(k, p.klassenlehrperson)):
                    e.hinweise.append(f"Lehrperson «{k}» fehlt in der Legende, Name aus der Klassenlehrperson vermutet")
                elif not name:
                    e.hinweise.append(f"Lehrperson «{k}» fehlt in der Legende")
                namen.append(name or "?")
            if e.fach:
                e.hinweise += [t for fehlt, t in ((not e.lehrpersonen, "Lehrperson fehlt"), (not e.zimmer, "Zimmer fehlt")) if fehlt]
            elif e.lehrpersonen or e.zimmer:
                e.hinweise.append("Fach fehlt")
            zeilen.append(dict(zip(SPALTEN, (
                SCHULHAUS[p.haus], p.klasse, p.klassenlehrperson, e.tag, e.von, e.bis, None, e.fach, bezeichnung,
                " / ".join(e.lehrpersonen), " / ".join(namen), " / ".join(e.zimmer),
                "Wahlfach" if e.wahlfach else "Pflichtunterricht" if e.fach else "", e.semester,
                "; ".join(dict.fromkeys(e.hinweise))))))
    return zeilen, hinweise


def _ergaenzen(e: Eintrag, treffer: list[tuple[str, Eintrag]], faecher: dict[str, str]) -> None:
    """Gekürzte Wahlfächer aus derselben Lektion (Tag, Zeit, Lehrperson) eines anderen Klassenplans ergänzen."""
    if e.fach not in faecher:
        voll = {(k, t.fach) for k, t in treffer if t.fach.startswith(e.fach) and t.fach in faecher}
        if len({f for _, f in voll}) == 1:
            klasse, fach = min(voll)
            e.hinweise.append(f"Fach «{e.fach}» ergänzt aus {klasse}")
            e.fach = fach
    if len(e.zimmer) == 1 and e.zimmer[0].endswith((".", "-")):
        voll = {(k, z) for k, t in treffer for z in t.zimmer if z.startswith(e.zimmer[0])}
        if len({z for _, z in voll}) == 1:
            klasse, zimmer = min(voll)
            e.hinweise = [h for h in e.hinweise if h != "Zimmer im PDF abgeschnitten"] + [f"Zimmer «{e.zimmer[0]}» ergänzt aus {klasse}"]
            e.zimmer = [zimmer]


def lektionen_zuordnen(zeilen: list[dict], lektionen: list[dict]) -> list[str]:
    """Lektions-ID je Schulhaus und Startzeit eintragen (`lektionen` = Antwort von `GET /api/v1/lessons`)."""
    ids = {(x["schulhaus"], _minuten(x["von"])): x["id"] for x in lektionen if ZEIT.fullmatch(str(x.get("von", "")))}
    fehlend = set()
    for z in zeilen:
        z["Lektions-ID"] = ids.get((z["Schulhaus"], _minuten(z["Lektionsstart"])))
        if z["Lektions-ID"] is None:
            fehlend.add(f"{z['Schulhaus']}: keine Escola-Lektion um {z['Lektionsstart']}")
            z["Hinweis"] = "; ".join(filter(None, (z["Hinweis"], "keine Escola-Lektion zu dieser Zeit")))
    return sorted(fehlend)


def abgleich(zeilen: list[dict], zuordnung: dict) -> dict:
    """Body je Klasse für `POST /api/v1/classes/{id}/timetable/matching`. Was sich nicht sicher zuordnen lässt, steht unter
    `nicht_uebernommen` und fehlt im Body. `loeschen` bleibt immer aus."""
    out: dict[str, dict] = {}
    for z in zeilen:
        klasse = out.setdefault(z["Klasse"], {"body": {"eintraege": [], "loeschen": False}, "nicht_uebernommen": []})
        fehlt = [] if z["Lektions-ID"] else ["Lektions-ID"]
        ids = {}
        for art, spalte in (("faecher", "Fach"), ("raeume", "Zimmer"), ("lehrpersonen", "Lehrperson (Kürzel)")):
            kuerzel = [k for k in z[spalte].split(" / ") if k]
            ids[art] = [zuordnung.get(art, {}).get(k) for k in kuerzel]
            fehlt += [f"{spalte} «{k}»" for k, i in zip(kuerzel, ids[art]) if not isinstance(i, int)]
        if not z["Fach"]:
            fehlt.append("Fach")
        if "abgeschnitten, weitere Räume fehlen" in z["Hinweis"]:
            fehlt.append("weitere Zimmer")
        if z["Semester"]:
            fehlt.append(f"Semester {z['Semester']} (der Abgleich kennt keine Semester)")
        if fehlt:
            klasse["nicht_uebernommen"].append({"tag": z["Wochentag"], "von": z["Lektionsstart"], "fach": z["Fach"], "fehlt": fehlt})
            continue
        eintrag = {"tag": TAG_CODE[z["Wochentag"]], "lektion_id": z["Lektions-ID"], "fach_id": ids["faecher"][0]}
        # Leeres Zimmer bzw. leere Lehrperson heisst «unbekannt», nicht «keine»: Feld weglassen, Escola behält den Stand
        eintrag.update({k: v for k, v in (("raum_ids", ids["raeume"]), ("lehrperson_ids", ids["lehrpersonen"])) if v})
        klasse["body"]["eintraege"].append(eintrag)
    return out


def zuordnung_vorlage(zeilen: list[dict]) -> dict:
    return {art: {k: None for k in sorted({k for z in zeilen for k in z[spalte].split(" / ") if k})}
            for art, spalte in (("faecher", "Fach"), ("raeume", "Zimmer"), ("lehrpersonen", "Lehrperson (Kürzel)"))}


# ------------------------------------------------------------------ Ausgabe
def excel(zeilen: list[dict], hinweise: list[tuple[str, str, str]], ziel: Path) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook()
    for ws, kopf, daten, breiten in (
            (wb.active, SPALTEN, [[z[s] for s in SPALTEN] for z in zeilen],
             (13, 9, 24, 12, 12, 12, 11, 10, 26, 14, 30, 14, 17, 10, 70)),
            (wb.create_sheet(), ("Klasse", "Quelle", "Hinweis"), hinweise, (12, 40, 110))):
        ws.append(kopf)
        for c in ws[1]:
            c.font = Font(bold=True)
        for zeile in daten:
            ws.append(zeile)
            for c in ws[ws.max_row]:
                if c.data_type == "f":  # Text aus dem PDF nie als Formel ausführen
                    c.data_type = "s"
            if kopf is SPALTEN and zeile[-1]:
                for c in ws[ws.max_row]:
                    c.fill = PatternFill("solid", fgColor="FFF2CC")
        for c, b in zip(ws[1], breiten):
            ws.column_dimensions[c.column_letter].width = b
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
    wb.worksheets[0].title, wb.worksheets[1].title = "Stundenplan", "Hinweise"
    wb.save(ziel)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Stundenplan-PDF in eine Tabelle umwandeln, eine Zeile pro Lektion")
    ap.add_argument("quellen", nargs="+", type=Path, help="PDF-Dateien oder Ordner mit PDFs")
    ap.add_argument("--ausgabe", type=Path, default=Path("Stundenplan.xlsx"), help="Excel-Datei (Vorgabe: Stundenplan.xlsx)")
    ap.add_argument("--lektionen", type=Path, help="gespeicherte Antwort von GET /api/v1/lessons (JSON), füllt die Lektions-ID")
    ap.add_argument("--zuordnung", type=Path, help="Kürzel → Escola-IDs (JSON); schreibt zusätzlich …_Abgleich.json")
    a = ap.parse_args(argv)
    pdfs = sorted({p for q in a.quellen for p in (q.rglob("*.pdf") if q.is_dir() else [q])})
    fehlend = [p for p in pdfs if not p.is_file()]
    if fehlend or not pdfs:
        print(f"Nicht gefunden: {', '.join(map(str, fehlend)) or 'keine PDF-Dateien'}", file=sys.stderr)
        return 2
    if a.zuordnung and not a.lektionen:
        print("--zuordnung braucht auch --lektionen", file=sys.stderr)
        return 2
    zeilen, hinweise = zusammenfuehren([s for p in pdfs for s in lesen(p)])
    if a.lektionen:
        hinweise += [("", a.lektionen.name, t) for t in lektionen_zuordnen(zeilen, json.loads(a.lektionen.read_text(encoding="utf-8")))]
    excel(zeilen, hinweise, a.ausgabe)
    mit = sum(bool(z["Hinweis"]) for z in zeilen)
    print(f"{len({z['Klasse'] for z in zeilen})} Klassen, {len(zeilen)} Zeilen, davon {mit} mit Hinweis → {a.ausgabe}")
    if a.zuordnung:
        d = abgleich(zeilen, json.loads(a.zuordnung.read_text(encoding="utf-8")))
        pfad = a.ausgabe.with_name(a.ausgabe.stem + "_Abgleich.json")
        pfad.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Abgleich: {sum(len(k['body']['eintraege']) for k in d.values())} Einträge, "
              f"{sum(len(k['nicht_uebernommen']) for k in d.values())} nicht übernommen → {pfad}")
    else:
        pfad = a.ausgabe.with_name(a.ausgabe.stem + "_Zuordnung_leer.json")
        pfad.write_text(json.dumps(zuordnung_vorlage(zeilen), ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Vorlage für die Escola-IDs → {pfad}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
