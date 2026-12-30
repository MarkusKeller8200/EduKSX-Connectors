# Öffentlicher Service – Anleitung

`server/dienst` stellt alle APIs aus `apis/` hinter einer Anmeldung bereit. Eine Person meldet sich mit dem eigenen
Konto am Fremdsystem an und arbeitet danach mit einem Sitzungstoken. Gespeichert wird nichts. Hintergründe und offene
Entscheide: [KONZEPT-OEFFENTLICHER-SERVICE.md](KONZEPT-OEFFENTLICHER-SERVICE.md).

## Lokal starten

### Mit Docker

Nötig ist ein laufendes Docker (z. B. Docker Desktop), unter Windows dazu Git für Windows (bringt die Git Bash mit). Kein Python.

| System | Datei |
|---|---|
| Windows | `start-docker.bat` doppelklicken |
| macOS | `start-docker.command` (beim ersten Mal: Rechtsklick → Öffnen) |
| Linux | `./start-docker.command` |

Die Datei baut das Image `eduksx-connectors:lokal`, startet den Container `eduksx-connectors` und öffnet <http://localhost:8096>. Nach einer Änderung
am Code die Datei erneut starten. In einer Eingabeaufforderung im Projektordner:

| Zweck | Windows | macOS, Linux |
|---|---|---|
| beenden | `.\start-docker.bat stop` | `./start-docker.command stop` |
| Meldungen ansehen | `.\start-docker.bat protokoll` | `./start-docker.command protokoll` |
| anderer Port | `set EDUKSX_PORT=8097` (PowerShell: `$env:EDUKSX_PORT=8097`), dann starten | `EDUKSX_PORT=8097 ./start-docker.command` |

Der Ablauf steht in `docker/lokal.sh`, dem gleichen Einstieg wie in den anderen Modulen: `bash docker/lokal.sh --ohne-pull` baut
den ausgecheckten Stand und ersetzt den Container, `--nur-bauen` lässt den laufenden Container stehen. Schlägt das Bauen
fehl, läuft der bisherige weiter. Port und Microsoft-Angaben übernimmt das Skript vom bisherigen Container. Der Container
startet nach einem Neustart des Rechners wieder von selbst, bis man ihn mit `stop` beendet.

**Aktualisieren:** `docker-aktualisieren.bat` bzw. `docker-aktualisieren.command` checkt den neusten Stand von `main` aus
(nötig ist Git), baut das Image neu und ersetzt den Container. Fehlt der Projektordner, lädt die Datei ihn neben sich
herunter. Nicht versionierte Dateien wie `apis/escola/.env` bleiben erhalten. Bei eigenen Änderungen am Code hält das
Skript an und verwirft nichts.

Lokal sind alle Systeme und Schulen freigegeben (`server/compose.lokal.yaml`), und nur der eigene Rechner erreicht die
Anwendung. Diese Datei nie auf einem Server verwenden. Anmeldungen enden mit dem Container; gespeichert wird nichts.

### Ohne Docker

```bash
pip install -r apis/cmi/requirements.txt -r apis/escola/requirements.txt
cd server
(cd oberflaeche && npm ci && npm run build)
DIENST_CONNECTORS=alle DIENST_FREIGABEN='*' uvicorn dienst.app:app --port 8096 --no-access-log
```

Danach <http://localhost:8096> öffnen. Die Oberfläche (`server/oberflaeche`, React mit `@eduksx/ui`) braucht Node ab 22 und
wird nach `server/dienst/seite` gebaut; ohne diesen Schritt läuft nur die Schnittstelle. Beim Ändern der Oberfläche zeigt
`npm run dev` jede Änderung sofort. Die Beschreibung der Schnittstelle liegt unter `/openapi.json`.

## Logindaten im Passwortmanager

Der Service speichert keine Logindaten; das übernimmt der Passwortmanager. Nach der ersten Anmeldung bietet er an, sie zu
speichern. Beim nächsten Mal im Feld «Eintrag im Passwortmanager» den Eintrag wählen: Er füllt auch Benutzername, Adresse bzw.
Mandant und Passwort. Den Code des zweiten Faktors gibt man weiterhin ein.

Der Name des Eintrags beginnt mit System und Anmeldeweg, z. B. `escola.web: name | www.schule.example`, weil alle Systeme
unter derselben Adresse laufen. Den Namen nicht ändern, sonst füllt er nur noch den Benutzernamen.

**Bereits gespeicherte Logins verwenden.** Passwortmanager schlagen einen Login nur an der Adresse vor, für die er gespeichert ist:

| Programm | So geht es | Status |
|---|---|---|
| 1Password | Eintrag bearbeiten, als weitere Website `http://localhost:8096` hinzufügen und dort «nur auf genau diesem Host ausfüllen» wählen. Er füllt Benutzername und Passwort; die Adresse der Schule bzw. den Mandanten gibt man ein | Offen (nicht geprüft) |
| Chrome | Rechtsklick ins Feld «Benutzername» → «Passwort auswählen» → bestehenden Eintrag öffnen und den Benutzernamen wählen, dann dasselbe im Feld «Passwort». Nach der Anmeldung speichern, danach genügt die Auswahl | Im Test |
| Edge | Benutzername und Passwort einmal aus den Edge-Einstellungen kopieren, nach der Anmeldung speichern | Offen (nicht geprüft) |
| Firefox | Benutzername und Passwort einmal aus `about:logins` kopieren, nach der Anmeldung speichern (die Adresse eines Eintrags lässt sich dort nicht ändern) | Im Test |

- Läuft der Service später unter einer anderen Adresse, gelten die Einträge von `localhost` dort nicht.
- Token ohne Benutzername heissen z. B. `lmvz.token: Zugriffstoken`. Deepsign hat zwei geheime Angaben, ein Eintrag fasst
  aber nur eine. Darum gibt es dort ein zweites Feld «Passwort und Client-Secret aus dem Eintrag»; im Passwortmanager steht als
  Passwort `deepsign.api: Client-Secret | Passwort`. Beides füllt der Eintrag in die richtigen Felder. Ein früher gespeicherter
  Eintrag füllt nur das Passwort: Client-Secret einmal eingeben, anmelden und den Eintrag aktualisieren lassen.
- An gemeinsam genutzten Geräten nichts speichern.

## Anmelden und abmelden

`GET /api/v1/connectors` nennt je System die Anmeldewege mit ihren Feldern, die wählbaren Rechte und die Basisdienste.

```bash
curl -X POST http://localhost:8096/api/v1/sessions -H 'Content-Type: application/json' -d '{
  "connector": "escola",
  "zugang": {"base_url": "https://www.schule.example", "benutzer": "…", "passwort": "…"},
  "rechte": ["dokumente"]
}'
```

Die Antwort enthält einmalig das `token` (`eks_…`). Es kommt bei jedem weiteren Aufruf in die Kopfzeile
`Authorization: Bearer eks_…`. Zugangsdaten in der Befehlszeile bleiben im Verlauf der Shell; für echte Konten die
Oberfläche oder ein eigenes Programm verwenden.

| Aufruf | Zweck |
|---|---|
| `POST /api/v1/sessions` | anmelden; `status` ist `angemeldet`, `2fa_erforderlich` oder `weiterleitung_erforderlich` |
| `POST /api/v1/sessions/current/2fa` | Code bestätigen (`{"code": "123456"}`) |
| `POST …/2fa/method`, `POST …/2fa/resend`, `POST` und `GET …/2fa/app` | Methode wechseln, Code erneut senden, in der App bestätigen |
| `POST /api/v1/sessions/current/redirect` | nach der Anmeldung bei Microsoft: `code` und `zustand` (Wert `state`) einlösen |
| `GET /api/v1/sessions/current` | Zustand und Restzeit |
| `PATCH /api/v1/sessions/current` | Modus wechseln (`{"modus": "erweitert"}`) |
| `DELETE /api/v1/sessions/current` | abmelden (bei Escola auch im System) |

Eine Sitzung endet nach 30 Minuten ohne Aufruf, spätestens nach 8 Stunden und bei jedem Neustart.

## Rechte

Lesen ist immer erlaubt, alles andere wählt die Person bei der Anmeldung. Es gilt nie mehr, als das Konto im
Fremdsystem darf.

| Recht | erlaubt |
|---|---|
| `dokumente` | Dokumente lesen und herunterladen |
| `schreiben` | Einträge anlegen und ändern |
| `loeschen` | Einträge löschen |
| `versand` | Nachrichten, Briefe und Unterschriftsanfragen auslösen |
| `schuetzenswert` | besonders schützenswerte Angaben zeigen |

## Normaler Modus: Basisdienste

Gleiche Pfade und Feldnamen für jedes System. Fehlt ein Dienst, antwortet er mit 501.
`GET /api/v1/services` nennt die Dienste der eigenen Sitzung.

| Aufruf | Zweck | Systeme |
|---|---|---|
| `GET /api/v1/services/users` | Personen auflisten | `escola`, `cmi`, `slplaner`, `entra`, `clicktime`, `inventory360`, `lmvz`, `confluence` |
| `POST /api/v1/services/users` | Person anlegen | `escola`, `cmi`, `entra`, `clicktime`, `lmvz` |
| `GET /api/v1/services/groups` | Klassen und Gruppen auflisten | `escola`, `cmi`, `entra`, `clicktime`, `lmvz`, `confluence` |
| `GET /api/v1/services/groups/{id}/members` | Mitglieder einer Gruppe | `escola`, `cmi`, `entra`, `confluence` |
| `GET /api/v1/services/documents` | Dokumente auflisten | `escola`, `cmi`, `slplaner`, `epost`, `deepsign`, `confluence` |
| `GET /api/v1/services/documents/{id}/content` | Dokument herunterladen | `escola`, `cmi`, `slplaner`, `epost`, `deepsign`, `confluence` |
| `POST /api/v1/services/documents` | Dokument hochladen | `escola`, `cmi`, `deepsign`, `confluence` |
| `GET /api/v1/services/devices` | Geräte auflisten | `inventory360`, `jamf` |
| `GET /api/v1/services/connections` | Verbindungen suchen | `sbb` |
| `GET /api/v1/services/holidays` | Schulferien und Feiertage | `schulferien` |
| `GET /api/v1/services/addresses` | Adressen und Orte suchen | `geoadmin` |
| `GET /api/v1/services/terms` | Begriffe nachschlagen | `glossary` |

Schreibende Aufrufe kennen `?probelauf=true`: geprüft wird alles, geändert nichts.

- **Escola, Umfang der Personen:** `GET /api/v1/services/users` liefert mit `umfang=liste` (Vorgabe) die einfache Liste, mit
  `umfang=alles` je Person unter `alles` sämtliche Daten, die die Sitzung lesen darf. Höchstens 25 Personen je Aufruf; mit `ab` und
  `limit` weiterlesen, bis `gekuerzt` falsch ist. Andere Systeme antworten auf `umfang=alles` mit 501.
- **CMI:** `person` ist bei Dokumenten die GUID des Kontakts oder des Dossiers. Hat ein Kontakt mehrere Dossiers, stehen sie
  in `unterordner`; `ordner=<GUID>` wählt eines. Beim Hochladen ist dann die GUID des Dossiers nötig (sonst 409).
- **ePost:** Hochladen fehlt absichtlich, weil ePost damit einen kostenpflichtigen Versand auslöst (erweiterter Modus, Recht `versand`).
- **Confluence:** Dokumente sind Anhänge an Seiten. Ohne `ordner` kommen die Bereiche, mit `bereich:<ID>` deren Seiten, mit
  einer Seiten-ID deren Anhänge und Unterseiten.
- **IDA:** noch keine Basisdienste, weil IDA die Schnittstellen dafür selbst noch nicht anbietet.

## Erweiterter Modus: alle Endpunkte

Nach dem Wechsel auf `erweitert` ist jeder Endpunkt des angemeldeten Systems unter `/<system>/api/v1/…` erreichbar, mit
denselben Pfaden wie am Connector-Server. `GET /api/v1/connectors/<system>/endpoints` listet sie,
`GET /api/v1/connectors/<system>/openapi.json` beschreibt sie vollständig. Nicht erreichbar sind die Anmelde- und
Webhook-Endpunkte der APIs.

### Offizielle API des Herstellers

Zehn Systeme bieten zusätzlich jeden Aufruf aus der offiziellen Beschreibung unter seinem Originalpfad an (Entra, Jamf,
ePost, Confluence, Inventory360, Deepsign, Glossary, SBB, GeoAdmin, Schulferien). In der Oberfläche steht dafür der
Reiter «Offizielle API».

| Aufruf | Zweck |
|---|---|
| `GET /api/v1/connectors/<system>/original?suche=…` | Verzeichnis durchsuchen, auch ohne Sitzung (`methode`, `recht`, `ab`, `anzahl`) |
| `/<system>/api/v1/original/<Originalpfad>` | Aufruf wie in der Herstellerdoku, z. B. `GET /entra/api/v1/original/v1.0/groups` |

Jeder Aufruf nennt im Verzeichnis seine Rechte. Fehlt eines, antwortet der Service mit 403. `gesperrt` heisst: nie
erreichbar, zum Beispiel Aufrufe, die Zugriffstoken ausgeben. Aufrufe, die nicht in der Beschreibung stehen, ergeben 404.
Mit den Rechten `schreiben` und `loeschen` sind auch folgenreiche Aktionen möglich, etwa ein Gerät in Jamf löschen; darum
immer zuerst `?probelauf=true`.

## Einstellungen

| Variable | Vorgabe | Bedeutung |
|---|---|---|
| `DIENST_CONNECTORS` | `sbb,schulferien,geoadmin,glossary` | angebotene Systeme, z. B. `escola,cmi,sbb`, oder `alle`. Systeme mit Personendaten erst nach der DSFA (#301) |
| `DIENST_FREIGABEN` | leer | freigegebene Schulen, siehe unten; leer = keine Anmeldung an Systemen mit Personendaten |
| `DIENST_STUFE` | `beta` | Stempel hinter der Version: `alpha`, `beta`, `rc` oder `stabil` (ohne Stempel) |
| `DIENST_BETREIBER`, `DIENST_KONTAKT` | – | Name und Ort der Betreiberin, Kontakt; ohne Betreiberin sind «Datenschutz» und «Rechtliches» als Entwurf bezeichnet |
| `DIENST_ADRESSE` | aus `CONNECTORS_DIENST_HOST` | Adresse des Service ohne Pfad, z. B. `https://connectors.eduksx.ch`; nur für die Anmeldung mit Microsoft-Konto |
| `DIENST_MICROSOFT_CLIENT_ID`, `DIENST_MICROSOFT_CLIENT_SECRET`, `DIENST_MICROSOFT_MANDANT` | –, –, `organizations` | App-Registrierung für die Anmeldung mit Microsoft-Konto, siehe unten; ohne Client-ID wird der Weg nicht angeboten |
| `DIENST_LEERLAUF_MINUTEN`, `DIENST_SITZUNG_STUNDEN` | 30, 8 | Lebensdauer einer Sitzung |
| `DIENST_SITZUNGEN`, `DIENST_SITZUNGEN_JE_ABSENDER` | 2000, 50 | Höchstzahl der Sitzungen |
| `DIENST_ANMELDUNGEN_PRO_MINUTE` | 10 | Anmeldeversuche je Absender (IPv6: je /64-Netz); eine Schule hinter einer gemeinsamen Adresse zählt als ein Absender |
| `DIENST_FEHLVERSUCHE` | 5 | falsche Passwörter und, getrennt gezählt, falsche Codes je Konto in 15 Minuten |
| `DIENST_LIMIT_PRO_MINUTE` | 300 | Aufrufe je Absender |
| `DIENST_OBERFLAECHE` | 1 | `0` schaltet die Webseite ab, die API bleibt |
| `DIENST_HILFE_URL`, `DIENST_DATENSCHUTZ_URL`, `DIENST_RECHTLICHES_URL` | – | eigene Adressen statt der eingebauten Seiten (nur `https`) |

### Schulen freigeben

Einträge in `DIENST_FREIGABEN` stehen mit Komma getrennt. Die Freigabe gilt sofort nach dem Neustart des Containers.

| Eintrag | gilt für |
|---|---|
| `www.schule.example` | Escola, Jamf, Inventory360, SL-Planer, IDA an genau diesem Server; `.schule.example` für alle Unternamen |
| `cmi:<Mandant>`, `epost:<Mandant>` | CMI, ePost mit Benutzername; bei `epost:…` ist der Mandant bei der Anmeldung anzugeben, bei `epost` findet ihn der Service selbst |
| `entra:<Tenant-ID>`, `clicktime:<Kundennummer>`, `confluence:<Site>`, `deepsign:<Client-ID>` | das jeweilige System |
| `lmvz`, `epost` | ganzes System, weil der Anmeldeweg mit Token oder Schlüssel keine Schule nennt |
| `*` | alles, nur für lokale Versuche |

`slplaner.ch` ist für alle Schulen derselbe Server: Dieser Eintrag lässt jedes Konto des SL-Planers zu.

### Anmeldung mit Microsoft-Konto einrichten

Für Entra gibt es zwei Wege: mit einer App-Registrierung der Schule (wie bisher) oder mit dem eigenen Microsoft-Konto. Der
zweite Weg braucht einmalig eine App-Registrierung für den Service. Im Entra Admin Center unter «App-Registrierungen»:

1. Neue Registrierung. Kontotypen: nur die eigene Organisation oder mehrere Organisationen.
2. Umleitungs-URI, Pfad immer `/anmeldung/microsoft`:

   | Einsatz | Plattform | URI | Geheimnis |
   |---|---|---|---|
   | Server | Web | `https://connectors.eduksx.ch/anmeldung/microsoft` | nötig |
   | eigener Rechner | Mobilgerät- und Desktopanwendungen | `http://localhost/anmeldung/microsoft` | keines |

3. API-Berechtigungen, Microsoft Graph, **delegiert**: zum Lesen `User.Read.All` und `GroupMember.Read.All`; zum Schreiben
   zusätzlich `User.ReadWrite.All` und `GroupMember.ReadWrite.All`. Nur vergeben, was nötig ist. Danach die
   Administratorzustimmung erteilen; bei mehreren Schulen macht das jede für ihren Mandanten.
4. Auf dem Server die Variablen in `server/.env` setzen, dazu `entra:<Tenant-ID>` in `DIENST_FREIGABEN`.
   Lokal genügt `DIENST_MICROSOFT_CLIENT_ID` als Umgebungsvariable vor `start-docker`. Bei nur einer Schule
   `DIENST_MICROSOFT_MANDANT` auf deren Tenant-ID setzen.

Die Person sieht nie mehr, als ihr Konto in Entra darf. Den Weg gibt es nur im Browser: Eigene Programme verwenden die
App-Registrierung. Abmelden verwirft die Token im Service; die Anmeldung bei Microsoft im Browser bleibt bestehen.

Zugangsdaten des Connector-Servers (`ESCOLA_…`, `JAMF_…`) wirken in keiner Sitzung. Der Dienst läuft darum in einem
eigenen Container ohne `connectors.env`. Es darf nur **ein** Worker laufen, weil die Sitzungen im Speicher liegen.

## Auf dem Server einschalten

Der Service läuft seit 29.12.2026 auf prod-01 unter <https://connectors.eduksx.ch>, zuerst geprüft auf test-01 unter
<https://connectors-test.eduksx.ch> (Entscheide 28.12.2026, #374). Freigeschaltet sind nur SBB, Schulferien, GeoAdmin und Glossary.
Einrichtung und Betrieb: Stacks `eduksx-test/connectors` und `eduksx-prod/connectors` in MarKusSX-Operation.

| Schritt | Wer | Status |
|---|---|---|
| Image: `container.yml` baut nach jedem Merge `ghcr.io/markuskeller8200/eduksx-connectors-server` (Tags `main` und `sha-…`, signiert, mit Herkunftsnachweis) | KI-Agent | 🟢 Erledigt |
| Paket ohne Anmeldung abrufbar | Projektverantwortliche:r | 🟢 Erledigt |
| Platz prüfen: rund 50 MB Arbeitsspeicher für die vier Systeme ohne Personendaten, rund 70 MB mit allen; Grenze 256 MB bzw. 1 GB (Dokumente); Image 254 MB auf der Platte | KI-Agent, im Auftrag | 🟢 Erledigt |
| Stack nach `server/compose.prod.yaml` in MarKusSX-Operation, Image mit Digest festgelegt | KI-Agent, im Auftrag | 🟢 Erledigt |
| Proxy: `connectors.eduksx.ch` auf `http://connectors-dienst:8080`, mit HTTPS und `Strict-Transport-Security`; fremde `X-Forwarded-For` ersetzen, sonst greift die Bremse je Absender nicht | KI-Agent, im Auftrag | 🟢 Erledigt |
| DNS-Einträge | KI-Agent, im Auftrag | 🟢 Erledigt |
| Überwachung (Uptime Kuma, Lagekarte, Morgenbericht) ausgerollt am 30.12.2026 | Betrieb | 🟢 Erledigt |
| Testliste in #374 | Projektverantwortliche:r | Im Test |

Zurück auf den vorherigen Stand: im Stack den Digest davor eintragen. Sitzungen enden bei jedem Wechsel.

### Auf einem eigenen Server ohne Registry

In `server/.env`
`COMPOSE_PROFILES=oeffentlich`, `CONNECTORS_DIENST_HOST=connectors.eduksx.ch`, `DIENST_BETREIBER` und `DIENST_KONTAKT`
setzen, die Texte «Datenschutz» und «Rechtliches» prüfen, den DNS-Eintrag anlegen und `docker compose -f server/compose.yaml up -d --build`
ausführen. Ausschalten: `docker compose -f server/compose.yaml --profile oeffentlich stop dienst`, danach beide Zeilen
entfernen.
