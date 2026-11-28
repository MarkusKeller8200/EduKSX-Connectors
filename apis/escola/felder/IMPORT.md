# Escola – Import-Felder (Personenimport)

Zwei Quellen: **A** die Spaltenzuordnung in Escola (live, 28.11.2026) und **B** die Liste von Escola im Support-Artikel
[«Verfügbare Felder beim Daten-Import (Auto-Matching)»](https://support.escola.ch/support/solutions/articles/3000053589)
(Stand des Artikels 26.11.2026). Spalten mit genau diesen Namen ordnet Escola automatisch zu. Ablauf, Wertumwandlungen
und Escolas Korrekturen: [README › Personenimport](../README.md). Maschinenlesbar: [`import.json`](import.json) (Liste A).

## A. Spaltenzuordnung in Escola – 150 Zielfelder

Import in «Schüler:innen (Klassen)», Klasse TEST_A1a, ERGÄNZEN; Zuordnung geöffnet und abgebrochen (nichts importiert).
Die Auswahl enthält zusätzlich «nicht importieren» (151 Einträge). Die Jahrgangsstufen- und Abteilungsfelder tragen das
jeweils aktuelle und kommende Schuljahr im Namen.

### Schüler:in (28)

Name, Vorname, alternativer Name, alternativer Vorname, Geschlecht, Schüler:innen-Nummer, Strasse, PLZ, Ort, Politische Gemeinde, c/o Adresszusatz, Mobiltelefon, E-Mail privat, Heimatort, Geburtsort, Nationalität, Land privat, Umgangssprache, Erstsprache, weitere Sprachen, Religion, Konfession, AHV-Nummer, Zivilstand, Zivilstandsdatum, Geburtstag, Abkürzung, E-Mail Geschäft/Schule

### Vertreter 1 (34)

Vertreter 1 Name, Vertreter 1 Vorname, Vertreter 1 Geschlecht, Vertreter 1 Titel, Vertreter 1 Funktion, Vertreter 1 ist erziehungsberechtigt/informationsberechtigt, Vertreter 1 Geburtstag, Vertreter 1 AHV, Vertreter 1 Heimatort, Vertreter 1 Geburtsort, Vertreter 1 Nationalität, Vertreter 1 Erstsprache, Vertreter 1 Umgangssprache, Vertreter 1 Religion, Vertreter 1 Konfession, Vertreter 1 Strasse, Vertreter 1 PLZ, Vertreter 1 Ort, Vertreter 1 Politische Gemeinde, Vertreter 1 Land, Vertreter 1 c/o Adresszusatz, Vertreter 1 Telefon privat, Vertreter 1 Telefon 2 privat, Vertreter 1 Mobiltelefon, Vertreter 1 Telefon Geschäft, Vertreter 1 Telefon Geschäft 2, Vertreter 1 Firma, Vertreter 1 Abteilung (Firma), Vertreter 1 Strasse Geschäft, Vertreter 1 PLZ Geschäft, Vertreter 1 Ort Geschäft, Vertreter 1 E-Mail Geschäft, Vertreter 1 E-Mail privat, Vertreter 1 Beruf

### Vertreter 2 (34)

Vertreter 2 Name, Vertreter 2 Vorname, Vertreter 2 Geschlecht, Vertreter 2 Titel, Vertreter 2 Funktion, Vertreter 2 ist erziehungsberechtigt/informationsberechtigt, Vertreter 2 Geburtstag, Vertreter 2 AHV, Vertreter 2 Heimatort, Vertreter 2 Geburtsort, Vertreter 2 Nationalität, Vertreter 2 Erstsprache, Vertreter 2 Umgangssprache, Vertreter 2 Religion, Vertreter 2 Konfession, Vertreter 2 Strasse, Vertreter 2 PLZ, Vertreter 2 Ort, Vertreter 2 Politische Gemeinde, Vertreter 2 Land, Vertreter 2 c/o Adresszusatz, Vertreter 2 Telefon privat, Vertreter 2 Telefon 2 privat, Vertreter 2 Mobiltelefon, Vertreter 2 Telefon Geschäft, Vertreter 2 Telefon Geschäft 2, Vertreter 2 Firma, Vertreter 2 Abteilung (Firma), Vertreter 2 Strasse Geschäft, Vertreter 2 PLZ Geschäft, Vertreter 2 Ort Geschäft, Vertreter 2 E-Mail Geschäft, Vertreter 2 E-Mail privat, Vertreter 2 Beruf

### Notfall (4)

Notfall-Telefon: Nummer, Notfall-Telefon: Person, Notfall-Telefon 2: Nummer, Notfall-Telefon 2: Person

### Schule und Klasse (11)

Abteilung (SJ 2026/27), Abteilung (SJ 2027/28), Jahrgangsstufe (SJ 2026/27), Jahrgangsstufe (SJ 2027/28), Eintrittsdatum, Eintrittsdatum Kindergarten, Eintrittsdatum 1. Klasse, Eintrittsdatum Oberstufe, Austrittsdatum, Voraussichtlicher Eintritt, Voraussichtliche Jahrgangsstufe

### Aufenthalt (7)

Aufenthaltsbewilligung, Aufenthaltsbewilligung gültig von, Aufenthaltsbewilligung gültig bis, Wegzugsdatum, Name Wegzugsgemeinde, Zuzugsdatum, Name Zuzugsgemeinde

### Übrige (2)

Fremd-ID, Startnummer

### Gesundheit & Ernährung (22)

Hausärztin/Hausarzt, Zahnärztin/Zahnarzt, Krankenkasse, Policennummer Krankenkasse, Unfallversicherung, Policennummer Unfallversicherung, letzte Starrkrampf-Impfung, Körperliche Beschwerden, Psychische Probleme, Allergien allgemein, nimmt folgende Medikamente ein, Medikamenten-Einnahme, Ernährungsform, laktosefrei, glutenfrei, Lebensmittel-Allergien, Lebensmittel-Intoleranzen, Blutgruppe, Fluor-Behandlung, Zustimmung Abgabe Jod-Tabletten, Weitere Bemerkungen (Gesundheit), Weitere Bemerkungen (Ernährung)

### Bank, Escola-ID (3)

IBAN, BIC/SWIFT, Escola-ID

### BISTA (5)

Schulort Vorjahr, Lehrplanstatus, Integrierte Sonderschulung, abweichende Schulgemeinde (Sgem), Bista-Code SA/Schulart

## B. Liste von Escola (Support-Artikel)

Escola nennt die Liste ausdrücklich «nicht abschliessend». Feldnamen wie im Artikel, Werte gekürzt.

### Schüler:innen

| Feldname | Werte / Format |
|---|---|
| Name / alternativer Name | Text |
| Vorname / alternativer Vorname | Text |
| Geschlecht | w / m oder weiblich / männlich |
| Schüler:innen-Nummer | Zahl |
| c/o Adresszusatz | Text |
| Mobiltelefon | Text |
| E-Mail privat | Text |
| E-Mail Geschäft/Schule | Text |
| Heimatort | Text |
| Nationalität | Land |
| Umgangssprache, Erstsprache | Sprache |
| weitere Sprachen | Text |
| Religion, Konfession | Text |
| AHV-Nummer | 756.xxxx.xxxx.xx (Prüfziffer wird geprüft) |
| Geburtstag | 1.2.1999 oder 01.02.1999 |
| Vertreter 1 Name, Vorname, Titel | Text |
| Vertreter 1 Geschlecht | w / m |
| Vertreter 1 Funktion | Mutter, Vater, Vormund, andere Funktion, Pflegemutter/-vater, Stiefmutter/Partnerin Vater, Stiefvater/Partner Mutter, Grossmutter/-vater, Beistand/Beiständin, Asyl-Koordination, Asyl-Gemeindevertretung, Dolmetschende, Gastmutter/-vater, Familienbegleitung, Trainer:in, Coach, Ansprechperson SPD, Fachstelle Sonderpädagogik, Nanny, Sozialdienst, KESB, Lehrperson externe Schulung, Therapeut:in, Schulbehörde/Schulpflege, Ärztin/Arzt, Tante, Onkel, Partner:in von Mutter/Vater, Erziehungsberatung, Früherziehung, Lehrbetrieb/Arbeit, Fallführung (je nach Schule) |
| Vertreter 1 Geburtstag | Datum |
| Vertreter 1 AHV | AHV-Nummer |
| Vertreter 1 Heimatort, Nationalität, Erstsprache, Umgangssprache, Religion, Konfession | wie SuS |
| Vertreter 1 Strasse, PLZ, Ort | Adresse privat |
| Vertreter 1 Telefon privat, Telefon 2 privat, Mobiltelefon | Text |
| Vertreter 1 Telefon Geschäft, Telefon Geschäft 2 | Text |
| Vertreter 1 Firma, Abteilung (Firma), Strasse Geschäft, PLZ Geschäft, Ort Geschäft | Geschäftsadresse |
| Vertreter 1 E-Mail Geschäft, E-Mail privat | Text |
| Vertreter 1 ist erziehungsberechtigt/informationsberechtigt | Erziehung / Information / Keine (Varianten: README) |
| Vertreter 2 … | alle Felder wie Vertreter 1 |
| Notfall-Telefon: Nummer / Person, Notfall-Telefon 2: Nummer / Person | Text |
| Abteilung (SJ …) | A / B / C; «Abteilung» allein = aktuelles SJ |
| Jahrgangsstufe (SJ …) | z. B. 1. Sekundarschule / 1. Sek |
| Eintrittsdatum, Eintrittsdatum Kindergarten / 1. Klasse / Oberstufe, Austrittsdatum | Datum |
| Aufenthaltsbewilligung | Werte wie in Escola (Schweizer Bürger:in, Ausweis B/C/Ci/G/L EU/EFTA bzw. Drittstaat, F, N, S, Diplomat:in, Sans-Papiers) |
| Aufenthaltsbewilligung gültig von / gültig bis | Datum |
| Wegzugsdatum, Name Wegzugsgemeinde, Zuzugsdatum, Name Zuzugsgemeinde | Datum / Text |
| Fremd-ID | Text |
| Hausärztin/Hausarzt, Zahnärztin/Zahnarzt | «Name Vorname» oder «Vorname Name»; die Person muss in «Ärztinnen & Ärzte» bzw. «Zahnärztinnen & Zahnärzte» existieren |
| Krankenkasse, Policennummer Krankenkasse, Unfallversicherung, Policennummer Unfallversicherung | Text |
| letzte Starrkrampf-Impfung | Datum |
| Körperliche Beschwerden, Psychische Probleme, Allergien allgemein, nimmt folgende Medikamente ein | Text |
| Medikamenten-Einnahme | nicht definiert / selbständig / durch Lehrpersonen / intern |
| Ernährungsform | z. B. vegetarisch / vegan |
| Lebensmittel-Allergien, Lebensmittel-Intoleranzen, Fluor-Behandlung, Zustimmung Abgabe Jod-Tabletten | ja / nein |
| Blutgruppe | A+ / B+ / 0+ / AB+ / A- / B- / 0- / AB- |
| Weitere Bemerkungen (Gesundheit), Weitere Bemerkungen (Ernährung) | Text |
| Anforderungsstufe <Fach> (SJ …) | Sekundarstufe, z. B. I / II / III oder g / m / e |
| eigene Felder (Weitere Infos, SuS-Infos, BISTA …) | wie in Escola definiert |

### Andere Personen (z. B. Lehrpersonen, Eltern)

| Feldname | Werte / Format |
|---|---|
| Name / alternativer Name, Vorname / alternativer Vorname, Titel, Abkürzung | Text |
| Geschlecht | w / m |
| Strasse, PLZ, Ort | Adresse privat |
| Telefon, Telefon 2, Fax, Mobiltelefon, E-Mail privat | Text |
| Heimatort, Nationalität, Beruf, Umgangssprache, Erstsprache, Religion, Konfession | Text / Auswahl |
| AHV-Nummer | AHV-Nummer |
| Geburtstag | Datum |
| Funktion | Text |
| Firma, Abteilung (Firma), Strasse Geschäft, PLZ Geschäft, Ort Geschäft, Land Geschäft, Postfach Geschäft | Geschäftsadresse |
| Telefon Geschäft, Telefon Geschäft 2, Mobiltelefon Geschäft, Fax Geschäft, E-Mail Geschäft/Schule | Text |
| Notfall-Telefon: Nummer / Person | Text |
| Eintrittsdatum, Austrittsdatum | Datum |
| Aufenthaltsbewilligung, … gültig von, … gültig bis | wie oben (zwei Datumsspalten) |
| Wegzugsdatum, Name Wegzugsgemeinde, Zuzugsdatum, Name Zuzugsgemeinde | Datum / Text |
| IBAN, BIC/SWIFT | Text |
| Fremd-ID | Text |
| Zivilstand | ledig / verheiratet / geschieden / verwitwet / eingetragene Partnerschaft / aufgelöste Partnerschaft (gerichtlich, durch Tod, durch Verschollenerklärung) |
| Debitor-ID Abacus, Debitor-ID Innosolv | Text |
| eigene Felder | wie in Escola definiert |

## Abgleich A ↔ B

- **Nur in der Spaltenzuordnung (A):** Strasse/PLZ/Ort, Politische Gemeinde, Land privat und Geburtsort der SuS, Zivilstand(-sdatum)
  und Abkürzung bei SuS, Vertreter Geburtsort/Politische Gemeinde/Land/c/o/Beruf, Voraussichtlicher Eintritt,
  Voraussichtliche Jahrgangsstufe, Startnummer, laktosefrei, glutenfrei, IBAN/BIC bei SuS, Escola-ID, BISTA-Felder.
- **Nur im Artikel (B):** «Anforderungsstufe <Fach> (SJ …)» (in unserer Escola keine solchen Felder eingerichtet),
  Debitor-ID Abacus/Innosolv (nur andere Personen).
- Gesundheitsfelder, Vertreter-Grundfelder, Schul- und Aufenthaltsfelder sind in beiden gleich benannt.
