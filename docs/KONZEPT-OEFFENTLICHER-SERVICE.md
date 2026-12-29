# Konzept: Öffentlicher Service (#317)

Stand: 2026-12-28 (gebaut in Version 0.2.0, Betrieb in «0.3.0 – Server-Betrieb») · Status: **IM TEST**

Ein Konzept ist eine Entscheidungsgrundlage. Gebaut ist der Service nach dem Auftrag vom 23.12.2026; der öffentliche
Betrieb bleibt aus, bis Server, Texte und Freigaben stehen; Systeme mit Personendaten folgen erst nach der DSFA (#301).

## Was noch offen ist

Gebaut ist alles, was das Konzept vorsieht. Offen sind Nachweise, Betrieb und Datenschutz.

| Nr. | Punkt | Wer | Blockiert | Issue | Status |
|---|---|---|---|---|---|
| O1 | Freigabe der Schule für das Lesen echter Daten einholen | Projektverantwortliche:r | O2 | #375 | Offen |
| O2 | Mit echten Konten lesend prüfen (E17), auch den Passwortmanager in 1Password, Edge und Firefox (E21) | Projektverantwortliche:r meldet sich an, KI-Agent behebt Fehler | O7 | #375, #279, #280, #281 | Offen |
| O3 | App-Registrierung für die Anmeldung mit Microsoft-Konto anlegen (E15) | Projektverantwortliche:r | Test von Entra | #375 | Offen |
| O4 | Seiten 1–8 der SL-Planer-Dokumentation liefern (E10) | Projektverantwortliche:r | Prüfung SL-Planer | #202 | Offen |
| O5 | Image, Stack, Proxy und DNS auf test-01 und prod-01 eingerichtet, Platz geprüft (E11) | Betrieb, KI-Agent | O7 | #374 | 🟢 Erledigt |
| O6 | Texte «Datenschutz» und «Rechtliches» gelesen, Name, Ort und Kontakt der Betreiberin festgelegt (E12, E22) | Projektverantwortliche:r | O7 | #374 | 🟢 Erledigt |
| O7 | Einschalten in zwei Schritten: SBB, Schulferien, GeoAdmin und Glossary laufen seit 29.12.2026; Systeme mit Personendaten erst nach O1, O2 und O8 (E7) | Projektverantwortliche:r gibt frei | – | #374, #301 | In Arbeit |
| O8 | Voranfrage an die Datenschutzbeauftragte verschicken (Entwurf liegt vor), danach DSFA fertigstellen und einreichen; je Schule ein Vertrag zur Auftragsbearbeitung | Projektverantwortliche:r | O7, zweiter Schritt | #301 | In Arbeit |
| O9 | Annahmen bestätigt am 28.12.2026: eigener Container (E4), Kontosperre durch Dritte und Neustart bei Speichermangel hingenommen (Abschnitt 4, Sicherheit) | Projektverantwortliche:r | – | – | Erledigt |

## 1. Ziel

Auftrag vom 23.12.2026: Der Connector wird ein öffentlicher Service, der vorerst nichts speichert. Alle Connectors sind
verwendbar. Bei Systemen ohne API meldet sich die Person über einen durchgereichten Login an und erhält ein
Sitzungstoken. Der normale Modus bietet Basisdienste, der erweiterte Modus alle Endpunkte. Am Ende sind alle
Schnittstellen über eine API verwendbar.

**Nichtziele:** eigene Benutzerkonten, Speicherung von Zugängen, geplante Abläufe, Abgleich zwischen Systemen,
Umstellung der Intranet-Plugins.

## 2. Ablauf

1. Person wählt ein System und einen Anmeldeweg, gibt den Zugang ein und wählt die Rechte (Vorgabe: nur Lesen).
2. Der Service meldet sich am System an, bei Escola mit dem zweiten Faktor.
3. Er gibt ein Sitzungstoken aus. Dieses gilt für genau ein System; mehrere Systeme gleichzeitig sind möglich.
4. Normaler Modus: Personen, Gruppen, Dokumente, Geräte, Verbindungen, Ferien, Adressen, Begriffe.
   Erweiterter Modus: jeder Endpunkt des Systems.
5. Abmelden verwirft Zugang und Token im Service. Bei Escola endet dabei auch die Sitzung im System; bei den übrigen
   Systemen läuft deren Zugriffstoken von selbst ab, der Service kennt es danach nicht mehr.

## 3. Entscheide

| Nr. | Frage | Optionen | Entscheid | Verbindlichkeit | Status |
|---|---|---|---|---|---|
| E1 | Was wird gespeichert? | nichts / verschlüsselte Zugänge | nichts, auch keine Datei | BESCHLOSSEN 23.12.2026 | Erledigt |
| E2 | Anmeldung ohne API | durchgereichter Login / Browser-Erweiterung | durchgereichter Login mit Sitzungstoken | BESCHLOSSEN 23.12.2026 | Im Test |
| E3 | Modi | – | normal (Basisdienste) und erweitert (alle Endpunkte) | BESCHLOSSEN 23.12.2026 | Erledigt |
| E4 | Eigener Prozess? | im Connector-Server / eigener Container | eigener Container ohne Zugangsdaten des Servers | BESCHLOSSEN 28.12.2026 | Erledigt |
| E5 | Vorgabe der Rechte | alles / nur Lesen | nur Lesen, Rest wählt die Person | BESCHLOSSEN 23.12.2026 | Erledigt |
| E6 | Wer darf den Service nutzen? | alle / freigegebene Schulen / Konto über Ident | nur freigegebene Schulen (`DIENST_FREIGABEN`, leer = niemand), kein eigenes Konto | BESCHLOSSEN 23.12.2026 | Im Test |
| E7 | Öffentlicher Betrieb nach IDG | alles nach DSFA / vorher nur Systeme ohne Personendaten | SBB, Schulferien, GeoAdmin und Glossary dürfen vorher öffentlich sein, alle übrigen erst nach der DSFA (#301, Entwurf: `docs/DSFA-OEFFENTLICHER-SERVICE.md`) | BESCHLOSSEN 23.12.2026 | Im Test |
| E8 | Architekturkonzept | – | Abweichung (öffentlich statt intern) als eigener Pull Request in EduKSX-Architektur (#420, gemergt 23.12.2026) | BESCHLOSSEN 23.12.2026 | Erledigt |
| E9 | CMI: Weboberfläche oder API-Schlüssel | beide | beide Wege bleiben; Nutzung der internen Schnittstelle ist abgesprochen oder vertretbar | BESCHLOSSEN 23.12.2026 | Im Test |
| E10 | SL-Planer: Adresse und Login der API | – | `https://slplaner.ch` annehmen und beim Test mit echtem Konto prüfen (#202) | BESCHLOSSEN 23.12.2026 | Offen |
| E11 | Server und Adresse | eigener VPS / gemeinsam mit dem Connector SekBülach / prod-01 von EduKSX | prod-01 von EduKSX, `connectors.eduksx.ch`, eigener Container (ersetzt den Infomaniak-VPS vom 23.12.2026); vorher den Platz auf prod-01 prüfen. Der Connector SekBülach mit echten Zugängen bleibt auf eigenen Servern (#233, #234) | BESCHLOSSEN 28.12.2026 | Offen |
| E12 | Datenschutz und Rechtliches | eigene Seiten / Links | eingebaute Seiten als Entwurf, Prüfung durch Projektverantwortliche:r vor dem Einschalten | BESCHLOSSEN 23.12.2026 | Im Test |
| E13 | IDA, Glossary, Confluence, LMVZ (inoffiziell), SBB über freien Dienst | je aufnehmen / weglassen | alle aufnehmen; der Ausschluss von IDA und Glossary vom 11.12.2026 gilt nicht mehr | BESCHLOSSEN 23.12.2026 | Im Test |
| E14 | ePost Produktion | – | `https://api.epost.ch`; Vorgabe im Formular bleibt die Testumgebung | BESCHLOSSEN 23.12.2026 | Im Test |
| E15 | Entra | App-Registrierung / Microsoft-Konto / beides | beides; Anmeldung mit Microsoft-Konto als eigenes Issue (#326), umgesetzt; ein Mandant oder mehrere (`DIENST_MICROSOFT_MANDANT`), Freigabe je Mandant wie bisher | BESCHLOSSEN 23.12.2026 | Im Test |
| E16 | PHP-Client (EduKSX-Connectors-Client #8) | jetzt / später | gebaut, auf Freigabe vom 28.12.2026 vor dem Test mit echten Konten; der Nachweis folgt mit O2 | BESCHLOSSEN 28.12.2026 | Im Test |
| E17 | Test mit echten Konten | – | Projektverantwortliche:r meldet sich selbst an, zuerst nur lesend, lokal im Docker; Zugangsdaten gehen nie in den Chat. Die Freigabe der Schule steht aus (#375) | BESCHLOSSEN 23.12.2026, ergänzt 28.12.2026 | Offen |
| E18 | Umfang der APIs | nur Alltag / ganze Schnittstelle | alles aus den offiziellen Beschreibungen, mindestens alle Funktionen der Intranet-Plugins (`docs/VERGLEICH-INTRANET.md`) | BESCHLOSSEN 23.12.2026 | Im Test |
| E19 | Oberfläche | statische Seite ergänzen / mit `@eduksx/ui` neu bauen | mit den Bausteinen aus `@eduksx/ui` neu gebaut, Bau im Dockerfile (#339) | BESCHLOSSEN 24.12.2026 | Erledigt |
| E20 | Einmalpasswort-Datei | Testplattform DEV / Service / keine | nicht nötig, der Service hat keine eigenen Konten | BESCHLOSSEN 24.12.2026 | Erledigt |
| E21 | Logindaten nicht jedes Mal eingeben | Passwortmanager / eigener verschlüsselter Tresor im Browser | Passwortmanager (1Password, Chrome, Edge, Firefox), Einträge mit System im Namen (#349), bei Deepsign Passwort und Client-Secret in einem Eintrag (#356); ein eigener Tresor höchstens später und freiwillig. E1 bleibt | BESCHLOSSEN 26.12.2026 | Im Test |
| E22 | Wer betreibt den Service? | Schule / projektverantwortliche Person mit EduKSX / offen lassen | projektverantwortliche Person mit EduKSX, für mehrere Schulen mit je einem Vertrag zur Auftragsbearbeitung (#301) | BESCHLOSSEN 28.12.2026 | Offen |

## 4. Umsetzung

| Teil | Datei | Aufgabe |
|---|---|---|
| Sitzung im Aufruf | `shared/sitzung.py` | Zugang, Rechte und Client einer Person; ohne Sitzung arbeiten die APIs wie bisher |
| Speicher | `server/dienst/speicher.py` | Sitzungen im Arbeitsspeicher, vom Token nur der Hashwert, Ablauf, Abmelden |
| Anmeldung | `server/dienst/anmeldung.py` | Anmeldewege und Felder je System, Login, zweiter Faktor |
| Kante | `server/dienst/kante.py` | prüft Token, Modus und Rechte vor jedem Aufruf, entfernt fremde Kopfzeilen, setzt Schutzköpfe |
| Basisdienste | `server/dienst/basis.py` | einheitliche Felder über den Endpunkten der APIs |
| Offizielle Aufrufe | `shared/katalog.py`, `<system>_api/schnittstelle.tsv` | jeder beschriebene Aufruf unter dem Originalpfad, mit Rechten je Aufruf |
| Microsoft-Konto | `server/dienst/microsoft.py`, `server/oberflaeche/src/microsoft.tsx` | Anmeldung bei Microsoft im eigenen Fenster (Authorization Code mit PKCE) |
| Oberfläche | `server/oberflaeche` | React mit `@eduksx/ui` 0.18.0, gebaut nach `server/dienst/seite` |
| PHP-Client | EduKSX-Connectors-Client, `PublicService`, `ServiceSession` | Anmeldung und Aufrufe aus PHP; EduKSX-Module nutzen weiterhin nur den internen Connector-Server |

### Sicherheit

| Gefahr | Massnahme | Status |
|---|---|---|
| Zugänge des Servers werden mitbenutzt | in einer Sitzung zählen nur deren Angaben; eigener Container ohne `connectors.env` | Im Test |
| Passwort bleibt liegen | bei durchgereichtem Login nach der Anmeldung verworfen; bei OAuth bis Sitzungsende nur im Speicher | Im Test |
| Token gestohlen | kurze Lebensdauer, nur als Hashwert abgelegt, keine Cookies, keine Ablage im Browser | Im Test |
| Durchprobieren von Passwörtern | Bremse je Absender und je Konto, unabhängig von der Schreibweise; falsche Codes zählen über neue Anmeldungen hinweg; laufende Versuche zählen mit | Im Test |
| Zugangsdaten im Protokoll oder auf der Platte | Protokoll nur mit Methode, Pfad-Muster und Status; Fehlertexte (nur mit Schalter) ohne Token und Abfrageteile; Uploads bleiben im Arbeitsspeicher | Im Test |
| Fremde Anmeldung unterschieben (Link zu Microsoft an eine andere Person schicken) | den Code löst nur die Seite mit dem Sitzungstoken ein; er kommt im Fragment der Adresse und damit nie an den Server oder ins Protokoll; Zustand, Nonce und PKCE je Anmeldung, einmal gültig | Im Test |
| Aufruf interner Adressen (SSRF) | nur HTTPS auf öffentliche Adressen (`shared/ausgehend.py`), nur freigegebene Schulen | Im Test |
| Überlastung | Höchstzahl der Sitzungen, gleichzeitige Aufrufe, Grössen- und Abruflimit, Grenze beim Entpacken, Höchstdauer je Antwort, Dateien nur mit gültiger Sitzung | Im Test |
| Konto absichtlich sperren (fünf falsche Passwörter) | hingenommen: Sperre gilt nur hier und 15 Minuten, die Anmeldung direkt am Fremdsystem bleibt möglich (BESCHLOSSEN 28.12.2026) | Erledigt |
| Viele grosse Antworten gleichzeitig von einem selbst betriebenen Server | nur freigegebene Server sind erreichbar (`DIENST_FREIGABEN`); hingenommen: der Container startet bei Speichermangel neu, Sitzungen gehen verloren (BESCHLOSSEN 28.12.2026) | Erledigt |
| Fremde Inhalte im Browser | Antworten mit `sandbox`, Dateien nur als Download, strenge Inhaltsrichtlinie | Im Test |
| Login eines Systems geht an ein anderes (gleiche Adresse für alle) | Eintrag im Passwortmanager nennt System und Anmeldeweg; ein fremder Eintrag wird nicht abgeschickt. Einträge ohne System (z. B. aus 1Password) lassen sich nicht prüfen | Im Test |
| Versehentliches Schreiben | Rechte einzeln, Probelauf, Löschen und Versand getrennt | Im Test |

### Abweichungen von EduKSX-UI und Core

- Die Oberfläche ist eine React-Seite mit den Bausteinen aus `@eduksx/ui` (`server/oberflaeche`, #339). Sie wird beim Bau des
  Images zu statischen Dateien; Node und Laravel sind im fertigen Image nicht enthalten. Status: Erledigt.
- `/sitemap` nutzt den Baustein `Sitemap` aus `@eduksx/ui` mit den Daten des Menüs. Status: Erledigt.
- Alle vier Stile (Klassisch als Vorgabe, Campus, Bühne, Clay) sind freigegeben. Die Inhaltsrichtlinie der Seiten erlaubt dafür
  `data:` bei Bildern (Modul-Symbole), bei Skripten nicht. Status: Erledigt.
- Kein Modulwechsel und kein Menü der Person: Der Service ist öffentlich und hat keine Konten. Status: Erledigt.
- Keine eigenen Konten aus Core/Ident (E6). Status: Erledigt.

### Grenzen

- Ein Neustart beendet alle Sitzungen. Mehrere Prozesse brauchen einen gemeinsamen Speicher und damit einen neuen
  Entscheid zu E1.
- LMVZ verlangt das Zugriffstoken aus dem angemeldeten Browser; ein eigener Login ist nicht aufgezeichnet.
- IDA hat noch keine Schnittstelle.
- Für Escola, CMI, SL-Planer und LMVZ gibt es keine öffentliche, vollständige Beschreibung. Umgesetzt ist, was aufgezeichnet
  oder als Dokument vorliegt.
- Die Einstufung der Rechte je Originalaufruf folgt Regeln aus Pfad und Methode (`werkzeuge/schnittstellen.py`), nicht einer
  Prüfung jedes einzelnen der rund 20'600 Aufrufe.

## 5. Issues

Die Issues zum Bau hat die projektverantwortliche Person am 28.12.2026 gesammelt abgehakt und geschlossen. Geschlossen heisst
nicht, dass alles belegt ist; die Spalte «Nachweis» nennt, was fehlt.

| Issue | Inhalt | Nachweis | Status |
|---|---|---|---|
| #317 | Öffentlicher Service | nachgebaute Systeme; echte Konten fehlen (O2) | Erledigt |
| #318–#321 | SBB, Schulferien, GeoAdmin, Glossary | live lesend geprüft | Erledigt |
| #322 | IDA | IDA hat noch keine Schnittstelle, darum nicht prüfbar | Erledigt |
| #323, #326 | Entra: Benutzer:innen anlegen, Anmeldung mit Microsoft-Konto | nachgebaut; echte Konten fehlen (O2, O3) | Erledigt |
| #325 | Confluence (ICT-Wiki) | nachgebaut; echtes Konto fehlt (O2) | Erledigt |
| #330 | Ganze offizielle Schnittstellen und Abläufe der Intranet-Plugins | nachgebaut; echte Konten fehlen (O2) | Erledigt |
| #339 | Oberfläche mit den Bausteinen aus EduKSX-UI | in Chromium geprüft | Erledigt |
| #349, #356 | Logindaten im Passwortmanager | Chromium, #349 auch Firefox; 1Password und Edge fehlen (O2) | Erledigt |
| EduKSX-Connectors-Client #8 | PHP-Client | nachgebaute Systeme; echte Konten fehlen (O2) | Im Test |
| #375 | Mit echten Konten prüfen | – | Offen |
| #374 | Auf prod-01 einschalten | läuft auf test-01 und prod-01, je eine Abfrage bei allen vier Systemen | Im Test |
| #202 | SL-Planer: Annahmen klären | wartet auf O4 | Offen |
| #301 | DSFA und Vorabkontrolle, Entwurf in `docs/DSFA-OEFFENTLICHER-SERVICE.md` | Voranfrage entworfen | In Arbeit |

## 6. Verlauf

- 2026-12-23: Konzept angelegt, erste Fassung gebaut; 17 offene Fragen entschieden (E5–E17), Freigabeliste und Vorgabe ohne Personendaten umgesetzt.
- 2026-12-23: E18, ganze offizielle Schnittstellen und Abläufe der Intranet-Plugins (#330).
- 2026-12-24: Stand nachgeprüft: Status nachgeführt, fehlende Punkte der Oberfläche erfasst (#339), Name der Oberfläche «EduKSX-Connectors» statt «EduKSX-Connect» (Modulregister).
- 2026-12-24: E19 und E20; Oberfläche mit `@eduksx/ui` neu gebaut (#339).
- 2026-12-24: E15 umgesetzt (#326), `@eduksx/ui` 0.14.0 mit Baustein `Sitemap`, Entwurf der DSFA (#301).
- 2026-12-24: Theme-Umschaltung («Erscheinungsbild») ergänzt; Systeme ohne Zugang und Rechte öffnen ihre Sitzung selbst (#339).
- 2026-12-26: E21, Logindaten im Passwortmanager (#349).
- 2026-12-26: `@eduksx/ui` 0.16.0 mit wählbarem Stil (#339).
- 2026-12-28: E16, PHP-Client für den Service gemergt (EduKSX-Connectors-Client #8), noch nicht mit echten Konten geprüft.
- 2026-12-28: E21 ergänzt, Client-Secret von Deepsign im Passwortmanager (#356).
- 2026-12-28: `@eduksx/ui` 0.18.0 (#339).
- 2026-12-28: Übersicht «Was noch offen ist» (O1–O9) ergänzt, Status nach dem Abschluss der Issues nachgeführt, E11 (prod-01) und E22 (Betreiberin) neu, Issues #374 und #375.
- 2026-12-28: E4 und zwei hingenommene Risiken beschlossen (O9).
- 2026-12-28: Image und Stack-Vorlage für prod-01 (#374).
- 2026-12-29: Service auf test-01 und prod-01 eingeschaltet, nur Systeme ohne Personendaten; O5 und O6 erledigt (#374).
