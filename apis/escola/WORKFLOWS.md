# Escola-API – Workflows (Prüfliste und spätere Testläufe)

Stand API: 1.19.10 · Liste wird laufend ergänzt (zuletzt 28.11.2026: Erkundung L8, L11, L12, L17).

Jeder Workflow wird zuerst **theoretisch** gegen die vorhandene API geprüft (reichen die Endpunkte?).
Später dient er als **Testlauf** auf dem Testsystem (Testpersonen TEST TEST 649, SuS SuS 650, Testklasse TEST_A1a 120,
Test-Arbeitsgruppe TEST 3).

**Status:** ✅ mit der API vollständig möglich · ⚠️ teilweise / mit Einschränkung · ❌ fehlt noch
**Live:** 🧪 noch nicht live getestet · – kein Escola-Schreibteil · ◐ Escola-Aufrufe live geprüft, API-Ablauf noch nicht · ✔️ live getestet (Datum)

## Übersicht

| Nr | Workflow | Status | Live | Offen |
|---|---|---|---|---|
| WF-01 | Mitarbeiter:in einstellen und erfassen | ✅ | ✔️ 28.11.2026 | – (Postfach M365: IDA/CONNECT) |
| WF-02 | Mitarbeiter:in tritt auf ein Datum aus | ✅ | ✔️ 28.11.2026 | Stichtag: IDA/CONNECT (L5) |
| WF-03 | Neue Lehrperson ab Datum, mit Klasse oder Fachklasse | ✅ | ✔️ 28.11.2026 | – |
| WF-04 | Lehrperson verlässt die Schule | ✅ | ✔️ 28.11.2026 | Stichtag (L5) |
| WF-05 | Lehrperson übernimmt zusätzliche Klasse (KLP oder Fach) | ✅ | ✔️ 28.11.2026 | – |
| WF-06 | Lehrperson übernimmt eine neue Klasse (Wechsel) | ✅ | ✔️ 28.11.2026 | `ersetzen` nur aktuelles SJ; kommendes SJ separat |
| WF-07 | Schüler:in anmelden ab Datum, Klasse, Eltern als gesetzliche Vertretung | ✅ | ✔️ 28.11.2026 | – |
| WF-08 | Schüler:in wechselt die Klasse ab Datum | ✅ | ✔️ 28.11.2026 | – |
| WF-09 | Schüler:in verlässt die Schule zum Zeitpunkt X | ✅ | ✔️ 28.11.2026 | Zurücknehmen: Wegzug ausdrücklich leeren |
| WF-10 | Schüler:in zieht um | ✅ | ✔️ 28.11.2026 | Ausführung ab Datum: IDA/CONNECT (L5); gemeinsame Adresse mit Eltern |
| WF-11 | Massenimport Schüler:innen und Eltern (Einschulung) | ⚠️ | ◐ | Entscheid 30.11.2026: Importdatei pro Klasse, Import durch Claude, danach Klassenbeginn per API; Import in Escola per Zwischenablage, live getestet 24.11.2026, Escola-Korrekturen nachgeprüft 27.11.2026 ✔️; Klassenbeginn ✅ `POST /api/v1/classes/{id}/class-start` (L19); Upload über die API offen ([#2](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/2)) |
| WF-12 | Übertrittsformular ins Schülerdossier | ❌ | – | Dokumente ablegen ([#3](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/3)) |
| WF-13 | Klasseneinteilung durch die Schulleitung, Kontrolle | ✅ | 🧪 | Einteilung im Escola-Tool; Kontrolle `GET /api/v1/class-lists` |
| WF-14 | App-Zugang für Eltern, Nachfassen | ⚠️ | 🧪 | Eltern je Klasse ✅ `GET /api/v1/classes/{id}/parents`; App-Status ([#4](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/4)) |
| WF-15 | Zuteilungsbrief, Rekurs, Zuteilung definitiv | ⚠️ | 🧪 | Umteilung ✅ (WF-08); Brief ([#5](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/5)), Sichtbarkeit App ([#7](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/7)) |
| WF-16 | Stundenpläne aus dem Stundenplaner einspielen | ⚠️ | ◐ | Einzelschreiben ✅, Abgleich ✅ live über die API ✔️ 28.11.2026 ([#6](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/6)) |
| WF-17 | ICT: Klassenlisten, Zugänge, Geräte, Nutzungsvereinbarung | ⚠️ | 🧪 | Klassenlisten ✅; Vereinbarung + Rücklauf ([#5](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/5)), Ablage ([#3](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/3)) |
| WF-18 | Arzt- und Zahnarztkontrollen | ❌ | – | Gutscheine ([#5](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/5)), Erhaltsbestätigung ablegen ([#3](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/3)), Status/Liste ([#8](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/8)) |
| WF-19 | Prüfungen mit Note an Eltern | ❌ | – | ([#10](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/10)), hängt an [#3](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/3), [#9](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/9) |
| WF-20 | Überführung nach CMI | ⚠️ | 🧪 | Stammdaten ✅; Absenzen/Verhalten/Prüfungen ([#9](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/9)), Dokumente ([#3](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/3)) |

## Lücken

| Nr | Lücke | Status |
|---|---|---|
| L1 | Stundenplan schreiben | ✅ seit 1.12 (anlegen, ändern, löschen, Lehrperson ersetzen) |
| L2 | Fächer-Zuteilung fürs kommende Schuljahr | ✅ seit 1.12, Rechte seit 1.19 (siehe L6) |
| L3 | Fächer-Zuteilung für Arbeitsgruppen (Fachklassen) | ✅ seit 1.12 |
| L4 | Bezugspersonen | ✅ seit 1.12 (lesen, verknüpfen, anlegen, Sorgerecht, entfernen, Eltern deaktivieren) |
| L5 | Stichtag – Escola-Änderungen gelten sofort | offen, ausserhalb der API: IDA/CONNECT plant und löst am Datum aus |
| L6 | Rechte (KLR/FP/SpM/Abs) fürs kommende Schuljahr | ✅ seit 1.19; Escola-Verhalten live geprüft 28.11.2026 (TEST_A1a, 649: FP gesetzt/zurück), API-Ablauf noch nicht live ([#11](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/11)) |
| L7 | Neue Bezugsperson anlegen (`createNewPersonAndRelationshipRpc`) | ✅ live über die API geprüft 28.11.2026 (Testlauf unten); die Person lässt sich in Escola endgültig löschen ([#12](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/12)) |
| L8 | Stundenplan von Arbeitsgruppen | ✅ Lesen seit 1.19 `GET /api/v1/working-groups/{id}/timetable` (`application_workgroup.php`, live mit Test-Eintrag geprüft 28.11.2026); Schreiben offen ([#13](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/13)) |
| L9 | Lehrpersonen-Schalter im Stundenplan bei mehreren Lehrpersonen pro Fach | ✅ live über die API geschaltet 28.11.2026 (Testlauf unten) ([#14](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/14)) |
| L10 | Escola-Importformat und Upload | ⚠️ Format geklärt und nach Escolas Korrekturen live nachgeprüft 27.11.2026 (Excel-Zeilen per Zwischenablage, Feldliste, Werte für Berechtigung und Ja/Nein – README › Personenimport); Upload über die API offen, bei Escola ohne Termin geplant ([#2](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/2)) |
| L11 | Dokumente im Schülerdossier lesen und ablegen | ✅ seit 1.19; Escola-Aufrufe live geprüft 28.11.2026 (650: hochladen, lesen, herunterladen, löschen), API-Ablauf noch nicht live ([#3](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/3)) |
| L12 | Eltern-App: Aktivierungsstatus, Zugänge | ✅ seit 1.19 `GET /api/v1/persons/{id}/app`, `/api/v1/classes/{id}/parents?app=true` bzw. `?nur_ohne_app=true`; Zugänge versendet Escola selbst (Aktion «Willkommensnachricht … für Eltern dieser SuS»); an/aus live geprüft 28.11.2026 (649) ([#4](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/4)) |
| L13 | Mitteilungen über Escola senden, Rücklauf lesen | offen ([#5](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/5)) |
| L14 | Stundenplan-Abgleich mit dem Stundenplaner | ✅ `POST /api/v1/classes/{id}/timetable/matching` (neutrales Format; Umwandlung des Stundenplaner-Exports in IDA/CONNECT), live über die API geprüft 28.11.2026 (Testlauf unten) ([#6](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/6)) |
| L15 | Sichtbarkeit in der Eltern-App pro Phase | offen, mit Escola klären ([#7](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/7)) |
| L16 | Arzt-/Zahnarztkontrollen: Status, Liste der offenen | Lesen ✅ `GET /api/v1/classes/{id}/fields?nur_leer=true` (falls Escola-Feld); Entscheid Escola/CMI/eigene Anwendung offen ([#8](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/8)) |
| L17 | Absenzen, Verhalten, Prüfungsresultate lesen | ⚠️ Absenzen ✅ seit 1.19.2 (live mit Test-Absenz 28.11.2026); Verhalten/Noten: Aufrufe bekannt, noch keine Daten in Escola → Format offen ([#9](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/9)) |
| L18 | Prüfungen mit Note an Eltern | offen ([#10](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/10)) |
| L19 | Klassenbeginn in der Vergangenheit (Import/Transfer teilen ab heute ein) | ✅ seit 1.16 über die Schullaufbahn (`PUT /api/v1/students/{id}/class/start`, `POST /api/v1/classes/{id}/class-start`); Escola-Aufrufe live geprüft 24.11.2026 (SuS 650, 6 Durchläufe ok, Ø 0,76 s pro SuS), API-Ablauf noch nicht |

Testläufe der Schreib-Workflows WF-01 bis WF-10: [#15](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/15) – live über die API durchgeführt am 28.11.2026 (Abschnitt «Testläufe über die API»).

## Offene Fragen

Alle Fragen F-01 bis F-09 am 15.11.2026 beantwortet (siehe Entscheidungen).

## Entscheidungen (14./15.11.2026)

- **AHV-Nummer** muss geschrieben werden: in anderen Anwendungen teilweise Primärschlüssel, darf nur zu einer Person gehören → Format + Prüfziffer + Eindeutigkeit (aktive und inaktive Personen).
- **Schulmail** `vorname.nachname@sekbuelach.ch`: ä→ae, ö→oe, ü→ue, ß→ss, Akzente weg (é→e), bei Doppelnamen nur der erste Teil, Namenszusätze gehören zum Namen (von Arx → vonarx) – bestätigt (F-01).
- **Adresse schon vergeben:** melden, der/die Benutzer:in löst das Problem selbst.
- **Haupt-E-Mail = Geschäfts-E-Mail:** bei Mitarbeitenden dasselbe Escola-Feld `email` (Reiter „Geschäft“).
- **Postfach** in M365 legt später IDA oder CONNECT an, nicht die Escola-API.
- **F-02** Stundenplan schreiben → eingebaut (L1).
- **F-03** Austritt Lehrperson/Mitarbeitende: alle Rollen werden durch **„Ausgetreten“** ersetzt; die Schule legt die Rolle an, falls sie fehlt (API meldet `409`).
- **F-04** Fachklasse = Escola-**Arbeitsgruppe** (L3).
- **F-05** Informationspflicht = **informationsberechtigt**, gesetzliche Vertretung = **sorgeberechtigt** (Escola „erziehungsberechtigt“).
- **F-06** Existiert ein Elternteil schon (z. B. Geschwister), wird die bestehende Person verknüpft statt neu angelegt.
- **F-07** Tritt ein Kind aus und hat ein Elternteil keine weiteren Kinder an der Schule, wird es deaktiviert (nicht, wenn es eine andere Rolle hat, z. B. Lehrperson).
- **F-08** Umzug: neue Adresse ab Datum (IDA/CONNECT löst am Stichtag aus) oder sofort.
- **F-09** Neue Lehrperson im laufenden SJ: Sachbearbeiter:in entscheidet, ob Klasse/Fächer sofort oder am Stichtag; anlegen geht immer sofort.

## Erkenntnisse aus den Live-Prüfungen (15.11.2026)

- Fach zuteilen wirkt auf die zuletzt mit „Fächer anzeigen“ geöffnete Lehrperson → API öffnet sie jedes Mal vorher (Fehler in 1.10/1.11 behoben).
- Fächer-Matrix mit `school_year=1` stellt die **ganze Sitzung** aufs kommende SJ um (auch den Stundenplan) → API stellt immer zurück.
- Arbeitsgruppen haben eine eigene Matrix-Form und **eigene Zuteilungsnummern** → Löschen nur im Kontext der Arbeitsgruppe.
- Stundenplan: Lehrperson ergibt sich aus der Fächer-Zuteilung; Schalter nur bei mehreren Lehrpersonen mit demselben Fach.
- „Eintrag hinzufügen“ in belegter Zelle legt sofort einen leeren Eintrag an.
- Rollen-Schalter zeigt Escola nur im Bearbeitungsmodus (Fehler in der Rollen-Funktion behoben).
- Personen-Aufrufe melden nach anderen Modulen gelegentlich „Bitte laden Sie die Seite neu“ → API öffnet die Personenverwaltung neu und wiederholt.
- Bezugsperson verknüpfen gibt der Person automatisch die Rolle „Eltern/Bezugspersonen“; Entfernen nimmt sie wieder weg.
- Die Soll-Liste `faecher` wirkte bis 1.11 nur zusammen mit einer Vorlage (Fehler behoben).

---

### WF-01: Mitarbeiter:in einstellen und erfassen

- **Ziel:** Neue:r Mitarbeiter:in wird angelegt, bekommt die Tätigkeitsrolle in einem Schulhaus, alle persönlichen Daten
  (mindestens Name, Vorname, AHV-Nummer) und die Schulmail `vorname.nachname@sekbuelach.ch`.
- **Testdaten:** „Muster Max“ (neu), Hinterbirch, Rolle beim Anlegen `gruppe_14` („_neu“), Tätigkeitsrolle 13, AHV `756.1234.5678.97`.
- **Status:** ✅

**Variante A – ein Aufruf**

| Schritt | Aufruf | Erwartung / Prüfung |
|---|---|---|
| 1 | `POST /api/v1/auth/login` → `POST /api/v1/auth/2fa` | Session-Token |
| 2 | `GET /api/v1/roles` | ID der Tätigkeitsrolle, `zuordenbar: true` |
| 3 | `POST /api/v1/employees?probelauf=true` | Plan, Schulmail; `409` wenn AHV oder Mail vergeben |
| 4 | `POST /api/v1/employees` `{nachname, vorname, geschlecht, schulhaus, rolle, rollen_ids, ahv, felder}` | `201`, `vollstaendig: true` |
| 5 | `GET /api/v1/persons/{id}` + `GET /api/v1/persons/{id}/roles` | Felder, Rolle, `email`, AHV (`***`) |

**Variante B – Einzelschritte:** `GET /api/v1/help/school-mail` → `GET /api/v1/search/persons?ahv=…&email=…` → `POST /api/v1/persons` →
`PATCH /api/v1/persons/{id}/roles` → `PATCH /api/v1/persons/{id}` → `PUT /api/v1/persons/{id}/ahv` → `POST /api/v1/persons/{id}/school-mail`.

- **Prüfungen im Testlauf:** zweiter Durchlauf mit gleicher AHV → `409`, nichts angelegt · Umlaut/Doppelname → richtige Adresse · ungültige AHV → `400`.
- **Aufräumen:** `POST /api/v1/persons/{id}/deactivate`. AHV/Mail bleiben bei der inaktiven Person → für Wiederholungen andere Testdaten.

---

### WF-02: Mitarbeiter:in tritt auf ein bestimmtes Datum aus

- **Testdaten:** TEST TEST (649), vorher in TEST_A1a Klassenlehrperson A + Fach Deutsch.
- **Status:** ✅ (Stichtag-Ausführung durch IDA/CONNECT)

| Schritt | Wann | Aufruf | Erwartung |
|---|---|---|---|
| 1 | sofort | `GET /api/v1/teachers/{id}/assignment` | Klassenlehrperson-Plätze, Fächer, Lektionen |
| 2 | sofort | `POST /api/v1/persons/{id}/departure` `{"datum": "2027-07-31"}` | Austrittsdatum gesetzt |
| 3 | Stichtag | `POST /api/v1/teachers/{id}/replace` `{"neu_id": …}` (Lehrpersonen) | Nachfolge übernimmt Fächer/Plätze/Lektionen |
| 4 | Stichtag | `POST /api/v1/persons/{id}/roles/departed` | nur noch Rolle „Ausgetreten“ (+ nicht zuordenbare) |
| 5 | Stichtag | Escola deaktiviert die Person selbst | in `GET /api/v1/persons?rolle=allInactive` – bei Mitarbeitenden im Testlauf bestätigen |
| 6 | sofort (fristlos) | `POST /api/v1/persons/{id}/departure` `{"datum": …, "rollen_ausgetreten": true, "sofort_deaktivieren": true}` | sofort inaktiv |
| 7 | Korrektur | `POST /api/v1/persons/{id}/departure` `{"datum": ""}` | Austritt zurückgenommen |

- **Aufräumen:** Schritt 7, Rollen zurück (`PATCH /api/v1/persons/649/roles`), `POST /api/v1/persons/649/activate`, TEST_A1a zurücksetzen.
- **Voraussetzung:** Rolle „Ausgetreten“ in Escola angelegt.

---

### WF-03: Neue Lehrperson ab Datum, mit Klasse oder Fachklasse

- **Status:** ✅ (F-09: Sachbearbeiter:in entscheidet sofort/Stichtag)

| Schritt | Wann | Aufruf |
|---|---|---|
| 1 | sofort | WF-01 `POST /api/v1/employees` mit `rolle: lehrperson`, `rollen_ids: [13]` (Hibi) bzw. `[16]` (Mettmi), `felder.eintritt` |
| 2a | SJ-Wechsel | `PUT /api/v1/classes/{k}/class-teachers` `{"kommend": [<id>, …]}` |
| 2b | sofort/Stichtag | `PUT /api/v1/classes/{k}/class-teachers` `{"aktuell": [<id>, …]}` |
| 3a | Fächer aktuelles SJ | `PATCH /api/v1/teachers/{id}/subjects` `{"klasse_id": k, "vorlage": "fachlehrperson", "faecher": [...]}` |
| 3b | Fächer und Rechte kommendes SJ | dito mit `"schuljahr": 1` (Rechte seit 1.19, L6) |
| 3c | Fachklasse | `PATCH /api/v1/teachers/{id}/subjects` `{"arbeitsgruppe_id": ag, "faecher": [...]}` |
| 4 | Lektionen | `POST/PATCH /api/v1/classes/{k}/timetable/{day}/{lektion}` (Lehrperson ergibt sich aus der Fächer-Zuteilung) |
| 5 | Kontrolle | `GET /api/v1/teachers/{id}/assignment` |

---

### WF-04: Lehrperson verlässt die Schule

- **Ablauf wie WF-02**, Kern ist `POST /api/v1/teachers/{id}/replace` (Nachfolge) am Stichtag. Ohne Nachfolge:
  `PUT /api/v1/classes/{k}/class-teachers` (Platz leeren) und `PATCH /api/v1/teachers/{id}/subjects` `{"klasse_id": k, "faecher": []}` je Klasse.
- **Status:** ✅

---

### WF-05: Lehrperson übernimmt eine zusätzliche Klasse (Klassen- oder Fachlehrperson)

- **Status:** ✅

| Schritt | Aufruf | Erwartung |
|---|---|---|
| 1 | `GET /api/v1/classes/{k}/class-teachers` | bisherige Plätze A/B/C |
| 2a | als KLP: `PUT /api/v1/classes/{k}/class-teachers` `{"aktuell": [<bisherige…>, <id>]}` | KLR automatisch |
| 2b | als FP: `PATCH /api/v1/teachers/{id}/subjects` `{"klasse_id": k, "vorlage": "fachlehrperson", "faecher": [...]}` | Fächer, keine Rechte |
| 2c | Fachklasse: `{"arbeitsgruppe_id": ag, "faecher": [...]}` | |
| 3 | kommendes SJ: `{"kommend": …}` bzw. `"schuljahr": 1` | |
| 4 | Lektionen: `POST /api/v1/classes/{k}/timetable/{day}/{lektion}` | |

---

### WF-06: Lehrperson übernimmt eine neue Klasse (gibt die bisherige ab)

- **Status:** ✅ (Rechte fürs kommende SJ: L6)

| Schritt | Aufruf |
|---|---|
| 1 | `GET /api/v1/teachers/{id}/assignment` |
| 2 | Nachfolge in der alten Klasse: `POST /api/v1/teachers/{id}/replace` `{"neu_id": <nachfolge>, "klassen_ids": [<alt>]}` |
| 3 | Neue Klasse: `PUT /api/v1/classes/{neu}/class-teachers` + `PATCH /api/v1/teachers/{id}/subjects` + Stundenplan |
| 4 | Zum SJ-Wechsel: `{"kommend": …}` und `"schuljahr": 1` |

---

### WF-07: Schüler:in anmelden ab Datum X, Klasse zuteilen, Eltern als gesetzliche Vertretung

- **Status:** ✅ (L7: Anlegen neuer Bezugsperson im Testlauf prüfen)

| Schritt | Aufruf | Erwartung |
|---|---|---|
| 1 | `POST /api/v1/students` `{nachname, vorname, geschlecht, schulhaus, felder: {geburtstag, eintritt: X, …}}` | ID |
| 2a | `POST /api/v1/students/{id}/class` `{"klasse_id": k, "stichtag": X}` | Transfer ab X |
| 2b | Start kommendes SJ: `{"klasse_id": k, "schuljahr": 1}` | |
| 3 | `POST /api/v1/students/{id}/guardians` `{"nachname", "vorname", "geschlecht": "w", "sorgerecht": "sorgeberechtigt", "felder": {…}}` | Mutter; `409` mit Liste, wenn es sie schon gibt |
| 3b | bei `409` / Geschwister: `{"person_id": <id>, "sorgerecht": …}` | bestehende Person verknüpft (F-06) |
| 4 | Vater analog, z. B. `"sorgerecht": "informationsberechtigt"` | |
| 5 | `GET /api/v1/students/{id}/guardians` | Funktion, Sorgerecht |
| 6 | Arbeitsgruppen `POST /api/v1/students/{id}/working-groups` | |

- **Live geprüft 15.11.2026:** Verknüpfen (TEST TEST ↔ SuS SuS), Sorgerecht ändern, Verknüpfung entfernen – alle Escola-Aufrufe ✔️.

---

### WF-08: Schüler:in wechselt die Klasse ab Datum

- **Status:** ✅

| Schritt | Aufruf |
|---|---|
| 1 | `GET /api/v1/students/{id}/class/options` |
| 2 | `POST /api/v1/students/{id}/class` `{"klasse_id": neu, "stichtag": X}` bzw. `"schuljahr": 1` |
| 3 | Arbeitsgruppen anpassen |
| 4 | Kontrolle `GET /api/v1/students?klasse_id=neu` |

- **Testlauf:** SuS SuS (650) von H_A1a (92) nach TEST_A1a (120) und zurück.

---

### WF-09: Schüler:in verlässt die Schule zum Zeitpunkt X

- **Status:** ✅

| Schritt | Wann | Aufruf |
|---|---|---|
| 1 | sofort | `POST /api/v1/students/{id}/departure` `{"datum": X, "wegzugsdatum": …, "wegzugsgemeinde": …}` – Escola deaktiviert selbst |
| 2 | Stichtag | `POST /api/v1/students/{id}/parents/deactivate?probelauf=true`, dann ohne Probelauf (F-07) |
| 3 | optional | Arbeitsgruppen entfernen |
| 4 | Korrektur | `{"datum": ""}` |

---

### WF-10: Schüler:in zieht um

- **Status:** ✅ (ab Datum: IDA/CONNECT)

| Schritt | Aufruf |
|---|---|
| 1 | `GET /api/v1/students/{id}/guardians` – `gleiche_adresse` |
| 2a | eigene Adresse: `PATCH /api/v1/students/{id}` `{"felder": {"strasse", "private_town_id", "private_civil_commune_federal_statistical_office_code"}}` |
| 2b | Adresse der Bezugsperson: `PATCH /api/v1/persons/{bezugsperson_id}` (gleiche Felder) |
| 3 | Zuzug: `arrival_timestamp`, `arrival_municipality_name` |
| 4 | Wegzug aus der Gemeinde → WF-09 |

---

## Schuljahr vorbereiten und laufendes Schuljahr (WF-11 bis WF-20)

Erhoben am 15.11.2026 aus dem Gesamtablauf (siehe `docs/workflows-escola.md`). Teile ausserhalb von Escola
(Datenaufbereitung, Rekurs, Geräte, Inventar, CMI) übernehmen IDA/CONNECT.

### WF-11: Massenimport Schüler:innen und Eltern (Einschulung)

- **Ziel:** Gelieferte Daten strukturiert einlesen; unsere Anwendung sortiert, ergänzt, bildet Mailadressen/Zugangsdaten und erzeugt eine Escola-Importdatei mit allen verfügbaren Angaben. SuS noch ohne Klasse.
- **Status:** ⚠️

| Schritt | Wer | Aufruf |
|---|---|---|
| 1 | IDA/CONNECT | Datenlieferung einlesen, aufbereiten (Migration aus CMI: [`werkzeuge/cmi2escola/`](werkzeuge/cmi2escola/README.md), ein Blatt pro Klasse) |
| 2 | Wrapper | `POST /api/v1/import/validate` `{"personen": [{nachname, vorname, geschlecht, art, schulhaus}]}` → `neu` / `moegliche_duplikate` / `fehler`, legt nichts an |
| 3 | IDA/CONNECT | Importdatei erzeugen (Excel, Kopfzeile = Escola-Feldnamen; Berechtigung als „EB“/„IB“/„Keine“, Ja/Nein als „ja“/„nein“; Werte wie im Escola-Export) |
| 4 | Escola-Import | pro Klasse: „Schüler:innen (Klassen)“ → Klasse → Import → einfügen → Zuordnung prüfen → importieren; SuS ohne Klasse über „Zukünftige Schüler:innen“; Personal in Batches bis 200 |
| 5 | Wrapper | `POST /api/v1/classes/{id}/class-start?probelauf=true`, dann ohne Probelauf – Klassenbeginn 1.8. bzw. Eintritt (L19) |
| 6 | Wrapper | nur noch für Korrekturen: Berechtigung mit `PATCH /api/v1/students/{id}/guardians/{relation_id}` (der Import übernimmt sie seit 27.11.2026) |
| 7 | Wrapper | Kontrolle `GET /api/v1/class-lists`, `GET /api/v1/classes/{id}/parents`, `GET /api/v1/students?ohne_klasse=true` |

- **Live geprüft 24.11.2026** (Testklasse TEST_A1a, erfundene Testpersonen, danach gelöscht): Klassenimport mit
  SuS und 2 Vertretern ✔️ ohne „Vertreter 1 Abteilung (Firma)“, ❌ mit ihr (Escola-Fehler, gemeldet, behoben 27.11.2026); Klassenbeginn
  über die Schullaufbahn ✔️ (Escola-Dialog und dieselben RPC-Aufrufe wie die API: 0,65–0,92 s pro SuS, mit Eintrittsdatum
  geschätzt 1–1,5 s → Klasse à 22 SuS ca. 20–30 s, alle ca. 1050 SuS ca. 15–25 min). Details: README › Personenimport.
- **Nachprüfung 27.11.2026** (TEST_A1a, 4 erfundene SuS + 8 Vertreter:innen, ERGÄNZEN und ÜBERSCHREIBEN): Abteilung
  (Firma) und PLZ Geschäft, Berechtigung, Vertreter-Geburtstag, Ja/Nein-Felder inkl. Jod, Auto-Matching und eigene
  Adresse neuer SuS ✔️; 12 Personen in unter 8 s. Testpersonen (ID 723–734) danach gelöscht.

### WF-12: Übertrittsformular ins Schülerdossier

- **Ziel:** Lehrpersonen der 6. Klassen reichen das Formular in Escola oder in unserer Anwendung ein; Ablage im Dossier für SL, Zuteilende und später die LP (Ordner `10_Schülergrunddaten`, [`SCHUELERDOSSIER.md`](SCHUELERDOSSIER.md)).
- **Status:** ❌ – Dokumente ablegen (L11).

### WF-13: Klasseneinteilung durch die Schulleitung

- **Ziel:** Nach der Schulhauszuteilung teilt die SL mit dem Escola-Tool ein; danach Kontrolle und Weitergabe.
- **Status:** ✅ (Einteilung selbst im Escola-Tool)

| Schritt | Aufruf |
|---|---|
| 1 | Einteilung im Escola-Tool (SL) bzw. einzeln `POST /api/v1/students/{id}/class` `{"klasse_id": k, "schuljahr": 1}` |
| 2 | Kontrolle `GET /api/v1/class-lists?schuljahr=1` (CSV) und `GET /api/v1/students?ohne_klasse=true` (wer fehlt noch) |

### WF-14: App-Zugang für Eltern, Nachfassen

- **Ziel:** Spätestens nach der Einteilung erhalten die Eltern den App-Zugang (Escola-Funktion, unsere App oder Post Smart Send); nach einer Frist wird bei säumigen Eltern nachgefasst. Voraussetzung für den Zuteilungsbrief.
- **Status:** ⚠️

| Schritt | Aufruf |
|---|---|
| 1 | `GET /api/v1/classes/{id}/parents?schuljahr=1` – Bezugspersonen je Kind, Kinder ohne Eltern fallen auf |
| 2 | Zugänge versenden (L12 bzw. IDA/CONNECT, Smart Send) |
| 3 | Aktivierungsstatus lesen, Liste säumiger Eltern (L12) |

### WF-15: Zuteilungsbrief, Rekurs, Zuteilung definitiv

- **Ziel:** Brief per Escola, Eltern sehen nur Klasse und KLP; Rekurs über die App oder unsere Plattform; nach Rekursfrist und Umteilungen definitiv, danach sehen Eltern ggf. die Mitschüler:innen.
- **Status:** ⚠️ – Umteilung ✅ (`POST /api/v1/students/{id}/class`, WF-08); Brief versenden (L13); Sichtbarkeit (L15); Rekurs: IDA/CONNECT.

### WF-16: Stundenpläne aus dem Stundenplaner einspielen

- **Ziel:** Finaler Stundenplan als Export aus dem Stundenplaner nach Escola; ab dann sichtbar für Eltern.
- **Status:** ⚠️ – Einzelschreiben ✅; Abgleich ✅ `POST /api/v1/classes/{id}/timetable/matching` `{eintraege: [{tag, lektion_id, fach_id, raum_ids?, lehrperson_ids?}], loeschen}` – Standard Probelauf, Fehler (Fach nicht zugeteilt) → nichts geschrieben. Offen: Exportformat des Stundenplaners → IDA/CONNECT wandelt um; Live-Test mit TEST_A1a.

### WF-17: ICT – Klassenlisten, Zugänge, Geräte, Nutzungsvereinbarung

- **Ziel:** ICT lädt die Klassenlisten, erstellt fehlende Zugänge (Entra, Apple School Manager, weitere Umsysteme), meldet jedes Gerät einmal an, übergibt es mit Login-Blatt und Nutzungsvereinbarung; die Vereinbarung geht per Escola an die Eltern und muss unterschrieben zurück; Gerätedaten ins Inventar.
- **Status:** ⚠️

| Schritt | Wer | Aufruf |
|---|---|---|
| 1 | Wrapper | `GET /api/v1/class-lists?format=csv` |
| 2 | IDA/CONNECT | Zugänge Entra/ASM, Erstanmeldung Gerät, Inventar |
| 3 | Wrapper | Login-Blatt und unterschriebene Nutzungsvereinbarung ins Dossier, Ordner `93_Anmeldungen_Bestätigungen` (L11; temporär: Login-Blatt nach der ersten Anmeldung löschen, Vereinbarung bei Geräterückgabe/Austritt; Entscheid 24.12.2026, [`SCHUELERDOSSIER.md`](SCHUELERDOSSIER.md)) |
| 4 | Wrapper | Nutzungsvereinbarung senden, Rücklauf lesen (L13) |

### WF-18: Arzt- und Zahnarztkontrollen

- **Ziel:** Gutscheine einmal jährlich bzw. einmal im Sekundarschulzyklus per Escola; Rückmeldungen der Ärzt:innen über unsere Plattform entgegennehmen, Erhalt markieren; Liste der offenen für die Fachstelle. **Entscheid 24.12.2026:** Im Escola-Dossier liegt nur die Erhaltsbestätigung (temporär, `91_Medizinisches`); der medizinische Inhalt kommt in eine eigene schulärztliche Fallakte ausserhalb Escola (Musteraktenplan 4.3.1/4.3.2, 20 Jahre; Ort offen, #8) – [`SCHUELERDOSSIER.md`](SCHUELERDOSSIER.md).
- **Status:** ❌/⚠️ – Gutscheine senden (L13), Rückmeldung ablegen (L11); Liste der offenen ✅ über `GET /api/v1/classes/{id}/fields?namen=<feld>&nur_leer=true`, sobald das Feld in Escola existiert (L16).

### WF-19: Prüfungen mit Note an Eltern

- **Ziel:** Deckblätter mit Schüler- und Prüfungscode, gesammelt scannen, unser System trennt und ordnet zu, LP kontrolliert, dann Prüfung und Note zur Bestätigung in die App; Visum kann geprüft werden.
- **Status:** ❌ – L18, hängt an L11 und L17.

### WF-20: Überführung nach CMI

- **Ziel:** Zentrales Dossier und Archiv in CMI. Überführt werden Stammdaten/Klassenzuteilung (Mutationen), Absenzen/Verhalten/Prüfungsresultate (Einzeldatensätze oder mindestens PDF pro SJ), Dokumente des Dossiers (täglich, mindestens Semesterende, v. a. Zeugnisse; nur Ordner mit «CMI ja», nie `80_Prüfungen` und `90_Temporär`; Zeugniskopien als eigene Serie pro Schuljahr/Klasse), Schuljahresdossier (Absenzen, Zeugnisse, Klassenlisten als PDF). Ordner, Fristen und Rechte: [`SCHUELERDOSSIER.md`](SCHUELERDOSSIER.md).
- **Status:** ⚠️ – Stammdaten ✅ (`/api/v1/students`, `/api/v1/class-lists`, `/api/v1/students/{id}/guardians`); L17, L11; CMI-Seite: CMI-API (`apis/cmi`, #23) bzw. IDA/CONNECT.

---

## Vorlage für einen Workflow

### WF-xx: Name

- **Ziel:** …
- **Testdaten:** …
- **Status:** ✅ / ⚠️ / ❌

| Schritt | Aufruf | Erwartung / Prüfung |
|---|---|---|
| 1 | `GET …` | … |

- **Aufräumen nach dem Testlauf:** …
- **Lücken / offene Punkte:** …

## Testläufe über die API (28.11.2026)

Escola-API lokal auf dem Rechner des Projektverantwortlichen (L7/L9/L14: 1.19.3; #15: 1.19.4 bis 1.19.9, Korrekturen laufend nachgezogen), angemeldet mit 2FA, bedient über die Testplattform-
Sitzung im Browser. Nur Testobjekte; Endstand jeweils gleich Anfang.

| Nr | Ablauf | Ergebnis |
|---|---|---|
| L14 / #6 | TEST TEST (649) Deutsch + Mathematik in TEST_A1a zugeteilt (`PATCH /api/v1/teachers/649/subjects`) → Abgleich Soll Mo L1 D, Mo L2 M im Probelauf (Plan: 1 neu, 1 unverändert – Mo L1 D bestand schon) → ausgeführt → Zellen gelesen (Ist = Soll) → zweiter Probelauf: nichts zu tun → Aufräumen mit Soll nur D und `loeschen` (M gelöscht) → Fächer entfernt | ✔️ |
| L7 / #12 | `POST /api/v1/students/650/guardians` neu «TEST Bezugsperson» (Mutter, informationsberechtigt, nicht abholberechtigt) → gelesen → `PATCH …/guardians/50` sorgeberechtigt → `DELETE …/guardians/50` → 650 ohne Bezugsperson; Testperson danach in Escola gelöscht | ✔️ |
| L9 / #14 | zweite Test-Lehrperson «TEST Zweite» (`POST /api/v1/persons`, Rolle lehrperson) → beide Deutsch in TEST_A1a → Eintrag Mo L3 mit `lehrperson_ids [649]` → umgeschaltet auf `[738]` → auf `[649, 738]` → Eintrag gelöscht, Fächer entfernt, Testperson gelöscht | ✔️ |
| WF-01 / #15 | Probelauf «TEST Workflow» (Plan, Schulmail `workflow.test@…`; falsche AHV → 400) → `POST /api/v1/employees` (739: Rolle 13, Eintritt, AHV, Schulmail, `vollstaendig`) → gleiche AHV nochmals → 409. Vorprüfung liest alle aktiven und inaktiven Personen und dauert mehrere Minuten (1.19.6: nur noch einmal) | ✔️ |
| WF-02 / #15 | 649: Austritt 31.07.2027 gesetzt → `rollen/ausgetreten` → 409 «Rolle „Ausgetreten“ fehlt» (nichts geändert) → fristlos (`sofort_deaktivieren`) → inaktiv → aktivieren → Austritt leeren. | ✔️ |
| WF-02 / #71 | Rolle «Ausgetreten» (42) angelegt; 649: `rollen/ausgetreten` Probelauf → ausgeführt (nur noch 42) → zurück (13). `austritt` mit `rollen_ausgetreten: true` → Datum + Rolle 42 → Austritt leeren, Rolle 13 zurück | ✔️ |
| WF-03 / #15 | 739 als KLP TEST_A1a (aktuell + kommend), Deutsch SJ 0 und SJ 1 (`vorlage` fachlehrperson; als KLP mit KLR/SpM/Abs), Fachklasse AG 3, Lektion Di L3 → `einsatz` zeigt alles | ✔️ |
| WF-05 / #15 | 649 Fachlehrperson Mathematik in TEST_A1a (keine Rechte) | ✔️ |
| WF-06 / #15 | `ersetzen` 739 → 649 (`klassen_ids [120]`): Probelauf = Ausführung; Fach, KLP-Platz aktuell und Lektion übernommen. Kommendes SJ (KLP, Fächer) bleibt bei der bisherigen LP → separat (`kommend`, `schuljahr: 1`) | ✔️ |
| WF-04 / #15 | ohne Nachfolge: KLP-Plätze und Fächer (Klasse, kommendes SJ, Arbeitsgruppe) geleert → `einsatz` 739 leer; Ausgangslage TEST_A1a wiederhergestellt (kommende KLP 576) | ✔️ |
| WF-07 / #15 | «TEST Schuelerin» (740) ohne Klasse angelegt (500 trotz Anlegen → 1.19.7) → Transfer TEST_A1a heute und kommendes SJ (Schullaufbahn bestätigt) → neue Mutter (741) → gleiche Mutter nochmals → 409 mit 741 → 649 als Vater verknüpft → AG 3 ein/aus (1.19.8/1.19.9) → Vater-Verknüpfung entfernt | ✔️ |
| WF-08 / #15 | 650 H_A1a → TEST_A1a (Transfer heute), AG 3 dazu, Kontrolle `GET /api/v1/students?klasse_id=120` → AG weg, zurück nach H_A1a | ✔️ |
| WF-09 / #15 | 740: Austritt 09.07.2027 mit Wegzug → Probelauf «Eltern deaktivieren» (Mutter ja, 649 nein – auch Lehrperson) → Austritt zurück (`datum: ""` leert den Wegzug **nicht**, nur mit `wegzugsdatum: ""`, `wegzugsgemeinde: ""`) → Mutter deaktiviert und wieder aktiviert | ✔️ |
| WF-10 / #15 | 740: Strasse, Zuzugsdatum, Zuzugsgemeinde geschrieben und zurück. Bei `gleiche_adresse` schreibt Escola die Strasse der SuS in die gemeinsame Adresse mit der Mutter (Label «Daten von Mutter …») | ✔️ |

**Gefunden und behoben im Testlauf #15:** Arbeitsgruppen einer SuS in frischer Sitzung (1.19.5, 1.19.8, 1.19.9: `application.php initial=1` → `GET assignments.php` → `mode=2&updateStudent=1`), Klassenliste leer, weil Escola den Unterbereich pro Benutzer merkt (1.19.9: immer `sub_k=4`), `POST /api/v1/students` mit Feldern 500 (1.19.7), WF-01 las den Personen-Index doppelt (1.19.6), `/api/v1/persons/{id}/roles` 404 nach SuS-Listen (1.19.10).
