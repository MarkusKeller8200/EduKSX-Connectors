# Inventory360-API

Hardware-Inventar aus **Inventory360** (enteksystems, API 2.0) für das Intranet und weitere
EduKSX-Module. Übernommen aus dem Intranet-Plugin «Inventory360» 1.1 (sek-intranet, `plugins/Inventory360`).

Zielbild «schärfere Trennung» (11.12.2026): Zugriffe auf Fremdsysteme laufen über den Connector-Server, die
Laravel-Apps sprechen nur die Connector-API. Das Intranet-Plugin bleibt unverändert in Betrieb; eine Umstellung des
Intranets auf diese API braucht ein separates Ja. Issue #227, Meilenstein «Inventory360-API 0.1.0».

Version und Stand: siehe `api.json` und [Versionen](#versionen).

## Stand

- 41 Endpunkte aus dem Intranet-Plugin, mit deutschen Pfaden, als Durchreiche (`shared/fremd_api.py`).
- Tests nur gegen ein nachgebautes Fremdsystem (`tests/test_api.py`, ohne Netzwerk). **Über den Connector nicht
  live geprüft.**
- Felder ausser `id`, `inventorynumber`, `name` sind in der Referenz nicht beschrieben; Antworten kommen roh zurück.

## Einrichten

1. In Inventory360 unter Admin › API › «Hinzufügen» einen Zugang anlegen (nur Lesen genügt).
2. `.env.example` nach `.env` kopieren, `INVENTORY360_BASE_URL`, `INVENTORY360_TOKEN`, `INVENTORY360_API_KEY` setzen.
3. `uvicorn inventory360_api.app:app --port 8087 --no-access-log`, dann `GET /api/v1/status` und `POST /api/v1/access` (Rechte des Tokens).

## Endpunkte

Zugriff: 🔓 lesen · ✏️ schreibend (`INVENTORY360_SCHREIBEN=1`, API-Key, `?probelauf=true`) · 🗑️ zusätzlich
`INVENTORY360_LOESCHEN=1` · ⏳ geplant · 👤 liefert Personendaten. Jeder Aufruf braucht `X-API-Key`, sobald `INVENTORY360_API_KEY`
gesetzt ist. Parameter heissen wie im Fremdsystem; Antworten kommen unverändert zurück.

| Methode | Pfad | Zugriff | Zweck | Aufruf im Fremdsystem |
|---|---|---|---|---|
| GET | `/api/v1/status` | 🔓 | Version, eingerichtet ja/nein, Schalter, Aufrufzähler (ohne Geheimnisse) | – |
| GET | `/api/v1/hardware` | 🔓 | Hardware-Inventar | `GET /api/2.0/assets/hardware` |
| GET | `/api/v1/hardware/{inventorynumber}` | 🔓 | Gerät nach Inventarnummer | `GET /api/2.0/assets/hardware/{inventorynumber}` |
| GET | `/api/v1/hardware/{inventorynumber}/discovery` | 🔓 | Discovery-Daten eines Geräts | `GET /api/2.0/assets/hardware/{inventorynumber}/discovery` |
| GET | `/api/v1/hardware/{inventorynumber}/files` | 🔓 | Dateien eines Geräts | `GET /api/2.0/assets/hardware/{inventorynumber}/files` |
| GET | `/api/v1/hardware-categories` | 🔓 | Hardware-Kategorien | `GET /api/2.0/base/hardwarecategories` |
| GET | `/api/v1/hardware-types` | 🔓 | Hardware-Typen | `GET /api/2.0/base/hardwaretypes` |
| GET | `/api/v1/asset-types` | 🔓 | Asset-Typen | `GET /api/2.0/base/assetTypes` |
| GET | `/api/v1/base-models` | 🔓 | Basismodelle | `GET /api/2.0/base/basemodels` |
| GET | `/api/v1/software` | 🔓 | Software | `GET /api/2.0/assets/software` |
| GET | `/api/v1/software/{id}` | 🔓 | Software (einzeln) | `GET /api/2.0/assets/software/{id}` |
| GET | `/api/v1/licenses` | 🔓 | Lizenzen | `GET /api/2.0/assets/licenses` |
| GET | `/api/v1/licenses/{id}` | 🔓 | Lizenz (einzeln) | `GET /api/2.0/assets/licenses/{id}` |
| GET | `/api/v1/contracts` | 🔓 | Verträge | `GET /api/2.0/assets/contracts` |
| GET | `/api/v1/leasing` | 🔓 | Leasing | `GET /api/2.0/assets/leasing` |
| GET | `/api/v1/purchase-orders` | 🔓 | Bestellungen | `GET /api/2.0/assets/orders` |
| GET | `/api/v1/consumables` | 🔓 | Verbrauchsmaterial | `GET /api/2.0/assets/supplies` |
| GET | `/api/v1/printer-supplies` | 🔓 | Druckerzubehör | `GET /api/2.0/assets/printersupplies` |
| GET | `/api/v1/phone-contracts` | 🔓 | Telefonverträge | `GET /api/2.0/assets/phonecontracts` |
| GET | `/api/v1/sim-cards` | 🔓 | SIM-Karten | `GET /api/2.0/assets/simcards` |
| GET | `/api/v1/maintenances` | 🔓 | Wartungen | `GET /api/2.0/maintenances` |
| GET | `/api/v1/stocktakings` | 🔓 | Inventuren | `GET /api/2.0/inventories` |
| GET | `/api/v1/sites` | 🔓 | Standorte | `GET /api/2.0/base/locations` |
| GET | `/api/v1/buildings` | 🔓 | Gebäude | `GET /api/2.0/base/buildings` |
| GET | `/api/v1/floors` | 🔓 | Stockwerke | `GET /api/2.0/base/floors` |
| GET | `/api/v1/rooms` | 🔓 | Räume | `GET /api/2.0/base/rooms` |
| GET | `/api/v1/branches` | 🔓 | Niederlassungen | `GET /api/2.0/base/branches` |
| GET | `/api/v1/organizations` | 🔓 | Organisationen | `GET /api/2.0/base/organizations` |
| GET | `/api/v1/departments` | 🔓 | Abteilungen | `GET /api/2.0/base/departments` |
| GET | `/api/v1/cost-centers` | 🔓 | Kostenstellen | `GET /api/2.0/base/costcenters` |
| GET | `/api/v1/users` | 🔓 | Benutzer (Personen) | `GET /api/2.0/users` |
| GET | `/api/v1/users/{id}` | 🔓 | Benutzer (einzeln) | `GET /api/2.0/users/{id}` |
| GET | `/api/v1/users/by-email/{email}` | 🔓 | Benutzer nach E-Mail | `GET /api/2.0/users/byEmail/{email}` |
| GET | `/api/v1/users/by-username/{username}` | 🔓 | Benutzer nach Benutzername | `GET /api/2.0/users/byUsername/{username}` |
| GET | `/api/v1/employees` | 🔓 | Mitarbeitende | `GET /api/2.0/employees` |
| GET | `/api/v1/custom-fields` | 🔓 | Eigene Felder | `GET /api/2.0/customizing/fields` |
| GET | `/api/v1/state` | 🔓 | Zustand und Kennzahlen | `GET /api/2.0/status` |
| GET | `/api/v1/settings` | 🔓 | Einstellungen der Instanz | `GET /api/2.0/settings` |
| POST | `/api/v1/access` | 🔓 | Eigener API-Zugang und Rechte | `POST /api/2.0/me` |
| POST | `/api/v1/version` | 🔓 | Version der Instanz | `POST /api/2.0/version` |
| PUT | `/api/v1/hardware/{inventorynumber}` | ✏️ | Hardware ändern | `PUT /api/2.0/assets/hardware/{inventorynumber}` |
| PUT | `/api/v1/software/{id}` | ✏️ | Software ändern (z. B. Zuweisung) | `PUT /api/2.0/assets/software/{id}` |

### Offizielle API unter Originalpfaden

Alle 186 Aufrufe der offiziellen Beschreibung stehen in `inventory360_api/schnittstelle.tsv` und sind mit Pfad, Parametern und
Inhalt wie in der Herstellerdoku erreichbar. Was dort nicht steht, wird nicht weitergereicht (404).

| Methode | Pfad | Zweck |
|---|---|---|
| GET | `/api/v1/original?suche=…` | Verzeichnis mit Titel, nötigen Rechten und Parametern (`methode`, `recht`, `ab`, `anzahl`) |
| wie Original | `/api/v1/original/<Originalpfad>` | Aufruf; schreibend mit `?probelauf=true` nur prüfen |

## Besonderheiten

- Token unverändert in der Kopfzeile `Authorization` (laut API-2.0-Referenz ohne «Bearer»); Kopfzeile und Präfix
  lassen sich mit `INVENTORY360_TOKEN_KOPFZEILE` und `INVENTORY360_TOKEN_PRAEFIX` anpassen.
- `POST /api/v1/access` und `POST /api/v1/version` sind lesend (Inventory360 verlangt POST).
- Fehler des Fremdsystems: 400/422 mit Meldung, 401/403 → 401/403, 404 → 404, 429 → 429, 5xx → 502; fehlende
  Zugangsdaten → 501. Protokoll nur mit Methode, Pfad-Muster und Statuscode.

## Versionen

| Version | Datum | Änderung |
|---|---|---|
| 0.1.0 | 11.12.2026 | Erste Version: Endpunkte aus dem Intranet-Plugin übernommen (#227) |
| 0.2.0 | 17.12.2026 | **Bruch (Vertrag 2.0, #250):** alle 42 Endpunkte heissen englisch und liegen unter `/api/v1/…` (Zuordnung alt → neu: `docs/PFADE-ZUORDNUNG-2026-12.md`); alte Pfade liefern 404; Feldnamen unverändert; Endpunkt-IDs aus dem Pfad ändern sich mit |
| 0.3.0 | 23.12.2026 | Alle 186 offiziellen Aufrufe unter ihrem Originalpfad (`/api/v1/original/…`), mit Verzeichnis und Rechten je Aufruf (#330) |
