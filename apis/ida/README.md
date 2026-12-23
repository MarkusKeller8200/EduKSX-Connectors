# IDA-API

Personen, Geräte und Lizenzen aus dem Lizenz- und Geräteportal IDA, für das Intranet, weitere EduKSX-Module und den öffentlichen Dienst (`server/dienst`).

Quelle: Intranet-Plugin «IDA» 0.1 (sek-intranet, plugins/Ida).

Version: siehe `api.json` und [Versionen](#versionen).

## Stand

- 5 Endpunkte als Durchreiche (`shared/fremd_api.py`), Antworten kommen unverändert zurück.
- **Nicht live geprüft.** IDA hat noch keine Schnittstelle; ausser der Erreichbarkeit sind alle Endpunkte geplant (⏳).
- Tests gegen ein nachgebautes Fremdsystem (`tests/test_api.py`, ohne Netzwerk).

## Einrichten

1. `.env.example` nach `.env` kopieren und `IDA_API_KEY` setzen; `IDA_BASE_URL` und `IDA_TOKEN` von IDA eintragen.
2. `uvicorn ida_api.app:app --port 8093 --no-access-log`, dann `GET /api/v1/status`.

## Endpunkte

Zugriff: 🔓 lesen · ✏️ schreibend (`IDA_SCHREIBEN=1`, API-Key, `?probelauf=true`) · ⏳ geplant · 👤 liefert Personendaten.
Jeder Aufruf braucht `X-API-Key`, sobald `IDA_API_KEY` gesetzt ist. Parameter heissen wie im Fremdsystem.

| Methode | Pfad | Zugriff | Zweck | Aufruf im Fremdsystem |
|---|---|---|---|---|
| GET | `/api/v1/status` | 🔓 | Version, eingerichtet ja/nein, Schalter, Aufrufzähler | – |
| GET | `/api/v1/reachable` | 🔓 | IDA erreichbar | `GET /up` |
| GET | `/api/v1/persons` | ⏳ 👤 | Personen | `GET /api/v1/persons` |
| GET | `/api/v1/persons/{id}/licenses` | ⏳ 👤 | Lizenzen einer Person | `GET /api/v1/persons/{id}/licenses` |
| GET | `/api/v1/devices` | ⏳ | Geräte | `GET /api/v1/devices` |
| POST | `/api/v1/orders` | ⏳ | Lizenzbestellung anlegen | `POST /api/v1/orders` |

## Datenschutz

Personendaten von Mitarbeitenden und Schüler:innen, sobald IDA seine Schnittstelle anbietet. Heute geht nur die Verbindungsprüfung.

## Versionen

| Version | Datum | Änderung |
|---|---|---|
| 0.1.0 | 23.12.2026 | Erste Version (#322) |
