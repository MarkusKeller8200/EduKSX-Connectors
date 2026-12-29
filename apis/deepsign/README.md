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

Abgleich mit der offiziellen Beschreibung vom 29.12.2026 (#79). «Erledigt» heisst: von der Beschreibung belegt und im
Code so umgesetzt. Am echten System ist noch nichts geprüft, das folgt mit #280.

| Nr | Punkt | Ergebnis | Status |
|---|---|---|---|
| Z1 | Token-Adresse und Password-Grant | Belegt: `grant_type=password` mit Service-User, `client_id` und `client_secret`. Token gilt 180 Sekunden. Eigene kostenlose Testumgebung mit eigenen Zugangsdaten (`.env.example`). Offen: Zugang der Schule | 🟢 Erledigt, Anmeldung live: Offen (#280) |
| Z2 | Feldnamen der Unterzeichnenden | Belegt: `signeeId`, `signStatus`, `signOrder`, aber unter `signeeGroups[].signees`; `signees` am Dokument ist veraltet. Die API liest die Gruppen, `signees` nur als Rückfall | 🟢 Erledigt |
| Z3 | Einheit und Nullpunkt der Position | Belegt: Punkte (72 dpi), untere linke Ecke des Felds ab der unteren linken Ecke der Seite | 🟢 Erledigt |
| Z4 | Zweiter Faktor bei AES | Belegt: MobileID oder DeepID (`requiredAuthorityService`: `ras`, `did`); beim Hinzufügen gibt es kein Mobilfeld, Deepsign klärt es mit der Person. Die API gibt keinen Dienst vor | 🟢 Erledigt, Ablauf für Eltern live: Offen (#280) |
| Z5 | Form der Kopfzeile `X-DeepSign-Signature-256` | Belegt: HMAC-SHA256 über den Rohtext, Hex ohne Präfix | 🟢 Erledigt |
| Z6 | Liefert `fileUrl` nach dem Abschluss das signierte PDF (inkl. Signaturprotokoll)? | Nicht beschrieben («Resource url of the file»). Annahme: ja | Offen (#280) |
| Z7 | Löschen unterschriebener Dokumente (Auflage 55) | Belegt: auch unterschriebene, zurückgezogene und abgelehnte, sofern `documentPolicy.canDelete`. Die API prüft das vorher (409). Offen: ob der Service-User dieses Recht hat | 🟢 Erledigt, Recht live: Offen (#280) |
| Z8 | Polling-Grenze | Belegt: `GET` beim Pollen höchstens alle 15 Minuten; ohne Grenze sind die Status-Aufrufe der Service-Signatur (`/service/…/status`). Nicht beschrieben: je Dokument oder je Konto. Annahme: je Dokument | Offen (#280) |
| Z9 | `sendMail` | Belegt: `others` = alle ausser Initiator (auch Vorgabe von Deepsign). Deepsign erinnert zudem von selbst alle 7 Tage (`sendReminderMail`) und lässt 30 Tage Zeit (`signWithin`) | 🟢 Erledigt |
| Z10 | Antwort von `GET /documents/{id}` nach dem Löschen | 404 ist als «Resource not found» beschrieben, nicht ausdrücklich für gelöschte. Annahme: 404 | Offen (#280) |

## Endpunkte

Zugriff: 🔓 lesen · 🔑 nur mit gesetztem API-Key · ✏️ schreibend (`DEEPSIGN_SCHREIBEN=1`, API-Key, `?probelauf=true`)

| Methode | Pfad | Zugriff | Zweck |
|---|---|---|---|
| GET | `/api/v1/status` | 🔓 | Version, eingerichtet ja/nein, Schalter, Aufrufzähler (ohne Geheimnisse) |
| POST | `/api/v1/documents` | ✏️ | PDF + Auftrag: Entwurf anlegen, Unterzeichnende mit Feldern, optional starten; Rückbau bei Fehler |
| GET | `/api/v1/documents` | 🔓 | Übersicht (`?status=draft|in-progress|signed|withdrawn|rejected`, `offset`, `limit`) |
| GET | `/api/v1/documents/{id}` | 🔓 | Status von Dokument und Unterzeichnenden – ohne E-Mail, ohne `documentUrl`; höchstens alle 15 Min. frisch |
| GET | `/api/v1/documents/{id}/signed` | 🔑 | Signiertes PDF (`Cache-Control: no-store`, Prüfsumme `X-Sha256`), nur bei Status «unterschrieben» |
| POST | `/api/v1/documents/{id}/start` | ✏️ | Entwurf starten – Deepsign verschickt die Einladungen |
| POST | `/api/v1/documents/{id}/remind` | ✏️ | Einladung erneut senden (alle Eingeladenen, die noch nicht unterschrieben haben, oder `?signee_id=`) |
| POST | `/api/v1/documents/{id}/withdraw` | ✏️ | Laufende Unterschrift zurückziehen (endgültig); Entwürfe stattdessen löschen |
| DELETE | `/api/v1/documents/{id}` | ✏️ + `DEEPSIGN_LOESCHEN=1` | Bei Deepsign löschen (laufende zuerst zurückziehen) |
| POST | `/api/v1/webhook` | HMAC | Benachrichtigung von Deepsign; prüft `X-DeepSign-Signature-256`, braucht keinen API-Key |
| GET | `/api/v1/events` | 🔓 | Angenommene Webhook-Ereignisse (`?seit=`, `?dokument_id=`), nur im Arbeitsspeicher |
| GET | `/plugin.json` | 🔓 | Plugin-Beschreibung für Testplattform und Intranet (#42) |

Status deutsch → Deepsign: `entwurf` draft · `zur_unterschrift` in-progress · `unterschrieben` signed ·
`zurueckgezogen` withdrawn · `abgelehnt` rejected. Unterzeichnende: `wartet` on-hold · `eingeladen` pending ·
`in_bearbeitung` in-progress · `unterschrieben` signed · `abgelehnt` rejected. Bei Zustimmenden und Gruppen mit nötiger
Anzahl (nur über die direkten Endpunkte) kommen `approved` und `obsolete` (nicht mehr nötig) unübersetzt.

### Dokument anlegen

`multipart/form-data` mit `datei` (PDF ≤ 40 MB) und `auftrag` (JSON):

```bash
curl -H "X-API-Key: $KEY" -F datei=@formular.pdf -F 'auftrag={
  "titel": "Übertrittsformular Sek Bülach – Ref. 3F2A", "referenz": "3f2a9c1e",
  "modus": "advanced", "rechtsraum": "zertes", "starten": false,
  "unterzeichnende": [
    {"email": "klp.muster@sekbuelach.example", "reihenfolge": 1,
     "position": {"seite": 2, "x": 60, "y": 95, "breite": 180, "hoehe": 50}},
    {"email": "eltern.muster@example.org", "reihenfolge": 2,
     "position": {"seite": 2, "x": 300, "y": 95, "breite": 180, "hoehe": 50}}]}' \
  "http://127.0.0.1:8083/api/v1/documents?probelauf=true"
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
curl -H "X-API-Key: $KEY" http://127.0.0.1:8083/api/v1/documents/<id>
# -> {"dokument_id": "…", "status": "zur_unterschrift", "unterzeichnende": [{"signee_id": "…", "reihenfolge": 1,
#     "status": "unterschrieben"}, …], "zwischengespeichert": false, "gelesen": "2026-12-05T08:00:00+00:00"}
curl -H "X-API-Key: $KEY" -o signiert.pdf -D - http://127.0.0.1:8083/api/v1/documents/<id>/signed
```

Die `documentUrl` von Deepsign ist ohne Anmeldung abrufbar und etwa eine Minute gültig: die API holt sie frisch,
lädt das PDF serverseitig und gibt sie nie weiter (Auflage 57).

### Webhook

Deepsign sendet `POST` mit JSON `{"eventType", "documentId", "signeeId"?, "timestamp"}` und der Kopfzeile
`X-DeepSign-Signature-256` = HMAC-SHA256 des Rohtexts mit `callbackSecret`. Die API prüft die Signatur
(zeitkonstant), merkt sich nur Ereignis, Dokument-ID, Signee-ID und Zeit und macht den Status-Zwischenspeicher des
Dokuments ungültig. Ohne `DEEPSIGN_WEBHOOK_SECRET` → 501, falsche Signatur → 401.

Im Connector-Server lautet der Pfad `/deepsign/api/v1/webhook`; auch dort gilt die Signatur statt des API-Keys (#263).
Der Connector-Server ist nur intern erreichbar: Soll Deepsign ihn direkt aufrufen statt registry (U23), braucht es
zusätzlich eine Route in `server/traefik/`, die nur diesen einen Pfad öffnet.

## Direkte Endpunkte (0.2.0, #228)

Die übrigen Endpunkte des Intranet-Plugins «DeepSign» 0.8.2 (sek-intranet, `plugins/Deepsign`), übernommen im
Rahmen «Fremd-APIs aus anderen Projekten» (11.12.2026), als Durchreiche über `shared/fremd_api.py`: gleiche Anmeldung
(Service-User, Partner-Client), gleiche Schalter (`DEEPSIGN_SCHREIBEN`, `DEEPSIGN_LOESCHEN`, API-Key,
`?probelauf=true`). Für den Ablauf «PDF zur Unterschrift» bleiben die fachlichen Endpunkte oben der Weg; die direkten
sind für Sonderfälle, Umschläge und die Testplattform. Nicht doppelt übernommen: Übersicht, Details, Hochladen,
Starten, Zurückziehen, Löschen und Erinnern (oben fachlich vorhanden). Der Service-Benutzer liegt auf
`DEEPSIGN_KONTO_URL` (Vorgabe `https://deepcloud.swiss/api/v1`).

Zugriff wie oben; 🗑️ zusätzlich `DEEPSIGN_LOESCHEN=1`, 👤 Personendaten.

| Methode | Pfad | Zugriff | Zweck | Aufruf im Fremdsystem |
|---|---|---|---|---|
| GET | `/api/v1/account` | 🔓 | Service-Benutzer (wer bin ich, Firmen) | `GET /users/me` (account) |
| GET | `/api/v1/users/me` | 🔓 | DeepSign-Benutzer (Profil, Speicher) | `GET /users/me` |
| PUT | `/api/v1/users/me` | ✏️ | DeepSign-Benutzer ändern (Ort, Zusatztext) | `PUT /users/me` |
| GET | `/api/v1/signature-levels` | 🔓 | Signaturstufen und Rechtsräume | `GET /available-modes` |
| GET | `/api/v1/users/me/identification` | 🔓 | Identifikation (MobileID, DeepID) je Stufe | `GET /users/me/available-authority-services` |
| GET | `/api/v1/users/me/seal` | 🔓 | Siegel der Firma | `GET /users/me/seals` |
| PUT | `/api/v1/documents/{document_id}` | ✏️ | Dokument ändern (nur Entwurf) | `PUT /documents/{dokument_id}` |
| GET | `/api/v1/documents/{document_id}/signees/{signeeId}` | 🔓 | Eine unterzeichnende Person | `GET /documents/{dokument_id}/signees/{signeeId}` |
| PUT | `/api/v1/documents/{document_id}/signees/{signeeId}` | ✏️ | Unterzeichnende ändern | `PUT /documents/{dokument_id}/signees/{signeeId}` |
| DELETE | `/api/v1/documents/{document_id}/signees/{signeeId}` | ✏️🗑️ | Unterzeichnende entfernen | `DELETE /documents/{dokument_id}/signees/{signeeId}` |
| PUT | `/api/v1/documents/{document_id}/groups/{signeeGroupId}` | ✏️ | Gruppe: nötige Unterschriften | `PUT /documents/{dokument_id}/signee-groups/{signeeGroupId}` |
| PUT | `/api/v1/documents/{document_id}/groups/{signeeGroupId}/files/{fileId}/signature-fields/{signatureSlot}` | ✏️ | Gruppe: Unterschriftsfeld in einer Datei | `PUT /documents/{dokument_id}/signee-groups/{signeeGroupId}/files/{fileId}/signature-slots/{signatureSlot}` |
| PUT | `/api/v1/documents/{document_id}/groups/order` | ✏️ | Gruppen: Reihenfolge | `PUT /documents/{dokument_id}/signee-groups/order` |
| GET | `/api/v1/documents/{document_id}/signing-order` | 🔓 | Reihenfolge (Info) | `GET /documents/{dokument_id}/sign-order` |
| PUT | `/api/v1/documents/{document_id}/signing-order` | ✏️ | Reihenfolge festlegen | `PUT /documents/{dokument_id}/sign-order` |
| DELETE | `/api/v1/documents/{document_id}/signing-order` | ✏️🗑️ | Reihenfolge aufheben (alle gleichzeitig) | `DELETE /documents/{dokument_id}/sign-order` |
| PUT | `/api/v1/documents/{document_id}/signing-order/{signOrderType}` | ✏️ | Absender:in zuerst oder zuletzt | `PUT /documents/{dokument_id}/sign-order/{signOrderType}` |
| PUT | `/api/v1/documents/{document_id}/observers/{observerId}` | ✏️ | Beobachtende ändern | `PUT /documents/{dokument_id}/observers/{observerId}` |
| DELETE | `/api/v1/documents/{document_id}/observers/{observerId}` | ✏️🗑️ | Beobachtende entfernen | `DELETE /documents/{dokument_id}/observers/{observerId}` |
| GET | `/api/v1/documents/{document_id}/files/{fileId}` | 🔓 | Eine Datei des Dokuments (Download-Link) | `GET /documents/{dokument_id}/files/{fileId}` |
| PUT | `/api/v1/documents/{document_id}/files/{fileId}` | ✏️ | Datei umbenennen | `PUT /documents/{dokument_id}/files/{fileId}` |
| DELETE | `/api/v1/documents/{document_id}/files/{fileId}` | ✏️🗑️ | Datei entfernen (Umschlag) | `DELETE /documents/{dokument_id}/files/{fileId}` |
| PUT | `/api/v1/documents/{document_id}/files/order` | ✏️ | Dateien: Reihenfolge | `PUT /documents/{dokument_id}/files/order` |
| PUT | `/api/v1/documents/{document_id}/attachments/{attachmentId}` | ✏️ | Anhang umbenennen | `PUT /documents/{dokument_id}/attachments/{attachmentId}` |
| DELETE | `/api/v1/documents/{document_id}/attachments/{attachmentId}` | ✏️🗑️ | Anhang entfernen | `DELETE /documents/{dokument_id}/attachments/{attachmentId}` |
| PUT | `/api/v1/documents/{document_id}/attachments/order` | ✏️ | Anhänge: Reihenfolge | `PUT /documents/{dokument_id}/attachments/order` |
| POST | `/api/v1/users/me/signature/preview` | 🔓 | Vorschau der eigenen Unterschrift | `POST /users/me/signature/preview` |
| POST | `/api/v1/users/me/signature-image` | ✏️ | Eigene Unterschrift (Bild) hochladen | `POST /users/me/autograph` |
| DELETE | `/api/v1/users/me/signature-image` | ✏️🗑️ | Eigene Unterschrift (Bild) löschen | `DELETE /users/me/autograph` |
| POST | `/api/v1/service/hash/sign` | ✏️ | Hash unterschreiben (ohne Dokument) | `POST /service/hash/sign` |
| POST | `/api/v1/service/hash/seal` | ✏️ | Hash versiegeln | `POST /service/hash/seal` |
| POST | `/api/v1/service/file/sign` | ✏️ | Datei selbst unterschreiben (Service) | `POST /service/file/sign` |
| POST | `/api/v1/service/file/seal` | ✏️ | Datei versiegeln (Firmensiegel) | `POST /service/file/seal` |
| POST | `/api/v1/service/file/seal/xml` | ✏️ | XML versiegeln (XAdES) | `POST /service/file/seal/xml` |
| GET | `/api/v1/documents/{document_id}/signees` | 🔓 | Unterzeichnende eines Dokuments | `GET /documents/{dokument_id}/signees` |
| POST | `/api/v1/documents/{document_id}/signees` | ✏️ | Unterzeichnende hinzufügen | `POST /documents/{dokument_id}/signees` |
| POST | `/api/v1/documents/{document_id}/observers` | ✏️ | Beobachtende hinzufügen | `POST /documents/{dokument_id}/observers` |
| POST | `/api/v1/documents/{document_id}/files` | ✏️ | Datei hinzufügen (Umschlag) | `POST /documents/{dokument_id}/files` |
| POST | `/api/v1/documents/{document_id}/edit-link` | ✏️ | Link zum Bearbeiten in DeepSign (5 Minuten) | `POST /documents/{dokument_id}/document-access-url` |
| GET | `/api/v1/documents/{document_id}/attachments` | 🔓 | Anhänge eines Dokuments | `GET /documents/{dokument_id}/attachments` |
| POST | `/api/v1/documents/{document_id}/attachments` | ✏️ | Anhang hinzufügen | `POST /documents/{dokument_id}/attachments` |
| POST | `/api/v1/documents/file/validate-fields` | 🔓 | PDF auf Unterschriftsfelder prüfen | `POST /documents/file/scan-predefined` |
| POST | `/api/v1/documents/from-deepbox` | ✏️ | Dokument aus DeepBox übernehmen | `POST /documents/deepbox` |
| GET | `/api/v1/service/hash/{hashKey}/status` | 🔓 | Hash: Status | `GET /service/hash/{hashKey}/status` |
| GET | `/api/v1/service/file/{fileKey}/status` | 🔓 | Datei-Unterschrift: Status | `GET /service/file/{fileKey}/status` |
| GET | `/api/v1/service/file/{fileKey}/download` | 🔓 | Unterschriebene Datei herunterladen (Service) | `GET /service/file/{fileKey}/download` |
| GET | `/api/v1/documents/{document_id}/attachments/{attachmentId}/download-link` | 🔓 | Anhang: Download-Link | `GET /documents/{dokument_id}/attachments/{attachmentId}/download-url` |

### Offizielle API unter Originalpfaden

Alle 53 Aufrufe der offiziellen Beschreibung stehen in `deepsign_api/schnittstelle.tsv` und sind mit Pfad, Parametern und
Inhalt wie in der Herstellerdoku erreichbar. Was dort nicht steht, wird nicht weitergereicht (404).

| Methode | Pfad | Zweck |
|---|---|---|
| GET | `/api/v1/original?suche=…` | Verzeichnis mit Titel, nötigen Rechten und Parametern (`methode`, `recht`, `ab`, `anzahl`) |
| wie Original | `/api/v1/original/<Originalpfad>` | Aufruf; schreibend mit `?probelauf=true` nur prüfen |

### Zusammengesetzte Abläufe (aus dem Intranet-Plugin)

| Methode | Pfad | Zugriff | Zweck |
|---|---|---|---|
| POST | `/api/v1/documents/prepare` | ✏️ | PDF als Entwurf hochladen und Link zur DeepSign-Seite holen |
| GET | `/api/v1/service-user/link` | 🔓 | Link, um in DeepAdmin einen Service-Benutzer zu erstellen |
| GET | `/api/v1/overview/signature-options` | 🔓 | Signaturstufen, Identifikation und Siegel, lesbar zusammengestellt |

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
uvicorn deepsign_api.app:app --port 8083 --no-access-log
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
| `GET /documents/{id}` | Status, Unterzeichnende (`signeeGroups`), Rechte (`documentPolicy`), `files[].fileUrl` |
| `GET files[].fileUrl` (früher `documentUrl`, ohne Anmeldung) | PDF herunterladen |
| `GET /overview` | Übersicht |
| `POST /documents/{id}/signees/{signeeId}/resend-invitation` | Erinnern |
| `PUT /documents/{id}/withdraw` | Zurückziehen |
| `DELETE /documents/{id}` | Löschen |

Quelle: <https://apidocs.deepcloud.swiss/deepsign/intro/> und <https://apidocs.deepcloud.swiss/app/deep-sign-api/> (abgerufen
2026-12-29).

## Versionen

| Version | Datum | Änderung |
|---|---|---|
| 0.6.0 | 2026-12-29 | Abgleich mit der offiziellen Beschreibung (#79, Z1–Z10): Unterzeichnende aus `signeeGroups`; Löschen und Zurückziehen prüfen vorher `documentPolicy` (409); Entwürfe lassen sich nicht mehr zurückziehen, nur löschen; Erinnern nur an Eingeladene; 403 von Deepsign ist kein Anmeldefehler mehr (400 statt 401); Link für den Service-Benutzer auf `admin.deepcloud.swiss`. Nicht live geprüft |
| 0.5.1 | 2026-12-25 | Webhook wird auch im Connector-Server unter `/deepsign/api/v1/webhook` angenommen; vorher verlangte er dort den API-Key (#263) |
| 0.5.0 | 2026-12-23 | Alle 53 offiziellen Aufrufe unter ihrem Originalpfad (`/api/v1/original/…`), mit Verzeichnis und Rechten je Aufruf (#330). Entwurf auf der DeepSign-Seite vorbereiten, Nachricht und Beobachtende, Stufe `timestamp`; Unterschriftsfelder je Datei (`fileSignatureFields`) und PDF über `files[].fileUrl` wie im Intranet-Plugin. **Anpassen:** `position.y` zählt ab dem unteren Rand |
| 0.4.0 | 2026-12-23 | Zugang und Rechte je Person im öffentlichen Dienst; Starten, Erinnern und Anlegen mit `starten` brauchen dort das Recht «Versand» (#317) |
| 0.3.1 | 2026-12-22 | Aufrufe an das Fremdsystem nur noch an öffentliche HTTPS-Ziele (`shared/ausgehend.py`, Ausnahmen mit `CONNECTORS_INTERNE_ZIELE`, #298); gilt auch für die `documentUrl` aus der Antwort |
| 0.3.0 | 2026-12-17 | **Bruch (Vertrag 2.0, #250):** alle 58 Endpunkte heissen englisch und liegen unter `/api/v1/…` (Zuordnung alt → neu: `docs/PFADE-ZUORDNUNG-2026-12.md`); alte Pfade liefern 404; Feldnamen unverändert; Endpunkt-IDs aus dem Pfad ändern sich mit |
| 0.2.0 | 2026-12-11 | Alle übrigen Endpunkte des Intranet-Plugins 0.8.2 als direkte Endpunkte (47, #228); Tests gegen nachgebautes Deepsign, nicht live |
| 0.1.0 | 2026-12-05 | Neue API nach öffentlicher Doku: Dokument anlegen (Unterzeichnende, Felder, Rückbau), starten, Status mit 15-Minuten-Zwischenspeicher, signiertes PDF, erinnern, zurückziehen, löschen (`DEEPSIGN_LOESCHEN`), Webhook mit HMAC; Plugin-Beschreibung (#42); Tests gegen nachgebautes Deepsign, nicht live |
