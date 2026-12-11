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
- Vorgabe ist die **Testumgebung** der Post (`https://api-test.klara-epost.tech`). Produktion erst nach Vertrag mit
  der Post und Klärung nach IDG.
- Versand an Personen zusätzlich hinter `EPOST_VERSAND=1` (Mitteilungen nur nach Freigabe mit genanntem
  Testempfänger, AGENTS.md); die Versand-Endpunkte sind «geplant» (multipart `metadata` + `files`, Aufbau mit der
  Post zu bestätigen).

## Einrichten

1. Konto auf `test.klara-epost.tech` registrieren und das Widget «eLetter: Versand» aktivieren.
2. `.env.example` nach `.env` kopieren, `EPOST_BENUTZER`, `EPOST_PASSWORT`, `EPOST_MANDANT`, `EPOST_FIRMA` (oder
   `EPOST_API_SCHLUESSEL`) und `EPOST_API_KEY` setzen.
3. `uvicorn epost_api.app:app --port 8088`, dann `GET /status` und `GET /briefe/posteingang/anzahl`.

## Endpunkte

Zugriff: 🔓 lesen · ✏️ schreibend (`EPOST_SCHREIBEN=1`, API-Key, `?probelauf=true`) · 🗑️ zusätzlich
`EPOST_LOESCHEN=1` · ⏳ geplant · 👤 liefert Personendaten. Jeder Aufruf braucht `X-API-Key`, sobald `EPOST_API_KEY`
gesetzt ist. Parameter heissen wie im Fremdsystem; Antworten kommen unverändert zurück.

| Methode | Pfad | Zugriff | Zweck | Aufruf im Fremdsystem |
|---|---|---|---|---|
| GET | `/status` | 🔓 | Version, eingerichtet ja/nein, Schalter, Aufrufzähler (ohne Geheimnisse) | – |
| POST | `/versand` | ⏳ | Versand erstellen (eLetter, E-Mail, SMS, Brief) | `POST /epost/v2/deliveries` |
| POST | `/versand-synchron` | ⏳ | Versand erstellen (synchron, mit Status) | `POST /epost/v2/synchronous-deliveries` |
| POST | `/versand-einzeldokument` | ⏳ | Einzelnes Dokument versenden | `POST /epost/v2/single-file-deliveries` |
| GET | `/versand/{delivery_id}/status` | 🔓 | Status eines Versands | `GET /epost/v2/deliveries/{delivery_id}/status` |
| GET | `/iletters/{iletter_id}/antwortdateien/{response_file_id}/inhalt` | 🔓 | Antwortdatei zu einem iLetter | `GET /epost/v2/iletters/{iletter_id}/response-files/{response_file_id}/content` |
| GET | `/versand/monitoring` | 🔓 | Versandübersicht (Monitoring) | `GET /epost/deliveries/monitoring` |
| POST | `/vorschau/versandkanaele` | ✏️ | Vorschau Versandkanäle (ohne Versand) | `POST /epost/preview/delivery-channels` |
| GET | `/vorschau/versandkanaele/{preview_id}/status` | 🔓 | Ergebnis Vorschau Versandkanäle | `GET /epost/preview/delivery-channels/{preview_id}/status` |
| POST | `/vorschau/preise` | ✏️ | Vorschau Preise (ohne Versand) | `POST /epost/preview/delivery-prices` |
| GET | `/vorschau/preise/{preview_id}/status` | 🔓 | Ergebnis Vorschau Preise | `GET /epost/preview/delivery-prices/{preview_id}/status` |
| POST | `/abgleich-standard` | ✏️ | Identitätsabgleich (Standard) | `POST /epost/v2/standard-matchings` |
| POST | `/abgleich-laeufe-standard` | ✏️ | Abgleich-Lauf starten (Standard) | `POST /epost/v2/standard-matching-runs` |
| GET | `/abgleich-laeufe-standard/fortschritt/{matching_run_id}` | 🔓 | Abgleich-Lauf: Fortschritt (Standard) | `GET /epost/v2/standard-matching-runs/processing/{matching_run_id}` |
| GET | `/abgleich-laeufe-standard/{matching_run_id}` | 🔓 | Abgleich-Lauf: Ergebnis (Standard) | `GET /epost/v2/standard-matching-runs/{matching_run_id}` |
| POST | `/abgleich` | ✏️ | Identitätsabgleich (mit Rückmeldung je Empfänger) | `POST /epost/v2/matchings` |
| POST | `/abgleich-laeufe` | ✏️ | Abgleich-Lauf starten (mit Rückmeldung) | `POST /epost/v2/matching-runs` |
| GET | `/abgleich-laeufe/fortschritt/{matching_run_id}` | 🔓 | Abgleich-Lauf: Fortschritt | `GET /epost/v2/matching-runs/processing/{matching_run_id}` |
| GET | `/abgleich-laeufe/{matching_run_id}` | 🔓 | Abgleich-Lauf: Ergebnis | `GET /epost/v2/matching-runs/{matching_run_id}` |
| GET | `/empfaenger` | 🔓 | Gehashte Empfängerdaten (Matching-Lookup) | `GET /epost/v2/recipients` |
| POST | `/onboarding` | ✏️ | Onboarding von Nutzer:innen (Zugangsdaten ergänzen) | `POST /epost/onboarding` |
| GET | `/briefe` | 🔓 | Briefe im eigenen Briefkasten | `GET /epost/v2/letters` |
| GET | `/briefe/posteingang/anzahl` | 🔓 | Ungelesene Briefe (Anzahl) | `GET /epost/v2/letters/inbox/count` |
| GET | `/briefe/suche` | 🔓 | Briefe suchen | `GET /epost/v2/letters/search` |
| GET | `/briefe/geloescht` | 🔓 | Gelöschte Briefe | `GET /epost/v2/letters/deleted` |
| GET | `/briefe/{letter_id}` | 🔓 | Brief (einzeln) | `GET /epost/v2/letters/{letter_id}` |
| GET | `/briefe/{letter_id}/inhalt` | 🔓 | Inhalt eines Briefs (Datei) | `GET /epost/v2/letters/{letter_id}/content` |
| GET | `/briefe/{letter_id}/vorschaubild` | 🔓 | Vorschaubild eines Briefs | `GET /epost/v2/letters/{letter_id}/thumbnail` |
| POST | `/briefe/gelesen` | ✏️ | Briefe als gelesen/ungelesen markieren | `POST /epost/v2/letters/read` |
| POST | `/briefe/{letter_id}/annehmen` | ✏️ | Brief annehmen | `POST /epost/v2/letters/{letter_id}/accept` |
| POST | `/briefe/{letter_id}/ablehnen` | ✏️ | Brief ablehnen | `POST /epost/v2/letters/{letter_id}/reject` |
| PATCH | `/briefe/{letter_id}/archivieren` | ✏️ | Brief archivieren | `PATCH /epost/v2/letters/{letter_id}/archive` |
| POST | `/briefe/{letter_id}/wiederherstellen` | ✏️ | Gelöschten Brief wiederherstellen | `POST /epost/v2/letters/{letter_id}/restore` |
| DELETE | `/briefe/{letter_id}` | ✏️🗑️ | Brief löschen | `DELETE /epost/v2/letters/{letter_id}` |
| GET | `/signatur/prozesse` | 🔓 | Signaturprozesse | `GET /epost/signing/processes` |
| GET | `/signatur/prozesse/{process_id}` | 🔓 | Signaturprozess (einzeln) | `GET /epost/signing/processes/{process_id}` |
| GET | `/signatur/prozesse/{process_id}/dokument` | 🔓 | Signiertes Dokument | `GET /epost/signing/processes/{process_id}/document` |
| POST | `/signatur/prozesse` | ✏️ | Dokument zum Signieren einreichen | `POST /epost/signing/processes` |
| PATCH | `/signatur/prozesse/{process_id}` | ✏️ | Signaturprozess ändern | `PATCH /epost/signing/processes/{process_id}` |
| PATCH | `/signatur/prozesse/{process_id}/teilnehmende/{participant_id}` | ✏️ | Teilnehmende:n ändern | `PATCH /epost/signing/processes/{process_id}/participants/{participant_id}` |
| GET | `/signatur/verrechnung-firmen` | 🔓 | Firmen für die Verrechnung | `GET /epost/signing/billing-companies` |
| GET | `/signatur/verrechnung-freigaben` | 🔓 | Verrechnungs-Freigaben | `GET /epost/signing/billing-allowlist` |
| POST | `/signatur/verrechnung-freigaben` | ✏️ | Verrechnungs-Freigabe hinzufügen | `POST /epost/signing/billing-allowlist` |
| DELETE | `/signatur/verrechnung-freigaben/{entry_id}` | ✏️🗑️ | Verrechnungs-Freigabe entfernen | `DELETE /epost/signing/billing-allowlist/{entry_id}` |

## Besonderheiten

- Anmeldung per Password-Grant an `{base}/core/latest/token` mit `tenant_id` und `company_id`; ein API-Schlüssel
  (`X-API-KEY`) oder ein fertiges Zugriffstoken ersetzt die Anmeldung.
- Fehler des Fremdsystems: 400/422 mit Meldung, 401/403 → 401/403, 404 → 404, 429 → 429, 5xx → 502; fehlende
  Zugangsdaten → 501. Protokoll nur mit Methode, Pfad-Muster und Statuscode.

## Versionen

| Version | Datum | Änderung |
|---|---|---|
| 0.1.0 | 11.12.2026 | Erste Version: Endpunkte aus dem Intranet-Plugin übernommen (#229) |
