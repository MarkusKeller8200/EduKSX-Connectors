# Konzept: Testplattform DEV (#209)

Stand: 2026-12-11 (Testplattform-DEV 0.1.0) · Status: **IN ARBEIT**

Entscheidungsgrundlage für die Testplattform in `testplattform-dev/`. Vorschlag mit Bildschirmen:
[Design-Canvas](https://claude.ai/artifact/6xGGc3mGdpZ2LE6VJvrQ7N).

**Verbindlichkeit** – jede Aussage trägt eine Stufe:

| Stufe | Bedeutung |
|---|---|
| **BESCHLOSSEN** | Vorgabe von Projektverantwortliche:r (mit Datum) |
| **EMPFOHLEN** | Vorschlag, noch nicht bestätigt |
| **OFFEN** | muss vor der Umsetzung entschieden werden |
| **ZU PRÜFEN** | technische Machbarkeit, Lizenz oder Kosten klären |

## 1. Ziel

Auftrag Markus 11.12.2026 (**BESCHLOSSEN**): eine Testplattform nur für Entwickler:innen auf DEV, die alle APIs und
ihre Funktionen testet, für die Schlusstests auf die Live-Systeme umgeschaltet werden kann und später für die
Initialimporte nach Escola und CMI dient. Mail kommt aus CORE, das erweiterte Seitenmenü aus GUI. «alle umsetzen»
am 11.12.2026.

Annahme (**ZU PRÜFEN**): «CORE» = Paket `eduksx/core` (Repo EduKSX-Core), «GUI» = `@eduksx/ui` (Repo EduKSX-UI).

**Nichtziele:** kein Betrieb auf PROD, kein Zugang für Lehrpersonen oder Eltern, keine Änderungen an den
Python-APIs, kein Löschen in Escola oder CMI über die Plattform.

## 2. Ablauf

1. Anmelden mit Passwort und 2FA (TOTP), Rollen Lesen / Bearbeiten / Projektleitung.
2. Seitenleiste: Übersicht; pro API «Alle Endpunkte» und die Endpunkt-Gruppen; Abläufe & Tests; Importe;
   Verbindungen & Protokoll; System (Mail, Benutzer:innen).
3. Pro API Zustand wählen: **Simulation** (Standard), **Live lesen**, **Live schreiben**. Ein farbiges Band oben
   zeigt immer den Zustand.
4. Endpunkt-Tester: Parameter ausfüllen, Probelauf, Ergebnis; Aufruf als Testfall speichern; Testläufe pro API.
5. Import-Assistent: Datei pro Klasse hochladen → Spalten zuordnen → prüfen → Probelauf → Freigabe (Vier-Augen) →
   Import-Modus → ausführen bzw. Text für Escola kopieren → Kontrolle.

## 3. Entscheide

| Nr. | Frage | Optionen | Entscheid | Status |
|---|---|---|---|---|
| E1 | Technik | Laravel + Inertia/React mit `eduksx/core` + `@eduksx/ui` / Python-Testplattform ausbauen | Laravel + Core + UI, Python-APIs bleiben dahinter | **BESCHLOSSEN** 11.12.2026 |
| E2 | Wohin auf DEV | gleicher Server wie Connector-Container (#52), eigene Adresse, nur mit Anmeldung + 2FA | – | **OFFEN** (hängt an VPS-Entscheid #52) |
| E3 | Live schreiben: Vier-Augen | für Testobjekte freiwillig, für Importe Pflicht | umgesetzt, abschaltbar (`TESTPLATTFORM_IMPORT_FOUR_EYES`) | **EMPFOHLEN** |
| E4 | Escola-Import | Escola importiert per Textfeld in der Weboberfläche; Assistent bereitet Text vor und erledigt Vor- und Nacharbeit per API | so umgesetzt (Prüfen, Text, Klassenbeginn, Kontrolle) | **EMPFOHLEN** |
| E5 | Heutige Testplattform 0.3 | bleibt lokal (Doppelklick) und als GitHub-Pages-Doku, bis die neue auf DEV läuft | – | **EMPFOHLEN** |

## 4. Umsetzung

- **Module:** `testplattform-dev/` (Laravel 13, PHP 8.5). Testseiten aus `GET /plugin.json` je API, Ersatz-Manifeste
  über `php artisan testplattform:manifeste` (`shared/plugin_export.py`).
- **Schreibschutz:** Live lesen sperrt schreibende Endpunkte (423). Live schreiben ist befristet (15/30 Min.),
  braucht Grund, 2FA-Code und Bestätigungswort, erlaubt nur Testobjekte (Escola 649, 650, 120, 3) und nur nach
  einem Probelauf desselben Aufrufs in den letzten 10 Minuten (428). Import-Modus nur mit Freigabe.
- **Datenschutz:** Escola-Sitzung bleibt auf dem Server; Protokoll maskiert Zugangsdaten; Importdateien liegen
  nur im privaten Speicher und können gelöscht werden; Mails auf DEV nur an `.example`-Adressen, sonst Umleitung.
  Zugangsdaten nur in `.env`.
- **Abhängigkeiten:** in `docs/third-party.json` (laravel, inertia, eduksx/core, @eduksx/ui, openspout, react,
  tailwindcss, vite-plus, lucide-react).
- **Tests:** PHP-Feature-Tests (Anmeldung, Schreibschutz, Mail, Import, Seiten). **ZU PRÜFEN:** Die CI hat kein
  PHP 8.5; die Tests liefen lokal mit PHP 8.3 und einem Ersatz-Lock. Ein eigener CI-Job mit PHP 8.5 fehlt noch.
- **Betrieb:** `testplattform-dev/Dockerfile` (php:8.5-apache), `docker/compose.yaml`; Start verweigert
  `APP_ENV=production`.

## 5. Issues

Meilenstein «Testplattform-DEV 0.1.0».

| Issue | Inhalt | Status |
|---|---|---|
| #209 | Grundgerüst Laravel mit Core und UI, erweiterte Seitenleiste | umgesetzt |
| #210 | Anmeldung mit 2FA, Rollen, Audit-Protokoll | umgesetzt |
| #211 | Verbindungen Simulation / Live lesen / Live schreiben | umgesetzt |
| #212 | Endpunkt-Tester und Escola-Anmeldung | umgesetzt |
| #213 | Testfälle und Testläufe | umgesetzt |
| #214 | Import-Assistent Escola (Klassenimport, WF-11) | umgesetzt |
| #215 | Import-Assistent CMI (Kontakte) | umgesetzt |
| #216 | Mail aus CORE mit DEV-Umleitung | umgesetzt |
| #217 | Betrieb auf DEV vorbereiten (Docker, Doku) | umgesetzt, Server offen (E2) |

## 6. Verlauf

- 2026-12-11: Vorschlag mit Bildschirmen, E1 beschlossen; «alle umsetzen»; Version 0.1.0 auf Branch, PR offen.
