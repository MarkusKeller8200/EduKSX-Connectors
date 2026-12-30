# Übergabe an einen neuen Chat – EduKSX-Connectors

Stand: **2026-11-28 (01:00)** – Escola-API 1.19.0 auf Branch `funktion/escola-erkundung-28-11` (Dokumente #3, App-Status #4, Absenzen #9, AG-Stundenplan #13; nicht live: Hochladen/Löschen, Zustand «App aktiviert»). Davor **2026-11-27 (23:45)** – Escolas Import-Korrekturen live nachgeprüft, alle Fehler behoben (Doku WF-11/L10, #2); Testpersonen ID 723–734 danach gelöscht. Davor **2026-11-27 (16:00)** – Testplattform 0.1.0 und Plugin-Beschreibung je API (#41–#48, Meilenstein 0.1.0) auf Branch `funktion/41-testplattform` (PR #49, baut auf PR #40 auf), Intranet-Gegenstück sek-intranet#229 (PR #230); davor **2026-11-25 (12:00)** – CMI-API 0.1.0 (#23) gebaut, nicht live; davor 2026-11-24 (13:00): Escola-API 1.16.0 auf Branch `escola-klassenbeginn-import` (Klassenbeginn L19, Importerkenntnisse WF-11); davor 2026-11-16 (14:00): #17 umgesetzt (Repo und Claude-Projekt pseudonymisiert), doppelter CI-Workflow `tests` entfernt; GitHub-Blueprint angewendet; Escola-API 1.15.0 auf `main`, Login live bestätigt,
Lesen live geprüft; Meilenstein «0.1.0 – Escola live getestet» mit #2–#15 freigegeben, noch kein Release.
[PROJEKTSTAND.md](PROJEKTSTAND.md) (aktuell), Konzepte in `docs/KONZEPT-*.md` (noch keine).
Kopien im Claude-Projekt ESCOLA: `claude/uebergabe.md` und `claude/projektstand.md` – bei jeder Übergabe beide Orte nachführen.

## Nachtrag 2026-12-29 (2) – Öffentlicher Service läuft (#374)

| Punkt | Status |
|---|---|
| <https://connectors-test.eduksx.ch> und <https://connectors.eduksx.ch>, nur SBB, Schulferien, GeoAdmin und Glossary, von aussen geprüft | Im Test |
| Testliste in #374 durch Projektverantwortliche:r | Offen |
| Überwachung auf dem Wächter ausgerollt am 30.12.2026 (MarKusSX-Operation #390) | 🟢 Erledigt |
| Systeme mit Personendaten erst nach DSFA (#301) und Test mit echten Konten (#375) | Offen |

## Nachtrag 2026-12-29 – Escola: Klassenlisten für EduKSX-Registry (#386)

| Punkt | Status |
|---|---|
| Escola-API 2.5.0: Anmeldung mit Kürzel und Zweck, `GET /api/v1/import-lists/classes`, `POST /api/v1/import-lists`, geprüft gegen einen Nachbau | Im Test |
| Am Server `ESCOLA_LISTEN_API_KEY` und `ESCOLA_SCHULEN` setzen (ohne sie ausgeschaltet), denselben Schlüssel in der Registry eintragen | Offen |
| Testschule mit erfundenen Kindern; Beschriftungen «Gesundheit & Ernährung» bestätigen; zwei Klassen mit dem Export aus Escola vergleichen | Offen |
| Dauer mit rund 100 Kindern messen (Frist 105 Sekunden, geschätzt 17 Escola-Aufrufe je Kind); wenn zu lang, Excel-Export von Escola prüfen | Offen |
| Vor echten Daten: Rechtsgrundlage, DSFA und Vertrag durch die Schule (Auflage 2292 der Registry), Punkte in `docs/DATENSCHUTZ.md` | Offen |

## Nachtrag 2026-12-29 – Deepsign-API: Punkte Z1 bis Z10 (#79)

| Punkt | Status |
|---|---|
| Z1–Z5, Z7 und Z9 mit der offiziellen Beschreibung belegt, Tabelle in `apis/deepsign/README.md` › ZU PRÜFEN | Erledigt |
| Deepsign-API 0.6.0: `signeeGroups`, `documentPolicy`, Erinnern nur an Eingeladene, 403 kein Anmeldefehler; gegen einen Nachbau geprüft | Im Test |
| Z6, Z8, Z10 und alle Live-Punkte: brauchen ein Testkonto bei DeepCloud (#280, noch `triage`) | Offen |
| Profil «deepsign-signature» kennt die Signee-Status `approved` und `obsolete` nicht (nur bei Zustimmenden und Gruppen); Entscheid in EduKSX-Architektur | Offen |

## Nachtrag 2026-12-28 (12) – CMI: Klassen, SuS und Mitarbeitende gesammelt lesen (#383)

| Punkt | Status |
|---|---|
| Aufbau der Objekte in CMI nachgesehen (nur lesend, nur Feldnamen notiert), `apis/cmi/ERKUNDUNG.md` | Erledigt |
| CMI-API 0.13.0: `GET /api/v1/classes/overview`, `/students`, `/employees`, geprüft gegen einen Nachbau | Im Test |
| Gegen das echte CMI prüfen: Form der Suche, Verweislisten in `GetEntities`, Dauer bei allen SuS | Offen |
| Weg für EduKSX-Registry: Module nutzen laut Konzept nur den internen Connector-Server, diese Abfragen brauchen die Anmeldung einer Person | Offen |

## Nachtrag 2026-12-28 (11) – CMI: Schuljahreswechsel planen (#366)

| Punkt | Status |
|---|---|
| Beide Wege (Sammelklassendossier, Planklasse) an Testobjekten aufgezeichnet, Protokoll in `apis/cmi/ERKUNDUNG.md` | Erledigt |
| CMI-API 0.12.0: `POST /api/v1/classes/plan` mit Probelauf, geprüft gegen einen Nachbau | Im Test |
| Endpunkt über den öffentlichen Service am Testdossier gegen CMI prüfen (Suche und `contextId` sind Annahmen) | Offen |
| In CMI bleiben: Schuljahr 2027/28, TEST_A2a 2027/28, TEST_Sammelklasse 2027/28 und die Planung am Testdossier | Erledigt |

## Nachtrag 2026-12-28 (10) – Image für den öffentlichen Service (#374)

- `[container]` in `.github/blueprint.toml` eingeschaltet, `container.yml` unverändert aus dem Blueprint 0.17.0. Ein Image für
  Connector-Server und Service, auch für #233 nutzbar. Lokal gebaut und mit `server/compose.prod.yaml` gestartet. Status: Im Test.
- Tags `vX.Y.Z` entstehen beim Release nicht von selbst (`release.yml` legt den Tag mit dem `GITHUB_TOKEN` an, das startet keine
  weiteren Workflows). prod-01 legt darum den Digest fest. Status: Offen.
- Noch zu tun: Tabelle in `docs/OEFFENTLICHER-SERVICE.md`, Abschnitt «Auf dem Server einschalten». Status: Offen.

## Nachtrag 2026-12-28 (10) – Testläufe nach 90 Tagen löschen (#367)

- `testplattform:testlaeufe-aufraeumen` täglich um 02:50, Frist `testplattform.test_runs.retention_days` (90 Tage). Testszenarien
  bleiben. Die Seite «Datenschutz» nennt die Frist. Status: Im Test.
- #366 (CMI «In Planung aufnehmen»): siehe Nachtrag (11). Status: Im Test.

## Nachtrag 2026-12-28 (9) – Escola «Alles» mit den vier restlichen Reitern (#357)

| Punkt | Status |
|---|---|
| Geschwister, Erreichbarkeit, Geräte und Passkeys in «Alles» (Escola-API 2.4.0) | Im Test |
| Gefüllte Geräte, Passkeys und Abwesenheiten an einer Testperson mit Escola vergleichen; bei TEST TEST (649) waren alle drei leer | Offen |

## Nachtrag 2026-12-28 (8) – Konzept des öffentlichen Service nachgeführt

- `docs/KONZEPT-OEFFENTLICHER-SERVICE.md` beginnt neu mit «Was noch offen ist» (O1–O9). Status: Im Test.
- Neue Issues mit `triage` in «0.3.0 – Server-Betrieb»: #374 (auf prod-01 einschalten), #375 (mit echten Konten prüfen).
  Status: Offen.

## Nachtrag 2026-12-28 (7) – Version 0.2.0 zusammengestellt, 0.3.0 geplant

- Auftrag von Projektverantwortliche:r (28.12.2026): 31 geschlossene Issues ohne API-Bezug stehen neu in «0.2.0 – Server absichern».
  «Nicht geplant» geschlossene Issues und CodeQL-Funde in `apis/` bleiben, wo sie sind. Status: Erledigt.
- 13 Issues aus dem Beta-Test gesammelt abgehakt, geschlossen und in 0.2.0: #290, #295, #298, #305, #317, #326, #328, #330, #331, #339,
  #349, #352, #356. Status: Erledigt.
- **Abgehakt heisst hier nicht geprüft:** Anmeldungen mit echten Konten (#317, #326, #330), Passwortmanager ausser Chromium (#349, #356)
  sowie Drosselung und neues Image auf TEST (#298, #305) sind weiterhin nicht belegt. Status: Offen.
- Neuer Meilenstein «0.3.0 – Server-Betrieb»: #52, #165, #219, #233, #234, #243, #251, #301, #367. Status: Offen.
- Offenes mit API-Bezug: Escola-API 2.4.0 (#279, #336, #357), Deepsign-API 0.6.0 (#280), CMI-API 0.12.0 (#281).
  Status: Offen.
- Geschlossen, weil leer: «Testplattform-DEV 0.1.0», «Vertrag nach Plattform-Standard», «Öffentlicher Service 0.1.0». Status: Erledigt.
- #285 ist mit PR #368 in `main` und darum in 0.2.0 statt 0.3.0. Dasselbe gilt für #299 (PR #370), auf
  Entscheid von Projektverantwortliche:r abgehakt und geschlossen. Status: Erledigt.
- Zweiter Auftrag (28.12.2026): auch die Issues im Test bei den APIs gesammelt abgehakt und geschlossen: #285, #318 bis #323, #325, #335,
  #345, #347. Nicht einzeln belegt, vor allem Escola «Alles» (#347), Import in TEST_A1a (#335), Entra (#323), Confluence (#325) und
  IDA (#322) mit echten Konten. Status: Offen.
- #7 und #10 sind nicht umgesetzt (hängen an der Antwort von Escola). Sie bleiben offen und stehen wieder auf «_1 bereit» statt
  «_3 Beta-Test» (Entscheid 28.12.2026). Status: Offen.
- Release 0.2.0: Pull Request «Version 0.2.0», veröffentlicht am 28.12.2026 (Tag `v0.2.0`). Nächste Version: 0.3.0.
  Status: Erledigt.

## Nachtrag 2026-12-28 (6) – Entscheide per Karte, Escola 2.3.1, Profile der Connectors

| Punkt | Status |
|---|---|
| #345: Escola verweigert den Zugriff auf ein Dokument → 403 statt 404 | Im Test |
| #335: CMI-Converter an die Korrekturen vom 27.11.2026 angepasst; Spaltennamen für Geburtstag, Firma, Abteilung sind Annahmen | Im Test |
| #285: `pruefen.py` und Tests prüfen Escola und Deepsign gegen die Profile aus EduKSX-Architektur (`shared/profile/`, Kopien) | Im Test |
| #299: Fusszeile mit fünf Links, Seiten `/datenschutz` und `/impressum` ohne Anmeldung (MV8-O1); in Chromium auf allen Seiten geprüft. Keine `sitemap.xml`, weil die Plattform mit `noindex` läuft | Erledigt |
| #299: Angaben zur Betreiberin (`TESTPLATTFORM_BETREIBERIN_*`, `TESTPLATTFORM_DATENSCHUTZ_KONTAKT`) auf dem Server eintragen | Offen |
| #336: lokales Werkzeug `apis/escola/werkzeuge/stundenplan2escola/`, nur mit erfundenen PDFs geprüft | Im Test |
| #336: Lauf mit den echten PDFs beider Schulhäuser (lokal, Projektverantwortliche:r), danach Probelauf in TEST_A1a | Offen |
| #357: alle vier restlichen Reiter freigegeben; umgesetzt, siehe Nachtrag (9) | Im Test |
| Öffentlicher Service: prod-01 von EduKSX (E11), Betreiberin (E22). Vor dem Aufschalten den Platz auf prod-01 prüfen | Offen |
| Voranfrage an die Datenschutzbeauftragte und Anfrage an Escola zur Anmeldung (#22): Entwürfe liegen vor, Projektverantwortliche:r verschickt | Offen |
| Lesen echter Daten im lokalen Docker erlaubt, Freigabe der Schule steht aus (`docs/DATENSCHUTZ.md`) | Offen |
| Neue Issues: #366 (CMI «In Planung aufnehmen»), #367 (Testläufe nach 90 Tagen löschen), EduKSX-Architektur #476 (Profil für den PHP-Client) | Offen |
| npm-Pakete der Testplattform DEV (ersetzt #364): `vite-plus` 1.11.1 zusammen mit dem Alias `vite` (8.4.4001, zwei Stellen in `package.json`). Künftig immer beide anheben | Im Test |

## Nachtrag 2026-12-28 (5) – GitHub-Blueprint 0.17.0

- Von 0.16.0 auf 0.17.0. `docs/GITHUB-ABLAUF.md` von Hand zusammengeführt (Texte zu den API-Meilensteinen und zu `release.yml`
  bleiben eigen), `docker/lokal.sh` bleibt die eigene Fassung und hält den Vertrag ein. Status: Im Test.
- `.github/dependabot.yml`: pip in allen 18 Ordnern statt in sechs, neu `composer` (`testplattform-dev`) und `npm`
  (`server/oberflaeche`, `testplattform-dev`). `@eduksx/ui` kommt als Datei aus dem GitHub-Release und wird weiter von Hand
  nachgeführt. Status: Im Test.

## Nachtrag 2026-12-28 (4) – Client-Secret im Passwortmanager (#356), PHP-Client (E16)

- Deepsign: ein Eintrag fasst Client-Secret und Passwort (`buendeln`, `entbuendeln` in `server/oberflaeche/src/kennung.ts`). In
  Chromium mit nachgebautem Deepsign geprüft: speichern, wählen, anmelden, Passwort ändern und aktualisieren. Status: Im Test.
- Damit nicht geprüft: Firefox, Edge, 1Password, echtes Konto. Status: Offen.
- PHP-Client für den Service gemergt (EduKSX-Connectors-Client #8), nur mit nachgebauten Systemen geprüft. Status: Im Test.

## Nachtrag 2026-12-28 (3) – Beide Oberflächen auf `@eduksx/ui` 0.18.0 (#339, #352)

- Service und Testplattform DEV von 0.16.0 auf 0.18.0. Übernommen: `module="connect"` und Kurzwörter der Seitenleiste, neuer Text des
  Startskripts (`public/schema.js`, `app.blade.php`; gespeichertes «Campus 3D» wird Campus 2D). Status: Im Test.
- In Chromium geprüft; mit echten Konten und Live-Verbindungen nicht. Status: Offen.

## Nachtrag 2026-12-28 (2) – Testplattform DEV auf `@eduksx/ui` 0.16.0 (#352)

- Paket 0.10.0 → 0.16.0, `lucide-react` durch `@eduksx/ui/lucide` ersetzt, Schriften selbst gehostet, Kopfzeile mit Farbschema, Kontrast
  und Erscheinungsbild. In Chromium alle zehn Seiten geprüft, dazu Endpunkt-Tester und Escola-Import bis zum Probelauf in der Simulation.
  Status: Im Test.
- `PagesTest` suchte Escola an fester Stelle und schlug fehl, seit weitere APIs dazukamen; sucht jetzt nach dem Namen. Änderungen in `apis/`
  lösen den Workflow `testplattform-dev` nicht aus, darum blieb es unbemerkt. Status: Erledigt.
- 0.17.0 und 0.18.0: siehe Nachtrag (3). Status: Im Test.

## Nachtrag 2026-12-28 – API-Versionen abgeschlossen, nächste angelegt

- Auftrag von Projektverantwortliche:r (28.12.2026): 19 API-Meilensteine geschlossen, je API genau ein neuer angelegt. Status: Erledigt.
- Nicht fertig Getestetes ist nicht abgehakt, sondern in die nächste Version verschoben. Status: Offen.
- `api.json` bleibt unverändert: Die Version steigt erst mit der nächsten Änderung an der API. Wird es eine andere Nummer als
  geplant, den Meilenstein umbenennen. Status: Erledigt.

| API          | Abgeschlossener Stand | Nächste Version | Offene Issues                     | Status |
| ------------ | --------------------- | --------------- | --------------------------------- | ------ |
| ClickTime    | 0.3.0                 | 0.4.0           | –                                 | Offen  |
| CMI          | 0.11.0                | 0.12.0          | –                                 | Offen  |
| Confluence   | 0.2.0                 | 0.3.0           | #325                              | Offen  |
| Deepsign     | 0.5.1                 | 0.6.0           | #79                               | Offen  |
| Entra        | 0.4.1                 | 0.5.0           | #323                              | Offen  |
| ePost        | 0.3.0                 | 0.4.0           | –                                 | Offen  |
| Escola       | 2.4.0                 | 2.5.0           | #5, #7, #8, #10, #22, #60, #347   | Offen  |
| GeoAdmin     | 0.2.0                 | 0.3.0           | #320                              | Offen  |
| Glossary     | 0.2.0                 | 0.3.0           | #321                              | Offen  |
| IDA          | 0.1.0                 | 0.2.0           | #322                              | Offen  |
| Inventory360 | 0.3.0                 | 0.4.0           | –                                 | Offen  |
| Jamf         | 0.3.0                 | 0.4.0           | –                                 | Offen  |
| LMVZ         | 0.3.0                 | 0.4.0           | –                                 | Offen  |
| SBB          | 0.2.0                 | 0.3.0           | #318                              | Offen  |
| Schulferien  | 0.2.0                 | 0.3.0           | #319                              | Offen  |
| SL-Planer    | 0.4.0                 | 0.5.0           | #202                              | Offen  |

## Nachtrag 2026-12-26 (4) – Einheitlicher Einstieg für lokales Docker (#346)

- `docker/lokal.sh` nach dem Vertrag des Blueprints, Abschnitt `[lokal]` in `.github/blueprint.toml`, `start-docker` ruft ihn auf.
  Mit echtem Image unter Linux geprüft, auch der Umstieg vom bisherigen Container. Status: Erledigt.
- Der Wächter baut neue Stände von `main` auf dem Entwicklungsrechner von selbst (erster Build am 26.12.2026, Container gesund,
  Port gleich). Status: Erledigt.
- Doppelklick auf `start-docker.bat` unter Windows, gehört zur Testliste von #328. Status: Offen.

## Nachtrag 2026-12-26 (3) – Oberfläche auf `@eduksx/ui` 0.16.0 (#339)

- Paket 0.14.0 → 0.16.0, Space Grotesk selbst gehostet, `data:` für Bilder in der Inhaltsrichtlinie, Behelfe für Tooltips und graue
  Felder entfernt (im Paket behoben, EduKSX-UI #276). In Chromium hell, dunkel, mit Kontrast und auf 360 px geprüft. Status: Im Test.
- Die Testplattform DEV folgte mit #352. Status: Im Test.

## Nachtrag 2026-12-26 (2) – Logindaten im Passwortmanager (#349)

- Neues Feld «Eintrag im Passwortmanager» (`server/oberflaeche/src/kennung.ts`, `anmeldung.tsx`), Entscheid E21. In Chromium und
  Firefox mit nachgebauten Systemen geprüft: speichern, wählen, anmelden, fremder Eintrag. Status: Im Test.
- Mit 1Password und Edge nicht geprüft. Status: Offen.
- Client-Secret von Deepsign: mit #356 gelöst. Status: Im Test.

## Nachtrag 2026-12-26 – Escola-Personen: einfache Liste oder alles (#347)

- Escola-API 2.3.0: `?umfang=alles` und `GET /api/v1/persons/{id}/complete` (`person_komplett` in `client.py`), Basisdienst
  `users.list` mit `umfang`, Oberfläche `server/oberflaeche/src/alles.tsx`. Nur mit nachgebautem Escola geprüft. Status: Im Test.
- Mit echtem Konto prüfen, zuerst eine Testperson: vor allem der Reiter «Gesundheit & Ernährung» wurde noch nie live gelesen, und
  die Dauer je Person ist unbekannt (rund 30 Anfragen). Status: Offen.
- Nicht ausgelesen: Geschwister, Erreichbarkeit, angemeldete Geräte, Passkeys. Status: Offen.

## Nachtrag 2026-12-25 – Deepsign-Webhook hinter dem Connector-Server (#263)

- Die Ausnahme vom API-Key hängt an der getroffenen Route statt am Pfad der Anfrage; Test über den Server in
  `server/tests/test_server.py`. Nur gegen nachgebaute Aufrufe geprüft. Status: Erledigt.
- Von aussen erreicht Deepsign den Connector-Server nicht (nur intern). Vorgesehen bleibt der Webhook direkt an registry (U23);
  darum ist keine Traefik-Route nötig, solange U23 gilt. Status: Erledigt.

## Nachtrag 2026-12-24 (2) – Restpunkte aus dem Konzept des öffentlichen Service (#326, #301)

- Entra mit dem Microsoft-Konto (`server/dienst/microsoft.py`): nur gegen ein nachgebautes Microsoft getestet. Es fehlt die
  App-Registrierung (Anleitung in `OEFFENTLICHER-SERVICE.md`), danach mit echtem Konto prüfen. Status: Im Test.
- Oberfläche auf `@eduksx/ui` 0.14.0, Sitemap mit dem Baustein des Pakets. Status: Im Test.
- Entwurf der DSFA in `DSFA-OEFFENTLICHER-SERVICE.md`: Prüfung, Rechtsgrundlagen und Einreichung bei Projektverantwortliche:r
  bzw. Schule; Vorabkontrolle voraussichtlich nötig. Status: In Arbeit.
- Aus dem Konzept bleiben: Test mit echten Konten (E17), VPS und DNS (E11), SL-Planer (#202). Status: Offen.

## Nachtrag 2026-12-24 (1) – Stundenplan-PDF in eine Tabelle (Chat ESCOLA, #336)

- Erkenntnisse aus dem Chat vom 16.11.2026 (einmalige Umwandlung der Stundenplan-PDFs beider Schulhäuser in Excel) in
  `apis/escola/STUNDENPLAN-PDF.md`, Verweis in WF-16, Escola-API 2.2.2 (nur Doku). Status: Im Test.
- Werkzeug Stundenplan-PDF → Tabelle: #336 (`triage`). Status: Offen.
- Zu entscheiden: Umwandlung als Connectors-Werkzeug oder in IDA/CONNECT (WF-16 sagt bisher IDA/CONNECT). Status: Offen.
- Entscheid 24.12.2026: nur Doku und Issue übernehmen, die Skripte aus dem Chat nicht einchecken. Status: Erledigt.

## Nachtrag 2026-12-24 – Öffentlicher Service nachgeprüft (#317)

- Konzept nachgeführt (E8 erledigt, Issues im Test). Die Oberfläche heisst jetzt «EduKSX-Connectors». Status: Im Test.
- Oberfläche mit `@eduksx/ui` neu gebaut (#339): Quelle `server/oberflaeche`, Bau im `server/Dockerfile` und im Workflow
  `oberflaeche.yml`; `server/dienst/seite` entsteht beim Bau und ist nicht mehr im Repository. Status: Im Test.
- Erscheinungsbild (Theme, Dichte) und Korrekturen der Oberfläche (#339); Behelfe für `@eduksx/ui` 0.13 (Farbe der
  Auswahlfelder, Tooltips am Rand) entfallen, sobald das Paket sie löst. Status: Im Test.
- Einmalpasswort-Datei: nicht nötig (E20). Status: Erledigt.
- Der Service nutzt EduKSX-Core nicht (Python, keine eigenen Konten, E6); Core steckt nur in `testplattform-dev`. Status: Erledigt.

## Nachtrag 2026-12-23 (20) – Ganze Schnittstellen und Abläufe des Intranets (#330)

- Zehn Systeme bieten alle offiziellen Aufrufe unter `/api/v1/original/…` (`shared/katalog.py`, erzeugt mit
  `werkzeuge/schnittstellen.py`), dazu die Abläufe der Intranet-Plugins (`ablaeufe.py`). Vergleich je Funktion:
  `docs/VERGLEICH-INTRANET.md`. Status: Im Test.
- Neue Schalter je System: `_DOKUMENTE`, `_VERSAND`, `_SCHUETZENSWERT`; ohne Eintrag gesperrt. Status: Im Test.
- Deepsign: Die Höhe `y` eines Unterschriftsfelds zählt neu ab dem unteren Rand (offizielle Beschreibung); vor dem ersten
  echten Auftrag an einem Formular prüfen. Status: Offen.
- Ohne vollständige Beschreibung: Escola, CMI, LMVZ, SL-Planer (#202, Kapitel 1 bis 5.1.2 fehlen), IDA. Status: Offen.
- Erst jetzt mit echten Konten testen, zuerst nur lesend. Status: Offen.

## Nachtrag 2026-12-23 (19) – Lokalen Container aktualisieren (#331)

- `docker-aktualisieren.bat` und `.command`: `main` auschecken (nur vorspulen, bei eigenen Änderungen Halt), danach
  `start-docker`. Container und Compose-Projekt heissen `eduksx-connectors`. Status: Im Test.

## Nachtrag 2026-12-23 (18) – Connector-Service lokal in Docker (#328)

- `start-docker.bat` und `start-docker.command` mit `server/compose.lokal.yaml`: baut `server/Dockerfile`, Port 8096 nur
  auf dem eigenen Rechner, alle Systeme und Schulen freigegeben. Nicht für Server. Status: Im Test.

## Nachtrag 2026-12-23 (17) – Öffentlicher Service (#317–#323, #325)

- `server/dienst`, `shared/sitzung.py`, sechs neue APIs (zuletzt Confluence), Entra mit Anlegen und Ändern. Anleitung
  `docs/OEFFENTLICHER-SERVICE.md`, Entscheide `docs/KONZEPT-OEFFENTLICHER-SERVICE.md`. Status: Im Test.
- Neue APIs und Endpunkte prüfen Rechte nur über die Schalter aus `shared/sitzung.py`; ein neuer Schalter gehört dort in
  `RECHTE`, ein neues System in `CONNECTORS` (`server/dienst/anmeldung.py`). Ein Test vergleicht mit `apis/`. Status: Im Test.
- Mit echten Konten prüfen: Escola, CMI (Weboberfläche), SL-Planer (#202), Confluence (#325). Status: Offen.
- 17 Fragen entschieden (23.12.2026, Konzept E5–E17): nur freigegebene Schulen, vor der DSFA nur Systeme ohne
  Personendaten, `connectors.eduksx.ch` auf dem Infomaniak-VPS, ePost Produktion `api.epost.ch`. Status: Im Test.
- Vor dem Einschalten: VPS und DNS, Texte «Datenschutz» und «Rechtliches» prüfen, `DIENST_BETREIBER` setzen. Für Systeme
  mit Personendaten zusätzlich DSFA (#301) und `DIENST_FREIGABEN`. Status: Offen.

## Nachtrag 2026-12-23 (16) – PHP-Pakete der Testplattform DEV (#315)

- `testplattform-dev/composer.lock`: Guzzle 8.8.1 (Folgepaket `guzzlehttp/psr7` 3.7.0), CommonMark 2.11.1,
  Symfony `error-handler`, `http-foundation`, `http-kernel`, `mailer`, `mime`, `routing` 8.2.2. Lizenzen unverändert;
  die Pakete kommen über Laravel mit und stehen nicht einzeln in `docs/third-party.json`. Status: Erledigt.
- Am 25.12.2026 im Browser geprüft (Simulation, erfundene Daten): Anmeldung mit zweitem Faktor, Testseite Escola, Import
  einer Excel-Datei bis zur Prüfung (#313). Eine Anmeldung mit eigenen Konten hat nur `testplattform-dev`. Status: Erledigt.

## Nachtrag 2026-12-23 (15) – OpenSpout 5.16.2 in der Testplattform DEV (#313)

- `testplattform-dev/composer.lock`: nur OpenSpout, 5.16.0 → 5.16.2; Lizenz unverändert MIT
  (`docs/third-party.json`). Status: Erledigt.
- Ausrollen ist nicht nötig: Der Connectors-Server ist noch nicht eingerichtet, `deploy-dev` lief noch nie. Beim ersten
  Deploy kommt der aktuelle Stand von `main` mit. Status: Erledigt.

## Nachtrag 2026-12-22 (14) – Traefik per Digest, ohne Docker-Socket (#307)

- `server/compose.yaml`: Traefik 3.8.3 mit Digest (vorher 3.6, seit August 2026 ohne Sicherheitsupdates); Dependabot
  `docker-compose` für `/server`, auch Nebenversionen. Status: Im Test.
- Routen stehen in `server/traefik/` statt in Docker-Labels, Traefik erhält keinen Zugriff auf Docker
  (`server/README.md`). Der Workflow «images» startet Traefik zur Probe. Status: Im Test.
- Echtes Zertifikat von Let's Encrypt erst beim ersten Deploy prüfbar. Status: Offen.

## Nachtrag 2026-12-22 (13) – Ausgehende Aufrufe, Abruflimit, Basis-Images (#298, #305, #302)

- PR #306. `shared/ausgehend.py` prüft jeden Aufruf an ein Fremdsystem; neue Clients immer mit `ausgehend.transport(…)`
  anlegen (Regel in `docs/konventionen.md`, ein Test prüft das). Status: Im Test.
- Vor dem ersten Deploy: Liegt ein Fremdsystem im eigenen Netz, auf einem anderen Port oder nur auf `http`
  (z. B. Jamf, Inventory360, SL-Planer), gehört es in `CONNECTORS_INTERNE_ZIELE`. Status: Offen.
- Abruflimit gilt auch für einzeln gestartete APIs. «Drosselung auf test wirksam» lässt sich erst prüfen, wenn der
  Connectors-Server eingerichtet ist. Status: Offen.
- Folge-Issue im Core verworfen: `eduksx/core` bringt die gemeinsame Drosselung `throttle:api` (120 je Minute) mit; Glossary
  und Ident nutzen sie, Registry hat noch keine fachlichen API-Endpunkte. Status: Im Test.
- Basis-Images per Digest, Dependabot `docker`, Workflow «images». Neue Sprachversionen (Python, PHP, Node) von Hand:
  Tag und Digest gemeinsam ändern. Traefik siehe Nachtrag 14. Status: Im Test.
- `codeql-erweitert.yml` ist eine eigene Datei (`eigene_dateien`): Bei einem Blueprint-Update von Hand abgleichen.
  Status: Im Test.

## Nachtrag 2026-12-18 (12) – Protokolle am Server nach 30 Tagen löschen (#295)

- `server/compose.yaml`: Treiber `journald` für alle drei Dienste; `server/protokolle.sh` setzt das Journal auf 30 Tage;
  `deploy-dev` prüft, dass die Grenze am Server gesetzt ist. Status: Im Test.
- Stand 19.12.2026 (Angabe der projektverantwortlichen Person): Den Connectors-Server gibt es noch nicht. `einrichten.sh`
  setzt die Grenze beim Einrichten selbst. Nach dem ersten Deploy prüfen: Journal ohne Zeilen älter als 31 Tage, kein
  Zugriffsprotokoll, Zeilen der Testplattform als JSON, Zeitplan läuft (`server/README.md`, Nachträge 10 und 11). Status: Offen.
- Sicherungen oder Schnappschüsse des Servers klären (`docs/DATENSCHUTZ.md`). Status: Offen.

## Nachtrag 2026-12-18 (11) – Rest der Protokollregel in der Testplattform DEV (#290)

- Webserver `LogLevel crit` mit eigenem `ErrorLogFormat`, PHP `log_errors=Off` (`Dockerfile`); Regel auf jedem
  Kanal (`AppServiceProvider`), `LogRule` neu als Prozessor am Logger (läuft vor der Maskierung); Test `tests/Feature/LogChannelsTest.php` (Regel auf jedem Kanal, echte Zeile mit `request_id`). Status: Im Test.
- Image setzt `MAIL_MAILER=array` (nie `log` auf einem Server); Start-Schritte im `entrypoint.sh` melden Fehler nach
  stderr; `schedule:work` in einer Schleife mit Neustart. Status: Im Test.
- Prüfspur: `testplattform:pruefspur-aufraeumen` täglich, Frist `testplattform.audit.retention_days` (90 Tage). Status: Im Test.
- Zeitplan: `docker/entrypoint.sh` startet `schedule:work`. Vorher lief im Container kein Zeitplan, also auch keiner
  der Aufräumläufe von `eduksx/core`. Image in der Sitzung nicht gebaut: nach dem Ausrollen prüfen, dass der Prozess
  läuft (`docker exec <container> php artisan schedule:list`) und das Protokoll ruhig bleibt. Status: Offen.

## Nachtrag 2026-12-18 (10) – Protokolle der Testplattform DEV (#288)

- `testplattform-dev/app/Logging/LogRule.php` als «tap» auf allen Kanälen (`config/logging.php`), Schalter
  `logging.fehlertext` (`CONNECTORS_FEHLERTEXT_PROTOKOLL`), Kanal `stderr` mit `UseEduksxFormat`, `daily` 30 Tage,
  Apache ohne Zugriffsprotokoll (`Dockerfile`). Test `tests/Feature/LogRuleTest.php`. Status: Im Test.
- Das Image wurde in der Sitzung nicht gebaut (kein Docker): Nach dem nächsten Ausrollen am Server prüfen, dass keine
  Zugriffszeilen mehr erscheinen und die Zeilen als JSON kommen. Status: Offen.
- `request_id` in den Zeilen der Testplattform, Feld `endpoint` und Frist der Prüfspur. Status: Offen.
- Befristung des Schalters: Entscheid 18.12.2026 «technisch befristen», höchstens 7 Tage. Umgesetzt (#291):
  `fehlertext_bis` in `shared/vertrag.py`, `LogRule::enabled` in der Testplattform DEV; `1` schaltet nichts mehr ein.
  Status: Im Test.
- Zugriff auf Protokolle: Entscheid 18.12.2026: projektverantwortliche Person und von ihr benannte Entwickler:innen,
  Namen ausserhalb des Repositorys. Status: 🟢 Erledigt (Bestätigung der Rechtsgrundlage durch die Schule: Offen).
- Rest der Testplattform DEV (Fehlerprotokoll des Webservers, `request_id`, Prüfspur): #290 (`triage`). Status: Offen.

## Nachtrag 2026-12-17 (9) – Protokolle einheitlich (#259)

- Entscheide der projektverantwortlichen Person (17.12.2026): Fehlertext nur mit Schalter; Aufbewahrung der
  Server-Protokolle 30 Tage; Zugriff Betrieb und Entwicklung. Status: Im Test (entschieden; Umsetzung siehe unten).
- Umsetzung: `shared/vertrag.py` (`muster`, `ohne_werte`, `einzelheiten`, Schalter `CONNECTORS_FEHLERTEXT_PROTOKOLL`),
  `shared/fremd_api.py`, Escola `auth.py`/`app.py`, Deepsign `client.py`/`app.py`, uvicorn ohne Zugriffsprotokoll.
  Regel in `docs/konventionen.md`. Status: Im Test.
- Ersetzt im Nachtrag (8) die Punkte «Maskierung … Im Test» und «Protokoll kann Personendaten enthalten»: Das gilt nur
  noch bei gesetztem Schalter. Status: Im Test.
- Datenschutzprüfung: «unbedenklich mit Auflagen»; umgesetzt sind Startwarnung bei gesetztem Schalter, strengeres
  `ohne_werte`, eigener Zweig für unerwartete Fehler (kein Text über uvicorn). Status: Im Test.
- Befristung des Schalters (wer schaltet ein, wie lange, wo vermerkt) und Rollen für den Zugriff «Betrieb und
  Entwicklung» festlegen. Status: Offen.
- Löschung nach 30 Tagen am Server einrichten (Issue im Betriebs-Repository) und Frist mit der Schule bestätigen.
  Status: Offen.
- CMI, SLplaner und die Testplattform DEV (Laravel) sind auf eigene Protokollzeilen nicht eigens geprüft worden; die
  Python-APIs haben laut Erhebung keine weiteren Zeilen. Status: Offen (Testplattform DEV).

## Nachtrag 2026-12-17 (8) – Fehlertexte des Fremdsystems (#264–#278)

- Entscheid der projektverantwortlichen Person (17.12.2026): Eigene Eingabemeldungen (400, 404) bleiben lesbar; Texte
  des Fremdsystems und unerwartete Fehler gehen nur ins Protokoll, nach aussen eine allgemeine Meldung mit
  `request_id`. Status: Im Test.
- Baustein `shared/vertrag.py` → `allgemein(status, fehler, wo)`; verwendet in Escola (`app.py`) und CMI (`app.py`,
  `_schritt_fehler`). Neue Stellen mit Fremdsystem-Text immer darüber führen, nie `str(e)` zurückgeben. Status: Im Test.
- CodeQL kann die verbleibenden Eingabemeldungen weiter melden; solche Issues werden begründet als «Nicht geplant»
  geschlossen (nur nach Rückfrage). Status: Offen.
- Übrige APIs (Deepsign, SLplaner usw.) sind nicht umgestellt. Status: Offen.
- Schritt- und Ergebnislisten im Escola-Client: `escola_api/meldung.py` → `schritt_fehler` (Eingabemeldungen bleiben,
  alles andere allgemein); im Einzel-Image ohne `shared/` protokolliert der Rückfall nur die Art der Ausnahme, ohne
  Text und ohne `request_id`. Status: Im Test.
- Datenschutzprüfung: «unbedenklich mit Auflagen». Umgesetzt: Maskierung und Kürzung auf 200 Zeichen
  (`vertrag.maskiert`), Vermerk in `docs/DATENSCHUTZ.md` und `docs/betrieb-webanwendung.md`. Status: Im Test.
- Das Protokoll kann trotz Maske Personendaten enthalten (Namen in Texten der Fremdsysteme). Frist, Rotation und
  Zugriffskreis des Protokolls festlegen (#259; Fristen und Rechtsgrundlage klärt die projektverantwortliche Person
  mit der Schule). Status: Offen.
- Pfade und Kennungen in eigenen Meldungen (`NichtGefunden`, `KeyError`) als Muster statt als Wert führen (#259).
  Status: Offen.

## Nachtrag 2026-12-17 (7) – Reihenfolge der Prüfung am echten System (#245)

- Entscheid Markus: zuerst Escola (#279), dann Deepsign (#280), dann CMI (#281); Entra und die übrigen nach Bedarf.
  Status: 🟢 Erledigt.
- Die drei Folge-Issues stehen auf `triage`; je mit Testliste, nur lesend beginnen, keine Personendaten in Issues,
  Protokollen oder im Repository. Status: Offen.
- Echtbetrieb bleibt gesperrt, bis DSFA bzw. Vorabkontrolle und Verträge vorliegen (`DATENSCHUTZ.md`). Status: Offen.

## Nachtrag 2026-12-17 (6) – Pfade englisch, Vertrag 2.0 (#250)

- Status: **Im Test** (Branch `claude/project-thread-jsfdtn`, noch kein PR). Entscheid Markus: alle fachlichen Pfade
  englisch unter `/api/v1/`, Feldnamen unverändert, Vertrag 1.0 → 2.0, alles in einem Schritt, alte Pfade 404.
- 372 Endpunkte in zehn APIs umgestellt; Zuordnung in `docs/PFADE-ZUORDNUNG-2026-12.md` (maschinenlesbar
  `docs/pfade-2026-12.json`, Grundlage des Tests `shared/tests/test_pfade_2026_12.py`). `pruefen.py` verlangt `/api/v1`.
- Auch umgestellt: `testplattform/`, `testplattform-dev/` (nur Textersetzung und `php -l`, PHP-Tests nicht gelaufen),
  `apis/escola/api.json` (Sitzungspfade), Testseite und Login-Seite von Escola, Doku je API.
- Abnehmer (Intranet, Registry, Testplattform DEV) müssen auf die neuen Pfade und die Deepsign-Webhook-Adresse
  `/api/v1/webhook` umstellen. In Testplattform DEV gelten die neuen Pfadparameter in `config/testplattform.php`
  (`id_params`) – bei einem Merge prüfen, dass die Testobjekt-Prüfung greift.
- Offen: Testliste abhaken (Projektverantwortliche:r), PHP-Tests von Testplattform DEV mit PHP 8.5 laufen lassen.

## Nachtrag 2026-12-17 (5) – Blueprint 0.13.0 (#256)

- Blueprint 0.11.0 → 0.13.0 übernommen (PR #256, Squash). «Einstellungen anwenden» grün, 0 Änderungen;
  Konformität im Workflow 33 bestanden, 0 nicht bestanden, gemeldet.
- Konflikte nach Entscheid an die Vorlage angeglichen: PR-Vorlage (Architektur-Zeile), `docs/GITHUB-ABLAUF.md`
  (projekteigene Teile behalten), `installer.yml` (Herkunftsnachweis), `SECURITY.md`, `ISSUE_TEMPLATE/config.yml`.
- Entscheid: Sponsorships als bewusste Abweichung (`[konformitaet] abweichungen`, proprietäre Lizenz).
- Neue Einstellungen mit Vorgabe: `workflows_als = "kopie"`, `[test_ausrollen]` und `[container]` aus (Werte für
  Komodo bzw. Images fehlen noch). Veralteter PR #237 (0.11.1) geschlossen.
- Offen: Branch `blueprint/0.11.1` von Hand löschen. Hinweis: Die Skills in EduKSX-Registry heissen gleich wie die
  Blueprint-Skills und werden über `skills_quelle` deshalb übersprungen.

## Nachtrag 2026-12-17 (4) – Schlüsselwechsel, Bearer, Abruflimit (#248)

- Alles in `shared/vertrag.py`: Die Schicht übersetzt `Authorization: Bearer` und den Vorgänger-Schlüssel
  (`<NAME>_API_KEY_VORHER`) in `X-API-Key` mit dem aktuellen Schlüssel; geprüft wird weiter in der API selbst.
- Abruflimit nur am Connector-Server (`CONNECTORS_LIMIT_PRO_MINUTE`), Zähler im Prozess. Auf dem Server nach dem
  Update `connectors.env` um die Zeile ergänzen, wenn ein anderer Wert als 120 gelten soll.
- Als Nächstes laut Plan: Schema in Architektur #188, dann Vergleich in der CI (#249) und englische Pfade (#250).

## Nachtrag 2026-12-17 (3) – Gemeinsamer Vertrag (#247)

- `shared/vertrag.py` liegt als ASGI-Schicht um jede App (`einrichten(app, name, version)`): `X-Request-Id`, Fehler als
  `application/problem+json`, `/up` und `/health` ohne Schlüssel. Neue APIs rufen `einrichten` nach dem Anlegen der App
  auf (siehe `apis/_vorlage`). `/up` und `/health` stehen nicht in `/plugin.json`, weil sie vor der App beantwortet werden.
- Als Nächstes: Schlüsselwechsel mit zwei Schlüsseln, `Authorization: Bearer`, Abruflimit (#248).

## Nachtrag 2026-12-17 (2) – Plan zum Vertrag (#242)

- Markus: hohe Priorität, die Module brauchen die Connectors bald.
- `docs/PLAN-VERTRAG-2026-12.md`: Vorschlag «eigener Vertrag mit benannten Ausnahmen» (`spec/v1/connector`,
  Architektur #188), Angleichen von Fehlerformat, Nachverfolgung, Zustand, Schlüsselwechsel; Reihenfolge in neun
  Schritten.
- Entscheide Markus 17.12.2026 (Abschnitt 6): eigener Vertrag; alle Pfade werden auf Englisch überführt, solange
  nichts produktiv ist; Schlüssel je Abnehmer erst nach dem Echtbetrieb der Registry; Profile zuerst für
  Escola-Dossier und Deepsign; PHP-Client als eigenes Paket neben Core.

## Nachtrag 2026-12-17 – gemeinsame Schlüsselprüfung (#239)

- Aus der Architekturbewertung (EduKSX-Architektur, Phase 1), Auftrag Markus «mergen und umsetzen».
- `shared/zugang.py` ersetzt die fünf einzelnen Vergleiche; `python3 pruefen.py` grün.
- Achtung beim Deploy: Der Connector-Server lässt APIs ohne `<NAME>_API_KEY` weg. `einrichten.sh` setzte bisher nur
  Schlüssel für Escola, CMI, SL-Planer und Deepsign. Vor dem Update `connectors.env` und `testplattform.env` ergänzen,
  sonst fehlen ClickTime, Entra, Jamf, Inventory360, ePost und LMVZ auf dem Server.

## Übergabe 2026-12-11 (Nacht) – Fremd-APIs aus dem Intranet

- Inventar über alle Repos von Markus: Fremdsystem-Schnittstellen ausserhalb von Connectors liegen nur als Plugins
  im sek-intranet. Entscheid Markus (11.12.2026): alle 7 übernehmen – ClickTime, Entra, Jamf, Inventory360, Deepsign
  (Ausbau), ePost, LMVZ. Nicht übernommen: Escola-Plugin (Datei-Import), IDA und Glossary (eigene Systeme),
  CORE-Mail und Microsoft-Login in CAFM/InspectionManager.
- Je API Meilenstein «<API>-API X.Y.Z» und Issue (#224–#230), ein PR auf dem Branch der Sitzung.
- Baukasten `shared/fremd_api.py`: Endpunkt-Tabelle `<system>_api/endpunkte.json` (aus `plugin.json` des Plugins
  übernommen, danach von Hand gepflegt) → Routen mit deutschen Pfaden, Plugin-Beschreibung, Schalter, Probelauf.
- Offen: Live-Test je API auf dem Connector-Server (Zugangsdaten in `connectors.env`), danach Umstellung der
  Intranet-Plugins auf die Connector-API – nur mit separatem Ja; Intranet-Releases nur auf ausdrückliches Ja.
- Intranet-Logik (ClickTime-Aktionen Abgleich, Monatsblatt, Import …; Demo-Modus) bleibt im Intranet.

## Übergabe 2026-12-11 (Abend) – Entscheide E2–E5, Connector-Server

- Entscheide Markus 11.12.2026: **eigener Infomaniak-VPS** (#52), Vier-Augen **nie Pflicht** (E3, #220), Escola-Import
  **beide Wege** Text und per API (E4, #221), alte `testplattform/` bleibt bis DEV läuft (E5), CORE/GUI =
  EduKSX-Core/EduKSX-UI bestätigt, **eigener CI-Workflow** mit PHP 8.5 (#222).
- Neu `server/`: Connector-Server (alle APIs in einem Prozess), `compose.yaml` (Traefik + Connector-Server +
  Testplattform DEV), `einrichten.sh`, Deploy `deploy-dev.yml`. Docker-Build hier nicht ausprobiert (kein Docker-Dienst
  in der Cloud-Sitzung).
- **Wartet auf Markus:** VPS bestellen, DNS `connectors-dev.sekbuelach.ch`, Zugangsdaten auf dem Server, Umgebung
  `dev` mit Deploy-Secrets in GitHub (Schritte in `server/README.md`). Danach DEV-URL auf der Linkseite nachtragen.
- Escola-Import per API live noch nicht geprüft (TEST_A1a, erfundene Personen).

## Übergabe 2026-12-11 – Testplattform DEV 0.1.0

- Neue Testplattform in `testplattform-dev/` (Laravel 13 + Inertia/React, `eduksx/core` 0.8, `@eduksx/ui` 0.10),
  Issues #209–#217, Meilenstein «Testplattform-DEV 0.1.0», Konzept `docs/KONZEPT-TESTPLATTFORM-DEV.md`.
- **PHP 8.5 nötig.** In der Cloud-Sitzung gab es nur PHP 8.3: Tests liefen mit einer Ersatz-Kopie (phpunit 12,
  openspout 4, Core-Kopie mit php ^8.3) – 30 Tests grün; Oberfläche mit Playwright durchgeklickt. Die CI führt die
  PHP-Tests noch nicht aus (kein PHP 8.5); `pruefen.py testplattform-dev` meldet ohne PHP 8.5 «übersprungen».
- Offen: E2 Server/Adresse auf DEV (hängt an #52), E3–E5 bestätigen, CORE/GUI-Annahme bestätigen, Live-Zugänge in
  `.env` auf DEV eintragen, CI-Job mit PHP 8.5.
- Alte Testplattform `testplattform/` bleibt unverändert (E5).

## Übergabe 2026-12-05 – Deepsign-API 0.1.0

- Neue API `apis/deepsign` (Port 8083) für die digitale Unterschrift des Übertrittsformulars (registry, Entscheide
  U18–U25): anlegen mit Unterzeichnenden/Feldern (Rückbau bei Fehler), starten, Status mit 15-Min.-Zwischenspeicher,
  signiertes PDF, erinnern, zurückziehen, löschen (`DEEPSIGN_LOESCHEN`), Webhook (HMAC), WF-28.
- Branch `funktion/deepsign`; Issue noch anlegen (Text im Chat), dann Commits mit `Refs #n`.
- **Nicht live:** keine Zugangsdaten, keine Aufrufe, keine Mails. Vor dem Live-Test Z1–Z10 (README) klären,
  eigener Service-User/Testkonto, nur Test-Postfächer, Freigabe für Einladungen mit genanntem Testempfänger.

## Übergabe 2026-11-27 – Testplattform (Meilenstein 0.1.0)

- **Entscheid #42:** Beschreibung jeder API im Code (`summary`/Docstring, `tags`, Beispiele, `x-eduksx`), API-weit in
  `api.json` → `plugin`; `GET /plugin.json` im Format des Intranets (`shared/plugin_export.py`). `pruefen.py` prüft.
- **Testplattform** `testplattform/` (Port 8090, `start-testplattform.command`/`.bat`): Plugins aus `apis/*/api.json`,
  Tester mit Probelauf, Bestätigung (auch serverseitig, `428`), Datei-Upload, Escola-Anmeldung mit 2FA, Protokoll.
  Alte Escola-`/testseite` bleibt und ist verlinkt (Workflows).
- **Versionen:** Escola 1.18.0, CMI 0.9.0, SL-Planer 0.2.0, Vorlage 0.2.0, Testplattform 0.2.0.
- **#50/#51:** Doppelklick startet alle APIs + Plattform; Oberfläche auf GitHub Pages (APIs lokal, CORS
  `EDUKSX_CORS_ORIGINS`). Nach dem Merge: Settings → Pages → Source «GitHub Actions» (von hier nicht setzbar).
- **#52 (später):** Betrieb auf einem Server (Schweiz, HTTPS, Anmeldung) – nur Issue, `triage`.
- **Intranet (#48 ↔ sek-intranet#229, PR #230):** `intranet:plugin-from-openapi <name>-plugin.json --neu=…`;
  lokal nicht gegen PHP 8.5 getestet → CI des Intranets abwarten.
- **Offen:** Live-Test der Testplattform mit laufenden APIs auf dem eigenen Rechner (Testlisten in #41–#48);
  Escola-Sitzung im Intranet (nicht unterstützt); `composer ci:check` im Intranet.
- **Branch-Abhängigkeit:** `funktion/41-testplattform` enthält die Commits von PR #40 (Zeugnisse) – zuerst #40 mergen.

## Start nächster Chat (Übergabe 2026-11-15, 23:55)

**Zuerst lesen:** CLAUDE.md → AGENTS.md → dieser Abschnitt → PROJEKTSTAND.md → `apis/escola/README.md` und
`apis/escola/WORKFLOWS.md`.

**Stand Code und CI**
- `main`: Blueprint-Commit (siehe `git log`). CI: nur noch `pruefungen` (Blueprint, ruft `pruefen.py`); der alte Workflow `tests` ist entfernt (16.11.2026).
- Noch kein Release; `VERSION` = 0.1.0. Nächstes Release nur auf ausdrückliche Freigabe.
- Prüfen: `python3 pruefen.py` (Escola 89, CMI 30, SL-Planer 14, Vorlage 1 Test, wenige Sekunden).

**Offene Issues und ihr Status**

| Issue | Meilenstein | Status | Inhalt |
|---|---|---|---|
| #6 | 0.1.0 | `_1 bereit` | Stundenplan-Abgleich – **eingebaut (1.15.0)**, Live-Test mit TEST_A1a im Probelauf offen |
| #8 | 0.1.0 | `_1 bereit` | Felder pro Klasse – **eingebaut (1.15.0)**; Entscheid Escola-Feld / CMI / eigene Anwendung offen |
| #2, #3, #4, #9, #11, #13 | 0.1.0 | `_1 bereit` | brauchen Erkundung in Escola mit angemeldetem Konto (eingebauter Browser, nur lesen) |
| #5 | 0.1.0 | `_1 bereit` | Mitteilungen – Versand nur mit Freigabe und genanntem Testempfänger |
| #7, #10 | 0.1.0 | `_1 bereit` | hängen an der Antwort von Escola (Mail an Hannes/Lars) |
| #12, #14, #15 | 0.1.0 | `_1 bereit` | Testläufe – schreiben in Escola, nur zusammen mit dem Projektverantwortlichen |
| #25 | CMI-API | `_3 Beta-Test` | Kontakt vollständig lesen, Erkundung CMI (ERKUNDUNG.md) |
| #23 | CMI-API | `_3 Beta-Test` | CMI-API 0.1.0: Kontakte-Sync, Schüler-/Personaldossier, Klassen ein-/umteilen, Dokument-Upload; nach Swagger des CMI-Connectors, Annahmen in README «ZU PRÜFEN»; kein Zugang, nicht live |
| #20 | Funktionen | `_3 Beta-Test` | SL-Planer-API 0.1.0 eingecheckt (3f86271); Seiten 1–8 der Doku fehlen, Annahmen in README «ZU PRÜFEN»; kein Zugang, nicht live |
| #17 | – | `_3 Beta-Test` | Testdaten, `_old/` und Kopien im Claude-Projekt pseudonymisiert; offen: Git-Verlauf (nur auf ausdrücklichen Auftrag) |

Schliessen erst nach «getestet ok» bzw. abgehakter Testliste.

**Hinweise für die Arbeit**
- Lokal starten: `start-escola.bat` / `start-escola.command`; Login unter `/login?weiter=/testseite`.
- Testobjekte und Schreibregeln: AGENTS.md › Projektregeln.
- Von hier aus (Claude-Proxy) nicht setzbar: Repo-Einstellungen, Rulesets, Dependabot-Warnungen, Actions-Rechte →
  lokal mit eigener `gh`-Anmeldung `python3 ../my-github-blueprint/.github/blueprint/apply.py --ziel . --nur-github`.
  Rulesets bei privaten Repos nur mit bezahltem GitHub-Plan.
- Deployment-Variablen (APP_URL, DEPLOY_*) leer, Hosting noch offen.

**Arbeitsregeln** (siehe AGENTS.md)
- Jedes Thema aus dem Chat → Issue mit Testliste; Status `_1 bereit` → `_2 in Arbeit` → `_3 Beta-Test`.
- Verbesserungen aus dem Test nur als Issue anlegen; umsetzen erst nach Freigabe.
- Releases nur nach ausdrücklicher Freigabe; `VERSION`, Tags und Releases nicht anfassen.
- Löschen nur nach Rückfrage.

## Sitzungen

### Sitzung 2026-12-24 (01:30) – Chat «Escola-API» (14.–16.11.2026) archiviert

- Abgeglichen mit Repo und `_old/projekt-escola/`: Login, Testseite, Workflows WF-01–20, Lücken, Issues, Pseudonymisierung,
  Dokument «Escola-Workflows» (claude.ai-Original und `docs/workflows-escola.md` inhaltsgleich, Rev. 28) standen schon im Repo.
- Neu `apis/escola/ERKUNDUNG.md` (Escola 2.2.3, nur Doku): Raster mit Zeiten, Stundenplan-HTML, nicht genutzte
  Escola-Aufrufe (Fussnoten, Semester-Flag, Doppelbelegung, PDF, Widerruf, Sammeltransfer, Dokumenten-Sets), Stammdaten-Skript
  als überholt markiert, Kontakt Escola (Information 15.11.2026). Status der einzelnen Punkte dort.
- Entscheid 24.12.2026: Die veralteten Kopien im Claude-Projekt ESCOLA (`escola-api-readme.md`, `escola-api-workflows.md`,
  `escola-personen-anlegen-transfer.md`, `escola-schueler-felder.md`, `escola-schueler-dokumente.md`, `escola-stammdaten.js`,
  `escola-stundenplan-api.md`) sind durch Verweise aufs Repo ersetzt; der frühere Inhalt liegt in `_old/projekt-escola/`.
  Status: Erledigt.
- Offen: #7 und #10 warten weiter auf die Antwort von Escola. Status: Offen.

### Sitzung 2026-12-24 (01:00) – Chat «CMI – ESCOLA Importer» archiviert

- Aus dem Chat vom 23./24.11.2026 ins Repo übernommen (Branch `doku/escola-cmi-converter`, Escola 2.2.1, nur Doku):
  CMI-Converter `apis/escola/werkzeuge/cmi2escola/` (Skript, Beschreibung, erfundene Testdaten-Generatoren) und
  Testprotokoll `apis/escola/felder/IMPORTTEST-2026-11-24.md`. Alles Übrige stand schon in `ESCOLA-SUPPORT.md`, `felder/`,
  README und WORKFLOWS.
- Offen (Status Offen, #335 `triage`): Converter an die Escola-Korrekturen vom 27.11.2026 anpassen (Abteilung (Firma), Vertreter-Geburtstag,
  Berechtigung EB/IB), Tests für den Converter, `openpyxl` als lokale Abhängigkeit freigeben bzw. in `docs/third-party.json`.

### Sitzung 2026-11-25 (16:00) – CMI erkundet, Kontakt lesen (#25)

- Im eingebauten Browser die CMI-Weboberfläche (sekbuelach.cmicloud.ch) beim Öffnen eines Kontakts mitgelesen:
  Mandant `sekbuelach`, Anmeldung über CMIs eigenen Anmeldedienst, interne Schnittstelle `webapiprivate` (nicht
  verwenden), Typen Lernendendossier/Personaldossier/Schulklassendossier, Klassenzuteilung Lernende, Dossierkontakt,
  Fremdkey Mapping → `apis/cmi/ERKUNDUNG.md` (ohne Personendaten).
- CMI-API 0.2.0: `/kontakte/{guid}/vollstaendig`, `/adressen`, `/dossiers`; schützenswerte Daten hinter Schalter.
- Meilensteine pro API: Escola-API (früher «0.1.0 – Escola live getestet»), SL-Planer-API, CMI-API.
- Repo vorübergehend öffentlich (Projektverantwortlicher stellt nach dem Testen wieder auf privat); Git-Verlauf vor
  dem 16.11.2026 enthält echte Namen (#17).

### Sitzung 2026-11-25 – CMI-API (#23)

- Neue API `apis/cmi` 0.1.0 nach der Swagger-Beschreibung des zertifizierten Power-Platform-Connectors von
  CM Informatik (Entitäten Kontakt, Adresse, Geschaeft, Ordner, Dokument; TentaQl-Suche; Mandant im Header
  `X-CMI-TENANT-NAME`; Entra-Anmeldung über `aadbridge.prod.cmicloud.ch`).
- Endpunkte: `/kontakte/sync`, `/dossiers/schueler|personal`, `/klassen/einteilen`, `/dossiers/{guid}/dokumente`,
  dazu Lesen und `/suche/{entitaet}` zum Erkunden. Probelauf, Prüfung vor dem Schreiben, Kontrolle danach, kein Löschen.
- Klassenzuteilung und Beteiligung sind in der öffentlichen API nicht beschrieben → konfigurierbar, bis dahin `501`.
- Nächster Schritt: Zugang bei CM Informatik beantragen (Proxy-Gruppe, App-only-Anmeldung, Mandant), TentaQl-Syntax,
  Dossiervorlagen und Modell der Klassenzuteilung in CMI Schule klären; dann Live-Test mit erfundenem Testkontakt.

### Sitzung 2026-11-24 – CMI-Import nach Escola, Klassenbeginn (L19)

- Escola-Personenimport live getestet (Testklasse TEST_A1a, erfundene Testpersonen, alle wieder gelöscht):
  Import per Zwischenablage; direkt in die Klasse möglich; **Escola-Fehler**: Spalte „Vertreter 1 Abteilung (Firma)“
  lässt den Import beim ersten Vertreter 2 abbrechen (Spalte für Spalte eingegrenzt, Mail an Lars mit Beispieldatei);
  Berechtigung der Vertreter wird ignoriert; Vertreter-Geburtstag verstümmelt; Klassenbeginn = Importtag.
- Transfer mit vergangenem Datum lehnt Escola auch serverseitig ab → Klassenbeginn nur über die Schullaufbahn
  (RPC `SchoolCareer/updateEntry`, live mitgeschnitten).
- Escola-API 1.16.0: `GET /schueler/{id}/schullaufbahn`, `PUT /schueler/{id}/klasse/beginn`,
  `POST /klassen/{id}/klassenbeginn`; 8 Tests. README (Personenimport, Klassenbeginn) und WORKFLOWS (WF-11, L10, L19).
- Messung 24.11.2026 (13:00, eingebauter Browser, dieselben RPC-Aufrufe wie die API): Klassenbeginn setzen Ø 0,76 s
  pro SuS, 6/6 Durchläufe ok, SuS 650 wieder ab 14.11.2026 in H_A1a.
- **Offen:** Issue für L19 anlegen (gh-Token in der Sitzung ungültig) und mit `Refs` verknüpfen; Branch prüfen und
  nach `main` übernehmen; Live-Test der laufenden API `PUT …/klasse/beginn` mit SuS SuS (650, aktuell H_A1a) (lesen → Probelauf → schreiben →
  zurücksetzen → lesen).
- Converter CMI → Escola (`cmi2escola.py`, ein Blatt pro Klasse) und Feldkataloge lagen im Claude-Projekt ESCOLA; seit
  24.12.2026 im Repo: `apis/escola/werkzeuge/cmi2escola/`, `apis/escola/felder/IMPORTTEST-2026-11-24.md` (Export: `felder/EXPORT.md`).

### Sitzung 2026-11-16 (23:15) – SL-Planer-API (#20)

- Neue API `apis/slplaner` 0.1.0 nach «SL-Planer API-Dokumentation» (Seabird AG, 18.2.2026, nur Seiten 9–18 vorhanden):
  nur lesen, Personaldossier/MAB hinter `SLPLANER_PERSONALDOSSIER=1` + API-Key, 14 Tests. Workflows WF-21/22.
- Nächster Schritt: Projektverantwortlicher lädt Seiten 1–8 hoch → Annahmen bestätigen/korrigieren.

### Sitzung 2026-11-16 (00:05–) – Pseudonymisierung (#17)

- 119 Lehrpersonen in Fixtures, Tests, README-Beispiel und `_old/` (inkl. ZIP) durch erfundene Namen und Kürzel ersetzt,
  Zuordnung nur ausserhalb des Repos. Tests angepasst (Kürzel- und Schulmail-Regeln mit erfundenen Beispielen).
- Entscheid 2026-11-16: Testdaten werden pseudonymisiert (nicht gelöscht).
- Kopien im Claude-Projekt ESCOLA pseudonymisiert (`escola-api-readme.md` = aktuelle README 1.15.1, `escola-stundenplan-api.md`);
  übrige Projekt-Dokumente enthalten keine echten Personennamen.
- Workflow `tests.yml` entfernt (doppelt zu `pruefungen.yml`), Hinweis in `apis/_vorlage/README.md` angepasst.

### Sitzung 2026-11-14/15 – Escola-API bis 1.15.0, Repo, Blueprint

- Escola-API: Fächer-Zuteilung, Klassenlehrpersonen, Stundenplan schreiben, Bezugspersonen, Mitarbeitende (AHV,
  Schulmail), Austritt/Rolle «Ausgetreten», Testseite, Startdateien, Login an Escola angepasst (live bestätigt),
  Schuljahr vorbereiten (Klassenlisten, Eltern je Klasse, Import-Vorprüfung), Stundenplan-Abgleich, Felder pro Klasse.
- Workflows WF-01 bis WF-20 erhoben; Dokument «Escola-Workflows: Aufwand heute und Automatisierung» für Escola
  (claude.ai, Kopie `docs/workflows-escola.md`, PDF in `docs/`).
- Issues #2–#15 angelegt, freigegeben, Meilenstein 0.1.0; Blueprint angewendet.

## Entscheide

- Entscheid 2026-11-15: Repo privat, keine Lizenz, keine GitHub Pages (Schutzbedarf vertraulich).
- Entscheid 2026-11-15: Jede API ist ein Modul mit eigener Version (`apis/*/api.json`); Repo-Version in `VERSION`.
- Entscheid 2026-11-15: Installer = ZIP des Repos ohne `_old/` und Tests.
- Entscheide zu Escola (AHV, Schulmail, Rolle «Ausgetreten», Fachklasse = Arbeitsgruppe, Sorgerecht, Eltern):
  `apis/escola/WORKFLOWS.md` › Entscheidungen.
