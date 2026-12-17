# Zuordnung der Pfade: alt → neu (Vertrag 2.0, Dezember 2026)

Refs #250 · Plan: [`PLAN-VERTRAG-2026-12.md`](PLAN-VERTRAG-2026-12.md) Schritt 6a.

Mit Vertrag **2.0** heissen alle fachlichen Pfade der Connectors englisch und stehen unter dem Präfix `/api/v1/`. Die Tabellen unten nennen alle 372 Endpunkte mit altem und neuem Pfad.

## Regeln

- **Alte Pfade liefern 404.** Es gibt weder einen Alias noch eine Weiterleitung. Abnehmer stellen in einem Schritt um.
- **Präfix:** jeder fachliche Endpunkt liegt unter `/api/v1/…`. Am Connector-Server kommt wie bisher der Name der API davor (`/escola/api/v1/…`).
- **Technische Endpunkte bleiben an der Wurzel und unverändert:** `/plugin.json`, `/up`, `/health`, `/metrics`, `/openapi.json`, `/docs`, `/redoc`. Ebenso die Seiten für Menschen (`/login`, `/testseite`).
- **Pfadteile:** jeder feste Pfadteil ist einzeln ins Englische überführt (kebab-case). Pfadparameter in geschweiften Klammern behalten ihren Namen, ausser den in der Spalte «neu» sichtbaren Umbenennungen (z. B. `{klasse_id}` → `{class_id}`, `{dokument_id}` → `{document_id}`, `{tag}` → `{day}`); der Wert ist derselbe.
- **Feldnamen bleiben unverändert:** Request-/Response-Felder und Query-Parameter heissen wie bisher bzw. wie im Fremdsystem.
- **Endpunkt-IDs** in `/plugin.json` und `vertrag.json` entstehen aus dem Pfad und ändern sich deshalb mit; wo die ID von Hand vergeben ist (Durchreiche-APIs), bleibt sie gleich.
- **Vertragsversion:** `x-eduksx.vertrag` steht auf `2.0` (vorher `1.0`).
- Die Zuordnung steht maschinenlesbar in [`pfade-2026-12.json`](pfade-2026-12.json); ein Test (`shared/tests/test_pfade_2026_12.py`) prüft, dass jeder alte Pfad 404 liefert.

## Übersicht

| API | Endpunkte |
|---|---|
| Vorlage (`apis/_vorlage`) | 1 |
| ClickTime | 53 |
| CMI | 29 |
| Deepsign | 58 |
| Entra | 8 |
| ePost | 44 |
| Escola | 89 |
| Inventory360 | 42 |
| Jamf | 8 |
| LMVZ | 22 |
| SL-Planer | 18 |
| **Summe** | **372** |

## Vorlage (`apis/_vorlage`)

| Methode | alt | neu |
|---|---|---|
| GET | `/status` | `/api/v1/status` |

## ClickTime

| Methode | alt | neu |
|---|---|---|
| GET | `/abteilungen` | `/api/v1/departments` |
| GET | `/abteilungen/{department}/vorgesetzte` | `/api/v1/departments/{department}/supervisors` |
| GET | `/adressen` | `/api/v1/addresses` |
| PUT | `/adressen` | `/api/v1/addresses` |
| GET | `/adressen/{address}` | `/api/v1/addresses/{address}` |
| GET | `/auftraege` | `/api/v1/orders` |
| POST | `/auftraege` | `/api/v1/orders` |
| PUT | `/auftraege` | `/api/v1/orders` |
| DELETE | `/auftraege/{order}` | `/api/v1/orders/{order}` |
| GET | `/auftraege/{order}` | `/api/v1/orders/{order}` |
| GET | `/auftraege/{order}/termine` | `/api/v1/orders/{order}/appointments` |
| POST | `/auftraege/{order}/termine` | `/api/v1/orders/{order}/appointments` |
| DELETE | `/auftraege/{order}/termine/{date}` | `/api/v1/orders/{order}/appointments/{date}` |
| GET | `/auftraege/{order}/termine/{date}` | `/api/v1/orders/{order}/appointments/{date}` |
| PATCH | `/auftraege/{order}/termine/{date}` | `/api/v1/orders/{order}/appointments/{date}` |
| PATCH | `/auftraege/{order}/termine/{date}/mitarbeitende` | `/api/v1/orders/{order}/appointments/{date}/employees` |
| PATCH | `/auftraege/{order}/termine/{date}/ressourcen` | `/api/v1/orders/{order}/appointments/{date}/resources` |
| GET | `/auftraege/{order}/terminserien` | `/api/v1/orders/{order}/appointment-series` |
| POST | `/auftraege/{order}/terminserien` | `/api/v1/orders/{order}/appointment-series` |
| DELETE | `/auftraege/{order}/terminserien/{group}` | `/api/v1/orders/{order}/appointment-series/{group}` |
| GET | `/auftraege/{order}/terminserien/{group}` | `/api/v1/orders/{order}/appointment-series/{group}` |
| GET | `/buchungen` | `/api/v1/bookings` |
| POST | `/buchungen` | `/api/v1/bookings` |
| PUT | `/buchungen` | `/api/v1/bookings` |
| DELETE | `/buchungen/{entry}` | `/api/v1/bookings/{entry}` |
| GET | `/feiertagskalender` | `/api/v1/holiday-calendar` |
| GET | `/genehmigungen` | `/api/v1/approvals` |
| GET | `/kumulative` | `/api/v1/cumulatives` |
| GET | `/kunden` | `/api/v1/customers` |
| POST | `/kunden` | `/api/v1/customers` |
| PUT | `/kunden` | `/api/v1/customers` |
| DELETE | `/kunden/{client}` | `/api/v1/customers/{client}` |
| GET | `/mitarbeitende` | `/api/v1/employees` |
| POST | `/mitarbeitende` | `/api/v1/employees` |
| PUT | `/mitarbeitende` | `/api/v1/employees` |
| GET | `/mitarbeitende/{employee_no}` | `/api/v1/employees/{employee_no}` |
| PUT | `/mitarbeitende/{employee_no}` | `/api/v1/employees/{employee_no}` |
| GET | `/mitarbeitende/{employee_no}/anstellungen` | `/api/v1/employees/{employee_no}/employments` |
| PUT | `/mitarbeitende/{employee_no}/anstellungen` | `/api/v1/employees/{employee_no}/employments` |
| GET | `/mitarbeitende/{employee_no}/berechtigungsgruppen` | `/api/v1/employees/{employee_no}/permission-groups` |
| PUT | `/mitarbeitende/{employee_no}/berechtigungsgruppen` | `/api/v1/employees/{employee_no}/permission-groups` |
| GET | `/mitarbeitende/{employee_no}/rollen` | `/api/v1/employees/{employee_no}/roles` |
| PUT | `/mitarbeitende/{employee_no}/rollen` | `/api/v1/employees/{employee_no}/roles` |
| GET | `/projekte` | `/api/v1/projects` |
| PUT | `/projekte` | `/api/v1/projects` |
| GET | `/projekte/{entity}` | `/api/v1/projects/{entity}` |
| GET | `/projekte/{entity}/kategorien` | `/api/v1/projects/{entity}/categories` |
| PUT | `/projekte/{entity}/kategorien` | `/api/v1/projects/{entity}/categories` |
| GET | `/projekte/{entity}/taetigkeiten` | `/api/v1/projects/{entity}/activities` |
| PUT | `/projekte/{entity}/taetigkeiten` | `/api/v1/projects/{entity}/activities` |
| GET | `/salden` | `/api/v1/balances` |
| GET | `/spesen` | `/api/v1/expenses` |
| GET | `/status` | `/api/v1/status` |

## CMI

| Methode | alt | neu |
|---|---|---|
| GET | `/dokumente/{guid}` | `/api/v1/documents/{guid}` |
| GET | `/dokumente/{guid}/inhalt` | `/api/v1/documents/{guid}/content` |
| GET | `/dossiers` | `/api/v1/dossiers` |
| POST | `/dossiers/personal` | `/api/v1/dossiers/staff` |
| POST | `/dossiers/schueler` | `/api/v1/dossiers/students` |
| GET | `/dossiers/{guid}` | `/api/v1/dossiers/{guid}` |
| GET | `/dossiers/{guid}/dokumente` | `/api/v1/dossiers/{guid}/documents` |
| POST | `/dossiers/{guid}/dokumente` | `/api/v1/dossiers/{guid}/documents` |
| GET | `/dossiers/{guid}/ordner` | `/api/v1/dossiers/{guid}/folders` |
| GET | `/klassen` | `/api/v1/classes` |
| POST | `/klassen` | `/api/v1/classes` |
| POST | `/klassen/einteilen` | `/api/v1/classes/assign` |
| GET | `/klassen/{guid}/schueler` | `/api/v1/classes/{guid}/students` |
| GET | `/klassen/{guid}/stufen` | `/api/v1/classes/{guid}/levels` |
| GET | `/kontakte` | `/api/v1/contacts` |
| POST | `/kontakte` | `/api/v1/contacts` |
| POST | `/kontakte/sync` | `/api/v1/contacts/sync` |
| GET | `/kontakte/{guid}` | `/api/v1/contacts/{guid}` |
| PATCH | `/kontakte/{guid}` | `/api/v1/contacts/{guid}` |
| GET | `/kontakte/{guid}/adressen` | `/api/v1/contacts/{guid}/addresses` |
| GET | `/kontakte/{guid}/dossiers` | `/api/v1/contacts/{guid}/dossiers` |
| GET | `/kontakte/{guid}/vollstaendig` | `/api/v1/contacts/{guid}/complete` |
| POST | `/mitarbeitende` | `/api/v1/employees` |
| POST | `/schueler` | `/api/v1/students` |
| GET | `/schueler/{fremdkey}/klassen` | `/api/v1/students/{foreign_key}/classes` |
| GET | `/status` | `/api/v1/status` |
| GET | `/suche/{entitaet}` | `/api/v1/search/{entity}` |
| GET | `/tenants` | `/api/v1/tenants` |
| POST | `/zeugnisse` | `/api/v1/report-cards` |

## Deepsign

| Methode | alt | neu |
|---|---|---|
| GET | `/benutzer/ich` | `/api/v1/users/me` |
| PUT | `/benutzer/ich` | `/api/v1/users/me` |
| GET | `/benutzer/ich/identifikation` | `/api/v1/users/me/identification` |
| GET | `/benutzer/ich/siegel` | `/api/v1/users/me/seal` |
| POST | `/benutzer/ich/unterschrift/vorschau` | `/api/v1/users/me/signature/preview` |
| DELETE | `/benutzer/ich/unterschriftsbild` | `/api/v1/users/me/signature-image` |
| POST | `/benutzer/ich/unterschriftsbild` | `/api/v1/users/me/signature-image` |
| GET | `/dokumente` | `/api/v1/documents` |
| POST | `/dokumente` | `/api/v1/documents` |
| POST | `/dokumente/aus-deepbox` | `/api/v1/documents/from-deepbox` |
| POST | `/dokumente/datei/felder-pruefen` | `/api/v1/documents/file/validate-fields` |
| DELETE | `/dokumente/{dokument_id}` | `/api/v1/documents/{document_id}` |
| GET | `/dokumente/{dokument_id}` | `/api/v1/documents/{document_id}` |
| PUT | `/dokumente/{dokument_id}` | `/api/v1/documents/{document_id}` |
| GET | `/dokumente/{dokument_id}/anhaenge` | `/api/v1/documents/{document_id}/attachments` |
| POST | `/dokumente/{dokument_id}/anhaenge` | `/api/v1/documents/{document_id}/attachments` |
| PUT | `/dokumente/{dokument_id}/anhaenge/reihenfolge` | `/api/v1/documents/{document_id}/attachments/order` |
| DELETE | `/dokumente/{dokument_id}/anhaenge/{attachmentId}` | `/api/v1/documents/{document_id}/attachments/{attachmentId}` |
| PUT | `/dokumente/{dokument_id}/anhaenge/{attachmentId}` | `/api/v1/documents/{document_id}/attachments/{attachmentId}` |
| GET | `/dokumente/{dokument_id}/anhaenge/{attachmentId}/download-link` | `/api/v1/documents/{document_id}/attachments/{attachmentId}/download-link` |
| POST | `/dokumente/{dokument_id}/bearbeiten-link` | `/api/v1/documents/{document_id}/edit-link` |
| POST | `/dokumente/{dokument_id}/beobachtende` | `/api/v1/documents/{document_id}/observers` |
| DELETE | `/dokumente/{dokument_id}/beobachtende/{observerId}` | `/api/v1/documents/{document_id}/observers/{observerId}` |
| PUT | `/dokumente/{dokument_id}/beobachtende/{observerId}` | `/api/v1/documents/{document_id}/observers/{observerId}` |
| POST | `/dokumente/{dokument_id}/dateien` | `/api/v1/documents/{document_id}/files` |
| PUT | `/dokumente/{dokument_id}/dateien/reihenfolge` | `/api/v1/documents/{document_id}/files/order` |
| DELETE | `/dokumente/{dokument_id}/dateien/{fileId}` | `/api/v1/documents/{document_id}/files/{fileId}` |
| GET | `/dokumente/{dokument_id}/dateien/{fileId}` | `/api/v1/documents/{document_id}/files/{fileId}` |
| PUT | `/dokumente/{dokument_id}/dateien/{fileId}` | `/api/v1/documents/{document_id}/files/{fileId}` |
| POST | `/dokumente/{dokument_id}/erinnern` | `/api/v1/documents/{document_id}/remind` |
| PUT | `/dokumente/{dokument_id}/gruppen/reihenfolge` | `/api/v1/documents/{document_id}/groups/order` |
| PUT | `/dokumente/{dokument_id}/gruppen/{signeeGroupId}` | `/api/v1/documents/{document_id}/groups/{signeeGroupId}` |
| PUT | `/dokumente/{dokument_id}/gruppen/{signeeGroupId}/dateien/{fileId}/unterschriftsfelder/{signatureSlot}` | `/api/v1/documents/{document_id}/groups/{signeeGroupId}/files/{fileId}/signature-fields/{signatureSlot}` |
| GET | `/dokumente/{dokument_id}/signiert` | `/api/v1/documents/{document_id}/signed` |
| POST | `/dokumente/{dokument_id}/starten` | `/api/v1/documents/{document_id}/start` |
| DELETE | `/dokumente/{dokument_id}/unterschrift-reihenfolge` | `/api/v1/documents/{document_id}/signing-order` |
| GET | `/dokumente/{dokument_id}/unterschrift-reihenfolge` | `/api/v1/documents/{document_id}/signing-order` |
| PUT | `/dokumente/{dokument_id}/unterschrift-reihenfolge` | `/api/v1/documents/{document_id}/signing-order` |
| PUT | `/dokumente/{dokument_id}/unterschrift-reihenfolge/{signOrderType}` | `/api/v1/documents/{document_id}/signing-order/{signOrderType}` |
| GET | `/dokumente/{dokument_id}/unterzeichnende` | `/api/v1/documents/{document_id}/signees` |
| POST | `/dokumente/{dokument_id}/unterzeichnende` | `/api/v1/documents/{document_id}/signees` |
| DELETE | `/dokumente/{dokument_id}/unterzeichnende/{signeeId}` | `/api/v1/documents/{document_id}/signees/{signeeId}` |
| GET | `/dokumente/{dokument_id}/unterzeichnende/{signeeId}` | `/api/v1/documents/{document_id}/signees/{signeeId}` |
| PUT | `/dokumente/{dokument_id}/unterzeichnende/{signeeId}` | `/api/v1/documents/{document_id}/signees/{signeeId}` |
| POST | `/dokumente/{dokument_id}/zurueckziehen` | `/api/v1/documents/{document_id}/withdraw` |
| GET | `/ereignisse` | `/api/v1/events` |
| GET | `/konto` | `/api/v1/account` |
| POST | `/service/datei/signieren` | `/api/v1/service/file/sign` |
| POST | `/service/datei/versiegeln` | `/api/v1/service/file/seal` |
| POST | `/service/datei/versiegeln/xml` | `/api/v1/service/file/seal/xml` |
| GET | `/service/datei/{fileKey}/herunterladen` | `/api/v1/service/file/{fileKey}/download` |
| GET | `/service/datei/{fileKey}/status` | `/api/v1/service/file/{fileKey}/status` |
| POST | `/service/hash/signieren` | `/api/v1/service/hash/sign` |
| POST | `/service/hash/versiegeln` | `/api/v1/service/hash/seal` |
| GET | `/service/hash/{hashKey}/status` | `/api/v1/service/hash/{hashKey}/status` |
| GET | `/signaturstufen` | `/api/v1/signature-levels` |
| GET | `/status` | `/api/v1/status` |
| POST | `/webhook` | `/api/v1/webhook` |

## Entra

| Methode | alt | neu |
|---|---|---|
| GET | `/benutzer` | `/api/v1/users` |
| GET | `/benutzer/{id}` | `/api/v1/users/{id}` |
| GET | `/benutzer/{id}/gruppen` | `/api/v1/users/{id}/groups` |
| GET | `/gruppen` | `/api/v1/groups` |
| GET | `/gruppen/{id}/mitglieder` | `/api/v1/groups/{id}/members` |
| POST | `/gruppen/{id}/mitglieder` | `/api/v1/groups/{id}/members` |
| GET | `/organisation` | `/api/v1/organization` |
| GET | `/status` | `/api/v1/status` |

## ePost

| Methode | alt | neu |
|---|---|---|
| POST | `/abgleich` | `/api/v1/matching` |
| POST | `/abgleich-laeufe` | `/api/v1/matching-runs` |
| POST | `/abgleich-laeufe-standard` | `/api/v1/default-matching-runs` |
| GET | `/abgleich-laeufe-standard/fortschritt/{matching_run_id}` | `/api/v1/default-matching-runs/progress/{matching_run_id}` |
| GET | `/abgleich-laeufe-standard/{matching_run_id}` | `/api/v1/default-matching-runs/{matching_run_id}` |
| GET | `/abgleich-laeufe/fortschritt/{matching_run_id}` | `/api/v1/matching-runs/progress/{matching_run_id}` |
| GET | `/abgleich-laeufe/{matching_run_id}` | `/api/v1/matching-runs/{matching_run_id}` |
| POST | `/abgleich-standard` | `/api/v1/default-matching` |
| GET | `/briefe` | `/api/v1/letters` |
| POST | `/briefe/gelesen` | `/api/v1/letters/read` |
| GET | `/briefe/geloescht` | `/api/v1/letters/deleted` |
| GET | `/briefe/posteingang/anzahl` | `/api/v1/letters/inbox/count` |
| GET | `/briefe/suche` | `/api/v1/letters/search` |
| DELETE | `/briefe/{letter_id}` | `/api/v1/letters/{letter_id}` |
| GET | `/briefe/{letter_id}` | `/api/v1/letters/{letter_id}` |
| POST | `/briefe/{letter_id}/ablehnen` | `/api/v1/letters/{letter_id}/reject` |
| POST | `/briefe/{letter_id}/annehmen` | `/api/v1/letters/{letter_id}/accept` |
| PATCH | `/briefe/{letter_id}/archivieren` | `/api/v1/letters/{letter_id}/archive` |
| GET | `/briefe/{letter_id}/inhalt` | `/api/v1/letters/{letter_id}/content` |
| GET | `/briefe/{letter_id}/vorschaubild` | `/api/v1/letters/{letter_id}/thumbnail` |
| POST | `/briefe/{letter_id}/wiederherstellen` | `/api/v1/letters/{letter_id}/restore` |
| GET | `/empfaenger` | `/api/v1/recipients` |
| GET | `/iletters/{iletter_id}/antwortdateien/{response_file_id}/inhalt` | `/api/v1/iletters/{iletter_id}/response-files/{response_file_id}/content` |
| POST | `/onboarding` | `/api/v1/onboarding` |
| GET | `/signatur/prozesse` | `/api/v1/signature/processes` |
| POST | `/signatur/prozesse` | `/api/v1/signature/processes` |
| GET | `/signatur/prozesse/{process_id}` | `/api/v1/signature/processes/{process_id}` |
| PATCH | `/signatur/prozesse/{process_id}` | `/api/v1/signature/processes/{process_id}` |
| GET | `/signatur/prozesse/{process_id}/dokument` | `/api/v1/signature/processes/{process_id}/document` |
| PATCH | `/signatur/prozesse/{process_id}/teilnehmende/{participant_id}` | `/api/v1/signature/processes/{process_id}/participants/{participant_id}` |
| GET | `/signatur/verrechnung-firmen` | `/api/v1/signature/billing-companies` |
| GET | `/signatur/verrechnung-freigaben` | `/api/v1/signature/billing-approvals` |
| POST | `/signatur/verrechnung-freigaben` | `/api/v1/signature/billing-approvals` |
| DELETE | `/signatur/verrechnung-freigaben/{entry_id}` | `/api/v1/signature/billing-approvals/{entry_id}` |
| GET | `/status` | `/api/v1/status` |
| POST | `/versand` | `/api/v1/delivery` |
| POST | `/versand-einzeldokument` | `/api/v1/single-document-delivery` |
| POST | `/versand-synchron` | `/api/v1/synchronous-delivery` |
| GET | `/versand/monitoring` | `/api/v1/delivery/monitoring` |
| GET | `/versand/{delivery_id}/status` | `/api/v1/delivery/{delivery_id}/status` |
| POST | `/vorschau/preise` | `/api/v1/preview/prices` |
| GET | `/vorschau/preise/{preview_id}/status` | `/api/v1/preview/prices/{preview_id}/status` |
| POST | `/vorschau/versandkanaele` | `/api/v1/preview/delivery-channels` |
| GET | `/vorschau/versandkanaele/{preview_id}/status` | `/api/v1/preview/delivery-channels/{preview_id}/status` |

## Escola

| Methode | alt | neu |
|---|---|---|
| GET | `/arbeitsgruppen` | `/api/v1/working-groups` |
| GET | `/arbeitsgruppen/{ag_id}/lehrpersonen` | `/api/v1/working-groups/{working_group_id}/teachers` |
| GET | `/arbeitsgruppen/{ag_id}/stundenplan` | `/api/v1/working-groups/{working_group_id}/timetable` |
| POST | `/auth/2fa` | `/api/v1/auth/2fa` |
| POST | `/auth/2fa/app` | `/api/v1/auth/2fa/app` |
| GET | `/auth/2fa/app/{app_token}` | `/api/v1/auth/2fa/app/{app_token}` |
| POST | `/auth/2fa/erneut` | `/api/v1/auth/2fa/resend` |
| POST | `/auth/2fa/methode` | `/api/v1/auth/2fa/method` |
| GET | `/auth/2fa/methoden` | `/api/v1/auth/2fa/methods` |
| POST | `/auth/login` | `/api/v1/auth/login` |
| POST | `/auth/logout` | `/api/v1/auth/logout` |
| GET | `/auth/status` | `/api/v1/auth/status` |
| GET | `/eintraege` | `/api/v1/entries` |
| GET | `/export` | `/api/v1/export` |
| GET | `/faecher` | `/api/v1/subjects` |
| GET | `/fortschritt` | `/api/v1/progress` |
| GET | `/hilfe/schulmail` | `/api/v1/help/school-mail` |
| POST | `/import/pruefen` | `/api/v1/import/validate` |
| GET | `/klassen` | `/api/v1/classes` |
| GET | `/klassen/{klasse_id}/absenzen` | `/api/v1/classes/{class_id}/absences` |
| GET | `/klassen/{klasse_id}/absenzen/auswahl` | `/api/v1/classes/{class_id}/absences/selection` |
| GET | `/klassen/{klasse_id}/eltern` | `/api/v1/classes/{class_id}/parents` |
| GET | `/klassen/{klasse_id}/felder` | `/api/v1/classes/{class_id}/fields` |
| POST | `/klassen/{klasse_id}/klassenbeginn` | `/api/v1/classes/{class_id}/class-start` |
| GET | `/klassen/{klasse_id}/klassenlehrpersonen` | `/api/v1/classes/{class_id}/class-teachers` |
| PUT | `/klassen/{klasse_id}/klassenlehrpersonen` | `/api/v1/classes/{class_id}/class-teachers` |
| GET | `/klassen/{klasse_id}/lehrpersonen` | `/api/v1/classes/{class_id}/teachers` |
| POST | `/klassen/{klasse_id}/stundenplan/abgleich` | `/api/v1/classes/{class_id}/timetable/matching` |
| GET | `/klassen/{klasse_id}/stundenplan/{tag}/{lektion_id}` | `/api/v1/classes/{class_id}/timetable/{day}/{lesson_id}` |
| POST | `/klassen/{klasse_id}/stundenplan/{tag}/{lektion_id}` | `/api/v1/classes/{class_id}/timetable/{day}/{lesson_id}` |
| DELETE | `/klassen/{klasse_id}/stundenplan/{tag}/{lektion_id}/{eintrag_id}` | `/api/v1/classes/{class_id}/timetable/{day}/{lesson_id}/{entry_id}` |
| PATCH | `/klassen/{klasse_id}/stundenplan/{tag}/{lektion_id}/{eintrag_id}` | `/api/v1/classes/{class_id}/timetable/{day}/{lesson_id}/{entry_id}` |
| GET | `/klassen/{klasse_id}/zeugnisse` | `/api/v1/classes/{class_id}/report-cards` |
| GET | `/klassenlisten` | `/api/v1/class-lists` |
| GET | `/lehrpersonen` | `/api/v1/teachers` |
| GET | `/lehrpersonen/{lp_id}/einsatz` | `/api/v1/teachers/{teacher_id}/assignment` |
| POST | `/lehrpersonen/{lp_id}/ersetzen` | `/api/v1/teachers/{teacher_id}/replace` |
| GET | `/lehrpersonen/{lp_id}/faecher` | `/api/v1/teachers/{teacher_id}/subjects` |
| PATCH | `/lehrpersonen/{lp_id}/faecher` | `/api/v1/teachers/{teacher_id}/subjects` |
| GET | `/lektionen` | `/api/v1/lessons` |
| POST | `/mitarbeitende` | `/api/v1/employees` |
| GET | `/personen` | `/api/v1/persons` |
| POST | `/personen` | `/api/v1/persons` |
| GET | `/personen/rollen` | `/api/v1/persons/roles` |
| GET | `/personen/{pid}` | `/api/v1/persons/{pid}` |
| PATCH | `/personen/{pid}` | `/api/v1/persons/{pid}` |
| PUT | `/personen/{pid}/ahv` | `/api/v1/persons/{pid}/ahv` |
| POST | `/personen/{pid}/aktivieren` | `/api/v1/persons/{pid}/activate` |
| GET | `/personen/{pid}/app` | `/api/v1/persons/{pid}/app` |
| POST | `/personen/{pid}/austritt` | `/api/v1/persons/{pid}/departure` |
| POST | `/personen/{pid}/deaktivieren` | `/api/v1/persons/{pid}/deactivate` |
| GET | `/personen/{pid}/kinder` | `/api/v1/persons/{pid}/children` |
| GET | `/personen/{pid}/rollen` | `/api/v1/persons/{pid}/roles` |
| PATCH | `/personen/{pid}/rollen` | `/api/v1/persons/{pid}/roles` |
| POST | `/personen/{pid}/rollen/ausgetreten` | `/api/v1/persons/{pid}/roles/departed` |
| POST | `/personen/{pid}/schulmail` | `/api/v1/persons/{pid}/school-mail` |
| GET | `/raeume` | `/api/v1/rooms` |
| GET | `/ressourcen` | `/api/v1/resources` |
| GET | `/ressourcen/kategorien` | `/api/v1/resources/categories` |
| GET | `/ressourcen/zeiteinteilung` | `/api/v1/resources/time-slots` |
| GET | `/rollen` | `/api/v1/roles` |
| GET | `/schueler` | `/api/v1/students` |
| POST | `/schueler` | `/api/v1/students` |
| GET | `/schueler/{pid}` | `/api/v1/students/{pid}` |
| PATCH | `/schueler/{pid}` | `/api/v1/students/{pid}` |
| GET | `/schueler/{pid}/absenzen` | `/api/v1/students/{pid}/absences` |
| GET | `/schueler/{pid}/arbeitsgruppen` | `/api/v1/students/{pid}/working-groups` |
| POST | `/schueler/{pid}/arbeitsgruppen` | `/api/v1/students/{pid}/working-groups` |
| DELETE | `/schueler/{pid}/arbeitsgruppen/{wg_id}` | `/api/v1/students/{pid}/working-groups/{membership_id}` |
| POST | `/schueler/{pid}/austritt` | `/api/v1/students/{pid}/departure` |
| GET | `/schueler/{pid}/bezugspersonen` | `/api/v1/students/{pid}/guardians` |
| POST | `/schueler/{pid}/bezugspersonen` | `/api/v1/students/{pid}/guardians` |
| DELETE | `/schueler/{pid}/bezugspersonen/{beziehung_id}` | `/api/v1/students/{pid}/guardians/{relation_id}` |
| PATCH | `/schueler/{pid}/bezugspersonen/{beziehung_id}` | `/api/v1/students/{pid}/guardians/{relation_id}` |
| GET | `/schueler/{pid}/dokumente` | `/api/v1/students/{pid}/documents` |
| DELETE | `/schueler/{pid}/dokumente/{datei_id}` | `/api/v1/students/{pid}/documents/{file_id}` |
| GET | `/schueler/{pid}/dokumente/{datei_id}` | `/api/v1/students/{pid}/documents/{file_id}` |
| POST | `/schueler/{pid}/dokumente/{ordner_id}` | `/api/v1/students/{pid}/documents/{folder_id}` |
| POST | `/schueler/{pid}/eltern/deaktivieren` | `/api/v1/students/{pid}/parents/deactivate` |
| DELETE | `/schueler/{pid}/klasse` | `/api/v1/students/{pid}/class` |
| POST | `/schueler/{pid}/klasse` | `/api/v1/students/{pid}/class` |
| PUT | `/schueler/{pid}/klasse/beginn` | `/api/v1/students/{pid}/class/start` |
| GET | `/schueler/{pid}/klasse/optionen` | `/api/v1/students/{pid}/class/options` |
| GET | `/schueler/{pid}/schullaufbahn` | `/api/v1/students/{pid}/school-career` |
| GET | `/schueler/{pid}/zeugnisse` | `/api/v1/students/{pid}/report-cards` |
| GET | `/schueler/{pid}/zeugnisse/{zeugnis_id}/pdf` | `/api/v1/students/{pid}/report-cards/{report_card_id}/pdf` |
| GET | `/status` | `/api/v1/status` |
| GET | `/suche/personen` | `/api/v1/search/persons` |
| GET | `/tage` | `/api/v1/days` |

## Inventory360

| Methode | alt | neu |
|---|---|---|
| GET | `/abteilungen` | `/api/v1/departments` |
| GET | `/asset-typen` | `/api/v1/asset-types` |
| GET | `/basismodelle` | `/api/v1/base-models` |
| GET | `/benutzer` | `/api/v1/users` |
| GET | `/benutzer/nach-benutzername/{username}` | `/api/v1/users/by-username/{username}` |
| GET | `/benutzer/nach-email/{email}` | `/api/v1/users/by-email/{email}` |
| GET | `/benutzer/{id}` | `/api/v1/users/{id}` |
| GET | `/bestellungen` | `/api/v1/purchase-orders` |
| GET | `/druckerzubehoer` | `/api/v1/printer-supplies` |
| GET | `/eigene-felder` | `/api/v1/custom-fields` |
| GET | `/einstellungen` | `/api/v1/settings` |
| GET | `/gebaeude` | `/api/v1/buildings` |
| GET | `/hardware` | `/api/v1/hardware` |
| GET | `/hardware-kategorien` | `/api/v1/hardware-categories` |
| GET | `/hardware-typen` | `/api/v1/hardware-types` |
| GET | `/hardware/{inventorynumber}` | `/api/v1/hardware/{inventorynumber}` |
| PUT | `/hardware/{inventorynumber}` | `/api/v1/hardware/{inventorynumber}` |
| GET | `/hardware/{inventorynumber}/dateien` | `/api/v1/hardware/{inventorynumber}/files` |
| GET | `/hardware/{inventorynumber}/discovery` | `/api/v1/hardware/{inventorynumber}/discovery` |
| GET | `/inventuren` | `/api/v1/stocktakings` |
| GET | `/kostenstellen` | `/api/v1/cost-centers` |
| GET | `/leasing` | `/api/v1/leasing` |
| GET | `/lizenzen` | `/api/v1/licenses` |
| GET | `/lizenzen/{id}` | `/api/v1/licenses/{id}` |
| GET | `/mitarbeitende` | `/api/v1/employees` |
| GET | `/niederlassungen` | `/api/v1/branches` |
| GET | `/organisationen` | `/api/v1/organizations` |
| GET | `/raeume` | `/api/v1/rooms` |
| GET | `/sim-karten` | `/api/v1/sim-cards` |
| GET | `/software` | `/api/v1/software` |
| GET | `/software/{id}` | `/api/v1/software/{id}` |
| PUT | `/software/{id}` | `/api/v1/software/{id}` |
| GET | `/standorte` | `/api/v1/sites` |
| GET | `/status` | `/api/v1/status` |
| GET | `/stockwerke` | `/api/v1/floors` |
| GET | `/telefonvertraege` | `/api/v1/phone-contracts` |
| GET | `/verbrauchsmaterial` | `/api/v1/consumables` |
| POST | `/version` | `/api/v1/version` |
| GET | `/vertraege` | `/api/v1/contracts` |
| GET | `/wartungen` | `/api/v1/maintenances` |
| POST | `/zugang` | `/api/v1/access` |
| GET | `/zustand` | `/api/v1/state` |

## Jamf

| Methode | alt | neu |
|---|---|---|
| GET | `/computer` | `/api/v1/computers` |
| GET | `/computer/v4` | `/api/v1/computers/v4` |
| POST | `/mdm-befehle` | `/api/v1/mdm-commands` |
| GET | `/mobilgeraete` | `/api/v1/mobile-devices` |
| GET | `/mobilgeraete/{id}` | `/api/v1/mobile-devices/{id}` |
| PATCH | `/mobilgeraete/{id}` | `/api/v1/mobile-devices/{id}` |
| GET | `/status` | `/api/v1/status` |
| GET | `/version` | `/api/v1/version` |

## LMVZ

| Methode | alt | neu |
|---|---|---|
| POST | `/digital/benutzer/export` | `/api/v1/digital/users/export` |
| POST | `/digital/gruppen` | `/api/v1/digital/groups` |
| GET | `/digital/personen/{personId}/avatar-zuruecksetzen` | `/api/v1/digital/persons/{personId}/reset-avatar` |
| GET | `/digital/personen/{personId}/gruppen` | `/api/v1/digital/persons/{personId}/groups` |
| GET | `/digital/schule/{orgId}` | `/api/v1/digital/school/{orgId}` |
| POST | `/digital/schule/{orgId}/beitrittscodes` | `/api/v1/digital/school/{orgId}/join-codes` |
| GET | `/digital/schule/{orgId}/benutzer` | `/api/v1/digital/school/{orgId}/users` |
| POST | `/digital/schule/{orgId}/benutzer` | `/api/v1/digital/school/{orgId}/users` |
| PUT | `/digital/schule/{orgId}/gruppen` | `/api/v1/digital/school/{orgId}/groups` |
| POST | `/digital/schule/{orgId}/lizenzen/{view}` | `/api/v1/digital/school/{orgId}/licenses/{view}` |
| GET | `/digital/schule/{orgId}/personen/{personId}` | `/api/v1/digital/school/{orgId}/persons/{personId}` |
| GET | `/digital/schule/{orgId}/personen/{personId}/infos` | `/api/v1/digital/school/{orgId}/persons/{personId}/info` |
| POST | `/digital/schule/{orgId}/personen/{personId}/lizenzen` | `/api/v1/digital/school/{orgId}/persons/{personId}/licenses` |
| GET | `/digital/schule/{orgId}/qr-codes/{studentIds}` | `/api/v1/digital/school/{orgId}/qr-codes/{studentIds}` |
| GET | `/digital/schule/{orgId}/qr-codes/{studentIds}/datei` | `/api/v1/digital/school/{orgId}/qr-codes/{studentIds}/file` |
| GET | `/digital/schule/{orgId}/rollen/bearbeiten` | `/api/v1/digital/school/{orgId}/roles/edit` |
| GET | `/digital/schule/{orgId}/rollen/neu` | `/api/v1/digital/school/{orgId}/roles/new` |
| PATCH | `/digital/standard-organisation` | `/api/v1/digital/default-organization` |
| GET | `/shop` | `/api/v1/shop` |
| GET | `/shop/artikel/{reihe}/{artikel}` | `/api/v1/shop/articles/{series}/{article}` |
| GET | `/shop/warenkorb` | `/api/v1/shop/cart` |
| GET | `/status` | `/api/v1/status` |

## SL-Planer

| Methode | alt | neu |
|---|---|---|
| GET | `/dokumente/{dokument_id}` | `/api/v1/documents/{document_id}` |
| GET | `/dokumente/{dokument_id}/pdf` | `/api/v1/documents/{document_id}/pdf` |
| GET | `/einheiten` | `/api/v1/units` |
| GET | `/einheiten/{id}` | `/api/v1/units/{id}` |
| GET | `/mab` | `/api/v1/appraisals` |
| GET | `/mab/{mab_id}` | `/api/v1/appraisals/{appraisal_id}` |
| GET | `/mab/{mab_id}/pdf` | `/api/v1/appraisals/{appraisal_id}/pdf` |
| GET | `/pensen` | `/api/v1/workloads` |
| GET | `/pensen/{id}` | `/api/v1/workloads/{id}` |
| GET | `/personen` | `/api/v1/persons` |
| GET | `/personen/{id}` | `/api/v1/persons/{id}` |
| GET | `/personen/{person_id}/dokumente` | `/api/v1/persons/{person_id}/documents` |
| GET | `/personen/{person_id}/mab` | `/api/v1/persons/{person_id}/appraisals` |
| GET | `/planung/{bereich}` | `/api/v1/planning/{area}` |
| GET | `/planung/{bereich}/{id}` | `/api/v1/planning/{area}/{id}` |
| GET | `/ressourcentypen` | `/api/v1/resource-types` |
| GET | `/ressourcentypen/{id}` | `/api/v1/resource-types/{id}` |
| GET | `/status` | `/api/v1/status` |
