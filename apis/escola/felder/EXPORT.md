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

**API lesen / schreiben:** wo dasselbe Datum über die Escola-API zu lesen bzw. zu schreiben ist. `{id}` = Person,
`GET …/{id}` = `GET /api/v1/students/{id}` bei SuS bzw. `GET /api/v1/persons/{id}` bei anderen Personen (ebenso `PATCH …/{id}`), Feld in
`felder`; schreiben mit `PATCH` und `{"felder": {…}}` (Schreiben braucht `ESCOLA_SCHREIBEN=1` und API-Key).
Bezugspersonen (Mutter, Vater, dynamisch): Beziehung über `/api/v1/students/{id}/guardians`, ihre Personenfelder über
`/api/v1/persons/{person_id}`. (***) = AHV/IBAN/BIC werden maskiert. – = über die API nicht verfügbar; berechnete Felder lassen
sich aus anderen ableiten. Zählung: von 227 Feldern sind 204 über die API lesbar und 173 schreibbar.

## Personalien

| # | Feld | intern | API lesen | API schreiben |
|---|---|---|---|---|
| 1 | Abkürzung | `abbr` | `GET …/{id}` `abbr` | `PATCH …/{id}` `abbr` |
| 2 | Alter | `age` | aus `geburtstag` berechnen | – (berechnet) |
| 3 | AHV-Nummer | `ahv` | `GET …/{id}` `ahv` (***) | `PUT /api/v1/persons/{id}/ahv` |
| 4 | alternativer Vorname (optional) | `alternative_first_name` | `GET …/{id}` `alternative_first_name` | `PATCH …/{id}` `alternative_first_name` |
| 5 | alternativer Name (optional) | `alternative_last_name` | `GET …/{id}` `alternative_last_name` | `PATCH …/{id}` `alternative_last_name` |
| 6 | Beruf | `beruf` | `GET …/{id}` `beruf` | `PATCH …/{id}` `beruf` |
| 7 | c/o-Adresszusatz | `care_of` | `GET …/{id}` `care_of` | `PATCH …/{id}` `care_of` |
| 8 | Politische Gemeinde | `civil_commune_name` | `GET …/{id}` `private_civil_commune_federal_statistical_office_code` | `PATCH …/{id}` `private_civil_commune_federal_statistical_office_code` |
| 9 | Firma/Schule | `firma` | `GET …/{id}` `firma` | `PATCH …/{id}` `firma` |
| 10 | Abteilung Firma/Schule | `firma_abteilung` | `GET …/{id}` `firma_abteilung` | `PATCH …/{id}` `firma_abteilung` |
| 11 | Funktion | `funktion` | `GET …/{id}` `funktion` | `PATCH …/{id}` `funktion` |
| 12 | Geburtsdatum | `geburtstag` | `GET …/{id}` `geburtstag` | `PATCH …/{id}` `geburtstag` |
| 13 | Geschlecht | `geschlecht` | `GET …/{id}` `geschlecht` | `PATCH …/{id}` `geschlecht` |
| 14 | Heimatort | `heimatort` | `GET …/{id}` `heimatort` | `PATCH …/{id}` `heimatort` |
| 15 | Konfession | `konfession` | `GET …/{id}` `konfession` | `PATCH …/{id}` `konfession` |
| 16 | Land | `land` | `GET …/{id}` `private_country_id` | `PATCH …/{id}` `private_country_id` |
| 17 | Land Geschäft | `land_g` | `GET …/{id}` `business_country_id` | `PATCH …/{id}` `business_country_id` |
| 18 | Kartenansicht: Koordinate | `map_view_coordinate` | – | – (berechnet) |
| 19 | Erstsprache | `muttersprache` | `GET …/{id}` `mothertongue_id` | `PATCH …/{id}` `mothertongue_id` |
| 20 | Name | `name` | `GET …/{id}` `name` | `PATCH …/{id}` `name` |
| 21 | Name Vorname | `name_vorname` | `GET …/{id}` `name`, `vorname` | – (berechnet) |
| 22 | Nationalität | `nationalitaet` | `GET …/{id}` `nationality_id` | `PATCH …/{id}` `nationality_id` |
| 23 | offizieller Vorname | `officialFirstName` | – | – |
| 24 | offizieller Name | `officialLastName` | – | – |
| 25 | Ort | `ort` | `GET …/{id}` `private_town_id` | `PATCH …/{id}` `private_town_id` |
| 26 | Ort Geschäft | `ort_g` | `GET …/{id}` `business_town_id` | `PATCH …/{id}` `business_town_id` |
| 27 | weitere Sprachen | `other_languages` | `GET …/{id}` `other_languages` | `PATCH …/{id}` `other_languages` |
| 28 | Geburtsort | `place_of_birth` | `GET …/{id}` `place_of_birth` | `PATCH …/{id}` `place_of_birth` |
| 29 | PLZ | `plz` | `GET …/{id}` `private_town_id` | `PATCH …/{id}` `private_town_id` |
| 30 | PLZ Geschäft | `plz_g` | `GET …/{id}` `business_town_id` | `PATCH …/{id}` `business_town_id` |
| 31 | PLZ Ort | `plz_ort` | `GET …/{id}` `private_town_id` | `PATCH …/{id}` `private_town_id` |
| 32 | Religion | `religion` | `GET …/{id}` `religion` | `PATCH …/{id}` `religion` |
| 33 | ID der Person, bei der die Person wohnt | `same-address-as-id` | – | – (über `same_address_as` beim Anlegen/Import) |
| 34 | Umgangssprache | `sprache` | `GET …/{id}` `colloquial_language_id` | `PATCH …/{id}` `colloquial_language_id` |
| 35 | Strasse | `strasse` | `GET …/{id}` `strasse` | `PATCH …/{id}` `strasse` |
| 36 | Strasse Geschäft | `strasse_g` | `GET …/{id}` `strasse_g` | `PATCH …/{id}` `strasse_g` |
| 37 | Titel | `title` | `GET …/{id}` `titel` | `PATCH …/{id}` `titel` |
| 38 | Vorname | `vorname` | `GET …/{id}` `vorname` | `PATCH …/{id}` `vorname` |
| 39 | Vorname Name | `vorname_name` | `GET …/{id}` `name`, `vorname` | – (berechnet) |
| 40 | Wohnkanton | `wohnkanton` | aus `private_civil_commune…` ableiten | – (berechnet) |

## Kontaktangaben

| # | Feld | intern | API lesen | API schreiben |
|---|---|---|---|---|
| 41 | E-Mail Geschäft | `email` | `GET …/{id}` `email` | `PATCH …/{id}` `email` |
| 42 | E-Mail privat | `email_privat` | `GET …/{id}` `email_privat` | `PATCH …/{id}` `email_privat` |
| 43 | Fax | `fax` | `GET …/{id}` `fax` | `PATCH …/{id}` `fax` |
| 44 | Fax Geschäft | `fax_g` | `GET …/{id}` `fax_g` | `PATCH …/{id}` `fax_g` |
| 45 | IBAN | `iban` | `GET …/{id}` `iban` (***) | – (gesperrt) |
| 46 | Haupt-E-Mail-Adresse | `main_email_adress` | `GET …/{id}` `main_email_address` | – (Login gesperrt) |
| 47 | Mobiltelefon | `natel` | `GET …/{id}` `natel` | `PATCH …/{id}` `natel` |
| 48 | Mobiltelefon Geschäft | `natel_g` | `GET …/{id}` `natel_g` | `PATCH …/{id}` `natel_g` |
| 49 | Postfach Geschäft | `postfach_g` | `GET …/{id}` `postfach_g` | `PATCH …/{id}` `postfach_g` |
| 50 | BIC/SWIFT | `swift` | `GET …/{id}` `swift` (***) | – (gesperrt) |
| 51 | Telefon | `telefon` | `GET …/{id}` `telefon` | `PATCH …/{id}` `telefon` |
| 52 | Telefon 2 | `telefon_2` | `GET …/{id}` `telefon_2` | `PATCH …/{id}` `telefon_2` |
| 53 | Telefon Geschäft | `telefon_g` | `GET …/{id}` `telefon_g` | `PATCH …/{id}` `telefon_g` |
| 54 | Homepage | `website` | `GET …/{id}` `website` | `PATCH …/{id}` `website` |
| 55 | Homepage der Schule | `website_g` | `GET …/{id}` `website_g` | `PATCH …/{id}` `website_g` |

## Gesundheit / Ernährung / Notfall

| # | Feld | intern | API lesen | API schreiben |
|---|---|---|---|---|
| 56 | Zustimmung Abgabe Jod-Tabletten | `accept_iodine_tablets` | `GET /api/v1/students/{id}?abschnitte=health` (nur mit `ESCOLA_GESUNDHEIT=1`; Feldname noch nicht erhoben) | `PATCH /api/v1/students/{id}` (nur mit `ESCOLA_GESUNDHEIT=1`) |
| 57 | Unfallversicherung | `accident_insurance` | `GET /api/v1/students/{id}?abschnitte=health` (nur mit `ESCOLA_GESUNDHEIT=1`; Feldname noch nicht erhoben) | `PATCH /api/v1/students/{id}` (nur mit `ESCOLA_GESUNDHEIT=1`) |
| 58 | Policennummer Unfallversicherung | `accident_insurance_number` | `GET /api/v1/students/{id}?abschnitte=health` (nur mit `ESCOLA_GESUNDHEIT=1`; Feldname noch nicht erhoben) | `PATCH /api/v1/students/{id}` (nur mit `ESCOLA_GESUNDHEIT=1`) |
| 59 | aktive Massnahmen | `activeMeasurements` | – | – |
| 60 | Blutgruppe | `blood_type` | `GET /api/v1/students/{id}?abschnitte=health` (nur mit `ESCOLA_GESUNDHEIT=1`; Feldname noch nicht erhoben) | `PATCH /api/v1/students/{id}` (nur mit `ESCOLA_GESUNDHEIT=1`) |
| 61 | Zahnärztin/Zahnarzt | `dentist` | `GET /api/v1/students/{id}?abschnitte=health` (nur mit `ESCOLA_GESUNDHEIT=1`; Feldname noch nicht erhoben) | `PATCH /api/v1/students/{id}` (nur mit `ESCOLA_GESUNDHEIT=1`) |
| 62 | Ernährungsform | `diet_type` | `GET /api/v1/students/{id}?abschnitte=health` (nur mit `ESCOLA_GESUNDHEIT=1`; Feldname noch nicht erhoben) | `PATCH /api/v1/students/{id}` (nur mit `ESCOLA_GESUNDHEIT=1`) |
| 63 | Weitere Bemerkungen (Ernährung) | `eating_notes` | `GET /api/v1/students/{id}?abschnitte=health` (nur mit `ESCOLA_GESUNDHEIT=1`; Feldname noch nicht erhoben) | `PATCH /api/v1/students/{id}` (nur mit `ESCOLA_GESUNDHEIT=1`) |
| 64 | Notfall-Telefon | `emergency_phone` | `GET …/{id}` `emergency_phone` | `PATCH …/{id}` `emergency_phone` |
| 65 | Notfall-Telefon 2 | `emergency_phone_2` | `GET …/{id}` `emergency_phone_2` | `PATCH …/{id}` `emergency_phone_2` |
| 66 | Notfall-Telefon: Person 2 | `emergency_phone_2_person` | `GET …/{id}` `emergency_phone_2_person` | `PATCH …/{id}` `emergency_phone_2_person` |
| 67 | Notfall-Telefon: Person | `emergency_phone_person` | `GET …/{id}` `emergency_phone_person` | `PATCH …/{id}` `emergency_phone_person` |
| 68 | Hausärztin/Hausarzt | `family_doctor` | `GET /api/v1/students/{id}?abschnitte=health` (nur mit `ESCOLA_GESUNDHEIT=1`; Feldname noch nicht erhoben) | `PATCH /api/v1/students/{id}` (nur mit `ESCOLA_GESUNDHEIT=1`) |
| 69 | Fluor-Behandlung | `fluoro_treatment` | `GET /api/v1/students/{id}?abschnitte=health` (nur mit `ESCOLA_GESUNDHEIT=1`; Feldname noch nicht erhoben) | `PATCH /api/v1/students/{id}` (nur mit `ESCOLA_GESUNDHEIT=1`) |
| 70 | Allergien allgemein | `general_allergies` | `GET /api/v1/students/{id}?abschnitte=health` (nur mit `ESCOLA_GESUNDHEIT=1`; Feldname noch nicht erhoben) | `PATCH /api/v1/students/{id}` (nur mit `ESCOLA_GESUNDHEIT=1`) |
| 71 | Lebensmittel-Allergien | `has_food_allergies` | `GET /api/v1/students/{id}?abschnitte=health` (nur mit `ESCOLA_GESUNDHEIT=1`; Feldname noch nicht erhoben) | `PATCH /api/v1/students/{id}` (nur mit `ESCOLA_GESUNDHEIT=1`) |
| 72 | Lebensmittel-Intoleranzen | `has_food_intolerances` | `GET /api/v1/students/{id}?abschnitte=health` (nur mit `ESCOLA_GESUNDHEIT=1`; Feldname noch nicht erhoben) | `PATCH /api/v1/students/{id}` (nur mit `ESCOLA_GESUNDHEIT=1`) |
| 73 | Krankenkasse | `health_insurance` | `GET /api/v1/students/{id}?abschnitte=health` (nur mit `ESCOLA_GESUNDHEIT=1`; Feldname noch nicht erhoben) | `PATCH /api/v1/students/{id}` (nur mit `ESCOLA_GESUNDHEIT=1`) |
| 74 | Policennummer Krankenkasse | `health_insurance_number` | `GET /api/v1/students/{id}?abschnitte=health` (nur mit `ESCOLA_GESUNDHEIT=1`; Feldname noch nicht erhoben) | `PATCH /api/v1/students/{id}` (nur mit `ESCOLA_GESUNDHEIT=1`) |
| 75 | Weitere Bemerkungen (Gesundheit) | `health_notes` | `GET /api/v1/students/{id}?abschnitte=health` (nur mit `ESCOLA_GESUNDHEIT=1`; Feldname noch nicht erhoben) | `PATCH /api/v1/students/{id}` (nur mit `ESCOLA_GESUNDHEIT=1`) |
| 76 | glutenfrei | `is_gluten_free` | `GET /api/v1/students/{id}?abschnitte=health` (nur mit `ESCOLA_GESUNDHEIT=1`; Feldname noch nicht erhoben) | `PATCH /api/v1/students/{id}` (nur mit `ESCOLA_GESUNDHEIT=1`) |
| 77 | laktosefrei | `is_lactose_free` | `GET /api/v1/students/{id}?abschnitte=health` (nur mit `ESCOLA_GESUNDHEIT=1`; Feldname noch nicht erhoben) | `PATCH /api/v1/students/{id}` (nur mit `ESCOLA_GESUNDHEIT=1`) |
| 78 | letzte Starrkrampf-Impfung | `last_tetanus_vaccination` | `GET /api/v1/students/{id}?abschnitte=health` (nur mit `ESCOLA_GESUNDHEIT=1`; Feldname noch nicht erhoben) | `PATCH /api/v1/students/{id}` (nur mit `ESCOLA_GESUNDHEIT=1`) |
| 79 | nimmt folgende Medikamente ein | `medication` | `GET /api/v1/students/{id}?abschnitte=health` (nur mit `ESCOLA_GESUNDHEIT=1`; Feldname noch nicht erhoben) | `PATCH /api/v1/students/{id}` (nur mit `ESCOLA_GESUNDHEIT=1`) |
| 80 | Medikamenten-Einnahme | `medication_taking` | `GET /api/v1/students/{id}?abschnitte=health` (nur mit `ESCOLA_GESUNDHEIT=1`; Feldname noch nicht erhoben) | `PATCH /api/v1/students/{id}` (nur mit `ESCOLA_GESUNDHEIT=1`) |
| 81 | körperliche Beschwerden | `physical_handicaps` | `GET /api/v1/students/{id}?abschnitte=health` (nur mit `ESCOLA_GESUNDHEIT=1`; Feldname noch nicht erhoben) | `PATCH /api/v1/students/{id}` (nur mit `ESCOLA_GESUNDHEIT=1`) |
| 82 | psychische Probleme | `psychological_problems` | `GET /api/v1/students/{id}?abschnitte=health` (nur mit `ESCOLA_GESUNDHEIT=1`; Feldname noch nicht erhoben) | `PATCH /api/v1/students/{id}` (nur mit `ESCOLA_GESUNDHEIT=1`) |

## Mutter

| # | Feld | intern | API lesen | API schreiben |
|---|---|---|---|---|
| 83 | E-Mail Geschäft Mutter | `business_email_mother` | `GET /api/v1/students/{id}/guardians` (Funktion Mutter) → `GET /api/v1/persons/{person_id}` `email` | `PATCH /api/v1/persons/{person_id}` `email` |
| 84 | c/o-Adresszusatz Mutter | `care_of_mother` | `GET /api/v1/students/{id}/guardians` (Funktion Mutter) → `GET /api/v1/persons/{person_id}` `care_of` | `PATCH /api/v1/persons/{person_id}` `care_of` |
| 85 | Ort Mutter | `city_mother` | `GET /api/v1/students/{id}/guardians` (Funktion Mutter) → `GET /api/v1/persons/{person_id}` `private_town_id` | `PATCH /api/v1/persons/{person_id}` `private_town_id` |
| 86 | Politische Gemeinde Mutter | `civil_commune_name_mother` | `GET /api/v1/students/{id}/guardians` (Funktion Mutter) → `GET /api/v1/persons/{person_id}` `private_civil_commune_federal_statistical_office_code` | `PATCH /api/v1/persons/{person_id}` `private_civil_commune_federal_statistical_office_code` |
| 87 | Zivilstandsdatum Mutter | `civil_status_date_mother` | `GET /api/v1/students/{id}/guardians` (Funktion Mutter) → `GET /api/v1/persons/{person_id}` `civil_status_date` | `PATCH /api/v1/persons/{person_id}` `civil_status_date` |
| 88 | Zivilstand Mutter | `civil_status_mother` | `GET /api/v1/students/{id}/guardians` (Funktion Mutter) → `GET /api/v1/persons/{person_id}` `civil_status` | `PATCH /api/v1/persons/{person_id}` `civil_status` |
| 89 | Land Mutter | `country_mother` | `GET /api/v1/students/{id}/guardians` (Funktion Mutter) → `GET /api/v1/persons/{person_id}` `private_country_id` | `PATCH /api/v1/persons/{person_id}` `private_country_id` |
| 90 | Mutter: erziehungs-/informationsberechtigt | `custodian_type_mother` | `GET /api/v1/students/{id}/guardians` `sorgerecht` (Funktion Mutter) | `PATCH /api/v1/students/{id}/guardians/{relation_id}` `sorgerecht` |
| 91 | Mutter: ist abholberechtigt | `entitled_to_pick_up_mother` | `GET /api/v1/students/{id}/guardians` `abholberechtigt` (Funktion Mutter) | `PATCH /api/v1/students/{id}/guardians/{relation_id}` `abholberechtigt` |
| 92 | Vorname Name Mutter | `first_name_last_name_mother` | `GET /api/v1/students/{id}/guardians` (Funktion Mutter) → `GET /api/v1/persons/{person_id}` `name`, `vorname` | – (berechnet) |
| 93 | Vorname Mutter | `first_name_mother` | `GET /api/v1/students/{id}/guardians` (Funktion Mutter) → `GET /api/v1/persons/{person_id}` `vorname` | `PATCH /api/v1/persons/{person_id}` `vorname` |
| 94 | Geschlecht Mutter | `gender_mother` | `GET /api/v1/students/{id}/guardians` (Funktion Mutter) → `GET /api/v1/persons/{person_id}` `geschlecht` | `PATCH /api/v1/persons/{person_id}` `geschlecht` |
| 95 | Name Vorname Mutter | `last_name_first_name_mother` | `GET /api/v1/students/{id}/guardians` (Funktion Mutter) → `GET /api/v1/persons/{person_id}` `name`, `vorname` | – (berechnet) |
| 96 | Name Mutter | `last_name_mother` | `GET /api/v1/students/{id}/guardians` (Funktion Mutter) → `GET /api/v1/persons/{person_id}` `name` | `PATCH /api/v1/persons/{person_id}` `name` |
| 97 | Kartenansicht: Koordinate Mutter | `map_view_coordinate_mother` | – (Funktion Mutter) | – |
| 98 | Mobiltelefon Mutter | `mobile_phone_mother` | `GET /api/v1/students/{id}/guardians` (Funktion Mutter) → `GET /api/v1/persons/{person_id}` `natel` | `PATCH /api/v1/persons/{person_id}` `natel` |
| 99 | Passwort Mutter | `password_mother` | – (Funktion Mutter) | – |
| 100 | E-Mail privat Mutter | `private_email_mother` | `GET /api/v1/students/{id}/guardians` (Funktion Mutter) → `GET /api/v1/persons/{person_id}` `email_privat` | `PATCH /api/v1/persons/{person_id}` `email_privat` |
| 101 | Telefon 1 Mutter | `private_phone_1_mother` | `GET /api/v1/students/{id}/guardians` (Funktion Mutter) → `GET /api/v1/persons/{person_id}` `telefon` | `PATCH /api/v1/persons/{person_id}` `telefon` |
| 102 | Telefon 2 Mutter | `private_phone_2_mother` | `GET /api/v1/students/{id}/guardians` (Funktion Mutter) → `GET /api/v1/persons/{person_id}` `telefon_2` | `PATCH /api/v1/persons/{person_id}` `telefon_2` |
| 103 | AHV-Nummer Mutter | `social_security_number_mother` | `GET /api/v1/students/{id}/guardians` (Funktion Mutter) → `GET /api/v1/persons/{person_id}` `ahv` (***) | `PUT /api/v1/persons/{person_id}/ahv` |
| 104 | Strasse Mutter | `street_mother` | `GET /api/v1/students/{id}/guardians` (Funktion Mutter) → `GET /api/v1/persons/{person_id}` `strasse` | `PATCH /api/v1/persons/{person_id}` `strasse` |
| 105 | Titel Mutter | `title_mother` | `GET /api/v1/students/{id}/guardians` (Funktion Mutter) → `GET /api/v1/persons/{person_id}` `titel` | `PATCH /api/v1/persons/{person_id}` `titel` |
| 106 | Benutzername Mutter | `username_mother` | `GET /api/v1/students/{id}/guardians` (Funktion Mutter) → `GET /api/v1/persons/{person_id}` `benutzername` | – (Login gesperrt) |
| 107 | PLZ Ort Mutter | `zip_city_mother` | `GET /api/v1/students/{id}/guardians` (Funktion Mutter) → `GET /api/v1/persons/{person_id}` `private_town_id` | `PATCH /api/v1/persons/{person_id}` `private_town_id` |
| 108 | PLZ Mutter | `zip_mother` | `GET /api/v1/students/{id}/guardians` (Funktion Mutter) → `GET /api/v1/persons/{person_id}` `private_town_id` | `PATCH /api/v1/persons/{person_id}` `private_town_id` |

## Vater

| # | Feld | intern | API lesen | API schreiben |
|---|---|---|---|---|
| 109 | E-Mail Geschäft Vater | `business_email_father` | `GET /api/v1/students/{id}/guardians` (Funktion Vater) → `GET /api/v1/persons/{person_id}` `email` | `PATCH /api/v1/persons/{person_id}` `email` |
| 110 | c/o-Adresszusatz Vater | `care_of_father` | `GET /api/v1/students/{id}/guardians` (Funktion Vater) → `GET /api/v1/persons/{person_id}` `care_of` | `PATCH /api/v1/persons/{person_id}` `care_of` |
| 111 | Ort Vater | `city_father` | `GET /api/v1/students/{id}/guardians` (Funktion Vater) → `GET /api/v1/persons/{person_id}` `private_town_id` | `PATCH /api/v1/persons/{person_id}` `private_town_id` |
| 112 | Politische Gemeinde Vater | `civil_commune_name_father` | `GET /api/v1/students/{id}/guardians` (Funktion Vater) → `GET /api/v1/persons/{person_id}` `private_civil_commune_federal_statistical_office_code` | `PATCH /api/v1/persons/{person_id}` `private_civil_commune_federal_statistical_office_code` |
| 113 | Zivilstandsdatum Vater | `civil_status_date_father` | `GET /api/v1/students/{id}/guardians` (Funktion Vater) → `GET /api/v1/persons/{person_id}` `civil_status_date` | `PATCH /api/v1/persons/{person_id}` `civil_status_date` |
| 114 | Zivilstand Vater | `civil_status_father` | `GET /api/v1/students/{id}/guardians` (Funktion Vater) → `GET /api/v1/persons/{person_id}` `civil_status` | `PATCH /api/v1/persons/{person_id}` `civil_status` |
| 115 | Land Vater | `country_father` | `GET /api/v1/students/{id}/guardians` (Funktion Vater) → `GET /api/v1/persons/{person_id}` `private_country_id` | `PATCH /api/v1/persons/{person_id}` `private_country_id` |
| 116 | Vater: erziehungs-/informationsberechtigt | `custodian_type_father` | `GET /api/v1/students/{id}/guardians` `sorgerecht` (Funktion Vater) | `PATCH /api/v1/students/{id}/guardians/{relation_id}` `sorgerecht` |
| 117 | Vater: ist abholberechtigt | `entitled_to_pick_up_father` | `GET /api/v1/students/{id}/guardians` `abholberechtigt` (Funktion Vater) | `PATCH /api/v1/students/{id}/guardians/{relation_id}` `abholberechtigt` |
| 118 | Vorname Vater | `first_name_father` | `GET /api/v1/students/{id}/guardians` (Funktion Vater) → `GET /api/v1/persons/{person_id}` `vorname` | `PATCH /api/v1/persons/{person_id}` `vorname` |
| 119 | Vorname Name Vater | `first_name_last_name_father` | `GET /api/v1/students/{id}/guardians` (Funktion Vater) → `GET /api/v1/persons/{person_id}` `name`, `vorname` | – (berechnet) |
| 120 | Geschlecht Vater | `gender_father` | `GET /api/v1/students/{id}/guardians` (Funktion Vater) → `GET /api/v1/persons/{person_id}` `geschlecht` | `PATCH /api/v1/persons/{person_id}` `geschlecht` |
| 121 | Name Vater | `last_name_father` | `GET /api/v1/students/{id}/guardians` (Funktion Vater) → `GET /api/v1/persons/{person_id}` `name` | `PATCH /api/v1/persons/{person_id}` `name` |
| 122 | Name Vorname Vater | `last_name_first_name_father` | `GET /api/v1/students/{id}/guardians` (Funktion Vater) → `GET /api/v1/persons/{person_id}` `name`, `vorname` | – (berechnet) |
| 123 | Kartenansicht: Koordinate Vater | `map_view_coordinate_father` | – (Funktion Vater) | – |
| 124 | Mobiltelefon Vater | `mobile_phone_father` | `GET /api/v1/students/{id}/guardians` (Funktion Vater) → `GET /api/v1/persons/{person_id}` `natel` | `PATCH /api/v1/persons/{person_id}` `natel` |
| 125 | Passwort Vater | `password_father` | – (Funktion Vater) | – |
| 126 | E-Mail privat Vater | `private_email_father` | `GET /api/v1/students/{id}/guardians` (Funktion Vater) → `GET /api/v1/persons/{person_id}` `email_privat` | `PATCH /api/v1/persons/{person_id}` `email_privat` |
| 127 | Telefon 1 Vater | `private_phone_1_father` | `GET /api/v1/students/{id}/guardians` (Funktion Vater) → `GET /api/v1/persons/{person_id}` `telefon` | `PATCH /api/v1/persons/{person_id}` `telefon` |
| 128 | Telefon 2 Vater | `private_phone_2_father` | `GET /api/v1/students/{id}/guardians` (Funktion Vater) → `GET /api/v1/persons/{person_id}` `telefon_2` | `PATCH /api/v1/persons/{person_id}` `telefon_2` |
| 129 | AHV-Nummer Vater | `social_security_number_father` | `GET /api/v1/students/{id}/guardians` (Funktion Vater) → `GET /api/v1/persons/{person_id}` `ahv` (***) | `PUT /api/v1/persons/{person_id}/ahv` |
| 130 | Strasse Vater | `street_father` | `GET /api/v1/students/{id}/guardians` (Funktion Vater) → `GET /api/v1/persons/{person_id}` `strasse` | `PATCH /api/v1/persons/{person_id}` `strasse` |
| 131 | Titel Vater | `title_father` | `GET /api/v1/students/{id}/guardians` (Funktion Vater) → `GET /api/v1/persons/{person_id}` `titel` | `PATCH /api/v1/persons/{person_id}` `titel` |
| 132 | Benutzername Vater | `username_father` | `GET /api/v1/students/{id}/guardians` (Funktion Vater) → `GET /api/v1/persons/{person_id}` `benutzername` | – (Login gesperrt) |
| 133 | PLZ Ort Vater | `zip_city_father` | `GET /api/v1/students/{id}/guardians` (Funktion Vater) → `GET /api/v1/persons/{person_id}` `private_town_id` | `PATCH /api/v1/persons/{person_id}` `private_town_id` |
| 134 | PLZ Vater | `zip_father` | `GET /api/v1/students/{id}/guardians` (Funktion Vater) → `GET /api/v1/persons/{person_id}` `private_town_id` | `PATCH /api/v1/persons/{person_id}` `private_town_id` |

## Bezugsperson (dynamisch)

| # | Feld | intern | API lesen | API schreiben |
|---|---|---|---|---|
| 135 | Bezugsperson: Email (Geschäft) | `guardian_at_index_business_email` | `GET /api/v1/students/{id}/guardians` → `GET /api/v1/persons/{person_id}` `email` | `PATCH /api/v1/persons/{person_id}` `email` |
| 136 | Bezugsperson: c/o-Adresszusatz | `guardian_at_index_care_of` | `GET /api/v1/students/{id}/guardians` → `GET /api/v1/persons/{person_id}` `care_of` | `PATCH /api/v1/persons/{person_id}` `care_of` |
| 137 | Bezugsperson: Ort | `guardian_at_index_city` | `GET /api/v1/students/{id}/guardians` → `GET /api/v1/persons/{person_id}` `private_town_id` | `PATCH /api/v1/persons/{person_id}` `private_town_id` |
| 138 | Bezugsperson: Politische Gemeinde | `guardian_at_index_civil_commune_name` | `GET /api/v1/students/{id}/guardians` → `GET /api/v1/persons/{person_id}` `private_civil_commune_federal_statistical_office_code` | `PATCH /api/v1/persons/{person_id}` `private_civil_commune_federal_statistical_office_code` |
| 139 | Bezugsperson: Zivilstand | `guardian_at_index_civil_status` | `GET /api/v1/students/{id}/guardians` → `GET /api/v1/persons/{person_id}` `civil_status` | `PATCH /api/v1/persons/{person_id}` `civil_status` |
| 140 | Bezugsperson: Zivilstand (Datum) | `guardian_at_index_civil_status_date` | `GET /api/v1/students/{id}/guardians` → `GET /api/v1/persons/{person_id}` `civil_status_date` | `PATCH /api/v1/persons/{person_id}` `civil_status_date` |
| 141 | Bezugsperson: Land | `guardian_at_index_country` | `GET /api/v1/students/{id}/guardians` → `GET /api/v1/persons/{person_id}` `private_country_id` | `PATCH /api/v1/persons/{person_id}` `private_country_id` |
| 142 | Bezugsperson: erziehungs-/informationsberechtigt | `guardian_at_index_custodian_type` | `GET /api/v1/students/{id}/guardians` `sorgerecht` | `PATCH /api/v1/students/{id}/guardians/{relation_id}` `sorgerecht` |
| 143 | Bezugsperson: Art des Bezugs | `guardian_at_index_description_of_relationship` | `GET /api/v1/students/{id}/guardians` `funktion` | `POST /api/v1/students/{id}/guardians` `funktion` (beim Verknüpfen) |
| 144 | Bezugsperson: abholberechtigt | `guardian_at_index_entitled_to_pick_up` | `GET /api/v1/students/{id}/guardians` `abholberechtigt` | `PATCH /api/v1/students/{id}/guardians/{relation_id}` `abholberechtigt` |
| 145 | Bezugsperson: Vorname | `guardian_at_index_first_name` | `GET /api/v1/students/{id}/guardians` → `GET /api/v1/persons/{person_id}` `vorname` | `PATCH /api/v1/persons/{person_id}` `vorname` |
| 146 | Bezugsperson: Vorname Nachname | `guardian_at_index_first_name_last_name` | `GET /api/v1/students/{id}/guardians` → `GET /api/v1/persons/{person_id}` `name`, `vorname` | – (berechnet) |
| 147 | Bezugsperson: Nachname | `guardian_at_index_last_name` | `GET /api/v1/students/{id}/guardians` → `GET /api/v1/persons/{person_id}` `name` | `PATCH /api/v1/persons/{person_id}` `name` |
| 148 | Bezugsperson: Nachname Vorname | `guardian_at_index_last_name_first_name` | `GET /api/v1/students/{id}/guardians` → `GET /api/v1/persons/{person_id}` `name`, `vorname` | – (berechnet) |
| 149 | Bezugsperson: Kartenansicht: Koordinate | `guardian_at_index_map_view_coordinate` | – | – |
| 150 | Bezugsperson: Passwort | `guardian_at_index_password` | – | – |
| 151 | Bezugsperson: Email (privat) | `guardian_at_index_private_email` | `GET /api/v1/students/{id}/guardians` → `GET /api/v1/persons/{person_id}` `email_privat` | `PATCH /api/v1/persons/{person_id}` `email_privat` |
| 152 | Bezugsperson: Telefon 1 | `guardian_at_index_private_phone_1` | `GET /api/v1/students/{id}/guardians` → `GET /api/v1/persons/{person_id}` `telefon` | `PATCH /api/v1/persons/{person_id}` `telefon` |
| 153 | Bezugsperson: Telefon 2 | `guardian_at_index_private_phone_2` | `GET /api/v1/students/{id}/guardians` → `GET /api/v1/persons/{person_id}` `telefon_2` | `PATCH /api/v1/persons/{person_id}` `telefon_2` |
| 154 | Bezugsperson: Telefon Mobil | `guardian_at_index_private_phone_mobile` | `GET /api/v1/students/{id}/guardians` → `GET /api/v1/persons/{person_id}` `natel` | `PATCH /api/v1/persons/{person_id}` `natel` |
| 155 | Bezugsperson: Strasse | `guardian_at_index_street` | `GET /api/v1/students/{id}/guardians` → `GET /api/v1/persons/{person_id}` `strasse` | `PATCH /api/v1/persons/{person_id}` `strasse` |
| 156 | Bezugsperson: Titel | `guardian_at_index_title` | `GET /api/v1/students/{id}/guardians` → `GET /api/v1/persons/{person_id}` `titel` | `PATCH /api/v1/persons/{person_id}` `titel` |
| 157 | Bezugsperson: Benutzername | `guardian_at_index_username` | `GET /api/v1/students/{id}/guardians` → `GET /api/v1/persons/{person_id}` `benutzername` | – (Login gesperrt) |
| 158 | Bezugsperson: PLZ | `guardian_at_index_zip_code` | `GET /api/v1/students/{id}/guardians` → `GET /api/v1/persons/{person_id}` `private_town_id` | `PATCH /api/v1/persons/{person_id}` `private_town_id` |
| 159 | Bezugsperson: PLZ Ort | `guardian_at_index_zip_code_city` | `GET /api/v1/students/{id}/guardians` → `GET /api/v1/persons/{person_id}` `private_town_id` | `PATCH /api/v1/persons/{person_id}` `private_town_id` |

## Bezüge zu Personen

| # | Feld | intern | API lesen | API schreiben |
|---|---|---|---|---|
| 160 | gesetzliche Vertreter (z.B. Eltern) | `educators` | `GET /api/v1/students/{id}/guardians` | `POST`/`PATCH`/`DELETE /api/v1/students/{id}/guardians…` |
| 161 | hat ältere Geschwister in aktiven Klassen | `has_older_siblings_in_active_classes` | – | – (berechnet) |
| 162 | älteste Schwester/ältester Bruder in aktiven Klassen | `oldest_sibling_in_active_classes` | – | – (berechnet) |
| 163 | Geschwister | `siblings` | – | – |

## Schul- und klassenbezogene Daten

| # | Feld | intern | API lesen | API schreiben |
|---|---|---|---|---|
| 164 | Austrittsdatum | `austritt` | `GET …/{id}` `austritt` | `POST …/{id}/austritt` `datum` |
| 165 | Abteilung | `division` | `GET /api/v1/students/{id}/school-career` | – |
| 166 | Abteilung kommendes Schuljahr | `division_next_schoolyear` | `GET /api/v1/students/{id}/school-career` | – |
| 167 | Jahrgangsstufe | `eigentliche_klasse` | `GET /api/v1/students/{id}/school-career` `felder.Jahrgangsstufe` | – (ergibt sich aus der Klasse) |
| 168 | Jahrgangsstufe kommendes SJ | `eigentliche_klasse_plan` | `GET /api/v1/students/{id}/school-career` (kommendes SJ) | – (ergibt sich aus der Klasse) |
| 169 | Eintrittsdatum | `eintritt` | `GET …/{id}` `eintritt` | `PATCH …/{id}` `eintritt` |
| 170 | Eintrittsdatum 1. Klasse | `entry_date_first_class` | `GET …/{id}` `entry_date_first_class` | `PATCH …/{id}` `entry_date_first_class` |
| 171 | Eintrittsdatum Kindergarten | `entry_date_kindergarden` | `GET …/{id}` `entry_date_kindergarden` | `PATCH …/{id}` `entry_date_kindergarden` |
| 172 | Eintrittsdatum Oberstufe | `entry_date_secondary_school` | `GET …/{id}` `entry_date_secondary_school` | `PATCH …/{id}` `entry_date_secondary_school` |
| 173 | Voraussichtlicher Eintritt | `expected_admission_schoolyear` | – | – (nur Import) |
| 174 | Voraussichtliche Jahrgangsstufe | `expected_schoolclass_level` | – | – (nur Import) |
| 175 | Klasse | `klassen_id` | `GET /api/v1/students` `klasse_id`, `klasse` | `POST /api/v1/students/{id}/class` `{klasse_id, stichtag}` |
| 176 | Klasse kommendes SJ | `klassen_id_plan` | `GET /api/v1/students?schuljahr=1` | `POST /api/v1/students/{id}/class` `{klasse_id, schuljahr: 1}` |
| 177 | Schuleinheit aktuelles SJ | `school_unit_current_school_year` | `GET /api/v1/students` `schulhaus` | – (ergibt sich aus der Klasse) |
| 178 | Schuleinheit kommendes SJ | `school_unit_next_school_year` | `GET /api/v1/students?schuljahr=1` `schulhaus` | – (ergibt sich aus der Klasse) |

## Klassenlehrpersonen

| # | Feld | intern | API lesen | API schreiben |
|---|---|---|---|---|
| 179 | Klassenlehrperson [V. Name] | `class_teacher_1_f_lastname` | `GET /api/v1/classes/{class_id}/class-teachers` `aktuell` | `PUT /api/v1/classes/{class_id}/class-teachers` `aktuell` |
| 180 | Klassenlehrperson [Vorname Name] | `class_teacher_1_firstname_lastname` | `GET /api/v1/classes/{class_id}/class-teachers` `aktuell` | `PUT /api/v1/classes/{class_id}/class-teachers` `aktuell` |
| 181 | Klassenlehrperson [Name Vorname] | `class_teacher_1_lastname_firstname` | `GET /api/v1/classes/{class_id}/class-teachers` `aktuell` | `PUT /api/v1/classes/{class_id}/class-teachers` `aktuell` |
| 182 | Klassenlehrperson B [V. Name] | `class_teacher_2_f_lastname` | `GET /api/v1/classes/{class_id}/class-teachers` `aktuell` | `PUT /api/v1/classes/{class_id}/class-teachers` `aktuell` |
| 183 | Klassenlehrperson B [Vorname Name] | `class_teacher_2_firstname_lastname` | `GET /api/v1/classes/{class_id}/class-teachers` `aktuell` | `PUT /api/v1/classes/{class_id}/class-teachers` `aktuell` |
| 184 | Klassenlehrperson B [Name Vorname] | `class_teacher_2_lastname_firstname` | `GET /api/v1/classes/{class_id}/class-teachers` `aktuell` | `PUT /api/v1/classes/{class_id}/class-teachers` `aktuell` |
| 185 | Klassenlehrperson C [V. Name] | `class_teacher_3_f_lastname` | `GET /api/v1/classes/{class_id}/class-teachers` `aktuell` | `PUT /api/v1/classes/{class_id}/class-teachers` `aktuell` |
| 186 | Klassenlehrperson C [Vorname Name] | `class_teacher_3_firstname_lastname` | `GET /api/v1/classes/{class_id}/class-teachers` `aktuell` | `PUT /api/v1/classes/{class_id}/class-teachers` `aktuell` |
| 187 | Klassenlehrperson C [Name Vorname] | `class_teacher_3_lastname_firstname` | `GET /api/v1/classes/{class_id}/class-teachers` `aktuell` | `PUT /api/v1/classes/{class_id}/class-teachers` `aktuell` |

## Klassenlehrpersonen kommendes SJ

| # | Feld | intern | API lesen | API schreiben |
|---|---|---|---|---|
| 188 | Klassenlehrperson kommendes SJ [V. Name] | `class_teacher_1_next_schoolyear_f_lastname` | `GET /api/v1/classes/{class_id}/class-teachers` `kommend` | `PUT /api/v1/classes/{class_id}/class-teachers` `kommend` |
| 189 | Klassenlehrperson kommendes SJ [Vorname Name] | `class_teacher_1_next_schoolyear_firstname_lastname` | `GET /api/v1/classes/{class_id}/class-teachers` `kommend` | `PUT /api/v1/classes/{class_id}/class-teachers` `kommend` |
| 190 | Klassenlehrperson kommendes SJ [Name Vorname] | `class_teacher_1_next_schoolyear_lastname_firstname` | `GET /api/v1/classes/{class_id}/class-teachers` `kommend` | `PUT /api/v1/classes/{class_id}/class-teachers` `kommend` |
| 191 | Klassenlehrperson B kommendes SJ [V. Name] | `class_teacher_2_next_schoolyear_f_lastname` | `GET /api/v1/classes/{class_id}/class-teachers` `kommend` | `PUT /api/v1/classes/{class_id}/class-teachers` `kommend` |
| 192 | Klassenlehrperson B kommendes SJ [Vorname Name] | `class_teacher_2_next_schoolyear_firstname_lastname` | `GET /api/v1/classes/{class_id}/class-teachers` `kommend` | `PUT /api/v1/classes/{class_id}/class-teachers` `kommend` |
| 193 | Klassenlehrperson B kommendes SJ [Name Vorname] | `class_teacher_2_next_schoolyear_lastname_firstname` | `GET /api/v1/classes/{class_id}/class-teachers` `kommend` | `PUT /api/v1/classes/{class_id}/class-teachers` `kommend` |
| 194 | Klassenlehrperson C kommendes SJ [V. Name] | `class_teacher_3_next_schoolyear_f_lastname` | `GET /api/v1/classes/{class_id}/class-teachers` `kommend` | `PUT /api/v1/classes/{class_id}/class-teachers` `kommend` |
| 195 | Klassenlehrperson C kommendes SJ [Vorname Name] | `class_teacher_3_next_schoolyear_firstname_lastname` | `GET /api/v1/classes/{class_id}/class-teachers` `kommend` | `PUT /api/v1/classes/{class_id}/class-teachers` `kommend` |
| 196 | Klassenlehrperson C kommendes SJ [Name Vorname] | `class_teacher_3_next_schoolyear_lastname_firstname` | `GET /api/v1/classes/{class_id}/class-teachers` `kommend` | `PUT /api/v1/classes/{class_id}/class-teachers` `kommend` |

## Aufenthalt

| # | Feld | intern | API lesen | API schreiben |
|---|---|---|---|---|
| 197 | Name Zuzugsgemeinde | `arrival_municipality_name` | `GET …/{id}` `arrival_municipality_name` | `PATCH …/{id}` `arrival_municipality_name` |
| 198 | Zuzugsdatum | `arrival_timestamp` | `GET …/{id}` `arrival_timestamp` | `PATCH …/{id}` `arrival_timestamp` |
| 199 | Name Wegzugsgemeinde | `departure_municipality_name` | `GET …/{id}` `departure_municipality_name` | `POST …/austritt` `wegzugsgemeinde` |
| 200 | Wegzugsdatum | `departure_timestamp` | `GET …/{id}` `departure_timestamp` | `POST …/austritt` `wegzugsdatum` |
| 201 | Aufenthaltsbewilligung | `residence_permit` | `GET …/{id}` `residence_permit` | `PATCH …/{id}` `residence_permit` |
| 202 | Aufenthaltsbewilligung gültig von | `residence_permit_valid_from` | `GET …/{id}` `residence_permit_valid_from` | `PATCH …/{id}` `residence_permit_valid_from` |
| 203 | Aufenthaltsbewilligung gültig bis | `residence_permit_valid_until` | `GET …/{id}` `residence_permit_valid_until` | `PATCH …/{id}` `residence_permit_valid_until` |

## Einstellungen

| # | Feld | intern | API lesen | API schreiben |
|---|---|---|---|---|
| 204 | Benachrichtigung | `benachrichtigung` | `GET …/{id}` `benachrichtigung` | – (Login gesperrt) |
| 205 | Nachrichten: gelesen-Zeit sichtbar | `messages_read_time_visible_for_other_users` | `GET …/{id}` `messenger_read_state_invisible` | – (Login gesperrt) |
| 206 | Nachrichten: Zielsprache Übersetzung | `messages_translation_language` | – | – |
| 207 | Person kann das Passwort ändern | `user_can_edit_password` | `GET …/{id}` `user_can_edit_password` | – (Login gesperrt) |
| 208 | Person kann den Benutzernamen ändern | `user_can_edit_username` | `GET …/{id}` `user_can_edit_username` | – (Login gesperrt) |
| 209 | MS Passwort 'Microsoft School Data Sync' | `ms_sds_password_6` | – | – |

## MS Dos

| # | Feld | intern | API lesen | API schreiben |
|---|---|---|---|---|
| 210 | MS Benutzername 'Microsoft School Data Sync' | `ms_sds_username_6` | – | – |

## Benutzerdefinierte Felder

| # | Feld | intern | API lesen | API schreiben |
|---|---|---|---|---|
| 211 | Schulort Vorjahr | `additional_field_bista_former_school_location` | `GET …/{id}` `bista_former_school_location` | `PATCH …/{id}` `bista_former_school_location` |
| 212 | Integrierte Sonderschulung | `additional_field_bista_is` | `GET …/{id}` `bista_is` | `PATCH …/{id}` `bista_is` |
| 213 | Lehrplanstatus | `additional_field_bista_plan_stat` | `GET …/{id}` `bista_plan_stat` | `PATCH …/{id}` `bista_plan_stat` |
| 214 | abweichende Schulgemeinde (Sgem) | `additional_field_bista_special_school_commune` | `GET …/{id}` `bista_special_school_commune` | `PATCH …/{id}` `bista_special_school_commune` |
| 215 | Bista-Code SA/Schulart | `additional_field_specific_bista_school_type` | `GET …/{id}` `specific_bista_school_type` | `PATCH …/{id}` `specific_bista_school_type` |

## Statistik

| # | Feld | intern | API lesen | API schreiben |
|---|---|---|---|---|
| 216 | Benutzername | `benutzername` | `GET …/{id}` `benutzername` | – (Login gesperrt) |
| 217 | Zähler | `counter` | – | – |
| 218 | Erstellung | `created` | – | – |
| 219 | Fremd-ID | `foreign_id` | `GET …/{id}` `foreign_id` | `PATCH …/{id}` `foreign_id` |
| 220 | Escola-ID | `id` | `id` in jeder Antwort | – |
| 221 | Letzter Login | `last_login` | `GET /api/v1/persons/{id}/app` `letzter_login` | – |
| 222 | Anzahl Logins | `logins` | `GET /api/v1/persons/{id}/app` `anzahl_logins` | – |
| 223 | Passwort | `password` | – | – |
| 224 | QR-Code-Inhalt | `qr_code_data` | – | – |
| 225 | Rollen | `roles` | `GET /api/v1/persons/{id}/roles` | `PATCH /api/v1/persons/{id}/roles`, `POST …/rollen/ausgetreten` |
| 226 | SuS-Nummer | `studentNumber` | `GET …/{id}` `student_number` | `PATCH …/{id}` `student_number` |
| 227 | Anzahl Schuljahre | `years_in_school` | `GET /api/v1/students/{id}/school-career` (zählen) | – (berechnet) |
