# Glossary-API

Veröffentlichte Begriffe und Abkürzungen der Bildung aus dem EduKSX-Glossary, Vorschläge an die Moderation, für das Intranet, weitere EduKSX-Module und den öffentlichen Dienst (`server/dienst`).

Quelle: Intranet-Plugin «EduKSX-Glossary» 0.3 (sek-intranet, plugins/EduksxGlossary); Beschreibung: https://glossary.eduksx.ch/api/docs.

Version: siehe `api.json` und [Versionen](#versionen).

## Stand

- 14 Endpunkte als Durchreiche (`shared/fremd_api.py`), Antworten kommen unverändert zurück.
- Lesende Aufrufe ohne Token am 23.12.2026 direkt am Fremdsystem geprüft; Vorschläge und Token nicht.
- Tests gegen ein nachgebautes Fremdsystem (`tests/test_api.py`, ohne Netzwerk).

## Einrichten

1. `.env.example` nach `.env` kopieren und `GLOSSARY_API_KEY` setzen.
2. `uvicorn glossary_api.app:app --port 8092 --no-access-log`, dann `GET /api/v1/status`.

## Endpunkte

Zugriff: 🔓 lesen · ✏️ schreibend (`GLOSSARY_SCHREIBEN=1`, API-Key, `?probelauf=true`) · ⏳ geplant · 👤 liefert Personendaten.
Jeder Aufruf braucht `X-API-Key`, sobald `GLOSSARY_API_KEY` gesetzt ist. Parameter heissen wie im Fremdsystem.

| Methode | Pfad | Zugriff | Zweck | Aufruf im Fremdsystem |
|---|---|---|---|---|
| GET | `/api/v1/status` | 🔓 | Version, eingerichtet ja/nein, Schalter, Aufrufzähler | – |
| GET | `/api/v1/entry` | 🔓 | Einstieg: Version, Datenstand, Endpunkte | `GET /api/v1` |
| GET | `/api/v1/releases/latest` | 🔓 | Aktueller Datenstand | `GET /api/v1/releases/latest` |
| GET | `/api/v1/exports` | 🔓 | Vollstand aller öffentlichen Begriffe | `GET /api/v1/exports` |
| GET | `/api/v1/changes` | 🔓 | Änderungen seit einem Cursor (Change-Feed) | `GET /api/v1/changes` |
| GET | `/api/v1/categories` | 🔓 | Kategorien | `GET /api/v1/categories` |
| GET | `/api/v1/sources` | 🔓 | Herkunft (Quelleninstitutionen) | `GET /api/v1/sources` |
| GET | `/api/v1/terms` | 🔓 | Veröffentlichte Begriffe suchen und blättern | `GET /api/v1/terms` |
| GET | `/api/v1/terms/{id}` | 🔓 | Ein veröffentlichter Begriff | `GET /api/v1/terms/{id}` |
| GET | `/api/v1/index` | 🔓 | Kompakter Index (Renderer, Browser-Erweiterung) | `GET /api/v1/index` |
| GET | `/api/v1/service/whoami` | 🔓 | Token prüfen (Servicekonto, Scopes, Ablauf) | `GET /api/v1/service/whoami` |
| POST | `/api/v1/proposals` | ✏️ | Vorschlag einreichen (Moderation) | `POST /api/v1/proposals` |
| GET | `/api/v1/proposals/{id}` | 🔓 | Stand eines eigenen Vorschlags | `GET /api/v1/proposals/{id}` |
| GET | `/api/v1/org/terms` | ⏳ | Begriffe in der Darstellung der Organisation | `GET /api/v1/org/terms` |
| GET | `/api/v1/org/terms/{id}` | ⏳ | Ein Begriff in der Darstellung der Organisation | `GET /api/v1/org/terms/{id}` |

### Offizielle API unter Originalpfaden

Alle 15 Aufrufe der offiziellen Beschreibung stehen in `glossary_api/schnittstelle.tsv` und sind mit Pfad, Parametern und
Inhalt wie in der Herstellerdoku erreichbar. Was dort nicht steht, wird nicht weitergereicht (404).

| Methode | Pfad | Zweck |
|---|---|---|
| GET | `/api/v1/original?suche=…` | Verzeichnis mit Titel, nötigen Rechten und Parametern (`methode`, `recht`, `ab`, `anzahl`) |
| wie Original | `/api/v1/original/<Originalpfad>` | Aufruf; schreibend mit `?probelauf=true` nur prüfen |

## Datenschutz

Öffentliche Fachbegriffe ohne Personendaten (CC BY 4.0, Quellenangabe «EduKSX-Glossary, glossary.eduksx.ch»). In Vorschläge keine Personendaten eintragen.

## Versionen

| Version | Datum | Änderung |
|---|---|---|
| 0.1.0 | 23.12.2026 | Erste Version (#321) |
| 0.2.0 | 23.12.2026 | Alle 15 offiziellen Aufrufe unter ihrem Originalpfad (`/api/v1/original/…`), mit Verzeichnis und Rechten je Aufruf (#330) |
