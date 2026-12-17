# Plan: Vertrag der Connectors nach Plattform-Standard (Dezember 2026)

Stand 17.12.2026, Issue #242. Auftrag Markus: ein Plan, was korrigiert werden muss, damit der Vertrag zur Plattform
passt; hohe Priorität, weil die Module die Connectors bald brauchen. Dieses Dokument schlägt vor; die Entscheide trifft
Markus. Umgesetzt wird je Punkt mit eigenem Issue.

## 1. Ausgangslage

- Zehn APIs mit zusammen rund 370 Endpunkten: Escola 92, CMI 29, SL-Planer 18, Deepsign 58, ClickTime 52, ePost 43,
  Inventory360 41, LMVZ 21, Entra 7, Jamf 7. Sechs davon sind reine Durchreichen über `shared/fremd_api.py`.
- Gemeinsamer Vertrag heute (`docs/konventionen.md`): Beschreibung über `GET /plugin.json` (aus OpenAPI und
  `x-eduksx`), Schutz über `X-API-Key`, Schreiben und Löschen hinter Schaltern, `?probelauf=true`, deutsche Pfade,
  Fehler als `{"detail": …}` mit den Statuscodes aus den Konventionen.
- Abnehmer heute: Testplattform DEV (PHP-Client unter `testplattform-dev/app/Connectors`), das Intranet
  (Plugin-Format) und die Registry (eigener Code für Escola und Deepsign).
- Der Vertrag steht nicht im Architektur-Repo, und der Python-Stack hat keinen Eintrag im Ausnahmeregister.

## 2. Grundsatz des Vorschlags

Die Connectors sind keine öffentliche API eines Moduls, sondern eine **Anpassungsschicht im internen Netz**: Sie
übersetzen Fremdsysteme und werden nur von eigenen Modulen aufgerufen. Darum schlage ich vor, sie nicht auf alle Regeln
des API-Standards umzubauen, sondern drei Dinge zu tun:

1. **Als eigenen Vertrag in die Plattform aufnehmen** (`spec/v1/connector` im Architektur-Repo, Architektur #188),
   mit Schema für `/plugin.json` und für das Fehlerformat.
2. **Angleichen, was jeden Abnehmer betrifft** und wenig kostet: Fehlerformat, Nachverfolgung, Zustand,
   Schlüsselwechsel, Version des Vertrags.
3. **Bewusst abweichen, wo ein Umbau nur Aufwand brächte**, und das im Ausnahmeregister festhalten: Sprache und
   Aufbau der Pfade, Art der Anmeldung, Python.

So bleibt der Umbau klein, und ein Modul kann sich trotzdem auf ein festes Verhalten verlassen.

## 3. Abgleich mit dem API-Standard

| Regel | Standard | Connectors heute | Vorschlag | Aufwand |
|---|---|---|---|---|
| A6 Fehler | `application/problem+json` mit `code`, `request_id` | `{"detail": …}`, je API eigene Fehlerbehandlung | **Angleichen.** Ein gemeinsamer Fehlerbaustein in `shared/`; `detail` bleibt als Feld erhalten, damit bestehende Abnehmer weiterlaufen. Stabile `code`-Werte für die Fälle aus den Konventionen (Schalter aus, Schlüssel fehlt, Sitzung abgelaufen, Fremdsystem hat nicht übernommen, nicht eingerichtet). | mittel, einmal zentral |
| C7 Nachverfolgung | `request_id`, `traceparent` | fehlt | **Angleichen.** Kopfzeile übernehmen oder erzeugen, in Antwort und Protokoll führen, nicht an Fremdsysteme weitergeben. | klein |
| S5 Zustand | `/up`, `/health` | `/health` nur am Connector-Server | **Angleichen.** `/up` ergänzen; `/health` je API mit «eingerichtet ja/nein» ohne Zugangsdaten. | klein |
| C1 Anmeldung | `Authorization: Bearer`, Präfix, Ablauf, Wechsel | `X-API-Key`, ein Schlüssel je API, kein Wechsel | **Teilweise.** Zwei gültige Schlüssel gleichzeitig für den Wechsel (wie bei den Ereignissen in Core). Kopfzeile `X-API-Key` bleibt als Ausnahme, weil Intranet und Testplattform sie verwenden; `Authorization: Bearer` zusätzlich annehmen. | klein |
| C2 Rechte | Scopes je Ressource | ein Schlüssel öffnet alle Endpunkte einer API | **Entscheid.** Vorschlag: je Abnehmer ein eigener Schlüssel mit erlaubten Endpunkt-Gruppen (lesen, schreiben, besonders schützenswert). Das ist die wichtigste inhaltliche Lücke, sobald mehr als ein Modul zugreift. | mittel |
| C5 Abruflimit | 120 je Minute | keines (nur das Fremdsystem bremst) | **Angleichen**, einfach gehalten: Limit je Schlüssel am Connector-Server. | klein |
| A1 Pfade | `/api/v1/…`, englisch, Plural | deutsch, ohne Version, IDs des Fremdsystems | **Angleichen** (Entscheid Markus 17.12.2026, siehe Abschnitt 6; der erste Vorschlag war eine Ausnahme). Die Pfade werden in einem Schritt auf Englisch überführt, solange noch kein Abnehmer produktiv ist. Die IDs des Fremdsystems bleiben. Dazu die **Version des Vertrags** in `/plugin.json` führen; spätere Änderungen an Pfaden gelten als Bruch. | neu |
| A2 Feldnamen, Hülle | englisch, `{"data": …}` | Felder wie im Fremdsystem bzw. deutsch | **Ausnahme** für Durchreichen (die Antwort des Fremdsystems wird weitergegeben). Für die fachlichen Endpunkte (Escola, CMI, Deepsign) je Modul-Bedarf ein schmaler, stabiler Ausschnitt, siehe Abschnitt 4. | – |
| A5 Listen | Cursor | wie das Fremdsystem, teils `offset`/`limit`, teils CSV | **Ausnahme**, im Vertrag je Endpunkt beschrieben. | – |
| D1, D3 Versionierung, OpenAPI | `oasdiff`, Linter | OpenAPI je API vorhanden, `pruefen.py` prüft die Beschreibung | **Angleichen.** Vergleich der Beschreibung gegen den letzten Stand in der CI, damit ein entfernter Endpunkt auffällt. | klein |
| B3 Idempotenz | Schlüssel bei Wiederholung | Probelauf und Neulesen nach dem Schreiben | **Ausnahme**; Probelauf und Nachkontrolle sind hier der passendere Schutz. | – |
| ST Stack | PHP und Laravel | Python und FastAPI | **Ausnahme** mit Begründung (HTML-Auslesen, vorhandene Bibliotheken) und Ablaufdatum zur Überprüfung. | Eintrag |

## 4. Was die Module wirklich brauchen

Die Registry nutzt heute zwei Abläufe: Übertragung ins Escola-Dossier und digitale Unterschrift über Deepsign. Ein
Modul sollte dafür nicht 150 Endpunkte kennen müssen. Vorschlag:

- Je Ablauf ein **kleiner, stabiler Ausschnitt** des Vertrags («Profil»), zum Beispiel «Dokument ins Dossier legen»
  oder «PDF zur Unterschrift geben», mit festen Feldnamen und Fehlercodes. Das Profil steht in `spec/v1/connector`.
- Der **PHP-Client** aus `testplattform-dev/app/Connectors` wird als Paket herausgelöst (#243) und deckt Aufruf,
  Schlüssel, Probelauf, Fehler und Nachverfolgung ab. Die Registry ersetzt damit ihren eigenen Code.
- Alles Übrige bleibt über `/plugin.json` erreichbar (Testplattform, Intranet).

## 5. Reihenfolge

| Schritt | Inhalt | Wo | Hängt ab von |
|---|---|---|---|
| 1 | Entscheide zu Abschnitt 6 (erledigt 17.12.2026) | Markus | – |
| 2 | Schema für `/plugin.json` und Fehlerformat, Ausnahmen eintragen | Architektur #188 | 1 |
| 3 | Gemeinsamer Fehlerbaustein, `request_id`, `/up` und `/health` | Connectors, neues Issue | 2 |
| 4 | Zwei Schlüssel für den Wechsel, `Authorization: Bearer` zusätzlich, Abruflimit | Connectors, neues Issue | – |
| 5 | Schlüssel je Abnehmer mit erlaubten Gruppen (nach dem Echtbetrieb der Registry) | Connectors, neues Issue | 1 |
| 6 | Vergleich der Beschreibung in der CI, Version des Vertrags | Connectors, neues Issue | 2 |
| 6a | Pfade auf Englisch überführen (ein Bruch, mit Zuordnungstabelle) – **umgesetzt in #250, Status: Im Test** (Vertrag 2.0, `docs/PFADE-ZUORDNUNG-2026-12.md`) | Connectors, neues Issue | 2 |
| 7 | Profile für Escola-Dossier und Deepsign-Unterschrift | Architektur und Connectors | 2, 6a |
| 8 | PHP-Client als Paket | Connectors #243 | 3, 7 |
| 9 | Registry stellt auf den Client um | Registry, neues Issue | 8 |

Schritte 3, 4 und 6 sind abwärtskompatibel und können sofort nach den Entscheiden beginnen. Für den Echtbetrieb der
Registry im Januar genügen die Schritte 2 bis 4; die Umstellung der Registry auf den Client (9) kann danach folgen.

## 6. Entscheide von Markus (17.12.2026)

| Nr. | Frage | Entscheid | Folge |
|---|---|---|---|
| 1 | Eigener Vertrag mit benannten Ausnahmen statt Umbau auf alle Regeln des API-Standards? | Ja, eigener Vertrag. | `spec/v1/connector` entsteht im Architektur-Repo (#188), die Ausnahmen werden dort benannt. |
| 2 | Deutsche Pfade behalten oder neue fachliche Endpunkte englisch? | Alles kann auf Englisch überführt werden; vertretbar, weil die Connectors noch nicht produktiv genutzt werden. | Die Ausnahme zu A1 entfällt. Umstellung aller Pfade in einem Schritt vor dem ersten produktiven Abnehmer, mit Zuordnungstabelle alt zu neu. Annahme von Claude, von Markus noch zu bestätigen: Dabei kommt auch das Präfix `/api/v1/` nach A1 dazu, und die Feldnamen beim Durchreichen bleiben wie im Fremdsystem (Ausnahme A2). |
| 3 | Schlüssel je Abnehmer mit erlaubten Gruppen: wann? | Nach dem Echtbetrieb der Registry. | Bis dahin gilt ein Schlüssel je API mit zwei gültigen Werten für den Wechsel (Schritt in Abschnitt 5). |
| 4 | Welche Profile zuerst? | Escola-Dossier und Deepsign-Unterschrift. | Die Registry braucht im Januar keines von beiden zwingend (dort genügen CSV, und Papier gilt als Unterschrift). Die Profile sind deshalb nicht an den Januar gebunden. |
| 5 | Wo erscheint der PHP-Client? | Als eigenes Paket neben `eduksx/core`. | Core bleibt frei von Connector-Abhängigkeiten; das Paket entsteht erst, wenn der Vertrag steht. |

## 7. Nicht Teil dieses Plans

- Prüfung der Anbindungen gegen die echten Systeme (#245) und `docs/DATENSCHUTZ.md` (#244).
- Inhaltliche Änderungen an einzelnen APIs.
