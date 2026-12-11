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
- Nicht übernommen: «Passwort-Funktion» (Zweck unklar).

## Einrichten

1. In LMVZ Digital mit dem Schulkonto anmelden, in den Entwicklertools › Netzwerk die Kopfzeile «Authorization»
   einer Anfrage an `/rest/…` kopieren (läuft nach kurzer Zeit ab).
2. `.env.example` nach `.env` kopieren, `LMVZ_DIGITAL_TOKEN` und `LMVZ_API_KEY` setzen. Ohne Token nur der Shop.
3. `uvicorn lmvz_api.app:app --port 8089`, dann `GET /shop`.

## Endpunkte

Zugriff: 🔓 lesen · ✏️ schreibend (`LMVZ_SCHREIBEN=1`, API-Key, `?probelauf=true`) · 🗑️ zusätzlich
`LMVZ_LOESCHEN=1` · ⏳ geplant · 👤 liefert Personendaten. Jeder Aufruf braucht `X-API-Key`, sobald `LMVZ_API_KEY`
gesetzt ist. Parameter heissen wie im Fremdsystem; Antworten kommen unverändert zurück.

| Methode | Pfad | Zugriff | Zweck | Aufruf im Fremdsystem |
|---|---|---|---|---|
| GET | `/status` | 🔓 | Version, eingerichtet ja/nein, Schalter, Aufrufzähler (ohne Geheimnisse) | – |
| GET | `/shop` | 🔓 | Shop erreichbar | `GET /de/` |
| GET | `/shop/artikel/{reihe}/{artikel}` | 🔓 | Artikelseite | `GET /de/Katalog/{reihe}/{artikel}.html` |
| GET | `/shop/warenkorb` | ⏳ | Warenkorb (Schulkonto) | `GET /de/basket.htm` |
| GET | `/digital/schule/{orgId}` | 🔓 | Schule (Organisation) | `GET /rest/clientpreferences/{orgId}` (digital) |
| POST | `/digital/schule/{orgId}/lizenzen/{view}` | 🔓 | Lizenzübersicht der Schule | `POST /rest/lizenzpakete/{view}/orgId/{orgId}` (digital) |
| POST | `/digital/schule/{orgId}/personen/{personId}/lizenzen` | 🔓 | Lizenzen einer Person | `POST /rest/lizenzpakete/list/orgId/{orgId}/personId/{personId}` (digital) |
| GET | `/digital/schule/{orgId}/benutzer` | 🔓 | Benutzer der Schule | `GET /rest/organizations/{orgId}/benutzer` (digital) |
| POST | `/digital/benutzer/export` | 🔓 | Benutzerliste exportieren | `POST /rest/benutzer/list/export` (digital) |
| GET | `/digital/schule/{orgId}/personen/{personId}` | 🔓 | Benutzer (Details) | `GET /rest/benutzer/orgId/{orgId}/personId/{personId}` (digital) |
| GET | `/digital/schule/{orgId}/personen/{personId}/infos` | 🔓 | Benutzer (Personeninfos) | `GET /rest/benutzer/personinfos/orgId/{orgId}/personId/{personId}` (digital) |
| GET | `/digital/personen/{personId}/gruppen` | 🔓 | Gruppen einer Person | `GET /rest/benutzer/{personId}` (digital) |
| POST | `/digital/gruppen` | 🔓 | Gruppen und Klassen der Schule | `POST /rest/tags` (digital) |
| POST | `/digital/schule/{orgId}/beitrittscodes` | 🔓 | Beitrittscodes | `POST /rest/beitrittscodes/list/orgId/{orgId}` (digital) |
| GET | `/digital/schule/{orgId}/rollen/bearbeiten` | 🔓 | Zuweisbare Rollen (Bearbeiten) | `GET /rest/role/edit/{orgId}` (digital) |
| GET | `/digital/schule/{orgId}/rollen/neu` | 🔓 | Zuweisbare Rollen (Neu) | `GET /rest/role/new/{orgId}` (digital) |
| GET | `/digital/schule/{orgId}/qr-codes/{studentIds}/datei` | ✏️ | QR-Anmeldecodes (Datei) | `GET /rest/blob/qrCodes/orgId/{orgId}/studentIds/{studentIds}` (digital) |
| GET | `/digital/schule/{orgId}/qr-codes/{studentIds}` | ✏️ | QR-Anmeldecodes (Anzeige) | `GET /rest/blob/show/qrCodes/orgId/{orgId}/studentIds/{studentIds}` (digital) |
| POST | `/digital/schule/{orgId}/benutzer` | ✏️ | Benutzer anlegen | `POST /rest/member/orgId/{orgId}` (digital) |
| PUT | `/digital/schule/{orgId}/gruppen` | ✏️ | Gruppe/Klasse anlegen oder ändern | `PUT /rest/tags/updateTag/orgid/{orgId}` (digital) |
| PATCH | `/digital/standard-organisation` | ✏️ | Standard-Organisation setzen | `PATCH /rest/organization/default` (digital) |
| GET | `/digital/personen/{personId}/avatar-zuruecksetzen` | ✏️ | Avatar zurücksetzen | `GET /rest/benutzer/resetAvatar/personId/{personId}` (digital) |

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
