# EduKSX-Connectors – Projektstand

> Stand 2026-12-29: Escola-API 2.5.0 – Klassenlisten mehrerer Schulen für EduKSX-Registry (#386), gegen einen Nachbau geprüft, ausgeschaltet
> bis Schlüssel und Adressen gesetzt sind. Status: Im Test.
>
> Stand 2026-12-29: Deepsign-API 0.6.0 – Z1 bis Z10 mit der offiziellen Beschreibung abgeglichen (#79), gegen einen Nachbau geprüft.
> Live-Prüfung mit #280. Status: Im Test.
>
> Stand 2026-12-28 (12): CMI-API 0.13.0 – Klassen, SuS und Mitarbeitende gesammelt lesen (#383), gegen einen Nachbau geprüft. Status: Im Test.
>
> Stand 2026-12-28 (11): CMI-API 0.12.0 – Schuljahreswechsel planen (#366), gegen einen Nachbau geprüft. Status: Im Test.
>
> Stand 2026-12-28 (10): Testplattform DEV löscht Testläufe nach 90 Tagen (#367). Status: Im Test.
>
> Stand 2026-12-28 (9): Escola-API 2.4.0 – «Alles» liest auch Geschwister, Erreichbarkeit, angemeldete Geräte und Passkeys (#357).
> Status: Im Test.
>
> Stand 2026-12-28 (8): Stundenplan-PDF in eine Tabelle umwandeln, lokales Werkzeug (#336). Mit echten PDFs nicht geprüft. Status: Im Test.
>
> Stand 2026-12-28 (7): Version 0.2.0 veröffentlicht, Meilenstein «0.2.0 – Server absichern» ohne offene Issues. Nächste Version:
> «0.3.0 – Server-Betrieb». Status: Erledigt.
>
> Stand 2026-12-28 (6): Testplattform DEV mit Fusszeile, Datenschutz und Impressum (#299). Status: Erledigt.
>
> Stand 2026-12-28 (5): Meilenstein «0.2.0 – Server absichern» zusammengestellt, Offenes in «0.3.0 – Server-Betrieb» geplant. Status:
> Erledigt.
>
> Stand 2026-12-28 (4): Escola-API 2.3.1 (#345), CMI-Converter (#335), Prüfung gegen die Profile der Connectors (#285). Entscheide
> vom 28.12.2026 in Konzept, Datenschutz und DSFA nachgeführt. Status: Im Test.
>
> Stand 2026-12-28 (3): GitHub-Blueprint 0.17.0 übernommen, Dependabot auch für npm und Composer. Status: Im Test.
>
> Stand 2026-12-29: Öffentlicher Service läuft auf test-01 und prod-01 (`connectors.eduksx.ch`), nur Systeme ohne Personendaten (#374). Status: Im Test.
>
> Stand 2026-12-28 (2): Öffentlicher Service und Testplattform DEV auf `@eduksx/ui` 0.18.0 (#339, #352). Status: Im Test.
>
> Stand 2026-12-28: Laufende Version jeder API abgeschlossen, Meilenstein der nächsten Version angelegt; Tabelle in
> `docs/UEBERGABE.md`. Status: Erledigt.
>
> Stand 2026-12-26 (2): Oberfläche des öffentlichen Service auf `@eduksx/ui` 0.16.0, Stil wählbar (#339). Status: Im Test.
>
> Stand 2026-12-26: Escola-API 2.3.0 – Personen als einfache Liste oder mit allen Daten (#347). Status: Im Test.
>
> Stand 2026-12-25: Deepsign-API 0.5.1 – Webhook auch hinter dem Connector-Server (#263). Status: Erledigt.
>
> Stand 2026-12-24 (01:30): Escola-Doku 2.2.3 – Erkundung der Weboberfläche aus dem Chat «Escola-API» (`apis/escola/ERKUNDUNG.md`,
> PR #338); Kopien im Claude-Projekt ESCOLA durch Verweise aufs Repo ersetzt. Status: Im Test.
>
> Stand 2026-12-24: Escola-Doku 2.2.2 – Erkenntnisse zur Umwandlung der Stundenplan-PDFs (`apis/escola/STUNDENPLAN-PDF.md`),
> Werkzeug als Issue #336 (`triage`). Status: Im Test.
>
> Stand 2026-12-23 (Nacht): Ganze offizielle Schnittstellen von zehn Systemen und alle Funktionen der Intranet-Plugins (#330),
> `docs/VERGLEICH-INTRANET.md`. Als Nächstes: Test mit echten Konten, zuerst nur lesend.
>
> Stand 2026-12-23: Öffentlicher Service gebaut (`server/dienst`, #317), fünf neue APIs (#318–#322), Entra legt
> Benutzer:innen an (#323). Status: Im Test. Der öffentliche Betrieb ist ausgeschaltet; Entscheide E1–E17 im Konzept.
>
> Stand 2026-12-22: Ausgehende Aufrufe aller APIs geprüft (`shared/ausgehend.py`), Abruflimit auch für einzeln gestartete
> APIs (#298), Basis-Images per Digest (#305), CodeQL-Workflow auf Blueprint-Stand 0.15.0 (#302). PR #306, Status: Im Test.
>
> Stand 2026-12-17 (5): Pfade aller APIs englisch unter `/api/v1/` (#250, Vertrag 2.0, Status: Im Test; Branch
> `claude/project-thread-jsfdtn`). Alte Pfade liefern 404; Zuordnung in `docs/PFADE-ZUORDNUNG-2026-12.md`.
>
> Stand 2026-12-17 (4): Schlüsselwechsel mit zwei Schlüsseln, `Authorization: Bearer` und Abruflimit am Server (#248, im PR).
>
> Stand 2026-12-17 (3): Gemeinsamer Vertrag `shared/vertrag.py` (#247, im PR): `X-Request-Id`, Fehler als
> `application/problem+json`, `/up` und `/health` für alle APIs und den Server.
>
> Stand 2026-12-17 (2): Plan zum Vertrag nach Plattform-Standard (#242, `docs/PLAN-VERTRAG-2026-12.md`, im PR). Die fünf
> Entscheide von Markus liegen vor (Abschnitt 6), es folgt die Umsetzung in Schritten; Meilenstein «Vertrag nach Plattform-Standard» (#242–#245).
>
> Stand 2026-12-17: Gemeinsame Prüfung des API-Keys (`shared/zugang.py`, #239, im PR) für alle APIs; der
> Connector-Server bindet APIs ohne `<NAME>_API_KEY` nicht mehr ein. **Vor dem nächsten Server-Update** alle zehn
> Schlüssel in `connectors.env` setzen (bisher erzeugte `einrichten.sh` nur vier).
>
> Stand 2026-12-11 (Nacht): Fremd-APIs aus dem Intranet übernommen (Entscheid Markus: alle 7) – ClickTime, Entra,
> Jamf, Inventory360, ePost, LMVZ als neue Durchreiche-APIs (je 0.1.0, eigener Meilenstein, #224–#227, #229, #230),
> Deepsign-API 0.2.0 mit allen übrigen Plugin-Endpunkten (#228). Baukasten `shared/fremd_api.py`. Nur gegen
> nachgebaute Fremdsysteme getestet; Intranet-Plugins unverändert, Umstellung des Intranets nur mit separatem Ja.
>
> Stand 2026-12-11 (Abend): Testplattform DEV 0.1.0 auf main (PR #218). Entscheide E2–E5 gefallen: eigener
> Infomaniak-VPS mit Connector-Server (`server/`, #52), Vier-Augen aus (#220), Escola-Import auch per API (#221), CI mit
> PHP 8.5 (#222). Wartet auf VPS-Bestellung und Zugangsdaten auf dem Server.
>
> Stand 2026-12-07: Deepsign-API 0.1.0 (`apis/deepsign`, PR #80, Meilenstein «Deepsign-API 0.1.0») nach
> öffentlicher Doku gebaut – Tests nur gegen nachgebautes Deepsign, keine echten Aufrufe. Offene Punkte Z1–Z10 in
> `apis/deepsign/README.md` › ZU PRÜFEN. Issue #79.
>
> Stand 2026-11-28 (01:00): Escola-API 1.19.0 (Branch `funktion/escola-erkundung-28-11`, PR): Erkundung der offenen
> Issues im Browser, nur lesend – Dokumente (#3), App-Status (#4), Absenzen (#9), Stundenplan Arbeitsgruppen (#13)
> eingebaut; #11 braucht eine Test-Zuordnung, #5/#7 Rundgang bzw. Antwort Escola. Escola hat ausser H_A1a noch keine SuS.
>
> Stand 2026-11-27 (23:45): Escolas Korrekturen am Personenimport live nachgeprüft (TEST_A1a, ERGÄNZEN und
> ÜBERSCHREIBEN) – alle gemeldeten Fehler behoben; README › Personenimport und WORKFLOWS WF-11/L10 nachgeführt (#2).
> Testpersonen ID 723–734 (TEST/TESTV) danach gelöscht. Weiterhin offen: Branch übernehmen, Upload über die API.
>
> Stand 2026-11-27 (16:00): Testplattform 0.1.0 und Plugin-Beschreibung je API (#41–#48) auf Branch, nicht gemergt.
>
> Stand 2026-11-25: CMI-API 0.1.0 eingecheckt (#23, nicht live). Davor 2026-11-16 (14:00): Escola-API 1.15.1 deckt WF-01 bis WF-10 ab und Teile von WF-11 bis WF-20; Login und
> Lesen sind live geprüft, die Schreibabläufe noch nicht. Als Nächstes: Erkundung in Escola für die offenen Issues
> und Testläufe mit den Testobjekten (Meilenstein «0.1.0 – Escola live getestet»).
>
> Stand 2026-11-24 (13:00): Escola-API 1.16.0 (Branch, noch nicht auf `main`): Klassenbeginn über die Schullaufbahn
> (L19) und Erkenntnisse zum Escola-Personenimport (WF-11, #2). Importtests auf dem Testsystem live durchgeführt.
> Als Nächstes: Branch prüfen und übernehmen, Klassenbeginn mit TEST_A1a live testen, Issue anlegen (gh hier nicht verfügbar).

## Umgesetzt

| Bereich | Stand | Seit Version | Doku |
|---|---|---|---|
| Escola: Anmeldung mit 2FA, Session, Protokoll | live bestätigt | Escola 1.13.0 | `apis/escola/README.md` › Anmeldung |
| Escola: Stammdaten, Stundenplan, SuS, Personen, Rollen lesen | live geprüft | Escola ≤ 1.12.0 | `apis/escola/README.md` |
| Escola: Fächer-Zuteilung, Klassenlehrpersonen, Stundenplan schreiben, Bezugspersonen, Mitarbeitende | eingebaut, teilweise live | Escola 1.12.0 | `apis/escola/WORKFLOWS.md` WF-01–10 |
| Escola: Schuljahr vorbereiten (Klassenlisten, Eltern je Klasse, Import-Vorprüfung) | eingebaut, nicht live | Escola 1.14.0 | WF-11–20 |
| Escola: Stundenplan-Abgleich, Felder pro Klasse | eingebaut, nicht live | Escola 1.15.0 | #6, #8 |
| Escola: Schullaufbahn, Klassenbeginn pro SuS und pro Klasse (L19) | eingebaut, Escola-Aufrufe live mitgeschnitten, API nicht live | Escola 1.16.0 | README › Klassenbeginn, WF-11 |
| Escola-Personenimport (in Escola, nicht API): Ablauf, Feldliste, Werte; Escola-Fehler behoben | live getestet 24.11.2026, nachgeprüft 27.11.2026 | – | README › Personenimport, #2 |
| Testseite, Startdateien | fertig | Escola 1.13.0 | `README.md` › Lokal starten |
| SL-Planer: Ressourcen, Einheiten, Pensenplanung, Pensen, Personaldossier/MAB (nur lesen) | nach Doku gebaut, nicht live; Annahmen ZU PRÜFEN | SL-Planer 0.1.0 | `apis/slplaner/README.md`, #20 |
| CMI: Kontakte synchronisieren, Schüler-/Personaldossier, Klassen ein-/umteilen, Dokumente hochladen | nach Swagger des CMI-Connectors gebaut, nicht live; Annahmen ZU PRÜFEN | CMI 0.1.0 | `apis/cmi/README.md`, #23 |
| Testplattform: Webseite für alle APIs, je API eine Testseite aus `GET /plugin.json` | gebaut, Tests ohne Netzwerk, lokal im Browser geprüft (ohne Fremdsysteme) | Testplattform 0.1.0 | `testplattform/README.md`, #41, #43 |
| Plugin-Beschreibung je API (OpenAPI + `x-eduksx` + `api.json`), Export fürs Intranet | gebaut, in `pruefen.py` | Escola 1.18.0, CMI 0.9.0, SL-Planer 0.2.0 | `docs/konventionen.md`, #42, #48 |
| Testplattform DEV: Laravel + Core + UI, 2FA, Rollen, Simulation / Live lesen / Live schreiben mit Schreibschutz, Endpunkt-Tester, Testfälle, Import-Assistent Escola/CMI, Mail-Umleitung, Docker | gebaut, Tests (PHP 8.3-Ersatz) und Oberfläche lokal geprüft; nicht auf DEV, nicht live | Testplattform-DEV 0.1.0 | `testplattform-dev/README.md`, `docs/KONZEPT-TESTPLATTFORM-DEV.md`, #209–#217 |
| Connector-Server: alle APIs in einem Prozess, Compose mit Traefik und Testplattform DEV, Einrichtung und Deploy für den eigenen VPS | gebaut, Tests im Testclient; Docker und Server noch nicht ausprobiert | – | `server/README.md`, #52 |
| Öffentlicher Service: Anmeldung mit eigenem Konto, Sitzungstoken, Basisdienste, alle Endpunkte, Oberfläche | gebaut, gegen nachgebaute Systeme getestet; öffentliche Daten live geprüft; Escola, CMI, SL-Planer nicht mit echten Konten | Service 0.1.0 | `docs/OEFFENTLICHER-SERVICE.md`, #317 |
| SBB, Schulferien, GeoAdmin, Glossary | Durchreiche, lesend live geprüft | je 0.1.0 | #318–#321 |
| IDA | vorbereitet, Schnittstelle fehlt | 0.1.0 | #322 |
| Confluence | gebaut nach Beschreibung, nicht live geprüft | 0.1.0 | #325 |
| GitHub-Blueprint | Stand 0.7.3 (Dateien); GitHub-Teil über Workflow «Einstellungen anwenden» bzw. `apply.py --nur-github` | Blueprint 0.7.3 | `docs/GITHUB-ABLAUF.md`, `.github/blueprint/VERSION` |

## Offen bzw. geplant

- Meilenstein «0.1.0 – Escola live getestet»: #2–#15 (`_1 bereit`), davon #6 und #8 eingebaut
- #17 Pseudonymisierung umgesetzt, auch im Claude-Projekt (`_3 Beta-Test`); Git-Verlauf bleibt unverändert (Entscheid 17.12.2026)
- #20 SL-Planer-API (`_3 Beta-Test`): Seiten 1–8 der Seabird-Doku einarbeiten (Basis-URL, Anmeldung, Paginierung, Personen), dann Live-Test
- #23 CMI-API (`_3 Beta-Test`): Zugang bei CM Informatik, ZU PRÜFEN-Punkte klären (Anmeldung, TentaQl, Vorlagen, Klassenzuteilung, Upload-Format), dann Live-Test
- Meilenstein «0.1.0» (Testplattform): #41–#48 umgesetzt (`_3 Beta-Test`), Testlisten abhaken; Intranet sek-intranet#229 (PR #230)
- Sammlungen Fehler / Verbesserungen / Funktionen: nur nach Freigabe

## Technik

- Python 3.12, FastAPI, httpx, BeautifulSoup/lxml; Tests mit pytest gegen gekürzte Escola-Antworten und MockTransport.
- `apis/escola/escola_api/`: `client.py` (Escola-Aufrufe), `parsers.py`, `personen.py`, `auth.py` (Login),
  `app.py` (Endpunkte), `login.html`, `testseite.html`. Version in `apis/escola/api.json`.
- Konfiguration nur über Umgebungsvariablen bzw. `apis/escola/.env` (nie im Repo); `start_lokal.py` legt sie an.
- Prüfen: `python3 pruefen.py`
