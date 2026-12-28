# Stundenplan-PDF → Tabelle (WF-16)

Wandelt die Klassen-Stundenpläne aus dem Stundenplaner (PDF-Export je Schulhaus) in eine Excel-Tabelle um, eine Zeile pro Lektion.
Mit den Escola-IDs entsteht zusätzlich die Vorlage für den Abgleich `POST /api/v1/classes/{id}/timetable/matching`. Aufbau der PDFs
und Regeln: [`../../STUNDENPLAN-PDF.md`](../../STUNDENPLAN-PDF.md).

Das Werkzeug läuft lokal, nicht im Connector-Service, und sendet nichts. PDFs und Ausgaben enthalten Namen von Lehrpersonen: **nie ins
Repo, in Issues oder Bildschirmfotos.** Die `.gitignore` in diesem Ordner hält sie zurück, am besten liegen sie trotzdem ausserhalb.

## Verwendung

```bash
pip install -r requirements.txt
python3 stundenplan2escola.py PDF-Ordner --ausgabe Stundenplan.xlsx
```

| Option | Wirkung |
|---|---|
| `--ausgabe Datei.xlsx` | Name der Excel-Datei (Vorgabe `Stundenplan.xlsx`) |
| `--lektionen lektionen.json` | gespeicherte Antwort von `GET /api/v1/lessons`; füllt die Spalte «Lektions-ID» |
| `--zuordnung zuordnung.json` | Kürzel → Escola-IDs; schreibt `…_Abgleich.json` (braucht `--lektionen`) |

## Ablauf

1. Ohne `--zuordnung` aufrufen. Es entstehen die Tabelle (Blätter «Stundenplan» und «Hinweise») und `…_Zuordnung_leer.json`.
2. Gelb markierte Zeilen prüfen: Dort fehlt etwas, ist abgeschnitten oder nur vermutet. Als Bild eingefügte Felder im PDF ablesen.
3. In `…_Zuordnung_leer.json` zu jedem Kürzel die Escola-ID eintragen und unter eigenem Namen speichern. Kürzel sind in Escola nicht
   eindeutig, darum gibt es keine automatische Zuordnung.
4. Mit `--lektionen` und `--zuordnung` nochmals aufrufen. `…_Abgleich.json` enthält je Klasse den `body` für den Abgleich und unter
   `nicht_uebernommen`, was von Hand zu klären ist.
5. Den `body` zuerst als Probelauf an die Klasse TEST_A1a senden.

`…_Abgleich.json` liest die Pläne immer neu aus den PDFs. Änderungen in der Excel-Datei fliessen nicht ein. `loeschen` bleibt immer
`false`. Fehlt im PDF das Zimmer oder die Lehrperson, fehlt das Feld im Body, damit Escola den bisherigen Stand behält. Einträge mit
Semester (S1/S2) kommen nicht in den Body, weil der Abgleich keine Semester kennt.

## Status

| Punkt | Status |
|---|---|
| Beide PDF-Formate, Doppellektionen, Halbklassen, parallele Gruppen, Wahlfächer | Im Test |
| Überdeckte Felder nach Zeichenreihenfolge, Bilder und Anmerkungen als Hinweis | Im Test |
| Neueste Version je Klasse, Abweichungen auf dem Blatt «Hinweise» | Im Test |
| Lauf mit echten PDFs: Der Aufbau ist nach der Beschreibung nachgebaut, nicht an echten PDFs geprüft | Offen |
| Probelauf des Abgleichs in TEST_A1a | Offen |
| Texterkennung für als Bild eingefügte Felder | nicht vorgesehen |
