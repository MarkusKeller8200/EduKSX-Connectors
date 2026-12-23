# GeoAdmin-API

Adressen, Orte, Gemeinden und Höhen aus den Geodaten des Bundes, für das Intranet, weitere EduKSX-Module und den öffentlichen Dienst (`server/dienst`).

Quelle: api3.geo.admin.ch (swisstopo, ohne Anmeldung; Beschreibung: https://docs.geo.admin.ch, Bedingungen: https://www.geo.admin.ch/en/general-terms-of-use-fsdi).

Version: siehe `api.json` und [Versionen](#versionen).

## Stand

- 4 Endpunkte als Durchreiche (`shared/fremd_api.py`), Antworten kommen unverändert zurück.
- Die Aufrufe am 23.12.2026 direkt am Fremdsystem geprüft (nur lesend).
- Tests gegen ein nachgebautes Fremdsystem (`tests/test_api.py`, ohne Netzwerk).

## Einrichten

1. `.env.example` nach `.env` kopieren und `GEOADMIN_API_KEY` setzen.
2. `uvicorn geoadmin_api.app:app --port 8095 --no-access-log`, dann `GET /api/v1/status`.

## Endpunkte

Zugriff: 🔓 lesen · ✏️ schreibend (`GEOADMIN_SCHREIBEN=1`, API-Key, `?probelauf=true`) · ⏳ geplant · 👤 liefert Personendaten.
Jeder Aufruf braucht `X-API-Key`, sobald `GEOADMIN_API_KEY` gesetzt ist. Parameter heissen wie im Fremdsystem.

| Methode | Pfad | Zugriff | Zweck | Aufruf im Fremdsystem |
|---|---|---|---|---|
| GET | `/api/v1/status` | 🔓 | Version, eingerichtet ja/nein, Schalter, Aufrufzähler | – |
| GET | `/api/v1/search` | 🔓 | Adressen, Orte und Postleitzahlen suchen | `GET /rest/services/api/SearchServer` |
| GET | `/api/v1/identify` | 🔓 | Angaben an einem Punkt (z. B. Gemeinde) | `GET /rest/services/api/MapServer/identify` |
| GET | `/api/v1/find` | 🔓 | Eintrag in einer Karte nach Feldwert suchen | `GET /rest/services/api/MapServer/find` |
| GET | `/api/v1/height` | 🔓 | Höhe über Meer an einem Punkt | `GET /rest/services/height` |

### Offizielle API unter Originalpfaden

Alle 38 Aufrufe der offiziellen Beschreibung stehen in `geoadmin_api/schnittstelle.tsv` und sind mit Pfad, Parametern und
Inhalt wie in der Herstellerdoku erreichbar. Was dort nicht steht, wird nicht weitergereicht (404).

| Methode | Pfad | Zweck |
|---|---|---|
| GET | `/api/v1/original?suche=…` | Verzeichnis mit Titel, nötigen Rechten und Parametern (`methode`, `recht`, `ab`, `anzahl`) |
| wie Original | `/api/v1/original/<Originalpfad>` | Aufruf; schreibend mit `?probelauf=true` nur prüfen |

## Datenschutz

Öffentliche Geodaten. Eine Adresssuche schickt die eingegebene Adresse an swisstopo (Bund, Schweiz): ohne Namen von Personen abfragen.

## Versionen

| Version | Datum | Änderung |
|---|---|---|
| 0.1.0 | 23.12.2026 | Erste Version (#320) |
| 0.2.0 | 23.12.2026 | Alle 38 offiziellen Aufrufe unter ihrem Originalpfad (`/api/v1/original/…`), mit Verzeichnis und Rechten je Aufruf (#330) |
