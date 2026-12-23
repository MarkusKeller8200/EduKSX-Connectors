"""Adressliste (.xlsx/.csv) lesen: nur erfundene Personen."""
import io
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from escola_api import adressliste as AL  # noqa: E402
from escola_api.app import create_app  # noqa: E402

KOPF = ["aktiv/inaktiv", "Name", "Vorname", "E-Mail Geschäft", "Mobiltelefon Geschäft", "Funktion", "Rollen",
        "Escola-ID", "Telefon", "AHV-Nummer"]
ZEILEN = [
    ["aktiv", "Muster", "Anna", "anna@schule.example", "079 000 00 01", "", "Administrator, Lehrpersonen Nord", "11", "044 000 00 01", "geheim"],
    ["inaktiv", "Beispiel", "Beat", "beat@schule.example", "", "Hauswart", "Hauswarte Süd, Hauswarte Nord", "12", "", ""],
    ["aktiv", "Rat", "Rita", "rita@schule.example", "", "", "RPK", "13", "", ""],
    ["aktiv", "Ohne", "Otto", "", "", "", "Lehrpersonen Nord", "14", "", ""],
    [""] * 10,
]


def als_csv(trenner=";", kodierung="utf-8-sig"):
    return "\r\n".join(trenner.join(f'"{z}"' for z in zeile) for zeile in [KOPF, *ZEILEN]).encode(kodierung)


def als_xlsx(blatt=None, geteilt=True, ziel="worksheets/andere.xml"):
    texte, zeilen = [], []
    for n, zeile in enumerate([KOPF, *ZEILEN], 1):
        zellen = []
        for i, w in enumerate(zeile):
            if not w:
                continue  # leere Zellen fehlen in echten Dateien
            if geteilt:
                texte.append(w)
                zellen.append(f'<c r="{chr(65 + i)}{n}" t="s"><v>{len(texte) - 1}</v></c>')
            else:
                zellen.append(f'<c r="{chr(65 + i)}{n}" t="inlineStr"><is><t>{escape(w)}</t></is></c>')
        zeilen.append(f'<row r="{n}">{"".join(zellen)}</row>')
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    puffer = io.BytesIO()
    with zipfile.ZipFile(puffer, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("xl/workbook.xml", f'<workbook {ns} xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                                      '<sheets><sheet name="A" sheetId="1" r:id="rId7"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                                                 f'<Relationship Id="rId7" Target="{ziel}"/></Relationships>')
        z.writestr("xl/sharedStrings.xml", f'<sst {ns}>' + "".join(
            f"<si><r><t>{escape(t[:2])}</t></r><r><t>{escape(t[2:])}</t></r></si>" for t in texte) + "</sst>")
        z.writestr("xl/worksheets/andere.xml", blatt or f'<worksheet {ns}><sheetData>{"".join(zeilen)}</sheetData></worksheet>')
    return puffer.getvalue()


@pytest.fixture
def api(monkeypatch):
    monkeypatch.delenv("ESCOLA_API_KEY", raising=False)
    return TestClient(create_app())


def senden(api, inhalt, name, **q):
    return api.post("/api/v1/employees/address-list", params={"dateiname": name, **q}, content=inhalt)


@pytest.mark.parametrize("inhalt,name", [
    (als_csv(), "liste.csv"), (als_csv(",", "utf-8"), "liste.CSV"), (als_csv("\t", "cp1252"), "liste.txt"),
    (als_xlsx(), "liste.xlsx"), (als_xlsx(geteilt=False), "liste.xlsx"), (als_xlsx(ziel="/xl/worksheets/andere.xml"), "liste.xlsx")])
def test_liest_alle_formate_gleich(api, inhalt, name):
    r = senden(api, inhalt, name, schulhaeuser="Nord, Süd")
    assert r.status_code == 200, r.text
    d = r.json()
    assert (d["anzahl"], d["zeilen"], d["ohne_email"], d["behoerden_ausgelassen"], d["spalten_verworfen"]) == (2, 4, 1, 1, 2)
    anna, beat = d["personen"]
    assert (anna["first_name"], anna["function"], anna["phone"], anna["schools"], anna["active"]) == \
        ("Anna", "Lehrpersonen", "079 000 00 01", ["Nord"], True)
    assert (beat["function"], beat["schools"], beat["active"], beat["escola_id"]) == ("Hauswart", ["Nord", "Süd"], False, "12")
    assert "private_phone" not in anna and "geheim" not in r.text and "044 000 00 01" not in r.text


def test_private_angaben_und_behoerden_nur_auf_wunsch(api):
    d = senden(api, als_csv(), "a.csv", privat=True, behoerden=True).json()
    assert d["anzahl"] == 3 and d["personen"][0]["private_phone"] == "044 000 00 01" and "geheim" not in str(d)


def test_unbrauchbare_dateien(api, monkeypatch):
    for inhalt, name, text in [(b"Name;Vorname\nA;B", "a.csv", "E-Mail Geschäft, Rollen"), (b"x", "a.pdf", "Nur Excel"),
                               (b"kein zip", "a.xlsx", "beschädigt"), (als_xlsx(blatt="<kaputt"), "a.xlsx", "nicht gelesen")]:
        r = senden(api, inhalt, name)
        assert r.status_code == 422 and text in r.json()["detail"]
    assert senden(api, b"", "a.csv").status_code == 400
    monkeypatch.setattr(AL, "MAX_BYTES", 10)
    assert senden(api, als_csv(), "a.csv").status_code == 413


def test_boesartige_xlsx(monkeypatch):
    entitaet = '<!DOCTYPE a [<!ENTITY x SYSTEM "file:///etc/passwd">]><worksheet><sheetData><row><c t="inlineStr"><is><t>&x;</t></is></c></row></sheetData></worksheet>'
    with pytest.raises(AL.DateiFehler):
        AL.lesen(als_xlsx(blatt=entitaet), "a.xlsx")
    monkeypatch.setattr(AL, "MAX_ENTPACKT", 300)
    with pytest.raises(AL.DateiFehler, match="entpackt zu gross"):
        AL.lesen(als_xlsx(), "a.xlsx")


def test_zu_viele_zeilen(monkeypatch):
    monkeypatch.setattr(AL, "MAX_ZEILEN", 3)
    for inhalt, name in ((als_csv(), "a.csv"), (als_xlsx(), "a.xlsx")):
        with pytest.raises(AL.DateiFehler, match="Mehr als 3"):
            AL.lesen(inhalt, name)
