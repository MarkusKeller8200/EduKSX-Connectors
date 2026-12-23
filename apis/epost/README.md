# ePost-API

**ePost Communication Platform** der Schweizerischen Post (KLARA Public API) für das Intranet und weitere
EduKSX-Module: Versand (eLetter, E-Mail, SMS, Brief), Versandstatus und Monitoring, Identitätsabgleich, eigener
Briefkasten, ePost Sign. Übernommen aus dem Intranet-Plugin «ePost» 0.3 (sek-intranet, `plugins/Epost`, Prototyp).

Zielbild «schärfere Trennung» (11.12.2026): Zugriffe auf Fremdsysteme laufen über den Connector-Server, die
Laravel-Apps sprechen nur die Connector-API. Das Intranet-Plugin bleibt unverändert in Betrieb; eine Umstellung des
Intranets auf diese API braucht ein separates Ja. Issue #229, Meilenstein «ePost-API 0.1.0».

Version und Stand: siehe `api.json` und [Versionen](#versionen).

## Stand

- 43 Endpunkte aus dem Intranet-Plugin, mit deutschen Pfaden, als Durchreiche (`shared/fremd_api.py`).
- Tests nur gegen ein nachgebautes Fremdsystem (`tests/test_api.py`, ohne Netzwerk). **Über den Connector nicht
  live geprüft.**
- Vorgabe ist die **Testumgebung** der Post (`https://api-test.klara-epost.tech`). Produktion (`https://api.epost.ch`) erst nach Vertrag mit
  der Post und Klärung nach IDG.
- Versand an Personen zusätzlich hinter `EPOST_VERSAND=1` (Mitteilungen nur nach Freigabe mit genanntem
  Testempfänger, AGENTS.md); die Versand-Endpunkte sind «geplant» (multipart `metadata` + `files`, Aufbau mit der
  Post zu bestätigen).

## Einrichten

1. Konto auf `test.klara-epost.tech` registrieren und das Widget «eLetter: Versand» aktivieren.
2. `.env.example` nach `.env` kopieren, `EPOST_BENUTZER`, `EPOST_PASSWORT`, `EPOST_MANDANT`, `EPOST_FIRMA` (oder
   `EPOST_API_SCHLUESSEL`) und `EPOST_API_KEY` setzen.
3. `uvicorn epost_api.app:app --port 8088 --no-access-log`, dann `GET /api/v1/status` und `GET /api/v1/letters/inbox/count`.

## Endpunkte

Zugriff: 🔓 lesen · ✏️ schreibend (`EPOST_SCHREIBEN=1`, API-Key, `?probelauf=true`) · 🗑️ zusätzlich
`EPOST_LOESCHEN=1` · ⏳ geplant · 👤 liefert Personendaten. Jeder Aufruf braucht `X-API-Key`, sobald `EPOST_API_KEY`
gesetzt ist. Parameter heissen wie im Fremdsystem; Antworten kommen unverändert zurück.

| Methode | Pfad | Zugriff | Zweck | Aufruf im Fremdsystem |
|---|---|---|---|---|
| GET | `/api/v1/status` | 🔓 | Version, eingerichtet ja/nein, Schalter, Aufrufzähler (ohne Geheimnisse) | – |
| POST | `/api/v1/delivery` | ⏳ | Versand erstellen (eLetter, E-Mail, SMS, Brief) | `POST /epost/v2/deliveries` |
| POST | `/api/v1/synchronous-delivery` | ⏳ | Versand erstellen (synchron, mit Status) | `POST /epost/v2/synchronous-deliveries` |
| POST | `/api/v1/single-document-delivery` | ⏳ | Einzelnes Dokument versenden | `POST /epost/v2/single-file-deliveries` |
| GET | `/api/v1/delivery/{delivery_id}/status` | 🔓 | Status eines Versands | `GET /epost/v2/deliveries/{delivery_id}/status` |
| GET | `/api/v1/iletters/{iletter_id}/response-files/{response_file_id}/content` | 🔓 | Antwortdatei zu einem iLetter | `GET /epost/v2/iletters/{iletter_id}/response-files/{response_file_id}/content` |
| GET | `/api/v1/delivery/monitoring` | 🔓 | Versandübersicht (Monitoring) | `GET /epost/deliveries/monitoring` |
| POST | `/api/v1/preview/delivery-channels` | ✏️ | Vorschau Versandkanäle (ohne Versand) | `POST /epost/preview/delivery-channels` |
| GET | `/api/v1/preview/delivery-channels/{preview_id}/status` | 🔓 | Ergebnis Vorschau Versandkanäle | `GET /epost/preview/delivery-channels/{preview_id}/status` |
| POST | `/api/v1/preview/prices` | ✏️ | Vorschau Preise (ohne Versand) | `POST /epost/preview/delivery-prices` |
| GET | `/api/v1/preview/prices/{preview_id}/status` | 🔓 | Ergebnis Vorschau Preise | `GET /epost/preview/delivery-prices/{preview_id}/status` |
| POST | `/api/v1/default-matching` | ✏️ | Identitätsabgleich (Standard) | `POST /epost/v2/standard-matchings` |
| POST | `/api/v1/default-matching-runs` | ✏️ | Abgleich-Lauf starten (Standard) | `POST /epost/v2/standard-matching-runs` |
| GET | `/api/v1/default-matching-runs/progress/{matching_run_id}` | 🔓 | Abgleich-Lauf: Fortschritt (Standard) | `GET /epost/v2/standard-matching-runs/processing/{matching_run_id}` |
| GET | `/api/v1/default-matching-runs/{matching_run_id}` | 🔓 | Abgleich-Lauf: Ergebnis (Standard) | `GET /epost/v2/standard-matching-runs/{matching_run_id}` |
| POST | `/api/v1/matching` | ✏️ | Identitätsabgleich (mit Rückmeldung je Empfänger) | `POST /epost/v2/matchings` |
| POST | `/api/v1/matching-runs` | ✏️ | Abgleich-Lauf starten (mit Rückmeldung) | `POST /epost/v2/matching-runs` |
| GET | `/api/v1/matching-runs/progress/{matching_run_id}` | 🔓 | Abgleich-Lauf: Fortschritt | `GET /epost/v2/matching-runs/processing/{matching_run_id}` |
| GET | `/api/v1/matching-runs/{matching_run_id}` | 🔓 | Abgleich-Lauf: Ergebnis | `GET /epost/v2/matching-runs/{matching_run_id}` |
| GET | `/api/v1/recipients` | 🔓 | Gehashte Empfängerdaten (Matching-Lookup) | `GET /epost/v2/recipients` |
| POST | `/api/v1/onboarding` | ✏️ | Onboarding von Nutzer:innen (Zugangsdaten ergänzen) | `POST /epost/onboarding` |
| GET | `/api/v1/letters` | 🔓 | Briefe im eigenen Briefkasten | `GET /epost/v2/letters` |
| GET | `/api/v1/letters/inbox/count` | 🔓 | Ungelesene Briefe (Anzahl) | `GET /epost/v2/letters/inbox/count` |
| GET | `/api/v1/letters/search` | 🔓 | Briefe suchen | `GET /epost/v2/letters/search` |
| GET | `/api/v1/letters/deleted` | 🔓 | Gelöschte Briefe | `GET /epost/v2/letters/deleted` |
| GET | `/api/v1/letters/{letter_id}` | 🔓 | Brief (einzeln) | `GET /epost/v2/letters/{letter_id}` |
| GET | `/api/v1/letters/{letter_id}/content` | 🔓 | Inhalt eines Briefs (Datei) | `GET /epost/v2/letters/{letter_id}/content` |
| GET | `/api/v1/letters/{letter_id}/thumbnail` | 🔓 | Vorschaubild eines Briefs | `GET /epost/v2/letters/{letter_id}/thumbnail` |
| POST | `/api/v1/letters/read` | ✏️ | Briefe als gelesen/ungelesen markieren | `POST /epost/v2/letters/read` |
| POST | `/api/v1/letters/{letter_id}/accept` | ✏️ | Brief annehmen | `POST /epost/v2/letters/{letter_id}/accept` |
| POST | `/api/v1/letters/{letter_id}/reject` | ✏️ | Brief ablehnen | `POST /epost/v2/letters/{letter_id}/reject` |
| PATCH | `/api/v1/letters/{letter_id}/archive` | ✏️ | Brief archivieren | `PATCH /epost/v2/letters/{letter_id}/archive` |
| POST | `/api/v1/letters/{letter_id}/restore` | ✏️ | Gelöschten Brief wiederherstellen | `POST /epost/v2/letters/{letter_id}/restore` |
| DELETE | `/api/v1/letters/{letter_id}` | ✏️🗑️ | Brief löschen | `DELETE /epost/v2/letters/{letter_id}` |
| GET | `/api/v1/signature/processes` | 🔓 | Signaturprozesse | `GET /epost/signing/processes` |
| GET | `/api/v1/signature/processes/{process_id}` | 🔓 | Signaturprozess (einzeln) | `GET /epost/signing/processes/{process_id}` |
| GET | `/api/v1/signature/processes/{process_id}/document` | 🔓 | Signiertes Dokument | `GET /epost/signing/processes/{process_id}/document` |
| POST | `/api/v1/signature/processes` | ✏️ | Dokument zum Signieren einreichen | `POST /epost/signing/processes` |
| PATCH | `/api/v1/signature/processes/{process_id}` | ✏️ | Signaturprozess ändern | `PATCH /epost/signing/processes/{process_id}` |
| PATCH | `/api/v1/signature/processes/{process_id}/participants/{participant_id}` | ✏️ | Teilnehmende:n ändern | `PATCH /epost/signing/processes/{process_id}/participants/{participant_id}` |
| GET | `/api/v1/signature/billing-companies` | 🔓 | Firmen für die Verrechnung | `GET /epost/signing/billing-companies` |
| GET | `/api/v1/signature/billing-approvals` | 🔓 | Verrechnungs-Freigaben | `GET /epost/signing/billing-allowlist` |
| POST | `/api/v1/signature/billing-approvals` | ✏️ | Verrechnungs-Freigabe hinzufügen | `POST /epost/signing/billing-allowlist` |
| DELETE | `/api/v1/signature/billing-approvals/{entry_id}` | ✏️🗑️ | Verrechnungs-Freigabe entfernen | `DELETE /epost/signing/billing-allowlist/{entry_id}` |

### Offizielle API unter Originalpfaden

Alle 206 Aufrufe der offiziellen Beschreibung stehen in `epost_api/schnittstelle.tsv` und sind mit Pfad, Parametern und
Inhalt wie in der Herstellerdoku erreichbar. Was dort nicht steht, wird nicht weitergereicht (404).

| Methode | Pfad | Zweck |
|---|---|---|
| GET | `/api/v1/original?suche=…` | Verzeichnis mit Titel, nötigen Rechten und Parametern (`methode`, `recht`, `ab`, `anzahl`) |
| wie Original | `/api/v1/original/<Originalpfad>` | Aufruf; schreibend mit `?probelauf=true` nur prüfen |

### Zusammengesetzte Abläufe (aus dem Intranet-Plugin)

| Methode | Pfad | Zugriff | Zweck |
|---|---|---|---|
| GET | `/api/v1/overview/tenants` | 🔓 | Mandanten und Firmen des Kontos |
| GET | `/api/v1/overview/inbox` | 🔓 | Posteingang mit Anzahl ungelesener Briefe |
| GET | `/api/v1/overview/deliveries` | 🔓 | Versandübersicht ohne Angaben zu Empfänger:innen |

## Besonderheiten

- Anmeldung per Password-Grant an `{base}/core/latest/token` mit `tenant_id` und `company_id`; ein API-Schlüssel
  (`X-API-KEY`) oder ein fertiges Zugriffstoken ersetzt die Anmeldung.
- Fehler des Fremdsystems: 400/422 mit Meldung, 401/403 → 401/403, 404 → 404, 429 → 429, 5xx → 502; fehlende
  Zugangsdaten → 501. Protokoll nur mit Methode, Pfad-Muster und Statuscode.

## Versionen

| Version | Datum | Änderung |
|---|---|---|
| 0.1.0 | 11.12.2026 | Erste Version: Endpunkte aus dem Intranet-Plugin übernommen (#229) |
| 0.2.0 | 17.12.2026 | **Bruch (Vertrag 2.0, #250):** alle 44 Endpunkte heissen englisch und liegen unter `/api/v1/…` (Zuordnung alt → neu: `docs/PFADE-ZUORDNUNG-2026-12.md`); alte Pfade liefern 404; Feldnamen unverändert; Endpunkt-IDs aus dem Pfad ändern sich mit |
| 0.3.0 | 23.12.2026 | Alle 206 offiziellen Aufrufe unter ihrem Originalpfad (`/api/v1/original/…`), mit Verzeichnis und Rechten je Aufruf (#330). Mandanten des Kontos, Posteingang mit Anzahl ungelesen, Versandübersicht ohne Empfängerdaten |
