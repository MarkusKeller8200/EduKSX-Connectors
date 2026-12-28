#!/usr/bin/env python3
"""
CMI → Escola Converter (Lernendendossier → Escola-Importvorlage SuS)
====================================================================

Liest einen CMI-Export „Lernendendossier“ (.xlsx) und befüllt die
Escola-Importvorlage für Schülerinnen und Schüler (.xlsx).

Verwendung:
    python3 cmi2escola.py CMI_Export.xlsx                       # → Escola_Import_pro_Klasse_<CMI>.xlsx + Bericht
    python3 cmi2escola.py CMI_Export.xlsx --vorlage ESCOLA_Vorlage.xlsx   # zusätzlich alte Importvorlage füllen
    python3 cmi2escola.py ... --klassen escola_klassen_2026-11-14.csv     # ältere CMI-Exporte ohne „Schulklassendossier“
    python3 cmi2escola.py ... --nur-mit-klasse        # SuS ohne CMI-Klasse weglassen

Hauptausgabe (ab 24.11.2026): eine Arbeitsmappe mit einem Blatt pro Escola-Klasse.
In Escola: Personen → „Schüler:innen (Klassen)“ → Klasse wählen → Import → ERGÄNZEN →
Blatt der Klasse kopieren (inkl. Kopfzeile) → einfügen → Spaltenzuordnung prüfen → Daten importieren.
Stand nach den Korrekturen von Escola vom 27.11.2026 (#335): „Vertreter n Abteilung (Firma)“ bricht den Import nicht
mehr ab, Geburtstag und Berechtigung der Vertreter werden übernommen. Der Converter gibt alle drei mit.
Escola teilt die SuS ab dem Importtag ein → Beginn danach in der Schullaufbahn auf Schuljahresbeginn setzen.

Optional --klassen: CSV aus escola-stammdaten.js (Spalten id;typ;gruppe;name;bezeichnung;klassenlehrperson).
Damit wird „eigentliche Klasse“ (z. B. H_A1a) über Schulhaus + Stufe + Abteilung +
Klassenlehrperson ermittelt. Ohne CSV bleibt die Spalte leer.

Neben der Importdatei wird ein Prüfbericht (<Ausgabe>_Bericht.xlsx) geschrieben,
der alle Auffälligkeiten pro Person auflistet.

Abhängigkeit: openpyxl  (pip install openpyxl)
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
import unicodedata
from pathlib import Path

import openpyxl

# ---------------------------------------------------------------------------
# Konfiguration – hier anpassen, wenn sich CMI-Export oder Escola-Vorlage ändern
# ---------------------------------------------------------------------------

VORLAGE_HEADER_ROW = 2      # Zeile mit den Spaltennamen in der Escola-Vorlage
VORLAGE_FIRST_DATA_ROW = 3

# Ausgabewerte für Auswahlfelder
GESCHLECHT = {"männlich": "m", "weiblich": "w"}
# Werte wie im Escola-Export: EB / IB / Keine (seit 27.11.2026 übernommen). CMI kennt nur „Korr. berechtigt“ True/False.
BERECHTIGT = {True: "EB", False: "IB"}

# Escola-Feld der Vertreter → mögliche Spalten im CMI-Export (nach „ERZ1 “ bzw. „ERZ2 “). Die Namen sind Annahmen: Im
# Export vom 24.11.2026 sind diese Spalten nicht belegt. Fehlt eine Spalte, bleibt das Feld weg.
ERZ_ZUSATZ = {
    "Geburtstag": ("Geburtsdatum", "Geburtstag"),
    "Firma": ("Firma", "Arbeitgeber"),
    "Abteilung (Firma)": ("Abteilung (Firma)", "Abteilung"),
}

# Spalten der Import-Arbeitsmappe (exakt die Escola-Feldnamen, damit das Auto-Matching greift).
# „Eintrittsdatum Oberstufe“ ordnet Escola seit dem 27.11.2026 selbst zu; in der Zuordnung trotzdem kontrollieren.
IMPORT_SPALTEN = [
    "Name", "Vorname", "Geschlecht", "Mobiltelefon", "E-Mail privat", "E-Mail Geschäft/Schule", "Heimatort",
    "Nationalität", "Konfession", "AHV-Nummer", "Geburtstag",
] + [f"Vertreter {n} {f}" for n in (1, 2) for f in (
    "Name", "Vorname", "Geschlecht", "Funktion", "Geburtstag", "Umgangssprache", "Strasse", "PLZ", "Ort", "Telefon privat",
    "Telefon 2 privat", "Mobiltelefon", "Firma", "Abteilung (Firma)", "Telefon Geschäft", "Telefon Geschäft 2",
    "E-Mail Geschäft", "E-Mail privat",
    "ist erziehungsberechtigt/informationsberechtigt")] + [
    "Notfall-Telefon: Nummer", "Notfall-Telefon: Person", "Notfall-Telefon 2: Nummer", "Notfall-Telefon 2: Person",
    "Eintrittsdatum", "Eintrittsdatum Oberstufe", "Austrittsdatum", "Fremd-ID", "Weitere Bemerkungen (Gesundheit)",
]

# Escola-Klassen-IDs (Stand 24.11.2026, Transferformular) – nur zur Orientierung im Übersichtsblatt
KLASSEN_ID = {"H_A1a": 92, "H_A1b": 93, "H_A1c": 94, "H_A1d": 95, "H_A2a": 96, "H_A2b": 97, "H_A2c": 98, "H_A2d": 99,
    "H_A2e": 100, "H_A3a": 101, "H_A3b": 102, "H_A3c": 103, "H_A3d": 104, "H_B1a": 105, "H_B1b": 106, "H_B1c": 107,
    "H_B1d": 108, "H_B2a": 109, "H_B2b": 110, "H_B2c": 111, "H_B2d": 112, "H_B3a": 113, "H_B3b": 114, "H_B3c": 115,
    "H_C1a": 116, "H_C2a": 117, "H_C2b": 118, "H_C3a": 119, "TEST_A1a": 120, "M_A1a": 65, "M_A1b": 66, "M_A1c": 67,
    "M_A1d": 68, "M_A1e": 69, "M_A2a": 70, "M_A2b": 71, "M_A2c": 72, "M_A2d": 73, "M_A3e": 74, "M_A3f": 75,
    "M_A3g": 76, "M_A3h": 77, "M_B1a": 78, "M_B1b": 79, "M_B1c": 80, "M_B2a": 81, "M_B2b": 82, "M_B2c": 83,
    "M_B3e": 84, "M_B3f": 85, "M_C1a": 86, "M_C1b": 87, "M_C2a": 88, "M_C3b": 89, "M_C3c": 90, "M_C3d": 91}

# E-Mail-Adressen dieser Domains gelten als Schuladresse (nicht „privat“)
SCHUL_DOMAINS = ("edu.sekbuelach.ch",)

# CMI hat bei den Erziehungsberechtigten die E-Mail-Spalten faktisch vertauscht:
# „Email Geschäft“ enthält v. a. gmail/hotmail/bluewin, „Email“ Firmenadressen.
# True = so übernehmen, wie es effektiv drinsteht (empfohlen).
ERZ_EMAIL_VERTAUSCHT = True

# Korrespondenzsprache aus CMI → in welche Escola-Spalten?
# (CMI kennt keine Mutter-/Umgangssprache der SuS, nur die Sprache für Elternpost.)
KORRESPONDENZSPRACHE_ZIEL = ["Vertreter 1 Umgangssprache", "Vertreter 2 Umgangssprache"]

# Schreibweisen vereinheitlichen (Escola hat Auswahllisten)
NATIONALITAET_MAP = {
    "Türkiye": "Türkei",
    "Grossbritannien": "Vereinigtes Königreich",
    "Vereinigtes Königreich Großbritannien": "Vereinigtes Königreich",
    "Slowakische Republik": "Slowakei",
    "Russische Föderation": "Russland",
    "Bosnien-Herzegowina": "Bosnien und Herzegowina",
}
SPRACHE_MAP = {
    "Detusch": "Deutsch",
    "ukrainisch": "Ukrainisch",
    "chinesisch": "Chinesisch",
    "übrige Ostasiatische Sprache": "Übrige ostasiatische Sprachen",
    "Spanische Sprachen": "Spanisch",
}
# Werte, die als „leer“ behandelt werden
LEERWERTE = {"", "???", "-", "unbekannt"}

SCHULHAUS_PREFIX = {"Hinterbirch": "H", "Mettmenriet": "M"}

# ---------------------------------------------------------------------------
# Hilfsfunktionen
# ---------------------------------------------------------------------------

def clean(v) -> str:
    if v is None:
        return ""
    s = str(v).replace("_x000d_", "").replace("\r", "")
    s = re.sub(r"[ \t]+", " ", s).strip()
    return "" if s in LEERWERTE else s


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if c.isalnum() or c == " ").strip()


def split_phones(s: str) -> list[str]:
    return [p.strip() for p in re.split(r"\s*/\s*", s) if p.strip()]


PHONE_RE = re.compile(r"^\+?[\d ]{9,}$")


class Zeile:
    """Eine CMI-Zeile mit Zugriff per Spaltenname (bei Doppelnamen: erste Spalte)."""

    def __init__(self, header: list[str], values: tuple):
        self._d: dict[str, str] = {}
        for h, v in zip(header, values):
            if h and h not in self._d:
                self._d[h] = clean(v)

    def __getitem__(self, k: str) -> str:
        return self._d.get(k, "")


# ---------------------------------------------------------------------------
# Klassen-Zuordnung (optional, über Escola-Stammdaten-CSV)
# ---------------------------------------------------------------------------

class KlassenResolver:
    def __init__(self, csv_path: Path | None):
        self.klassen = []
        if not csv_path:
            return
        with open(csv_path, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f, delimiter=";"):
                if r.get("typ", "Klasse") != "Klasse":
                    continue
                self.klassen.append(r)

    def finde(self, schulhaus: str, stufe: str, abteilung: str, klp: str) -> tuple[str, str]:
        """→ (Klassenname, Hinweis)"""
        if not self.klassen or not (schulhaus and stufe and abteilung):
            return "", ""
        prefix = f"{SCHULHAUS_PREFIX.get(schulhaus, schulhaus[:1])}_{abteilung}{stufe}"
        kandidaten = [k for k in self.klassen if k["name"].startswith(prefix)]
        if len(kandidaten) == 1:
            return kandidaten[0]["name"], ""
        if not kandidaten:
            return "", f"keine Escola-Klasse {prefix}*"
        klp_tokens = set(norm(klp).split())
        treffer = [k for k in kandidaten
                   if klp_tokens and klp_tokens & set(norm(k.get("klassenlehrperson", "")).split())]
        if len(treffer) == 1:
            return treffer[0]["name"], ""
        namen = ", ".join(k["name"] for k in (treffer or kandidaten))
        return "", f"Klasse nicht eindeutig ({namen}), KLP {klp}"


# ---------------------------------------------------------------------------
# Umwandlung einer Person
# ---------------------------------------------------------------------------

def notfall_parsen(s: str, nr: int = 1) -> tuple[str, str]:
    """'1. Muster Hans (079 … / 078 …) / 2. …' → (Nummer, Person) des nr-ten Eintrags"""
    if not s:
        return "", ""
    teile = re.split(r"(?:^|\s/\s)(?=\d\.\s)", s.strip())
    eintrag = next((t for t in teile if t.strip().startswith(f"{nr}.")), "")
    if not eintrag:
        return "", ""
    m = re.match(r"\s*\d\.\s*(.*?)\s*\(([^)]*)\)", eintrag)
    if m:
        return split_phones(m.group(2))[0] if m.group(2) else "", m.group(1)
    m = re.match(r"\s*\d\.\s*([+\d ][\d ]{8,})", eintrag)
    return (m.group(1).strip(), "") if m else ("", "")


def heimatort(s: str) -> str:
    # Nur echte Bürgerorte „Ort (KT)“ – Ländernamen wie „Schweiz“ oder „Kosovo“ sind keine Heimatorte
    return s if re.search(r"\([A-Z]{2}\)$", s) else ""


def umwandeln(z: Zeile, resolver: KlassenResolver) -> tuple[dict, list[str]]:
    o: dict[str, str] = {}
    w: list[str] = []

    # --- Schüler:in ---
    o["Name"] = z["Name"]
    o["Vorname"] = z["Vorname"]
    o["Geschlecht"] = GESCHLECHT.get(z["Geschlecht"], z["Geschlecht"])

    mobil = z["Mobil"]
    if mobil:
        if not PHONE_RE.match(mobil):
            w.append(f"Mobil SuS nicht übernommen: „{mobil}“")
        else:
            o["Mobiltelefon"] = mobil

    priv, gesch = z["E-Mail Privat"], z["E-Mail Geschäft"]
    schul = [e for e in (gesch, priv) if e and e.lower().endswith(SCHUL_DOMAINS)]
    o["E-Mail Geschäft/Schule"] = schul[0] if schul else gesch
    if priv and not priv.lower().endswith(SCHUL_DOMAINS) and priv != o["E-Mail Geschäft/Schule"]:
        o["E-Mail privat"] = priv

    h_raw = z["Heimatort (Kanton)"]
    o["Heimatort"] = heimatort(h_raw)
    if h_raw and not o["Heimatort"]:
        w.append(f"Heimatort „{h_raw}“ ist kein Bürgerort → leer")

    nat = z["Nationalität"]
    o["Nationalität"] = NATIONALITAET_MAP.get(nat, nat)
    if "/" in nat:
        w.append(f"Doppelte Nationalität „{nat}“ – in Escola prüfen")

    o["Konfession"] = z["Konfession"]
    o["AHV-Nummer"] = z["Sozialversicherungsnummer"]
    o["Geburtstag"] = z["Geburtsdatum"]

    sprache = z["Korrespondenzsprache"]
    sprache = SPRACHE_MAP.get(sprache, sprache)

    # --- Vertreter 1 / 2 ---
    funktionen = [f.strip() for f in z["Bezugspersonen"].split("\n") if f.strip()]
    for n, erz in ((1, "ERZ1"), (2, "ERZ2")):
        if not (z[f"{erz} Name"] or z[f"{erz} Vorname"]):
            continue
        p = f"Vertreter {n} "
        o[p + "Name"] = z[f"{erz} Name"]
        o[p + "Vorname"] = z[f"{erz} Vorname"]
        o[p + "Geschlecht"] = GESCHLECHT.get(z[f"{erz} Geschlecht"], z[f"{erz} Geschlecht"])
        # Reihenfolge in „Bezugspersonen“ entspricht NICHT immer ERZ1/ERZ2 →
        # Funktion primär aus dem Geschlecht ableiten, Reihenfolge nur als Rückfall
        g = z[f"{erz} Geschlecht"]
        rolle = {"weiblich": "Mutter", "männlich": "Vater"}.get(g)
        if rolle and (rolle in funktionen or not funktionen):
            # ohne Spalte „Bezugspersonen“ (neueres Exportlayout) direkt aus dem Geschlecht
            o[p + "Funktion"] = rolle
        elif not g and len(funktionen) >= n:
            o[p + "Funktion"] = funktionen[n - 1].strip()
        elif "Kontaktperson" in funktionen:
            o[p + "Funktion"] = "Kontaktperson"
            w.append(f"{erz}: Funktion unklar → Kontaktperson (CMI: {' / '.join(funktionen)})")
        else:
            w.append(f"{erz}: Funktion unklar (CMI: {' / '.join(funktionen) or '–'}, Geschlecht {g or '–'})")
        o[p + "Strasse"] = z[f"{erz} Strasse"]
        o[p + "PLZ"] = z[f"{erz} PLZ"]
        o[p + "Ort"] = z[f"{erz} Ort"]
        for feld, spalten in ERZ_ZUSATZ.items():
            o[p + feld] = next((z[f"{erz} {s}"] for s in spalten if z[f"{erz} {s}"]), "")

        tel = split_phones(z[f"{erz} Tel Privat"])
        mob = split_phones(z[f"{erz} Mobil"])
        tg = split_phones(z[f"{erz} Tel Geschäft"])
        if mob:
            o[p + "Mobiltelefon"] = mob[0]
        if tel:
            o[p + "Telefon privat"] = tel[0]
        rest_privat = tel[1:] + mob[1:]
        if rest_privat:
            o[p + "Telefon 2 privat"] = rest_privat[0]
            if len(rest_privat) > 1:
                w.append(f"{erz}: weitere Nummern nicht übernommen: {', '.join(rest_privat[1:])}")
        if tg:
            o[p + "Telefon Geschäft"] = tg[0]
            if len(tg) > 1:
                o[p + "Telefon Geschäft 2"] = tg[1]

        e_priv, e_gesch = z[f"{erz} Email Geschäft"], z[f"{erz} Email"]
        if not ERZ_EMAIL_VERTAUSCHT:
            e_priv, e_gesch = e_gesch, e_priv
        if e_priv:
            o[p + "E-Mail privat"] = e_priv
        if e_gesch and e_gesch != e_priv:
            o[p + "E-Mail Geschäft"] = e_gesch
        if not (e_priv or e_gesch):
            w.append(f"{erz} ohne E-Mail (Escola-App-Onboarding nicht möglich)")

        korr = z[f"{erz} Korr. berechtigt"]
        if korr in ("True", "False"):
            o[f"Vertreter {n} ist erziehungsberechtigt/informationsberechtigt"] = BERECHTIGT[korr == "True"]
            if korr == "False":
                w.append(f"{erz} {z[erz + ' Vorname']} {z[erz + ' Name']}: in CMI nicht korrespondenzberechtigt → "
                         f"als „IB“ importiert, in Escola prüfen (bei bestehenden Personen wirkt nur ÜBERSCHREIBEN)")

        for ziel in KORRESPONDENZSPRACHE_ZIEL:
            if ziel.startswith(p) and sprache:
                o[ziel] = sprache
    for ziel in KORRESPONDENZSPRACHE_ZIEL:
        if not ziel.startswith("Vertreter") and sprache:
            o[ziel] = sprache

    if not (z["ERZ1 Name"] or z["ERZ2 Name"]):
        w.append("keine Erziehungsberechtigten erfasst")

    # --- Notfall ---
    nr, person = notfall_parsen(z["Notfallkontakte"], 1)
    if nr:
        o["Notfall-Telefon: Nummer"] = nr
        o["Notfall-Telefon: Person"] = person
    nr2, person2 = notfall_parsen(z["Notfallkontakte"], 2)
    if nr2 and nr2 != nr:
        o["Notfall-Telefon 2: Nummer"] = nr2
        o["Notfall-Telefon 2: Person"] = person2

    # --- Schule ---
    stufe_m = re.match(r"(\d)\.\s*Abteilung\s+([A-Z])", z["Klassenstufe"])
    stufe, abteilung = (stufe_m.group(1), stufe_m.group(2)) if stufe_m else ("", "")
    # „Abteilung (Sek)“ bleibt leer: In Escola ist die Abteilung eine Unterteilung für Wahlfächer
    # (meist 3. Sek) bzw. Sport (Knaben/Mädchen) – NICHT die Stufe A/B/C. Diese steckt im Klassennamen (H_A3c).
    if not z["Klassenstufe"]:
        w.append("keine Klasse in CMI")
    # Neueres Exportlayout: „Schulklassendossier“ = „H_A3c - Muster“ → Escola-Klassenname direkt
    # ACHTUNG: „eigentliche Klasse“ der Importvorlage ist in Escola die JAHRGANGSSTUFE (eigentliche_klasse),
    # nicht die Klasse. Die Klasse (z. B. H_A3c) wird beim Import nicht gesetzt (Testimport 24.11.2026) →
    # sie geht ins Blatt „Klassenzuteilung“ des Berichts (für Transfer per Escola oder Escola-API).
    dossier = z["Schulklassendossier"]
    if dossier:
        klasse = dossier.split(" - ")[0].strip()
    else:
        klasse, hinweis = resolver.finde(z["Schulhaus"], stufe, abteilung, z["Klassenlehrperson"])
        if hinweis:
            w.append(hinweis)
    o["_klasse"] = klasse

    o["Eintrittsdatum"] = z["Schuleintritt"]
    o["Eintrittsdatum Oberstufe"] = z["Schuleintritt"]
    o["Austrittsdatum"] = z["Schulaustritt"]
    o["Fremd-ID"] = z["Schlüssel Fremdsystem"]

    med = z["Medizinische Informationen"]
    if med:
        o["Weitere Bemerkungen (Gesundheit)"] = med

    return {k: v for k, v in o.items() if v}, w


# ---------------------------------------------------------------------------
# Hauptprogramm
# ---------------------------------------------------------------------------

def main(argv=None) -> int:
    from openpyxl.styles import Font, PatternFill, Alignment
    ap = argparse.ArgumentParser(description="CMI Lernendendossier → Escola-Import (ein Blatt pro Klasse)")
    ap.add_argument("cmi", type=Path, help="CMI-Export Lernendendossier (.xlsx)")
    ap.add_argument("vorlage_pos", type=Path, nargs="?", help=argparse.SUPPRESS)
    ap.add_argument("--vorlage", type=Path, help="zusätzlich die alte Escola-Importvorlage (.xlsx) füllen")
    ap.add_argument("-o", "--out", type=Path, help="Ausgabedatei (Standard: Escola_Import_pro_Klasse_<CMI-Dateiname>.xlsx)")
    ap.add_argument("--klassen", type=Path, help="Escola-Klassen-CSV (aus escola-stammdaten.js) für ältere CMI-Exporte")
    ap.add_argument("--nur-mit-klasse", action="store_true", help="SuS ohne Klasse in CMI weglassen")
    ap.add_argument("--schulhaus", choices=list(SCHULHAUS_PREFIX), help="nur dieses Schulhaus exportieren")
    a = ap.parse_args(argv)
    vorlage = a.vorlage or a.vorlage_pos

    out = a.out or a.cmi.with_name(f"Escola_Import_pro_Klasse_{a.cmi.stem}.xlsx")
    resolver = KlassenResolver(a.klassen)

    ws_in = openpyxl.load_workbook(a.cmi, read_only=True).worksheets[0]
    rows = ws_in.iter_rows(values_only=True)
    header = [clean(h) for h in next(rows)]
    for pflicht in ("Name", "Vorname", "Sozialversicherungsnummer", "ERZ1 Name"):
        if pflicht not in header:
            sys.exit(f"Spalte „{pflicht}“ fehlt im CMI-Export – ist das ein Lernendendossier-Export?")

    personen = []          # (klasse, daten, z)
    bericht = []
    gesehen_ahv: dict[str, str] = {}
    n_total = 0
    for values in rows:
        if not any(values):
            continue
        z = Zeile(header, values)
        n_total += 1
        if a.nur_mit_klasse and not z["Klassenstufe"]:
            continue
        if a.schulhaus and z["Schulhaus"] != a.schulhaus:
            continue
        daten, warnungen = umwandeln(z, resolver)
        klasse = daten.pop("_klasse", "") or "OHNE_KLASSE"
        ahv = daten.get("AHV-Nummer", "")
        if not ahv:
            warnungen.append("keine AHV-Nummer")
        elif ahv in gesehen_ahv:
            warnungen.append(f"AHV-Nummer doppelt ({gesehen_ahv[ahv]})")
        else:
            gesehen_ahv[ahv] = f"{daten.get('Name', '')} {daten.get('Vorname', '')}"
        unbekannt = [k for k in daten if k not in IMPORT_SPALTEN]
        if unbekannt:
            sys.exit(f"Interner Fehler – Felder ohne Importspalte: {unbekannt}")
        personen.append((klasse, daten, z))
        for wtext in warnungen:
            bericht.append((klasse, daten.get("Name", ""), daten.get("Vorname", ""), z["Schulhaus"], wtext))

    # --- Import-Arbeitsmappe: Übersicht + ein Blatt pro Klasse ---
    klassen = sorted({k for k, _, _ in personen}, key=lambda k: (k == "OHNE_KLASSE", k))
    wb = openpyxl.Workbook()
    ue = wb.active
    ue.title = "Übersicht"
    bold = Font(name="Arial", bold=True)
    ue.append(["Escola-Import pro Klasse – Ablauf"])
    ue["A1"].font = Font(name="Arial", bold=True, size=13)
    for t in ["1. Escola → Verwaltung → Personen → Gruppe „Schüler:innen (Klassen)“ → Klasse wählen (siehe Liste).",
              "2. „Import“ → Option ERGÄNZEN → Weiter.",
              "3. Hier das Blatt der Klasse öffnen, alles markieren (Ctrl+A), kopieren und in Escola ins Textfeld einfügen → „Datensätze importieren“.",
              "4. Spaltenzuordnung prüfen: „Eintrittsdatum Oberstufe“ muss zugeordnet sein (seit 27.11.2026 automatisch). Keine Spalte darf doppelt belegt sein. → „Daten importieren“ (Meldung „Es wurden n Personen erstellt“).",
              "5. Escola teilt ab dem Importtag ein → in der Schullaufbahn den Beginn auf „Schuljahresbeginn“ bzw. das Eintrittsdatum setzen (Skript geplant). „Importiert am“ eintragen.",
              "6. Prüfbericht abarbeiten.",
              "OHNE_KLASSE: diese SuS haben in CMI keine Klasse – in „Zukünftige Schüler:innen (ohne Klasse)“ importieren."]:
        ue.append([t])
    ue.append([])
    ue.append(["Klasse", "Escola-Klassen-ID", "Anzahl SuS", "Blatt", "Importiert am", "Bemerkung"])
    erste = ue.max_row + 1
    for c in ue[ue.max_row]:
        c.font = bold
    for k in klassen:
        n = sum(1 for kk, _, _ in personen if kk == k)
        ue.append([k, KLASSEN_ID.get(k, ""), n, k[:31], "", ""])
    ue.append(["Total", "", f"=SUM(C{erste}:C{ue.max_row})"])
    ue[f"A{ue.max_row}"].font = bold
    ue.column_dimensions["A"].width = 16
    for col, wd in zip("BCDEF", (18, 12, 16, 16, 40)):
        ue.column_dimensions[col].width = wd

    for k in klassen:
        ws = wb.create_sheet(k[:31])
        rows_k = sorted((d for kk, d, _ in personen if kk == k), key=lambda d: (d.get("Name", ""), d.get("Vorname", "")))
        spalten = [s for s in IMPORT_SPALTEN if any(s in d for d in rows_k)]   # leere Spalten weglassen
        ws.append(spalten)
        for c in ws[1]:
            c.font = bold
            c.fill = PatternFill("solid", fgColor="DDEBF7")
        for d in rows_k:
            ws.append([d.get(s, "") for s in spalten])
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.number_format = "@"
        for i in range(1, len(spalten) + 1):
            ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = 18
        ws.freeze_panes = "C2"
    wb.save(out)

    # --- Prüfbericht ---
    rb = openpyxl.Workbook()
    rs = rb.active
    rs.title = "Prüfbericht"
    rs.append(["Klasse", "Name", "Vorname", "Schulhaus", "Hinweis"])
    for c in rs[1]:
        c.font = bold
    for b in sorted(bericht):
        rs.append(b)
    for col, wd in zip("ABCDE", (14, 22, 18, 14, 70)):
        rs.column_dimensions[col].width = wd
    rs.auto_filter.ref = rs.dimensions
    rs.freeze_panes = "A2"
    bericht_pfad = out.with_name(out.stem + "_Bericht.xlsx")
    rb.save(bericht_pfad)

    # --- optional: alte Importvorlage füllen (eine Liste, ohne Klasse) ---
    if vorlage:
        wbv = openpyxl.load_workbook(vorlage)
        wsv = wbv.worksheets[0]
        ziel = {clean(c.value): c.column for c in wsv[VORLAGE_HEADER_ROW] if c.value}
        alias = {"Weitere Bemerkungen (Gesundheit)": "Gesundheit: Bemerkungen"}
        r = VORLAGE_FIRST_DATA_ROW
        for _, d, _ in personen:
            for k, v in d.items():
                k2 = alias.get(k, k)
                if k2 in ziel:
                    wsv.cell(row=r, column=ziel[k2], value=v).number_format = "@"
            r += 1
        vpfad = out.with_name(out.stem + "_Importvorlage.xlsx")
        wbv.save(vpfad)
        print(f"Importvorlage → {vpfad}")

    print(f"{len(personen)} von {n_total} Personen in {len(klassen)} Klassen → {out}")
    print(f"{len(bericht)} Hinweise → {bericht_pfad}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
