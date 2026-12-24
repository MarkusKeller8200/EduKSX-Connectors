"""Beispieldatei für den Escola-Support v2 – reproduzierbarer Abbruch durch „Vertreter 1 Abteilung (Firma)“. Nur fiktive Daten."""
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment

F = "Arial"
def ahv(body9):
    d = "756" + body9
    s = sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(d))
    d += str((10 - s % 10) % 10)
    return f"{d[0:3]}.{d[3:7]}.{d[7:11]}.{d[11:13]}"

BASIS = ["Name", "Vorname", "Geschlecht", "AHV-Nummer", "Geburtstag",
         "Vertreter 1 Name", "Vertreter 1 Vorname", "Vertreter 1 Geschlecht", "Vertreter 1 Funktion",
         "Vertreter 1 Strasse", "Vertreter 1 PLZ", "Vertreter 1 Ort", "Vertreter 1 E-Mail privat",
         "Vertreter 1 ist erziehungsberechtigt/informationsberechtigt",
         "Vertreter 2 Name", "Vertreter 2 Vorname", "Vertreter 2 Geschlecht", "Vertreter 2 Funktion",
         "Vertreter 2 Strasse", "Vertreter 2 PLZ", "Vertreter 2 Ort", "Vertreter 2 E-Mail privat",
         "Vertreter 2 ist erziehungsberechtigt/informationsberechtigt"]
ABT = "Vertreter 1 Abteilung (Firma)"

def zeile(n, vn, mit_abt):
    r = {"Name": "Beispiel", "Vorname": vn, "Geschlecht": "w", "AHV-Nummer": ahv(f"99990050{n}"), "Geburtstag": "01.02.2012",
         "Vertreter 1 Name": "Beispiel", "Vertreter 1 Vorname": f"Mutter{vn}", "Vertreter 1 Geschlecht": "w",
         "Vertreter 1 Funktion": "Mutter", "Vertreter 1 Strasse": f"Beispielweg {n}", "Vertreter 1 PLZ": "8180",
         "Vertreter 1 Ort": "Bülach", "Vertreter 1 E-Mail privat": f"mutter{vn.lower()}@example.ch",
         "Vertreter 1 ist erziehungsberechtigt/informationsberechtigt": "Erziehung",
         "Vertreter 2 Name": "Beispiel", "Vertreter 2 Vorname": f"Vater{vn}", "Vertreter 2 Geschlecht": "m",
         "Vertreter 2 Funktion": "Vater", "Vertreter 2 Strasse": f"Beispielweg {n}", "Vertreter 2 PLZ": "8180",
         "Vertreter 2 Ort": "Bülach", "Vertreter 2 E-Mail privat": f"vater{vn.lower()}@example.ch",
         "Vertreter 2 ist erziehungsberechtigt/informationsberechtigt": "Information"}
    if mit_abt:
        r[ABT] = f"Buchhaltung {vn}"
    return r

wb = openpyxl.Workbook()
b = wb.active; b.title = "Beschreibung"; b.sheet_view.showGridLines = False
txt = [
    ("Escola-Personenimport in eine Klasse – Abbruch bei Vertreter 2", 13, True),
    ("Sekundarschule Bülach, Testsystem sekbuelach.ch, Tests vom 24.11.2026. Alle Personen, AHV-Nummern (756.9999…, gültige Prüfziffer) und E-Mail-Adressen (@example.ch) sind fiktiv.", 9, False),
    ("", 10, False),
    ("Ablauf (für alle Blätter gleich)", 11, True),
    ("Personen → Gruppe „Schüler:innen (Klassen)“ → Testklasse wählen → Import → ERGÄNZEN → Weiter → Blatt inkl. Kopfzeile kopieren und ins Textfeld einfügen → Datensätze importieren → Zuordnung: alle Spalten werden automatisch erkannt → Daten importieren.", 10, False),
    ("", 10, False),
    ("Blatt A_funktioniert – 1 SuS mit 2 Vertretern, ohne „Vertreter 1 Abteilung (Firma)“", 11, True),
    ("Ergebnis: „Es wurden 3 Personen erstellt“ (SuS, Mutter, Vater). ✅", 10, False),
    ("", 10, False),
    ("Blatt B_Abbruch – gleiche Zeile, zusätzlich Spalte „Vertreter 1 Abteilung (Firma)“", 11, True),
    ("Ergebnis: „Es ist ein Fehler aufgetreten.“ Angelegt werden die SuS und Vertreter 1, Vertreter 2 fehlt. ❌", 10, False),
    ("", 10, False),
    ("Blatt C_Abbruch_mehrere – 3 SuS mit 2 Vertretern und „Vertreter 1 Abteilung (Firma)“", 11, True),
    ("Ergebnis: „Es ist ein Fehler aufgetreten.“ Alle 3 SuS werden angelegt, aber nur Vertreter 1 der ersten Zeile. Alle übrigen Eltern fehlen. ❌", 10, False),
    ("", 10, False),
    ("Eingrenzung", 11, True),
    ("Wir haben die Spalten einzeln hinzugefügt bzw. weggelassen. Unproblematisch sind bei Vertreter 2 Name, Vorname, Geschlecht, Funktion, Geburtstag (leer), Strasse, PLZ, Ort, E-Mail und Berechtigung, bei Vertreter 1 c/o-Adresszusatz, Telefon Geschäft 2 und Strasse/PLZ/Ort Geschäft. Sobald „Vertreter 1 Abteilung (Firma)“ dabei ist, bricht der Import ab.", 10, False),
    ("Nicht getestet: „Vertreter 2 Abteilung (Firma)“ und ob der Fehler auch beim Import in „Zukünftige Schüler:innen“ auftritt.", 10, False),
    ("", 10, False),
    ("Weitere Beobachtung in denselben Tests", 11, True),
    ("Vertreter 2 ist mit „Information“ importiert, wird aber als „erziehungsberechtigt“ gespeichert. Die Klasse beginnt in der Schullaufbahn am Importtag (z. B. 24.11.2026 – 31.07.2027), nicht am Schuljahresbeginn.", 10, False),
]
for i, (t, s, bold) in enumerate(txt, start=1):
    c = b.cell(row=i, column=1, value=t)
    c.font = Font(name=F, size=s, bold=bold); c.alignment = Alignment(wrap_text=True, vertical="top")
b.column_dimensions["A"].width = 140

def blatt(name, cols, rows, mark=None):
    ws = wb.create_sheet(name)
    ws.append(cols)
    for c in ws[1]:
        c.font = Font(name=F, bold=True)
        c.fill = PatternFill("solid", fgColor="F8CBAD" if c.value == mark else "DDEBF7")
    for r in rows:
        ws.append([r.get(k, "") for k in cols])
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.number_format = "@"; c.font = Font(name=F)
    for i in range(1, len(cols) + 1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = 20
    ws.freeze_panes = "C2"

mit = BASIS[:14] + [ABT] + BASIS[14:]
blatt("A_funktioniert", BASIS, [zeile(1, "Anna", False)])
blatt("B_Abbruch", mit, [zeile(2, "Berta", True)], mark=ABT)
blatt("C_Abbruch_mehrere", mit, [zeile(3, "Clara", True), zeile(4, "Doris", True), zeile(5, "Emma", True)], mark=ABT)
import sys
wb.save(sys.argv[1] if len(sys.argv) > 1 else "Escola_Support_Importtest_Beispieldaten.xlsx")
print("ok")
