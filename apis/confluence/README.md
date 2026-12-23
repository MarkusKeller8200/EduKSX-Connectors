# Confluence-API

Bereiche, Seiten, Anhänge, Kommentare, Suche und Gruppen eines Wikis in Confluence Cloud (Atlassian), für das Intranet, weitere EduKSX-Module und den öffentlichen Dienst (`server/dienst`).

Quelle: öffentliche Beschreibung von Atlassian ([REST v2](https://developer.atlassian.com/cloud/confluence/rest/v2/), [REST v1](https://developer.atlassian.com/cloud/confluence/rest/v1/)). Anlass: Der Beschaffungskatalog im Intranet verweist auf Seiten des ICT-Wikis.

Version: siehe `api.json` und [Versionen](#versionen).

## Stand

- 28 Endpunkte als Durchreiche (`shared/fremd_api.py`), Antworten kommen unverändert zurück.
- **Nicht live geprüft:** Pfade und Parameter stammen aus der Beschreibung (abgerufen am 23.12.2026), ein Testkonto fehlt.
- Tests gegen ein nachgebautes Fremdsystem (`tests/test_api.py`, ohne Netzwerk).

## Einrichten

1. Im Atlassian-Konto ein API-Token **ohne Scopes** erstellen. Token mit Scopes brauchen eine andere Adresse und gehen hier nicht.
2. `.env.example` nach `.env` kopieren; `CONFLUENCE_API_KEY`, `CONFLUENCE_SEITE` (Teil vor `.atlassian.net`), `CONFLUENCE_BENUTZER` (E-Mail) und `CONFLUENCE_TOKEN` setzen.
3. `uvicorn confluence_api.app:app --port 8097 --no-access-log`, dann `GET /api/v1/status`.

## Endpunkte

Zugriff: 🔓 lesen · ✏️ schreibend (`CONFLUENCE_SCHREIBEN=1`, API-Key, `?probelauf=true`) · 🗑️ zusätzlich `CONFLUENCE_LOESCHEN=1` · 👤 liefert Personendaten.
Jeder Aufruf braucht `X-API-Key`, sobald `CONFLUENCE_API_KEY` gesetzt ist. Parameter heissen wie im Fremdsystem.

| Methode | Pfad | Zugriff | Zweck | Aufruf im Fremdsystem |
|---|---|---|---|---|
| GET | `/api/v1/status` | 🔓 | Version, eingerichtet ja/nein, Schalter, Aufrufzähler | – |
| GET | `/api/v1/users/current` | 🔓 👤 | Eigenes Konto | `GET /wiki/rest/api/user/current` |
| GET | `/api/v1/users/search` | 🔓 👤 | Personen suchen | `GET /wiki/rest/api/search/user` |
| GET | `/api/v1/user` | 🔓 👤 | Eine Person | `GET /wiki/rest/api/user` |
| GET | `/api/v1/user/groups` | 🔓 👤 | Gruppen einer Person | `GET /wiki/rest/api/user/memberof` |
| GET | `/api/v1/groups` | 🔓 | Gruppen | `GET /wiki/rest/api/group` |
| GET | `/api/v1/groups/{groupId}/members` | 🔓 👤 | Mitglieder einer Gruppe | `GET /wiki/rest/api/group/{groupId}/membersByGroupId` |
| GET | `/api/v1/spaces` | 🔓 | Bereiche | `GET /wiki/api/v2/spaces` |
| GET | `/api/v1/spaces/{id}` | 🔓 | Ein Bereich | `GET /wiki/api/v2/spaces/{id}` |
| GET | `/api/v1/spaces/{id}/pages` | 🔓 | Seiten eines Bereichs | `GET /wiki/api/v2/spaces/{id}/pages` |
| GET | `/api/v1/search` | 🔓 | Inhalte suchen (CQL) | `GET /wiki/rest/api/search` |
| GET | `/api/v1/pages` | 🔓 | Seiten | `GET /wiki/api/v2/pages` |
| GET | `/api/v1/pages/{id}` | 🔓 | Eine Seite mit Inhalt | `GET /wiki/api/v2/pages/{id}` |
| GET | `/api/v1/pages/{id}/children` | 🔓 | Unterseiten | `GET /wiki/api/v2/pages/{id}/direct-children` |
| GET | `/api/v1/pages/{id}/ancestors` | 🔓 | Übergeordnete Seiten | `GET /wiki/api/v2/pages/{id}/ancestors` |
| GET | `/api/v1/pages/{id}/labels` | 🔓 | Stichwörter einer Seite | `GET /wiki/api/v2/pages/{id}/labels` |
| GET | `/api/v1/pages/{id}/versions` | 🔓 | Versionen einer Seite | `GET /wiki/api/v2/pages/{id}/versions` |
| POST | `/api/v1/pages` | ✏️ | Seite anlegen | `POST /wiki/api/v2/pages` |
| PUT | `/api/v1/pages/{id}` | ✏️ | Seite ändern | `PUT /wiki/api/v2/pages/{id}` |
| DELETE | `/api/v1/pages/{id}` | 🗑️ | Seite in den Papierkorb legen | `DELETE /wiki/api/v2/pages/{id}` |
| GET | `/api/v1/pages/{id}/comments` | 🔓 👤 | Kommentare einer Seite | `GET /wiki/api/v2/pages/{id}/footer-comments` |
| POST | `/api/v1/comments` | ✏️ | Kommentar schreiben | `POST /wiki/api/v2/footer-comments` |
| GET | `/api/v1/attachments` | 🔓 | Anhänge | `GET /wiki/api/v2/attachments` |
| GET | `/api/v1/attachments/{id}` | 🔓 | Ein Anhang (Angaben) | `GET /wiki/api/v2/attachments/{id}` |
| GET | `/api/v1/pages/{id}/attachments` | 🔓 | Anhänge einer Seite | `GET /wiki/api/v2/pages/{id}/attachments` |
| GET | `/api/v1/pages/{id}/attachments/{attachmentId}/content` | 🔓 | Anhang herunterladen | `GET /wiki/rest/api/content/{id}/child/attachment/{attachmentId}/download` |
| POST | `/api/v1/pages/{id}/attachments` | ✏️ | Anhang hochladen | `POST /wiki/rest/api/content/{id}/child/attachment` |
| PUT | `/api/v1/pages/{id}/attachments` | ✏️ | Anhang hochladen oder ersetzen (neue Version) | `PUT /wiki/rest/api/content/{id}/child/attachment` |
| DELETE | `/api/v1/attachments/{id}` | 🗑️ | Anhang in den Papierkorb legen | `DELETE /wiki/api/v2/attachments/{id}` |

Löschen legt in den Papierkorb; endgültiges Löschen gibt es hier nicht. Beim Herunterladen leitet Atlassian auf einen
Medienserver um; die API folgt nur Adressen von Atlassian und schickt die Anmeldung nicht an einen anderen Server mit.

### Offizielle API unter Originalpfaden

Alle 390 Aufrufe der offiziellen Beschreibung stehen in `confluence_api/schnittstelle.tsv` und sind mit Pfad, Parametern und
Inhalt wie in der Herstellerdoku erreichbar. Was dort nicht steht, wird nicht weitergereicht (404).

| Methode | Pfad | Zweck |
|---|---|---|
| GET | `/api/v1/original?suche=…` | Verzeichnis mit Titel, nötigen Rechten und Parametern (`methode`, `recht`, `ab`, `anzahl`) |
| wie Original | `/api/v1/original/<Originalpfad>` | Aufruf; schreibend mit `?probelauf=true` nur prüfen |

## Datenschutz

Namen, E-Mail-Adressen und Gruppen der Personen mit Zugang; Seiten und Anhänge können beliebige Daten enthalten. Die API speichert nichts und protokolliert keine Titel, Suchbegriffe oder Kennungen.

## Versionen

| Version | Datum | Änderung |
|---|---|---|
| 0.1.0 | 23.12.2026 | Erste Version (#325) |
| 0.2.0 | 23.12.2026 | Alle 390 offiziellen Aufrufe unter ihrem Originalpfad (`/api/v1/original/…`), mit Verzeichnis und Rechten je Aufruf (#330) |
