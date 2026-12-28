# Testplattform DEV (0.1.0)

Testplattform nur für Entwickler:innen, gedacht für den Betrieb auf DEV (#209). Sie testet alle Connector-APIs
(Escola, CMI, SL-Planer, Deepsign) mit allen Endpunkten, schaltet pro API zwischen **Simulation**, **Live lesen**
und **Live schreiben** um und führt später die Initialimporte nach Escola und CMI aus. Konzept und Entscheide:
[`docs/KONZEPT-TESTPLATTFORM-DEV.md`](../docs/KONZEPT-TESTPLATTFORM-DEV.md).

Die bisherige Testplattform in [`testplattform/`](../testplattform/) (0.3, Doppelklick, GitHub Pages) bleibt
unverändert, bis diese auf DEV läuft; danach wird sie entfernt (E5).

## Escola-Import: zwei Wege (E4)

- **Text:** Der Assistent prüft die Datei und erzeugt den Text für das Escola-Importfeld (Personen › Import);
  Escola importiert selbst. Danach Klassenbeginn und Kontrolle.
- **per API:** Der Assistent legt jede Schüler:in mit `POST /api/v1/students` an (mit Klassen-ID direkt in die Klasse) und
  verknüpft die Eltern-Zeilen direkt darunter mit `POST /api/v1/students/{id}/guardians`. Spalten «Art» (schueler /
  eltern) und «Schulhaus» sind nötig, «Funktion» (Mutter, Vater …) optional. Fehler, vorhandene und mögliche
  Duplikate werden übersprungen.

## Aufbau

- Laravel 13 + Inertia/React, `eduksx/core` (Anmeldung mit 2FA, Rollen, Mail-Verbindungen) und `@eduksx/ui`
  (Sidebar-Menü `SidebarLayout`/`SideNav`, Formulare, Zuordnung, Schritte).
- Die Python-APIs unter `apis/` bleiben unverändert dahinter. Die Testseiten entstehen aus `GET /plugin.json`
  der jeweiligen API (60 s zwischengespeichert, Ersatz aus `storage/app/manifeste`).
- Rollen: **Lesen** (anschauen, Protokoll), **Bearbeiten** (Simulation und Live lesen aufrufen, Testfälle,
  Importe vorbereiten), **Projektleitung** (Live schreiben einschalten, Importe freigeben, Benutzer:innen).

## Schutz der Live-Systeme

| Zustand | Was geht |
|---|---|
| Simulation | eingebaute Simulation oder `<API>_SIM_URL`; alles erlaubt |
| Live lesen | nur lesende Endpunkte; Schreiben antwortet 423 |
| Live schreiben | befristet (Standard 15, höchstens 30 Min.), mit Grund, 2FA-Code und Bestätigungswort; schreibt nur auf Testobjekte (`<API>_TEST_OBJECTS`, Escola 649, 650, 120, 3) und nur nach einem Probelauf desselben Aufrufs in den letzten 10 Minuten |
| Import-Modus | nur für einen freigegebenen Import; Freigabe durch die Projektleitung (Vier-Augen nur mit `TESTPLATTFORM_IMPORT_FOUR_EYES=true`) |

Jeder Aufruf steht im Protokoll (wer, wann, Zustand, Ergebnis; Zugangsdaten maskiert). Im Server-Protokoll des
Containers (stderr) stehen Ausnahmen der Anwendung nur mit Art und Stelle im Code, der Webserver schreibt kein
Zugriffsprotokoll (#288; Text von Ausnahmen nur solange `CONNECTORS_FEHLERTEXT_PROTOKOLL` ein gültiges Ablaufdatum trägt, maskiert). Das
Fehlerprotokoll des Webservers meldet nur schwere Störungen des Servers selbst (`LogLevel crit` und Meldungen der Prozessverwaltung, ohne Absenderadresse),
PHP schreibt selbst nichts ins Protokoll (`log_errors=Off`); Abbrüche meldet die Anwendung über ihren Kanal (#290).
Startet die Anwendung gar nicht, hilft `docker exec <container> php -d display_errors=1 artisan about`. Jede Zeile
trägt die `request_id` der Anfrage (`X-Request-Id`). Die Prüfspur wird nach 90 Tagen gelöscht
(`testplattform:pruefspur-aufraeumen`, täglich), ebenso die Testläufe (`testplattform:testlaeufe-aufraeumen`, #367; Testfälle bleiben); den Zeitplan startet `docker/entrypoint.sh` mit
(`TESTPLATTFORM_ZEITPLAN=0` schaltet ihn ab, dann laufen auch die Aufräumläufe von `eduksx/core` nicht). `MAIL_MAILER=log` gehört nicht auf einen Server (ganze Mails im Protokoll; das Image
setzt `array`). Das Escola-Sitzungstoken
bleibt auf dem Server. Mails gehen auf DEV nur an `.example`-Adressen; alles andere wird an
`TESTPLATTFORM_MAIL_REDIRECT` umgeleitet oder verworfen. `APP_ENV=production` verweigert den Start.

Fusszeile (MV8-O1, #299): Impressum und Datenschutz zeigen die Betreiberin aus `TESTPLATTFORM_BETREIBERIN_NAME`, `_ANSCHRIFT` (Zeilen
mit `|` trennen), `_KONTAKT` und `TESTPLATTFORM_DATENSCHUTZ_KONTAKT`; was fehlt, steht dort als Hinweis. `TESTPLATTFORM_LINK_VERSION`,
`_LINK_QUELLCODE` und `_LINK_FEHLER` ersetzen die Links auf GitHub, leer gesetzt entfällt der Link. Ändert sich eine Bearbeitung von
Personendaten, `resources/js/pages/datenschutz.tsx` im selben Pull Request nachführen.

## Lokal starten

Braucht **PHP 8.5**, Composer, Node 22 und für die Manifeste Python 3.12 mit den `requirements.txt` der APIs.

```bash
cd testplattform-dev
composer setup                       # .env, Schlüssel, SQLite, Migration, npm install, Build
php artisan testplattform:manifeste  # Ersatz-Manifeste aus apis/*/ (optional, --python=…)
php artisan testplattform:konto-anlegen pl@test.example "Projektleitung" --rolle=admin
composer dev                         # Server, Queue, Vite
```

Beim ersten Anmelden wird der zweite Faktor (TOTP) eingerichtet. Ohne `<API>_LIVE_URL` in `.env` bleibt die API in
der Simulation; Zugangsdaten stehen nur in `.env`, nie im Repository.

## Prüfen

```bash
php artisan test        # Feature-Tests (Anmeldung, Schreibschutz, Mail, Import, Seiten)
vendor/bin/pint --test
npm run check && npx tsc --noEmit && npm run build
```

`python3 pruefen.py testplattform-dev` im Hauptordner führt die PHP-Tests aus, wenn `vendor/` und PHP ≥ 8.5
vorhanden sind, sonst meldet es «übersprungen».

Die CI prüft das alles im Workflow `testplattform-dev.yml` mit PHP 8.5, sobald sich `testplattform-dev/` ändert.

## Docker (DEV)

Das Image baut aus dem Hauptordner (die Manifeste kommen aus `apis/`):

```bash
docker build -f testplattform-dev/Dockerfile -t eduksx-testplattform-dev .
docker compose -f testplattform-dev/docker/compose.yaml up -d   # einzeln, z. B. lokal
```

`APP_KEY` und Datenbank liegen im Volume; der Container verweigert `APP_ENV=production`. Auf DEV läuft sie mit dem
Connector-Server auf dem eigenen Infomaniak-VPS unter `https://connectors-dev.sekbuelach.ch` (E2):
[`server/README.md`](../server/README.md).
