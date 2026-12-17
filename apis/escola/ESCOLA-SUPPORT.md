# Escola – Anfrage Personenimport und Antworten von Escola

Anfrage an Escola zur Übernahme der Schüler:innen und Eltern aus CMI (Personenimport, Testsystem sekbuelach.ch,
Testklasse TEST_A1a, Beispieldatei mit erfundenen Testdaten). Antwort von Escola mit Korrekturen; unsere
**Nachprüfung am 27.11.2026** ist im [README › Personenimport](README.md) beschrieben. Feldlisten: [`felder/IMPORT.md`](felder/IMPORT.md).

**Vorgehen beim Test:** Vorlage «ALLES» der Konfigurierbaren Liste mit allen Spalten (227 Felder), Zielfelder der
Importzuordnung ausgelesen (151 bei «Schüler:innen (Klassen)» mit gewählter Klasse), Testdatensatz mit allen Feldern
importiert und Feld für Feld mit dem Export verglichen; den Abbruch durch schrittweises Reduzieren der Spalten eingegrenzt.

## 1. Fehler: Import bricht bei «Vertreter 1 Abteilung (Firma)» ab

| | |
|---|---|
| **Frage** | Import «Schüler:innen (Klassen)», ERGÄNZEN, Zwischenablage. Ohne die Spalte: SuS + 2 Vertreter korrekt. Mit der Spalte: «Es ist ein Fehler aufgetreten.», SuS angelegt, Vertreter fehlen; bei 3 Zeilen nur Vertreter 1 der ersten Zeile. «Vertreter 2 Abteilung (Firma)» nicht separat getestet. |
| **Escola** | Der Import schrieb das Feld an eine Stelle, die es nicht mehr gibt, und brach ab; ebenso bei «Vertreter 2 Abteilung (Firma)». Zusätzlich gefunden: «Vertreter PLZ Geschäft» wurde nie gespeichert. Beides behoben. |
| **Stand** | ✔️ nachgeprüft 27.11.2026: kein Abbruch mehr, Abteilung und PLZ Geschäft gespeichert. |

## 2. Klassenbeginn immer «ab heute»

| | |
|---|---|
| **Frage** | Import direkt in die Klasse und Transfer gelten ab Importtag; nötig wäre ab Schuljahresbeginn (1.8.) bzw. Eintrittsdatum. Transfer erlaubt kein vergangenes Datum, nur nachträglich je Person in der Schullaufbahn. Lässt sich das Datum beim Import oder Sammeltransfer setzen? Wunsch: Importfelder «Klasse» und «Klasse ab» pro Zeile (ein Import für alle Klassen). |
| **Escola** | Eine neue Klassenzuordnung im laufenden Schuljahr beginnt am Tag der Erfassung. Bei einer Migration der Schullaufbahnen aus CMI Schule durch Escola würden die Schullaufbahnen bis Sommer 2027 ohnehin überschrieben. Sonst kann Escola die Schullaufbahnen nach dem Import per SQL gesammelt anpassen. |
| **Stand** | Bleibt so. Entscheid 30.11.2026: keine Migration durch Escola, wir korrigieren nach jedem Klassen-Import über die API (`POST /api/v1/classes/{id}/class-start`, L19, live geprüft). Wunsch «Klasse»/«Klasse ab» pro Zeile nicht beantwortet. |

## 3. Weitere Beobachtungen

| Beobachtung | Antwort Escola | Stand |
|---|---|---|
| Berechtigung der Vertreter wird ignoriert («ja», «Erziehung», «Information» → immer erziehungsberechtigt) | Wird jetzt übernommen, Schreibweise egal: «erziehungsberechtigt»/«EB»/«Erziehung» → erziehungsberechtigt; «informationsberechtigt»/«IB»/«Information» → informationsberechtigt; «keine Berechtigung»/«Keine» → keine. Das sind die Werte aus dem Export (Export wieder importierbar). Andere Werte («ja») und leere Zellen ändern nichts, neue Vertreter:innen sind dann erziehungsberechtigt. Bei schon verknüpften Vertreter:innen ändert sich die Berechtigung nur mit ÜBERSCHREIBEN. | ✔️ 27.11.2026 |
| Geburtstag Vertreter verstümmelt (01.04.1981 → «19.4..01.0») | Wird umgewandelt wie bei SuS (01.04.1981, 1.4.1981, 01.04.81). | ✔️ 27.11.2026 |
| «Zustimmung Abgabe Jod-Tabletten» nicht übernommen | Wird jetzt gespeichert. Alle Ja/Nein-Felder: «ja», «nein», «1», «0» in beliebiger Schreibweise (bisher wurde z. B. «Ja» bei Fluor als «nein» gespeichert); leer bleibt «nicht definiert». | ✔️ 27.11.2026 (Anzeige «Jod: Nein» erst mit «Leere Felder anzeigen») |
| «Jahrgangsstufe (SJ 2027/28)» nicht übernommen | Jahrgangsstufe und Abteilung gehören zur Klassenzuordnung eines Schuljahres. Der Import setzt sie fürs aktuelle und kommende SJ nur, wenn die SuS in diesem SJ schon in einer Klasse ist. In Escola gibt es zudem eine Funktion, um die Jahrgangsstufen beim Vorbereiten des neuen Schuljahres zu erhöhen. | so gewollt |
| Auto-Zuordnung erkennt «Eintrittsdatum Oberstufe», «Jahrgangsstufe (SJ …)», «nimmt folgende Medikamente ein» nicht; «Schweinefleisch-Verzicht» → Ernährungsform | Felder werden jetzt auch über ihre eigene Bezeichnung erkannt; die Namen aus dem Support-Artikel («Muttersprache», «Vertreter 1 Abteilung») ebenfalls. «Schweinefleisch-Verzicht» wird nicht mehr als Spalte zugeordnet, als Wert in «Ernährungsform» erkannt. | ✔️ 27.11.2026 |
| Support-Dokument nennt andere Feldnamen als die Zuordnung | Support-Artikel angepasst. | ✔️ Artikel Stand 26.11.2026, siehe [`felder/IMPORT.md`](felder/IMPORT.md) |
| (gefunden von Escola) Adresse neuer SuS | Andere Strasse als Vertreter 1 → «Eigene Adresse»; gleiche Strasse → mit Vertreter 1 verknüpft (zieht beim Umzug mit). Bisher bekamen neue SuS immer die Adresse von Vertreter 1. | ✔️ 27.11.2026 |
| c/o der SuS wird durch c/o von Vertreter 1 ersetzt | So gewollt: Die Adresse ist ein Block (Strasse, PLZ/Ort, Land, c/o, Telefon) der SuS selbst oder einer Bezugsperson. Wohnt die SuS bei Vertreter 1, zeigt Escola dessen Block inkl. c/o → c/o in «Vertreter 1 c/o Adresszusatz». Bei eigener Adresse Strasse, PLZ, Ort und c/o der SuS importieren. Das eigene c/o bleibt gespeichert und erscheint mit «Eigene Adresse». | so gewollt |
| Mit alternativem Namen wird die SuS unter diesem Namen angezeigt | So gedacht: Der alternative Name ist der Name, unter dem die Person in Escola geführt wird (Rufname, z. B. «Lars» statt «Lars Noé»). Der amtliche Name bleibt gespeichert; Zeugnisse verwenden ihn, ausser in den Zeugnis-Einstellungen ist anderes gewählt. | so gewollt |
| Ungültige AHV-Nummern abgelehnt, Person trotzdem angelegt | So gedacht: Person wird angelegt, die Nummer nicht. | so gewollt |
| «Zukünftige Schüler:innen» (141 Felder) nur kurz angeschaut | Derselbe Import, die Korrekturen gelten auch dort. | – |

## 4. Fragen zum Ablauf

| Frage | Antwort Escola |
|---|---|
| Obergrenze an Zeilen pro Import? | Keine feste Grenze; technisch etwa ab 10'000 Zellen Schluss. Performance war eher niedrig, ist nach kurzfristigen Verbesserungen deutlich schneller. Empfehlung: Schüler:innen klassenweise, Personal in Batches bis max. 200 Personen. (Nachprüfung 27.11.2026: 12 Personen in unter 8 s.) |
| Datei-Upload statt Zwischenablage geplant? | Heute nur Zwischenablage. Ein neuer Import mit Datei-Upload ist geplant, ohne Zeithorizont. |
| Sammeltransfer mit Datum? | Gibt es: Klasse unter «Schüler:innen (Klassen)» öffnen → Schüler:innen anhaken → Aktion «SuS in eine Klasse transferieren (aktuelles SJ)» → bei «Klassenwechsel ab» das Datum setzen. |

## Entscheid und Vorgehen für die Übernahme (30.11.2026)

**Keine Migration durch Escola.** Wir importieren die Daten selbst:

1. Die Schule bereitet **pro Klasse eine Importdatei** auf (Spaltennamen gemäss [`felder/IMPORT.md`](felder/IMPORT.md),
   Berechtigung als «EB»/«IB»/«Keine», Ja/Nein-Felder als ja/nein).
2. Claude importiert jede Datei in Escola: «Schüler:innen (Klassen)» → Klasse wählen → Import → ERGÄNZEN →
   Zwischenablage → Zuordnung prüfen → «Daten importieren»; danach Stichprobe gegen die Datei.
3. Direkt danach Klassenbeginn korrigieren: `POST /api/v1/classes/{id}/class-start` (Schuljahresbeginn bzw. Eintrittsdatum),
   weil Escola die Klasse ab dem Importtag setzt. Die SQL-Anpassung durch Escola brauchen wir damit nicht.

Dabei zu beachten:
- **Jahrgangsstufe kommendes SJ:** erst setzen, wenn die SuS im kommenden SJ in einer Klasse ist, oder die Escola-Funktion
  zum Erhöhen der Jahrgangsstufen nutzen.
- **Berechtigung bestehender Vertreter:innen** (z. B. Geschwister in einer schon importierten Klasse): nur mit
  ÜBERSCHREIBEN änderbar.
- **Wunsch «Klasse» / «Klasse ab» pro Zeile:** von Escola nicht beantwortet; mit einer Datei pro Klasse nicht nötig.
