"""CMI-Converter (werkzeuge/cmi2escola, #335) mit einem erfundenen CMI-Export."""
import importlib.util
from pathlib import Path

import pytest

openpyxl = pytest.importorskip("openpyxl")
SKRIPT = Path(__file__).parents[1] / "werkzeuge" / "cmi2escola" / "cmi2escola.py"

GEMEINSAM = {"Schulhaus": "Hinterbirch", "Klassenstufe": "1. Abteilung A", "Schulklassendossier": "TEST_A1a - Muster",
             "Geschlecht": "weiblich", "Korrespondenzsprache": "Detusch", "Schuleintritt": "17.08.2026"}
SUS = [
    {**GEMEINSAM, "Name": "Testa", "Vorname": "Anna", "Sozialversicherungsnummer": "756.9999.0000.16",
     "Geburtsdatum": "01.04.2013", "E-Mail Geschäft": "anna.testa@edu.sekbuelach.ch",
     "ERZ1 Name": "Testa", "ERZ1 Vorname": "Berta", "ERZ1 Geschlecht": "weiblich", "ERZ1 Korr. berechtigt": "True",
     "ERZ1 Geburtsdatum": "01.04.1981", "ERZ1 Firma": "Muster AG", "ERZ1 Abteilung": "Einkauf",
     "ERZ1 Email Geschäft": "berta@privat.example", "ERZ1 Email": "berta@firma.example",
     "ERZ2 Name": "Testa", "ERZ2 Vorname": "Carlo", "ERZ2 Geschlecht": "männlich", "ERZ2 Korr. berechtigt": "False",
     "ERZ2 Mobil": "079 000 00 01 / 079 000 00 02", "ERZ2 Email Geschäft": "carlo@privat.example"},
    {**GEMEINSAM, "Name": "Testb", "Vorname": "Dora", "Klassenstufe": "", "Schulklassendossier": "",
     "Sozialversicherungsnummer": ""},
]


@pytest.fixture(scope="module")
def cmi():
    spec = importlib.util.spec_from_file_location("cmi2escola", SKRIPT)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def _export(pfad, zeilen, ohne=()):
    spalten = [s for s in dict.fromkeys(k for z in zeilen for k in z) if s not in ohne]
    wb = openpyxl.Workbook()
    wb.active.append(spalten)
    for z in zeilen:
        wb.active.append([z.get(s, "") for s in spalten])
    wb.save(pfad)
    return pfad


def _blatt(ws):
    kopf, *zeilen = ws.iter_rows(values_only=True)
    return [dict(zip(kopf, z)) for z in zeilen]


def test_arbeitsmappe_und_bericht(cmi, tmp_path):
    aus = tmp_path / "import.xlsx"
    assert cmi.main([str(_export(tmp_path / "cmi.xlsx", SUS)), "-o", str(aus)]) == 0
    wb = openpyxl.load_workbook(aus)
    assert wb.sheetnames == ["Übersicht", "TEST_A1a", "OHNE_KLASSE"]
    anna, = _blatt(wb["TEST_A1a"])
    assert anna["Vertreter 1 Geburtstag"] == "01.04.1981"
    assert (anna["Vertreter 1 Firma"], anna["Vertreter 1 Abteilung (Firma)"]) == ("Muster AG", "Einkauf")
    berechtigt = "ist erziehungsberechtigt/informationsberechtigt"
    assert (anna[f"Vertreter 1 {berechtigt}"], anna[f"Vertreter 2 {berechtigt}"]) == ("EB", "IB")
    assert (anna["Vertreter 1 Funktion"], anna["Vertreter 2 Funktion"]) == ("Mutter", "Vater")
    assert anna["Vertreter 1 E-Mail privat"] == "berta@privat.example"  # in CMI vertauscht
    assert (anna["Vertreter 2 Mobiltelefon"], anna["Vertreter 2 Telefon 2 privat"]) == ("079 000 00 01", "079 000 00 02")
    assert anna["Vertreter 1 Umgangssprache"] == "Deutsch"
    assert "Vertreter 2 Geburtstag" not in anna  # bei niemandem vorhanden: Spalte fehlt

    hinweise = [(z["Vorname"], z["Hinweis"]) for z in _blatt(openpyxl.load_workbook(tmp_path / "import_Bericht.xlsx").active)]
    assert any(v == "Anna" and "als „IB“ importiert" in h for v, h in hinweise)
    assert ("Dora", "keine Klasse in CMI") in hinweise and ("Dora", "keine AHV-Nummer") in hinweise


def test_export_ohne_zusatzspalten(cmi, tmp_path):
    aus = tmp_path / "import.xlsx"
    ohne = ("ERZ1 Geburtsdatum", "ERZ1 Firma", "ERZ1 Abteilung")
    assert cmi.main([str(_export(tmp_path / "cmi.xlsx", SUS[:1], ohne)), "-o", str(aus)]) == 0
    anna, = _blatt(openpyxl.load_workbook(aus)["TEST_A1a"])
    assert not [k for k in anna if "Geburtstag" in k and "Vertreter" in k or "Firma" in k]


def test_falsche_datei(cmi, tmp_path):
    with pytest.raises(SystemExit, match="Lernendendossier"):
        cmi.main([str(_export(tmp_path / "x.xlsx", [{"Name": "Testa"}]))])
