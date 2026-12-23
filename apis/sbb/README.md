# SBB-API

Haltestellen, Verbindungen und Abfahrtstafeln des Schweizer öffentlichen Verkehrs sowie offene Daten der SBB, für das Intranet, weitere EduKSX-Module und den öffentlichen Dienst (`server/dienst`).

Quelle: transport.opendata.ch (Opendata.ch, inoffizielle Fahrplan-Schnittstelle mit Limit je Tag) und data.sbb.ch (offene Daten der SBB, Bedingungen: https://data.sbb.ch/conditions).

Version: siehe `api.json` und [Versionen](#versionen).

## Stand

- 6 Endpunkte als Durchreiche (`shared/fremd_api.py`), Antworten kommen unverändert zurück.
- Alle sechs Aufrufe am 23.12.2026 direkt am Fremdsystem geprüft (nur lesend).
- Tests gegen ein nachgebautes Fremdsystem (`tests/test_api.py`, ohne Netzwerk).

## Einrichten

1. `.env.example` nach `.env` kopieren und `SBB_API_KEY` setzen.
2. `uvicorn sbb_api.app:app --port 8091 --no-access-log`, dann `GET /api/v1/status`.

## Endpunkte

Zugriff: 🔓 lesen · ✏️ schreibend (`SBB_SCHREIBEN=1`, API-Key, `?probelauf=true`) · ⏳ geplant · 👤 liefert Personendaten.
Jeder Aufruf braucht `X-API-Key`, sobald `SBB_API_KEY` gesetzt ist. Parameter heissen wie im Fremdsystem.

| Methode | Pfad | Zugriff | Zweck | Aufruf im Fremdsystem |
|---|---|---|---|---|
| GET | `/api/v1/status` | 🔓 | Version, eingerichtet ja/nein, Schalter, Aufrufzähler | – |
| GET | `/api/v1/locations` | 🔓 | Haltestellen und Orte suchen | `GET /v1/locations` |
| GET | `/api/v1/connections` | 🔓 | Verbindungen zwischen zwei Orten | `GET /v1/connections` |
| GET | `/api/v1/stationboard` | 🔓 | Abfahrts- oder Ankunftstafel | `GET /v1/stationboard` |
| GET | `/api/v1/open-data` | 🔓 | Datensätze der SBB | `GET /api/explore/v2.1/catalog/datasets` (daten) |
| GET | `/api/v1/open-data/{dataset}` | 🔓 | Beschreibung eines Datensatzes | `GET /api/explore/v2.1/catalog/datasets/{dataset}` (daten) |
| GET | `/api/v1/open-data/{dataset}/records` | 🔓 | Einträge eines Datensatzes | `GET /api/explore/v2.1/catalog/datasets/{dataset}/records` (daten) |

### Offizielle API unter Originalpfaden

Alle 22 Aufrufe der offiziellen Beschreibung stehen in `sbb_api/schnittstelle.tsv` und sind mit Pfad, Parametern und
Inhalt wie in der Herstellerdoku erreichbar. Was dort nicht steht, wird nicht weitergereicht (404).

| Methode | Pfad | Zweck |
|---|---|---|
| GET | `/api/v1/original?suche=…` | Verzeichnis mit Titel, nötigen Rechten und Parametern (`methode`, `recht`, `ab`, `anzahl`) |
| wie Original | `/api/v1/original/<Originalpfad>` | Aufruf; schreibend mit `?probelauf=true` nur prüfen |

## Datenschutz

Öffentliche Fahrplandaten ohne Personendaten. Abfragen verraten Start und Ziel an transport.opendata.ch: keine Wohnadressen einzelner Personen abfragen.

## Versionen

| Version | Datum | Änderung |
|---|---|---|
| 0.1.0 | 23.12.2026 | Erste Version (#318) |
| 0.2.0 | 23.12.2026 | Alle 22 offiziellen Aufrufe unter ihrem Originalpfad (`/api/v1/original/…`), mit Verzeichnis und Rechten je Aufruf (#330) |
