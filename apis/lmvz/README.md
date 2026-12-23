# LMVZ-API

**Lehrmittelverlag Zürich (inoffiziell)**: Webshop (öffentliche Artikelseiten) und LMVZ Digital
(Lizenzübersicht der Schule, Benutzer, Gruppen, Beitrittscodes) für das Intranet und weitere EduKSX-Module.
Übernommen aus dem Intranet-Plugin «LMVZ» 0.2 (sek-intranet, `plugins/Lmvz`).

Zielbild «schärfere Trennung» (11.12.2026): Zugriffe auf Fremdsysteme laufen über den Connector-Server, die
Laravel-Apps sprechen nur die Connector-API. Das Intranet-Plugin bleibt unverändert in Betrieb; eine Umstellung des
Intranets auf diese API braucht ein separates Ja. Issue #230, Meilenstein «LMVZ-API 0.1.0».

Version und Stand: siehe `api.json` und [Versionen](#versionen).

## Stand

- 21 Endpunkte aus dem Intranet-Plugin, mit deutschen Pfaden, als Durchreiche (`shared/fremd_api.py`).
- Tests nur gegen ein nachgebautes Fremdsystem (`tests/test_api.py`, ohne Netzwerk). **Über den Connector nicht
  live geprüft.**
- **Keine offizielle Schnittstelle**: Shop-Seiten (HTML) und die interne REST-Schnittstelle von LMVZ Digital stammen
  aus einer Aufzeichnung mit dem API-Recorder (Oktober 2026) und können sich ohne Vorwarnung ändern.
- «Passwort-Funktion» (`/rest/benutzer/password`): Zweck unklar, darum als schreibend behandelt; nicht verwenden, bis LMVZ den Zweck bestätigt.

## Einrichten

1. In LMVZ Digital mit dem Schulkonto anmelden, in den Entwicklertools › Netzwerk die Kopfzeile «Authorization»
   einer Anfrage an `/rest/…` kopieren (läuft nach kurzer Zeit ab).
2. `.env.example` nach `.env` kopieren, `LMVZ_DIGITAL_TOKEN` und `LMVZ_API_KEY` setzen. Ohne Token nur der Shop.
3. `uvicorn lmvz_api.app:app --port 8089 --no-access-log`, dann `GET /api/v1/shop`.

## Endpunkte

Zugriff: 🔓 lesen · ✏️ schreibend (`LMVZ_SCHREIBEN=1`, API-Key, `?probelauf=true`) · 🗑️ zusätzlich
`LMVZ_LOESCHEN=1` · ⏳ geplant · 👤 liefert Personendaten. Jeder Aufruf braucht `X-API-Key`, sobald `LMVZ_API_KEY`
gesetzt ist. Parameter heissen wie im Fremdsystem; Antworten kommen unverändert zurück.

| Methode | Pfad | Zugriff | Zweck | Aufruf im Fremdsystem |
|---|---|---|---|---|
| GET | `/api/v1/status` | 🔓 | Version, eingerichtet ja/nein, Schalter, Aufrufzähler (ohne Geheimnisse) | – |
| GET | `/api/v1/shop` | 🔓 | Shop erreichbar | `GET /de/` |
| GET | `/api/v1/shop/articles/{series}/{article}` | 🔓 | Artikelseite | `GET /de/Katalog/{reihe}/{artikel}.html` |
| GET | `/api/v1/shop/cart` | ⏳ | Warenkorb (Schulkonto) | `GET /de/basket.htm` |
| GET | `/api/v1/digital/school/{orgId}` | 🔓 | Schule (Organisation) | `GET /rest/clientpreferences/{orgId}` (digital) |
| POST | `/api/v1/digital/school/{orgId}/licenses/{view}` | 🔓 | Lizenzübersicht der Schule | `POST /rest/lizenzpakete/{view}/orgId/{orgId}` (digital) |
| POST | `/api/v1/digital/school/{orgId}/persons/{personId}/licenses` | 🔓 | Lizenzen einer Person | `POST /rest/lizenzpakete/list/orgId/{orgId}/personId/{personId}` (digital) |
| GET | `/api/v1/digital/school/{orgId}/users` | 🔓 | Benutzer der Schule | `GET /rest/organizations/{orgId}/benutzer` (digital) |
| POST | `/api/v1/digital/users/export` | 🔓 | Benutzerliste exportieren | `POST /rest/benutzer/list/export` (digital) |
| GET | `/api/v1/digital/school/{orgId}/persons/{personId}` | 🔓 | Benutzer (Details) | `GET /rest/benutzer/orgId/{orgId}/personId/{personId}` (digital) |
| GET | `/api/v1/digital/school/{orgId}/persons/{personId}/info` | 🔓 | Benutzer (Personeninfos) | `GET /rest/benutzer/personinfos/orgId/{orgId}/personId/{personId}` (digital) |
| GET | `/api/v1/digital/persons/{personId}/groups` | 🔓 | Gruppen einer Person | `GET /rest/benutzer/{personId}` (digital) |
| POST | `/api/v1/digital/groups` | 🔓 | Gruppen und Klassen der Schule | `POST /rest/tags` (digital) |
| POST | `/api/v1/digital/school/{orgId}/join-codes` | 🔓 | Beitrittscodes | `POST /rest/beitrittscodes/list/orgId/{orgId}` (digital) |
| GET | `/api/v1/digital/school/{orgId}/roles/edit` | 🔓 | Zuweisbare Rollen (Bearbeiten) | `GET /rest/role/edit/{orgId}` (digital) |
| GET | `/api/v1/digital/school/{orgId}/roles/new` | 🔓 | Zuweisbare Rollen (Neu) | `GET /rest/role/new/{orgId}` (digital) |
| GET | `/api/v1/digital/school/{orgId}/qr-codes/{studentIds}/file` | ✏️ | QR-Anmeldecodes (Datei) | `GET /rest/blob/qrCodes/orgId/{orgId}/studentIds/{studentIds}` (digital) |
| GET | `/api/v1/digital/school/{orgId}/qr-codes/{studentIds}` | ✏️ | QR-Anmeldecodes (Anzeige) | `GET /rest/blob/show/qrCodes/orgId/{orgId}/studentIds/{studentIds}` (digital) |
| POST | `/api/v1/digital/school/{orgId}/users` | ✏️ | Benutzer anlegen | `POST /rest/member/orgId/{orgId}` (digital) |
| PUT | `/api/v1/digital/school/{orgId}/groups` | ✏️ | Gruppe/Klasse anlegen oder ändern | `PUT /rest/tags/updateTag/orgid/{orgId}` (digital) |
| PATCH | `/api/v1/digital/default-organization` | ✏️ | Standard-Organisation setzen | `PATCH /rest/organization/default` (digital) |
| GET | `/api/v1/digital/persons/{personId}/reset-avatar` | ✏️ | Avatar zurücksetzen | `GET /rest/benutzer/resetAvatar/personId/{personId}` (digital) |

### Zusammengesetzte Abläufe (aus dem Intranet-Plugin)

| Methode | Pfad | Zugriff | Zweck |
|---|---|---|---|
| GET | `/api/v1/overview/schools/{org_id}/licenses` | 🔓 | Lizenzübersicht der Schule (nur Zahlen je Lehrmittel) |
| POST | `/api/v1/overview/articles` | 🔓 | Artikel aus Links des Shops nachschlagen (Titel, Nummer, ISBN, Preis) |

## Besonderheiten

- Das Token geht nur an `digital.lmvz.ch`, nie an den Shop.
- Einige Listen sind `POST`, aber lesend (Lizenzen, Benutzerexport, Gruppen, Beitrittscodes).
- QR-Anmeldecodes und «Avatar zurücksetzen» gelten als schreibend.
- Fehler des Fremdsystems: 400/422 mit Meldung, 401/403 → 401/403, 404 → 404, 429 → 429, 5xx → 502; fehlende
  Zugangsdaten → 501. Protokoll nur mit Methode, Pfad-Muster und Statuscode.

## Versionen

| Version | Datum | Änderung |
|---|---|---|
| 0.1.0 | 11.12.2026 | Erste Version: Endpunkte aus dem Intranet-Plugin übernommen (#230) |
| 0.2.0 | 17.12.2026 | **Bruch (Vertrag 2.0, #250):** alle 22 Endpunkte heissen englisch und liegen unter `/api/v1/…` (Zuordnung alt → neu: `docs/PFADE-ZUORDNUNG-2026-12.md`); alte Pfade liefern 404; Feldnamen unverändert; Endpunkt-IDs aus dem Pfad ändern sich mit |
| 0.3.0 | 23.12.2026 | Lizenzübersicht der Schule, Artikel aus Links nachschlagen, Passwort-Funktion aus dem Intranet-Plugin (#330) |
