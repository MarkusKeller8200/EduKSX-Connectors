# Escola-API

REST-API für **Escola (sekbuelach.ch)** zur Weiterverwendung in anderen Projekten (z. B. IDA):

- **Anmeldung** mit Benutzername, Passwort und Zwei-Faktor-Code, plus Logout und eigene Loginseite
- **Stundenplan & Stammdaten** lesen: Klassen, Fächer, Lehrpersonen, Räume, Tage, Lektionen, Einträge
- **Arbeitsgruppen** lesen, Schüler:innen einteilen und entfernen; **Austritt** erfassen
- **Rollen** lesen und Personen zuordnen (Lehrpersonen, Schulleitung, eigene Rollen)
- **Klassenlehrpersonen** setzen und **Fächer-Zuteilung** (Klassen und Arbeitsgruppen, aktuelles und kommendes SJ) inkl. Rechte KLR/FP/SpM/Abs
- **Stundenplan schreiben**: Einträge anlegen, ändern, löschen; Lehrperson ersetzen (Nachfolge)
- **Eltern/Bezugspersonen** lesen, anlegen, verknüpfen, Sorgerecht setzen, entfernen
- **Schüler:innen & Personen** lesen, anlegen (auch ohne Klasse), einer Klasse zuordnen und (optional) schreiben
- **Schuljahr vorbereiten:** Klassenlisten, Eltern je Klasse, Vorprüfung von Importlisten auf Duplikate
- **Zeugnisse** aus dem Zeugnis-/Formular-Archiv lesen und als PDF herunterladen (Schalter `ESCOLA_ZEUGNISSE`)
- **Dokumente** als Platzhalter vorbereitet

Escola hat keine offizielle API. Diese Schnittstelle nutzt dieselben internen Aufrufe wie die
Escola-Weboberfläche und wertet deren Antworten aus.

## Übersicht aller Endpunkte

**Zugriff:** 🔓 ohne Anmeldung · 🔑 Anmeldung nötig (Header `X-Escola-Session` oder `ESCOLA_COOKIE`) ·
✏️ schreibt in Escola (nur mit `ESCOLA_SCHREIBEN=1` und `X-API-Key`) · ⏳ Platzhalter, noch nicht aktiviert.
Ist `ESCOLA_API_KEY` gesetzt, braucht zusätzlich jeder Aufruf den Header `X-API-Key`.
Listen-Endpunkte liefern mit `?format=csv` eine CSV-Tabelle.

### Testseite

`http://127.0.0.1:8080/testseite` (bzw. die Server-Adresse der API). Das Startskript öffnet
`/login?weiter=/testseite`: anmelden, danach geht es im **selben Tab** zur Testseite (das Session-Token gilt
nur pro Tab). API-Key oben rechts eintragen. Die Menügruppen links lassen sich auf- und zuklappen
(„alle auf / alle zu“); der Zustand bleibt im Tab erhalten.

**Daten lesen** (oberste Menügruppe, ändert nichts): Schüler:innen (mit/ohne Klasse, zukünftig, ehemalig),
Eltern/Bezugspersonen, Lehrpersonen, Personen nach Rolle (inkl. inaktive), Rollen, Klassen, Arbeitsgruppen,
Fächer, Lektionen/Zeiten, Schultage, Räume, Ressourcen, Stundenpläne, Zuteilungen und Klassenlehrpersonen
einer Klasse, Eltern einer Schülerin, Komplett-Export. Ergebnis als Tabelle mit Anzahl, Filter und
„Als CSV herunterladen“. Während des Ladens zählt die Seite die Einzelabfragen an Escola mit
(„läuft … 12 s · 37 Escola-Abfragen“, über `GET /api/v1/progress`).

**Schreib-Testfälle:**

Jeder Testfall läuft in fünf Schritten: **1 lesen → 2 schreiben/anlegen → 3 lesen → 4 rückgängig/löschen →
5 lesen**. Oben steht ein Vergleich der drei Lesestände; am Ende muss „Zurückgesetzt – Endstand entspricht dem
Anfang“ erscheinen. Schritte einzeln oder „Alle Schritte nacheinander“; Schreibschritte erst nach dem Haken
„Schreiben in Escola freigeben“, wo möglich auch als Probelauf.

| Testfall | Schreiben | Rückgängig |
|---|---|---|
| Feld einer Person / Schülerin | `PATCH /api/v1/persons|schueler/{id}` Testwert | alten Wert zurückschreiben |
| Rolle zuweisen | `PATCH /api/v1/persons/{id}/roles` hinzufügen | entfernen |
| Austritt | `POST /api/v1/students/{id}/departure` Datum | Datum leeren |
| Klassenwechsel | `POST /api/v1/students/{id}/class` Zielklasse ab heute | zurück in die bisherige Klasse (Escola-Verlauf zeigt beide Transfers) |
| Arbeitsgruppe | `POST /api/v1/students/{id}/working-groups` | `DELETE …/{ag}` |
| Bezugsperson | `POST /api/v1/students/{id}/guardians` bestehende Person | `DELETE …/{beziehung_id}` |
| Klassenlehrperson | `PUT /api/v1/classes/{id}/class-teachers` + Person | alte Belegung |
| Fach zuteilen | `PATCH /api/v1/teachers/{id}/subjects` hinzu (Klasse oder Arbeitsgruppe, SJ 0/1) | weg |
| Lektion | `POST /api/v1/classes/{id}/timetable/{day}/{lektion}` | `DELETE …/{eintrag_id}` |
| Mitarbeiter:in einstellen, Lehrperson ersetzen | nur Probelauf (Plan) | – |

Voreingestellt sind die Testobjekte (TEST TEST 649, SuS SuS 650, TEST_A1a 120, Arbeitsgruppe TEST 3).
Dazu ein „Freier Aufruf“ für jeden Endpunkt. Fälle, die nicht rückgängig zu machen sind (neue Person anlegen,
AHV setzen), gibt es auf der Testseite bewusst nur als Probelauf.

## Betrieb in einer Webanwendung

Die API ist ein Server-Dienst; eine Webanwendung ruft sie per HTTP auf. Direkt aus dem Browser geht es nicht
(Escola erlaubt keine fremden Seiten, Anmeldung per HttpOnly-Cookie). Varianten und Regeln:
[docs/betrieb-webanwendung.md](../../docs/betrieb-webanwendung.md). Mit Docker:

```bash
docker build -f apis/escola/Dockerfile -t escola-api .
docker run -p 8080:8080 --env-file apis/escola/.env escola-api
```

## Anmeldung

| Methode | Endpunkt | Zugriff | Zweck |
|---|---|---|---|
| GET | `/login` | 🔓 | Loginseite im Browser (Benutzername, Passwort, 2FA-Code, Abmelden) |
| POST | `/api/v1/auth/login` | 🔓 | Mit Benutzername und Passwort bei Escola anmelden, liefert das Session-Token |
| GET | `/api/v1/auth/2fa/methods` | Session | Verfügbare Zwei-Faktor-Methoden anzeigen (App, SMS …) |
| POST | `/api/v1/auth/2fa/method` | Session | Zwei-Faktor-Methode wählen |
| POST | `/api/v1/auth/2fa/resend` | Session | Bestätigungscode erneut senden |
| POST | `/api/v1/auth/2fa` | Session | Bestätigungscode eingeben und Anmeldung abschliessen |
| POST | `/api/v1/auth/2fa/app` | Session | Alternative: Bestätigung in der Escola-App anfordern |
| GET | `/api/v1/auth/2fa/app/{app_token}` | Session | Abfragen, ob die Bestätigung in der Escola-App erfolgt ist |
| GET | `/api/v1/auth/status` | Session | Status der Session (angemeldet, 2FA offen, abgelaufen) |
| POST | `/api/v1/auth/logout` | Session | Bei Escola abmelden und Session löschen |
| GET | `/api/v1/status` | 🔑 | Prüfen, ob der Escola-Zugang funktioniert |
| GET | `/api/v1/progress` | 🔑 | Anzahl bisheriger Escola-Abfragen dieser Session (für Fortschrittsanzeige bei langen Listen) |

### Stammdaten und Raster

| Methode | Endpunkt | Zugriff | Zweck |
|---|---|---|---|
| GET | `/api/v1/classes` | 🔑 | Alle Klassen und Arbeitsgruppen mit Schulhaus und Klassenlehrperson |
| GET | `/api/v1/subjects` | 🔑 | Alle Fächer mit ID, Kürzel und Namen |
| GET | `/api/v1/teachers` | 🔑 | Alle Lehrpersonen mit ID, Kürzel und Schulhaus |
| GET | `/api/v1/rooms` | 🔑 | Alle Räume beider Schulhäuser mit ID, Kürzel, Geschoss und Trakt (aus dem Modul Ressourcen) |
| GET | `/api/v1/resources` | 🔑 | Alle Ressourcen aus dem Modul Ressourcen mit Kategorie, Zeitprofil, reservierbar, Schulhaus |
| GET | `/api/v1/resources/categories` | 🔑 | Ressourcen-Kategorien (z. B. „Hibi – Trakt A“, „Mettmi – Trakt OST“) mit Anzahl |
| GET | `/api/v1/resources/time-slots` | 🔑 | Zeiteinteilung des Moduls Ressourcen je Profil (HIBI / METTMI) |
| GET | `/api/v1/days` | 🔑 | Wochentage mit Escola-Code (A–E) |
| GET | `/api/v1/lessons` | 🔑 | Lektionen je Schulhaus mit Escola-ID und Zeiten |

### Stundenplan

| Methode | Endpunkt | Zugriff | Zweck |
|---|---|---|---|
| GET | `/api/v1/entries` | 🔑 | Alle Stundenplan-Einträge als Tabelle (Klasse, Tag, Lektion, Fach, Lehrpersonen, Räume) |
| GET | `/api/v1/export` | 🔑 | Stammdaten, Raster und alle Einträge in einem JSON |
| GET | `/api/v1/classes/{id}/timetable/{day}/{lesson_id}` | 🔑 | Einträge einer Zelle mit IDs und was wählbar ist (Fächer, Räume, Lehrpersonen) |
| POST | `/api/v1/classes/{id}/timetable/{day}/{lesson_id}` | 🔑 ✏️ | Eintrag anlegen (`fach_id`, optional `raum_ids`, `lehrperson_ids`) |
| PATCH | `/api/v1/classes/{id}/timetable/{day}/{lesson_id}/{entry_id}` | 🔑 ✏️ | Fach, Räume, Lehrpersonen eines Eintrags ändern |
| DELETE | `/api/v1/classes/{id}/timetable/{day}/{lesson_id}/{entry_id}` | 🔑 ✏️ | Einen Eintrag löschen |
| POST | `/api/v1/classes/{id}/timetable/matching` | 🔑 ✏️ | Soll-Stundenplan (z. B. aus dem Stundenplaner) abgleichen: Standard Probelauf mit Plan (neu/ändern/bleibt), dann anwenden; löschen nur mit `loeschen: true` (WF-16) |
| POST | `/api/v1/teachers/{id}/replace` | 🔑 ✏️ | Nachfolge: Fächer, Klassenlehrperson-Plätze und Lektionen an eine andere Lehrperson übergeben |

### Schüler:innen

| Methode | Endpunkt | Zugriff | Zweck |
|---|---|---|---|
| GET | `/api/v1/students` | 🔑 | Alle Schüler:innen mit Klasse; mit `?ohne_klasse=true` die ohne Klasse |
| POST | `/api/v1/students` | 🔑 ✏️ | Schüler:in anlegen, mit Klasse oder ohne Klasse zum späteren Zuordnen |
| GET | `/api/v1/students/{id}` | 🔑 | Alle Felder einer Schülerin / eines Schülers, nach Reitern gruppiert |
| PATCH | `/api/v1/students/{id}` | 🔑 ✏️ | Felder einer Schülerin / eines Schülers ändern |
| GET | `/api/v1/students/{id}/class/options` | 🔑 | Wählbare Klassen für Ein-/Umteilung; `?schuljahr=1` mit den künftigen Klassennamen |
| GET | `/api/v1/students/{id}/school-career` | 🔑 | Schullaufbahn: Klassen je Schuljahr mit Von/Bis |
| PUT | `/api/v1/students/{id}/class/start` | 🔑 ✏️ | Beginn der Klassenzuteilung setzen, z. B. ab Schuljahresbeginn (nach Import/Transfer, die immer ab heute einteilen) |
| POST | `/api/v1/students/{id}/class` | 🔑 ✏️ | Klasseneinteilung und -umteilung (aktuelles SJ ab Stichtag oder kommendes SJ) |
| DELETE | `/api/v1/students/{id}/class` | 🔑 ✏️ | Schüler:in aus der Klasse nehmen (aktuelles oder kommendes SJ), danach „ohne Klasse“ |
| POST | `/api/v1/students/{id}/departure` | 🔑 ✏️ | Austritt erfassen (Austrittsdatum, optional Wegzug; optional sofort deaktivieren) |
| GET | `/api/v1/students/{id}/guardians` | 🔑 | Eltern/Bezugspersonen mit Funktion, Sorgerecht, abholberechtigt, gleicher Adresse |
| POST | `/api/v1/students/{id}/guardians` | 🔑 ✏️ | Bestehende Person verknüpfen (`person_id`) oder neue Bezugsperson anlegen |
| PATCH | `/api/v1/students/{id}/guardians/{relation_id}` | 🔑 ✏️ | Sorgerecht ändern (sorgeberechtigt / informationsberechtigt / keine) |
| DELETE | `/api/v1/students/{id}/guardians/{relation_id}` | 🔑 ✏️ | Verknüpfung entfernen (`?deaktivieren=true`: Bezugsperson zusätzlich deaktivieren) |
| POST | `/api/v1/students/{id}/parents/deactivate` | 🔑 ✏️ | Eltern ohne weitere aktive Kinder deaktivieren (Austritt) |
| GET | `/api/v1/persons/{id}/children` | 🔑 | Kinder, mit denen eine Bezugsperson verknüpft ist |

### Schuljahr vorbereiten

| Methode | Endpunkt | Zugriff | Zweck |
|---|---|---|---|
| GET | `/api/v1/class-lists?schuljahr=0\|1&schulhaus=…` | 🔑 | Eine Zeile pro Schüler:in mit Klasse, Schulhaus und Klassenlehrperson(en) – für ICT-Zugänge, Drucklisten, Abgleich (WF-13, WF-17) |
| GET | `/api/v1/import-lists/classes?stufe=6` | 🔑 Liste | Klassen mit Kindern der Stufe, auch gemischte (Klassenlisten für EduKSX-Registry) |
| POST | `/api/v1/import-lists` | 🔑 Liste | Klassenliste mit den verlangten Spalten, je Kind eine Zeile, nur lesend |
| GET | `/api/v1/classes/{id}/parents` | 🔑 | Alle Bezugspersonen der Kinder einer Klasse, Kinder ohne Eltern mit leeren Feldern – für App-Onboarding und Zuteilungsbrief (WF-14, WF-15) |
| GET | `/api/v1/classes/{id}/fields?namen=…&nur_leer=true` | 🔑 | Ausgewählte Felder aller SuS einer Klasse, z. B. Kontrollen Arzt/Zahnarzt; `nur_leer` = Liste der offenen (WF-18) |
| POST | `/api/v1/import/validate` | 🔑 | Importliste (Schüler:innen, Eltern) mit der Escola-Duplikatprüfung vorprüfen, legt nichts an (WF-11) |
| POST | `/api/v1/classes/{id}/class-start` | 🔑 ✏️ | Klassenbeginn aller SuS einer Klasse setzen (Standard: 1.8. bzw. späteres Eintrittsdatum) – nach dem Import einer Klasse (WF-11) |

🔑 Liste = eigener Schlüssel `ESCOLA_LISTEN_API_KEY`, siehe [Klassenlisten für EduKSX-Registry](#klassenlisten-für-eduksx-registry-386).

### Personen (Lehrpersonen, Mitarbeitende, weitere)

| Methode | Endpunkt | Zugriff | Zweck |
|---|---|---|---|
| GET | `/api/v1/persons/roles` | 🔑 | Alle Escola-Rollen live, inkl. eigener Rollen wie „_neu“ (Kennung `gruppe_<n>`) |
| GET | `/api/v1/persons` | 🔑 | Personen einer Rolle, z. B. `?rolle=lehrperson` (Standard: alle aktiven); `?rolle=allInactive` = deaktivierte |
| POST | `/api/v1/persons` | 🔑 ✏️ | Person mit einer Rolle anlegen, z. B. Lehrperson oder „_neu“ |
| GET | `/api/v1/persons/{id}` | 🔑 | Alle Felder einer Person, nach Reitern gruppiert |
| GET | `/api/v1/persons/{id}/complete` | 🔑 | Alles zu einer Person: Felder, Rollen, App-Status, Bezugspersonen bzw. Kinder, Schullaufbahn, Absenzen … (Abschnitt «Umfang») |
| PATCH | `/api/v1/persons/{id}` | 🔑 ✏️ | Felder einer Person ändern |
| POST | `/api/v1/persons/{id}/deactivate` | 🔑 ✏️ | Person deaktivieren (z. B. Austritt Mitarbeitende), umkehrbar |
| POST | `/api/v1/persons/{id}/activate` | 🔑 ✏️ | Deaktivierte Person wieder aktivieren |

### Arbeitsgruppen

| Methode | Endpunkt | Zugriff | Zweck |
|---|---|---|---|
| GET | `/api/v1/working-groups` | 🔑 | Alle Arbeitsgruppen mit ID, Name, Schulhaus und Anzahl Schüler:innen |
| GET | `/api/v1/working-groups/{id}/timetable` | 🔑 | Stundenplan-Einträge einer Arbeitsgruppe (L8, #13), CSV |
| GET | `/api/v1/students/{id}/working-groups` | 🔑 | Arbeitsgruppen einer Schülerin / eines Schülers |
| POST | `/api/v1/students/{id}/working-groups` | 🔑 ✏️ | In eine Arbeitsgruppe einteilen (`{"arbeitsgruppe_id": 3}`) |
| DELETE | `/api/v1/students/{id}/working-groups/{working_group_id}` | 🔑 ✏️ | Aus einer Arbeitsgruppe entfernen |

### Mitarbeitende (Einstellen, AHV, Schulmail, Austritt)

| Methode | Endpunkt | Zugriff | Zweck |
|---|---|---|---|
| POST | `/api/v1/employees` | 🔑 ✏️ | Einstellen in einem Schritt: prüfen, anlegen, Rollen, Felder, AHV, Schulmail |
| POST | `/api/v1/employees/address-list?dateiname=…` | 🔑 | Escola-Adressliste (.xlsx, .csv) lesen: Mitarbeitende mit einheitlichen Feldern, ohne Zugriff auf Escola; private Angaben nur mit `privat=true` |
| GET | `/api/v1/search/persons?ahv=…` / `?email=…` | 🔑 | Personen (aktiv + inaktiv) mit dieser AHV-Nummer bzw. E-Mail |
| GET | `/api/v1/help/school-mail?vorname=…&nachname=…` | 🔑 | Schulmail nach Regel bilden (ohne Escola-Zugriff) |
| PUT | `/api/v1/persons/{id}/ahv` | 🔑 ✏️ | AHV-Nummer setzen (Prüfziffer, eindeutig) |
| POST | `/api/v1/persons/{id}/school-mail` | 🔑 ✏️ | Schulmail bilden, auf Doppelte prüfen, als E-Mail (Geschäft) setzen |
| POST | `/api/v1/persons/{id}/departure` | 🔑 ✏️ | Austritt erfassen (Austrittsdatum, optional Wegzug / sofort deaktivieren) |
| GET | `/api/v1/teachers/{id}/assignment` | 🔑 | Klassenlehrperson-Plätze, Fach-Zuteilungen, Stundenplan-Einträge einer Lehrperson |
| POST | `/api/v1/persons/{id}/roles/departed` | 🔑 ✏️ | Alle zuordenbaren Rollen durch die Rolle „Ausgetreten“ ersetzen |

### Rollen

| Methode | Endpunkt | Zugriff | Zweck |
|---|---|---|---|
| GET | `/api/v1/roles` | 🔑 | Alle Escola-Rollen mit ID, Name, Schulhaus; `?nur_neue=true` zeigt neu dazugekommene |
| GET | `/api/v1/persons/{id}/roles` | 🔑 | Zugewiesene Rollen einer Person (`?alle=true`: alle mit Häkchen-Status) |
| PATCH | `/api/v1/persons/{id}/roles` | 🔑 ✏️ | Einer Person eine oder mehrere Rollen zuweisen bzw. entziehen (nur freigegebene Rollen) |

### Fächer-Zuteilung (Lehrpersonen ↔ Klasse)

| Methode | Endpunkt | Zugriff | Zweck |
|---|---|---|---|
| GET | `/api/v1/classes/{id}/class-teachers` | 🔑 | Klassenlehrpersonen A/B/C, aktuelles und kommendes Schuljahr (`?waehlbar=true`: alle wählbaren LP) |
| PUT | `/api/v1/classes/{id}/class-teachers` | 🔑 ✏️ | Klassenlehrpersonen setzen (max. 3, aktuelles und/oder kommendes Schuljahr) |
| GET | `/api/v1/classes/{id}/teachers?schuljahr=0\|1` | 🔑 | Alle Lehrpersonen einer Klasse mit Fächern, Art und Rechten KLR/FP/SpM/Abs/Gesundheit |
| GET | `/api/v1/working-groups/{id}/teachers?schuljahr=0\|1` | 🔑 | Alle Lehrpersonen einer Arbeitsgruppe (Fachklasse) mit Fächern |
| GET | `/api/v1/teachers/{id}/subjects?klasse_id=…` bzw. `?arbeitsgruppe_id=…` | 🔑 | Alle Fächer, welche die Lehrperson hat, und ihre Rechte |
| PATCH | `/api/v1/teachers/{id}/subjects` | 🔑 ✏️ | Fächer zuteilen/entfernen, Rechte setzen oder Vorlage anwenden (`klassenlehrperson`, `fachlehrperson`, `sopae`); Klasse oder Arbeitsgruppe, `schuljahr` 0/1 (Rechte im kommenden SJ seit 1.19) |

### Zeugnisse

🔐 = nur mit `ESCOLA_ZEUGNISSE=1` **und** `ESCOLA_API_KEY` (sonst `403`).

| Methode | Endpunkt | Zugriff | Zweck |
|---|---|---|---|
| GET | `/api/v1/students/{id}/report-cards` | 🔑 🔐 | Archivierte Zeugnisse (Titel, Schuljahr, `definitiv`, erstellt, ID); `?schuljahr=2026/27`, `?nur_definitiv=true`, CSV |
| GET | `/api/v1/students/{id}/report-cards/{report_card_id}/pdf` | 🔑 🔐 | Zeugnis als PDF herunterladen |
| GET | `/api/v1/classes/{id}/report-cards` | 🔑 🔐 | Zeugnisse aller SuS einer Klasse (je SuS und Titel das neueste; `?schuljahr`, `?titel`, `?nur_definitiv`) – Grundlage für WF-27 |

### Dokumente (L11, #3)

📁 = nur mit `ESCOLA_DOKUMENTE=1` **und** `ESCOLA_API_KEY` (sonst `403`).

| Methode | Endpunkt | Zugriff | Zweck |
|---|---|---|---|
| GET | `/api/v1/students/{id}/documents` | 🔑 📁 | Wurzelordner bzw. `?ordner_id=` mit Unterordnern und Dateien; `?alle=true`: alle Dateien aller Ordner |
| GET | `/api/v1/students/{id}/documents/{file_id}` | 🔑 📁 | Datei herunterladen |
| POST | `/api/v1/students/{id}/documents/{folder_id}?dateiname=…` | 🔑 📁 ✏️ | Datei hochladen (Rohdaten im Body), Standard Probelauf |
| DELETE | `/api/v1/students/{id}/documents/{file_id}` | 🔑 📁 ✏️ | Datei löschen (zum Rückgängigmachen eines Uploads), Standard Probelauf |

### Absenzen (L17, #9)

| Methode | Endpunkt | Zugriff | Zweck |
|---|---|---|---|
| GET | `/api/v1/classes/{id}/absences/selection` | 🔑 | Absenzen-Semester (IDs), Schüler:innen und Absenzarten einer Klasse |
| GET | `/api/v1/classes/{id}/absences?semester=…` | 🔑 | Absenz-Einträge einer Klasse (Datum, Schüler:in, Art, Dauer; `?roh=true` Escola-Felder), CSV |
| GET | `/api/v1/students/{id}/absences?semester=…` | 🔑 | Absenz-Einträge einer Schülerin / eines Schülers |

### Escola-App (L12, #4)

| Methode | Endpunkt | Zugriff | Zweck |
|---|---|---|---|
| GET | `/api/v1/persons/{id}/app` | 🔑 | App freigeschaltet (`app_aktiviert`), Anzahl Logins, letzter Login |
| GET | `/api/v1/classes/{id}/parents?app=true` | 🔑 | Eltern einer Klasse mit App-Status; `?nur_ohne_app=true` = Liste zum Nachfassen |

### Dokumentation der API selbst

| Methode | Endpunkt | Zugriff | Zweck |
|---|---|---|---|
| GET | `/testseite` | 🔓 | Testseite: Fälle lesen → schreiben → lesen → rückgängig → lesen, mit Vergleich |
| GET | `/docs` | 🔓 | Interaktive Doku: alle Endpunkte mit Parametern direkt ausprobieren |
| GET | `/openapi.json` | 🔓 | Maschinenlesbare Beschreibung (OpenAPI) – z. B. für Code-Generatoren im anderen Projekt |

## Anmeldung

Benutzername, Passwort und 2FA-Code werden **nur an Escola weitergereicht** und nirgends
gespeichert oder geloggt. Die Escola-Session lebt nur im Arbeitsspeicher der API. Der Aufrufer
bekommt ein zufälliges Session-Token, das er bei jedem Aufruf als Header `X-Escola-Session` mitsendet.

### Loginseite

`http://127.0.0.1:8080/login` öffnet eine einfache Anmeldeseite:

1. Benutzername + Passwort
2. Bestätigungscode (Authentifizierungs-App oder SMS) – mit „Code erneut senden“,
   Methodenwahl und Alternative „in der Escola-App bestätigen“
3. Anzeige des Session-Tokens (kopieren) und Abmelden

Das Token liegt nur im `sessionStorage` des Browser-Tabs. Mit `?weiter=/testseite` geht es nach dem Login
im selben Tab weiter. Die Felder heissen `username`, `password`, `api-key`, `one-time-code` – Passwort-Manager
wie 1Password füllen sie aus (im Eintrag die URL `http://127.0.0.1:8080` ergänzen).

**Ablauf gegenüber Escola** (live bestätigt 15.11.2026, Details in `escola_api/auth.py`):
`POST login.php` mit Referer (sonst 403 „Referrer check failed“) → `GET escola/api/logged-in-person`
(2FA-Methoden) → `PATCH …/two-factor/method` → `POST …/two-factor/verification` → erst dann
`redirectUrl` (`admin.php?page_request=5&fromLogin=1`). Vor dem Code weder `admin.php` noch
`…/two-factor/login-infos` aufrufen – beides beendet die halbe Anmeldung.

**Protokoll:** Jeder Login-Schritt erscheint im Startfenster mit Methode und Status – nie Benutzername, Passwort,
Code, Adressen oder Cookies (#259). Die Meldung von Escola kommt maskiert dazu, solange `CONNECTORS_FEHLERTEXT_PROTOKOLL`
ein gültiges Ablaufdatum trägt (nur für die Fehlersuche, höchstens 7 Tage). Abgelehnte API-Keys werden mit Grund protokolliert.

### Endpunkte

| Endpunkt | Zweck |
|---|---|
| `POST /api/v1/auth/login` `{benutzername, passwort, dauer_stunden?}` | Schritt 1 → `{status: "angemeldet" \| "2fa_erforderlich", session, methoden}` |
| `GET /api/v1/auth/2fa/methods` | verfügbare 2FA-Methoden |
| `POST /api/v1/auth/2fa/method` `{methode}` | Methode wählen (z. B. `totp`, `sms`) |
| `POST /api/v1/auth/2fa/resend` | Code erneut senden |
| `POST /api/v1/auth/2fa` `{code}` | Schritt 2: Code bestätigen → `angemeldet` (bei falschem Code erneut versuchen) |
| `POST /api/v1/auth/2fa/app` → `GET /api/v1/auth/2fa/app/{token}` | Alternative: Bestätigung in der Escola-App anfordern und abfragen |
| `GET /api/v1/auth/status` | `angemeldet`, `2fa_erforderlich` oder `abgelaufen` |
| `POST /api/v1/auth/logout` | bei Escola abmelden, Session löschen |

```bash
# 1. Login
curl -s -X POST localhost:8080/api/v1/auth/login -H 'Content-Type: application/json' \
     -d '{"benutzername":"…","passwort":"…"}'
# -> {"status":"2fa_erforderlich","session":"Xy…","methoden":[…]}

# 2. 2FA-Code
curl -s -X POST localhost:8080/api/v1/auth/2fa -H 'X-Escola-Session: Xy…' -H 'Content-Type: application/json' -d '{"code":"123456"}'

# 3. Daten
curl -s localhost:8080/api/v1/classes -H 'X-Escola-Session: Xy…'

# 4. Logout
curl -s -X POST localhost:8080/api/v1/auth/logout -H 'X-Escola-Session: Xy…'
```

- Die API hält angemeldete Sessions mit dem Escola-Keep-alive aktiv (alle 2 min) und verwirft
  Sessions nach 8 h ohne Aufruf (`ESCOLA_SESSION_LEERLAUF_SEK`).
- Mehrere Sessions sind voneinander getrennt (eigener Cookie-Speicher je Session).
- Konten, bei denen Escola zuerst die 2FA-Einrichtung oder eine Passwortänderung verlangt,
  bekommen `409` mit Hinweis – das einmal im Browser erledigen.
- Fallback ohne Login: `ESCOLA_COOKIE` mit dem Cookie einer Browser-Sitzung setzen; dann werden
  Aufrufe ohne `X-Escola-Session` darüber abgewickelt.

## Stundenplan & Stammdaten (lesend)

| Endpunkt | Inhalt | Filter |
|---|---|---|
| `GET /api/v1/classes` | Klassen + Arbeitsgruppen (ID, Name, Bezeichnung, Klassenlehrperson, Schulhaus) | `schulhaus`, `typ` |
| `GET /api/v1/subjects` | Fächer (ID, Kürzel, voller Name) | – |
| `GET /api/v1/teachers` | Lehrpersonen (ID, Name, Kürzel, Schulhäuser) | `schulhaus` |
| `GET /api/v1/rooms` | Räume je Schulhaus (ID, Kürzel, Geschoss, Nummer, Bezeichnung, Trakt) | `schulhaus` |
| `GET /api/v1/days` | Wochentage (Code A–E) | – |
| `GET /api/v1/lessons` | Lektionen **je Schulhaus** (Escola-ID, Nr, von, bis) | `schulhaus` |
| `GET /api/v1/entries` | alle Stundenplan-Einträge, eine Zeile pro Eintrag | `klasse_id`, `schulhaus`, `genau` |
| `GET /api/v1/export` | alles in einem JSON | – |

## Schüler:innen & Personen

| Endpunkt | Inhalt |
|---|---|
| `GET /api/v1/students` | alle Schüler:innen mit Klasse (Filter `klasse_id`, `schulhaus`, `schuljahr` 0/1) |
| `GET /api/v1/students?ohne_klasse=true` | Schüler:innen ohne Klasse und zukünftige Schüler:innen |
| `POST /api/v1/students` | Schüler:in anlegen – mit `klasse_id` oder ohne Klasse zum späteren Zuordnen |
| `POST /api/v1/students/{id}/class` | Schüler:in einer Klasse zuordnen (Transfer ab Stichtag) |
| `GET /api/v1/students/{id}` | alle Felder einer Schülerin / eines Schülers |
| `PATCH /api/v1/students/{id}` | Felder ändern |
| `GET /api/v1/persons/roles` | Escola-Rollen live (inkl. eigener Rollen wie „_neu“) |
| `GET /api/v1/persons?rolle=…` | Personen einer Rolle (Standard: alle aktiven) |
| `POST /api/v1/persons` | Person anlegen (`rolle`, z. B. `lehrperson`, `gruppe_4` = Schulverwaltung) |
| `GET /api/v1/persons/{id}` | alle Felder einer Person |
| `PATCH /api/v1/persons/{id}` | Felder ändern |

### Anlegen und später einer Klasse zuordnen

```bash
# 1. Schüler:in ohne Klasse vorbereiten
curl -X POST localhost:8080/api/v1/students -H 'X-Escola-Session: …' -H 'X-API-Key: …' -H 'Content-Type: application/json' \
     -d '{"nachname":"Muster","vorname":"Lea","geschlecht":"w","schulhaus":"Hinterbirch",
          "felder":{"geburtstag":"01.01.2013","nationality_id":"Schweiz"}}'
# -> 201 {"angelegt": true, "id": 653, ...}

# 2. Später zuordnen
curl -X POST localhost:8080/api/v1/students/653/class -H 'X-Escola-Session: …' -H 'X-API-Key: …' -H 'Content-Type: application/json' \
     -d '{"klasse_id": 92, "stichtag": "2027-08-16", "schuljahr": 1}'
```
- `geschlecht`: `w`, `m` oder `d`. `zukuenftig: true` legt die Person als „zukünftige:r Schüler:in“ an.
- Vor dem Anlegen fragt die API Escola nach möglichen Duplikaten. Gibt es welche, kommt `409` mit der
  Liste (ID, Name, Rollen). Mit `trotz_duplikat: true` wird trotzdem angelegt.
- `felder` setzt direkt nach dem Anlegen weitere Felder (gleiche Regeln wie `PATCH`).
- Klassenzuordnung: `schuljahr` 0 = aktuelles, 1 = kommendes; `stichtag` JJJJ-MM-TT (Standard: heute),
  nur fürs aktuelle Schuljahr.

### Klasseneinteilung, Umteilung, Entfernen

| Fall | Aufruf |
|---|---|
| Einteilung (ohne Klasse → Klasse) | `POST /api/v1/students/{id}/class` `{"klasse_id": 92, "stichtag": "2026-11-14"}` |
| Umteilung (Klasse A → Klasse B) | gleicher Aufruf mit der neuen Klasse |
| Einteilung fürs kommende Schuljahr | `POST /api/v1/students/{id}/class` `{"klasse_id": 92, "schuljahr": 1}` |
| Aus der Klasse nehmen | `DELETE /api/v1/students/{id}/class` (`?schuljahr=1` fürs kommende SJ, `?klasse_id=` optional) |
| Welche Klassen sind wählbar? | `GET /api/v1/students/{id}/class/options?schuljahr=0\|1` |

- Fürs **kommende Schuljahr** behalten die Klassen ihre ID, haben aber den künftigen Namen:
  92 (heute H_A1a) = „zukünftige H_A2a“. Abschliessende 3. Klassen sind dort nicht wählbar.
- Die API prüft die Klasse gegen die Auswahl, die Escola für diese Person anbietet. Die aktuelle Klasse
  selbst ist z. B. nicht wählbar.
- Nach dem Entfernen bleibt die Person bestehen und steht unter `GET /api/v1/students?ohne_klasse=true`.
- Rückgängig machen (Escola „Vorgang widerrufen“) bietet die API nicht an – stattdessen erneut zuordnen.
- **Stichtag nur ab heute:** Escola lehnt beim Transfer ein vergangenes Datum ab, auch serverseitig
  (`transferDate=2026-08-01` → „Ungültige Anfrage oder fehlende Eingaben.“, live geprüft 24.11.2026). Für einen
  Beginn in der Vergangenheit danach `PUT /api/v1/students/{id}/class/start` verwenden.

### Klassenbeginn in der Schullaufbahn (L19)

Import (auch direkt in eine Klasse) und Transfer teilen in Escola immer **ab heute** ein. Für die Migration bzw. den
Import im laufenden Schuljahr soll die Klasse ab Schuljahresbeginn (1.8.) bzw. ab einem späteren Eintrittsdatum
gelten. Escola erlaubt das nur in der Schullaufbahn (Person → Schullaufbahn → Eintrag → Bearbeiten → „Von:
Schuljahresbeginn“). Die API macht dasselbe:

```bash
curl -X PUT 'localhost:8080/api/v1/students/650/class/start?probelauf=true' … -d '{"ab": "schuljahresbeginn"}'
# {"id": 650, "schuljahr": 2026, "klasse": "TEST_A1a", "von_alt": "2026-11-24", "von_neu": "2026-08-01", "bis": "2027-07-31", …}
curl -X POST 'localhost:8080/api/v1/classes/120/class-start?probelauf=true' … -d '{"ab": "eintritt"}'
```
- `ab`: `schuljahresbeginn` (1.8.), `eintritt` (das spätere von 1.8. und dem Eintrittsdatum der Person) oder `JJJJ-MM-TT`.
  Das Datum muss im Schuljahr liegen (1.8.–31.7.) und vor dem Ende des Eintrags.
- Nur bei genau einem Klasseneintrag im Schuljahr; sonst `409` mit der Liste und `edit_id` angeben (z. B. nach einem
  Klassenwechsel – dort den Beginn nicht vor den vorherigen Eintrag legen).
- Die API liest danach die Schullaufbahn neu und prüft den Beginn. Escola vergibt dabei eine neue `edit_id`.
- `POST /api/v1/classes/{id}/class-start` arbeitet alle SuS der Klasse ab; Fehler einzelner SuS stehen in der Liste
  (`fehler`), der Rest läuft weiter.
- **Dauer** (gemessen 24.11.2026 mit SuS SuS 650, dieselben vier Escola-Aufrufe wie die API, 6 Durchläufe alle ok):
  lesen 0,18 s · Formular 0,16 s · speichern 0,22 s · prüfen 0,20 s = **Ø 0,76 s pro SuS** (0,65–0,92 s).
  Mit `ab: "eintritt"` kommt das Lesen des Eintrittsdatums dazu (geschätzt 1–1,5 s pro SuS): eine Klasse à 22 SuS
  ca. 20–30 s, alle ca. 1050 SuS ca. 15–25 min. Die API selbst ist noch nicht live gelaufen (Anmeldung mit 2FA nötig).

### Personenimport von Escola (WF-11, Tests 24.11.2026, Nachprüfung 27.11.2026)

Anfrage an Escola mit allen Antworten und unserem Stand: [`ESCOLA-SUPPORT.md`](ESCOLA-SUPPORT.md).

**Entscheid 30.11.2026:** keine Migration durch Escola. Die Schule bereitet pro Klasse eine Importdatei auf, Claude importiert sie
und korrigiert danach den Klassenbeginn über die API (Ablauf: [`ESCOLA-SUPPORT.md`](ESCOLA-SUPPORT.md) › Entscheid).

Der Massenimport läuft in Escola selbst (nicht über die API): Personen → Gruppe wählen → „Import“ → ERGÄNZEN/ÜBERSCHREIBEN →
Excel-Zeilen **inkl. Kopfzeile in ein Textfeld einfügen** (kein Datei-Upload) → Spaltenzuordnung → „Daten importieren“.
Die Datei dafür erzeugt der CMI-Converter [`werkzeuge/cmi2escola/`](werkzeuge/cmi2escola/README.md) (lokal, ein Blatt pro Klasse);
Testprotokoll vom 24.11.2026: [`felder/IMPORTTEST-2026-11-24.md`](felder/IMPORTTEST-2026-11-24.md).

| Gruppe vor dem Import | Wirkung | Zielfelder |
|---|---|---|
| „Schüler:innen (Klassen)“ + Klasse | SuS direkt in der Klasse (Jahrgangsstufe, Schuleinheit, Rolle), Eltern angelegt | 151 |
| „Zukünftige Schüler:innen (ohne Klasse)“ | SuS ohne Klasse, Eltern angelegt | 141 |
| „Schüler:innen (ohne Klasse)“ | allgemeiner Personenimport **ohne Vertreter-Felder** – nicht verwenden | 71 |

- **Nachprüfung 27.11.2026 nach Escolas Korrekturen** (TEST_A1a, 4 erfundene SuS + 8 Vertreter:innen, 1× neu, 2× erneut
  mit ERGÄNZEN bzw. ÜBERSCHREIBEN): alle unten gemeldeten Fehler behoben, ✔️ live. 12 Personen in unter 8 s;
  ein zweiter Import erkennt die vorhandenen Personen (keine Duplikate).
- **Vertreter n Abteilung (Firma)** und **Vertreter n PLZ Geschäft** werden gespeichert; der Import bricht nicht mehr ab
  (bis 26.11.2026: Abbruch beim ersten Vertreter 2, PLZ Geschäft nie gespeichert).
- **Berechtigung der Vertreter** („Vertreter n ist erziehungsberechtigt/informationsberechtigt“), Gross-/Kleinschreibung egal:
  „erziehungsberechtigt“, „EB“, „Erziehung“ → erziehungsberechtigt · „informationsberechtigt“, „IB“, „Information“ →
  informationsberechtigt · „keine Berechtigung“, „Keine“ → keine Berechtigung. Andere Werte („ja“) und leer: neue
  Vertreter:innen werden erziehungsberechtigt, bestehende bleiben unverändert. Bei schon verknüpften Vertreter:innen
  ändert sich der Wert nur mit **ÜBERSCHREIBEN** (ERGÄNZEN lässt ihn stehen). Das sind die Werte aus dem Export.
  Der `PATCH /api/v1/students/{id}/guardians/{relation_id}` nach dem Import ist damit nicht mehr nötig.
- **Vertreter-Geburtstag** wird umgewandelt wie bei den SuS: 01.04.1981, 1.4.1981, 01.04.81 → 1. April 1981.
- **Ja/Nein-Felder** (Fluor, Jod-Tabletten, Lebensmittel-Allergien/-Intoleranzen …): „ja“/„nein“/„1“/„0“ in beliebiger
  Schreibweise; leer bleibt „nicht erfasst“. „Zustimmung Abgabe Jod-Tabletten“ wird jetzt gespeichert.
  Anzeige-Eigenheit: „Jod-Tabletten: Nein“ erscheint erst mit „Leere Felder anzeigen“ (Fluor „Nein“ immer) – an Escola gemeldet.
- **Auto-Matching** erkennt jetzt auch „Eintrittsdatum Oberstufe“, „Jahrgangsstufe (SJ …)“, „nimmt folgende Medikamente
  ein“ sowie die Namen aus dem Support-Artikel („Muttersprache“ → Erstsprache, „Vertreter n Abteilung“ → „… (Firma)“).
  Eine Spalte „Schweinefleisch-Verzicht“ wird nicht mehr zugeordnet; als Wert in „Ernährungsform“ wird er erkannt.
- **Adresse neuer SuS:** andere Strasse als Vertreter 1 → „Eigene Adresse“; gleiche Strasse → mit Vertreter 1 verknüpft
  (zieht beim Umzug mit). Bis 26.11.2026 bekamen neue SuS immer die Adresse von Vertreter 1.
- **ÜBERSCHREIBEN** ändert nur die Spalten der Datei; nicht enthaltene Felder (Gesundheit, Adresse, Geschäft) bleiben.
- **Klassenbeginn = Importtag** (von Escola so gewollt) → danach `POST /api/v1/classes/{id}/class-start`; Escola bietet
  alternativ an, die Schullaufbahnen nach dem Import per SQL gesammelt anzupassen.
- **So gewollt** (Antwort Escola 27.11.2026): Wohnt die SuS bei Vertreter 1, zeigt Escola dessen ganzen Adressblock inkl.
  c/o → c/o in „Vertreter 1 c/o Adresszusatz“; der eigene c/o bleibt gespeichert und erscheint mit „Eigene Adresse“.
  Der alternative Name ist der Rufname in Escola, Zeugnisse nutzen den amtlichen Namen. „Jahrgangsstufe/Abteilung
  (SJ kommendes)“ wird nur gesetzt, wenn die SuS im kommenden SJ schon in einer Klasse ist.
- **Mengen** (Escola): keine feste Grenze (technisch etwa ab 10'000 Zellen Schluss); empfohlen SuS klassenweise, Personal in Batches bis 200. Datei-Upload gibt
  es nicht (nur Zwischenablage), ein neuer Import ist ohne Termin geplant. Sammeltransfer mit Datum: Klasse unter
  „Schüler:innen (Klassen)“ → SuS anhaken → „SuS in eine Klasse transferieren (aktuelles SJ)“ → „Klassenwechsel ab“.
- Escola prüft die **AHV-Prüfziffer**: ungültige Nummern werden nicht übernommen (Meldung mit Namen), die Person wird angelegt.
- Alle importierbaren Felder (150 + «nicht importieren») und exportierbaren Felder (227, nur aus einer Klasse mit SuS; Vorlage
  «ALLES_DEV_BP» mit 252 Spalten), live erhoben 28.11.2026: [`FELDER.md`](FELDER.md).

### Klassenlisten für EduKSX-Registry (#386)

Die Registry liest die 6. Klassen mehrerer Schulen, jede mit eigener Escola-Adresse. Status: Im Test (nur gegen ein nachgebautes Escola).

Einrichten: `ESCOLA_LISTEN_API_KEY` (eigener Schlüssel) und `ESCOLA_SCHULEN` (Kürzel und Adresse) setzen. Ohne Schlüssel sind die Aufrufe
ausgeschaltet. Im öffentlichen Service gibt es sie nicht.

```bash
# 1. Anmelden: Kürzel statt Adresse, danach bei Bedarf der zweite Faktor wie sonst
curl -X POST …/api/v1/auth/login -H "X-API-Key: $LISTE" -H "Content-Type: application/json" \
  -d '{"benutzername":"…","passwort":"…","schule":"musterhausen","zweck":"klassenliste"}'
# 2. Klassen der Stufe
curl "…/api/v1/import-lists/classes?stufe=6" -H "X-API-Key: $LISTE" -H "X-Escola-Session: $SESSION"
# {"klassen":[{"id":601,"name":"6a","schulhaus":"Dorf","lehrperson":"…","stufen":[6],"anzahl":21}],"klassen_mit_unklarer_stufe":0,"klassen_ohne_kinder":0}
# 3. Liste
curl -X POST …/api/v1/import-lists -H "X-API-Key: $LISTE" -H "X-Escola-Session: $SESSION" -H "Content-Type: application/json" \
  -d '{"klassen":[601],"stufe":6,"spalten":["S_Name","S_Vorname","Klasse","A_Name","A_Sorgeberechtigt","Stufe"]}'
# {"spalten":[…],"zeilen":[[…]],"weggelassen":["2 Personen ohne bestätigtes Sorgerecht"]}
```

- **Getrennt:** Der Schlüssel öffnet nur Anmeldung und Klassenlisten, der Hauptschlüssel keine Klassenlisten. Eine Sitzung mit Zweck
  `klassenliste` gilt nur hier und endet nach 15 Minuten; dabei meldet sich die API bei Escola ab. `ESCOLA_COOKIE` gilt hier nie.
- **Spalten:** feste Liste (`SPALTEN` in `escola_api/klassenliste.py`), alles andere wird abgelehnt. AHV-Nummer und Angaben zur Gesundheit kommen
  nur, wenn sie verlangt sind; `ESCOLA_SENSIBEL_ZEIGEN` und `ESCOLA_GESUNDHEIT` gelten für die übrigen Endpunkte unverändert.
- **Bezugspersonen:** höchstens zwei je Kind, nur mit «sorgeberechtigt» in Escola. Alle anderen werden nicht gelesen, nur gezählt.
- **`weggelassen`:** Spalten, die Escola nicht führt oder das Konto nicht sieht, und Anzahlen, nie Namen.
- **Stufe:** nur die 6. Klasse, aus dem Klassenformular, bei Mischklassen je Kind aus der Schullaufbahn. Kinder ohne erkennbare Stufe fehlen und werden gezählt.
- **Ganz oder gar nicht:** Nach 105 Sekunden bricht der Abruf mit `zeitlimit` ab. Höchstens zwei Abrufe laufen gleichzeitig.
- **Ansicht:** Escola zeigt die Felder nur im Bearbeitungsmodus. Er wird für den Abruf eingeschaltet und danach zurückgestellt; Daten ändern sich nicht.

Fehler tragen einen festen Code in `fehler`, nie Text aus Escola:

| Status | Code |
|---|---|
| 401 | `anmeldung_fehlgeschlagen`, `code_ungueltig`, `zweiter_faktor_fehlgeschlagen`, `sitzung_abgelaufen` |
| 403 | `nicht_erlaubt`, `zweck_nicht_erlaubt`, `rechte_fehlen` |
| 404 | `schule_unbekannt`, `klasse_unbekannt` |
| 409 | `2fa_einrichtung_noetig`, `passwort_aenderung_noetig` |
| 422 | `anfrage_ungueltig`, `spalte_nicht_erlaubt` |
| 429 | `ausgelastet`, `abruf_laeuft` |
| 502, 503, 504 | `escola_fehler`, `antwort_unerwartet`; `sitzung_abgelaufen`; `zeitlimit` |

| Noch zu klären | Status |
|---|---|
| Dauer mit rund 100 Kindern messen. Geschätzt sind etwa 17 Escola-Aufrufe je Kind, das kann über der Frist liegen; dann Klassen aufteilen oder auf den Excel-Export von Escola umstellen | Offen |
| Beschriftungen im Reiter «Gesundheit & Ernährung» an einem erfundenen Kind bestätigen; ohne Treffer steht die Spalte unter `weggelassen` | Offen |
| Eltern bei Escola-Adressen mit mehreren Schulhäusern: findet Escola sie nicht, stehen sie als «nicht lesbar» in `weggelassen` | Offen |
| Testschule mit erfundenen Kindern der 6. Klasse; Liste zweier Klassen mit dem Export aus Escola vergleichen | Offen |

### Neue Mitarbeitende

Escola legt eine Person immer mit einer **Rolle** an (Lehrperson, Schulverwaltung, Hausdienst …).
Rollen werden in Escola unter **Personen → Rollen-Konfiguration** verwaltet. Ihre technische Kennung ist
`lehrperson`, `schulleitung`, `admin` … bzw. `gruppe_<n>` für weitere und selbst angelegte Rollen.

Für Mitarbeitende, deren Rolle noch offen ist:
1. In der Rollen-Konfiguration eine Rolle „_neu“ (oder „_nicht zugeordnet“) anlegen.
2. Ihre Kennung über `GET /api/v1/persons/roles` nachschlagen, z. B. `{"rolle": "gruppe_14", "name": "_neu", "typ": "rolle"}`.
3. Anlegen mit `POST /api/v1/persons` und `"rolle": "gruppe_14"`.
4. Die endgültige Rolle danach in Escola im Reiter „Rollen“ der Person setzen (über die API nicht schreibbar).

`GET /api/v1/persons/roles` liefert zusätzlich die Ansichten der Personenverwaltung (`typ: "ansicht"`, z. B.
„alle aktiven Personen“, „Schüler:innen (ohne Klasse)“). Das sind Filter, keine Rollen – damit kann
gelesen, aber keine Person angelegt werden. Der frühere Name `/api/v1/persons/kategorien` bzw. das Feld
`kategorie` funktionieren weiterhin.

### Austritt erfassen

```bash
curl -X POST localhost:8080/api/v1/students/652/departure -H 'X-Escola-Session: …' -H 'X-API-Key: …' \
     -H 'Content-Type: application/json' \
     -d '{"datum": "2027-07-09", "wegzugsdatum": "2027-07-31", "wegzugsgemeinde": "Winterthur"}'
```
- Setzt das Austrittsdatum (und optional Wegzugsdatum/-gemeinde). Escola deaktiviert die Person danach
  selbst. Beim Speichern passiert das nicht sofort – im Test vom 14.11.2026 auch nicht bei Austritt am
  selben Tag. Mit `"sofort_deaktivieren": true` deaktiviert die API die Person zusätzlich sofort.
- Die Austritts- und Wegzugsfelder sind nur über diesen Endpunkt schreibbar, nicht über `PATCH /api/v1/students/{id}`.

### Arbeitsgruppen

- Einteilen und Entfernen ändern nur die angegebene Arbeitsgruppe; weitere Zuteilungen bleiben bestehen.
- Funktioniert auch für Schüler:innen ohne Klasse. `schuljahr: 1` für das kommende Schuljahr.

### Aktivieren / Deaktivieren

`POST /api/v1/persons/{id}/deactivate` bzw. `…/aktivieren` führt Escolas Aktion „Personen deaktivieren“ /
„Personen aktivieren“ aus, inklusive der Escola-Rückfrage („JA, durchführen“). Antwort z. B.
`{"id": 649, "aktiv": false, "meldung": "Eine Person wurde erfolgreich deaktiviert."}`.
Die API löst über diesen Escola-Aufruf ausschliesslich Aktivieren (2), Deaktivieren (1) und „SuS von der
Klasse entfernen“ (1008/1009) aus – „Personen definitiv löschen“ und alle anderen Sammelaktionen sind
nicht erreichbar.

Deaktivierte Personen listet `GET /api/v1/persons?rolle=allInactive` (die API blendet sie dafür kurz ein, wie
der Escola-Schalter „inaktive Personen anzeigen“). Deaktivierte Schüler:innen erscheinen nicht mehr in
ihrer Klassenliste, nach dem Aktivieren wieder.

### Rollen lesen und zuordnen

```bash
curl localhost:8080/api/v1/roles -H 'X-Escola-Session: …'
# [{"id": 13, "name": "Lehrpersonen (Hinterbirch)", "typ": "lehrperson", "schulhaus": "Hinterbirch",
#   "personengruppe": false, "neu": false, "zuordenbar": true}, …]

curl -X PATCH localhost:8080/api/v1/persons/649/roles -H 'X-Escola-Session: …' -H 'X-API-Key: …' \
     -H 'Content-Type: application/json' -d '{"hinzufuegen": [25, 41], "entfernen": [13]}'
```
- **Zuordenbar** sind nur:
  - Lehrpersonen (Hinterbirch 13, Mettmenriet 16) und Schulleitung (Hinterbirch 14, Mettmenriet 17)
  - alle eigenen Rollen, also die als Personengruppe angelegten (`personengruppe: true`, z. B. Schulverwaltung, Hausdienst, „_neu“)
- Alle anderen eingebauten Rollen (Administrator:innen, Superadministrator:innen, Ärzt:innen,
  Schüler:innen, Eltern/Bezugspersonen …) sind über die API **nur lesbar**. Schüler:innen und Eltern
  setzt Escola ohnehin selbst (über Klasse bzw. Bezugspersonen).
- Alles oder nichts: Ist eine Rolle nicht zuordenbar oder unbekannt, wird nichts geändert (`422`).
  `?probelauf=true` zeigt nur, was sich ändern würde. Die Antwort enthält die Rollen nach der Änderung.
- `neu: true` kennzeichnet Rollen, die nach dem 14.11.2026 angelegt wurden.
- Rollen **anlegen** unterstützt die API nicht. Eigene Rollen entstehen in Escola unter
  Personen → Personengruppen → „Neue Personengruppe erstellen“.

### Klassenlehrpersonen einer Klasse zuordnen

Escola: Einstellungen → Klassen → „Ändern“. Pro Klasse gibt es die Plätze A, B und C, jeweils fürs
aktuelle und fürs kommende Schuljahr.

```bash
curl localhost:8080/api/v1/classes/120/class-teachers -H 'X-Escola-Session: …'
# {"klasse_id": 120, "name": "TEST_A1a", "aktuell": [],
#  "kommend": [{"slot": "A", "id": 576, "name": "Obereck Ursina"}], "wird_archiviert": false}

curl -X PUT localhost:8080/api/v1/classes/120/class-teachers -H 'X-Escola-Session: …' -H 'X-API-Key: …' \
     -H 'Content-Type: application/json' -d '{"aktuell": [649, 135]}'
```
- Die Liste ist die Soll-Belegung von A, B, C in dieser Reihenfolge. `[]` = keine Klassenlehrperson,
  weggelassen = unverändert. `?probelauf=true` zeigt nur, was sich ändern würde.
- Wer Klassenlehrperson ist, bekommt von Escola **automatisch die KLR-Rechte** der Klasse (und damit SpM, Abs,
  Gesundheit). Fächer bekommt die Person dadurch nicht. Diese teilt man wie unten zu, z. B. mit `faecher_hinzu`.
- Escola speichert in diesem Formular **alle Klassen-Einstellungen auf einmal** (Name, Standort, Jahrgang,
  Bista …). Die API liest das Formular, ändert nur die Klassenlehrpersonen, schickt alles andere unverändert
  zurück und prüft danach, dass sich sonst nichts verändert hat (sonst `409`).
- Klassen, die beim Schuljahreswechsel archiviert werden, haben kein kommendes Schuljahr.
- Escola-Eigenheit: Im Formular sind bei jeder Auswahl „(keine)“ **und** die eingetragene Person als
  gewählt markiert. Massgebend ist die Person (so verhält sich auch der Browser).

### Mitarbeitende einstellen (WF-01)

```bash
curl -X POST 'localhost:8080/api/v1/employees?probelauf=true' -H 'X-Escola-Session: …' -H 'X-API-Key: …' \
     -H 'Content-Type: application/json' -d '{
  "nachname": "Muster", "vorname": "Max", "geschlecht": "m", "schulhaus": "Hinterbirch",
  "rolle": "gruppe_14", "rollen_ids": [13], "ahv": "756.1234.5678.97",
  "felder": {"geburtstag": "01.02.1990", "natel": "079 000 00 00", "eintritt": "01.08.2027"}}'
```
- **Zuerst prüfen, dann anlegen:** AHV-Format und Prüfziffer, AHV-Nummer und Schulmail noch nicht vergeben,
  Rollen zuordenbar. Ist etwas vergeben, kommt `409` mit den betroffenen Personen (ID, Name, aktiv) und es wird
  **nichts** angelegt – der Fall muss von Hand gelöst werden (z. B. ehemalige:r Mitarbeiter:in reaktivieren).
- Danach: anlegen → Rollen → Felder → AHV → Schulmail. Scheitert ein späterer Schritt, ist die Person schon
  angelegt; die Antwort zeigt pro Schritt `ok`/`fehler` und `vollstaendig: false`.
- **Schulmail** `vorname.nachname@sekbuelach.ch`: ä/ö/ü → ae/oe/ue, ß → ss, Akzente weg (é → e, ř → r),
  bei Doppelnamen nur der erste Teil (Anna-Lena Müller-Widli → `anna.mueller`). Namenszusätze gehören zum
  Namen (Laura von Arx → `laura.vonarx`). Gesetzt wird das Feld `email` im Reiter „Geschäft“ – bei Mitarbeitenden
  zugleich die Haupt-E-Mail in Escola (ein separates Feld „Haupt-E-Mail“ gibt es dort nicht).
- Das **Postfach** (M365) legt Escola nicht an – das übernimmt später IDA bzw. CONNECT.
- **AHV-Nummer:** wie im Escola-Formular geprüft (13 Ziffern, 756…, EAN-13-Prüfziffer), gespeichert als
  `756.xxxx.xxxx.xx`. Sie ist Schlüssel in anderen Anwendungen und darf nur einer Person gehören. Eine vorhandene
  andere Nummer wird nur mit `ueberschreiben: true` ersetzt. Über `PATCH /api/v1/persons/{id}` bleibt das Feld gesperrt.
- **Suche nach AHV/E-Mail:** Escola hat dafür keinen Aufruf. Die API liest dazu einmal alle aktiven und inaktiven
  Personen (Reiter Personalien + Geschäft) und hält das Ergebnis `ESCOLA_CACHE_SEKUNDEN` lang. Der erste Aufruf
  dauert entsprechend; nicht lesbare Personen stehen in `nicht_gelesen`.

### Austritt Mitarbeitende (WF-02/04)

1. `GET /api/v1/teachers/{id}/assignment` – wo ist die Person Klassenlehrperson, welche Fächer, welche Lektionen?
2. `POST /api/v1/persons/{id}/departure` `{"datum": "2027-07-31"}` – Escola deaktiviert die Person am Austrittsdatum selbst.
   `{"datum": ""}` nimmt den Austritt zurück.
3. Am Austrittstag (ausgelöst von IDA/CONNECT):
   - `POST /api/v1/teachers/{id}/replace` `{"neu_id": …}` – Nachfolge übernimmt Fächer, Klassenlehrperson-Plätze und Lektionen,
     die bisherige Lehrperson wird ausgetragen (oder einzeln über Fächer-Zuteilung und Klassenlehrpersonen).
   - `POST /api/v1/persons/{id}/roles/departed` – alle zuordenbaren Rollen werden durch **„Ausgetreten“** ersetzt (F-03).
     Fehlt die Rolle in Escola, kommt `409` – die Schule legt sie unter Personen → Personengruppen an.
     Eingerichtet 28.11.2026 (#71): Personengruppe «Ausgetreten» (ID 42), **nicht** nach Schulhaus aufgeteilt (die API
     sucht genau diesen Namen), keine Mitarbeitenden, im Messenger ausgeschlossen. Damit die Administrator:innen sie
     vergeben dürfen, braucht es **beides**: Personen → Zugriff → Schreibrechte (Rolle ergänzt) **und** Personen →
     Rollen-Konfiguration (Administrator:innen Hinterbirch/Mettmenriet dürfen Personen zu «Ausgetreten» hinzufügen).
     Fehlt Letzteres, zeigt Escola «Ausgetreten (keine Berechtigung)» und die API meldet die Rolle als nicht änderbar.
     Eingebaute, nicht zuordenbare Rollen (z. B. Admin) bleiben und stehen in `nicht_entfernt`.
   - Sofortiger Austritt: `POST /api/v1/persons/{id}/departure` mit `"rollen_ausgetreten": true, "sofort_deaktivieren": true`.

### Stundenplan schreiben

```bash
# Zelle lesen: Einträge, wählbare Fächer/Räume/Lehrpersonen (Tag A = Montag, Lektion = Escola-ID je Schulhaus)
curl localhost:8080/api/v1/classes/120/timetable/A/2 -H 'X-Escola-Session: …'

# Eintrag anlegen (auch zusätzlich in einer belegten Zelle)
curl -X POST localhost:8080/api/v1/classes/120/timetable/B/3 … -d '{"fach_id": 12, "raum_ids": [9]}'

# Räume/Lehrpersonen ändern, löschen
curl -X PATCH localhost:8080/api/v1/classes/120/timetable/B/3/36 … -d '{"raum_ids": [9, 10], "lehrperson_ids": [649]}'
curl -X DELETE localhost:8080/api/v1/classes/120/timetable/B/3/36 …

# Nachfolge
curl -X POST 'localhost:8080/api/v1/teachers/135/replace?probelauf=true' … -d '{"neu_id": 700}'
```
- **Wer unterrichtet, ergibt sich aus der Fächer-Zuteilung** (live geprüft 15.11.2026): Hat nur eine Lehrperson das Fach
  in der Klasse, trägt Escola sie automatisch ein (`schaltbar: false`). Haben mehrere das Fach, gibt es pro Eintrag
  Schalter (`schaltbar: true`), die `lehrperson_ids` setzt. Eine Lehrperson ohne das Fach in der Klasse → `400`
  (zuerst Fächer-Zuteilung).
- Fach muss der Klasse zugeteilt sein; Räume nur aus dem eigenen Schulhaus; höchstens 3 Räume.
- Gilt fürs aktuelle Schuljahr (Escola-Einträge haben kein Datum). Änderungen ab Stichtag löst IDA/CONNECT aus.
- „Ganzen Stundenplan löschen“ (Escola `application_class.php mode=1`) bietet die API bewusst **nicht** an.
- `lehrperson_ersetzen`: Nachfolge bekommt dieselben Fächer (+ FP/SpM, ausser bei Klassenlehrpersonen), denselben
  Klassenlehrperson-Platz (A/B/C), in Einträgen mit Schaltern wird sie eingeschaltet; danach wird die bisherige
  Lehrperson aus den Fächern genommen. Antwort mit Schritten und `vollstaendig`.

### Eltern / Bezugspersonen (WF-07/09/10)

```bash
curl localhost:8080/api/v1/students/650/guardians -H 'X-Escola-Session: …'
# [{"beziehung_id": 2, "person_id": 649, "name": "TEST TEST", "funktion": "Mutter", "sorgerecht": "sorgeberechtigt",
#   "abholberechtigt": true, "gleiche_adresse": true, "aktiv": true, "rollen": "Eltern/Bezugspersonen"}]

# Neue Mutter (Escola-Duplikatprüfung: gibt es die Person schon -> 409 mit Liste -> mit person_id verknüpfen)
curl -X POST localhost:8080/api/v1/students/650/guardians … -d '{"nachname": "Muster", "vorname": "Anna", "geschlecht": "w",
     "sorgerecht": "sorgeberechtigt", "felder": {"natel": "079 000 00 00", "email_privat": "anna@example.com"}}'
# Vater schon bekannt (Geschwister): verknüpfen
curl -X POST localhost:8080/api/v1/students/650/guardians … -d '{"person_id": 777, "sorgerecht": "informationsberechtigt"}'
```
- `sorgerecht`: `sorgeberechtigt` (Escola „erziehungsberechtigt“ = gesetzliche Vertretung), `informationsberechtigt`
  (= Informationspflicht), `keine`.
- `funktion`: Mutter, Vater, Vormund, Pflegemutter … oder ID; Standard nach Geschlecht (w = Mutter, sonst Vater).
- Bestehende Bezugspersonen werden **verknüpft, nicht neu angelegt** (F-06). Die Escola-Duplikatprüfung prüft Name/Vorname.
- Escola gibt verknüpften Personen automatisch die Rolle „Eltern/Bezugspersonen“ und nimmt sie beim Entfernen wieder weg.
- Austritt (F-07): `POST /api/v1/students/{id}/parents/deactivate` deaktiviert Bezugspersonen ohne weitere aktive Kinder
  und ohne andere Rolle (Lehrpersonen als Eltern bleiben aktiv). `?probelauf=true` zeigt nur den Plan.
- Umzug (F-08): `gleiche_adresse: true` heisst, das Kind hat die Adresse der Bezugsperson → Adresse dort mit
  `PATCH /api/v1/persons/{bezugsperson_id}` ändern, sonst bei der Schülerin / dem Schüler. Ab Datum: IDA/CONNECT löst aus.

### Fächer einer Lehrperson zuordnen

Escola: Klassenverwaltung → Lehrpersonen. Wer in einer Klasse ein Fach hat, ist im Stundenplan dieser
Klasse als Lehrperson wählbar (live geprüft).

| Spalte | Escola-Bedeutung | gilt pro | API |
|---|---|---|---|
| `klr` | Klassenlehrpersonen-Rechte für die Klasse (bis 3 pro Klasse) | Lehrperson + Klasse | lesen / setzen |
| `fp` | Förderplanung der SuS lesen und schreiben | Lehrperson + Klasse | lesen / setzen |
| `spm` | Sonderpädagogische Massnahmen | Lehrperson + Klasse | lesen / setzen (bei KLR automatisch) |
| `abs` | Klassenlehrpersonen-Rechte in den Absenzen | Lehrperson + Klasse | lesen / nur über KLR |
| `gesundheit` | Gesundheitsdaten der SuS | Fach-Zuteilung | nur lesen (bei KLR automatisch) |

Regeln (wie mit der Schule vereinbart):
- **KLR** setzt Escola SpM, Abs und Gesundheit automatisch mit (gesperrt). Nimmt man KLR weg, stellt
  Escola den vorherigen Zustand wieder her. In der Antwort steht das unter `automatisch`.
- **Abs** gibt es in Escola nur für die ganze Klasse, nicht pro Fach. Für Nicht-Klassenlehrpersonen setzt die
  API Abs darum nicht (`400`), damit sie nur die Absenzen der eigenen Fächer bzw. Lektionen sehen. Ein von Hand gesetztes Abs
  bei einer Fachlehrperson nimmt die API bei der nächsten Änderung zurück.
- **Gesundheit** bleibt automatisch bei den Klassenlehrpersonen; die API setzt sie nie.
- `art` in der Antwort: `Klassenlehrperson` (KLR), `SoPä` (SpM ohne KLR), sonst `Fachlehrperson`.
  `klassenlehrperson: true` heisst: Die Person ist auf Platz A/B/C eingetragen. Dann ist KLR gesperrt und lässt sich
  nur über `PUT /api/v1/classes/{id}/class-teachers` entfernen.
- Lehrpersonen-Kategorien (z. B. „Sportlehrer:Innen“) werden aktuell nicht unterstützt.

| Vorlage | Wirkung in der Klasse |
|---|---|
| `klassenlehrperson` | zusätzliche KLR-Rechte, ohne Klassenlehrperson-Platz (SpM, Abs, Gesundheit automatisch); Fächer optional über `faecher`. Für die echte Klassenlehrperson `PUT /api/v1/classes/{id}/class-teachers` verwenden |
| `fachlehrperson` | nur die Fächer aus `faecher`, alle Rechte aus |
| `sopae` | alle Fächer der Klasse, SpM und FP an, KLR und Abs aus |

```bash
# Fachlehrperson: Englisch und WAH in TEST_A1a (120)
curl -X PATCH localhost:8080/api/v1/teachers/649/subjects -H 'X-Escola-Session: …' -H 'X-API-Key: …' \
     -H 'Content-Type: application/json' -d '{"klasse_id": 120, "vorlage": "fachlehrperson", "faecher": [15, 25]}'

# SoPä: alle Fächer + SpM + FP (vorher ansehen mit ?probelauf=true)
curl -X PATCH 'localhost:8080/api/v1/teachers/649/subjects?probelauf=true' … -d '{"klasse_id": 120, "vorlage": "sopae"}'

# Einzeln: Fach weg, FP an
curl -X PATCH localhost:8080/api/v1/teachers/649/subjects … -d '{"klasse_id": 120, "faecher_weg": [25], "rechte": {"fp": true}}'
```

- `faecher` ist die Soll-Liste (ersetzt die Zuteilung in dieser Klasse), `faecher_hinzu`/`faecher_weg` ändern einzeln.
- **Arbeitsgruppen (Fachklassen, F-04):** statt `klasse_id` `arbeitsgruppe_id` angeben. Nur Fächer – Arbeitsgruppen haben
  keine KLR/FP/SpM; Abs setzt die API dort nicht. Escola führt für Arbeitsgruppen eigene Zuteilungsnummern.
- **Kommendes Schuljahr:** `"schuljahr": 1` (Fächer; Rechte erst nach dem Schuljahreswechsel setzen).
- Rechte gibt es nur, solange die Lehrperson mindestens ein Fach in der Klasse hat. Entfernt man alle
  Fächer, ist die Lehrperson nicht mehr in der Klasse.
- Die Antwort enthält den Plan (`faecher_hinzu`, `faecher_weg`, `rechte`) und den Zustand `nachher`;
  übernimmt Escola etwas nicht, kommt `409`.

### Zeugnisse (Zeugnis-/Formular-Archiv)

Escola archiviert jedes erzeugte Zeugnis bei der Person (Personenverwaltung → «Zeugnis-/Formular-Archiv», seit
Januar 2019). Die API liest diesen Bereich (`show_person_details.php`, `active_section=certificates`) und lädt das
PDF über `GET /api/0/de/MediaServer/Download/<id>/<Dateiname>`. Pro Zeugnis: `id`, `titel` (z. B. «Zeugnis
1. Semester»), `schuljahr` («2026/27»), `definitiv` (blauer Stern: die ausgedruckte, definitive Version),
`erstellt` (ISO), `erstellt_von`, `datei`. Es kann mehrere Versionen desselben Zeugnisses geben; für die Ablage in
CMI `nur_definitiv=true` verwenden. Zeugnisse erzeugen die Lehrpersonen; die API erzeugt keine.
Aufgezeichnet am 26.11.2026 an der Testschülerin SUS OHNE KLASSE (ID 651).

### Dokumente, Absenzen, App-Status, Arbeitsgruppen-Stundenplan (Erkundung 28.11.2026)

Erkundet im eingebauten Browser mit angemeldetem Konto, **nur lesend**, an den Testobjekten (SuS SuS 650,
H_A1a 92, Arbeitsgruppe TEST 3). Ins Repo kamen nur Aufrufe, Feldnamen und erfundene Testdaten.

- **Stand Escola:** In allen echten Klassen meldet Escola «Es sind noch keine Schülerinnen und Schüler erfasst».
  Nur H_A1a (92) hat Schüler:innen (Testpersonen 650, 651). Absenzen, Schülerdossier-Einträge und
  Lernzielkontrollen gibt es deshalb noch nirgends. Bei 25 geprüften Lehrpersonen ist die App nicht aktiviert.
- **Dokumente** (Reiter «Dokumente», Vue-Komponente `escola-docs-folder`): REST unter
  `/escola/api/docs/root/global/students/{id}` → `rootFolderId`; `…/folders/{ordner}` → Ordner, Unterordner,
  Dateien, `accessLevel`, Sichtbarkeit für Eltern/SuS; Hochladen `POST …/folders/{ordner}/files` (multipart,
  Feld `file`), Herunterladen `GET …/folder-files/{datei}`, Löschen `DELETE …/folder-files/{datei}`. Bei 650:
  Wurzel «Schüler:innen-Dokumente» (63) mit Vorlagenordner «10_Schülergrunddaten» (65), noch ohne Dateien.
  **Live geprüft 28.11.2026** mit einer Testdatei bei 650 in «10_Schülergrunddaten»: hochladen → lesen →
  herunterladen → löschen («File deleted.») → lesen, Endstand gleich Anfang. Datei-Felder: `folderFileId` (für
  Download/Löschen), `name` **ohne** Endung plus `extension`, `mimeType`, `size`, `createdByName`, `createdAt`,
  `isLocked`, `isSigned`. Der Download liefert die Datei mit `Content-Disposition: attachment; filename*=UTF-8''…`.
- **Absenzen** (Modul «A», Vue-Komponente `escola-absences-schoolclass`): REST unter `/escola/api/absences/`:
  `selects/schoolclasses/{id}/absence-semesters|students|types`, Einträge `schoolclasses/{id}/absences` bzw.
  `students/{id}/absences` mit `semester` (Ganzzahl) und `sorting` (`date-asc|date-desc|created-at-asc|created-at-desc`).
  Ein Semester (z. B. `20261` = 2026/27, 1. Semester) erscheint erst, wenn es darin einen Eintrag gibt.
  **Live geprüft 28.11.2026** mit einer Testperson in TEST_A1a (Klasse ohne Klassenlehrperson – in H_A1a hätte
  Escola zwingend die Klassenlehrerin per Mail benachrichtigt): Absenz in Escola erfasst, über beide Aufrufe gelesen,
  gelöscht (`DELETE /escola/api/absences/absences/{id}`), Testperson gelöscht. Die API gibt die Einträge flach aus
  (`datum` in Schweizer Zeit, `schueler`, `art`, `kategorie`, `dauer`, …), `?roh=true` liefert die Escola-Felder.
- **Schülerdossier/Verhalten** (Modul «S»): `inc/ajax/journal/show.php` (unsetSemester=1), dann
  `inc/ajax/journal/show_entries.php` (classId, workgroupId=0); ohne SuS in der Klasse lehnt Escola ab.
  **Noten/LZK** (Modul «N»): `inc/ajax/noten_show.php`. Beide noch ohne Daten → noch keine Endpunkte.
- **App-Status** (Reiter «Escola App» = Abschnitt `mobile`, «Aktivität» = `activity`), live geprüft 28.11.2026
  an TEST TEST (649, App eingeschaltet und Übersteuerung wieder aufgehoben): aus = «App nicht aktiviert.»; an =
  «App *manuell* aktiviert.» (ohne «manuell», wenn Escola automatisch freigibt) plus Zeile «<Name>: z.Z. auf keinem
  Gerät via App eingeloggt». Achtung: das Symbol der Gerätezeile ist rot, auch wenn die App aktiviert ist – die API
  liest deshalb den Text. Felder: `app_aktiviert`, `app_manuell`, `app_eingeloggt`, dazu `anzahl_logins`,
  `letzter_login`. Die Formulierung mit Geräten («auf N Gerät…») ist noch nicht gesehen.
  Escola bietet den Massenversand der Zugänge selbst an: Aktion «Willkommensnachricht (Mail/PDF) für Eltern
  dieser SuS» in der Personenliste (nicht ausgelöst).
- **Stundenplan Arbeitsgruppen:** `inc/ajax/timetable/application_workgroup.php` (mode=0, workgroupId) statt
  `application_class.php` – gleiches Raster (`content_<tag>_<lektion>`). Live geprüft 28.11.2026 mit einem
  Test-Eintrag (649, Deutsch, Mo 1. Lektion in AG TEST 3, danach Eintrag und Zuteilung entfernt). Die Zelle weicht
  ab: Tooltip mit Zusatzzeile «Arbeitsgruppe: <Name>» (→ `arbeitsgruppe`), Zeile darunter «<LP-Kürzel>, <Angabe>»
  (TEST TEST hat kein Kürzel: «, O. SUS»; die Angabe nach dem Komma geht unverändert nach `zusatz`). Schreiben in
  Arbeitsgruppen: Escola nutzt dieselben Aufrufe wie bei Klassen mit `classOrWorkgroupMode=workgroup`.
- **Rechte im kommenden Schuljahr (L6):** live geprüft 28.11.2026 an TEST_A1a mit TEST TEST (649): Fach Deutsch
  fürs kommende SJ zugeteilt (Zuteilung 711), die Spalten KLR/FP/SpM/Abs/Gesundheit sind da und nicht gesperrt,
  FP gesetzt und zurückgenommen, Zuteilung entfernt; Endstand gleich Anfang, aktuelles SJ unberührt. Escola schaltet
  im Schuljahr, auf das die Sitzung steht (Matrix mit `school_year=1`). Die API setzt seit 1.19 Rechte auch mit
  `"schuljahr": 1`.

### Lesen

`GET /api/v1/students/650` liefert
```json
{
  "id": 650,
  "reiter": ["aktionen", "name", "personalien", "privat", "..."],
  "abschnitte": {
    "personalien": {"titel": "Personalien", "felder": [
      {"name": "geburtstag", "label": "Geburtsdatum", "typ": "datum", "wert": "01.01.2013", "schreibbar": true},
      {"name": "nationality_id", "label": "Nationalität", "typ": "auswahl", "wert": "2", "text": "Schweiz", "schreibbar": true}
    ]}
  },
  "felder": {"geburtstag": "01.01.2013", "nationality_id": "Schweiz", "natel": "079 000 00 01", "...": "..."}
}
```
- `?optionen=true` liefert bei Auswahlfeldern alle möglichen Werte mit.
- `?abschnitte=name,personalien` begrenzt auf einzelne Reiter.
- `?format=csv` liefert eine Tabelle (Abschnitt, Feld, Label, Typ, Wert).
- Feldtypen: `text`, `zahl`, `mehrzeilig`, `auswahl`, `auswahlknopf`, `checkbox`, `datum`.
- Alle speicherbaren Felder (API, Import, Export im Vergleich): [`FELDER.md`](FELDER.md).

### Umfang: einfache Liste oder alles

`GET /api/v1/students` und `GET /api/v1/persons` kennen zwei Modi:

| `umfang` | Antwort |
|---|---|
| `liste` (Vorgabe) | eine Zeile je Person: ID, Name, Vorname, Klasse bzw. Schulhäuser |
| `alles` | je Person sämtliche Daten, gleich wie `GET /api/v1/persons/{id}/complete` |

- «Alles» umfasst alle Felder aller lesbaren Reiter (auch leere), `rollen`, `app`, `erreichbarkeit` (Abwesenheiten,
  Zeitpläne), `geraete` und `passkeys`. Bei Schüler:innen dazu `klasse`, `bezugspersonen`,
  `geschwister`, `schullaufbahn`, `arbeitsgruppen`, `absenzen` (alle Semester), `dokumente` und `zeugnisse` (nur das Verzeichnis, nicht die Dateien); bei anderen Personen `kinder`.
- **Rechte gelten weiter:** Ohne `ESCOLA_GESUNDHEIT`, `ESCOLA_SENSIBEL_ZEIGEN`, `ESCOLA_ZEUGNISSE` bzw. `ESCOLA_DOKUMENTE` (im
  öffentlichen Service die Rechte `schuetzenswert` und `dokumente`) fehlen diese Teile; `ausgeblendet` nennt sie.
- `nicht_gelesen` nennt Reiter, die Escola zeigt, die API aber nicht ausliest (z. B. Export, Spezial-Zugriff).
  `fehler` nennt Teile, die Escola nicht geliefert hat; der Rest kommt trotzdem.
- Geräte und Passkeys kommen ohne ihre Kennung in Escola; damit liessen sie sich nur abmelden oder löschen. Schreiben kann die API
  diese vier Reiter nicht.
- Jede Schüler:in braucht rund 35 Anfragen an Escola. Darum kommen je Aufruf höchstens 25 (`anzahl`, Vorgabe 10) ab Position
  `ab`; die Gesamtzahl steht in der Kopfzeile `X-Total-Count`.
- Der Einsatz von Lehrpersonen (Fächer, Stundenplan) gehört nicht dazu: `GET /api/v1/teachers/{id}/assignment`.
- Status: Im Test, nur gegen nachgebaute Antworten geprüft. Von den vier Reitern (#357) ist der Aufbau am 28.12.2026 im echten Escola
  angesehen; Geräte, Passkeys und Erreichbarkeit waren dort leer, ihre Felder stammen aus dem Programmcode der Escola-Seite.

### Schreiben

```bash
curl -X PATCH localhost:8080/api/v1/students/650 -H 'X-Escola-Session: …' -H 'X-API-Key: …' \
     -H 'Content-Type: application/json' \
     -d '{"felder": {"natel": "079 000 00 01", "geburtstag": "01.01.2013", "nationality_id": "Schweiz", "bista_plan_stat": "10"}}'
```
- Schlüssel sind die internen Feldnamen aus `GET …/{id}` (`name`).
- Datum: `TT.MM.JJJJ` oder `JJJJ-MM-TT`, leer = löschen.
- Auswahl / Auswahlknopf: Wert oder angezeigter Text (`"Schweiz"`, `"2"`).
- Checkbox: `true` / `false`.
- **Alles oder nichts:** Ist ein Feld unbekannt, gesperrt oder ungültig, wird nichts gespeichert (`422`
  mit Fehlerliste).
- `?probelauf=true` zeigt nur, was geändert würde.
- Die Antwort enthält pro Feld `alt`, `neu` und den nach dem Speichern neu gelesenen Wert `jetzt`.

**Sicherheit beim Schreiben**
- Schreiben ist standardmässig **aus** (`ESCOLA_SCHREIBEN=1` zum Aktivieren) und verlangt dann einen
  gesetzten `ESCOLA_API_KEY`.
- Über `PATCH` nie schreibbar: AHV-Nummer (nur über `PUT /api/v1/persons/{id}/ahv`), IBAN/BIC, Austritts- und Wegzugsdatum (nur über `…/austritt`), Reiter „Login“
  (Benutzername, Passwort, Login-Einstellungen). Rollen und Bezugspersonen laufen über eigene Endpunkte
  (`/api/v1/persons/{id}/roles`, `/api/v1/students/{id}/guardians`).
- AHV-Nummer, IBAN und BIC werden beim Lesen nur als `***` ausgegeben (`ESCOLA_SENSIBEL_ZEIGEN=1` für Klartext).
- Der Reiter „Gesundheit & Ernährung“ (Krankenkasse, Allergien, Medikamente …) ist nur mit
  `ESCOLA_GESUNDHEIT=1` erreichbar.

## Besonderheiten Escola

- **Lektionen:** Hinterbirch (IDs 2–12) und Mettmenriet (IDs 24–34) haben eigene Lektions-IDs und
  Nachmittagszeiten → immer `schulhaus` + `lektion_id` verwenden.
- **Räume / Ressourcen** kommen aus dem Escola-Modul **Ressourcen** (`admin.php?page_request=160`):
  162 Ressourcen in 8 Kategorien (Stand 14.11.2026: Hinterbirch 96, Mettmenriet 66). Die IDs sind dieselben
  wie die Raum-IDs im Stundenplan (z. B. 9 = A101). `/api/v1/rooms` liefert die Kategorien vom Typ „Räume“,
  `/api/v1/resources` alles inkl. Zeitprofil und „reservierbar“.
- **Zeiteinteilung:** Das Modul Ressourcen hat eigene Zeitprofile („HIBI – Lektionen“, „METTMI – Lektionen“)
  mit eigenen IDs. Für den Stundenplan gelten die Lektions-IDs aus `/api/v1/lessons`.
- **Fächer** zeigt Escola nur, wenn sie der Klasse zugeteilt sind.
- **Kürzel sind nicht eindeutig** (Raum A105, LP EgDo/PfTi) → immer IDs verwenden.
- **Session-Zustand:** Escola merkt sich in der Sitzung die „aktive Klasse“ und die „aktive Person“.
  Die API arbeitet pro Session strikt nacheinander. Wer mit derselben Escola-Sitzung gleichzeitig im
  Browser arbeitet, sieht dort u. U. andere Klassen/Personen.
- **Personenfelder** haben verschlüsselte, pro Sitzung neue Feldschlüssel. Die API liest vor jedem
  Speichern den Reiter neu und verwendet nach aussen nur die stabilen internen Feldnamen.
- **Kommendes Schuljahr ist Sitzungszustand:** Die Fächer-Matrix mit `school_year=1` stellt die ganze Escola-Sitzung aufs
  kommende Schuljahr um – auch die Stundenplan-Anzeige. Die API stellt danach immer auf das aktuelle Schuljahr zurück.
- **Fach zuteilen** wirkt auf die zuletzt mit „Fächer anzeigen“ geöffnete Lehrperson; die API öffnet sie vor jedem Zuteilen.
- **Personen-Sitzung:** Nach anderen Modulen meldet Escola bei Personen gelegentlich „Bitte laden Sie die Seite neu“.
  Die API öffnet dann die Personenverwaltung neu und wiederholt den Aufruf einmal.
- **Rollen-Schalter** zeigt Escola nur im Bearbeitungsmodus; die API schaltet ihn dafür kurz ein.
- Personenfelder sind nur im **Bearbeitungsmodus** sichtbar. Die API schaltet ihn bei Bedarf kurz ein und
  stellt den vorherigen Zustand wieder her.

## Installation & Start

Am einfachsten mit `start-escola.bat` (Windows) bzw. `start-escola.command` (macOS/Linux) im
Repo-Hauptordner, siehe Haupt-README. Von Hand:

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env    # Werte eintragen
set -a && source .env && set +a                         # Windows: Variablen manuell setzen
uvicorn escola_api.app:app --host 127.0.0.1 --port 8080 --no-access-log
```

Dann `http://127.0.0.1:8080/login` öffnen oder direkt `/docs` (interaktive Doku).

`start_lokal.py` (von den Startdateien aufgerufen) legt beim ersten Start `.env` mit API-Key an, lädt `.env`
selbst, zeigt den geladenen Key maskiert an und öffnet die Anmeldung. Zusätzliche Variablen:
`ESCOLA_PORT` (Standard 8080), `ESCOLA_LOG` (`INFO` oder `DEBUG`).

Die API verarbeitet Personendaten von Schüler:innen und Mitarbeitenden. Nur lokal bzw. im internen
Netz betreiben, `ESCOLA_API_KEY` setzen und für Produktivbetrieb hinter HTTPS stellen.

## Tests

```bash
pytest -q
```

Die Tests laufen ohne Netzwerk gegen echte, gekürzte Escola-Antworten (`tests/fixtures/`) und einen
nachgebauten Escola-Login. Sie prüfen u. a., dass beim Lesen nichts geschrieben wird, dass gesperrte
Felder abgewiesen werden und dass das Passwort nirgends gespeichert wird.

## Verwendete Escola-Aufrufe

Weitere beobachtete, aber (noch) nicht genutzte Aufrufe, Raster und HTML-Strukturen: [`ERKUNDUNG.md`](ERKUNDUNG.md).

| Zweck | Aufruf |
|---|---|
| Login | `GET escola/login`, `POST login.php` (multipart `username`, `password`, Header `Referer`) |
| 2FA | `GET escola/api/logged-in-person` (Methoden), `PATCH escola/api/login/two-factor/method`, `POST …/verification` `{code}`, `POST …/resend`, `POST …/request` + `GET …/state` (Escola-App); danach `redirectUrl` |
| Logout / Keep-alive | `GET admin.php?action=logout&newLogout=true` / `GET escola/api/session/keep-alive` |
| Zeugnis-Archiv | `POST inc/ajax/persons/show_reiter.php` (Person wählen), `POST …/show_person_details.php` `active_section=certificates`; PDF `GET api/0/de/MediaServer/Download/<id>/<Datei>` |
| Klassenliste | `GET admin.php?page_request=6` → `#unifiedClassOrWorkgroupChooser` |
| Stundenplan | `GET admin.php?page_request=6&klassen_id=<ID>`, `POST inc/ajax/timetable/application_class.php` `mode=0` |
| Zelle ansehen | `POST inc/ajax/timetable/ajax_functions_timetable.php` `type=1` / `type=3` |
| Personenliste | `POST inc/ajax/persons/show_persons_of_group.php` `personCategory=…&schoolclassId[=<Klasse>]&workgroupId&schoolUnitId=1\|2&schoolYear=0&searchMode=false` |
| Person / Reiter | `POST inc/ajax/persons/show_reiter.php` `active_person=<id>`, `POST …/show_person_details.php` `active_section=<reiter>` |
| Bearbeitungsmodus | `POST inc/ajax/persons/ajax_functions_persons.php` `type=1&edit_mode=0\|1` |
| Feld speichern | `POST …/ajax_functions_persons.php` `type=2` (Text/Auswahl/Knopf) bzw. `type=7` (Datum) |
| Person anlegen | `POST rpc/collections/CaptureNewPersonAdmin/checkForDuplicatePersonsRpc.php` + `…/captureNewPersonRpc.php` (JSON) |
| Klasse zuordnen | `POST inc/ajax/persons/personManagement.php` `mode=13` (Formular), dann `mode=14&klassen_id_transfer&transferDate&transferSchoolyear&activePersonId` (Stichtag nur ab heute) |
| Schullaufbahn | `POST rpc/collections/SchoolCareer/getSchoolCareer.php` `{parameters: {personId, modulesFilter: null}, rpcContext: {}}`; `getEntryEditFields.php` `{personId, module: "studentGroupsSchoolclass", editId, schoolyear, draft: []}`; `updateEntry.php` `{personId, module, editId, schoolyear, dateFrom, dateTo, values: [{type: "schoolclass", value}, {type: "levelYear", value}]}` (Antwort leer, neue `editId`) |
| Rollen lesen | `POST rpc/collections/RoleAssignmentConfigurationAdmin/getAllPlainRoles.php` (JSON) |
| Deaktivieren / Aktivieren | `POST inc/ajax/persons/personManagement.php` `mode=17&action=1\|2&element_string=:<id>:` (Rückfrage), dann `mode=36` |
| Aus Klasse entfernen | `mode=17&action=1008\|1009&element_string=:<id>:&schoolclassId&schoolYear` (Rückfrage), dann `mode=29&isInNextSchoolyear&schoolclassId&schoolYear` |
| Inaktive anzeigen | `POST inc/ajax/ajax_functions.php` `type=85` (Umschalter) |
| Ressourcen | `POST inc/ajax/raumverwaltung/rooms.php` (Kategorien `tr.head_2`, Ressourcen `li#item_<id>`) |
| Zeiteinteilung | `POST inc/ajax/raumverwaltung/stundeneinteilung.php` (`select#profileChooser`; Profil wechseln `mode=0&selectedProfile=<id>`) |
| Arbeitsgruppen | Liste `POST inc/ajax/workgroups/ajax_functions_workgroups.php` `type=7`; Zuteilung lesen `POST …/assignments.php` `mode=2` (in neuer Sitzung zuerst `POST …/application.php` `initial=1`, `GET assignments.php` und `mode=2&updateStudent=1`); einteilen `mode=3&workgroups[]&allDisplayedWorkgroups[]`; entfernen `…/ajax_functions_workgroups.php` `type=9` |
| Geschwister | Reiter `active_section=siblings` (HTML, nur bei Personen mit erfassten Geschwistern) |
| Erreichbarkeit, Geräte, Passkeys | `GET escola/api/telephony/entries`, `…/person/devices`, `…/web-authn/credentials`, je `?personId=<id>` (JSON) |
| Rollen einer Person | Reiter `active_section=rollen` im Bearbeitungsmodus (Häkchen `role_<id>`); ändern: `POST …/ajax_functions_persons.php` `type=24&role=<id>&new_value=1\|0` |
| Fächer-Matrix einer Klasse | `GET admin.php?page_request=6&klassen_id=<ID>`, dann `POST inc/ajax/lehrpersonen/lehrpersonen_faecher.php` `mode=0` |
| Fächer einer Lehrperson | `POST inc/ajax/lehrpersonen/zeige_faecher.php` `type=1&lehrperson&fach_id=0&class_id&workgroup_id=0&schoolYear=0` (Häkchen `fach_<id>`) |
| Fach zuteilen | `POST inc/ajax/lehrpersonen/ajax_functions_lehrpersonen.php` `type=1&fach_id&wert=1&class_id&workgroup_id=0&schoolYear=0` |
| Fach-Zuteilung löschen | `POST …/lehrpersonen_faecher.php` `mode=2&assignment=<assignId>` |
| Rechte (aktive Klasse) | `POST …/lehrpersonen_faecher.php` `lehrer_id&new_value=0\|1` mit `mode=3` KLR (`allowed=1`), `16` FP, `22` SpM, `23` Abs; Gesundheit `mode=20&assignId&newValue` (API: nur lesen) |
| Klassenlehrpersonen | erst `GET admin.php?page_request=6&sub_k=10` (Kontext Einstellungen → Klassen, sonst kein Formular und Speichern wird ignoriert), dann Formular `GET …&mode=903&id=<Klasse>`, speichern `POST …&mode=902&id=<Klasse>` mit **allen** Formularfeldern (`klassenlehrer_id`, `_2`, `_3`, `…_plan`) + `submit=Abschicken` |
| Stundenplan schreiben | `POST inc/ajax/timetable/ajax_functions_timetable.php` (Kontext `classOrWorkgroupId, schoolYear=0, semester=1, dayCode, lessonId, classOrWorkgroupMode=class`): `type=1&new_entry=1&id=new_<lektion>_<tag>&courseId` (leere Zelle), `type=1&addCourseField=1&entryType=0` (legt sofort leeren Eintrag an), `type=1&new_entry=1&id=<eintrag>&courseId` (Fach), `type=1&deleteEntry=<eintrag>`, `type=3` (Bearbeitung beenden); `type=18&timetableRowId&roomId&roomType=1..3` (Raum); `type=2&timetableRowId&teacherId` (Lehrperson umschalten) |
| Fächer-Zuteilung Arbeitsgruppe / kommendes SJ | aktivieren `admin.php?page_request=6&workgroup_id=<id>`; Matrix `lehrpersonen_faecher.php mode=0&school_year=0\|1`; `zeige_faecher.php`/`ajax_functions_lehrpersonen.php` mit `class_id=0&workgroup_id=<id>` bzw. `schoolYear=1` |
| Bezugspersonen | `POST rpc/collections/PersonReferenceAdministrationAdmin/<methode>.php` JSON `{parameters, rpcContext: {otherPersonId}}`: `getGuardianReferenceStructsRpc`, `getGuardianReferenceStructsAtGuardianSideRpc`, `getConfigRpc`, `getContextPersonRpc`, `createGuardianRelationshipRpc {guardRelStruct, sideOfRel: "Student"}`, `createNewPersonAndRelationshipRpc {newGuardAndRelStruct: {newPerson, guardianRelationship}}`, `editCustodianTypeRpc {relationshipId, newCustodianType, typeOfRelationship: "guardian_relationship", sideOfRel}`, `deleteGuardianRelationshipRpc {id, deleteOption: delete_only_relationship\|delete_relationship_deactivate_guardian}` |
| Personenverwaltung öffnen | `GET admin.php?page_request=154`, `POST inc/ajax/persons/personManagement.php?pageRequest=154`, `show_persons_of_group.php` |

## Versionen

| Version | Datum | Änderungen |
|---|---|---|
| 1.19.4 | 28.11.2026 | Endpunkte thematisch gruppiert (14 Themen mit Beschreibung, `escola_api/themen.py`) – für Swagger, `plugin.json` und die Doku auf GitHub Pages |
| 1.19.5 | 28.11.2026 | `GET /schueler/{id}/arbeitsgruppen` lieferte in einer frischen Sitzung 500: Escola beantwortet `assignments.php` erst, wenn die Seite «SuS-Zuordnungen» geöffnet wurde – wird jetzt vor dem Lesen und Einteilen geöffnet (#15) |
| 1.19.6 | 28.11.2026 | `POST /mitarbeitende` liest den Personen-Index (alle aktiven und inaktiven Personen, dauert Minuten) nur noch einmal statt zweimal (#15) |
| 1.19.7 | 28.11.2026 | `POST /schueler` mit `felder`: 500, obwohl die Person angelegt war (show_reiter.php antwortet direkt nach dem Anlegen mit 400) – Personenverwaltung wird neu geöffnet und wiederholt, Fehler beim Schreiben der Felder kommen im Ergebnis statt als 500; Arbeitsgruppen einer SuS: vorher auch die Seite «Arbeitsgruppen» öffnen (#15) |
| 1.19.8 | 28.11.2026 | Arbeitsgruppen einer SuS: wie die Oberfläche zuerst `assignments.php` `mode=2&updateStudent=1` (setzt die Auswahl in der Sitzung), nicht mehr die Seite «Arbeitsgruppen» öffnen – das leerte in 1.19.7 die Klassen- und SuS-Listen; Klassenliste fällt bei leerer Auswahl auf `sub_k=10` zurück (#15) |
| 1.19.9 | 28.11.2026 | Klassenliste immer aus dem Stundenplan (`sub_k=4`): Escola merkt sich den zuletzt geöffneten Unterbereich pro Benutzer, auch über Sitzungen hinweg; Arbeitsgruppen: zusätzlich den Seiteninhalt laden (`application.php` `initial=1`) wie die Oberfläche (#15) |
| 1.19.10 | 28.11.2026 | `GET /personen/{id}/rollen` meldete 404, wenn die Sitzung zuletzt eine SuS-Liste gelesen hatte – lädt dann einmal «alle aktiven Personen» und wiederholt; Testlauf WF-01 bis WF-10 dokumentiert (#15) |
| 1.19.11 | 07.12.2026 | CodeQL-Funde: Anmeldeseite leitet nur noch auf bekannte Seiten weiter (`/testseite`, `/docs`); `start_lokal.py` zeigt vom API-Key keine Zeichen mehr (#88–#92) |
| 1.19.3 | 28.11.2026 | Fehler #59: `POST /schueler` aktiviert vor dem Anlegen die Zielklasse (Escola nimmt sonst die Klasse der Sitzung) und prüft danach die Schullaufbahn (`klasse_geprueft`, bei Abweichung `warnung`) |
| 1.19.2 | 28.11.2026 | Absenzen live mit Test-Absenz geprüft (#9): flache Ausgabe mit Datum in Schweizer Zeit, `?roh=true` für die Escola-Felder |
| 1.19.1 | 28.11.2026 | Live geprüft mit Testdaten: App-Status liest den echten Zustand «App (manuell) aktiviert» und neu `app_manuell`, `app_eingeloggt` (#4); Zellen im Stundenplan von Arbeitsgruppen mit `arbeitsgruppe` und LP-Kürzel richtig getrennt (#13) |
| 1.19.0 | 28.11.2026 | Erkundung (nur lesen): Dokumente lesen/hochladen/löschen `/schueler/{id}/dokumente` (#3, Schalter `ESCOLA_DOKUMENTE`), Absenzen `/klassen/{id}/absenzen…` (#9), App-Status `/personen/{id}/app` und `/klassen/{id}/eltern?app=true` (#4), Stundenplan von Arbeitsgruppen (#13); Platzhalter `/dokumente/struktur` entfernt; Rechte auch fürs kommende Schuljahr (#11); Dokumente und Rechte kommendes SJ live in Escola geprüft |
| 1.18.0 | 27.11.2026 | Plugin-Beschreibung für Testplattform und Intranet: `GET /plugin.json`, Beschriftungen für alle Endpunkte, Anmeldung und Import-Vorprüfung als lesend gekennzeichnet (`x-eduksx`), Sitzung in `api.json` → `plugin` (#42, #44) |
| 1.17.0 | 26.11.2026 | Zeugnisse: `GET /schueler/{id}/zeugnisse`, `…/{zeugnis_id}/pdf`, `GET /klassen/{id}/zeugnisse`; Schalter `ESCOLA_ZEUGNISSE` (#39) |
| 1.16.0 | 24.11.2026 | Schullaufbahn und Klassenbeginn (L19): `GET /schueler/{id}/schullaufbahn`, `PUT /schueler/{id}/klasse/beginn`, `POST /klassen/{id}/klassenbeginn`; Erkenntnisse zum Escola-Personenimport (WF-11, #2) dokumentiert |
| 1.15.1 | 16.11.2026 | Testdaten pseudonymisiert (#17): erfundene Namen und Kürzel statt echter Lehrpersonen |
| 1.15.0 | 15.11.2026 | `POST /klassen/{id}/stundenplan/abgleich` (Issue #6), `GET /klassen/{id}/felder` (Issue #8) |
| 1.14.0 | 15.11.2026 | Schuljahr vorbereiten: `/klassenlisten`, `/klassen/{id}/eltern`, `/import/pruefen`; Workflows WF-11 bis WF-20 aufgenommen |
| 1.13.0 | 15.11.2026 | Startdateien (`start-escola.bat`/`.command`), Login an Escola angepasst (Referer, 2FA-Ablauf wie Escola-Loginseite) und live bestätigt, Login-Protokoll, Loginseite für Passwort-Manager, Testseite: „Daten lesen“ mit Tabelle/Filter/CSV und Abfragezähler (`GET /fortschritt`), Menügruppen ein-/ausklappbar, alles im selben Tab |
| 1.12.0 | 15.11.2026 | Testseite (lesen → schreiben → lesen → zurück → lesen), Repo EduKSX-Connectors |
| 2.0.0 | 17.12.2026 | **Bruch (Vertrag 2.0, #250):** alle 89 Endpunkte heissen englisch und liegen unter `/api/v1/…` (Zuordnung alt → neu: `docs/PFADE-ZUORDNUNG-2026-12.md`); alte Pfade liefern 404; Feldnamen unverändert; Endpunkt-IDs aus dem Pfad ändern sich mit |
| 2.0.1 | 22.12.2026 | Aufrufe an das Fremdsystem nur noch an öffentliche HTTPS-Ziele (`shared/ausgehend.py`, Ausnahmen mit `CONNECTORS_INTERNE_ZIELE`, #298); Einzel-Image neu aus dem Repository-Wurzelordner gebaut (mit `shared/`), Basis per Digest (#305); Testseite fragt den Fortschritt alle 2 Sekunden ab (Abruflimit) |
| 2.1.0 | 23.12.2026 | Je Person eine eigene Escola-Sitzung im öffentlichen Dienst; in einer Sitzung gelten nur deren Rechte. Stundenplan-Abgleich mit `loeschen` und leerer Liste → 400, unbekannte Klasse → 404 statt 500; unbekannte Person bei Schulmail, Austritt und AHV-Nummer → 404 statt 500 (#317) |
| 2.2.0 | 23.12.2026 | Neu: Escola-Adressliste (.xlsx, .csv) lesen (`POST /api/v1/employees/address-list`), wie im Intranet-Plugin «Escola»; die Datei wird nicht gespeichert (#330) |
| 2.2.1 | 24.12.2026 | Doku: CMI-Converter `werkzeuge/cmi2escola/` (Skript, Beschreibung, erfundene Testdaten) und Testprotokoll `felder/IMPORTTEST-2026-11-24.md` aus dem Claude-Projekt ESCOLA übernommen (#2); keine Änderung am Service |
| 2.2.2 | 24.12.2026 | Doku: Erkenntnisse zur Umwandlung der Stundenplan-PDFs des Stundenplaners in eine Tabelle (`STUNDENPLAN-PDF.md`, WF-16) aus dem Claude-Projekt ESCOLA übernommen; Werkzeug als Issue #336; keine Änderung am Service |
| 2.2.3 | 24.12.2026 | Doku: [`ERKUNDUNG.md`](ERKUNDUNG.md) – Erkenntnisse aus der Erkundung der Weboberfläche (14.–16.11.2026: Raster, Stundenplan-HTML, weitere Escola-Aufrufe, Dokumente, Kontakt Escola) aus dem Chat «Escola-API» übernommen, damit er archiviert werden kann; keine Änderung am Service |
| 2.3.0 | 26.12.2026 | Neu: Personenlisten mit `?umfang=liste` (Vorgabe) oder `alles` und `GET /api/v1/persons/{id}/complete` mit sämtlichen Daten einer Person; fehlende Rechte und nicht gelesene Reiter werden genannt. Nur gegen nachgebaute Antworten geprüft (#347) |
| 2.3.1 | 28.12.2026 | Verweigert Escola den Zugriff auf ein Dokument, antwortet die API mit 403 statt 404. 404 heisst nur noch «gibt es nicht»; wer löscht, hält eine vorhandene Datei damit nicht mehr für entfernt (#345). CMI-Converter an die Import-Korrekturen vom 27.11.2026 angepasst (#335) |
| 2.4.0 | 28.12.2026 | «Alles» (`?umfang=alles`, `GET /api/v1/persons/{id}/complete`) liest neu auch Geschwister, Erreichbarkeit, angemeldete Geräte und Passkeys: `geschwister`, `erreichbarkeit`, `geraete`, `passkeys` (#357) |
| 2.5.0 | 29.12.2026 | Neu: Klassenlisten mehrerer Schulen für EduKSX-Registry (`GET /api/v1/import-lists/classes`, `POST /api/v1/import-lists`), Anmeldung mit `schule` und `zweck`, eigener Schlüssel `ESCOLA_LISTEN_API_KEY`, Adressen in `ESCOLA_SCHULEN`. Nur gegen nachgebaute Antworten geprüft (#386) |
