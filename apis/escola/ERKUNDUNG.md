# Escola – Erkundung der Weboberfläche (14.–16.11.2026)

Stand: **24.12.2026**, aus dem claude.ai-Chat «Escola-API» (14.–16.11.2026) übernommen, damit der Chat archiviert
werden kann. Methode: Aufrufe der Escola-Weboberfläche (sekbuelach.ch) im eingeloggten Admin-Bereich mitgeschnitten,
lesend; geschrieben nur an den Testobjekten (TEST TEST 649, SuS SuS 650, TEST_A1a 120, Arbeitsgruppe TEST 3).
Es wurden **keine Personendaten** übernommen; Namen in Beispielen sind erfunden (#17), IDs sind echt.

Hier steht nur, was die anderen Dokumente nicht schon enthalten. Was die API nutzt, beschreibt
[README › Verwendete Escola-Aufrufe](README.md#verwendete-escola-aufrufe); Felder: [`FELDER.md`](FELDER.md);
Abläufe und Lücken: [`WORKFLOWS.md`](WORKFLOWS.md); Anfragen an Escola: [`ESCOLA-SUPPORT.md`](ESCOLA-SUPPORT.md).
Die ursprünglichen Notizen liegen unverändert in [`_old/projekt-escola/`](../../_old/projekt-escola/) (teilweise überholt).

## Allgemein

| Punkt | Beobachtet |
|---|---|
| Anmeldung | PHP-Session-Cookie (HttpOnly), kein API-/Bearer-Token, kein CSRF-Token in den Stundenplan-Aufrufen. Ablauf mit 2FA: [README › Anmeldung](README.md#anmeldung) |
| Antworten | meist HTML-Fragmente (Prototype.js `Ajax.Updater`), neuere Module JSON (`rpc/collections/…`, `escola/api/…`) |
| Parameter | Prototype serialisiert `null` als leeren Wert (`workgroupId=`); `show_persons_of_group.php`: Lehrpersonenliste mit `schoolclassId=null&workgroupId=null` (Text), übrige Personenlisten ohne Wert (`schoolclassId&workgroupId`); falsch gesendet → «Es ist ein Fehler aufgetreten.» |
| Session-Zustand | aktive Klasse (`admin.php?page_request=6&klassen_id=<ID>`) und aktive Person gelten für alle folgenden Aufrufe → nie parallel mit derselben Sitzung |
| Gefährliche Aufrufe | `application_class.php mode=1` löscht den ganzen Stundenplan; `personManagement.php` führt mit anderen `mode`/`action`-Werten Löschen aus («Personen definitiv löschen») → nur die dokumentierten Werte verwenden, beide sind in der API nicht erreichbar |

## Raster (Lektionen)

Escola-`lessonId` je Schulhaus, Quelle `.timetable-lessons` (zwei `nobr` = von/bis) in `application_class.php` mode=0.
Die API liefert sie über `GET /api/v1/lessons`.

| Lektion | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Hinterbirch (ID 2–12) | 07.30 | 08.20 | 09.10 | 10.15 | 11.05 | 12.00 | 13.10 | 14.00 | 15.00 | 15.50 | 16.40–17.25 |
| Mettmenriet (ID 24–34) | 07.30 | 08.20 | 09.10 | 10.15 | 11.05 | 12.00 | 13.00 | 13.50 | 14.40 | 15.35 | 16.25–17.10 |

Tage `dayCode` A–E = Mo–Fr. `semester` 1/2; im Editor gibt es keinen Semester-Umschalter, Einträge gelten fürs
Schuljahr (Flag «nur 1. Semester» über type=22). Fächer (courseId, Stand 14.11.2026): 21 BS · 22 BG · 12 D · 15 E ·
14 F · 16 Gg · 17 G · 13 M · 19 MI · 20 Mu · 18 NT · 24 RKE · 25 WAH · 99999 «- -» · 0 leer.

## Stundenplan

**Anzeige lesen** (`application_class.php` mode=0): Zelle `div#content_<dayCode>_<lessonId>`, pro Eintrag
`table.stundenplan_innen td`; `span.timetable-course-name` = Fachkürzel; `a.tipped[title]` = HTML
`<b>Fach</b><br>LP1<br />LP2<br /><i>Raum1/Raum2</i>`; 1. `div` = LP-Kürzel (`RiMa/UlRe`), 2. `div` = Raumkürzel.
Die Anzeige enthält keine IDs → über Stammdaten zuordnen oder das Edit-HTML lesen.

**Edit-HTML** (Antwort von type=1): `timetableRowId` aus `delete_entry(<rowId>,'A',2)` bzw. `tt_select_<rowId>`
(`tt_select_new_…` = leere Zelle); Fächer `select#tt_select_<rowId>`; Räume `select#room_id_` / `room_2_id_` /
`room_3_id_<rowId>` (`option[selected]`); Lehrpersonen `input#teacher_<rowId>_<personId>` (`checked`) mit
`edit_teaching_person(rowId, personId)` – nur wenn mehrere Lehrpersonen das Fach haben (README › Stundenplan schreiben).

**Weitere type-Werte** von `inc/ajax/timetable/ajax_functions_timetable.php`, die die API (noch) nicht nutzt:

| Zweck | type | Parameter | Status |
|---|---|---|---|
| Fussnote hinzufügen / löschen | 4 / 6 | `rowId` / `id` | Offen (nicht getestet) |
| Freitext speichern (InPlaceEditor) | 7 | `newTextValue` (+ Editor-ID) | Offen |
| Geschlecht/Teilgruppe | 8 | `gender, rowId` | Offen |
| Nur 1. Semester | 22 | `timetableId, newVal` (0/1) | Offen |
| Nur gültig wenn leer | 24 | `timetableId` | Offen |
| Fach-Platzhalter | 29 | `timetableEntryId` | Offen |
| Texteintrag statt Fach | 1 | `addCourseField=1, entryType=1` | Offen |

**Weitere Aufrufe:**

| Zweck | Aufruf | Status |
|---|---|---|
| Doppelbelegungen (Räume/Personen) prüfen | `GET escola/api/timetable/double-booking-notification?timetableId&schoolYear=0&classId[&roomId][&notifyTeacher=1]` → JSON | Offen – Kandidat für eine Kontrolle nach dem Stundenplan-Abgleich (#6); `notifyTeacher=1` verschickt Mitteilungen, nicht verwenden |
| Stundenplan als PDF (aus Escola) | `GET escola/api/timetable/download/pdf/class?schoolYear=0&useSubjectPlaceholder=0&classId=<ID>&semester=0\|1\|2&export=0` | Offen; PDFs des Stundenplaners einlesen: [`STUNDENPLAN-PDF.md`](STUNDENPLAN-PDF.md) |
| «Stundenplan gespeichert» aktualisieren | `GET inc/ajax/ajax_functions.php?klassen_id=<ID>&type=1` | Offen |
| Teilklassenlegende | `application_class.php` mode=9 | Offen |

## Personen anlegen und transferieren

- `rpc/collections/CaptureNewPersonAdmin/…` (Komponente `escola-capture-new-person`): Kontext
  `{"personCategoryGroup", "schoolclassId", "schoolUnitId"}`. `personCategoryGroup` bestimmt die Rolle:
  `schueler` (+ `schoolclassId`), `students-without-schoolclass`, `future-students`, `lehrperson`, `gruppe_<n>`
  (eigene Rollen, z. B. `gruppe_4` Schulverwaltung). `schoolUnitId` 1 = Hinterbirch, 2 = Mettmenriet.
  `checkForDuplicatePersonsRpc` → `null` oder `{duplicatePersonStructs: [{id, displayName, gender, listOfAllRoles, personPictureUrl, active}]}`;
  `captureNewPersonRpc` → `[<neue ID>, ""]`.
- Transfer: Erfolgsmeldung `<div class="alert alert-success">… wurde ab <Datum> in die Klasse … transferiert.`
  mit Link «Vorgang widerrufen» = `personManagementGotoMode(16, {transferSchoolyear, transferDate})` → `mode=16`.
  **Status: Offen** (nicht getestet, die API bietet Widerrufen bewusst nicht an).
- Sammeltransfer mehrerer Personen: `mode=17&action=1006|1007&element_string=:<id>:<id>:`. **Status: Offen** (nicht getestet).

## Dokumente

Ergänzt [README › Dokumente](README.md#dokumente-absenzen-app-status-arbeitsgruppen-stundenplan-erkundung-28112026)
um Aufrufe aus dem Frontend-Bundle (`escola-docs-folder`, `apiBasePath` = `/escola/api/`), die die API nicht nutzt:

| Zweck | Aufruf | Status |
|---|---|---|
| Zuletzt geänderte Dateien | `GET docs/root/{rootType}/{rootSubtype}/{foreignId}/recent-files?page=n[&search=…]` | Offen |
| Signierter Download-Link | `…/folder-files/{fileId}/json-web-token` | Offen |
| Ordner anlegen / ändern / löschen | `POST …/folders`, `PATCH …/folders/{id}`, `DELETE …/folders/{id}` | nicht verwenden |
| Dokumenten-Sets (Alternative) | `GET docs/set/{setType}/{foreignId}/sets/{setId}`, Download `…/files/{fileId}/download` | Offen |

- Globale Vorlage: `docs/root/global/students/null` → Root 1, Ordner 63 «Schüler:innen-Dokumente».
- Ordner-Felder ausser den im README genannten: `parentFolderId`, `path[]`, `authorizationState`,
  `isReachableForGuardians`, `isReachableForStudents`.
- Überholt: «Dokumenten-API antwortet 403» (14.11.2026) – fehlende Berechtigung, seit 28.11.2026 live geprüft (#3).

## Stammdaten-Skript (überholt)

Vor der API gab es ein Browser-Skript (`escolaStammdaten()`, Konsole im Admin-Bereich), das Klassen, Fächer, Räume und
Lehrpersonen als CSV lud: [`_old/projekt-escola/escola-stammdaten.js`](../../_old/projekt-escola/escola-stammdaten.js).
**Ersetzt durch** `GET /api/v1/export` bzw. die einzelnen Listen-Endpunkte (mit `?format=csv`). Es liest Fächer und Räume
über die Bearbeitungsansicht einer bestehenden Lektion (type=1, danach type=3) – darum kennt Escola Räume nur des eigenen
Schulhauses und Fächer nur, wenn sie der Klasse zugeteilt sind.

## Kontakt Escola

| Datum | Was | Status |
|---|---|---|
| 15.11.2026 | Information an Escola (Geschäftsleitung und Produktverantwortung, per Du) über den Wrapper, mit dem Dokument «Escola-Workflows: Aufwand heute und Automatisierung» ([`docs/workflows-escola.md`](../../docs/workflows-escola.md), PDF in `docs/`) und den «Wünschen an Escola» | Erledigt |
| 15.11.2026 | Fragen, die an der Antwort von Escola hängen: Sichtbarkeit in der Eltern-App pro Phase (#7), Prüfungen mit Note an Eltern (#10) | Offen |
| ab 23.11.2026 | Personenimport: [`ESCOLA-SUPPORT.md`](ESCOLA-SUPPORT.md) | siehe dort |
