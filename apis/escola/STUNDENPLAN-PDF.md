# Stundenplan-PDF → Tabelle (Erkenntnisse, WF-16)

Aus dem Chat im Claude-Projekt ESCOLA vom 16.11.2026 übernommen, damit der Chat archiviert werden kann. Dort wurden die
Klassen-Stundenpläne des Schuljahrs 2026/27 aus den PDF-Exporten des Stundenplaners einmalig von Hand (Python-Skripte) in
je eine Excel-Liste pro Schulhaus umgewandelt: eine Zeile pro Lektion. Seit dem 28.12.2026 macht das ein lokales Werkzeug
([`werkzeuge/stundenplan2escola/`](werkzeuge/stundenplan2escola/README.md), #336). Zusammenhang: WF-16 in
[`WORKFLOWS.md`](WORKFLOWS.md), Abgleich `POST /api/v1/classes/{id}/timetable/matching` in der [README](README.md).

Die PDFs und die erzeugten Listen enthalten Namen und Kürzel von Lehrpersonen: **nie ins Repo, in Issues oder
Bildschirmfotos.** Beispiele hier sind erfunden.

| Punkt | Status |
|---|---|
| Einmalige Umwandlung beider Schulhäuser (Chat 16.11.2026) | Erledigt |
| Werkzeug im Repo ([#336](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/336)): [`werkzeuge/stundenplan2escola/`](werkzeuge/stundenplan2escola/README.md), geprüft mit erfundenen PDFs | Im Test |
| Lauf mit den echten PDFs und Vergleich mit den Listen aus dem Chat | Offen |
| Zuständigkeit: lokales Werkzeug hier im Repo neben dem CMI-Converter (Entscheid 28.12.2026) | Erledigt |
| Abgleich der Fach-, Raum- und LP-Kürzel mit den Escola-IDs | Offen |

## Zielformat (Excel, ein Blatt «Stundenplan» und ein Blatt «Hinweise»)

| Spalte | Inhalt |
|---|---|
| Schulhaus | Mettmenriet bzw. Hinterbirch |
| Klasse | Escola-Name mit Präfix (`M_A1a`, `H_B3c`) |
| Klassenlehrperson | wie im PDF-Titel |
| Wochentag, Lektionsstart, Lektionsende | eine Zeile pro 45-Minuten-Lektion; Doppellektion = zwei Zeilen |
| Fach, Fach (Bezeichnung) | Kürzel wie im PDF, Bezeichnung aus der Legende |
| Lehrperson (Kürzel), Lehrperson | mehrere mit « / » getrennt; Name aus der Legende |
| Zimmer | Raumkürzel wie im PDF |
| Art | Pflichtunterricht oder Wahlfach |
| Semester | nur Mettmenriet (Vermerk S1/S2) |
| Hinweis | Auffälligkeiten je Zeile, gelb markiert |

Halbklassen und parallele Gruppen (z. B. Sport in zwei Gruppen, WAH) sind je eine eigene Zeile. Wahlfächer stehen in
jedem betroffenen Klassenplan und kommen deshalb mehrfach vor.

## Raster und Escola-Lektionen

Die Uhrzeiten in den PDFs stimmen mit dem Escola-Raster überein (README › «Besonderheiten Escola», `GET /api/v1/lessons`);
Lektionsstart → `lektion_id` je Schulhaus ist damit eindeutig.

| Schulhaus | Nachmittag laut PDF | Escola-Lektions-IDs |
|---|---|---|
| Mettmenriet | 13:00, 13:50, 14:40, 15:35, 16:25 | 24–34 |
| Hinterbirch | 13:10, 14:00, 15:00, 15:50, 16:40 | 2–12 |

## Mettmenriet (27 PDFs, ein PDF je Klasse)

- **Aufbau:** farbige Blöcke je Fach über eine oder mehrere Lektionen; im Block untereinander Fach (fett), Lehrperson(en),
  Zimmer (Muster `W-1.2`, `S-0.5`, `T-1`). Halbklassen nebeneinander im selben Block. Legenden «Fächer» und «Lehrer» unten,
  die Lehrer-Legende ist am Seitenende teils abgeschnitten.
- **Wahlfächer (3. Klassen):** graue, schmale Blöcke; Fach und Zimmer sind schon im PDF-Text abgekürzt (z. B. «Inf», «S-0.»).
  Ergänzbar nur, wenn dieselbe Lektion (Tag, Zeit, Lehrperson) in einem anderen Klassenplan vollständig steht; sonst Hinweis.
  Semester als kleiner Vermerk «S1»/«S2».
- **Nachträglich überdeckt:** Einzelne PDFs wurden in der Vorschau-App bearbeitet. Ein neuer Block liegt über dem alten,
  der alte Text bleibt im PDF. Sichtbar ist, was zuletzt gezeichnet wurde → Text und Blöcke nach Zeichenreihenfolge
  auswerten (im Werkzeug `pdfminer.six` ohne Layoutanalyse; PyMuPDF scheidet wegen der AGPL aus), nicht nach einfacher Textextraktion.
- **Als Bild eingefügt:** In zwei PDFs sind zehn Felder als Bild-Anmerkung überklebt; der Text darunter ist veraltet. Diese
  Felder lassen sich nur ablesen (oder per OCR) und müssen als Hinweis markiert werden. Erkennbar an Anmerkungen bzw.
  Bildern auf der Seite.
- **Kürzel ohne Legende:** Einige LP-Kürzel fehlen in jeder Legende. Im Chat wurde der Name aus der Klassenlehrperson
  abgeleitet und als Vermutung markiert. «SS» bei Musik ist vermutlich ein Raum (Singsaal), keine Lehrperson.
- **Klassenname:** In den PDFs der 3. Klassen fehlt das Präfix `M_` → einheitlich ergänzen. Bei Job-Sharing nennt der
  PDF-Titel teils nur eine Klassenlehrperson, der Dateiname zwei.
- Ergebnis im Chat: 1'317 Zeilen, davon 339 mit Hinweis.

## Hinterbirch (Sammel-PDF und Einzel-PDFs)

- **Versionen:** Das ZIP enthielt Einzel-PDFs (Stand 04.06.–04.07.26, eines davon mit vier Klassen) und ein Sammel-PDF
  aller 28 Klassen mit Stand 15.09.26. **Massgebend ist die neueste Version** (Vermerk «Version» oben rechts). Unterschiede
  gab es bei Zimmern, einem Platzhalter-Kürzel und mehreren Wahlfächern am Nachmittag → beim Werkzeug Versionen je Klasse
  vergleichen und melden.
- **Aufbau:** graue Blöcke; im Block je Zeile Fach (fett), Lehrperson (Kleinbuchstaben), Zimmer (`C208`, `P103`)
  nebeneinander. Mehrere Zeilen im Block = parallele Gruppen. Eine Zeile ohne fettes Fach gehört zum Eintrag darüber.
  Fach und Lehrperson können ohne Abstand aneinanderstossen → Wörter am Wechsel fett/normal trennen.
- **Wahlfächer:** Kürzel beginnt mit «x» (z. B. `xTTG`, `xWAH`). Teils ohne Nummer gekürzt (`xGmA` statt `xGmA 1`/`xGmA 2`) →
  Bezeichnung nur, wenn eindeutig, sonst Hinweis. Keine Semesterangaben.
- **Abgeschnittene Zimmer:** Bei Sport und TTG endet die Raumangabe im PDF nach dem Komma (`C001,`); weitere Räume fehlen.
- Teilweise steht bei einer parallelen Gruppe keine Lehrperson. Einzelne LP-Kürzel fehlen in jeder Legende.
- Ergebnis im Chat: 1'394 Zeilen, davon 250 mit Hinweis.

## Für das Werkzeug (#336)

- Blöcke = gefüllte Rechtecke im Raster (Spalten aus den Tages-Köpfen, Zeilen aus den Zeitfeldern links). Eine Lektion
  gehört zu einem Block, wenn er mindestens die halbe Zeilenhöhe überdeckt und an dieser Stelle zuoberst liegt.
- Text zeichenweise lesen und zu Wörtern zusammensetzen; die Textstücke des PDFs (Spans) sind nicht zuverlässig.
- Legenden aller Klassen zu einer gemeinsamen Liste zusammenführen (einzelne Legenden sind abgeschnitten).
- Vor der Übernahme nach Escola Fach-, Raum- und LP-Kürzel auf Escola-IDs abbilden (Kürzel sind in Escola nicht eindeutig,
  README › «Besonderheiten Escola»); die Escola-Fachkürzel weichen von den PDF-Kürzeln ab (z. B. Mathematik).
