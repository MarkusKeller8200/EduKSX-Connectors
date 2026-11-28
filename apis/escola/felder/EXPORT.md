# Escola – Export-Felder (Konfigurierbare Liste)

Stand **28.11.2026**, live aus Escola: Personen › Export › Konfigurierbare Liste, geöffnet aus «Schüler:innen (Klassen)»
mit einer Klasse, die Schüler:innen enthält (H_A1a). Aus einer leeren Klasse zeigt Escola nur 92 Felder (ohne Mutter,
Vater, Bezugspersonen, Klassenlehrpersonen, Bezüge, erweiterte Gesundheits- und Klassenfelder).

**227 Felder** (+ «leeres Feld»). Felder der Gruppe «Bezugsperson (dynamisch)» lassen sich in der Spalte «Auswahl» einer
Bezugsperson zuordnen (1.–10. Bezugsperson, 1.–3. Mutter/Vater/Vormund/… je Funktion); alle anderen Felder gelten für die
Person selbst. Vorlage **ALLES_DEV_BP** (252 Spalten) enthält alle 227 Felder, die 25 dynamischen mit «1. Bezugsperson»
und dieselben 25 noch einmal mit «2. Bezugsperson». Maschinenlesbar: [`export.json`](export.json).

Technik: Spalten der Sitzung setzen `POST inc/ajax/persons/ajax_functions_persons.php` `type=14` (`feldnummer`, `wert`,
`option` = `person-reference_<n>`), einfügen `type=16`, löschen `type=15`, Vorlage laden `type=13&loadTemplate=<id>`,
löschen `type=54&id=<id>`; Export `inc/ajax/persons/adressliste_xls.php?format=xlsx|csv|xml`. Viele Spalten (≈250)
in der Oberfläche darstellen bringt den Browser-Tab zum Absturz → Spalten per Aufruf setzen, Vorlage danach speichern.


## Personalien

| # | Feld | intern |
|---|---|---|
| 1 | Abkürzung | `abbr` |
| 2 | Alter | `age` |
| 3 | AHV-Nummer | `ahv` |
| 4 | alternativer Vorname (optional) | `alternative_first_name` |
| 5 | alternativer Name (optional) | `alternative_last_name` |
| 6 | Beruf | `beruf` |
| 7 | c/o-Adresszusatz | `care_of` |
| 8 | Politische Gemeinde | `civil_commune_name` |
| 9 | Firma/Schule | `firma` |
| 10 | Abteilung Firma/Schule | `firma_abteilung` |
| 11 | Funktion | `funktion` |
| 12 | Geburtsdatum | `geburtstag` |
| 13 | Geschlecht | `geschlecht` |
| 14 | Heimatort | `heimatort` |
| 15 | Konfession | `konfession` |
| 16 | Land | `land` |
| 17 | Land Geschäft | `land_g` |
| 18 | Kartenansicht: Koordinate | `map_view_coordinate` |
| 19 | Erstsprache | `muttersprache` |
| 20 | Name | `name` |
| 21 | Name Vorname | `name_vorname` |
| 22 | Nationalität | `nationalitaet` |
| 23 | offizieller Vorname | `officialFirstName` |
| 24 | offizieller Name | `officialLastName` |
| 25 | Ort | `ort` |
| 26 | Ort Geschäft | `ort_g` |
| 27 | weitere Sprachen | `other_languages` |
| 28 | Geburtsort | `place_of_birth` |
| 29 | PLZ | `plz` |
| 30 | PLZ Geschäft | `plz_g` |
| 31 | PLZ Ort | `plz_ort` |
| 32 | Religion | `religion` |
| 33 | ID der Person, bei der die Person wohnt | `same-address-as-id` |
| 34 | Umgangssprache | `sprache` |
| 35 | Strasse | `strasse` |
| 36 | Strasse Geschäft | `strasse_g` |
| 37 | Titel | `title` |
| 38 | Vorname | `vorname` |
| 39 | Vorname Name | `vorname_name` |
| 40 | Wohnkanton | `wohnkanton` |

## Kontaktangaben

| # | Feld | intern |
|---|---|---|
| 41 | E-Mail Geschäft | `email` |
| 42 | E-Mail privat | `email_privat` |
| 43 | Fax | `fax` |
| 44 | Fax Geschäft | `fax_g` |
| 45 | IBAN | `iban` |
| 46 | Haupt-E-Mail-Adresse | `main_email_adress` |
| 47 | Mobiltelefon | `natel` |
| 48 | Mobiltelefon Geschäft | `natel_g` |
| 49 | Postfach Geschäft | `postfach_g` |
| 50 | BIC/SWIFT | `swift` |
| 51 | Telefon | `telefon` |
| 52 | Telefon 2 | `telefon_2` |
| 53 | Telefon Geschäft | `telefon_g` |
| 54 | Homepage | `website` |
| 55 | Homepage der Schule | `website_g` |

## Gesundheit / Ernährung / Notfall

| # | Feld | intern |
|---|---|---|
| 56 | Zustimmung Abgabe Jod-Tabletten | `accept_iodine_tablets` |
| 57 | Unfallversicherung | `accident_insurance` |
| 58 | Policennummer Unfallversicherung | `accident_insurance_number` |
| 59 | aktive Massnahmen | `activeMeasurements` |
| 60 | Blutgruppe | `blood_type` |
| 61 | Zahnärztin/Zahnarzt | `dentist` |
| 62 | Ernährungsform | `diet_type` |
| 63 | Weitere Bemerkungen (Ernährung) | `eating_notes` |
| 64 | Notfall-Telefon | `emergency_phone` |
| 65 | Notfall-Telefon 2 | `emergency_phone_2` |
| 66 | Notfall-Telefon: Person 2 | `emergency_phone_2_person` |
| 67 | Notfall-Telefon: Person | `emergency_phone_person` |
| 68 | Hausärztin/Hausarzt | `family_doctor` |
| 69 | Fluor-Behandlung | `fluoro_treatment` |
| 70 | Allergien allgemein | `general_allergies` |
| 71 | Lebensmittel-Allergien | `has_food_allergies` |
| 72 | Lebensmittel-Intoleranzen | `has_food_intolerances` |
| 73 | Krankenkasse | `health_insurance` |
| 74 | Policennummer Krankenkasse | `health_insurance_number` |
| 75 | Weitere Bemerkungen (Gesundheit) | `health_notes` |
| 76 | glutenfrei | `is_gluten_free` |
| 77 | laktosefrei | `is_lactose_free` |
| 78 | letzte Starrkrampf-Impfung | `last_tetanus_vaccination` |
| 79 | nimmt folgende Medikamente ein | `medication` |
| 80 | Medikamenten-Einnahme | `medication_taking` |
| 81 | körperliche Beschwerden | `physical_handicaps` |
| 82 | psychische Probleme | `psychological_problems` |

## Mutter

| # | Feld | intern |
|---|---|---|
| 83 | E-Mail Geschäft Mutter | `business_email_mother` |
| 84 | c/o-Adresszusatz Mutter | `care_of_mother` |
| 85 | Ort Mutter | `city_mother` |
| 86 | Politische Gemeinde Mutter | `civil_commune_name_mother` |
| 87 | Zivilstandsdatum Mutter | `civil_status_date_mother` |
| 88 | Zivilstand Mutter | `civil_status_mother` |
| 89 | Land Mutter | `country_mother` |
| 90 | Mutter: erziehungs-/informationsberechtigt | `custodian_type_mother` |
| 91 | Mutter: ist abholberechtigt | `entitled_to_pick_up_mother` |
| 92 | Vorname Name Mutter | `first_name_last_name_mother` |
| 93 | Vorname Mutter | `first_name_mother` |
| 94 | Geschlecht Mutter | `gender_mother` |
| 95 | Name Vorname Mutter | `last_name_first_name_mother` |
| 96 | Name Mutter | `last_name_mother` |
| 97 | Kartenansicht: Koordinate Mutter | `map_view_coordinate_mother` |
| 98 | Mobiltelefon Mutter | `mobile_phone_mother` |
| 99 | Passwort Mutter | `password_mother` |
| 100 | E-Mail privat Mutter | `private_email_mother` |
| 101 | Telefon 1 Mutter | `private_phone_1_mother` |
| 102 | Telefon 2 Mutter | `private_phone_2_mother` |
| 103 | AHV-Nummer Mutter | `social_security_number_mother` |
| 104 | Strasse Mutter | `street_mother` |
| 105 | Titel Mutter | `title_mother` |
| 106 | Benutzername Mutter | `username_mother` |
| 107 | PLZ Ort Mutter | `zip_city_mother` |
| 108 | PLZ Mutter | `zip_mother` |

## Vater

| # | Feld | intern |
|---|---|---|
| 109 | E-Mail Geschäft Vater | `business_email_father` |
| 110 | c/o-Adresszusatz Vater | `care_of_father` |
| 111 | Ort Vater | `city_father` |
| 112 | Politische Gemeinde Vater | `civil_commune_name_father` |
| 113 | Zivilstandsdatum Vater | `civil_status_date_father` |
| 114 | Zivilstand Vater | `civil_status_father` |
| 115 | Land Vater | `country_father` |
| 116 | Vater: erziehungs-/informationsberechtigt | `custodian_type_father` |
| 117 | Vater: ist abholberechtigt | `entitled_to_pick_up_father` |
| 118 | Vorname Vater | `first_name_father` |
| 119 | Vorname Name Vater | `first_name_last_name_father` |
| 120 | Geschlecht Vater | `gender_father` |
| 121 | Name Vater | `last_name_father` |
| 122 | Name Vorname Vater | `last_name_first_name_father` |
| 123 | Kartenansicht: Koordinate Vater | `map_view_coordinate_father` |
| 124 | Mobiltelefon Vater | `mobile_phone_father` |
| 125 | Passwort Vater | `password_father` |
| 126 | E-Mail privat Vater | `private_email_father` |
| 127 | Telefon 1 Vater | `private_phone_1_father` |
| 128 | Telefon 2 Vater | `private_phone_2_father` |
| 129 | AHV-Nummer Vater | `social_security_number_father` |
| 130 | Strasse Vater | `street_father` |
| 131 | Titel Vater | `title_father` |
| 132 | Benutzername Vater | `username_father` |
| 133 | PLZ Ort Vater | `zip_city_father` |
| 134 | PLZ Vater | `zip_father` |

## Bezugsperson (dynamisch)

| # | Feld | intern |
|---|---|---|
| 135 | Bezugsperson: Email (Geschäft) | `guardian_at_index_business_email` |
| 136 | Bezugsperson: c/o-Adresszusatz | `guardian_at_index_care_of` |
| 137 | Bezugsperson: Ort | `guardian_at_index_city` |
| 138 | Bezugsperson: Politische Gemeinde | `guardian_at_index_civil_commune_name` |
| 139 | Bezugsperson: Zivilstand | `guardian_at_index_civil_status` |
| 140 | Bezugsperson: Zivilstand (Datum) | `guardian_at_index_civil_status_date` |
| 141 | Bezugsperson: Land | `guardian_at_index_country` |
| 142 | Bezugsperson: erziehungs-/informationsberechtigt | `guardian_at_index_custodian_type` |
| 143 | Bezugsperson: Art des Bezugs | `guardian_at_index_description_of_relationship` |
| 144 | Bezugsperson: abholberechtigt | `guardian_at_index_entitled_to_pick_up` |
| 145 | Bezugsperson: Vorname | `guardian_at_index_first_name` |
| 146 | Bezugsperson: Vorname Nachname | `guardian_at_index_first_name_last_name` |
| 147 | Bezugsperson: Nachname | `guardian_at_index_last_name` |
| 148 | Bezugsperson: Nachname Vorname | `guardian_at_index_last_name_first_name` |
| 149 | Bezugsperson: Kartenansicht: Koordinate | `guardian_at_index_map_view_coordinate` |
| 150 | Bezugsperson: Passwort | `guardian_at_index_password` |
| 151 | Bezugsperson: Email (privat) | `guardian_at_index_private_email` |
| 152 | Bezugsperson: Telefon 1 | `guardian_at_index_private_phone_1` |
| 153 | Bezugsperson: Telefon 2 | `guardian_at_index_private_phone_2` |
| 154 | Bezugsperson: Telefon Mobil | `guardian_at_index_private_phone_mobile` |
| 155 | Bezugsperson: Strasse | `guardian_at_index_street` |
| 156 | Bezugsperson: Titel | `guardian_at_index_title` |
| 157 | Bezugsperson: Benutzername | `guardian_at_index_username` |
| 158 | Bezugsperson: PLZ | `guardian_at_index_zip_code` |
| 159 | Bezugsperson: PLZ Ort | `guardian_at_index_zip_code_city` |

## Bezüge zu Personen

| # | Feld | intern |
|---|---|---|
| 160 | gesetzliche Vertreter (z.B. Eltern) | `educators` |
| 161 | hat ältere Geschwister in aktiven Klassen | `has_older_siblings_in_active_classes` |
| 162 | älteste Schwester/ältester Bruder in aktiven Klassen | `oldest_sibling_in_active_classes` |
| 163 | Geschwister | `siblings` |

## Schul- und klassenbezogene Daten

| # | Feld | intern |
|---|---|---|
| 164 | Austrittsdatum | `austritt` |
| 165 | Abteilung | `division` |
| 166 | Abteilung kommendes Schuljahr | `division_next_schoolyear` |
| 167 | Jahrgangsstufe | `eigentliche_klasse` |
| 168 | Jahrgangsstufe kommendes SJ | `eigentliche_klasse_plan` |
| 169 | Eintrittsdatum | `eintritt` |
| 170 | Eintrittsdatum 1. Klasse | `entry_date_first_class` |
| 171 | Eintrittsdatum Kindergarten | `entry_date_kindergarden` |
| 172 | Eintrittsdatum Oberstufe | `entry_date_secondary_school` |
| 173 | Voraussichtlicher Eintritt | `expected_admission_schoolyear` |
| 174 | Voraussichtliche Jahrgangsstufe | `expected_schoolclass_level` |
| 175 | Klasse | `klassen_id` |
| 176 | Klasse kommendes SJ | `klassen_id_plan` |
| 177 | Schuleinheit aktuelles SJ | `school_unit_current_school_year` |
| 178 | Schuleinheit kommendes SJ | `school_unit_next_school_year` |

## Klassenlehrpersonen

| # | Feld | intern |
|---|---|---|
| 179 | Klassenlehrperson [V. Name] | `class_teacher_1_f_lastname` |
| 180 | Klassenlehrperson [Vorname Name] | `class_teacher_1_firstname_lastname` |
| 181 | Klassenlehrperson [Name Vorname] | `class_teacher_1_lastname_firstname` |
| 182 | Klassenlehrperson B [V. Name] | `class_teacher_2_f_lastname` |
| 183 | Klassenlehrperson B [Vorname Name] | `class_teacher_2_firstname_lastname` |
| 184 | Klassenlehrperson B [Name Vorname] | `class_teacher_2_lastname_firstname` |
| 185 | Klassenlehrperson C [V. Name] | `class_teacher_3_f_lastname` |
| 186 | Klassenlehrperson C [Vorname Name] | `class_teacher_3_firstname_lastname` |
| 187 | Klassenlehrperson C [Name Vorname] | `class_teacher_3_lastname_firstname` |

## Klassenlehrpersonen kommendes SJ

| # | Feld | intern |
|---|---|---|
| 188 | Klassenlehrperson kommendes SJ [V. Name] | `class_teacher_1_next_schoolyear_f_lastname` |
| 189 | Klassenlehrperson kommendes SJ [Vorname Name] | `class_teacher_1_next_schoolyear_firstname_lastname` |
| 190 | Klassenlehrperson kommendes SJ [Name Vorname] | `class_teacher_1_next_schoolyear_lastname_firstname` |
| 191 | Klassenlehrperson B kommendes SJ [V. Name] | `class_teacher_2_next_schoolyear_f_lastname` |
| 192 | Klassenlehrperson B kommendes SJ [Vorname Name] | `class_teacher_2_next_schoolyear_firstname_lastname` |
| 193 | Klassenlehrperson B kommendes SJ [Name Vorname] | `class_teacher_2_next_schoolyear_lastname_firstname` |
| 194 | Klassenlehrperson C kommendes SJ [V. Name] | `class_teacher_3_next_schoolyear_f_lastname` |
| 195 | Klassenlehrperson C kommendes SJ [Vorname Name] | `class_teacher_3_next_schoolyear_firstname_lastname` |
| 196 | Klassenlehrperson C kommendes SJ [Name Vorname] | `class_teacher_3_next_schoolyear_lastname_firstname` |

## Aufenthalt

| # | Feld | intern |
|---|---|---|
| 197 | Name Zuzugsgemeinde | `arrival_municipality_name` |
| 198 | Zuzugsdatum | `arrival_timestamp` |
| 199 | Name Wegzugsgemeinde | `departure_municipality_name` |
| 200 | Wegzugsdatum | `departure_timestamp` |
| 201 | Aufenthaltsbewilligung | `residence_permit` |
| 202 | Aufenthaltsbewilligung gültig von | `residence_permit_valid_from` |
| 203 | Aufenthaltsbewilligung gültig bis | `residence_permit_valid_until` |

## Einstellungen

| # | Feld | intern |
|---|---|---|
| 204 | Benachrichtigung | `benachrichtigung` |
| 205 | Nachrichten: gelesen-Zeit sichtbar | `messages_read_time_visible_for_other_users` |
| 206 | Nachrichten: Zielsprache Übersetzung | `messages_translation_language` |
| 207 | Person kann das Passwort ändern | `user_can_edit_password` |
| 208 | Person kann den Benutzernamen ändern | `user_can_edit_username` |
| 209 | MS Passwort 'Microsoft School Data Sync' | `ms_sds_password_6` |

## MS Dos

| # | Feld | intern |
|---|---|---|
| 210 | MS Benutzername 'Microsoft School Data Sync' | `ms_sds_username_6` |

## Benutzerdefinierte Felder

| # | Feld | intern |
|---|---|---|
| 211 | Schulort Vorjahr | `additional_field_bista_former_school_location` |
| 212 | Integrierte Sonderschulung | `additional_field_bista_is` |
| 213 | Lehrplanstatus | `additional_field_bista_plan_stat` |
| 214 | abweichende Schulgemeinde (Sgem) | `additional_field_bista_special_school_commune` |
| 215 | Bista-Code SA/Schulart | `additional_field_specific_bista_school_type` |

## Statistik

| # | Feld | intern |
|---|---|---|
| 216 | Benutzername | `benutzername` |
| 217 | Zähler | `counter` |
| 218 | Erstellung | `created` |
| 219 | Fremd-ID | `foreign_id` |
| 220 | Escola-ID | `id` |
| 221 | Letzter Login | `last_login` |
| 222 | Anzahl Logins | `logins` |
| 223 | Passwort | `password` |
| 224 | QR-Code-Inhalt | `qr_code_data` |
| 225 | Rollen | `roles` |
| 226 | SuS-Nummer | `studentNumber` |
| 227 | Anzahl Schuljahre | `years_in_school` |
