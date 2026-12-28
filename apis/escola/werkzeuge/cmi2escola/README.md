# CMI → Escola Converter (Lernendendossier → Escola-Import pro Klasse)

Wandelt den CMI-Export «Lernendendossier» (.xlsx) in eine Arbeitsmappe mit **einem Blatt pro Escola-Klasse** um. Jedes
Blatt wird in Escola direkt in die passende Klasse importiert, mit SuS und beiden Eltern. Entstanden am 23./24.11.2026
(Chat «CMI – ESCOLA Importer»), live getestet mit erfundenen Testpersonen in TEST_A1a. Ablauf der Übernahme:
[`../../ESCOLA-SUPPORT.md`](../../ESCOLA-SUPPORT.md) › «Entscheid und Vorgehen», Feldlisten: [`../../felder/IMPORT.md`](../../felder/IMPORT.md),
Testprotokoll: [`../../felder/IMPORTTEST-2026-11-24.md`](../../felder/IMPORTTEST-2026-11-24.md).

Das Werkzeug läuft lokal, nicht im Connector-Service. Der CMI-Export und die erzeugten Dateien enthalten echte
Personendaten: **nie ins Repo, in Issues oder Bildschirmfotos.**

## Verwendung

```bash
pip install -r requirements.txt
python3 cmi2escola.py CMI_Export_Lernendedossier.xlsx
# → Escola_Import_pro_Klasse_<CMI>.xlsx  und  …_Bericht.xlsx
```

| Option | Wirkung |
|---|---|
| `--vorlage ESCOAL_Vorlage_Import-SuS.xlsx` | zusätzlich die alte Escola-Importvorlage füllen (eine Liste ohne Klassen, `…_Importvorlage.xlsx`) |
| `--klassen escola_klassen_JJJJ-MM-TT.csv` | nur für ältere CMI-Exporte ohne Spalte «Schulklassendossier»: Klasse aus Schulhaus, Stufe, A/B/C und Klassenlehrperson |
| `--nur-mit-klasse` | SuS ohne Klasse in CMI weglassen |
| `--schulhaus Hinterbirch\|Mettmenriet` | nur ein Schulhaus |

Den CMI-Export im **neuen Layout (ab 24.11.2026, mit «Schulklassendossier»)** verwenden; im alten Layout landen sonst
alle SuS auf dem Blatt OHNE_KLASSE.

Ausgabe: Blatt «Übersicht» (Schritte, Klassen mit Escola-ID, Anzahl, Spalte «Importiert am»), ein Blatt pro Klasse
(`Schulklassendossier` → Klassenname, sonst OHNE_KLASSE) und ein Prüfbericht mit allen Auffälligkeiten pro Person.

## Import in Escola (pro Klasse)

1. Verwaltung → Personen → Gruppe **«Schüler:innen (Klassen)»** → Klasse wählen.
2. «Import» → **ERGÄNZEN** → Weiter.
3. Blatt der Klasse öffnen, alles markieren (inkl. Kopfzeile), kopieren, in Escola ins Textfeld einfügen → «Datensätze importieren».
4. Spaltenzuordnung prüfen (keine Spalte doppelt) → «Daten importieren» (Meldung «Es wurden n Personen erstellt»).
5. Escola teilt die SuS **ab dem Importtag** ein → Klassenbeginn korrigieren: `POST /api/v1/classes/{id}/class-start`
   (Probelauf, dann schreiben; L19) → im Blatt «Übersicht» das Datum eintragen.
6. Prüfbericht abarbeiten.

SuS ohne Klasse (Blatt OHNE_KLASSE) in «Zukünftige Schüler:innen (ohne Klasse)» importieren, nicht in «Schüler:innen
(ohne Klasse)» (dort gibt es keine Vertreter-Felder).

## Feldzuordnung

| Escola-Feld | CMI | Regel |
|---|---|---|
| Name, Vorname | Name, Vorname | – |
| Geschlecht | Geschlecht | männlich/weiblich → m/w |
| Mobiltelefon | Mobil | nur reine Nummern; Einträge wie «079 … Mutter» → Bericht |
| E-Mail Geschäft/Schule | E-Mail Geschäft / E-Mail Privat | Adresse @edu.sekbuelach.ch |
| E-Mail privat | E-Mail Privat | nur wenn keine Schuladresse |
| Heimatort | Heimatort (Kanton) | nur «Ort (KT)»; Ländernamen und «???» → leer |
| Nationalität | Nationalität | Schreibweisen vereinheitlicht (Türkiye → Türkei …) |
| Konfession | Konfession | – |
| AHV-Nummer, Geburtstag | Sozialversicherungsnummer, Geburtsdatum | – |
| Vertreter 1/2 Name, Vorname, Geschlecht, Strasse, PLZ, Ort | ERZ1/ERZ2 … | Adresse der SuS: siehe Escola-Antwort «Adresse neuer SuS» in `ESCOLA-SUPPORT.md` |
| Vertreter 1/2 Funktion | Geschlecht (+ Bezugspersonen) | weiblich → Mutter, männlich → Vater; Reihenfolge in «Bezugspersonen» unzuverlässig |
| Vertreter 1/2 Umgangssprache | Korrespondenzsprache | Schreibweisen vereinheitlicht |
| Vertreter Telefon privat / 2 privat / Mobil / Geschäft / Geschäft 2 | ERZ Tel Privat / Mobil / Tel Geschäft | «A / B» wird aufgeteilt |
| Vertreter E-Mail privat | ERZ **Email Geschäft** | in CMI faktisch vertauscht (gmail/hotmail usw.) |
| Vertreter E-Mail Geschäft | ERZ **Email** | Firmenadressen |
| Vertreter ist erziehungs-/informationsberechtigt | ERZ Korr. berechtigt | True → «EB», False → «IB» (seit 27.11.2026 von Escola übernommen; bei bestehenden Personen nur mit ÜBERSCHREIBEN) |
| Vertreter Geburtstag, Firma, Abteilung (Firma) | ERZ Geburtsdatum, Firma, Abteilung (Block `ERZ_ZUSATZ`) | nur wenn die Spalte im CMI-Export vorhanden ist; Spaltennamen sind Annahmen |
| Notfall-Telefon (1 und 2): Nummer / Person | Notfallkontakte | Einträge «1. …» und «2. …» |
| Eintrittsdatum, Eintrittsdatum Oberstufe | Schuleintritt | – |
| Austrittsdatum, Fremd-ID | Schulaustritt, Schlüssel Fremdsystem | – |
| Weitere Bemerkungen (Gesundheit) | Medizinische Informationen | – |
| *(Blatt)* Klasse | Schulklassendossier («H_A3c - Muster» → `H_A3c`) | bestimmt Blatt bzw. Zielklasse |

Bewusst nicht gesetzt:
- **Abteilung:** In Escola teilt sie eine Klasse für Wahlfächer (meist 3. Sek) und Sport (Knaben/Mädchen) auf. Die
  Stufe A/B/C steckt im Klassennamen.
- **Jahrgangsstufe:** kommt automatisch über die Klasse.

Ohne Ziel bzw. nicht in CMI: Tel Privat der SuS, Mediennutzung Foto/Video, Rufname, Briefanreden. Frühere Schuljahre
liefert der CMI-Export nicht; die Schullaufbahn in Escola beginnt mit 2026/27, die Geschichte bleibt im CMI-Dossier.

## Anpassen

Alle Regeln stehen oben im Skript im Block «Konfiguration» (`GESCHLECHT`, `BERECHTIGT`, `IMPORT_SPALTEN`, Schul-Domains,
vertauschte Eltern-E-Mails, Ersetzungslisten, `KLASSEN_ID` = Escola-Klassen-IDs).

## Offene Punkte

| Punkt | Status |
|---|---|
| Anpassung an die Korrekturen vom 27.11.2026: Geburtstag, Firma und Abteilung der Vertreter mitgeben, Berechtigung als «EB»/«IB» (#335) | Im Test |
| Spaltennamen für Geburtstag, Firma und Abteilung im echten CMI-Export prüfen und in `ERZ_ZUSATZ` nachführen | Offen |
| Tests mit erfundenem CMI-Export (`apis/escola/tests/test_cmi2escola.py`, #335) | Erledigt |
| `openpyxl` nur für dieses Werkzeug freigegeben (Entscheid 28.12.2026), in `docs/third-party.json` eingetragen | Erledigt |
| Import eines Blatts in TEST_A1a mit den neuen Spalten | Offen |

## Testdaten (erfunden)

- `testdaten/feldtest_alle_spalten.py [ziel.xlsx]` – ein Datensatz mit allen importierbaren SuS- und Vertreter-Feldern
  (eindeutige Testwerte, AHV 756.9999… mit gültiger Prüfziffer), dazu `.tsv` und `.json` mit den Sollwerten.
- `testdaten/support_beispieldaten.py [ziel.xlsx]` – Beispieldatei der Supportanfrage an Escola vom 24.11.2026:
  A funktioniert, B und C mit «Vertreter 1 Abteilung (Firma)» (damals Abbruch, behoben 27.11.2026).

Testpersonen nach jedem Test wieder löschen: Person in der Liste auswählen → Aktionen → «… löschen» → «JA, PERSON
LÖSCHEN» (`personManagement.php` `mode=6`, dann `mode=7`; wirkt nur für die gerade gewählte Person). Die API bietet
«Personen definitiv löschen» bewusst nicht an.
