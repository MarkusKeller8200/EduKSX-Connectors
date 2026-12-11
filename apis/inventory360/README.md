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
3. `uvicorn inventory360_api.app:app --port 8087`, dann `GET /status` und `POST /zugang` (Rechte des Tokens).

## Endpunkte

Zugriff: 🔓 lesen · ✏️ schreibend (`INVENTORY360_SCHREIBEN=1`, API-Key, `?probelauf=true`) · 🗑️ zusätzlich
`INVENTORY360_LOESCHEN=1` · ⏳ geplant · 👤 liefert Personendaten. Jeder Aufruf braucht `X-API-Key`, sobald `INVENTORY360_API_KEY`
gesetzt ist. Parameter heissen wie im Fremdsystem; Antworten kommen unverändert zurück.

| Methode | Pfad | Zugriff | Zweck | Aufruf im Fremdsystem |
|---|---|---|---|---|
| GET | `/status` | 🔓 | Version, eingerichtet ja/nein, Schalter, Aufrufzähler (ohne Geheimnisse) | – |
| GET | `/hardware` | 🔓 | Hardware-Inventar | `GET /api/2.0/assets/hardware` |
| GET | `/hardware/{inventorynumber}` | 🔓 | Gerät nach Inventarnummer | `GET /api/2.0/assets/hardware/{inventorynumber}` |
| GET | `/hardware/{inventorynumber}/discovery` | 🔓 | Discovery-Daten eines Geräts | `GET /api/2.0/assets/hardware/{inventorynumber}/discovery` |
| GET | `/hardware/{inventorynumber}/dateien` | 🔓 | Dateien eines Geräts | `GET /api/2.0/assets/hardware/{inventorynumber}/files` |
| GET | `/hardware-kategorien` | 🔓 | Hardware-Kategorien | `GET /api/2.0/base/hardwarecategories` |
| GET | `/hardware-typen` | 🔓 | Hardware-Typen | `GET /api/2.0/base/hardwaretypes` |
| GET | `/asset-typen` | 🔓 | Asset-Typen | `GET /api/2.0/base/assetTypes` |
| GET | `/basismodelle` | 🔓 | Basismodelle | `GET /api/2.0/base/basemodels` |
| GET | `/software` | 🔓 | Software | `GET /api/2.0/assets/software` |
| GET | `/software/{id}` | 🔓 | Software (einzeln) | `GET /api/2.0/assets/software/{id}` |
| GET | `/lizenzen` | 🔓 | Lizenzen | `GET /api/2.0/assets/licenses` |
| GET | `/lizenzen/{id}` | 🔓 | Lizenz (einzeln) | `GET /api/2.0/assets/licenses/{id}` |
| GET | `/vertraege` | 🔓 | Verträge | `GET /api/2.0/assets/contracts` |
| GET | `/leasing` | 🔓 | Leasing | `GET /api/2.0/assets/leasing` |
| GET | `/bestellungen` | 🔓 | Bestellungen | `GET /api/2.0/assets/orders` |
| GET | `/verbrauchsmaterial` | 🔓 | Verbrauchsmaterial | `GET /api/2.0/assets/supplies` |
| GET | `/druckerzubehoer` | 🔓 | Druckerzubehör | `GET /api/2.0/assets/printersupplies` |
| GET | `/telefonvertraege` | 🔓 | Telefonverträge | `GET /api/2.0/assets/phonecontracts` |
| GET | `/sim-karten` | 🔓 | SIM-Karten | `GET /api/2.0/assets/simcards` |
| GET | `/wartungen` | 🔓 | Wartungen | `GET /api/2.0/maintenances` |
| GET | `/inventuren` | 🔓 | Inventuren | `GET /api/2.0/inventories` |
| GET | `/standorte` | 🔓 | Standorte | `GET /api/2.0/base/locations` |
| GET | `/gebaeude` | 🔓 | Gebäude | `GET /api/2.0/base/buildings` |
| GET | `/stockwerke` | 🔓 | Stockwerke | `GET /api/2.0/base/floors` |
| GET | `/raeume` | 🔓 | Räume | `GET /api/2.0/base/rooms` |
| GET | `/niederlassungen` | 🔓 | Niederlassungen | `GET /api/2.0/base/branches` |
| GET | `/organisationen` | 🔓 | Organisationen | `GET /api/2.0/base/organizations` |
| GET | `/abteilungen` | 🔓 | Abteilungen | `GET /api/2.0/base/departments` |
| GET | `/kostenstellen` | 🔓 | Kostenstellen | `GET /api/2.0/base/costcenters` |
| GET | `/benutzer` | 🔓 | Benutzer (Personen) | `GET /api/2.0/users` |
| GET | `/benutzer/{id}` | 🔓 | Benutzer (einzeln) | `GET /api/2.0/users/{id}` |
| GET | `/benutzer/nach-email/{email}` | 🔓 | Benutzer nach E-Mail | `GET /api/2.0/users/byEmail/{email}` |
| GET | `/benutzer/nach-benutzername/{username}` | 🔓 | Benutzer nach Benutzername | `GET /api/2.0/users/byUsername/{username}` |
| GET | `/mitarbeitende` | 🔓 | Mitarbeitende | `GET /api/2.0/employees` |
| GET | `/eigene-felder` | 🔓 | Eigene Felder | `GET /api/2.0/customizing/fields` |
| GET | `/zustand` | 🔓 | Zustand und Kennzahlen | `GET /api/2.0/status` |
| GET | `/einstellungen` | 🔓 | Einstellungen der Instanz | `GET /api/2.0/settings` |
| POST | `/zugang` | 🔓 | Eigener API-Zugang und Rechte | `POST /api/2.0/me` |
| POST | `/version` | 🔓 | Version der Instanz | `POST /api/2.0/version` |
| PUT | `/hardware/{inventorynumber}` | ✏️ | Hardware ändern | `PUT /api/2.0/assets/hardware/{inventorynumber}` |
| PUT | `/software/{id}` | ✏️ | Software ändern (z. B. Zuweisung) | `PUT /api/2.0/assets/software/{id}` |

## Besonderheiten

- Token unverändert in der Kopfzeile `Authorization` (laut API-2.0-Referenz ohne «Bearer»); Kopfzeile und Präfix
  lassen sich mit `INVENTORY360_TOKEN_KOPFZEILE` und `INVENTORY360_TOKEN_PRAEFIX` anpassen.
- `POST /zugang` und `POST /version` sind lesend (Inventory360 verlangt POST).
- Fehler des Fremdsystems: 400/422 mit Meldung, 401/403 → 401/403, 404 → 404, 429 → 429, 5xx → 502; fehlende
  Zugangsdaten → 501. Protokoll nur mit Methode, Pfad-Muster und Statuscode.

## Versionen

| Version | Datum | Änderung |
|---|---|---|
| 0.1.0 | 11.12.2026 | Erste Version: Endpunkte aus dem Intranet-Plugin übernommen (#227) |
