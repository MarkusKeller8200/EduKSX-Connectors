# Escola-Personenimport – Testprotokoll 24.11.2026

Protokoll der Live-Tests vom 24.11.2026 auf dem Testsystem (Testklasse TEST_A1a 120, nur erfundene Testpersonen, alle
danach gelöscht). Es hält fest, wie die Erkenntnisse entstanden sind. **Massgebend ist der neuere Stand:** Escola hat
die gefundenen Fehler am 27.11.2026 behoben (Antworten und Nachprüfung in [`../ESCOLA-SUPPORT.md`](../ESCOLA-SUPPORT.md),
aktuelle Feldliste in [`IMPORT.md`](IMPORT.md), Ablauf im [README › Personenimport](../README.md)).

## Vorgehen

1. Alle Felder ermitteln: in der Konfigurierbaren Liste eine Vorlage «ALLES» mit allen Spalten (227 Felder, Export
   siehe [`EXPORT.md`](EXPORT.md)), dazu die Zielfelder der Importzuordnung ausgelesen.
2. Testdatensatz mit allen Feldern importieren (`werkzeuge/cmi2escola/testdaten/feldtest_alle_spalten.py`), Ergebnis
   Feld für Feld mit dem Export vergleichen.
3. Fehler durch schrittweises Weglassen von Spalten eingrenzen (Test 3).

Import in Escola: Personen → Gruppe → «Import» → ERGÄNZEN (JS `send_eform`, `mode=1`) → Excel-Zeilen inkl. Kopfzeile
ins Textfeld einfügen (`send_iform`, `mode=2`) → Spaltenzuordnung (`select spalte_N`) → «Daten importieren»
(`send_wform`, `mode=3`). Kein Datei-Upload.

| Gruppe vor dem Import | Zielfelder | Ergebnis |
|---|---|---|
| «Schüler:innen (Klassen)» + Klasse | 151 | SuS direkt in der Klasse (Jahrgangsstufe, Schuleinheit, Rolle), Eltern angelegt |
| «Zukünftige Schüler:innen (ohne Klasse)» | 141 (ohne Jod, Jahrgangsstufe, Abteilung) | SuS ohne Klasse, Eltern angelegt |
| «Schüler:innen (ohne Klasse)» | 71 | allgemeiner Personenimport ohne Vertreter-Felder – nicht verwenden |

## Befunde 24.11.2026 und Stand

| Befund 24.11.2026 | Stand |
|---|---|
| Mit Spalte «Vertreter 1 Abteilung (Firma)» bricht der Klassenimport beim ersten Vertreter 2 ab («Es ist ein Fehler aufgetreten.»): alle SuS angelegt, nur Vertreter 1 der ersten Zeile | Erledigt – von Escola behoben, nachgeprüft 27.11.2026 |
| Berechtigung der Vertreter ignoriert («ja», «Erziehung», «Information» → immer erziehungsberechtigt) | Erledigt – behoben 27.11.2026 (EB/IB/Keine bzw. Erziehung/Information) |
| Vertreter-Geburtstag verstümmelt (01.04.1981 → «19.4..01.0») | Erledigt – behoben 27.11.2026 |
| «Zustimmung Abgabe Jod-Tabletten» nicht übernommen | Erledigt – behoben 27.11.2026 |
| «Jahrgangsstufe (SJ 2027/28)» nicht übernommen | Erledigt – so gewollt (nur wenn die SuS im SJ schon in einer Klasse ist) |
| Auto-Zuordnung erkennt «Eintrittsdatum Oberstufe», «Jahrgangsstufe (SJ …)», «nimmt folgende Medikamente ein» nicht; «Schweinefleisch-Verzicht» → Ernährungsform | Erledigt – behoben 27.11.2026 |
| c/o der SuS wird durch c/o von Vertreter 1 ersetzt | Erledigt – so gewollt (Adressblock) |
| Mit alternativem Namen zeigt Escola die SuS unter diesem Namen | Erledigt – so gewollt (Rufname) |
| AHV-Prüfziffer wird geprüft; ungültige Nummer nicht übernommen, Person trotzdem angelegt | Erledigt – so gewollt |
| Klassenbeginn = Importtag; Transfer lehnt vergangenes Datum ab (Datumsauswahl `disable-dates-before=<heute>` und serverseitig `personManagement.php mode=14` → «Ungültige Anfrage oder fehlende Eingaben.») | Erledigt – Korrektur über die Schullaufbahn, API `POST /api/v1/classes/{id}/class-start` (L19) |
| Nicht importierbar: Schweinefleisch-Verzicht (als Spalte), Anforderungsstufe pro Fach; Hausarzt/Zahnarzt (Ärzt:in muss in Escola existieren) nicht getestet | Offen |

## Test 3 – Eingrenzung des Abbruchs (24.11.2026, 12:15)

Je 1 SuS, Klassenimport in TEST_A1a, Vertreter 1 mit Name, Vorname, Geschlecht, Funktion, Adresse:

| Vertreter-2-Spalten bzw. weitere Spalten | Ergebnis |
|---|---|
| V2 nur Name, Vorname | ✅ 3 Personen |
| + Geschlecht, Funktion | ✅ |
| + Strasse, PLZ, Ort | ✅ |
| + E-Mail privat | ✅ |
| + Berechtigung «Erziehung» | ✅ |
| + Geburtstag (leer) | ✅ |
| Zeile A aus Test 2 komplett | ❌ Abbruch (reproduziert) |
| ohne SuS-Zusatzfelder (c/o, Jod, Jahrgangsstufe SJ 27/28) | ❌ |
| zusätzlich ohne V1 c/o, Tel. Geschäft 2, Abteilung (Firma), Geschäftsadresse | ✅ |
| ohne V1 c/o, Tel. Geschäft 2, Abteilung (Firma) – mit Geschäftsadresse | ✅ |
| nur V1 c/o zusätzlich | ✅ |
| nur V1 Telefon Geschäft 2 zusätzlich | ✅ |
| **nur V1 Abteilung (Firma) zusätzlich** | ❌ **Abbruch** |

## Test 2 – Berechtigung (24.11.2026, 11:30)

| Variante | Import in | Vertreter 2 Berechtigung | Ergebnis |
|---|---|---|---|
| A–D | Klasse TEST_A1a | Erziehung / Information / Keine / Erziehung + Geburtsdaten | alle 4 SuS angelegt; nur Mutter von A, danach Abbruch (Ursache laut Test 3) |
| E | Zukünftige Schüler:innen | Information | SuS, Mutter und Vater angelegt; Vater trotzdem «erziehungsberechtigt» |

## Feldtest 1 – alle Spalten (121 Spalten, TEST_A1a)

- **Übernommen (SuS):** Name, Vorname, alternativer Name/Vorname, Geschlecht, Schüler:innen-Nummer, Mobiltelefon (+41),
  E-Mail privat, E-Mail Geschäft/Schule (= Haupt-E-Mail), Heimatort, Nationalität, Umgangssprache, Erstsprache, weitere
  Sprachen, Religion, Konfession, AHV, Geburtstag, Notfall-Telefon 1+2 mit Person, Abteilung und Jahrgangsstufe (SJ
  2026/27), Eintrittsdaten (Schule, Kindergarten, 1. Klasse, Oberstufe), Austrittsdatum, Aufenthaltsbewilligung mit
  gültig von/bis, Wegzug und Zuzug, Fremd-ID, Krankenkasse und Unfallversicherung mit Policennummern, Starrkrampf-Impfung,
  Beschwerden, Allergien, Medikamente, Ernährungsform, Lebensmittel-Allergien/-Intoleranzen, Blutgruppe, Fluor,
  Bemerkungen Gesundheit/Ernährung, BISTA Schulort Vorjahr, Lehrplanstatus, Integrierte Sonderschulung.
- **Übernommen (Vertreter 1):** Name, Vorname, Geschlecht, Titel, Funktion, AHV, Heimatort, Nationalität, Erstsprache,
  Umgangssprache, Religion, Konfession, Strasse, PLZ, Ort, Telefon privat, Telefon 2, Mobil, Telefon Geschäft, Firma,
  E-Mail Geschäft und privat. Escola erzeugt automatisch einen Benutzernamen.
- **Weitere Zielfelder im Klassenimport:** SuS Strasse, PLZ, Ort, Politische Gemeinde, Land privat, Geburtsort,
  Zivilstand und -datum, Abkürzung, voraussichtlicher Eintritt, voraussichtliche Jahrgangsstufe, Startnummer,
  laktosefrei, glutenfrei, IBAN, BIC/SWIFT, abweichende Schulgemeinde, Bista-Code SA/Schulart; Vertreter Geburtsort,
  Politische Gemeinde, Land, c/o, Beruf.

## Klassenbeginn über die Schullaufbahn (24.11.2026)

- Escola-Dialog: Person → Schullaufbahn → Eintrag der Klasse → ⋮ → Bearbeiten → «Von: Schuljahresbeginn» → Speichern.
- RPC (in der API umgesetzt, L19): `rpc/collections/SchoolCareer/getSchoolCareer.php`, `getEntryEditFields.php`,
  `updateEntry.php` `{personId, module: "studentGroupsSchoolclass", editId, schoolyear, dateFrom, dateTo, values:
  [{type: "schoolclass", value}, {type: "levelYear", value}]}`; Antwort leer, Escola vergibt eine neue `editId`.
- Messung mit SuS SuS (650): 6 Durchläufe ok, Ø 0,76 s pro SuS (Details im README › Klassenbeginn).
