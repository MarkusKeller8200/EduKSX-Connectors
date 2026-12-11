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
- Nicht übernommen (Intranet-Logik, schreibt in die Intranet-Datenbank): Aktionen «Personen zuordnen», «Abgleich»,
  «Mitarbeitende anlegen aus dem Intranet», «Monatsblatt», «Monat abschliessen», «Änderungen», «Zuordnung
  Buchungsarten», «Vergleich», «Import» sowie der Demo-Modus. Sie bauen im Intranet auf diesen Endpunkten auf und
  können später auf die Connector-API umgestellt werden (separates Ja).

## Einrichten

1. In ClickTime unter Einstellungen › OpenAPI Clients einen Client nur mit den nötigen Scopes anlegen:
   EMPLOYEES_READ, DEPARTMENTS_READ, ENTRIES_READ, CUMULATIVES_READ, BALANCES_READ, PUBLIC_HOLIDAY_CALENDARS_READ,
   APPROVALS_READ; zum Schreiben die passenden `…_WRITE`.
2. `.env.example` nach `.env` kopieren und `CLICKTIME_KUNDE`, `CLICKTIME_CLIENT_ID`, `CLICKTIME_CLIENT_SECRET`,
   `CLICKTIME_API_KEY` setzen (auf dem Connector-Server in `connectors.env`).
3. `uvicorn clicktime_api.app:app --port 8084`, dann `GET /status` → `konfiguriert: true`.

## Endpunkte

Zugriff: 🔓 lesen · ✏️ schreibend (`CLICKTIME_SCHREIBEN=1`, API-Key, `?probelauf=true`) · 🗑️ zusätzlich
`CLICKTIME_LOESCHEN=1` · ⏳ geplant · 👤 liefert Personendaten. Jeder Aufruf braucht `X-API-Key`, sobald
`CLICKTIME_API_KEY` gesetzt ist.

| Methode | Pfad | Zugriff | Zweck | Aufruf im Fremdsystem |
|---|---|---|---|---|
| GET | `/status` | 🔓 | Version, eingerichtet ja/nein, Schalter, Aufrufzähler (ohne Geheimnisse) | – |
| GET | `/abteilungen` | 🔓 | Abteilungen | `GET /departments` |
| GET | `/abteilungen/{department}/vorgesetzte` | 🔓 👤 | Vorgesetzte einer Abteilung | `GET /departments/{department}/managers` |
| GET | `/feiertagskalender` | 🔓 | Feiertagskalender | `GET /public-holiday-calendars` |
| GET | `/mitarbeitende` | 🔓 👤 | Mitarbeitende | `GET /employees` |
| GET | `/mitarbeitende/{employee_no}` | 🔓 👤 | Mitarbeitende Person | `GET /employees/{employee_no}` |
| GET | `/mitarbeitende/{employee_no}/anstellungen` | 🔓 👤 | Anstellungen einer Person | `GET /employees/{employee_no}/employments` |
| GET | `/mitarbeitende/{employee_no}/berechtigungsgruppen` | 🔓 👤 | Berechtigungsgruppen einer Person | `GET /employees/{employee_no}/permission-groups` |
| GET | `/mitarbeitende/{employee_no}/rollen` | 🔓 👤 | Rollen einer Person | `GET /employees/{employee_no}/roles` |
| GET | `/buchungen` | 🔓 👤 | Buchungen (Zeiteinträge) | `GET /entries` |
| GET | `/genehmigungen` | 🔓 👤 | Genehmigungen der Buchungen | `GET /approvals` |
| GET | `/kumulative` | 🔓 👤 | Kumulative (Summen je Buchungsart) | `GET /cumulatives` |
| GET | `/salden` | 🔓 👤 | Salden an einem Stichtag | `GET /balances` |
| GET | `/spesen` | 🔓 👤 | Spesen | `GET /expenses` |
| GET | `/projekte` | 🔓 | Projekte/Objekte (entities) | `GET /entities` |
| GET | `/projekte/{entity}` | 🔓 | Projekt/Objekt | `GET /entities/{entity}` |
| GET | `/projekte/{entity}/taetigkeiten` | 🔓 | Tätigkeiten eines Projekts | `GET /entities/{entity}/activities` |
| GET | `/projekte/{entity}/kategorien` | 🔓 | Kategorien eines Projekts | `GET /entities/{entity}/categories` |
| GET | `/kunden` | 🔓 | Kunden (clients) | `GET /clients` |
| GET | `/adressen` | 🔓 👤 | Adressen | `GET /addresses` |
| GET | `/adressen/{address}` | 🔓 👤 | Adresse | `GET /addresses/{address}` |
| GET | `/auftraege` | 🔓 👤 | Aufträge | `GET /orders` |
| GET | `/auftraege/{order}` | 🔓 👤 | Auftrag | `GET /orders/{order}` |
| GET | `/auftraege/{order}/terminserien` | 🔓 👤 | Terminserien eines Auftrags | `GET /orders/{order}/order-date-groups` |
| GET | `/auftraege/{order}/terminserien/{group}` | 🔓 👤 | Terminserie | `GET /orders/{order}/order-date-groups/{group}` |
| GET | `/auftraege/{order}/termine` | 🔓 👤 | Termine eines Auftrags | `GET /orders/{order}/order-dates` |
| GET | `/auftraege/{order}/termine/{date}` | 🔓 👤 | Termin | `GET /orders/{order}/order-dates/{date}` |
| POST | `/mitarbeitende` | ✏️ 👤 | Mitarbeitende anlegen | `POST /employees` |
| PUT | `/mitarbeitende` | ✏️ 👤 | Mitarbeitende ändern (Liste) | `PUT /employees` |
| PUT | `/mitarbeitende/{employee_no}` | ✏️ 👤 | Mitarbeitende Person ändern | `PUT /employees/{employee_no}` |
| PUT | `/mitarbeitende/{employee_no}/anstellungen` | ✏️ 👤 | Anstellungen zuweisen (Arbeitsplan) | `PUT /employees/{employee_no}/employments` |
| PUT | `/mitarbeitende/{employee_no}/berechtigungsgruppen` | ✏️ 👤 | Berechtigungsgruppen zuweisen | `PUT /employees/{employee_no}/permission-groups` |
| PUT | `/mitarbeitende/{employee_no}/rollen` | ✏️ 👤 | Rollen zuweisen | `PUT /employees/{employee_no}/roles` |
| POST | `/buchungen` | ✏️ 👤 | Buchungen erfassen | `POST /entries` |
| PUT | `/buchungen` | ✏️ 👤 | Buchungen ändern | `PUT /entries` |
| DELETE | `/buchungen/{entry}` | ✏️🗑️ 👤 | Buchung löschen | `DELETE /entries/{entry}` |
| PUT | `/projekte` | ✏️ | Projekte anlegen/ändern | `PUT /entities` |
| PUT | `/projekte/{entity}/taetigkeiten` | ✏️ | Tätigkeiten eines Projekts setzen | `PUT /entities/{entity}/activities` |
| PUT | `/projekte/{entity}/kategorien` | ✏️ | Kategorien eines Projekts setzen | `PUT /entities/{entity}/categories` |
| POST | `/kunden` | ✏️ | Kunden anlegen | `POST /clients` |
| PUT | `/kunden` | ✏️ | Kunden ändern | `PUT /clients` |
| DELETE | `/kunden/{client}` | ✏️🗑️ | Kunde löschen | `DELETE /clients/{client}` |
| PUT | `/adressen` | ✏️ 👤 | Adressen anlegen/ändern | `PUT /addresses` |
| POST | `/auftraege` | ✏️ 👤 | Aufträge anlegen | `POST /orders` |
| PUT | `/auftraege` | ✏️ 👤 | Aufträge ändern | `PUT /orders` |
| DELETE | `/auftraege/{order}` | ✏️🗑️ 👤 | Auftrag löschen | `DELETE /orders/{order}` |
| POST | `/auftraege/{order}/terminserien` | ✏️ 👤 | Terminserien anlegen | `POST /orders/{order}/order-date-groups` |
| DELETE | `/auftraege/{order}/terminserien/{group}` | ✏️🗑️ 👤 | Terminserie löschen | `DELETE /orders/{order}/order-date-groups/{group}` |
| POST | `/auftraege/{order}/termine` | ✏️ 👤 | Termine anlegen | `POST /orders/{order}/order-dates` |
| PATCH | `/auftraege/{order}/termine/{date}` | ✏️ 👤 | Termin ändern | `PATCH /orders/{order}/order-dates/{date}` |
| PATCH | `/auftraege/{order}/termine/{date}/mitarbeitende` | ✏️ 👤 | Mitarbeitende eines Termins | `PATCH /orders/{order}/order-dates/{date}/employees` |
| PATCH | `/auftraege/{order}/termine/{date}/ressourcen` | ✏️ 👤 | Ressourcen eines Termins | `PATCH /orders/{order}/order-dates/{date}/resources` |
| DELETE | `/auftraege/{order}/termine/{date}` | ✏️🗑️ 👤 | Termin löschen | `DELETE /orders/{order}/order-dates/{date}` |

Filter wie bei ClickTime: `?filters=feld::OP::wert` (OP: EQ, IN, LIKE, GE, LE), mehrfach oder mit «|» getrennt,
z. B. `/buchungen?filters=date::GE::2026-11-01|date::LE::2026-11-30`.

## Besonderheiten von ClickTime

- Basis `https://login2.clicktime.ch/api/v3/customers/{kunde}`, Token per Client Credentials am Keycloak
  (`realms/openapi`), gültig 1 Stunde; die API hält es im Speicher und holt nach einem 401 einmal ein neues.
- Fehler von ClickTime: 400/422 mit Meldung, 404 → 404, 429 → 429, 5xx → 502; fehlende Zugangsdaten → 501.
- Antworten werden unverändert weitergegeben (Feldnamen von ClickTime).

## Versionen

| Version | Datum | Änderung |
|---|---|---|
| 0.1.0 | 11.12.2026 | Erste Version: alle 52 Endpunkte aus dem Intranet-Plugin 0.16 übernommen (#224) |
