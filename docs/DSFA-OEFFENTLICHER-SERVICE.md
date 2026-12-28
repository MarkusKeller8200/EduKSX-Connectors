# Entwurf: Datenschutz-Folgenabschätzung und Vorabkontrolle, öffentlicher Service (#301)

Stand: 24.12.2026 · Status: **In Arbeit** (Entwurf zur Prüfung durch Projektverantwortliche:r)

Der Entwurf folgt dem Aufbau des Formulars «Datenschutz-Folgenabschätzung (DSFA)» der Datenschutzbeauftragten des Kantons
Zürich. Er ist keine Rechtsauskunft. Verantwortlich ist das öffentliche Organ, das Personendaten über den Service bearbeitet,
also die Schule bzw. Schulgemeinde; sie prüft, ergänzt und reicht ein. Punkte mit Status Offen kann nur sie beantworten.

## Ergebnis des Entwurfs

| Punkt | Einschätzung | Status |
| --- | --- | --- |
| DSFA nötig? | Ja, für alle Systeme mit Personendaten: Sie ist vor jeder neuen Bearbeitung von Personendaten zu erstellen (Merkblatt DSFA) | Im Test |
| Vorabkontrolle nötig? | Voraussichtlich ja. Es liegen mehrere besondere Risikofaktoren vor (Abschnitt 4); dann ist das Vorhaben der Datenschutzbeauftragten vor dem Einsatz vorzulegen (§ 10 IDG, § 24 IDV) | Offen |
| SBB, Schulferien, GeoAdmin, Glossary | keine Personendaten aus Schulsystemen; dürfen vorher öffentlich sein (Entscheid E7). Rest: Suchbegriffe und Internetadresse | Im Test |
| Empfehlung | Datenschutzbeauftragte früh informieren, wie das Merkblatt es vorsieht (Entscheid 28.12.2026: Voranfrage jetzt); bis zum Ergebnis bleibt `DIENST_CONNECTORS` ohne Systeme mit Personendaten | In Arbeit |

## 1. Verantwortliches öffentliches Organ

| Angabe | Inhalt | Status |
| --- | --- | --- |
| Organ, Kontaktperson, Telefon, E-Mail | durch die Schule einzutragen, nicht in diesem öffentlichen Repository | Offen |
| Betreiberin des Service | die projektverantwortliche Person mit EduKSX, für mehrere Schulen (Entscheid 28.12.2026). Sie bearbeitet deren Daten im Auftrag (§ 6 IDG) und braucht mit jeder Schule einen Vertrag. Name und Ort für `DIENST_BETREIBER` trägt sie vor dem Einschalten ein | In Arbeit |

## 2. Beabsichtigte Bearbeitung

| Frage | Antwort | Status |
| --- | --- | --- |
| Datenkategorien | Personalien und Kontaktdaten von Schüler:innen, Eltern und Mitarbeitenden, Klassen und Gruppen, Dokumente, Arbeitszeiten, Geräte und Lizenzen. Je System: [DATENSCHUTZ.md](DATENSCHUTZ.md), Abschnitt 1 | Im Test |
| Besondere Personendaten | möglich: Gesundheit, Zeugnisse und Dossiers in Escola, CMI und SL-Planer, beliebige Inhalte in Dokumenten, Postfächern und Seiten (Entra, Confluence) | Im Test |
| Bearbeitungsvorgänge | Anfrage der Person ans Fremdsystem weiterreichen und die Antwort zurückgeben; je nach gewähltem Recht auch anlegen, ändern, löschen, hochladen und versenden | Im Test |
| Zweck | eine berechtigte Person arbeitet mit ihrem bestehenden Konto über eine einheitliche Oberfläche und Schnittstelle | Im Test |
| Aufgabe der Schule und Rechtsgrundlage je System | gesetzliche Aufgabe benennen (§ 8 IDG); für besondere Personendaten eine hinreichend bestimmte Grundlage in einem Gesetz | Offen |
| Umfang | nur freigegebene Schulen (`DIENST_FREIGABEN`); höchstens das, was das Konto im Fremdsystem darf. Zahl der Schulen und Personen festhalten | Offen |
| Aufbewahrung | keine Datenbank, keine Dateien. Sitzung im Arbeitsspeicher: 30 Minuten ohne Aktivität, höchstens 8 Stunden. Protokoll ohne Personenangaben, vorgesehen 30 Tage | Im Test |
| Empfänger und Orte | Server prod-01 von EduKSX (Entscheid 28.12.2026; Anbieter und Standort vor dem Einreichen eintragen); Fremdsystem nach Wahl der Person. Microsoft, Jamf und Atlassian sind Anbieter mit Sitz im Ausland | Im Test |

## 3. Risiken, Bewertung und Massnahmen

Schwere und Wahrscheinlichkeit sind ein Vorschlag (gering, mittel, hoch), bewertet mit den getroffenen Massnahmen.

| Nr. | Risiko für die betroffenen Personen | Schwere | Wahrscheinlichkeit | Getroffene Massnahmen | Status |
| --- | --- | --- | --- | --- | --- |
| R1 | Unbefugte übernehmen eine Sitzung und sehen Personendaten | hoch | gering | Token nur in der offenen Seite, auf dem Server nur als Hashwert, kurze Dauer, keine Cookies, nur HTTPS | Im Test |
| R2 | Zugangsdaten gelangen in falsche Hände | hoch | gering | keine Ablage, kein Protokoll, durchgereichte Passwörter nach der Anmeldung verworfen; bei Microsoft gibt die Person das Passwort nur dort ein | Im Test |
| R3 | Passwörter werden durchprobiert | hoch | gering | Bremse je Absender und Konto, zweiter Faktor des Fremdsystems bleibt wirksam | Im Test |
| R4 | Eine Person sieht oder ändert mehr als für ihre Aufgabe nötig | mittel | mittel | Rechte des Kontos im Fremdsystem gelten; Vorgabe nur Lesen; Dokumente und schützenswerte Angaben einzeln zuschaltbar | Im Test |
| R5 | Daten werden versehentlich geändert, gelöscht oder verschickt | mittel | mittel | Schreiben, Löschen und Versand als getrennte Rechte, Probelauf | Im Test |
| R6 | Heruntergeladene Listen und Dateien liegen ungeschützt auf Geräten | mittel | mittel | Download von Dokumenten nur mit eigenem Recht. Umgang mit Dateien regelt die Schule | Offen |
| R7 | Angriff auf den Server während offener Sitzungen | hoch | gering | eigener Container ohne Zugangsdaten des Connector-Servers, Dateisystem nur lesbar, Aufrufe nur an öffentliche Adressen freigegebener Schulen | Im Test |
| R8 | Zugriff aus dem Ausland auf Daten bei Microsoft, Jamf oder Atlassian | mittel | mittel | besteht schon ohne den Service, weil die Schule diese Systeme nutzt; Verträge der Schule prüfen | Offen |
| R9 | Zugriffe lassen sich nachträglich keiner Person zuordnen | mittel | mittel | das Protokoll des Service nennt bewusst keine Personen; massgebend ist das Protokoll des Fremdsystems. Klären, ob das genügt | Offen |

## 4. Besondere Risikofaktoren

| Faktor aus Formular bzw. Merkblatt | Trifft zu? | Begründung | Status |
| --- | --- | --- | --- |
| besondere Personendaten | ja | Gesundheit, Zeugnisse, Dossiers | Im Test |
| Bearbeitung in grossem Umfang, viele Betroffene | ja | ganze Schulen, alle Klassen | Im Test |
| Abrufverfahren, Online-Zugriff | zu prüfen | Zugriff auf mehrere Fachsysteme über das Internet, aber mit den bestehenden Konten der eigenen Schule | Offen |
| neue Technologien | zu prüfen | übliche Webtechnik; neu ist der gemeinsame Zugang | Offen |
| Zusammenarbeit mehrerer Amtsstellen | zu prüfen | jede Schule sieht nur ihre eigenen Systeme; hängt von der Zahl der Schulen und vom Betrieb ab | Offen |
| Zusammenführen aus verschiedenen Prozessen | nein | jede Sitzung gilt für genau ein System, kein Abgleich | Im Test |
| automatisierte Einzelentscheidungen, systematische Überwachung, Profiling, biometrische Verfahren, KI | nein | nicht vorhanden | Im Test |

## 5. Geplante Massnahmen vor dem Einsatz

| Massnahme | Zuständig | Status |
| --- | --- | --- |
| Test mit echten Konten, zuerst nur lesend (E17) | Projektverantwortliche:r | Offen |
| Server einrichten, Protokollfrist von 30 Tagen am Server prüfen (E11, #295) | Betrieb | Offen |
| Systeme einzeln freigeben statt `alle`; mit wenig heiklen beginnen | Projektverantwortliche:r | Offen |
| App-Registrierung für Microsoft nur mit den nötigen delegierten Berechtigungen (#326) | Projektverantwortliche:r | Offen |
| Texte «Datenschutz» und «Rechtliches» prüfen (E12) | Projektverantwortliche:r | Offen |
| Regeln der Schule für heruntergeladene Dateien | Schule | Offen |

## 6. Unterlagen für die Vorabkontrolle

| Unterlage (Merkblatt Vorabkontrolle, Ziffer 5) | Vorhanden | Status |
| --- | --- | --- |
| DSFA auf dem Formular der Datenschutzbeauftragten | dieser Entwurf, ins Formular zu übertragen | In Arbeit |
| Informationssicherheits- und Datenschutzkonzept (ISDS) | Grundlagen in [KONZEPT-OEFFENTLICHER-SERVICE.md](KONZEPT-OEFFENTLICHER-SERVICE.md) («Sicherheit») und [DATENSCHUTZ.md](DATENSCHUTZ.md); es fehlen Schutzstufe, Rollen im Betrieb und Notfallplanung | Offen |
| Analyse der Rechtsgrundlagen (§§ 8, 16 und 17 IDG, Bezug zum Ausland) | fehlt | Offen |
| bei Auslagerung: Vertrag mit dem Anbieter von prod-01 und Geheimhaltung (§ 6 IDG) | Ablageort festhalten | Offen |

## 7. Neues Recht

Das IDG ist totalrevidiert; die Schlussabstimmung war am 23.03.2026. Ein Fachbeitrag vom Mai 2026 nennt Mitte 2027 als
mögliches Inkrafttreten, ein amtliches Datum liess sich am 24.12.2026 nicht finden. Der Entwurf der neuen Verordnung sieht
für die Vorabkontrolle zwei Monate vor, ab vollständigen Unterlagen (§ 27 Entwurf IDV). Vor dem Einreichen prüfen, welches
Recht gilt. Status: Offen.

## Quellen

Abgerufen am 24.12.2026:

- [Merkblatt DSFA](https://docs.datenschutz.ch/u/d/publikationen/formulare-merkblaetter/merkblatt_dsfa.pdf), Version 2.1, Oktober 2025
- [Merkblatt Vorabkontrolle](https://docs.datenschutz.ch/u/d/publikationen/formulare-merkblaetter/merkblatt_vorabkontrolle.pdf), Version 3.1, Oktober 2025
- [Formular DSFA](https://stadt.winterthur.ch/gemeinde/behoerden-und-recht/datenschutz/merkblaetter/datenschutzfolgeabschaetzung-dsfa/downloads/formular-dsfa.docx/download), Fassung auf der Seite der Stadt Winterthur; die aktuelle Fassung bei der Datenschutzbeauftragten beziehen
- [Tätigkeitsbericht 2025 zur Totalrevision des IDG](https://www.datenschutz.ch/tb/2025/totalrevision-des-gesetzes-ueber-die-information-und-den-datenschutz)
- [Steiger Legal, 24.05.2026, zum Inkrafttreten](https://steigerlegal.ch/2026/05/24/zh-idg-open-access-kommentar/)
- [Entwurf der totalrevidierten IDV mit Erläuterungen](https://www.notes.zh.ch/sk/VNL/vnl.nsf/vw-alldocuments/C2B3B45D729EE75AC1258DE9003DE94A/$File/Verordnung%20%C3%BCber%20die%20Information%20und%20den%20Datenschutz%20(Totalrevision)_Entwurf%20mit%20Erl%C3%A4uterungen.pdf)
