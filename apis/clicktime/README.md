# ClickTime-API

Zeiterfassung **ClickTime** (Schweiz, API V3) für das Intranet und weitere EduKSX-Module. Übernommen aus dem
Intranet-Plugin «ClickTime» 0.16 (sek-intranet, `plugins/Clicktime`, produktiv seit 30.11.2026) – Zielbild
«schärfere Trennung» (11.12.2026): Zugriffe auf Fremdsysteme laufen über den Connector-Server, die Laravel-Apps
sprechen nur die Connector-API. Issue #224, Meilenstein «ClickTime-API 0.1.0».

Version und Stand: siehe `api.json` und [Versionen](#versionen).

## Stand

- Alle 52 Endpunkte des Intranet-Plugins, mit deutschen Pfaden, als Durchreiche (`shared/fremd_api.py`).
- Tests nur gegen ein nachgebautes ClickTime (`tests/test_api.py`, ohne Netzwerk). **Über den Connector nicht live
  geprüft**; das Intranet-Plugin selbst ist live geprüft und bleibt unverändert in Betrieb.
- Die Auswertungen und Abläufe des Plugins (Monatsblatt, Salden, Sollzeit, Abschluss vergleichen, Stempeln) gibt es seit
  0.3.0 auch hier. Im Intranet bleibt, was in dessen Datenbank schreibt: Personen und Buchungsarten zuordnen, Stand des
  Abschlusses aufbewahren, in die Zeiterfassung übernehmen (`docs/VERGLEICH-INTRANET.md`).

## Einrichten

1. In ClickTime unter Einstellungen › OpenAPI Clients einen Client nur mit den nötigen Scopes anlegen:
   EMPLOYEES_READ, DEPARTMENTS_READ, ENTRIES_READ, CUMULATIVES_READ, BALANCES_READ, PUBLIC_HOLIDAY_CALENDARS_READ,
   APPROVALS_READ; zum Schreiben die passenden `…_WRITE`.
2. `.env.example` nach `.env` kopieren und `CLICKTIME_KUNDE`, `CLICKTIME_CLIENT_ID`, `CLICKTIME_CLIENT_SECRET`,
   `CLICKTIME_API_KEY` setzen (auf dem Connector-Server in `connectors.env`).
3. `uvicorn clicktime_api.app:app --port 8084 --no-access-log`, dann `GET /api/v1/status` → `konfiguriert: true`.

## Endpunkte

Zugriff: 🔓 lesen · ✏️ schreibend (`CLICKTIME_SCHREIBEN=1`, API-Key, `?probelauf=true`) · 🗑️ zusätzlich
`CLICKTIME_LOESCHEN=1` · ⏳ geplant · 👤 liefert Personendaten. Jeder Aufruf braucht `X-API-Key`, sobald
`CLICKTIME_API_KEY` gesetzt ist.

| Methode | Pfad | Zugriff | Zweck | Aufruf im Fremdsystem |
|---|---|---|---|---|
| GET | `/api/v1/status` | 🔓 | Version, eingerichtet ja/nein, Schalter, Aufrufzähler (ohne Geheimnisse) | – |
| GET | `/api/v1/departments` | 🔓 | Abteilungen | `GET /departments` |
| GET | `/api/v1/departments/{department}/supervisors` | 🔓 👤 | Vorgesetzte einer Abteilung | `GET /departments/{department}/managers` |
| GET | `/api/v1/holiday-calendar` | 🔓 | Feiertagskalender | `GET /public-holiday-calendars` |
| GET | `/api/v1/employees` | 🔓 👤 | Mitarbeitende | `GET /employees` |
| GET | `/api/v1/employees/{employee_no}` | 🔓 👤 | Mitarbeitende Person | `GET /employees/{employee_no}` |
| GET | `/api/v1/employees/{employee_no}/employments` | 🔓 👤 | Anstellungen einer Person | `GET /employees/{employee_no}/employments` |
| GET | `/api/v1/employees/{employee_no}/permission-groups` | 🔓 👤 | Berechtigungsgruppen einer Person | `GET /employees/{employee_no}/permission-groups` |
| GET | `/api/v1/employees/{employee_no}/roles` | 🔓 👤 | Rollen einer Person | `GET /employees/{employee_no}/roles` |
| GET | `/api/v1/bookings` | 🔓 👤 | Buchungen (Zeiteinträge) | `GET /entries` |
| GET | `/api/v1/approvals` | 🔓 👤 | Genehmigungen der Buchungen | `GET /approvals` |
| GET | `/api/v1/cumulatives` | 🔓 👤 | Kumulative (Summen je Buchungsart) | `GET /cumulatives` |
| GET | `/api/v1/balances` | 🔓 👤 | Salden an einem Stichtag | `GET /balances` |
| GET | `/api/v1/expenses` | 🔓 👤 | Spesen | `GET /expenses` |
| GET | `/api/v1/projects` | 🔓 | Projekte/Objekte (entities) | `GET /entities` |
| GET | `/api/v1/projects/{entity}` | 🔓 | Projekt/Objekt | `GET /entities/{entity}` |
| GET | `/api/v1/projects/{entity}/activities` | 🔓 | Tätigkeiten eines Projekts | `GET /entities/{entity}/activities` |
| GET | `/api/v1/projects/{entity}/categories` | 🔓 | Kategorien eines Projekts | `GET /entities/{entity}/categories` |
| GET | `/api/v1/customers` | 🔓 | Kunden (clients) | `GET /clients` |
| GET | `/api/v1/addresses` | 🔓 👤 | Adressen | `GET /addresses` |
| GET | `/api/v1/addresses/{address}` | 🔓 👤 | Adresse | `GET /addresses/{address}` |
| GET | `/api/v1/orders` | 🔓 👤 | Aufträge | `GET /orders` |
| GET | `/api/v1/orders/{order}` | 🔓 👤 | Auftrag | `GET /orders/{order}` |
| GET | `/api/v1/orders/{order}/appointment-series` | 🔓 👤 | Terminserien eines Auftrags | `GET /orders/{order}/order-date-groups` |
| GET | `/api/v1/orders/{order}/appointment-series/{group}` | 🔓 👤 | Terminserie | `GET /orders/{order}/order-date-groups/{group}` |
| GET | `/api/v1/orders/{order}/appointments` | 🔓 👤 | Termine eines Auftrags | `GET /orders/{order}/order-dates` |
| GET | `/api/v1/orders/{order}/appointments/{date}` | 🔓 👤 | Termin | `GET /orders/{order}/order-dates/{date}` |
| POST | `/api/v1/employees` | ✏️ 👤 | Mitarbeitende anlegen | `POST /employees` |
| PUT | `/api/v1/employees` | ✏️ 👤 | Mitarbeitende ändern (Liste) | `PUT /employees` |
| PUT | `/api/v1/employees/{employee_no}` | ✏️ 👤 | Mitarbeitende Person ändern | `PUT /employees/{employee_no}` |
| PUT | `/api/v1/employees/{employee_no}/employments` | ✏️ 👤 | Anstellungen zuweisen (Arbeitsplan) | `PUT /employees/{employee_no}/employments` |
| PUT | `/api/v1/employees/{employee_no}/permission-groups` | ✏️ 👤 | Berechtigungsgruppen zuweisen | `PUT /employees/{employee_no}/permission-groups` |
| PUT | `/api/v1/employees/{employee_no}/roles` | ✏️ 👤 | Rollen zuweisen | `PUT /employees/{employee_no}/roles` |
| POST | `/api/v1/bookings` | ✏️ 👤 | Buchungen erfassen | `POST /entries` |
| PUT | `/api/v1/bookings` | ✏️ 👤 | Buchungen ändern | `PUT /entries` |
| DELETE | `/api/v1/bookings/{entry}` | ✏️🗑️ 👤 | Buchung löschen | `DELETE /entries/{entry}` |
| PUT | `/api/v1/projects` | ✏️ | Projekte anlegen/ändern | `PUT /entities` |
| PUT | `/api/v1/projects/{entity}/activities` | ✏️ | Tätigkeiten eines Projekts setzen | `PUT /entities/{entity}/activities` |
| PUT | `/api/v1/projects/{entity}/categories` | ✏️ | Kategorien eines Projekts setzen | `PUT /entities/{entity}/categories` |
| POST | `/api/v1/customers` | ✏️ | Kunden anlegen | `POST /clients` |
| PUT | `/api/v1/customers` | ✏️ | Kunden ändern | `PUT /clients` |
| DELETE | `/api/v1/customers/{client}` | ✏️🗑️ | Kunde löschen | `DELETE /clients/{client}` |
| PUT | `/api/v1/addresses` | ✏️ 👤 | Adressen anlegen/ändern | `PUT /addresses` |
| POST | `/api/v1/orders` | ✏️ 👤 | Aufträge anlegen | `POST /orders` |
| PUT | `/api/v1/orders` | ✏️ 👤 | Aufträge ändern | `PUT /orders` |
| DELETE | `/api/v1/orders/{order}` | ✏️🗑️ 👤 | Auftrag löschen | `DELETE /orders/{order}` |
| POST | `/api/v1/orders/{order}/appointment-series` | ✏️ 👤 | Terminserien anlegen | `POST /orders/{order}/order-date-groups` |
| DELETE | `/api/v1/orders/{order}/appointment-series/{group}` | ✏️🗑️ 👤 | Terminserie löschen | `DELETE /orders/{order}/order-date-groups/{group}` |
| POST | `/api/v1/orders/{order}/appointments` | ✏️ 👤 | Termine anlegen | `POST /orders/{order}/order-dates` |
| PATCH | `/api/v1/orders/{order}/appointments/{date}` | ✏️ 👤 | Termin ändern | `PATCH /orders/{order}/order-dates/{date}` |
| PATCH | `/api/v1/orders/{order}/appointments/{date}/employees` | ✏️ 👤 | Mitarbeitende eines Termins | `PATCH /orders/{order}/order-dates/{date}/employees` |
| PATCH | `/api/v1/orders/{order}/appointments/{date}/resources` | ✏️ 👤 | Ressourcen eines Termins | `PATCH /orders/{order}/order-dates/{date}/resources` |
| DELETE | `/api/v1/orders/{order}/appointments/{date}` | ✏️🗑️ 👤 | Termin löschen | `DELETE /orders/{order}/order-dates/{date}` |

Filter wie bei ClickTime: `?filters=feld::OP::wert` (OP: EQ, IN, LIKE, GE, LE), mehrfach oder mit «|» getrennt,
z. B. `/api/v1/bookings?filters=date::GE::2026-11-01|date::LE::2026-11-30`.

### Zusammengesetzte Abläufe (aus dem Intranet-Plugin)

| Methode | Pfad | Zugriff | Zweck |
|---|---|---|---|
| GET | `/api/v1/overview/employees` | 🔓 | Mitarbeitende mit Abteilung und Vorgesetzten |
| GET | `/api/v1/overview/employees/{person}` | 🔓 | Eine Person mit Abteilung, Vorgesetzten, Anstellungen, Rollen und Berechtigungen |
| GET | `/api/v1/overview/balances` | 🔓 | Salden an einem Stichtag |
| GET | `/api/v1/overview/targets` | 🔓 | Sollzeit pro Tag eines Monats |
| GET | `/api/v1/overview/months/{month}` | 🔓 | Monatsblatt: Buchungen, Genehmigungen, Summen, Salden, Feiertage und Tage ohne Buchung |
| GET | `/api/v1/overview/months/{month}/sheet` | 🔓 | Monatsblatt einer Person als PDF |
| GET | `/api/v1/overview/months/{month}/snapshot` | 🔓 | Stand eines Monats festhalten (ohne Notizen), zum späteren Vergleich selbst aufbewahren |
| POST | `/api/v1/overview/months/{month}/changes` | 🔓 | Änderungen seit einem festgehaltenen Stand (neu, geändert, gelöscht) |
| GET | `/api/v1/overview/booking-types` | 🔓 | Verwendete Buchungsarten der letzten zwölf Monate mit Kategorie |
| POST | `/api/v1/employees/single` | ✏️ | Eine Person anlegen, wenn es sie noch nicht gibt |
| GET | `/api/v1/stamping/{employee_no}` | 🔓 | Ist die Person eingestempelt? |
| POST | `/api/v1/stamping/{employee_no}/in` | ✏️ | Einstempeln |
| POST | `/api/v1/stamping/{employee_no}/out` | ✏️ | Ausstempeln |
| PUT | `/api/v1/stamping/{employee_no}/bookings/{number}` | ✏️ | Eine Buchung korrigieren |

## Besonderheiten von ClickTime

- Basis `https://login2.clicktime.ch/api/v3/customers/{kunde}`, Token per Client Credentials am Keycloak
  (`realms/openapi`), gültig 1 Stunde; die API hält es im Speicher und holt nach einem 401 einmal ein neues.
- Fehler von ClickTime: 400/422 mit Meldung, 404 → 404, 429 → 429, 5xx → 502; fehlende Zugangsdaten → 501.
- Antworten werden unverändert weitergegeben (Feldnamen von ClickTime).

## Versionen

| Version | Datum | Änderung |
|---|---|---|
| 0.1.0 | 11.12.2026 | Erste Version: alle 52 Endpunkte aus dem Intranet-Plugin 0.16 übernommen (#224) |
| 0.2.0 | 17.12.2026 | **Bruch (Vertrag 2.0, #250):** alle 53 Endpunkte heissen englisch und liegen unter `/api/v1/…` (Zuordnung alt → neu: `docs/PFADE-ZUORDNUNG-2026-12.md`); alte Pfade liefern 404; Feldnamen unverändert; Endpunkt-IDs aus dem Pfad ändern sich mit |
| 0.3.0 | 23.12.2026 | Auswertungen (Monatsblatt auch als PDF, Sollzeit, Salden, Änderungen seit einem Stand, Buchungsarten), Stempeln, Person ohne Dublette anlegen (#330) |
