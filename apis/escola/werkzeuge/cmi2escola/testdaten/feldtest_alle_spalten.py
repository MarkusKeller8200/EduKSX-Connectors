"""Feldtest v2: alle laut Escola-Support importierbaren SuS-Felder mit gültigen, eindeutigen Testwerten."""
import openpyxl, json
from openpyxl.styles import Font

def ahv(body9):
    d = "756" + body9
    s = sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(d))
    d += str((10 - s % 10) % 10)
    return f"{d[0:3]}.{d[3:7]}.{d[7:11]}.{d[11:13]}"

T = {
    "Name": "Feldtest", "alternativer Name": "T-AltName", "Vorname": "Alle", "alternativer Vorname": "T-AltVorname",
    "Geschlecht": "w", "Schüler:innen-Nummer": "999001", "c/o Adresszusatz": "T-co-Zusatz",
    "Mobiltelefon": "079 100 00 01", "E-Mail privat": "alle.feldtest.privat@example.ch",
    "E-Mail Geschäft/Schule": "alle.feldtest.schule@example.ch", "Heimatort": "Testheim (ZH)", "Nationalität": "Schweiz",
    "Umgangssprache": "englisch", "Erstsprache": "deutsch", "weitere Sprachen": "französisch, griechisch",
    "Religion": "T-Religion-SuS", "Konfession": "reformiert", "AHV-Nummer": ahv("999900001"), "Geburtstag": "01.02.2012",
}
for n, (rolle, g, vn, plz_g, ort_g, nat, ms, us, konf, ber) in {
        1: ("Mutter", "w", "Muttertest", "8001", "Zürich", "Deutschland", "französisch", "italienisch", "katholisch", "Erziehung"),
        2: ("Vater", "m", "Vatertest", "8400", "Winterthur", "Italien", "spanisch", "portugiesisch", "evangelisch", "Information")}.items():
    p = f"Vertreter {n} "
    T.update({
        p + "Name": "Feldtest", p + "Vorname": vn, p + "Geschlecht": g, p + "Titel": f"T-Titel-V{n}", p + "Funktion": rolle,
        p + "Geburtstag": f"0{n}.04.198{n}", p + "AHV": ahv(f"99990000{n+1}"), p + "Heimatort": f"Heimat V{n} (BE)",
        p + "Nationalität": nat, p + "Muttersprache": ms, p + "Umgangssprache": us, p + "Religion": f"T-Religion-V{n}",
        p + "Konfession": konf, p + "Strasse": f"Teststrasse {n}1", p + "PLZ": "8180", p + "Ort": "Bülach",
        p + "Telefon privat": f"044 100 00 {n}1", p + "Telefon 2 privat": f"044 100 00 {n}2", p + "Mobiltelefon": f"079 100 00 {n}3",
        p + "Telefon Geschäft": f"044 100 00 {n}4", p + "Telefon Geschäft 2": f"044 100 00 {n}5", p + "Firma": f"T-Firma-V{n}",
        p + "Abteilung": f"T-Abteilung-V{n}", p + "Strasse Geschäft": f"Geschäftsweg {n}", p + "PLZ Geschäft": plz_g,
        p + "Ort Geschäft": ort_g, p + "E-Mail Geschäft": f"v{n}.feldtest.geschaeft@example.ch",
        p + "E-Mail privat": f"v{n}.feldtest.privat@example.ch",
        p + "ist erziehungsberechtigt/informationsberechtigt": ber,
    })
T.update({
    "Notfall-Telefon: Nummer": "079 100 00 91", "Notfall-Telefon: Person": "T-Notfall-1",
    "Notfall-Telefon 2: Nummer": "079 100 00 92", "Notfall-Telefon 2: Person": "T-Notfall-2",
    "Abteilung (SJ 2026/27)": "A", "Jahrgangsstufe (SJ 2026/27)": "1. Sekundarschule",
    "Abteilung (SJ 2027/28)": "B", "Jahrgangsstufe (SJ 2027/28)": "2. Sekundarschule",
    "Eintrittsdatum": "17.08.2026", "Eintrittsdatum Kindergarten": "21.08.2017", "Eintrittsdatum 1. Klasse": "19.08.2019",
    "Eintrittsdatum Oberstufe": "18.08.2025", "Austrittsdatum": "31.07.2029",
    "Aufenthaltsbewilligung": "Schweizer Bürger:in", "Aufenthaltsbewilligung gültig von": "01.01.2026",
    "Aufenthaltsbewilligung gültig bis": "31.12.2028",
    "Wegzugsdatum": "31.07.2029", "Name Wegzugsgemeinde": "T-Wegzugsgemeinde", "Zuzugsdatum": "01.07.2020",
    "Name Zuzugsgemeinde": "Winterthur", "Fremd-ID": "TEST-FELDTEST-001",
    "Krankenkasse": "T-Krankenkasse", "Policennummer Krankenkasse": "T-KK-123", "Unfallversicherung": "T-Unfallversicherung",
    "Policennummer Unfallversicherung": "T-UV-456", "letzte Starrkrampf-Impfung": "01.03.2020",
    "Körperliche Beschwerden": "T-koerperlich", "Psychische Probleme": "T-psychisch", "Allergien allgemein": "T-Allergie",
    "nimmt folgende Medikamente ein": "T-Medikament", "Medikamenten-Einnahme": "selbständig", "Ernährungsform": "vegetarisch",
    "Schweinefleisch-Verzicht": "ja", "Lebensmittel-Allergien": "ja", "Lebensmittel-Intoleranzen": "ja", "Blutgruppe": "A+",
    "Fluor-Behandlung": "ja", "Zustimmung Abgabe Jod-Tablette": "ja",
    "Weitere Bemerkungen (Gesundheit)": "T-Bemerkung-Gesundheit", "Weitere Bemerkungen (Ernährung)": "T-Bemerkung-Ernaehrung",
    "Anforderungsstufe Mathematik (SJ 2026/27)": "I",
    "Schulort Vorjahr": "Kanton ZH/TG/GL/GR", "Lehrplanstatus": "Unterricht nach Regellehrplan",
    "Integrierte Sonderschulung": "kein Sonderschulstatus",
})
# Hausärztin/Hausarzt und Zahnärztin/Zahnarzt bewusst weggelassen: die Person muss in Escola als Ärzt:in existieren.

wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Feldtest"
ws.append(list(T.keys())); ws.append(list(T.values()))
for c in ws[1]: c.font = Font(name="Arial", bold=True)
for c in ws[2]: c.font = Font(name="Arial"); c.number_format = "@"
import sys
wb.save(sys.argv[1] if len(sys.argv) > 1 else "Escola_Feldtest_alle_Importfelder.xlsx")
tsv = "\t".join(T.keys()) + "\n" + "\t".join(T.values())
open((sys.argv[1] if len(sys.argv) > 1 else "Escola_Feldtest_alle_Importfelder.xlsx").rsplit(".", 1)[0] + ".tsv", "w", encoding="utf-8").write(tsv)
json.dump(T, open((sys.argv[1] if len(sys.argv) > 1 else "Escola_Feldtest_alle_Importfelder.xlsx").rsplit(".", 1)[0] + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(T), "Felder")
