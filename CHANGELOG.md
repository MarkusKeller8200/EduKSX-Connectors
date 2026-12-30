# Changelog – EduKSX-Connectors

Format angelehnt an [Keep a Changelog](https://keepachangelog.com/de/), Versionen nach
[Semantic Versioning](https://semver.org/lang/de/) (MAJOR.MINOR.PATCH). Neue Einträge kommen laufend unter
**Unveröffentlicht**; `python3 .github/blueprint/release.py set X.Y.Z --commit` macht daraus eine Version.

## [Unveröffentlicht]

### Geändert
- **Deepsign 0.6.0, Abgleich mit der offiziellen Beschreibung (#79):** Löschen und Zurückziehen prüfen zuerst, ob Deepsign es erlaubt;
  auch unterschriebene Dokumente lassen sich löschen. Erinnert wird nur, wer eingeladen ist. Eine Absage von Deepsign meldet die API nicht
  mehr als Anmeldefehler. Mit echtem Konto noch nicht geprüft (#280).

### Hinzugefügt
- **Öffentlicher Service in Betrieb (#374):** erreichbar unter `connectors.eduksx.ch`, vorerst nur mit SBB, Schulferien, GeoAdmin und
  Glossary. Test unter `connectors-test.eduksx.ch`.
- **Escola 2.5.0, Klassenlisten für EduKSX-Registry (#386):** Die Registry kann Klassen und Kinder der 6. Klasse aus dem Escola mehrerer
  Schulen lesen, mit der Anmeldung der Person, eigenem Schlüssel und fester Spaltenliste. Personen ohne bestätigtes Sorgerecht fehlen.
  Ausgeschaltet, bis `ESCOLA_LISTEN_API_KEY` und `ESCOLA_SCHULEN` gesetzt sind.
- **CMI 0.13.0, gesammelt lesen (#383):** Klassen eines Schuljahres mit Lehrpersonen und Anzahl Mädchen/Knaben, alle SuS (alle oder ausgewählte
  Klassen) und alle Mitarbeitenden mit Kontaktdaten. Es kommt nur, was die angemeldete Person in CMI sieht; besonders schützenswerte Angaben
  nur mit dem Recht dafür. Geht nur mit der Anmeldung über die Weboberfläche von CMI.
- **CMI 0.12.0, Schuljahreswechsel planen (#366):** `POST /api/v1/classes/plan` trägt Lernende in ein Sammelklassendossier ein und plant sie auf
  Wunsch einer künftigen Klasse zu, mit Probelauf. Geht nur mit der Anmeldung über die Weboberfläche von CMI (öffentlicher Service).
- **Testplattform DEV, Frist für Testläufe (#367):** Testläufe werden nach 90 Tagen täglich gelöscht, Testszenarien bleiben. Die Seite
  «Datenschutz» nennt die Frist.
- **Fertiges Image für den öffentlichen Service (#374):** GitHub baut nach jedem Merge `eduksx-connectors-server`, signiert es und legt es in
  ghcr.io ab. Vorlage für den Stack auf prod-01: `server/compose.prod.yaml`. Eingeschaltet ist damit noch nichts.
- **Escola 2.4.0, «Alles» vollständig (#357):** Der Modus «Alles» zeigt je Person neu auch Geschwister, Erreichbarkeit, angemeldete Geräte
  und Passkeys, in der Escola-API und im öffentlichen Service. Die Kennungen der Geräte und Passkeys gibt die API nicht aus.
- **Stundenplan-PDF in eine Tabelle umwandeln (#336):** lokales Werkzeug `apis/escola/werkzeuge/stundenplan2escola/`, eine Zeile pro
  Lektion für beide Schulhäuser, mit Hinweisen zu allem, was im PDF fehlt oder abgeschnitten ist, und Ausgabe für den Stundenplan-Abgleich.

## [0.2.0] – 2026-12-28

### In Kürze
Neu gibt es einen gemeinsamen Dienst, über den man sich bei vielen Schulsystemen anmelden und Daten lesen kann; öffentlich ist er noch
nicht eingeschaltet. Es sind viele neue Schnittstellen dazugekommen, zum Beispiel für ClickTime, Entra, Jamf, ePost, SBB und
Schulferien. Der Server prüft Aufrufe strenger als bisher, und eine neue Testplattform hilft den Entwickler:innen beim Testen.

### Hinzugefügt
- **Testplattform DEV, Fusszeile (#299):** Jede Seite verlinkt Version, Datenschutz, Impressum, Quellcode mit Lizenz und «Fehler melden».
  Datenschutz und Impressum sind ohne Anmeldung lesbar; die Angaben zur Betreiberin kommen aus der Umgebung.
- **Prüfung gegen die Profile der Connectors (#285):** `python3 pruefen.py` schlägt fehl, wenn Escola oder Deepsign eine Operation der Profile
  aus EduKSX-Architektur nicht mehr anbietet; Tests prüfen die Antworten gegen dieselben Profile.
- **CMI-Converter (#335):** gibt Geburtstag, Firma und Abteilung der Vertreter mit, wenn der CMI-Export sie enthält, und schreibt die
  Berechtigung als «EB»/«IB». Neu mit Tests.
- **Client-Secret von Deepsign im Passwortmanager (#356):** Der gespeicherte Eintrag füllt im öffentlichen Service neu Passwort und
  Client-Secret. Früher gespeicherte Einträge gelten weiterhin und lassen sich nach der nächsten Anmeldung aktualisieren.
- **`@eduksx/ui` 0.18.0 im Service und in der Testplattform DEV (#339, #352):** vierter Stil «Clay», Icon des Moduls oben links, eingeklappte
  Seitenleiste mit einem Eintrag und Kurzwort je Hauptmenü. Die Ansicht «Mobil» und die Modul-Symbole «Campus 3D» entfallen.
- **Testplattform DEV auf `@eduksx/ui` 0.16.0 (#352):** Kopfzeile neu mit Farbschema, Kontrast und «Erscheinungsbild» (Stil, Theme, Dichte,
  Ausrichtung). Schriften selbst gehostet, Auswahlfelder nicht mehr grau, Zuordnung im Import auf dem Handy ohne seitliches Scrollen.
- **Stile im öffentlichen Service (#339):** Oberfläche auf `@eduksx/ui` 0.16.0. Unter «Erscheinungsbild» wählt man neu Klassisch (wie
  bisher), Campus oder Bühne und die Modul-Symbole. Dazu das Orange nach CI, die neue Fusszeile und Korrekturen für das Handy.
- **Logindaten im Passwortmanager (#349):** Im öffentlichen Service lassen sich Logins in 1Password, Chrome, Edge und Firefox speichern und
  einfüllen. Der Eintrag nennt das System (z. B. `escola.web: name | www.schule.example`), damit sich Logins verschiedener Systeme
  nicht überschreiben, und füllt auch Adresse bzw. Mandant. Einen Eintrag eines anderen Systems schickt das Formular nicht ab.
  Anleitung, auch für bereits gespeicherte Logins: `docs/OEFFENTLICHER-SERVICE.md`.
- **Escola 2.3.0, Personen mit zwei Modi (#347):** «Einfache Liste» wie bisher und «Alles» mit sämtlichen Daten je Person (alle Felder, Rollen,
  Bezugspersonen, Schullaufbahn, Absenzen, Dokumente …), in der Escola-API (`?umfang=alles`, `GET /api/v1/persons/{id}/complete`),
  im Basisdienst `GET /api/v1/services/users` und in der Oberfläche mit Fortschritt, Abbrechen und Export als CSV und JSON.
  Schützenswertes und Dokumente erscheinen nur mit dem passenden Recht.
- **Escola 2.2.3 (Doku):** `apis/escola/ERKUNDUNG.md` mit den Erkenntnissen aus der Erkundung der Weboberfläche
  (14.–16.11.2026) und dem Kontakt mit Escola aus dem Chat «Escola-API», damit er archiviert werden kann; ohne Personendaten.
- **Escola 2.2.2 (Doku):** Erkenntnisse zur Umwandlung der Stundenplan-PDFs (Mettmenriet und Hinterbirch) in eine Tabelle
  mit einer Zeile pro Lektion (`apis/escola/STUNDENPLAN-PDF.md`, Verweis in WF-16) aus dem Claude-Projekt ESCOLA übernommen, damit
  der Chat archiviert werden kann; das Werkzeug ist als Issue #336 (`triage`) erfasst.
- **Escola 2.2.1 (Doku):** CMI-Converter `apis/escola/werkzeuge/cmi2escola/` mit Beschreibung und erfundenen Testdaten sowie
  Testprotokoll des Personenimports vom 24.11.2026 (`apis/escola/felder/IMPORTTEST-2026-11-24.md`) aus dem Claude-Projekt
  ESCOLA übernommen, damit der Chat archiviert werden kann (#2).
- **Öffentlicher Service (#317):** `server/dienst` mit Anmeldung am Fremdsystem (Escola mit zweitem Faktor, CMI, SL-Planer und
  dreizehn weitere Systeme), Sitzungstoken, einheitlichen Basisdiensten (Personen, Gruppen, Dokumente, Geräte, Verbindungen, Ferien,
  Adressen, Begriffe), erweitertem Modus mit allen Endpunkten und Oberfläche. Er speichert nichts und ist auf dem Server
  ausgeschaltet (Profil `oeffentlich`). Angeboten werden zuerst nur Systeme ohne Personendaten (`DIENST_CONNECTORS`), an den
  übrigen meldet sich nur an, wer zu einer freigegebenen Schule gehört (`DIENST_FREIGABEN`). Seiten «Datenschutz» und
  «Rechtliches» sind als Entwurf eingebaut. Anleitung: `docs/OEFFENTLICHER-SERVICE.md`.
- **Ganze offizielle Schnittstellen (#330):** Entra (18'275 Aufrufe), Jamf (1'421), Confluence (390), ePost (206),
  Inventory360 (186), Deepsign (53), GeoAdmin (38), SBB (22), Glossary (15) und Schulferien (10) sind unter den Originalpfaden
  des Herstellers erreichbar (`/api/v1/original/…`), mit durchsuchbarem Verzeichnis, Rechten je Aufruf und eigenem Reiter
  «Offizielle API» in der Oberfläche des Service.
- **Abläufe der Intranet-Plugins (#330):** ClickTime (Monatsblatt samt PDF, Salden, Sollzeit, Änderungen seit Abschluss,
  Stempeln, Person anlegen), Entra (Personenliste, per E-Mail in eine Gruppe), Jamf (Geräte je Person, zuweisen), LMVZ
  (Artikel, Lizenzübersicht, Passwort-Funktion), ePost (Mandanten, Posteingang, Versand), Deepsign (Entwurf auf der
  DeepSign-Seite, Beobachtende, Nachricht) und Escola (Adressliste lesen). Vergleich: `docs/VERGLEICH-INTRANET.md`.
- **Entra mit dem Microsoft-Konto (#326), Entra-API 0.4.1:** Im öffentlichen Service meldet man sich wahlweise direkt bei Microsoft an, mit
  eigenem Passwort und zweitem Faktor; es gelten die Rechte des Kontos.
  **Übernahme nötig:** App-Registrierung anlegen und `DIENST_MICROSOFT_CLIENT_ID` setzen (`docs/OEFFENTLICHER-SERVICE.md`);
  ohne sie bleibt nur der bisherige Weg.
- **Entwurf der DSFA (#301):** `docs/DSFA-OEFFENTLICHER-SERVICE.md` mit Risiken, Massnahmen und offenen Punkten für die Schule.
- **Lokal in Docker starten (#328):** `start-docker.bat` (Windows) und `start-docker.command` (macOS, Linux) bauen den
  Connector-Service als Image, starten ihn und öffnen <http://localhost:8096>; erreichbar nur vom eigenen Rechner.
- **Lokalen Container aktualisieren (#331):** `docker-aktualisieren.bat` und `docker-aktualisieren.command` checken `main` aus,
  bauen das Image neu und ersetzen den Container; er heisst jetzt `eduksx-connectors`. Eigene Änderungen und `.env` bleiben.
- **Sechs neue APIs:** SBB (#318), Schulferien (#319), GeoAdmin (#320), Glossary (#321), IDA (#322, vorbereitet) und
  Confluence (#325).
  **Übernahme nötig:** Der Connector-Server bindet sie erst mit `<NAME>_API_KEY` ein (`einrichten.sh` ergänzt die Schlüssel).
- **Entra-API 0.3.0 (#323):** Benutzer:innen anlegen und ändern, Termine eines Kalenders, Folgeseiten mit `$skiptoken`.

### Behoben
- **Escola 2.3.1, Dokumente (#345):** Verweigert Escola den Zugriff, meldet die API 403 statt «nicht gefunden». Ein Modul hält ein Dokument
  damit nicht mehr für gelöscht, obwohl es noch im Dossier liegt.
- **Deepsign-API 0.5.1 (#263):** Der Connector-Server nimmt den Webhook von Deepsign unter `/deepsign/api/v1/webhook` an. Vorher
  verlangte er dort den API-Key, den Deepsign nicht kennt. Die Signatur bleibt Pflicht, alle anderen Pfade verlangen den Key.
- **Deepsign-API 0.5.0 (#330):** Unterschriftsfelder gehen je Datei mit (`fileSignatureFields`), das PDF kommt aus
  `files[].fileUrl`, wie es die offizielle Beschreibung verlangt. **Übernahme nötig:** `y` zählt ab dem unteren Rand.
- **Prüfung von Servernamen (#327):** läuft auch bei sehr langen Eingaben in gleichbleibender Zeit.
- **Fehlerformat am Connector-Server (#317):** Unerwartete Fehler und Störungen am Fremdsystem kamen dort als Text «Internal Server
  Error» (500) statt im gemeinsamen Format. Jetzt gelten auch hier `application/problem+json` und die Status 502 bis 504.
- **Escola-API (#317):** Schulmail setzen, Austritt und AHV-Nummer melden eine unbekannte Person als 404 statt 500.
- **Escola-Stundenplan-Abgleich (#317):** Eine leere Liste mit `loeschen: true` hätte den ganzen Stundenplan der Klasse gelöscht
  und wird jetzt abgelehnt (400). Unbekannte Klasse oder Zelle liefert 404 statt 500.
- **Störungen am Fremdsystem (#317):** Zeitüberschreitung (504), nicht erreichbar (503) und unlesbare oder unerwartete
  Antworten (502) melden alle APIs neu als solche; vorher kam «Interner Fehler» (500).
- **Einzel-Image der Escola-API (#305):** Das Image wird aus dem Wurzelordner des Repositorys gebaut und enthält `shared/`;
  vorher brach es beim Start ab. **Übernahme nötig:** `docker build -f apis/escola/Dockerfile -t escola-api .`

### Geändert
- **GitHub-Blueprint 0.17.0:** Meilensteine je API gelten als Versions-Meilensteine, darum bleibt ein so abgeschlossenes Issue
  geschlossen. «Einstellungen anwenden» verkraftet das API-Limit, die gemeinsamen Skills nennen das eigene Projekt. Dependabot
  prüft neu alle APIs sowie die npm- und Composer-Pakete des öffentlichen Service und der Testplattform DEV.
- **Einheitlicher Einstieg für lokales Docker (#346):** `docker/lokal.sh` baut und startet den Connector-Service wie in den anderen
  Modulen, ohne Rückfrage und mit Adresse und Commit am Schluss; `--nur-bauen` lässt den laufenden Container stehen.
  `start-docker` ruft ihn auf und braucht unter Windows neu Git für Windows. Der Container startet nach einem Neustart des
  Rechners wieder, Port und Microsoft-Angaben bleiben beim Ersetzen erhalten.
- **Öffentlicher Service (#317):** Die Oberfläche heisst «EduKSX-Connectors» statt «EduKSX-Connect»; so heisst im Modulregister
  ein anderes Modul. Konzept nachgeführt.
- **Erscheinungsbild des Service (#339):** Knopf in der Kopfzeile und Eintrag in der Suche für Theme (Orange, Blau, Violett,
  Neutral), Dichte, Ausrichtung, Animationen und Transparenz; gilt schon vor dem ersten Zeichnen. Behoben: Felder einer Zeile
  stehen auf gleicher Höhe, Auswahl- und Dateifelder wirken nicht mehr gesperrt, kurze Beschreibungen statt abgeschnittener,
  Tooltips bleiben im Fenster, Kopfzeile auf dem Handy einzeilig. SBB, Schulferien und GeoAdmin öffnen ohne Anmeldeschritt.
- **Oberfläche des Service (#339):** neu mit den Bausteinen aus `@eduksx/ui` 0.13.0: Seitenleiste, Suche mit Ctrl/⌘ K,
  Ansichtsbreite und Vollbild, Farbschema und Kontrast, `/sitemap`, eigene Adresse je System (`/systeme/escola`), Beta-Stempel
  (`DIENST_STUFE`) und selbst gehostete Schriften. Bau im `server/Dockerfile`; ohne Docker zuerst `npm ci` und `npm run build`
  in `server/oberflaeche`.
- **Zugang je Person (#317):** Escola-API 2.1.0, CMI-API 0.11.0, SL-Planer-API 0.4.0 und Deepsign-API 0.4.0 arbeiten in einer
  Sitzung des öffentlichen Service nur mit deren Zugang und Rechten (`shared/sitzung.py`). Ohne Sitzung ändert sich nichts.
  Jamf-API 0.2.1: `section` lässt sich mehrfach angeben.
- **Testplattform DEV: PHP-Pakete aktualisiert (#315):** Guzzle 8.8.1 (mit `guzzlehttp/psr7` 3.7.0), CommonMark 2.11.1 und
  sechs Symfony-Pakete 8.2.2; Lizenzen unverändert.
- **Testplattform DEV: OpenSpout 5.16.2 (#313):** Bibliothek für den Import von Excel- und CSV-Dateien von 5.16.0
  aktualisiert, sonst keine Änderung an Paketen; Lizenz unverändert MIT. Neu prüft ein Test das Lesen einer Excel-Datei.
- **Traefik per Digest und ohne Zugriff auf Docker (#307):** Version 3.8.3 statt 3.6, Routen in `server/traefik/` statt in
  Docker-Labels; Kopfzeilen, die einen Proxy-Kopf nachahmen (`X_Forwarded_For`), werden verworfen. Dependabot führt das Image nach.
- **CodeQL-Workflow auf Blueprint-Stand 0.15.0 (#302):** Sparregeln für Entwürfe und `concurrency` übernommen; die Datei
  gilt als eigene Datei, weil Dependabot die CodeQL-Action schneller nachführt als der Blueprint.
- **Protokolle am Server höchstens 30 Tage (#295):** Die Dienste schreiben ins Systemjournal, `server/protokolle.sh`
  begrenzt es auf 30 Tage; der Deploy startet nicht, solange die Grenze am Server fehlt.
- **Testplattform DEV, letzte Protokollzeilen (#290):** Fehlerprotokoll des Webservers nur noch für schwere Störungen
  und ohne Absenderadresse, PHP schreibt selbst nichts ins Protokoll; jeder Protokollkanal trägt die Regel, und sie läuft vor der Maskierung (vorher blieb der
  Text einer Ausnahme stehen, sobald die Maske ihn verändert hatte); das Image verwirft Mails ohne Mailserver, statt sie
  ins Protokoll zu schreiben; die Prüfspur
  wird nach 90 Tagen gelöscht (`testplattform:pruefspur-aufraeumen`). Der Zeitplan läuft neu im Container mit – damit
  greifen auch die Fristen von Sicherheits- und Mailprotokoll erst jetzt.
- **Schalter für Fehlertexte technisch befristet (#291):** `CONNECTORS_FEHLERTEXT_PROTOKOLL` nimmt neu ein Ablaufdatum
  (`JJJJ-MM-TT`, höchstens 7 Tage voraus) und wirkt bis und mit diesem Tag; danach steht von selbst kein Fehlertext
  mehr im Protokoll. Gilt für die Python-APIs (`shared/vertrag.py`, `fehlertext_bis`) und die Testplattform DEV
  (`LogRule::enabled`). Die Warnung beim Start nennt das Datum oder meldet, dass der Schalter nicht wirkt.
  Ein Datum weiter voraus wirkt, sobald es innerhalb von 7 Tagen liegt. **Übernahme nötig:**
  `CONNECTORS_FEHLERTEXT_PROTOKOLL=1` schaltet nichts mehr ein.
- **Testplattform DEV protokolliert nach derselben Regel (#288):** Zeilen zu Ausnahmen tragen nur Art und Stelle im
  Code, nicht mehr den Text der Ausnahme und nicht die Benutzer-ID (`App\Logging\LogRule`); der Text bleibt nur mit
  `CONNECTORS_FEHLERTEXT_PROTOKOLL` (siehe oben) stehen. Der Kanal `stderr` des Containers nutzt neu Format und Maskierung aus
  `eduksx/core`, der Webserver im Image schreibt kein Zugriffsprotokoll mehr, der Dateikanal `daily` behält 30 Tage.
- **Protokolle einheitlich nach der Regel «nur Pfad-Muster» (#259):** Das Zugriffsprotokoll (`connectors.anfrage`)
  schreibt das Muster der Route (`/escola/api/v1/persons/{pid}`) statt des konkreten Pfads; ohne getroffene Route
  steht `(keine Route)`. Fehler der Fremdsysteme stehen nur noch mit Ort und Art der Ausnahme da; der maskierte Text
  kommt nur mit dem neuen Schalter `CONNECTORS_FEHLERTEXT_PROTOKOLL` dazu (Fehlersuche, vorübergehend). Die
  Escola-Anmeldung protokolliert keinen Benutzernamen, keine Adressen, Cookies und Meldungen mehr, Deepsign keine
  Dokument-Kennungen; Aufrufe an Fremdsysteme tragen die `request_id`. uvicorn läuft ohne eigenes Zugriffsprotokoll
  (`--no-access-log` in beiden Dockerfiles und den Startskripten). **Übernahme nötig:** Wer das Protokoll auswertet,
  findet dort Muster statt Pfaden; eigene Startbefehle um `--no-access-log` ergänzen. Unerwartete Fehler (500)
  protokolliert die Schicht selbst mit Art und Stelle im Code und antwortet als `problem+json`; uvicorn schreibt dazu
  nichts mehr. Ist der Schalter gesetzt, steht beim Start eine Warnung. Aufbewahrung der Server-Protokolle: 30 Tage
  festgelegt, Zugriff Betrieb und Entwicklung; die Löschung am Server und die Bestätigung durch die Schule sind offen
  (`docs/DATENSCHUTZ.md`).

### Sicherheit
- **Protokoll aller APIs (#317):** Fehlertexte (nur mit `CONNECTORS_FEHLERTEXT_PROTOKOLL`) enthalten keine Token und keine Abfrageteile
  von Adressen mehr; `httpx` protokolliert in allen APIs keine Adressen. Das Abruflimit zählt bei IPv6 je /64-Netz.
- **Ausgehende Aufrufe abgesichert (#298):** Alle APIs rufen Fremdsysteme nur noch über HTTPS (Port 443) und nur an
  öffentlichen Adressen auf (`shared/ausgehend.py`). Der Name wird je Aufruf einmal aufgelöst und geprüft, verbunden wird
  genau mit dieser Adresse. Das gilt auch für Adressen aus Antworten der Fremdsysteme (`documentUrl` von Deepsign, `next` vom
  SL-Planer). Die Testplattform DEV folgt beim Laden der Beschreibung keinen Weiterleitungen mehr. **Übernahme nötig:** Steht
  ein Fremdsystem im eigenen Netz, auf einem anderen Port oder nur mit `http` bereit, seinen Namen in
  `CONNECTORS_INTERNE_ZIELE` eintragen (`name:port` bzw. `http://name:port`); ein Proxy aus der Umgebung
  (`HTTPS_PROXY`) gilt für diese Aufrufe nicht mehr.
- **Abruflimit lückenlos (#298):** Es gilt neu auch für jede einzeln gestartete API, nicht nur am Connector-Server. Ein
  ungültiger Wert in `CONNECTORS_LIMIT_PRO_MINUTE` schaltet es nicht mehr aus, sondern gilt als Vorgabe (120); nur `0` schaltet aus.
- **Basis-Images per Digest festgelegt (#305):** Alle `FROM`-Zeilen in `server/`, `apis/escola/` und `testplattform-dev/`
  nennen den Digest; Dependabot schlägt neue Stände wöchentlich vor, der Workflow «images» baut die Images bei Änderungen.
- **Fehlertexte des Fremdsystems bleiben im Protokoll (#264–#278):** Escola- und CMI-API geben bei Antworten des
  Fremdsystems (409, 502, Schrittlisten der Abläufe) und bei unerwarteten Fehlern nur noch eine allgemeine Meldung
  zurück; die Einzelheiten stehen unter der `request_id` der Antwort im Protokoll (`shared/vertrag.py`, `allgemein`).
  Eigene Eingabemeldungen (400, 404, z. B. «geschlecht muss w, m oder d sein») bleiben lesbar. **Übernahme nötig:**
  Abnehmer, die bisher den Text von 409/502 oder `fehler` in Schrittlisten auswerten, lesen neu `request_id` und den
  Statuscode; `status_cmi` bleibt. Auch die Schritt- und Ergebnislisten im Escola-Client und die Meldung von Escola
  bei HTTP 422 (Absenzen) sind umgestellt. **Datenschutz:** Das Protokoll enthält damit neu Texte der Fremdsysteme;
  sie können Personendaten enthalten (z. B. Namen). Der Text wird vor dem Schreiben maskiert (E-Mail-Adressen, GUIDs,
  AHV-Nummern, Daten, längere Ziffernfolgen) und auf 200 Zeichen gekürzt; Namen erkennt die Maske nicht. Frist und
  Zugriff auf das Protokoll sind offen (`docs/DATENSCHUTZ.md`, #259).

### Hinzugefügt
- **Vertragsversion und Vergleich in der CI (#249):** `/plugin.json` jeder API nennt `x-eduksx.vertrag` (`1.0`).
  `python3 pruefen.py` vergleicht die Beschreibung mit dem abgelegten Stand `apis/<name>/vertrag.json`; ein entfernter
  Endpunkt oder ein geänderter Pfad ohne höhere Vertragsversion lässt die Prüfung scheitern. Neuer Stand mit
  `python3 pruefen.py --stand-schreiben`; Ablauf in `docs/konventionen.md` «Vertragsversion».
- **Schlüsselwechsel, Bearer und Abruflimit (#248):** `<NAME>_API_KEY_VORHER` gilt neben `<NAME>_API_KEY`, bis er
  entfernt wird; `Authorization: Bearer` wird zusätzlich zu `X-API-Key` angenommen; der Connector-Server begrenzt die
  Abrufe je API für den gültigen Schlüssel, sonst je Absender (`CONNECTORS_LIMIT_PRO_MINUTE`, Vorgabe 120) und antwortet darüber mit 429 und
  `Retry-After`. Ablauf des Wechsels in `server/README.md`.
- **Gemeinsamer Vertrag für alle APIs und den Server (#247):** `shared/vertrag.py` liefert `X-Request-Id` in jeder
  Antwort und im Protokoll, Fehler als `application/problem+json` mit `request_id` (bisherige Felder wie `detail`
  bleiben) sowie `GET /up` und `GET /health` ohne Schlüssel. Abwärtskompatibel; beschrieben in `docs/konventionen.md`.

### Doku
- **Reihenfolge der Prüfung am echten System (#245):** zuerst Escola (#279), dann Deepsign (#280), dann CMI (#281);
  je Folge-Issue eine Testliste, Beginn nur lesend.
- **`docs/DATENSCHUTZ.md` ausgefüllt (#244):** Datenflüsse je API, Speicherung (nur Arbeitsspeicher), Protokolle,
  Zugriff, Drittanbieter und Sicherung, je Punkt mit Status; offene Punkte sind benannt.
- `CLAUDE.md` mit Abschnitt «Arbeitsweise»: Grundsätze (Konzepte, Datenschutz, Bedienbarkeit, Geschwindigkeit,
  Wartbarkeit), Tokenkosten, Fragen und Entscheide als Kachel mit Empfehlung und «Eigener Text»
  (my-github-blueprint #176).
- Plan «Vertrag der Connectors nach Plattform-Standard» (#242): `docs/PLAN-VERTRAG-2026-12.md` mit Abgleich gegen den
  API-Standard, Vorschlag je Regel (angleichen oder Ausnahme), Reihenfolge und den fünf Entscheiden von Markus vom 17.12.2026 (unter anderem: eigener Vertrag, Pfade künftig
  englisch, PHP-Client als eigenes Paket). Kein Code.

### Geändert
- **`eduksx/core` kommt von Packagist (EduKSX-Core #166):** `testplattform-dev/composer.json` bezieht das Paket nicht mehr über eine Git-Quelle;
  der Eintrag `repositories` entfällt, `composer.lock` ist nachgeführt. Version unverändert (0.8.0).
- **Bruch – alle Pfade englisch unter `/api/v1/` (#250, Vertrag 2.0):** Alle 372 fachlichen Endpunkte der zehn APIs
  heissen englisch (kebab-case) und liegen unter `/api/v1/…` (z. B. `GET /klassen/{klasse_id}/absenzen` →
  `GET /api/v1/classes/{class_id}/absences`). Alte Pfade liefern `404`, es gibt keinen Alias und keine Weiterleitung.
  Feldnamen (Request, Response, Query) bleiben unverändert; einzelne Pfadparameter heissen neu (`{klasse_id}` →
  `{class_id}`, `{dokument_id}` → `{document_id}`, `{tag}` → `{day}` …). `/plugin.json`, `/up`, `/health`, `/openapi.json`,
  `/docs` und die Seiten `/login`, `/testseite` bleiben an der Wurzel. Endpunkt-IDs aus dem Pfad ändern sich mit;
  `x-eduksx.vertrag` steht auf `2.0`, die Module der APIs auf je eine neue Version (Escola 2.0.0). **Abnehmer müssen
  alle Aufrufe umstellen** (Intranet-Plugin, Testplattform DEV, Registry), ausserdem bei Deepsign die Webhook-Adresse
  `POST /api/v1/webhook`. Zuordnung alt → neu: `docs/PFADE-ZUORDNUNG-2026-12.md`. `pruefen.py` verlangt das Präfix für
  jeden Endpunkt; ein Test belegt je API, dass alte Pfade `404` liefern. Testplattform DEV: Testobjekt-Prüfung folgt den
  neuen Pfadparametern (`class_id`, `membership_id`, `teacher_id`, `document_id`).
- **Übernahme nötig – gemeinsame Prüfung des API-Keys (#239):** Alle APIs und der Baukasten prüfen `X-API-Key` über
  `shared/zugang.py`. Der Connector-Server bindet eine API nur noch ein, wenn ihr `<NAME>_API_KEY` gesetzt ist
  (`/health` nennt die übrigen unter `ohne_schluessel`). Vor dem nächsten Update des Servers in `connectors.env` alle
  zehn Schlüssel setzen; `einrichten.sh` erzeugt sie neu für alle APIs. Lokal bleibt alles wie bisher.
- README und AGENTS.md: Umgang mit Daten und Testvorlagen nachgeführt (#238) – es ist nicht vorgesehen, dass die
  Connectors Personendaten speichern; Testvorlagen sind erfunden oder pseudonymisiert.

### Hinzugefügt
- Fremd-APIs aus dem Intranet übernommen (Zielbild «schärfere Trennung», 11.12.2026): neue Durchreiche-APIs
  ClickTime 0.1.0 (#224, 52 Endpunkte), Entra 0.1.0 (#225), Jamf 0.1.0 (#226), Inventory360 0.1.0 (#227),
  ePost 0.1.0 (#229, Testumgebung, Versand gesperrt) und LMVZ 0.1.0 (#230, inoffiziell); Deepsign-API 0.2.0 mit allen
  übrigen Endpunkten des Intranet-Plugins (#228). Gemeinsamer Baukasten `shared/fremd_api.py` mit Tests
  (`shared/fremd_testhilfe.py`); Connector-Server lädt die neuen APIs automatisch. Die Intranet-Plugins bleiben
  unverändert in Betrieb
- Testplattform DEV 0.1.0 in `testplattform-dev/` (#209–#217, Konzept `docs/KONZEPT-TESTPLATTFORM-DEV.md`):
  Laravel 13 + Inertia/React mit `eduksx/core` und `@eduksx/ui`, erweiterte Seitenleiste pro API und
  Endpunkt-Gruppe (#209); Anmeldung mit 2FA, Rollen Lesen/Bearbeiten/Projektleitung, Audit-Protokoll (#210);
  Zustände Simulation / Live lesen / Live schreiben mit Schreibschutz (befristet, 2FA, Bestätigungswort, nur
  Testobjekte, Probelauf vorher; #211); Endpunkt-Tester aus `plugin.json` und Escola-Anmeldung mit Sitzung auf dem
  Server (#212); Testfälle und Testläufe (#213); Import-Assistent Escola (Klassenimport WF-11, Text für Escola,
  Klassenbeginn, Kontrolle; #214) und CMI (Kontakte; #215) mit Vier-Augen-Freigabe; Mail aus CORE mit
  DEV-Umleitung und Benachrichtigungen (#216); Dockerfile und Compose für DEV (#217). `pruefen.py` führt die
  PHP-Tests aus, wenn PHP 8.5 vorhanden ist
- Testplattform DEV: Escola-Import auch vollständig per API (E4, #221) – Schüler:innen mit `POST /schueler`, Eltern
  mit `POST /schueler/{id}/bezugspersonen`, je Import wählbar neben dem Weg «Text»
- Workflow `testplattform-dev.yml`: Pint, TypeScript, Build und PHP-Tests der Testplattform DEV mit PHP 8.5 (#222)
- Connector-Server (#52) in `server/`: alle APIs in einem Prozess unter `/escola`, `/cmi`, `/slplaner`, `/deepsign`;
  Dockerfile, `compose.yaml` mit Traefik (HTTPS) und Testplattform DEV für den eigenen Infomaniak-VPS,
  Einrichtungsskript `einrichten.sh`, Deploy-Workflow `deploy-dev.yml` (nur von Hand); Tests in `pruefen.py`

### Geändert
- Testplattform DEV: Vier-Augen bei Importen standardmässig aus, die Projektleitung gibt selbst frei
  (E3, #220; `TESTPLATTFORM_IMPORT_FOUR_EYES=true` schaltet es ein)

### Geändert
- GitHub-Blueprint von 0.10.0 auf 0.11.0 aktualisiert (#207): Prüfsummen der Blueprint-Dateien in
  `.github/blueprint/DATEIEN`, Schema-Prüfung von `blueprint.toml`, Updates nur aus veröffentlichten Releases,
  Release fortsetzbar und nur mit SBOM; neue Einstellungen `versionierung.release_workflow = "release.yml"`,
  `aktualisieren.eigene_dateien = []`, `[renovate]` (leer). `docs/GITHUB-ABLAUF.md` angeglichen
- GitHub-Blueprint von 0.8.1 auf 0.10.0 aktualisiert (#205): neuer Workflow `issue-status.yml` entfernt beim
  Schliessen die Status-Labels (offene Testliste öffnet das Issue wieder); Release-Regel in `release.yml` – finale
  Repo-Version erst mit leerem Meilenstein «X.Y.Z – …» (`versionierung.meilenstein_pflicht = true`); `release.py`
  kennt DEV- und Beta-Stufen (`dev-version`, `build-info`). `docs/GITHUB-ABLAUF.md` angeglichen
- GitHub-Blueprint von 0.7.3 auf 0.8.1 aktualisiert (`apply.py --aktualisieren --nur-dateien`): «Konformität
  prüfen» läuft auch nach einem Blueprint-Update und meldet das Ergebnis an den Blueprint (`[konformitaet] melden`).
  CodeQL-Issues unverändert: `codeql_issues.py` ist bereits auf dem Stand von Blueprint 0.7.4
- CodeQL-Funde wieder als Issues; als «Nicht geplant» geschlossene Issues werden nicht neu angelegt (Fix in
  `.github/blueprint/codeql_issues.py`, vorab vor der Übernahme in den Blueprint)

### Behoben
- Testplattform DEV: Für «Live schreiben» zählt nur ein Probelauf gegen das Live-System, nicht einer aus der
  Simulation (#211, gefunden beim Beta-Test); Texte im Escola-Import per API vereinfacht (#221)
- CodeQL-Funde: Escola-API 1.19.11 (Weiterleitung nach der Anmeldung nur auf bekannte Seiten, API-Key beim Start
  nicht mehr teilweise ausgegeben; #88–#92), CMI-API 0.9.1 (Schuljahr-Ausdruck; #93), Testplattform 0.3.1 (statische
  Dateien nur aus fester Liste; #125–#127)

### Geändert
- Workflow `branches-aufraeumen` löscht wöchentlich erledigte Branches (Stand eines gemergten PRs oder vollständig
  in main); von Hand zuerst als Probelauf.
- Meilensteine pro API versioniert («Escola-API 1.20.0», «CMI-API 0.10.0», «SL-Planer-API 0.3.0»); Regel in
  AGENTS.md und `docs/GITHUB-ABLAUF.md`
- Repository öffentlich mit proprietärer Lizenz (`LICENSE`: alle Rechte vorbehalten); `blueprint.toml` entsprechend,
  Einstellungen von Hand als erledigt vermerkt; neu Workflow «CodeQL erweitert»
- Unterordner je API berücksichtigt: Dependabot prüft die `requirements.txt` von Escola, CMI, SL-Planer, Vorlage
  und Testplattform; `docs/third-party.json` und `docs/LIZENZEN.md` um fastapi, uvicorn, httpx, beautifulsoup4,
  lxml und pytest ergänzt (`third_party.py --erfassen` liest nur die `requirements.txt` im Hauptordner)
- GitHub-Blueprint von 0.1.0 auf 0.7.3 aktualisiert (`apply.py --aktualisieren --nur-dateien`): Skripte und Workflows
  nachgeführt; neu die Workflows «Blueprint aktualisieren», «Branch aufräumen», «Einstellungen anwenden» und
  «Konformität prüfen», dazu `CODE_OF_CONDUCT.md`, `docs/DATENSCHUTZ.md`, `docs/LIZENZEN.md` und
  `docs/PROJEKTSTAND-ARCHIV.md`. In `.github/blueprint.toml` Topics, Website, Datenschutz (Personendaten,
  vertraulich, IDG ZH, öffentliches Organ) und Umgebungen (test, produktion) ergänzt

### Hinzugefügt
- Deepsign-API 0.1.0 (`apis/deepsign`, Port 8083): PDFs über Deepsign fortgeschritten unterschreiben lassen
  (AES, ZertES) – anlegen mit Unterzeichnenden und Feldern, starten, Status (höchstens alle 15 Min.), erinnern,
  zurückziehen, signiertes PDF, löschen (`DEEPSIGN_LOESCHEN`), Webhook mit HMAC; Protokolle ohne Personendaten;
  nach öffentlicher Doku, Tests gegen nachgebautes Deepsign, nicht live. Workflow WF-28

## [0.1.0] – 2026-12-06

### Hinzugefügt
- Escola: `ESCOLA-SUPPORT.md` – Anfrage zum Personenimport mit Escolas Antworten und unserem Stand
- Escola: `felder/EXPORT.md` und `export.json` je Exportfeld mit API-Aufruf zum Lesen und Schreiben (204 lesbar, 173 schreibbar)
- Escola: Feldlisten `apis/escola/felder/` – Export 227 Felder (`EXPORT.md`), Import 150 Zielfelder und Escolas
  Import-Feldliste aus dem Support-Artikel mit Abgleich (`IMPORT.md`), maschinenlesbar als JSON
- Escola: `apis/escola/FELDER.md` – alle speicherbaren Felder live erhoben (API 100, Import 150, Export 92 je Person)
  mit Zuordnung API ↔ Import ↔ Export
- Testplattform 0.3.0: Seite «Dokumentation» je API (`#/doku/<api>`) mit Endpunkten nach Themen, Parametern und
  Body-Feldern; auf GitHub Pages ohne laufende API lesbar (Beschreibung jeder API wird beim Bau als
  `manifeste/<api>.json` abgelegt; `pages.yml` installiert dafür die Abhängigkeiten der APIs)
- `plugin.json`: Themen-Reihenfolge und -Beschreibung in `x-eduksx.gruppen`
- Escola-API 1.19.4: Endpunkte in 14 Themen gruppiert (`escola_api/themen.py`, Test: jeder Endpunkt genau ein Thema)

### Behoben
- Escola-API 1.19.10 (#15): `GET /personen/{id}/rollen` 404 nach SuS-Listen – lädt «alle aktiven Personen» und
  wiederholt einmal. Testlauf WF-01 bis WF-10 über die API in `WORKFLOWS.md` dokumentiert
- Escola-API 1.19.9 (#15): Klassenliste leer, nachdem im Browser «Arbeitsgruppen» geöffnet war – Escola merkt sich
  den Unterbereich pro Benutzer über Sitzungen hinweg; die Klassenauswahl gibt es nur im Stundenplan, darum immer
  `admin.php?page_request=6&sub_k=4`. Arbeitsgruppen: zusätzlich `application.php` `initial=1` wie die Seite
- Escola-API 1.19.8 (#15): Arbeitsgruppen einer SuS – in der Escola-Oberfläche mitgelesen: vor dem Lesen kommt
  `assignments.php` `mode=2&updateStudent=1`; das Öffnen der Seite «Arbeitsgruppen» (1.19.7) half nicht und liess
  Klassen- und SuS-Listen leer, weil Escola sich den Unterbereich merkt – entfernt, Klassenliste mit Rückfall auf `sub_k=10`
- Escola-API 1.19.7 (#15): `POST /schueler`/`/personen` mit `felder` meldete 500, obwohl die Person angelegt war
  (`show_reiter.php` antwortet direkt danach mit 400) – Personenverwaltung wird neu geöffnet und einmal wiederholt;
  scheitern die Felder trotzdem, kommt 201 mit ID und Fehler. Arbeitsgruppen einer SuS: zusätzlich die Seite
  «Arbeitsgruppen» öffnen (nur «SuS-Zuordnungen» genügte live nicht)
- Escola-API 1.19.6 (#15): `POST /mitarbeitende` las vor dem Setzen der Schulmail alle Personen ein zweites Mal
  ein (live über 20 Minuten); jetzt wird der in der Vorprüfung gelesene Index verwendet
- Escola-API 1.19.5 (#15): `GET /schueler/{id}/arbeitsgruppen` lieferte in einer frischen Sitzung 500
  (Escola antwortet auf `assignments.php` nur mit «Es ist ein Fehler aufgetreten.», solange die Seite
  «SuS-Zuordnungen» nicht geöffnet ist); die Seite wird jetzt vorher geöffnet, sonst 502 mit klarer Meldung
- Escola-API 1.19.3 (#59): `POST /schueler` legte SuS in die Klasse der Escola-Sitzung statt in `klasse_id`;
  jetzt wird die Zielklasse vorher aktiviert und danach in der Schullaufbahn geprüft (`klasse_geprueft`, `warnung`)

### Geändert
- Escola (#71): Personengruppe «Ausgetreten» eingerichtet (Schreibrecht und Rollen-Konfiguration für die
  Administrator:innen); WF-02 Rollenwechsel live geprüft, Einrichtung im README beschrieben
- Escola-API 1.19.2 (#9): Absenzen live mit einer Test-Absenz geprüft (Testperson in TEST_A1a, danach gelöscht);
  Ausgabe flach mit Datum in Schweizer Zeit, `?roh=true` für die Escola-Felder
- Escola-API 1.19.1 (#4, #13): mit Testdaten live geprüft – App-Status erkennt «App (manuell) aktiviert» (das
  Symbol der Gerätezeile ist auch dann rot), neu `app_manuell` und `app_eingeloggt`; Zellen im Stundenplan von
  Arbeitsgruppen trennen `arbeitsgruppe`, LP-Kürzel und Zusatz richtig
- Escola-API 1.19.0 (#3, #4, #9, #11, #13): Erkundung 28.11.2026 an den Testobjekten – Dokumente im
  Schülerdossier über Escolas REST lesen, hochladen und löschen (Schalter `ESCOLA_DOKUMENTE`, ersetzt die
  501-Platzhalter; `/dokumente/struktur` entfällt), Absenzen über `/escola/api/absences` (`/klassen/{id}/absenzen…`,
  `/schueler/{id}/absenzen`), App-Status `/personen/{id}/app` und `/klassen/{id}/eltern?app=true|nur_ohne_app=true`,
  Stundenplan von Arbeitsgruppen `/arbeitsgruppen/{id}/stundenplan`, Rechte auch fürs kommende Schuljahr (#11);
  Hochladen/Löschen von Dokumenten und Rechte kommendes SJ live in Escola geprüft; Befund: in Escola sind ausser H_A1a noch
  keine Schüler:innen erfasst, Absenzen/Dossier/Noten ohne Daten
- Escola-Doku (README › Personenimport, WORKFLOWS WF-11/L10, #2): Escolas Import-Korrekturen am 27.11.2026 live
  nachgeprüft – Abteilung (Firma), PLZ Geschäft, Berechtigung (EB/IB/Keine, mit ÜBERSCHREIBEN auch bei verknüpften
  Vertreter:innen), Vertreter-Geburtstag, Ja/Nein-Felder inkl. Jod, Auto-Matching, eigene Adresse neuer SuS;
  Umgehungen (Spalte weglassen, Berechtigung nachträglich per API) entfallen
- CMI-API 0.7.1 (#36): Klassenwechsel wie «Klassenumteilung» in CMI – Schullaufbahn bleibt, bisherige
  Klassenzuteilung endet am Vortag, neue Zuteilung mit eigener Dauer

### Hinzugefügt
- Testplattform 0.1.0 (#41, #43): Webseite zum Testen aller APIs (`testplattform/`, Port 8090,
  `start-testplattform.command`/`.bat`); jede API ist ein Plugin mit eigener Testseite, Tester mit Beispielwerten,
  Probelauf, Bestätigung für schreibende Aufrufe, Datei-Upload, Escola-Anmeldung mit 2FA und Protokoll
- Testplattform 0.2.0: ein Doppelklick startet alle APIs und die Plattform, fehlende `.env` mit Schreiben aus (#50);
  Oberfläche auch auf GitHub Pages (`pages.yml`), ruft die lokal laufenden APIs direkt auf; APIs erlauben dafür
  Aufrufe von der Pages-Adresse (CORS, `EDUKSX_CORS_ORIGINS`) (#51)
- Plugin-Beschreibung je API (#42): `GET /plugin.json` aus OpenAPI + `api.json` im Format des Intranets
  (`shared/plugin_export.py`), Prüfung in `pruefen.py`, Export für das Intranet (#48)
- Escola-API 1.18.0 (#44), CMI-API 0.9.0 (#45), SL-Planer-API 0.2.0 (#46), Vorlage 0.2.0 (#47): Beschreibungen
  für alle Endpunkte, `api.json` → `plugin`
- CMI-API 0.8.0 (#38): `POST /zeugnisse` – Zeugnis-PDFs gesammelt in die Lernendendossiers ablegen
- Escola-API 1.17.0 (#39): Zeugnisse aus dem Zeugnis-/Formular-Archiv lesen und als PDF herunterladen
  (`/schueler/{id}/zeugnisse`, `/klassen/{id}/zeugnisse`), Schalter `ESCOLA_ZEUGNISSE`
- Escola-API 1.16.0: Schullaufbahn lesen, Klassenbeginn setzen (pro SuS und pro Klasse, z. B. ab 1.8.), weil
  Import und Transfer in Escola nur ab heute einteilen (L19); Erkenntnisse zum Escola-Personenimport in README und
  WORKFLOWS (WF-11, #2), u. a. Abbruch durch die Spalte „Vertreter 1 Abteilung (Firma)“
- CMI-API 0.7.0 (#36): Klasseneinteilung nach dem Modell von CMI Schule (Schullaufbahn, Klassenzuteilung,
  Klassenstufe, Eintrittsgrund); Klassenstufe beim Anlegen einer Klasse
- CMI-API 0.6.0 (#36): Schul- und Externes Schulklassendossier anlegen (`POST /klassen`); Testklassen in CMI
- CMI-API 0.5.0 (#32): Dokumente in beliebigen Ordner/Unterordner eines Dossiers ablegen (Pfad oder GUID),
  Ordner der Vorlagen werden nicht neu angelegt; Ablage in CMI erkundet (`ERKUNDUNG.md`)
- CMI-API 0.4.0 (#30): `POST /kontakte`, `PATCH /kontakte/{guid}`, `POST /schueler` (Kontakt + Lernendendossier),
  `POST /mitarbeitende` (Kontakt + Personaldossier, Vorlage je Standort); Erstellen der Dossiers in CMI erkundet
- CMI-API 0.3.0 (#27): Kontakt-Sync mit allen Feldern der CMI-Oberfläche, Felder leeren, mehrere Adressen nach
  Adressart mit Gültigkeit; Schreibweise der CMI-Oberfläche in `apis/cmi/ERKUNDUNG.md` (Test am Kontakt _TEST)
- CMI-API 0.2.0 (#25): Kontakt vollständig lesen (Adressen, Dossiers, Schule, Bezugspersonen, Notfallkontakte,
  Haushalt, technische Details; Zahlungs- und Gesundheitsdaten nur mit `CMI_SCHUETZENSWERT=1`); Erkundung des
  CMI-Mandanten in `apis/cmi/ERKUNDUNG.md` (nur Typen und Felder, keine Personendaten)
- CMI-API 0.1.0 (`apis/cmi`, #23): Kontakte synchronisieren bzw. anlegen, Schüler- und Personaldossier
  erstellen, SuS in Klassen einteilen/umteilen, Dokumente ins Dossier hochladen; Probelauf, Kontrolle nach dem
  Schreiben, keine Lösch-Endpunkte; nach Swagger des CMI-Connectors, Tests gegen nachgebautes CMI; Workflows WF-23–26
- SL-Planer-API 0.1.0 (`apis/slplaner`, nur lesen): Ressourcen Soll/Ist, Einheiten, Personen, Pensenplanung aller
  Bereiche, Pensen, Personaldossier/MAB hinter eigenem Schalter; CSV-Ausgabe; Tests gegen nachgebauten SL-Planer
- GitHub-Blueprint angewendet: Labels, Meilensteine, Formulare, Workflows (Prüfungen, Release, Installer-ZIP,
  Fremdkomponenten), CLAUDE.md/AGENTS.md, Übergabe und Projektstand, Steckbrief `docs/PROJEKTSTART.md`
- `pruefen.py`: Tests aller APIs und gültige Modul-Versionen; `VERSION` (Repo 0.1.0); `apis/*/api.json` (Modul-Versionen)
- Escola-API 1.15.0: Stundenplan-Abgleich (#6), Felder pro Klasse (#8); 1.14.0: Klassenlisten, Eltern einer Klasse,
  Import-Vorprüfung; 1.13.0: Startdateien, Login an Escola angepasst und live bestätigt, Testseite «Daten lesen»

### Entfernt
- Workflow `tests.yml`: doppelte Prüfung, `pruefungen.yml` führt dieselben Tests über `pruefen.py` aus

### Sicherheit
- Testdaten (`apis/escola/tests/`) und Archiv `_old/` pseudonymisiert: erfundene Namen und Kürzel statt echter
  Lehrpersonen, auch im ZIP unter `_old/pakete/`; Escola-IDs bleiben (#17);
  ebenso die Kopien im Claude-Projekt ESCOLA
