# Escola – alle speicherbaren Felder

Stand: **28.11.2026**, live aus Escola gelesen (Escola-API 1.19.10, Import-Spaltenzuordnung, Konfigurierbare Liste).
Ersetzt die Erhebung vom 14.11.2026 in `_old/projekt-escola/escola-schueler-felder.md`.

**Vollständige Listen:** [Export – 227 Felder](felder/EXPORT.md) · [Import – 150 Zielfelder und Escolas Feldliste](felder/IMPORT.md) ·
maschinenlesbar [`felder/api.json`](felder/api.json), [`felder/export.json`](felder/export.json), [`felder/import.json`](felder/import.json).

| Quelle | Anzahl | Wie erhoben |
|---|---|---|
| **API** (Reiter einer Person) | **100** Felder: 75 bei SuS, 82 bei Lehrpersonen, 57 bei beiden; 80 über `PATCH` schreibbar | `GET /api/v1/students/650?optionen=true`, `GET /api/v1/persons/649?optionen=true` |
| **Import** «Schüler:innen (Klassen)» | **150** Zielfelder (+ «nicht importieren»), davon 68 für Vertreter 1/2 | Spaltenzuordnung, Klasse TEST_A1a (abgebrochen, nichts importiert) |
| **Export** Konfigurierbare Liste | **227** Felder (+ «leeres Feld»), darunter Mutter, Vater, 25 Felder «Bezugsperson (dynamisch)» (wählbar als 1.–10. Bezugsperson bzw. 1.–3. Mutter/Vater/Vormund …), Klassenlehrpersonen | Spaltenauswahl aus «Schüler:innen (Klassen)» **mit einer Klasse, die SuS enthält** (H_A1a). Aus einer leeren Klasse zeigt Escola nur 92 Felder ohne Bezugspersonen. Vorlagen: «ALLES_DEV_BP» (252 Spalten: alle 227, die 25 dynamischen mit 1. Bezugsperson, dazu dieselben 25 mit 2. Bezugsperson), «MINIMAL» (Name, Vorname) |

Nicht enthalten: Reiter **Gesundheit & Ernährung** über die API (nur mit `ESCOLA_GESUNDHEIT=1`, noch nicht erhoben);
seine 22 Felder kennt man aus dem Import (unten). Zusammen sind es rund **125 speicherbare Felder pro Person**.
Escola blendet Felder je nach Konfiguration ein oder aus – bei Änderungen in Escola diese Liste neu erheben.

**Spalten:** SuS / LP = kommt bei Schüler:innen bzw. Lehrpersonen vor · API = ✏️ über `PATCH /api/v1/students/{id}` bzw.
`/api/v1/persons/{id}` schreibbar, 🔒 gesperrt (ggf. eigener Endpunkt) · Import / Export = Spaltenname in Escola, – = nicht vorhanden.
«(Freitext)» = Ergänzungsfeld zu einem Auswahlfeld, wenn der Wert nicht in der Liste steht.

## 1. Felder einer Person (API)


### Name

| Feld | intern | Typ | SuS | LP | API | Import | Export |
|---|---|---|---|---|---|---|---|
| Name | `name` | text | ✓ | ✓ | ✏️ | Name | Name |
| Vorname | `vorname` | text | ✓ | ✓ | ✏️ | Vorname | Vorname |
| Schüler:innen-Nummer | `student_number` | zahl | ✓ |  | ✏️ | Schüler:innen-Nummer | – |
| Titel | `titel` | text | ✓ | ✓ | ✏️ | – | Titel |
| alternativer Name (optional) | `alternative_last_name` | text | ✓ | ✓ | ✏️ | alternativer Name | alternativer Name (optional) |
| alternativer Vorname (optional) | `alternative_first_name` | text | ✓ | ✓ | ✏️ | alternativer Vorname | alternativer Vorname (optional) |
| Geschlecht | `geschlecht` | auswahl | ✓ | ✓ | ✏️ | Geschlecht | Geschlecht |
| Abkürzung | `abbr` | text | ✓ | ✓ | ✏️ | Abkürzung | Abkürzung |

### Login & Einstellungen

| Feld | intern | Typ | SuS | LP | API | Import | Export |
|---|---|---|---|---|---|---|---|
| Benutzername | `benutzername` | text | ✓ | ✓ | 🔒 | – | Benutzername |
| Haupt-E-Mail-Adresse | `main_email_address` | auswahlknopf | ✓ |  | 🔒 | – | Haupt-E-Mail-Adresse |
| Benachrichtigung | `benachrichtigung` | checkbox | ✓ | ✓ | 🔒 | – | Benachrichtigung |
| Kontaktmöglichkeit | `email_pub` | checkbox | ✓ | ✓ | 🔒 | – | – |
| Person kann den Benutzernamen ändern | `user_can_edit_username` | checkbox | ✓ | ✓ | 🔒 | – | Person kann den Benutzernamen ändern |
| Person kann das Passwort ändern | `user_can_edit_password` | checkbox | ✓ | ✓ | 🔒 | – | Person kann das Passwort ändern |
| Nachrichten: Andere sehen, ob ich ihre Nachricht geöffnet habe | `messenger_read_state_invisible` | checkbox |  | ✓ | 🔒 | – | Nachrichten: gelesen-Zeit sichtbar |
| Schülerdossier: Benachrichtigung (als KLP) | `student_dossier_notification` | checkbox |  | ✓ | 🔒 | – | – |
| Schülerdossier: Benachrichtigung (als FLP) | `student_dossier_notification_course_teacher` | checkbox |  | ✓ | 🔒 | – | – |
| Absenzen: Benachrichtigung (als KLP) | `absences_notification` | checkbox |  | ✓ | 🔒 | – | – |
| Absenzen: Benachrichtigung (als FLP) | `absences_notification_course_teacher` | checkbox |  | ✓ | 🔒 | – | – |
| Absenz-Anträge: Benachrichtigung (als KLP) | `absence_suggestion_class_teacher_notification` | checkbox |  | ✓ | 🔒 | – | – |
| Anzeige auf der öffentlichen Lehrpersonen-Liste | `nicht_anzeigen` | checkbox |  | ✓ | 🔒 | – | – |
| Portraitbild: grössere Ansicht und Download erlauben | `portrait_image_high_res_and_download_allowed` | checkbox |  | ✓ | 🔒 | – | – |

### Personalien

| Feld | intern | Typ | SuS | LP | API | Import | Export |
|---|---|---|---|---|---|---|---|
| Geburtsdatum | `geburtstag` | datum | ✓ | ✓ | ✏️ | Geburtstag | Geburtsdatum |
| Beruf | `beruf` | text | ✓ | ✓ | ✏️ | – | Beruf |
| Nationalität | `nationality_id` | auswahl | ✓ | ✓ | ✏️ | Nationalität | Nationalität |
| Nationalität (Freitext) | `nationalitaet` | text | ✓ | ✓ | ✏️ | – | – |
| Heimatort | `heimatort` | text | ✓ | ✓ | ✏️ | Heimatort | Heimatort |
| Geburtsort | `place_of_birth` | text | ✓ | ✓ | ✏️ | Geburtsort | Geburtsort |
| Umgangssprache | `colloquial_language_id` | auswahl | ✓ | ✓ | ✏️ | Umgangssprache | Umgangssprache |
| Umgangssprache (Freitext) | `sprache` | text | ✓ | ✓ | ✏️ | – | – |
| Erstsprache (Muttersprache) | `mothertongue_id` | auswahl | ✓ | ✓ | ✏️ | Erstsprache | Erstsprache |
| Erstsprache (Freitext) | `muttersprache` | text | ✓ | ✓ | ✏️ | – | – |
| weitere Sprachen | `other_languages` | text | ✓ | ✓ | ✏️ | weitere Sprachen | weitere Sprachen |
| Aufenthaltsbewilligung | `residence_permit` | auswahl | ✓ | ✓ | ✏️ | Aufenthaltsbewilligung | Aufenthaltsbewilligung |
| Aufenthaltsbewilligung gültig von | `residence_permit_valid_from` | datum | ✓ | ✓ | ✏️ | Aufenthaltsbewilligung gültig von | Aufenthaltsbewilligung gültig von |
| Aufenthaltsbewilligung gültig bis | `residence_permit_valid_until` | datum | ✓ | ✓ | ✏️ | Aufenthaltsbewilligung gültig bis | Aufenthaltsbewilligung gültig bis |
| Religion | `religion` | text | ✓ | ✓ | ✏️ | Religion | Religion |
| Konfession | `konfession` | text | ✓ | ✓ | ✏️ | Konfession | Konfession |
| AHV-Nummer | `ahv` | text | ✓ | ✓ | 🔒 `PUT /api/v1/persons/{id}/ahv` | AHV-Nummer | AHV-Nummer |
| Zivilstand | `civil_status` | auswahl |  | ✓ | ✏️ | Zivilstand | – |
| Zivilstandsdatum | `civil_status_date` | datum |  | ✓ | ✏️ | Zivilstandsdatum | – |
| Funktion | `funktion` | text |  | ✓ | ✏️ | – | Funktion |
| Eintrittsdatum | `eintritt` | datum | ✓ | ✓ | ✏️ | Eintrittsdatum | Eintrittsdatum |
| Eintrittsdatum Kindergarten | `entry_date_kindergarden` | datum | ✓ |  | ✏️ | Eintrittsdatum Kindergarten | Eintrittsdatum Kindergarten |
| Eintrittsdatum 1. Klasse | `entry_date_first_class` | datum | ✓ |  | ✏️ | Eintrittsdatum 1. Klasse | Eintrittsdatum 1. Klasse |
| Eintrittsdatum Oberstufe | `entry_date_secondary_school` | datum | ✓ |  | ✏️ | Eintrittsdatum Oberstufe | Eintrittsdatum Oberstufe |
| Austrittsdatum | `austritt` | datum | ✓ | ✓ | 🔒 `POST …/austritt` | Austrittsdatum | Austrittsdatum |
| IBAN | `iban` | text | ✓ | ✓ | 🔒 | IBAN | IBAN |
| BIC/SWIFT | `swift` | text | ✓ | ✓ | 🔒 | BIC/SWIFT | BIC/SWIFT |
| Wegzugsdatum | `departure_timestamp` | datum | ✓ | ✓ | 🔒 `POST …/austritt` | Wegzugsdatum | Wegzugsdatum |
| Name Wegzugsgemeinde | `departure_municipality_name` | text | ✓ | ✓ | 🔒 `POST …/austritt` | Name Wegzugsgemeinde | Name Wegzugsgemeinde |
| Zuzugsdatum | `arrival_timestamp` | datum | ✓ | ✓ | ✏️ | Zuzugsdatum | Zuzugsdatum |
| Name Zuzugsgemeinde | `arrival_municipality_name` | text | ✓ | ✓ | ✏️ | Name Zuzugsgemeinde | Name Zuzugsgemeinde |
| Fremd-ID | `foreign_id` | text | ✓ | ✓ | ✏️ | Fremd-ID | Fremd-ID |

### Privat

| Feld | intern | Typ | SuS | LP | API | Import | Export |
|---|---|---|---|---|---|---|---|
| Strasse, Nr. | `strasse` | text | ✓ | ✓ | ✏️ | Strasse | Strasse |
| PLZ & Wohnort | `private_town_id` | auswahl | ✓ | ✓ | ✏️ | PLZ, Ort | PLZ / Ort / PLZ Ort |
| PLZ (Freitext) | `plz` | text | ✓ | ✓ | ✏️ | – | – |
| Ort (Freitext) | `ort` | text | ✓ | ✓ | ✏️ | – | – |
| Politische Gemeinde | `private_civil_commune_federal_statistical_office_code` | auswahl | ✓ | ✓ | ✏️ | Politische Gemeinde | Politische Gemeinde |
| Land | `private_country_id` | auswahl | ✓ | ✓ | ✏️ | Land privat | Land |
| Land (Freitext) | `land` | text | ✓ | ✓ | ✏️ | – | – |
| c/o-Adresszusatz | `care_of` | text | ✓ | ✓ | ✏️ | c/o Adresszusatz | c/o-Adresszusatz |
| Telefon 1 | `telefon` | text | ✓ | ✓ | ✏️ | – | Telefon |
| Telefon 2 | `telefon_2` | text | ✓ | ✓ | ✏️ | – | Telefon 2 |
| Telefon mobil | `natel` | text | ✓ | ✓ | ✏️ | Mobiltelefon | Mobiltelefon |
| Fax | `fax` | text |  | ✓ | ✏️ | – | Fax |
| E-Mail privat | `email_privat` | text | ✓ | ✓ | ✏️ | E-Mail privat | E-Mail privat |
| Homepage | `website` | text | ✓ | ✓ | ✏️ | – | Homepage |
| Notfall-Telefon: Nummer | `emergency_phone` | text | ✓ | ✓ | ✏️ | Notfall-Telefon: Nummer | Notfall-Telefon |
| Notfall-Telefon: Person | `emergency_phone_person` | text | ✓ | ✓ | ✏️ | Notfall-Telefon: Person | Notfall-Telefon: Person |
| Notfall-Telefon 2: Nummer | `emergency_phone_2` | text | ✓ | ✓ | ✏️ | Notfall-Telefon 2: Nummer | Notfall-Telefon 2 |
| Notfall-Telefon 2: Person | `emergency_phone_2_person` | text | ✓ | ✓ | ✏️ | Notfall-Telefon 2: Person | Notfall-Telefon: Person 2 |
| Zukünftige Adresse: Strasse | `class_allocation_future_address_street` | text | ✓ |  | ✏️ | – | – |
| Zukünftige Adresse: Hausnummer | `class_allocation_future_address_house_number` | text | ✓ |  | ✏️ | – | – |
| Zukünftige Adresse: PLZ & Ort | `class_allocation_future_address_commune_id` | auswahl | ✓ |  | ✏️ | – | – |
| Zukünftige Adresse: PLZ (Freitext) | `class_allocation_future_address_fallback_zip_code` | text | ✓ |  | ✏️ | – | – |
| Zukünftige Adresse: Ort (Freitext) | `class_allocation_future_address_fallback_city` | text | ✓ |  | ✏️ | – | – |
| Zukünftige Adresse: Land | `class_allocation_future_address_country_id` | auswahl | ✓ |  | ✏️ | – | – |
| Zukünftige Adresse: Land (Freitext) | `class_allocation_future_address_fallback_country` | text | ✓ |  | ✏️ | – | – |
| Zukünftige Adresse: c/o | `class_allocation_future_address_care_of` | text | ✓ |  | ✏️ | – | – |

### Schule / Geschäft

| Feld | intern | Typ | SuS | LP | API | Import | Export |
|---|---|---|---|---|---|---|---|
| Schule, Firma | `firma` | text |  | ✓ | ✏️ | – | Firma/Schule |
| Abteilung | `firma_abteilung` | text |  | ✓ | ✏️ | – | Abteilung Firma/Schule |
| Strasse, Nr. (Geschäft) | `strasse_g` | text |  | ✓ | ✏️ | – | Strasse Geschäft |
| PLZ & Ort (Geschäft) | `business_town_id` | auswahl |  | ✓ | ✏️ | – | PLZ Geschäft / Ort Geschäft |
| PLZ Geschäft (Freitext) | `plz_g` | text |  | ✓ | ✏️ | – | – |
| Ort Geschäft (Freitext) | `ort_g` | text |  | ✓ | ✏️ | – | – |
| Postfach | `postfach_g` | text |  | ✓ | ✏️ | – | Postfach Geschäft |
| Land (Geschäft) | `business_country_id` | auswahl |  | ✓ | ✏️ | – | Land Geschäft |
| Land Geschäft (Freitext) | `land_g` | text |  | ✓ | ✏️ | – | – |
| Telefon 1 (Geschäft) | `telefon_g` | text |  | ✓ | ✏️ | – | Telefon Geschäft |
| Telefon 2 (Geschäft) | `telefon_g_2` | text |  | ✓ | ✏️ | – | – |
| Telefon mobil (Geschäft) | `natel_g` | text |  | ✓ | ✏️ | – | Mobiltelefon Geschäft |
| Fax (Geschäft) | `fax_g` | text |  | ✓ | ✏️ | – | Fax Geschäft |
| E-Mail (Schule) | `email` | text | ✓ | ✓ | ✏️ (Schulmail: `POST /api/v1/persons/{id}/school-mail`) | E-Mail Geschäft/Schule | E-Mail Geschäft |
| Homepage (Schule) | `website_g` | text | ✓ | ✓ | ✏️ | – | Homepage der Schule |

### BISTA

| Feld | intern | Typ | SuS | LP | API | Import | Export |
|---|---|---|---|---|---|---|---|
| Schulort Vorjahr | `bista_former_school_location` | auswahlknopf | ✓ |  | ✏️ | Schulort Vorjahr | Schulort Vorjahr |
| Lehrplanstatus | `bista_plan_stat` | auswahlknopf | ✓ |  | ✏️ | Lehrplanstatus | Lehrplanstatus |
| Integrierte Sonderschulung | `bista_is` | auswahlknopf | ✓ |  | ✏️ | Integrierte Sonderschulung | Integrierte Sonderschulung |
| abweichende Schulgemeinde (Sgem) | `bista_special_school_commune` | auswahl | ✓ |  | ✏️ | abweichende Schulgemeinde (Sgem) | abweichende Schulgemeinde (Sgem) |
| Bista-Code SA/Schulart | `specific_bista_school_type` | auswahl | ✓ |  | ✏️ | Bista-Code SA/Schulart | Bista-Code SA/Schulart |

Typen: `text`, `zahl`, `datum` (TT.MM.JJJJ), `auswahl` (Wert oder angezeigter Text), `auswahlknopf`, `checkbox`.
Auswahllisten: Nationalität/Land 203, Sprachen 92, Orte 4114, Politische Gemeinden 2117, Aufenthaltsbewilligung 18,
Zivilstand 9, abweichende Schulgemeinde 214, Bista-Code 26 – alle Werte mit `?optionen=true`.

## 2. Nur im Import

### Gesundheit & Ernährung (22) – Reiter in Escola, über die API nur mit `ESCOLA_GESUNDHEIT=1`

Hausärztin/Hausarzt · Zahnärztin/Zahnarzt · Krankenkasse · Policennummer Krankenkasse · Unfallversicherung ·
Policennummer Unfallversicherung · letzte Starrkrampf-Impfung · Körperliche Beschwerden · Psychische Probleme ·
Allergien allgemein · nimmt folgende Medikamente ein · Medikamenten-Einnahme · Ernährungsform · laktosefrei ·
glutenfrei · Lebensmittel-Allergien · Lebensmittel-Intoleranzen · Blutgruppe · Fluor-Behandlung ·
Zustimmung Abgabe Jod-Tabletten · Weitere Bemerkungen (Gesundheit) · Weitere Bemerkungen (Ernährung)

Ja/Nein-Felder akzeptieren «ja/nein/1/0» in beliebiger Schreibweise (README › Personenimport).

### Klasse und Planung (6) – über die API via Klasse/Schullaufbahn, nicht als Personenfeld

Abteilung (SJ 2026/27) · Abteilung (SJ 2027/28) · Jahrgangsstufe (SJ 2026/27) · Jahrgangsstufe (SJ 2027/28) ·
Voraussichtlicher Eintritt · Voraussichtliche Jahrgangsstufe

### Übrige (2)

Startnummer · Escola-ID (Zuordnung zu bestehender Person)

### Vertreter 1 und Vertreter 2 (je 34) – legen eigene Personen (Bezugspersonen) an

Name · Vorname · Geschlecht · Titel · Funktion · ist erziehungsberechtigt/informationsberechtigt · Geburtstag · AHV ·
Heimatort · Geburtsort · Nationalität · Erstsprache · Umgangssprache · Religion · Konfession · Strasse · PLZ · Ort ·
Politische Gemeinde · Land · c/o Adresszusatz · Telefon privat · Telefon 2 privat · Mobiltelefon · Telefon Geschäft ·
Telefon Geschäft 2 · Firma · Abteilung (Firma) · Strasse Geschäft · PLZ Geschäft · Ort Geschäft · E-Mail Geschäft ·
E-Mail privat · Beruf

Spaltenname jeweils «Vertreter 1 …» bzw. «Vertreter 2 …». Über die API: `POST /api/v1/students/{id}/guardians`
(Person, Funktion, Sorgerecht, abholberechtigt) und danach die Felder der Bezugsperson mit `PATCH /api/v1/persons/{id}`.

## 3. Nur im Export (berechnet oder Systemangaben, nicht speicherbar)

Zusätzlich zu den Feldern unten bietet der Export (mit SuS in der Klasse) Feldgruppen für Mutter, Vater,
«Bezugsperson (dynamisch)», Bezüge zu Personen und Klassenlehrpersonen (aktuelles und kommendes SJ).
Vollständige Liste: Vorlage «ALLES_DEV_BP» in Escola laden.


Alter · Name Vorname · Vorname Name · offizieller Name · offizieller Vorname · PLZ Ort · Wohnkanton ·
Kartenansicht: Koordinate · ID der Person, bei der die Person wohnt · MS Benutzername/Passwort «Microsoft School Data
Sync» · Nachrichten: Zielsprache Übersetzung · Zähler · Erstellung · Escola-ID · Letzter Login · Anzahl Logins ·
Passwort · Rollen

## 4. Gespeichert, aber nicht als Personenfeld (eigene Endpunkte)

| Was | API |
|---|---|
| Rollen / Personengruppen (inkl. «Ausgetreten») | `GET/PATCH /api/v1/persons/{id}/roles`, `POST …/rollen/ausgetreten` |
| Bezugspersonen: Funktion, Sorgerecht, abholberechtigt | `/api/v1/students/{id}/guardians` |
| Klasse, Schullaufbahn, Klassenbeginn | `POST /api/v1/students/{id}/class`, `PUT …/klasse/beginn`, `POST /api/v1/classes/{id}/class-start` |
| Arbeitsgruppen | `/api/v1/students/{id}/working-groups` |
| Klassenlehrpersonen (Plätze A/B/C, aktuell/kommend) | `PUT /api/v1/classes/{id}/class-teachers` |
| Fächer-Zuteilung und Rechte (KLR/FP/SpM/Abs) | `PATCH /api/v1/teachers/{id}/subjects` |
| Stundenplan (Fach, Raum, Lehrperson) | `/api/v1/classes/{id}/timetable/{day}/{lektion}` |
| Dokumente im Schülerdossier | `/api/v1/students/{id}/documents` |
| aktiv/inaktiv, App-Zugang | `POST /api/v1/persons/{id}/activate` / `deaktivieren`, `GET /api/v1/persons/{id}/app` |
