# Jamf-API

iPads und Macs aus **Jamf Pro** für das Intranet und weitere EduKSX-Module. Übernommen aus dem
Intranet-Plugin «Jamf Pro» 1.0 (sek-intranet, `plugins/Jamf`).

Zielbild «schärfere Trennung» (11.12.2026): Zugriffe auf Fremdsysteme laufen über den Connector-Server, die
Laravel-Apps sprechen nur die Connector-API. Das Intranet-Plugin bleibt unverändert in Betrieb; eine Umstellung des
Intranets auf diese API braucht ein separates Ja. Issue #226, Meilenstein «Jamf-API 0.1.0».

Version und Stand: siehe `api.json` und [Versionen](#versionen).

## Stand

- 7 Endpunkte aus dem Intranet-Plugin, mit deutschen Pfaden, als Durchreiche (`shared/fremd_api.py`).
- Tests nur gegen ein nachgebautes Fremdsystem (`tests/test_api.py`, ohne Netzwerk). **Über den Connector nicht
  live geprüft.**
- MDM-Befehle nur aus `JAMF_MDM_ERLAUBT` (Vorgabe `DEVICE_INFORMATION` = Inventar aktualisieren); Löschen, Sperren,
  Neustart, Code löschen und Ähnliches sind immer gesperrt.

## Einrichten

1. Jamf Pro › Einstellungen › API-Rollen und -Clients: Client mit «Read Mobile Devices», «Read Computers»; zum
   Schreiben «Update Mobile Devices» und die MDM-Berechtigung.
2. `.env.example` nach `.env` kopieren, `JAMF_BASE_URL`, `JAMF_CLIENT_ID`, `JAMF_CLIENT_SECRET`, `JAMF_API_KEY` setzen.
3. `uvicorn jamf_api.app:app --port 8086 --no-access-log`, dann `GET /api/v1/status`.

## Endpunkte

Zugriff: 🔓 lesen · ✏️ schreibend (`JAMF_SCHREIBEN=1`, API-Key, `?probelauf=true`) · 🗑️ zusätzlich
`JAMF_LOESCHEN=1` · ⏳ geplant · 👤 liefert Personendaten. Jeder Aufruf braucht `X-API-Key`, sobald `JAMF_API_KEY`
gesetzt ist. Parameter heissen wie im Fremdsystem; Antworten kommen unverändert zurück.

| Methode | Pfad | Zugriff | Zweck | Aufruf im Fremdsystem |
|---|---|---|---|---|
| GET | `/api/v1/status` | 🔓 | Version, eingerichtet ja/nein, Schalter, Aufrufzähler (ohne Geheimnisse) | – |
| GET | `/api/v1/version` | 🔓 | Jamf-Pro-Version | `GET /api/v1/jamf-pro-version` |
| GET | `/api/v1/mobile-devices` | 🔓 | Mobilgeräte (iPads) | `GET /api/v2/mobile-devices/detail` |
| GET | `/api/v1/mobile-devices/{id}` | 🔓 | Ein Mobilgerät | `GET /api/v2/mobile-devices/{id}/detail` |
| GET | `/api/v1/computers` | 🔓 | Computer (Macs, v1) | `GET /api/v1/computers-inventory` |
| GET | `/api/v1/computers/v4` | ⏳ | Computer (v4) | `GET /api/v4/computers-inventory` |
| PATCH | `/api/v1/mobile-devices/{id}` | ✏️ | Mobilgerät ändern (Zuweisung) | `PATCH /api/v2/mobile-devices/{id}` |
| POST | `/api/v1/mdm-commands` | ✏️ | MDM-Befehl senden | `POST /api/v2/mdm/commands` |

### Offizielle API unter Originalpfaden

Alle 1'421 Aufrufe der offiziellen Beschreibung stehen in `jamf_api/schnittstelle.tsv` und sind mit Pfad, Parametern und
Inhalt wie in der Herstellerdoku erreichbar. Was dort nicht steht, wird nicht weitergereicht (404).

| Methode | Pfad | Zweck |
|---|---|---|
| GET | `/api/v1/original?suche=…` | Verzeichnis mit Titel, nötigen Rechten und Parametern (`methode`, `recht`, `ab`, `anzahl`) |
| wie Original | `/api/v1/original/<Originalpfad>` | Aufruf; schreibend mit `?probelauf=true` nur prüfen |

### Zusammengesetzte Abläufe (aus dem Intranet-Plugin)

| Methode | Pfad | Zugriff | Zweck |
|---|---|---|---|
| GET | `/api/v1/overview/persons/{person}/devices` | 🔓 | Geräte einer Person (iPads und Macs) |
| GET | `/api/v1/overview/mobile-devices` | 🔓 | Übersicht der iPads (alle Seiten) |
| GET | `/api/v1/overview/counts` | 🔓 | Anzahl iPads, verwaltete iPads und Macs |
| POST | `/api/v1/overview/mobile-devices/{serial}/refresh` | ✏️ | Inventar eines iPads neu abfragen |
| PUT | `/api/v1/overview/mobile-devices/{serial}/user` | ✏️ | iPad einer Person zuweisen |

## Besonderheiten

- Token per Client Credentials an `{base}/api/v1/oauth/token` (`JAMF_TOKEN_PFAD`), nur im Speicher.
- Filter in RSQL, z. B. `?filter=emailAddress=="vorname.name@schule.ch"`.
- Fehler des Fremdsystems: 400/422 mit Meldung, 401/403 → 401/403, 404 → 404, 429 → 429, 5xx → 502; fehlende
  Zugangsdaten → 501. Protokoll nur mit Methode, Pfad-Muster und Statuscode.

## Versionen

| Version | Datum | Änderung |
|---|---|---|
| 0.1.0 | 11.12.2026 | Erste Version: Endpunkte aus dem Intranet-Plugin übernommen (#226) |
| 0.2.0 | 17.12.2026 | **Bruch (Vertrag 2.0, #250):** alle 8 Endpunkte heissen englisch und liegen unter `/api/v1/…` (Zuordnung alt → neu: `docs/PFADE-ZUORDNUNG-2026-12.md`); alte Pfade liefern 404; Feldnamen unverändert; Endpunkt-IDs aus dem Pfad ändern sich mit |
| 0.2.1 | 23.12.2026 | `section` lässt sich mehrfach angeben (#317) |
| 0.3.0 | 23.12.2026 | Alle 1'421 offiziellen Aufrufe unter ihrem Originalpfad (`/api/v1/original/…`), mit Verzeichnis und Rechten je Aufruf (#330). Geräte einer Person, Übersicht und Anzahl, Inventar anstossen, iPad per Seriennummer zuweisen |
