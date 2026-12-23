# Schulferien-API

Schulferien und Feiertage je Kanton und Bezirk, für das Intranet, weitere EduKSX-Module und den öffentlichen Dienst (`server/dienst`).

Quelle: OpenHolidays API (https://www.openholidaysapi.org, offenes Gemeinschaftsprojekt, ohne Anmeldung).

Version: siehe `api.json` und [Versionen](#versionen).

## Stand

- 7 Endpunkte als Durchreiche (`shared/fremd_api.py`), Antworten kommen unverändert zurück.
- Die Aufrufe am 23.12.2026 direkt am Fremdsystem geprüft (nur lesend).
- Tests gegen ein nachgebautes Fremdsystem (`tests/test_api.py`, ohne Netzwerk).

## Einrichten

1. `.env.example` nach `.env` kopieren und `SCHULFERIEN_API_KEY` setzen.
2. `uvicorn schulferien_api.app:app --port 8094 --no-access-log`, dann `GET /api/v1/status`.

## Endpunkte

Zugriff: 🔓 lesen · ✏️ schreibend (`SCHULFERIEN_SCHREIBEN=1`, API-Key, `?probelauf=true`) · ⏳ geplant · 👤 liefert Personendaten.
Jeder Aufruf braucht `X-API-Key`, sobald `SCHULFERIEN_API_KEY` gesetzt ist. Parameter heissen wie im Fremdsystem.

| Methode | Pfad | Zugriff | Zweck | Aufruf im Fremdsystem |
|---|---|---|---|---|
| GET | `/api/v1/status` | 🔓 | Version, eingerichtet ja/nein, Schalter, Aufrufzähler | – |
| GET | `/api/v1/school-holidays` | 🔓 | Schulferien in einem Zeitraum | `GET /SchoolHolidays` |
| GET | `/api/v1/public-holidays` | 🔓 | Feiertage in einem Zeitraum | `GET /PublicHolidays` |
| GET | `/api/v1/school-holidays/by-date` | 🔓 | Wo sind an einem Tag Schulferien? | `GET /SchoolHolidaysByDate` |
| GET | `/api/v1/public-holidays/by-date` | 🔓 | Wo ist an einem Tag Feiertag? | `GET /PublicHolidaysByDate` |
| GET | `/api/v1/subdivisions` | 🔓 | Kantone und Bezirke | `GET /Subdivisions` |
| GET | `/api/v1/countries` | 🔓 | Länder | `GET /Countries` |
| GET | `/api/v1/languages` | 🔓 | Sprachen | `GET /Languages` |

### Offizielle API unter Originalpfaden

Alle 10 Aufrufe der offiziellen Beschreibung stehen in `schulferien_api/schnittstelle.tsv` und sind mit Pfad, Parametern und
Inhalt wie in der Herstellerdoku erreichbar. Was dort nicht steht, wird nicht weitergereicht (404).

| Methode | Pfad | Zweck |
|---|---|---|
| GET | `/api/v1/original?suche=…` | Verzeichnis mit Titel, nötigen Rechten und Parametern (`methode`, `recht`, `ab`, `anzahl`) |
| wie Original | `/api/v1/original/<Originalpfad>` | Aufruf; schreibend mit `?probelauf=true` nur prüfen |

## Datenschutz

Öffentliche Kalenderdaten ohne Personendaten. Keine amtliche Quelle: verbindlich ist der Ferienplan der Schulgemeinde.

## Versionen

| Version | Datum | Änderung |
|---|---|---|
| 0.1.0 | 23.12.2026 | Erste Version (#319) |
| 0.2.0 | 23.12.2026 | Alle 10 offiziellen Aufrufe unter ihrem Originalpfad (`/api/v1/original/…`), mit Verzeichnis und Rechten je Aufruf (#330) |
