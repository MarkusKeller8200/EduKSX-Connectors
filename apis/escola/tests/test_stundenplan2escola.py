"""Stundenplan-PDF → Tabelle (#336). Alle PDFs entstehen hier, mit erfundenen Klassen, Personen und Räumen."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("pdfminer")
openpyxl = pytest.importorskip("openpyxl")

_P = Path(__file__).resolve().parents[1] / "werkzeuge" / "stundenplan2escola" / "stundenplan2escola.py"
_S = importlib.util.spec_from_file_location("stundenplan2escola", _P)
S = importlib.util.module_from_spec(_S)
sys.modules["stundenplan2escola"] = S
_S.loader.exec_module(S)

HOEHE, BREITE, LINKS, KOPF, ZH, SP = 595, 842, 90, 80, 50, 150
ZEITEN = {"M": ["13:00", "13:50", "14:40", "15:35", "16:25"], "H": ["13:10", "14:00", "15:00", "15:50", "16:40"]}
ROT, GRAU, WEISS = (0.9, 0.5, 0.5), (0.8, 0.8, 0.8), (1, 1, 1)
LEKTIONEN = [{"schulhaus": sh, "id": start + i, "von": z.replace(":", "."), "bis": ""}
             for sh, h, start in (("Mettmenriet", "M", 30), ("Hinterbirch", "H", 8)) for i, z in enumerate(ZEITEN[h])]


class Seite:
    """Sehr kleiner PDF-Schreiber: Flächen, Text (normal/fett) und Bilder in Zeichenreihenfolge."""

    def __init__(self, haus, titel, version="", gestapelt=False):
        self.haus, self.ops, self.annots = haus, [], []
        self.text(LINKS, 30, titel, True, 12)
        if version:
            self.text(650, 30, f"Version {version}")
        for i, t in enumerate(S.TAGE):
            self.text(LINKS + SP * i + SP / 2 - 2.5 * len(t), KOPF - 10, t, True)
        for i, z in enumerate(ZEITEN[haus]):
            ende = S._uhr(S._minuten(z) + 45)
            if gestapelt:
                self.text(20, KOPF + ZH * i + 15, z)
                self.text(20, KOPF + ZH * i + 35, ende)
            else:
                self.text(20, KOPF + ZH * i + 25, f"{z} - {ende}", groesse=8)

    def text(self, x, y, t, fett=False, groesse=9):
        t = t.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")
        self.ops.append(f"0 g BT /{'B' if fett else 'N'} {groesse} Tf {x} {HOEHE - y - groesse * 0.3} Td ({t}) Tj ET")
        return self

    def flaeche(self, tag, lektion, anzahl=1, farbe=ROT, von=0.0, bis=1.0):
        x, y = LINKS + SP * tag + 2 + von * (SP - 4), KOPF + ZH * lektion + 1
        self.ops.append("{} {} {} rg {} {} {} {} re f".format(
            *farbe, x, HOEHE - y - (ZH * anzahl - 2), (bis - von) * (SP - 4), ZH * anzahl - 2))
        return x + 4, y

    def block_m(self, tag, lektion, gruppen, anzahl=1, farbe=ROT, von=0.0, bis=1.0):
        x, y = self.flaeche(tag, lektion, anzahl, farbe, von, bis)
        for g, (fach, *rest) in enumerate(gruppen):
            self.text(x + 70 * g, y + 9, fach, True)
            for i, t in enumerate(rest):
                self.text(x + 70 * g, y + 21 + 11 * i, t, groesse=8)
        return self

    def block_h(self, tag, lektion, zeilen, anzahl=1):
        x, y = self.flaeche(tag, lektion, anzahl, GRAU)
        for i, (fach, lp, zimmer) in enumerate(zeilen):
            self.text(x, y + 9 + 12 * i, fach, True)
            self.text(x + 45, y + 9 + 12 * i, lp)
            self.text(x + 85, y + 9 + 12 * i, zimmer)
        return self

    def bild(self, tag, lektion):
        x, y = LINKS + SP * tag + 2, KOPF + ZH * lektion + 1
        self.ops.append(f"q {SP - 4} 0 0 {ZH - 2} {x} {HOEHE - y - ZH + 2} cm /I Do Q")
        return self

    def stempel(self, tag, lektion):
        x, y = LINKS + SP * tag + 2, KOPF + ZH * lektion + 1
        self.annots.append(f"<</Type/Annot/Subtype/Stamp/Rect[{x} {HOEHE - y - ZH + 2} {x + SP - 4} {HOEHE - y}]>>")
        return self

    def legende(self, faecher, lehrer):
        y = KOPF + ZH * 5 + 20
        self.text(LINKS, y, "Fächer", True).text(450, y, "Lehrer", True)
        for i, (k, v) in enumerate(faecher.items()):
            self.text(LINKS, y + 14 * (i + 1), k).text(LINKS + 60, y + 14 * (i + 1), v)
        for i, (k, v) in enumerate(lehrer.items()):
            self.text(450, y + 14 * (i + 1), f"{k} {v}")
        return self


def pdf(pfad, *seiten):
    objekte = [b"<</Type/Catalog/Pages 2 0 R>>", b"",
               b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica/Encoding/WinAnsiEncoding>>",
               b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica-Bold/Encoding/WinAnsiEncoding>>",
               b"<</Type/XObject/Subtype/Image/Width 1/Height 1/ColorSpace/DeviceGray/BitsPerComponent 8/Length 1>>stream\n\xff\nendstream"]
    kinder = []
    for s in seiten:
        inhalt = "\n".join(s.ops).encode("cp1252")
        objekte.append(b"<</Length %d>>stream\n%s\nendstream" % (len(inhalt), inhalt))
        objekte.append((f"<</Type/Page/Parent 2 0 R/MediaBox[0 0 {BREITE} {HOEHE}]/Contents {len(objekte)} 0 R/Annots[{''.join(s.annots)}]"
                        "/Resources<</Font<</N 3 0 R/B 4 0 R>>/XObject<</I 5 0 R>>>>>>").encode())
        kinder.append(f"{len(objekte)} 0 R")
    objekte[1] = f"<</Type/Pages/Kids[{' '.join(kinder)}]/Count {len(kinder)}>>".encode()
    daten, orte = b"%PDF-1.4\n", []
    for i, o in enumerate(objekte, 1):
        orte.append(len(daten))
        daten += b"%d 0 obj\n%s\nendobj\n" % (i, o)
    xref = len(daten)
    daten += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objekte) + 1) + b"".join(b"%010d 00000 n \n" % o for o in orte)
    daten += b"trailer<</Size %d/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF" % (len(objekte) + 1, xref)
    pfad.write_bytes(daten)
    return pfad


FAECHER_M = {"D": "Deutsch", "M": "Mathematik", "BS": "Sport", "WAH": "Hauswirtschaft", "Informatik": "Informatik", "MU": "Musik"}
LP_M = {"MuMa": "Muster Maria", "BeTo": "Beispiel Tom"}


def tabelle(*pfade):
    return S.zusammenfuehren([p for f in pfade for p in S.lesen(f)])


def kurz(zeilen, *felder):
    return [tuple(z[f] for f in felder) for z in zeilen]


@pytest.mark.parametrize("gestapelt", [False, True])
def test_mettmenriet_doppellektion_und_halbklassen(tmp_path, gestapelt):
    s = Seite("M", "M_A1a Muster Maria", "01.06.2026", gestapelt)
    s.block_m(0, 0, [("D", "MuMa", "W-1.2")], anzahl=2).block_m(1, 2, [("BS", "BeTo", "T-1"), ("WAH", "MuMa", "S-0.5")])
    zeilen, hinweise = tabelle(pdf(tmp_path / "a.pdf", s.legende(FAECHER_M, LP_M)))
    assert kurz(zeilen, "Wochentag", "Lektionsstart", "Lektionsende", "Fach", "Lehrperson", "Zimmer") == [
        ("Montag", "13:00", "13:45", "D", "Muster Maria", "W-1.2"), ("Montag", "13:50", "14:35", "D", "Muster Maria", "W-1.2"),
        ("Dienstag", "14:40", "15:25", "BS", "Beispiel Tom", "T-1"), ("Dienstag", "14:40", "15:25", "WAH", "Muster Maria", "S-0.5")]
    z = zeilen[0]
    assert (z["Schulhaus"], z["Klasse"], z["Klassenlehrperson"], z["Art"], z["Fach (Bezeichnung)"], z["Hinweis"]) == (
        "Mettmenriet", "M_A1a", "Muster Maria", "Pflichtunterricht", "Deutsch", "")
    assert hinweise == []


def test_ueberdecktes_feld_zeigt_den_sichtbaren_inhalt(tmp_path):
    s = Seite("M", "M_A1a Muster Maria").block_m(0, 0, [("D", "MuMa", "W-1.2")], anzahl=2)
    s.block_m(0, 1, [("M", "BeTo", "W-2.1")])  # nachträglich über die zweite Lektion gelegt
    s.block_m(1, 0, [("BS", "BeTo", "T-1")]).flaeche(1, 0, farbe=WEISS)  # weiss übermalt: nichts mehr zu sehen
    zeilen, _ = tabelle(pdf(tmp_path / "a.pdf", s.legende(FAECHER_M, LP_M)))
    assert kurz(zeilen, "Wochentag", "Lektionsstart", "Fach", "Zimmer") == [("Montag", "13:00", "D", "W-1.2"), ("Montag", "13:50", "M", "W-2.1")]


@pytest.mark.parametrize("art", ["bild", "stempel"])
def test_bild_ueber_feld_wird_gemeldet(tmp_path, art):
    s = Seite("M", "M_A1a Muster Maria").block_m(0, 0, [("D", "MuMa", "W-1.2")]).block_m(2, 1, [("M", "BeTo", "W-2.1")])
    getattr(s, art)(2, 1)
    zeilen, _ = tabelle(pdf(tmp_path / "a.pdf", s.legende(FAECHER_M, LP_M)))
    assert kurz(zeilen, "Wochentag", "Lektionsstart", "Fach", "Zimmer") == [("Montag", "13:00", "D", "W-1.2"), ("Mittwoch", "13:50", "", "")]
    assert "als Bild eingefügt" in zeilen[1]["Hinweis"]


def test_wahlfach_abgeschnitten_ergaenzt_und_semester(tmp_path):
    a = Seite("M", "A3a Beispiel Tom")  # 3. Klasse ohne Präfix
    a.block_m(3, 0, [("Inf", "MuMa", "S-0.", "S1")], farbe=GRAU, bis=0.4).block_m(3, 1, [("Inf", "BeTo", "S-0.")], farbe=GRAU, bis=0.4)
    b = Seite("M", "M_B3b Muster Maria").block_m(3, 0, [("Informatik", "MuMa", "S-0.5")], farbe=GRAU)
    zeilen, _ = tabelle(pdf(tmp_path / "a.pdf", a.legende(FAECHER_M, LP_M)), pdf(tmp_path / "b.pdf", b))
    voll, offen, _ = zeilen
    assert (voll["Klasse"], voll["Fach"], voll["Zimmer"], voll["Art"], voll["Semester"]) == ("M_A3a", "Informatik", "S-0.5", "Wahlfach", "S1")
    assert "«Inf» ergänzt aus M_B3b" in voll["Hinweis"] and "«S-0.» ergänzt aus M_B3b" in voll["Hinweis"]
    assert offen["Fach"] == "Inf" and "Zimmer im PDF abgeschnitten" in offen["Hinweis"] and "«Inf» fehlt in der Legende" in offen["Hinweis"]


def test_unbekannte_kuerzel_und_fehlende_angaben(tmp_path):
    s = Seite("M", "M_A1a Probe Petra").block_m(0, 0, [("D", "PrPe", "W-1.2")]).block_m(0, 1, [("M", "XxYy", "W-1.2")])
    s.block_m(0, 2, [("M", "W-1.2")]).block_m(0, 3, [("D", "MuMa")]).block_m(0, 4, [("MU", "MuMa", "SS")])
    zeilen, _ = tabelle(pdf(tmp_path / "a.pdf", s.legende(FAECHER_M, LP_M)))
    h = [z["Hinweis"] for z in zeilen]
    assert "vermutet" in h[0] and zeilen[0]["Lehrperson"] == "Probe Petra"
    assert "«XxYy» fehlt in der Legende" in h[1] and h[2] == "Lehrperson fehlt" and h[3] == "Zimmer fehlt"
    assert zeilen[4]["Zimmer"] == "SS" and "Singsaal" in h[4]


FAECHER_H = {"D": "Deutsch", "Sp": "Sport", "xTTG": "Technik", "xGmA 1": "Geometrie 1", "xGmA 2": "Geometrie 2"}
LP_H = {"mum": "Muster Maria", "bet": "Beispiel Tom"}


def test_hinterbirch_gruppen_wahlfach_und_abgeschnitten(tmp_path):
    s = Seite("H", "H_B3c Muster Maria", "15.09.26")
    s.block_h(0, 0, [("Sp", "mum", "C001,"), ("Sp", "bet", "P103")], anzahl=2).block_h(1, 1, [("xTTG", "bet", "C208"), ("xGmA", "mum", "C209")])
    s.block_h(2, 0, [("D", "", "C208")])
    x, y = s.flaeche(3, 0, farbe=GRAU)
    s.text(x, y + 9, "D", True).text(x + 6.6, y + 9, "mum").text(x + 85, y + 9, "C208").text(x + 6.6, y + 21, "bet")  # ohne Abstand; zweite Zeile ohne Fach
    zeilen, _ = tabelle(pdf(tmp_path / "h.pdf", s.legende(FAECHER_H, LP_H)))
    assert kurz(zeilen, "Wochentag", "Lektionsstart", "Fach", "Lehrperson (Kürzel)", "Zimmer", "Art") == [
        ("Montag", "13:10", "Sp", "mum", "C001", "Pflichtunterricht"), ("Montag", "13:10", "Sp", "bet", "P103", "Pflichtunterricht"),
        ("Montag", "14:00", "Sp", "mum", "C001", "Pflichtunterricht"), ("Montag", "14:00", "Sp", "bet", "P103", "Pflichtunterricht"),
        ("Dienstag", "14:00", "xTTG", "bet", "C208", "Wahlfach"), ("Dienstag", "14:00", "xGmA", "mum", "C209", "Wahlfach"),
        ("Mittwoch", "13:10", "D", "", "C208", "Pflichtunterricht"), ("Donnerstag", "13:10", "D", "mum / bet", "C208", "Pflichtunterricht")]
    h = [z["Hinweis"] for z in zeilen]
    assert "weitere Räume fehlen" in h[0] and h[1] == "" and "nicht eindeutig: xGmA 1, xGmA 2" in h[5] and h[6] == "Lehrperson fehlt"


def test_neueste_version_gilt(tmp_path):
    def plan(version, zimmer):
        return Seite("H", "H_A1a Muster Maria", version).block_h(0, 0, [("D", "mum", zimmer)]).legende(FAECHER_H, LP_H)
    zeilen, hinweise = tabelle(pdf(tmp_path / "alt.pdf", plan("04.07.26", "C208")), pdf(tmp_path / "sammel.pdf", plan("15.09.26", "C209")))
    assert kurz(zeilen, "Zimmer") == [("C209",)]
    assert len(hinweise) == 1 and "verwendet sammel.pdf" in hinweise[0][2] and "1 Einträge neu oder geändert, 1 entfallen" in hinweise[0][2]


def test_seite_ohne_stundenplan_wird_gemeldet(tmp_path):
    s = Seite("M", "")
    s.ops = s.ops[:1]
    zeilen, hinweise = tabelle(pdf(tmp_path / "leer.pdf", s))
    assert zeilen == [] and "Kein Stundenplan erkannt" in hinweise[0][2]


def test_aufruf_mit_abgleich(tmp_path, capsys):
    s = Seite("M", "M_A1a Muster Maria").block_m(0, 0, [("D", "MuMa", "W-1.2")], anzahl=2).block_m(1, 0, [("M", "BeTo", "W-2.")])
    s.block_m(2, 0, [("D", "MuMa")])
    pdf(tmp_path / "a.pdf", s.legende(FAECHER_M, LP_M))
    (tmp_path / "lektionen.json").write_text(json.dumps(LEKTIONEN))
    aus = tmp_path / "plan.xlsx"
    assert S.main([str(tmp_path), "--ausgabe", str(aus), "--lektionen", str(tmp_path / "lektionen.json")]) == 0
    vorlage = json.loads((tmp_path / "plan_Zuordnung_leer.json").read_text())
    assert vorlage["faecher"] == {"D": None, "M": None} and vorlage["raeume"] == {"W-1.2": None, "W-2.": None}
    wb = openpyxl.load_workbook(aus)
    assert wb.sheetnames == ["Stundenplan", "Hinweise"] and [c.value for c in wb["Stundenplan"][1]] == list(S.SPALTEN)
    assert wb["Stundenplan"]["G2"].value == 30 and wb["Stundenplan"]["A4"].fill.fgColor.rgb == "00FFF2CC"

    zuordnung = {"faecher": {"D": 11, "M": 12}, "raeume": {"W-1.2": 21}, "lehrpersonen": {"MuMa": 31, "BeTo": 32}}
    (tmp_path / "z.json").write_text(json.dumps(zuordnung))
    assert S.main([str(tmp_path / "a.pdf"), "--ausgabe", str(aus), "--lektionen", str(tmp_path / "lektionen.json"), "--zuordnung", str(tmp_path / "z.json")]) == 0
    k = json.loads((tmp_path / "plan_Abgleich.json").read_text())["M_A1a"]
    assert k["body"] == {"loeschen": False, "eintraege": [
        {"tag": "A", "lektion_id": 30, "fach_id": 11, "raum_ids": [21], "lehrperson_ids": [31]},
        {"tag": "A", "lektion_id": 31, "fach_id": 11, "raum_ids": [21], "lehrperson_ids": [31]},
        {"tag": "C", "lektion_id": 30, "fach_id": 11, "lehrperson_ids": [31]}]}
    assert k["nicht_uebernommen"] == [{"tag": "Dienstag", "von": "13:00", "fach": "M", "fehlt": ["Zimmer «W-2.»"]}]
    from escola_api.app import StundenplanAbgleich
    StundenplanAbgleich(**k["body"])
    assert S.main([str(tmp_path / "gibtsnicht.pdf")]) == 2
