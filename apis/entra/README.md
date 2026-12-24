# Entra-API

Personen und Gruppen aus **Microsoft Entra ID** (Microsoft Graph v1.0) für das Intranet und weitere
EduKSX-Module. Übernommen aus dem Intranet-Plugin «Microsoft 365 / Entra ID» 1.0 (sek-intranet, `plugins/Entra`).

Zielbild «schärfere Trennung» (11.12.2026): Zugriffe auf Fremdsysteme laufen über den Connector-Server, die
Laravel-Apps sprechen nur die Connector-API. Das Intranet-Plugin bleibt unverändert in Betrieb; eine Umstellung des
Intranets auf diese API braucht ein separates Ja. Issue #225, Meilenstein «Entra-API 0.1.0».

Version und Stand: siehe `api.json` und [Versionen](#versionen).

## Stand

- 8 Endpunkte aus dem Intranet-Plugin, dazu Benutzer:in anlegen und ändern, mit deutschen Pfaden, als Durchreiche (`shared/fremd_api.py`).
- Tests nur gegen ein nachgebautes Fremdsystem (`tests/test_api.py`, ohne Netzwerk). **Über den Connector nicht
  live geprüft.**
- Die Zahlen der Kachel liefert `GET /api/v1/overview/tenant`.
- «Termine eines Kalenders» (im Plugin nur geplant) braucht zusätzlich Calendars.Read. Die Berechtigung öffnet alle Postfächer;
  in Exchange Online auf die Schulkalender einschränken.
- Mitglied hinzufügen prüft, dass `@odata.id` auf ein Verzeichnisobjekt dieses Graph zeigt.

## Einrichten

1. App-Registrierung im Entra-Tenant mit Anwendungsberechtigungen (Administratorzustimmung): Organization.Read.All,
   User.Read.All, GroupMember.Read.All; zum Hinzufügen GroupMember.ReadWrite.All.
2. `.env.example` nach `.env` kopieren, `ENTRA_TENANT_ID`, `ENTRA_CLIENT_ID`, `ENTRA_CLIENT_SECRET`, `ENTRA_API_KEY`
   setzen (auf dem Connector-Server in `connectors.env`).
3. `uvicorn entra_api.app:app --port 8085 --no-access-log`, dann `GET /api/v1/status` → `konfiguriert: true`.

## Endpunkte

Zugriff: 🔓 lesen · ✏️ schreibend (`ENTRA_SCHREIBEN=1`, API-Key, `?probelauf=true`) · 🗑️ zusätzlich
`ENTRA_LOESCHEN=1` · ⏳ geplant · 👤 liefert Personendaten. Jeder Aufruf braucht `X-API-Key`, sobald `ENTRA_API_KEY`
gesetzt ist. Parameter heissen wie im Fremdsystem; Antworten kommen unverändert zurück.

| Methode | Pfad | Zugriff | Zweck | Aufruf im Fremdsystem |
|---|---|---|---|---|
| GET | `/api/v1/status` | 🔓 | Version, eingerichtet ja/nein, Schalter, Aufrufzähler (ohne Geheimnisse) | – |
| GET | `/api/v1/organization` | 🔓 | Organisation (Tenant) | `GET /organization` |
| GET | `/api/v1/users` | 🔓 | Benutzer | `GET /users` |
| POST | `/api/v1/users` | ✏️ | Benutzer:in anlegen (Startpasswort, Wechsel bei der ersten Anmeldung) | `POST /users` |
| PATCH | `/api/v1/users/{id}` | ✏️ | Benutzer:in ändern oder sperren | `PATCH /users/{id}` |
| GET | `/api/v1/users/{id}` | 🔓 | Ein Benutzer | `GET /users/{id}` |
| GET | `/api/v1/users/{id}/groups` | 🔓 | Gruppen eines Benutzers | `GET /users/{id}/memberOf` |
| GET | `/api/v1/users/{id}/events` | 🔓 | Termine eines Kalenders (ohne Text und Teilnehmende) | `GET /users/{id}/calendar/events` |
| GET | `/api/v1/groups` | 🔓 | Gruppen | `GET /groups` |
| GET | `/api/v1/groups/{id}/members` | 🔓 | Mitglieder einer Gruppe | `GET /groups/{id}/members` |
| POST | `/api/v1/groups/{id}/members` | ✏️ | Mitglied hinzufügen | `POST /groups/{id}/members/$ref` |

### Offizielle API unter Originalpfaden

Alle 18'275 Aufrufe der offiziellen Beschreibung stehen in `entra_api/schnittstelle.tsv` und sind mit Pfad, Parametern und
Inhalt wie in der Herstellerdoku erreichbar. Was dort nicht steht, wird nicht weitergereicht (404).

| Methode | Pfad | Zweck |
|---|---|---|
| GET | `/api/v1/original?suche=…` | Verzeichnis mit Titel, nötigen Rechten und Parametern (`methode`, `recht`, `ab`, `anzahl`) |
| wie Original | `/api/v1/original/<Originalpfad>` | Aufruf; schreibend mit `?probelauf=true` nur prüfen |

### Zusammengesetzte Abläufe (aus dem Intranet-Plugin)

| Methode | Pfad | Zugriff | Zweck |
|---|---|---|---|
| GET | `/api/v1/overview/persons` | 🔓 | Personenliste über alle Seiten (ganzer Mandant oder eine Gruppe) |
| GET | `/api/v1/overview/persons/{person}` | 🔓 | Eine Person mit ihren Gruppen |
| GET | `/api/v1/overview/tenant` | 🔓 | Mandant mit Anzahl Benutzer und Gruppen |
| POST | `/api/v1/overview/groups/{id}/members` | ✏️ | Person per E-Mail in eine Gruppe aufnehmen |

## Besonderheiten

- Token per Client Credentials an `login.microsoftonline.com/{tenant}/oauth2/v2.0/token`, Scope
  `https://graph.microsoft.com/.default`, nur im Speicher; nach 401 einmal neu.
- OData-Parameter (`$select`, `$top`, `$filter`) werden unverändert weitergegeben.
- Fehler des Fremdsystems: 400/422 mit Meldung, 401/403 → 401/403, 404 → 404, 429 → 429, 5xx → 502; fehlende
  Zugangsdaten → 501. Protokoll nur mit Methode, Pfad-Muster und Statuscode.

## Versionen

| Version | Datum | Änderung |
|---|---|---|
| 0.1.0 | 11.12.2026 | Erste Version: Endpunkte aus dem Intranet-Plugin übernommen (#225) |
| 0.2.0 | 17.12.2026 | **Bruch (Vertrag 2.0, #250):** alle 8 Endpunkte heissen englisch und liegen unter `/api/v1/…` (Zuordnung alt → neu: `docs/PFADE-ZUORDNUNG-2026-12.md`); alte Pfade liefern 404; Feldnamen unverändert; Endpunkt-IDs aus dem Pfad ändern sich mit |
| 0.3.0 | 23.12.2026 | Neu: Benutzer:in anlegen (`POST /api/v1/users`) und ändern (`PATCH /api/v1/users/{id}`), Termine eines Kalenders (`GET /api/v1/users/{id}/events`); Folgeseiten mit `$skiptoken` (#323) |
| 0.4.0 | 23.12.2026 | Alle 18'275 offiziellen Aufrufe unter ihrem Originalpfad (`/api/v1/original/…`), mit Verzeichnis und Rechten je Aufruf (#330). Personenliste über alle Seiten, Person mit Gruppen, per E-Mail in eine Gruppe aufnehmen, Überblick |
| 0.4.1 | 24.12.2026 | Im öffentlichen Service auch Anmeldung mit dem Microsoft-Konto einer Person; Endpunkte unverändert (#326) |
