# Konzept: Öffentlicher Service (#317)

Stand: 2026-12-28 (Meilenstein «Öffentlicher Service 0.1.0») · Status: **IM TEST**

Ein Konzept ist eine Entscheidungsgrundlage. Gebaut ist der Service nach dem Auftrag vom 23.12.2026; der öffentliche
Betrieb bleibt aus, bis Server, Texte und Freigaben stehen; Systeme mit Personendaten folgen erst nach der DSFA (#301).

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
| E3 | Modi | – | normal (Basisdienste) und erweitert (alle Endpunkte) | BESCHLOSSEN 23.12.2026 | Im Test |
| E4 | Eigener Prozess? | im Connector-Server / eigener Container | eigener Container ohne Zugangsdaten des Servers | EMPFOHLEN | Im Test |
| E5 | Vorgabe der Rechte | alles / nur Lesen | nur Lesen, Rest wählt die Person | BESCHLOSSEN 23.12.2026 | Im Test |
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
| E16 | PHP-Client (EduKSX-Connectors-Client #8) | jetzt / später | nach dem Merge und dem Test mit echten Konten | BESCHLOSSEN 23.12.2026 | Im Test |
| E17 | Test mit echten Konten | – | Projektverantwortliche:r meldet sich selbst an, zuerst nur lesend; Zugangsdaten gehen nie in den Chat | BESCHLOSSEN 23.12.2026 | Offen |
| E18 | Umfang der APIs | nur Alltag / ganze Schnittstelle | alles aus den offiziellen Beschreibungen, mindestens alle Funktionen der Intranet-Plugins (`docs/VERGLEICH-INTRANET.md`) | BESCHLOSSEN 23.12.2026 | Im Test |
| E19 | Oberfläche | statische Seite ergänzen / mit `@eduksx/ui` neu bauen | mit den Bausteinen aus `@eduksx/ui` neu gebaut, Bau im Dockerfile (#339) | BESCHLOSSEN 24.12.2026 | Im Test |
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
| Konto absichtlich sperren (fünf falsche Passwörter) | hingenommen: Sperre gilt nur hier und 15 Minuten, die Anmeldung direkt am Fremdsystem bleibt möglich | Offen |
| Viele grosse Antworten gleichzeitig von einem selbst betriebenen Server | nur freigegebene Server sind erreichbar (`DIENST_FREIGABEN`); der Container startet bei Speichermangel neu, Sitzungen gehen verloren | Offen |
| Fremde Inhalte im Browser | Antworten mit `sandbox`, Dateien nur als Download, strenge Inhaltsrichtlinie | Im Test |
| Login eines Systems geht an ein anderes (gleiche Adresse für alle) | Eintrag im Passwortmanager nennt System und Anmeldeweg; ein fremder Eintrag wird nicht abgeschickt. Einträge ohne System (z. B. aus 1Password) lassen sich nicht prüfen | Im Test |
| Versehentliches Schreiben | Rechte einzeln, Probelauf, Löschen und Versand getrennt | Im Test |

### Abweichungen von EduKSX-UI und Core

- Die Oberfläche ist eine React-Seite mit den Bausteinen aus `@eduksx/ui` (`server/oberflaeche`, #339). Sie wird beim Bau des
  Images zu statischen Dateien; Node und Laravel sind im fertigen Image nicht enthalten. Status: Im Test.
- `/sitemap` nutzt den Baustein `Sitemap` aus `@eduksx/ui` 0.14.0 mit den Daten des Menüs. Status: Im Test.
- Alle vier Stile (Klassisch als Vorgabe, Campus, Bühne, Clay) sind freigegeben. Die Inhaltsrichtlinie der Seiten erlaubt dafür
  `data:` bei Bildern (Modul-Symbole), bei Skripten nicht. Status: Im Test.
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

| Issue | Inhalt | Status |
|---|---|---|
| #317 | Öffentlicher Service | Im Test |
| #318–#322 | SBB, Schulferien, GeoAdmin, Glossary, IDA | Im Test |
| #325 | Confluence (ICT-Wiki) | Im Test |
| #323 | Entra: Benutzer:innen anlegen und ändern | Im Test |
| #326 | Entra: Anmeldung mit Microsoft-Konto | Im Test |
| #330 | Ganze offizielle Schnittstellen und Abläufe der Intranet-Plugins | Im Test |
| #339 | Oberfläche mit den Bausteinen aus EduKSX-UI | Im Test |
| #301 | DSFA und Vorabkontrolle, Entwurf in `docs/DSFA-OEFFENTLICHER-SERVICE.md` | In Arbeit |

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
