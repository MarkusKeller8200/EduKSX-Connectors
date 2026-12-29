# Datenschutz – EduKSX-Connectors

Arbeitsgrundlage für den Datenschutz in diesem Projekt (aus der Start-Checkliste des GitHub-Blueprints). Sie hält
fest, was zu klären ist – sie ist **keine Aussage, dass das Projekt datenschutzkonform ist**. Jeder Punkt startet mit
Status **Offen**; «Erledigt» setzt erst Projektverantwortliche:r nach der Klärung (mit Datum und Quelle bzw.
Entscheid in der Tabelle «Entscheide»).

| Grundlage         | Wert                |
| ----------------- | ------------------- |
| Daten             | Personendaten       |
| Schutzbedarf      | vertraulich         |
| Anwendbares Recht | IDG (Kanton Zürich) |

Werte ändern: `[datenschutz]` in `.github/blueprint.toml`.

> **DSFA bzw. Vorabkontrolle:** Wegen der Bearbeitung durch ein öffentliches Organ ist zu klären, ob eine Datenschutz-Folgenabschätzung bzw. Vorabkontrolle nötig ist – dazu gibt es das Issue «Datenschutz: DSFA bzw. Vorabkontrolle klären».

Stand der Abschnitte 1–6: 17.12.2026 (#244), erhoben aus dem Code und der Betriebsdoku. Jeder Punkt trägt einen Status:
**Offen**, **In Arbeit**, **Im Test** (beschrieben, wartet auf die Bestätigung durch Projektverantwortliche:r) oder
**Erledigt**.

## 1. Datenfluss

Die Connectors sind eine Anpassungsschicht: Sie nehmen Anfragen der Abnehmer (Testplattform, Intranet, Registry)
entgegen, rufen das Fremdsystem auf und geben die Antwort zurück. Es ist nicht vorgesehen, dass sie Personendaten
dauerhaft speichern. Welche Endpunkte Personendaten berühren, führen die Durchreiche-APIs je Endpunkt im Feld
`personendaten` (`<system>_api/endpunkte.json`); jede API nennt ihre Daten zudem in `api.json` (`data_notice`).

| API | Fremdsystem | Personendaten (Kategorien) | Richtung | Besonderes | Status |
| --- | --- | --- | --- | --- | --- |
| `clicktime` | ClickTime (Zeiterfassung) | Arbeitszeiten, Salden, Angaben zu Mitarbeitenden | lesen und schreiben | – | Im Test |
| `cmi` | CMI Schule | Kontakte, Schüler-, Personal- und Klassendossiers, Zeugnisse | lesen und schreiben | schützenswerte Felder nur mit `CMI_SCHUETZENSWERT=1` | Im Test |
| `deepsign` | Deepsign (DeepCloud AG) | Dokumente zur Unterschrift, E-Mail-Adressen der Unterzeichnenden | senden und abholen | Titel ohne E-Mail-Adresse und ohne AHV-Nummer; Rückmeldungen per Webhook | Im Test |
| `entra` | Microsoft Graph | Namen, E-Mail, Funktionen, Gruppen und Mitglieder | lesen und schreiben | über Originalpfade der ganze Mandant (auch Postfächer, Dateien, Chats), soweit die App-Registrierung es zulässt; nur nötige Berechtigungen vergeben | Im Test |
| `epost` | ePost / KLARA | Namen, Adressen, E-Mail und Mobilnummern der Empfänger:innen | senden | Versand nur mit `EPOST_VERSAND` | Im Test |
| `escola` | Escola-Schulverwaltung | Schüler:innen, Eltern, Mitarbeitende | lesen und schreiben | AHV, IBAN und BIC gelten als sensibel; Gesundheit, Zeugnisse und Dokumente je eigener Schalter | Im Test |
| `inventory360` | Hardware-Inventar | Zuordnung von Geräten zu Personen | lesen und schreiben | – | Im Test |
| `jamf` | Jamf Pro | Seriennummern, zugewiesene Personen, Standorte | lesen und schreiben | Schlüssel und Kennwörter nur mit `JAMF_SCHUETZENSWERT`; Rolle des API-Kontos knapp halten | Im Test |
| `lmvz` | LMVZ-Webshop und LMVZ Digital | Benutzer, Gruppen und Beitrittscodes von Schüler:innen und Lehrpersonen | lesen und schreiben | inoffizielle Schnittstelle | Im Test |
| `glossary` | EduKSX-Glossary | keine; Vorschläge ohne Namen | lesen; Vorschlag senden | – | Im Test |
| `ida` | IDA (Lizenz- und Geräteportal) | Personen, Geräte, Lizenzen | lesen | Schnittstelle fehlt noch | Offen |
| `sbb`, `schulferien`, `geoadmin` | öffentliche Daten (transport.opendata.ch, data.sbb.ch, OpenHolidays, geo.admin.ch) | keine; Suchbegriffe wie Adressen gehen an das System | lesen | nie Privatadressen von Schüler:innen suchen | Im Test |
| `confluence` | Confluence Cloud (Atlassian) | Namen, E-Mail und Gruppen der Personen mit Zugang; Seiten und Anhänge mit beliebigem Inhalt | lesen und schreiben | Betreiber ausserhalb der Schweiz; Löschen in den Papierkorb, über Originalpfade auch endgültig | Im Test |
| `slplaner` | SL-Planer | Personen- und Anstellungsdaten, Pensen | lesen | Personaldossier nur mit `SLPLANER_PERSONALDOSSIER` | Im Test |

Weg der Daten: Abnehmer → Connector-Server (internes Netz, ohne veröffentlichte Ports) → Fremdsystem und zurück.
Öffentlicher Service (`server/dienst`, ausgeschaltet): Person → Service → Fremdsystem und zurück, mit dem Konto der Person.
Keine Datenbank, keine Dateien; Sitzungen, Zugriffstoken und kurze Zwischenspeicher liegen nur im Arbeitsspeicher und
enden mit der Sitzung (`docs/KONZEPT-OEFFENTLICHER-SERVICE.md`).

Offizielle Aufrufe unter `/api/v1/original/…` tragen ihre Rechte in `schnittstelle.tsv`; Dokumente, Versand und besonders
schützenswerte Angaben haben je einen eigenen Schalter (`<SYSTEM>_DOKUMENTE`, `_VERSAND`, `_SCHUETZENSWERT`) und sind ohne
Eintrag gesperrt. Die Escola-Adressliste wird nur im Arbeitsspeicher gelesen; private Angaben kommen nur auf Verlangen mit.

Schreiben ist je Fremdsystem ausgeschaltet, bis `<SYSTEM>_SCHREIBEN=1` gesetzt ist; Löschen braucht zusätzlich
`<SYSTEM>_LOESCHEN=1`. Schreibende Endpunkte kennen den Probelauf (`?probelauf=true`).

| Punkt | Status |
| --- | --- |
| Öffentlicher Service: DSFA (#301), bevor Systeme mit Personendaten angeboten werden (Vorgabe bis dahin: nur SBB, Schulferien, GeoAdmin, Glossary); Entwurf: [DSFA-OEFFENTLICHER-SERVICE.md](DSFA-OEFFENTLICHER-SERVICE.md) | In Arbeit |
| Öffentlicher Service: Kreis der Nutzenden = freigegebene Schulen (`DIENST_FREIGABEN`, Entscheid 23.12.2026) | Im Test |
| Öffentlicher Service: Seiten «Datenschutz» und «Rechtliches» als Entwurf eingebaut, Prüfung durch Projektverantwortliche:r vor dem Einschalten | Im Test |
| Zweck und Rechtsgrundlage je Fremdsystem und Abnehmer festhalten | Offen |
| Liste der Endpunkte mit Personendaten je API vollständig (Feld `personendaten`, auch bei `cmi`, `deepsign`, `escola`, `slplaner`) | Offen |

## 2. Aufbewahrung und Löschung

| Datenart | Ort | Dauer | Status |
| --- | --- | --- | --- |
| Fachdaten der Fremdsysteme | keine Ablage auf Datenträger; der Dienst `connectors` hat kein Volume | nur während der Anfrage | Im Test |
| Zwischenspeicher Escola (auch Personenlisten) | Arbeitsspeicher | Vorgabe 600 Sekunden, endet mit dem Neustart | Im Test |
| Sitzungen bei Escola | Arbeitsspeicher | bis 8 Stunden Leerlauf, endet mit dem Neustart | Im Test |
| Sitzungen und Zwischenspeicher der Klassenlisten (#386) | Arbeitsspeicher | höchstens 15 Minuten, danach bei Escola abgemeldet; die Liste selbst wird nicht aufbewahrt | Im Test |
| Status und Webhook-Ereignisse Deepsign | Arbeitsspeicher | höchstens 1000 Ereignisse, endet mit dem Neustart | Im Test |
| Aufrufzähler unter `/api/v1/status` | Arbeitsspeicher | bis zum Neustart | Im Test |
| Protokolle des Servers: `request_id`, Methode, Pfad-Muster, Status, bei Fehlern Art der Ausnahme; maskierter Fehlertext nur mit Schalter `CONNECTORS_FEHLERTEXT_PROTOKOLL` (dann Namen nicht ausgeschlossen) | Systemjournal des Servers (#295) | 30 Tage (Entscheid 17.12.2026; technisch eingerichtet mit `server/protokolle.sh`, am Server noch auszuführen; rechtliche Bestätigung durch die Schule offen) | In Arbeit |
| Testplattform DEV: Sicherheitsprotokoll, Mailprotokoll, Ereignisse, Rollenanträge | eigene Datenbank der Testplattform | 365, 90, 30 und 365 Tage | Im Test |
| Testplattform DEV: Prüfspur (Konto, Zeit, API, Ziel, Methode, Pfad-Vorlage, Status; bei Konten und Importen eine Notiz mit Kontoname bzw. Titel des Imports) | eigene Datenbank der Testplattform | 90 Tage (Entscheid 18.12.2026, #290; rechtliche Bestätigung durch die Schule offen) | In Arbeit |
| Testplattform DEV: Testszenarien und Testläufe | eigene Datenbank der Testplattform | Testläufe 90 Tage (Entscheid 28.12.2026, täglicher Löschlauf, #367), Szenarien bis zum Löschen von Hand | Im Test |
| Testplattform DEV: Importe | eigene Datenbank, verschlüsselt | Zeilen bis nach der Kontrolle; der Bericht eines ausgeführten Imports bleibt | Im Test |

Die Aufbewahrung der Fachdaten selbst richtet sich nach dem jeweiligen Fremdsystem und dem Modul, das sie abruft.

| Punkt | Status |
| --- | --- |
| Frist der Server-Protokolle: 30 Tage festgelegt (17.12.2026); Löschung über das Systemjournal (#295, `server/protokolle.sh`) wird beim Einrichten des Servers gesetzt (Server am 19.12.2026 noch nicht eingerichtet), nach dem ersten Deploy prüfen; Frist mit der Schule bestätigen | In Arbeit |
| Sicherungen oder Schnappschüsse des Servers (Anbieter oder eigene) enthalten das Journal mit: klären, ob es sie gibt und wie lange sie bleiben | Offen |
| Weitere Protokolldateien des Servers (`/var/log/auth.log`, `syslog`, falls `rsyslog` läuft) folgen `logrotate`, nicht der Grenze des Journals: prüfen und auf 30 Tage bringen oder ausweisen | Offen |
| Fristen für Testszenarien und Testläufe der Testplattform DEV: Testläufe 90 Tage wie die Prüfspur, Szenarien bleiben (28.12.2026); täglicher Löschlauf `testplattform:testlaeufe-aufraeumen` (#367) | Im Test |
| Testdaten: nur erfundene bzw. pseudonymisierte Daten; Wortlaut in `docs/konventionen.md` («Tests») damit abgleichen | Offen |

## 3. Zugriffskonzept

| Punkt | Stand | Status |
| --- | --- | --- |
| Zugang zu den APIs | ein Schlüssel je API (`<NAME>_API_KEY`, Kopfzeile `X-API-Key` oder `Bearer`); ohne Schlüssel wird die API nicht eingebunden; Wechsel mit `<NAME>_API_KEY_VORHER` | Im Test |
| Klassenlisten für EduKSX-Registry (#386): Zugang | eigener Schlüssel `ESCOLA_LISTEN_API_KEY` nur für Anmeldung und Klassenlisten, Vorgabe aus; nur mit der Anmeldung der Person, deren Rechte in Escola gelten; Adressen nur aus `ESCOLA_SCHULEN`; nicht im öffentlichen Service | Im Test |
| Klassenlisten für EduKSX-Registry (#386): Umfang | feste Spaltenliste, nur verlangte Spalten; AHV-Nummer, Konfession und Gesundheit sind besondere bzw. sensible Angaben und kommen nur auf Verlangen, ohne die Schalter der übrigen Endpunkte. Welche davon die Schule für die 1. Sek braucht, ist festzulegen, ebenso ob «Bemerkungen» und «Notfallperson» nötig sind (Freitext, kann weitere Personen nennen) | Offen |
| Klassenlisten für EduKSX-Registry (#386): Rechtsgrundlage | Bekanntgabe von Personendaten der Primarschule an die Sekundarschule, Vertrag und DSFA: durch die Schulen zu klären, bevor echte Daten fliessen (Auflage 2292 der Registry) | Offen |
| Schlüssel je Abnehmer | heute ein Schlüssel je API für alle Abnehmer; eigene Schlüssel folgen nach dem Echtbetrieb der Registry (#251) | Offen |
| Zugangsdaten der Fremdsysteme | nur in `.env` auf dem Server (Rechte 600), nie im Repository; werden nicht gespeichert und nicht protokolliert | Im Test |
| Schalter für heikle Bereiche | Schreiben, Löschen, Gesundheit, Zeugnisse, Dokumente, schützenswerte Felder, Personaldossier, Versand: Vorgabe aus | Im Test |
| Abruflimit | 120 Anfragen je Minute und API (`CONNECTORS_LIMIT_PRO_MINUTE`), auch für einzeln gestartete APIs (#298) | Im Test |
| Ausgehende Aufrufe | APIs zu Fremdsystemen: HTTPS (Port 443) an öffentliche Adressen, Name und Zertifikat geprüft, keine Weiterleitungen (#298). Ausnahmen in `CONNECTORS_INTERNE_ZIELE` erlauben je Eintrag eine interne Adresse, `http` oder einen anderen Port. Testplattform DEV → Connector-Server läuft im internen Netz über `http`, ohne diesen Schutz | Im Test |
| Protokoll der Zugriffe | je Anfrage Kennung (`X-Request-Id`), Methode, Pfad-Muster der Route und Status; Aufrufe an Fremdsysteme ebenfalls nur mit Muster; Zugriff: Betrieb und Entwicklung (Entscheid 17.12.2026) | Im Test |
| Warnmeldungen `connectors.anfrage` zu Fehlern der Fremdsysteme | Vorgabe ohne Text (nur Ort und Art der Ausnahme); maskierter Text (E-Mail-Adressen, GUIDs, AHV-Nummern, Daten, längere Ziffernfolgen ersetzt, 200 Zeichen) nur solange `CONNECTORS_FEHLERTEXT_PROTOKOLL` ein gültiges Ablaufdatum trägt (#259, #291) | Im Test |
| Zeilen mit Fehlertext (Schalter an) | können Namen enthalten (die Maske erkennt sie nicht) und bleiben nach Ablauf des Schalters bis zum Ende der Aufbewahrung von 30 Tagen im Protokoll (Systemjournal des Servers; wird in der Testplattform DEV statt `stderr` der Dateikanal `daily` gewählt, liegen dort 30 Tagesdateien im Volume, ausserhalb des Journals); die Löschung nach 30 Tagen im Journal ist mit #295 eingerichtet und am Server noch auszuführen | In Arbeit |
| Schalter `CONNECTORS_FEHLERTEXT_PROTOKOLL` | technisch befristet (#291, Entscheid 18.12.2026): Der Schalter trägt ein Ablaufdatum, höchstens 7 Tage voraus, und wirkt danach von selbst nicht mehr; `1` schaltet nichts ein. Warnung beim Start nennt das Datum. Gilt für die Python-APIs und die Testplattform DEV | Im Test |
| Zugriff auf Protokolle «Betrieb und Entwicklung» | Entscheid 18.12.2026: die projektverantwortliche Person und von ihr benannte Entwickler:innen; die Namen werden ausserhalb dieses Repositorys geführt. Rechtsgrundlage mit der Schule bestätigen | In Arbeit |
| Lesekreis des Systemjournals (#295) | root sowie die Gruppen `systemd-journal`, `adm` und über Docker `docker` lesen das ganze Journal des Servers, nicht nur die drei Dienste: Mitgliedschaften am Server prüfen und mit dem festgelegten Zugriffskreis abgleichen | Offen |
| Server-Protokoll der Testplattform DEV (#288) | Ausnahmen nur mit Art und Stelle im Code, ohne Text und ohne Benutzer-ID (`App\Logging\LogRule`); Text nur mit Schalter, dann maskiert und auf 200 Zeichen gekürzt; Kanal des Containers mit Format aus `eduksx/core`; kein Zugriffsprotokoll des Webservers; Dateikanal `daily` 30 Tage | Im Test |
| Testplattform DEV: Fehlerprotokoll von Apache und PHP (#290) | Webserver meldet nur schwere Störungen des Servers selbst, ohne Absenderadresse (`LogLevel crit`, dazu Meldungen der Prozessverwaltung wie Start und Überlast; eigenes `ErrorLogFormat`); PHP schreibt selbst nichts (`log_errors=Off`), Abbrüche meldet die Anwendung mit Art und Stelle; nur die Schritte beim Start des Containers melden Fehler direkt. Ein Speicherüberlauf vor dem Start der Anwendung bleibt ohne Zeile. Am Server nach dem Ausrollen prüfen | Im Test |
| Testplattform DEV: `request_id` und Kanäle (#290) | jede Protokollzeile trägt die `request_id` (aus `eduksx/core`); jeder Kanal trägt die Protokollregel, auch die Vorlagen von Laravel; die Regel läuft neu vor der Maskierung (vorher blieb der Text einer Ausnahme stehen, wenn die Maske ihn verändert hatte) | Im Test |
| Testplattform DEV: Prüfspur (#290) | Feld `endpoint` trägt nur die Pfad-Vorlage aus der Beschreibung der API (geprüft); tägliches Löschen nach Ablauf der Frist | Im Test |
| Testplattform DEV: Zeitplan im Container (#290) | läuft neu mit (vorher lief keiner der Aufräumläufe, auch nicht die von `eduksx/core`); am Server nach dem Ausrollen prüfen. Ein Ausfall des Zeitplans fällt nicht von selbst auf, `TESTPLATTFORM_ZEITPLAN=0` schaltet auch das Löschen ab | Offen |
| Testplattform DEV: Mails im Protokoll (#290) | der Mailer `log` schriebe ganze Mails samt Adresse ins Protokoll; das Image setzt `MAIL_MAILER=array`, der Server `smtp`. `log` nur lokal mit erfundenen Adressen | Im Test |
| Testplattform DEV: Notizen der Prüfspur nennen bei Kontoänderungen den Kontonamen und bei Importen den frei gewählten Titel | bewusst so (Nachvollziehbarkeit); Titel ohne Namen von Personen wählen | Offen |
| Inhalt der Protokolle einheitlich: überall nur Pfad-Muster, keine Kennungen von Personen, kein zweites Zugriffsprotokoll (uvicorn mit `--no-access-log`) | umgesetzt für Server, `shared/`, Escola und Deepsign (#259) | Im Test |
| Testplattform DEV | Anmeldung mit zweitem Faktor; Prüfspur mit Person, Pfad-Vorlage und Status, ohne Inhalte | Im Test |
| Administratorzugänge zum Server und Notfallzugriff | festhalten, wer Zugriff hat | Offen |

## 4. Drittanbieter und KI-Dienste

| Punkt | Stand | Status |
| --- | --- | --- |
| Fremdsysteme | die zehn Systeme aus Abschnitt 1; sie erhalten nur, was der Abnehmer sendet | Im Test |
| Verträge und Auftragsbearbeitungen je Fremdsystem | Ablageort festhalten; besonders Deepsign, ePost, Microsoft, LMVZ (inoffizielle Schnittstelle) | Offen |
| Hosting | VPS bei Infomaniak in der Schweiz; TLS über Let's Encrypt; DNS über Cloudflare | Im Test |
| GitHub | Quellcode, Actions und Pages; keine Personendaten in Repository, Issues und Protokollen der Actions | Im Test |
| Telemetrie, Fehlerdienste, KI-Dienste | keine Aufrufe im Code gefunden; Personendaten gehen an keinen KI-Dienst | Im Test |
| Mailversand der Testplattform DEV | Anbieter und Vertrag festhalten | Offen |

## 5. Backups und Wiederherstellung

| Punkt | Stand | Status |
| --- | --- | --- |
| Connectors | keine eigenen Daten, deshalb keine Sicherung von Fachdaten; `.env` mit den Schlüsseln getrennt sichern | Im Test |
| Testplattform DEV | Sicherung der Datenbank (Umfang, Ort, Frist, Verschlüsselung) und Test der Wiederherstellung | Offen |

## 6. Rechte der betroffenen Personen

| Punkt | Stand | Status |
| --- | --- | --- |
| Auskunft, Berichtigung, Löschung | zuständig ist die Stelle, die das Fremdsystem bzw. das abrufende Modul führt; die Connectors halten keine eigenen Bestände | Im Test |
| Auskunft über Protokolle und über Einträge der Testplattform DEV | Ablauf und zuständige Stelle festlegen | Offen |
| Information der betroffenen Personen | über die Datenschutzerklärung der Schule; Hinweis auf die Fremdsysteme prüfen | Offen |

## Entscheide

| Datum | Punkt | Entscheid | Quelle |
| ----- | ----- | --------- | ------ |
| 17.12.2026 | Vertrag | Eigener Vertrag `spec/v1/connector` mit benannten Ausnahmen im Architektur-Repo | `docs/PLAN-VERTRAG-2026-12.md` Abschnitt 6, EduKSX-Architektur #188 |
| 17.12.2026 | Zugriff | Schlüssel je Abnehmer erst nach dem Echtbetrieb der Registry | `docs/PLAN-VERTRAG-2026-12.md` Abschnitt 6, #251 |
| 28.12.2026 | Tests mit echten Konten | Lesen echter Daten ist im lokalen Docker erlaubt, Schreiben nicht (ändert den Rahmen in #279 und #281, der nur den Server zuliess). Die Freigabe der Schule holt die projektverantwortliche Person ein, sie steht noch aus. | Projektverantwortliche:r, Entscheidkarte |
| 28.12.2026 | Angaben zur Anmeldung in Escola «Alles» | Angemeldete Geräte und Passkeys werden trotz Datenminimierung gelesen, nur auf Abruf und ohne ihre Kennungen; nichts davon wird gespeichert | Projektverantwortliche:r, Entscheidkarte, #357 |
| 28.12.2026 | Aufbewahrung | Testläufe der Testplattform DEV 90 Tage, Testszenarien bis zum Löschen von Hand | Projektverantwortliche:r, #367 |
| 28.12.2026 | Betreiberin des öffentlichen Service | Die projektverantwortliche Person mit EduKSX, für mehrere Schulen; je Schule ein Vertrag zur Auftragsbearbeitung | Projektverantwortliche:r, #301 |
| 28.12.2026 | Vorabkontrolle | Die Datenschutzbeauftragte wird jetzt mit einer Voranfrage informiert, die projektverantwortliche Person verschickt sie | Projektverantwortliche:r, #301 |
