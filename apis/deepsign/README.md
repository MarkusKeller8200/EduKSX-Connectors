# Deepsign-API

Digitale Unterschriften über **Deepsign** (DeepCloud AG, Hosting Schweiz) für registry und weitere EduKSX-Module.
Erster Einsatz: Übertrittsformular Primar → Sek, das die Klassenlehrperson der 6. Klasse mit den Eltern ausfüllt
und über Deepsign von KLP und Eltern fortgeschritten unterschreiben lässt (Entscheide U18–U25 im Projekt
EduKSX-Registry). Signaturstufe **AES** (`signatureMode` advanced), Rechtsraum **ZertES**.

Version und Stand: siehe `api.json` und [Versionen](#versionen). **Nach der öffentlichen Doku gebaut, nicht live
geprüft** – Tests laufen nur gegen ein nachgebautes Deepsign.

## Stand

- Alle Endpunkte gebaut und gegen ein Fake getestet (`tests/test_api.py`, ohne Netzwerk, ohne Mails/SMS).
- Kein Aufruf gegen das echte Deepsign. Erster Live-Test nur mit einem eigenen Service-User bzw. Testkonto,
  Test-Postfächern und erfundenen PDFs (Datenschutz-Auflagen 52–81, Projekt Registry).
- Echtbetrieb erst nach DSFA/Vorabkontrolle und Vertrag mit DeepCloud (§ 25 IDV).

### ZU PRÜFEN (mit DeepCloud bzw. am Testkonto)

| Nr | Punkt | Annahme im Code |
|---|---|---|
| Z1 | Token-Adresse und Password-Grant für das Konto der Sek Bülach (Partner-Client, Service-User) | `https://deepcloud.swiss/auth/realms/sso/protocol/openid-connect/token`, `grant_type=password` (Doku) |
| Z2 | Feldnamen der Unterzeichnenden in `GET /documents/{id}` (Beispiel der Doku zeigt leere Liste) | `signeeId`, `signStatus`, `signOrder` wie in den Antworten von `POST …/signees` |
| Z3 | Einheit und Nullpunkt von `autographPosition` (x, y, width, height) | unverändert durchgereicht; Werte am Formular ausprobieren |
| Z4 | Zweiter Faktor bei AES: Mobilnummer der Unterzeichnenden – die Doku nennt beim Hinzufügen kein Feld (`phoneNumber` nur bei Hash Sign) | **kein** Mobilfeld; Deepsign klärt den zweiten Faktor mit der unterzeichnenden Person |
| Z5 | Form der Kopfzeile `X-DeepSign-Signature-256` (Hex, Base64, Präfix?) | HMAC-SHA256 als Hex, Präfix `sha256=` wird toleriert |
| Z6 | Liefert `documentUrl` nach dem Abschluss das signierte PDF (inkl. Signaturprotokoll)? | ja |
| Z7 | Löschen signierter Dokumente (Doku: nur Entwurf und zurückgezogen; Auflage 55 verlangt aktives Löschen nach Abholung) | API versucht es; lehnt Deepsign ab, kommt 400 mit Meldung – sonst löscht Deepsign nach 14 Tagen selbst |
| Z8 | Polling-Grenze: gilt «GET höchstens alle 15 Minuten» je Dokument oder je Konto; welches sind die «Status-Endpunkte» ohne Grenze? | Zwischenspeicher je Dokument, 15 Minuten (`DEEPSIGN_POLL_MINUTEN`); Schreiben, Webhook und PDF-Abruf lesen frisch |
| Z9 | `sendMail`: Einladungen durch Deepsign an alle ausser Initiator | `others` (`DEEPSIGN_MAIL`) |
| Z10 | Antwort von `GET /documents/{id}` nach dem Löschen | 404 |

## Endpunkte

Zugriff: 🔓 lesen · 🔑 nur mit gesetztem API-Key · ✏️ schreibend (`DEEPSIGN_SCHREIBEN=1`, API-Key, `?probelauf=true`)

| Methode | Pfad | Zugriff | Zweck |
|---|---|---|---|
| GET | `/status` | 🔓 | Version, eingerichtet ja/nein, Schalter, Aufrufzähler (ohne Geheimnisse) |
| POST | `/dokumente` | ✏️ | PDF + Auftrag: Entwurf anlegen, Unterzeichnende mit Feldern, optional starten; Rückbau bei Fehler |
| GET | `/dokumente` | 🔓 | Übersicht (`?status=draft|in-progress|signed|withdrawn|rejected`, `offset`, `limit`) |
| GET | `/dokumente/{id}` | 🔓 | Status von Dokument und Unterzeichnenden – ohne E-Mail, ohne `documentUrl`; höchstens alle 15 Min. frisch |
| GET | `/dokumente/{id}/signiert` | 🔑 | Signiertes PDF (`Cache-Control: no-store`, Prüfsumme `X-Sha256`), nur bei Status «unterschrieben» |
| POST | `/dokumente/{id}/starten` | ✏️ | Entwurf starten – Deepsign verschickt die Einladungen |
| POST | `/dokumente/{id}/erinnern` | ✏️ | Einladung erneut senden (alle Offenen oder `?signee_id=`) |
| POST | `/dokumente/{id}/zurueckziehen` | ✏️ | Laufende Unterschrift zurückziehen (endgültig) |
| DELETE | `/dokumente/{id}` | ✏️ + `DEEPSIGN_LOESCHEN=1` | Bei Deepsign löschen (laufende zuerst zurückziehen) |
| POST | `/webhook` | HMAC | Benachrichtigung von Deepsign; prüft `X-DeepSign-Signature-256`, braucht keinen API-Key |
| GET | `/ereignisse` | 🔓 | Angenommene Webhook-Ereignisse (`?seit=`, `?dokument_id=`), nur im Arbeitsspeicher |
| GET | `/plugin.json` | 🔓 | Plugin-Beschreibung für Testplattform und Intranet (#42) |

Status deutsch → Deepsign: `entwurf` draft · `zur_unterschrift` in-progress · `unterschrieben` signed ·
`zurueckgezogen` withdrawn · `abgelehnt` rejected. Unterzeichnende: `wartet` on-hold · `eingeladen` pending ·
`in_bearbeitung` in-progress · `unterschrieben` signed · `abgelehnt` rejected.

### Dokument anlegen

`multipart/form-data` mit `datei` (PDF ≤ 40 MB) und `auftrag` (JSON):

```bash
curl -H "X-API-Key: $KEY" -F datei=@formular.pdf -F 'auftrag={
  "titel": "Übertrittsformular Sek Bülach – Ref. 3F2A", "referenz": "3f2a9c1e",
  "modus": "advanced", "rechtsraum": "zertes", "starten": false,
  "unterzeichnende": [
    {"email": "klp.muster@sekbuelach.example", "reihenfolge": 1,
     "position": {"seite": 2, "x": 60, "y": 700, "breite": 180, "hoehe": 50}},
    {"email": "eltern.muster@example.org", "reihenfolge": 2,
     "position": {"seite": 2, "x": 300, "y": 700, "breite": 180, "hoehe": 50}}]}' \
  "http://127.0.0.1:8083/dokumente?probelauf=true"
# -> {"probelauf": true, "dateiname": "Übertrittsformular Sek Bülach – Ref. 3F2A.pdf", "sha256": "…",
#     "unterzeichnende": [{"nr": 1, "reihenfolge": 1, "position": true}, …], "aufrufe": [...]}
```

- **Vor dem Senden geprüft** (400, nichts geht an Deepsign): PDF-Kopf, Grösse, Titel neutral (kein `@`, keine
  AHV-Nummer), E-Mail gültig und nicht doppelt, Webhook nur `https` und nur mit `DEEPSIGN_WEBHOOK_SECRET`.
  Modellfehler (422) nennen nur Ort und Art, nie die eingegebenen Werte.
- **Reihenfolge** (`signOrder`): kleinere zuerst, gleiche parallel – z. B. KLP 1, Eltern 2.
- **Antwort** (201): `dokument_id`, `unterzeichnende` mit `nr` (Position in der Eingabe) und `signee_id`, `schritte`
  und `vollstaendig` – ohne E-Mail-Adressen. Scheitert ein Unterzeichnender, wird der Entwurf bei Deepsign wieder
  gelöscht (`rueckbau_entwurf_geloescht`) und es kommt 409.
- Mit `"starten": true` wird gleich gestartet und danach kontrolliert (`zur_unterschrift`).
- **Webhook:** `webhook_url` im Auftrag oder `DEEPSIGN_WEBHOOK_URL` → `callbackUrl`, `callbackSecret`,
  `callbackEventTypes` (`signee-completed`, `document-completed`). Entscheid U23: direkt an registry
  (`/webhooks/deepsign/{token}`), dazu Polling als Absicherung. Deepsign wiederholt fehlgeschlagene Webhooks nicht.

### Status und signiertes PDF

```bash
curl -H "X-API-Key: $KEY" http://127.0.0.1:8083/dokumente/<id>
# -> {"dokument_id": "…", "status": "zur_unterschrift", "unterzeichnende": [{"signee_id": "…", "reihenfolge": 1,
#     "status": "unterschrieben"}, …], "zwischengespeichert": false, "gelesen": "2026-12-05T08:00:00+00:00"}
curl -H "X-API-Key: $KEY" -o signiert.pdf -D - http://127.0.0.1:8083/dokumente/<id>/signiert
```

Die `documentUrl` von Deepsign ist ohne Anmeldung abrufbar und etwa eine Minute gültig: die API holt sie frisch,
lädt das PDF serverseitig und gibt sie nie weiter (Auflage 57).

### Webhook

Deepsign sendet `POST` mit JSON `{"eventType", "documentId", "signeeId"?, "timestamp"}` und der Kopfzeile
`X-DeepSign-Signature-256` = HMAC-SHA256 des Rohtexts mit `callbackSecret`. Die API prüft die Signatur
(zeitkonstant), merkt sich nur Ereignis, Dokument-ID, Signee-ID und Zeit und macht den Status-Zwischenspeicher des
Dokuments ungültig. Ohne `DEEPSIGN_WEBHOOK_SECRET` → 501, falsche Signatur → 401.

## Konfiguration

Vorlage `.env.example` → `.env` (nie einchecken). Die Zugangsdaten trägt der Projektverantwortliche selbst ein.

| Variable | Standard | Bedeutung |
|---|---|---|
| `DEEPSIGN_BASE_URL` | `https://api.sign.deepbox.swiss/api/v1` | Basis der Deepsign-API |
| `DEEPSIGN_TOKEN_URL` | DeepCloud-Keycloak (Z1) | Token-Adresse |
| `DEEPSIGN_CLIENT_ID`, `DEEPSIGN_CLIENT_SECRET` | – | Partner-Client |
| `DEEPSIGN_BENUTZER`, `DEEPSIGN_PASSWORT` | – | Service-User der Schule (Password-Grant) |
| `DEEPSIGN_API_KEY` | – | Schutz der eigenen API (`X-API-Key`), Pflicht zum Schreiben und für signierte PDFs |
| `DEEPSIGN_SCHREIBEN` | `0` | an Deepsign schreiben (anlegen, starten, erinnern, zurückziehen) |
| `DEEPSIGN_LOESCHEN` | `0` | zusätzlich löschen erlauben |
| `DEEPSIGN_ABSENDER` | `Sekundarschule Bülach` | `initiatorAliasName` in den Einladungen |
| `DEEPSIGN_MAIL` | `others` | `sendMail` (all, others, none) |
| `DEEPSIGN_WEBHOOK_URL`, `DEEPSIGN_WEBHOOK_SECRET` | – | Webhook-Vorgabe und HMAC-Geheimnis |
| `DEEPSIGN_POLL_MINUTEN` | `15` | Status höchstens so oft bei Deepsign lesen |
| `DEEPSIGN_TIMEOUT` | `60` | Sekunden |

Das Token lebt nur im Arbeitsspeicher und wird bei 401 einmal erneuert.

## Datenschutz

- **Daten an Deepsign:** das PDF und die E-Mail-Adressen der Unterzeichnenden. Titel und Dateiname neutral
  («Übertrittsformular Sek Bülach – Ref. …»), keine Kindernamen, keine AHV-Nummer (wird geprüft), keine Beobachter.
- **Antworten der API** enthalten keine E-Mail-Adressen und keine `documentUrl`; Fehlermeldungen nennen keine
  Eingabewerte.
- **Protokoll:** nur Methode, Pfad mit Dokument-/Signee-ID und Statuscode. Keine Namen, E-Mail-Adressen,
  Mobilnummern, Inhalte, Token oder `documentUrl` – auch das URL-Protokoll von httpx ist auf Warnungen gedrosselt.
  Webhooks werden ohne Inhalt protokolliert. Ein Test prüft das.
- **Signiertes PDF:** nur mit API-Key, `Cache-Control: no-store`, Prüfsumme in `X-Sha256`; die API speichert es
  nicht. Ablage (verschlüsselt) und Fristen liegen bei registry.
- **Aufbewahrung bei Deepsign** (ab letzter Statusänderung): Entwürfe 7 Tage; offene werden nach 30 Tagen
  zurückgezogen; unterschriebene, zurückgezogene und abgelehnte nach 14 Tagen gelöscht → registry holt das PDF
  rechtzeitig und löscht bzw. zieht danach aktiv zurück (Z7).
- Echtbetrieb gesperrt bis DSFA/Vorabkontrolle und Vertrag mit DeepCloud; in Tests nur erfundene Daten.

## Fehler

Wie [docs/konventionen.md](../../docs/konventionen.md): 400 Eingabe ungültig bzw. von Deepsign abgelehnt, 401 API-Key
falsch bzw. Anmeldung bei Deepsign fehlgeschlagen bzw. Webhook-Signatur falsch, 403 Schreiben/Löschen aus oder
API-Key fehlt, 404 bei Deepsign nicht gefunden, 409 falscher Status bzw. Kontrolle nach dem Schreiben gescheitert,
422 Auftrag ungültig, 429 Polling-Grenze von Deepsign (`Retry-After`), 501 nicht eingerichtet, 502 Deepsign-Fehler.

## Lokal starten

```bash
cd apis/deepsign
pip install -r requirements.txt
cp .env.example .env        # Werte eintragen, DEEPSIGN_SCHREIBEN=0 lassen
uvicorn deepsign_api.app:app --port 8083
python3 -m pytest -q        # bzw. aus dem Repo: python3 pruefen.py deepsign
```

`start-testplattform.command`/`.bat` startet die API mit (Port 8083).

## Verwendete Aufrufe von Deepsign

| Aufruf | Wofür |
|---|---|
| `POST {TOKEN_URL}` (`grant_type=password`) | Zugriffstoken |
| `POST /documents/file` | PDF + `data` (Absender, Modus, Rechtsraum, Mailversand, Webhook) → Entwurf |
| `POST /documents/{id}/signees` | Unterzeichnende mit `signOrder` und `autographPosition` |
| `PUT /documents/{id}/start` | Starten |
| `GET /documents/{id}` | Status, Unterzeichnende, `documentUrl` |
| `GET documentUrl` (ohne Anmeldung) | PDF herunterladen |
| `GET /overview` | Übersicht |
| `POST /documents/{id}/signees/{signeeId}/resend-invitation` | Erinnern |
| `PUT /documents/{id}/withdraw` | Zurückziehen |
| `DELETE /documents/{id}` | Löschen |

Quelle: <https://apidocs.deepcloud.swiss/deepsign-api-docs/index.html> (abgerufen 2026-12-05).

## Versionen

| Version | Datum | Änderung |
|---|---|---|
| 0.1.0 | 2026-12-05 | Neue API nach öffentlicher Doku: Dokument anlegen (Unterzeichnende, Felder, Rückbau), starten, Status mit 15-Minuten-Zwischenspeicher, signiertes PDF, erinnern, zurückziehen, löschen (`DEEPSIGN_LOESCHEN`), Webhook mit HMAC; Plugin-Beschreibung (#42); Tests gegen nachgebautes Deepsign, nicht live |
