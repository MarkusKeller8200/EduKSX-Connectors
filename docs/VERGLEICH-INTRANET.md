# Vergleich: Plugins im Intranet und Connectors (#330)

Stand: 23.12.2026. Verglichen sind die Plugins aus `sek-intranet` (`plugins/*/plugin.json` und `Plugin.php`) mit den
APIs in `apis/`. Vorgabe vom 23.12.2026: Mindestens alle Funktionen, die es im Intranet gibt, stehen auch im Connector
bereit. Am Intranet wurde nichts geändert.

**Ergebnis:** Alle Endpunkte und alle Aktionen der zehn Plugins sind vorhanden. Was in der Spalte «bleibt im Intranet»
steht, schreibt in die Datenbank des Intranets; der Connector speichert nichts und liefert dafür die fertig aufbereiteten
Daten. Geprüft ist alles gegen nachgebaute Fremdsysteme, noch nicht mit echten Konten (darum «Im Test»).

Die Pfade beginnen am Connector-Server und im öffentlichen Service mit dem Namen des Systems, z. B.
`/clicktime/api/v1/overview/balances`.

## Endpunkte je Plugin

| Plugin | Endpunkte im Plugin | im Connector | offizielle Aufrufe zusätzlich (`/api/v1/original/…`) | Status |
|---|---|---|---|---|
| ClickTime 0.16 | 52 | 52 | – (die 51 fachlichen Aufrufe der offiziellen Sammlung sind schon enthalten) | Im Test |
| Deepsign 0.8.2 | 54 | 54 | 53 | Im Test |
| EduksxGlossary 0.3 | 14 | 14 | 15 | Im Test |
| Entra 1.0 | 8 | 8 | 18'275 (Microsoft Graph v1.0) | Im Test |
| Epost 0.3 | 43 | 43 | 206 | Im Test |
| Escola 0.1 | 0 (Datei-Import) | Escola-API und Datei-Import | keine offizielle Beschreibung | Im Test |
| Ida 0.1 | 5 (geplant) | 5 | keine Beschreibung; IDA bietet die Schnittstelle noch nicht an | Offen |
| Inventory360 1.1 | 41 | 41 | 186 | Im Test |
| Jamf 1.0 | 7 | 7 | 1'421 | Im Test |
| Lmvz 0.2 | 22 | 22 | keine offizielle Beschreibung | Im Test |

## ClickTime

| Funktion im Plugin | im Connector | bleibt im Intranet | Status |
|---|---|---|---|
| Abteilungen anzeigen | `GET /api/v1/departments` | – | Im Test |
| Mitarbeitende anzeigen, Person nachschlagen | `GET /api/v1/overview/employees`, `…/{person}` | – | Im Test |
| Mitarbeitende abgleichen, Mapping | Mitarbeitende mit Nummer und E-Mail wie oben | Zuordnung zur Person im Intranet | Im Test |
| Mitarbeitende anlegen | `POST /api/v1/employees/single` (prüft zuerst Doppelte) | – | Im Test |
| Salden holen | `GET /api/v1/overview/balances` | – | Im Test |
| Monatsblatt mit Genehmigungen, Lücken und PDF | `GET /api/v1/overview/months/{month}`, `…/sheet` | – | Im Test |
| Sollzeit pro Tag | `GET /api/v1/overview/targets` | – | Im Test |
| Monat abschliessen | `GET /api/v1/overview/months/{month}/snapshot` | Stand aufbewahren, benachrichtigen | Im Test |
| Änderungen seit Abschluss | `POST /api/v1/overview/months/{month}/changes` | Hinweis an Verwaltung und Vorgesetzte | Im Test |
| Buchungsarten zuordnen | `GET /api/v1/overview/booking-types` | Zuordnung und Vorschlag zu den eigenen Arten | Im Test |
| Mit Zeiterfassung vergleichen, übernehmen | Buchungen des Monats wie oben | Vergleich und Einträge der eigenen Zeiterfassung | Im Test |
| Stempeln (Kommen, Gehen, Korrigieren) | `/api/v1/stamping/{employee_no}…` | – | Im Test |

## Deepsign

| Funktion im Plugin | im Connector | bleibt im Intranet | Status |
|---|---|---|---|
| Service-Benutzer erstellen | `GET /api/v1/service-user/link` | – | Im Test |
| Dokument zur Unterschrift senden (Reihenfolge, Felder, Nachricht, Beobachtende) | `POST /api/v1/documents` | – | Im Test |
| Signaturprozess auf der DeepSign-Seite | `POST /api/v1/documents/prepare` | – | Im Test |
| Dokumente anzeigen, Status | `GET /api/v1/documents`, `…/{document_id}` | – | Im Test |
| Dokumente ablegen | `GET /api/v1/documents/{document_id}/signed` | Ablage in «Dokumente & Links» | Im Test |
| Erinnern, zurückziehen, löschen | `…/remind`, `…/withdraw`, `DELETE …/{document_id}` | – | Im Test |
| Webhook empfangen und prüfen | `POST /api/v1/webhook`, `GET /api/v1/events` (nur Connector-Server) | Probe-Meldung an das Intranet | Im Test |
| Signaturstufen, Siegel, Identifikation | `GET /api/v1/overview/signature-options` | – | Im Test |

## EduKSX-Glossary

| Funktion im Plugin | im Connector | bleibt im Intranet | Status |
|---|---|---|---|
| Synchronisieren, Stand anzeigen | `GET /api/v1/changes`, `/exports`, `/releases/latest` | Begriffe speichern, Probelauf gegen den eigenen Bestand | Im Test |
| Vorschlag einreichen und verfolgen | `POST /api/v1/proposals`, `GET /api/v1/proposals/{id}` | Liste der eigenen Vorschläge | Im Test |

## Entra

| Funktion im Plugin | im Connector | bleibt im Intranet | Status |
|---|---|---|---|
| Personen übernehmen | `GET /api/v1/overview/persons` (alle Seiten, wahlweise eine Gruppe) | Vergleich mit dem Personenverzeichnis | Im Test |
| Person nachschlagen | `GET /api/v1/overview/persons/{person}` | – | Im Test |
| Person zu Gruppe hinzufügen | `POST /api/v1/overview/groups/{id}/members` | – | Im Test |
| Kachel «Microsoft 365» | `GET /api/v1/overview/tenant` | Anzeige | Im Test |

## ePost

| Funktion im Plugin | im Connector | bleibt im Intranet | Status |
|---|---|---|---|
| Mandanten anzeigen | `GET /api/v1/overview/tenants` | – | Im Test |
| Posteingang | `GET /api/v1/overview/inbox` | – | Im Test |
| Versandübersicht | `GET /api/v1/overview/deliveries` | – | Im Test |

## Escola

| Funktion im Plugin | im Connector | bleibt im Intranet | Status |
|---|---|---|---|
| Mitarbeitende aus der Adressliste (.xlsx, .csv) | `POST /api/v1/employees/address-list` oder direkt `GET /api/v1/persons` | Vergleich mit dem Personenverzeichnis | Im Test |

Der Connector nennt das Schulhaus nur, wenn der Aufruf die Namen mitgibt (`schulhaeuser=…`); im Plugin standen sie fest
im Code. `schools` ist darum eine Liste statt der Kennungen des Intranets («gesamt», «verwaltung»).

## IDA

| Funktion im Plugin | im Connector | bleibt im Intranet | Status |
|---|---|---|---|
| Verbindung prüfen | `GET /api/v1/reachable` | – | Im Test |
| Personen, Lizenzen, Geräte, Bestellungen (im Plugin nur geplant) | Pfade vorbereitet, antworten mit 501 | – | Offen |

## Inventory360

| Funktion im Plugin | im Connector | bleibt im Intranet | Status |
|---|---|---|---|
| Inventar durchsuchen, Gerät anzeigen | `GET /api/v1/hardware`, `…/{inventorynumber}` | – | Im Test |
| Hardware-Kategorien | `GET /api/v1/hardware-categories` | – | Im Test |

## Jamf

| Funktion im Plugin | im Connector | bleibt im Intranet | Status |
|---|---|---|---|
| Geräte einer Person | `GET /api/v1/overview/persons/{person}/devices` | – | Im Test |
| Geräteübersicht iPads | `GET /api/v1/overview/mobile-devices` | – | Im Test |
| Inventar eines iPads aktualisieren | `POST /api/v1/overview/mobile-devices/{serial}/refresh` | – | Im Test |
| iPad einer Person zuweisen | `PUT /api/v1/overview/mobile-devices/{serial}/user` | – | Im Test |
| Kachel «Geräte (Jamf)» | `GET /api/v1/overview/counts` | Anzeige | Im Test |

## LMVZ

| Funktion im Plugin | im Connector | bleibt im Intranet | Status |
|---|---|---|---|
| Artikel nachschlagen | `POST /api/v1/overview/articles` | – | Im Test |
| Lizenzübersicht und Kachel | `GET /api/v1/overview/schools/{org_id}/licenses` | Anzeige | Im Test |
| Passwort-Funktion | `GET /api/v1/digital/users/password` (gilt als schreibend, Zweck nicht dokumentiert) | – | Offen |

## Ereignisse und Demo-Modus

| Funktion im Plugin | im Connector | Status |
|---|---|---|
| Ereignisse `person.created`, `person.updated`, `person.deleted` (Entra, IDA, Jamf) | Das Intranet löst sie selbst aus und ruft danach die Endpunkte oben auf. Der Connector kennt keine Personen und keinen Zeitplan. | Offen |
| Demo-Modus mit erfundenen Daten | nicht übernommen; für Versuche gibt es den Probelauf und die Testplattform | Offen |
