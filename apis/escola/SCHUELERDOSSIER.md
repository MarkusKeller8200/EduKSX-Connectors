# Schülerdossier in Escola – Ordnerstruktur, Ablage und Rechte

Stand 24.12.2026 · Sek Bülach · Konzept aus dem Chat «Schülerdossier» (16.11.2026) im Claude-Projekt ESCOLA, mit den
Entscheiden vom 24.12.2026 abgeglichen. Zugehörig: L11 Dokumente ([#3](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/3)),
WF-12, WF-17, WF-18, WF-19, WF-20 in [`WORKFLOWS.md`](WORKFLOWS.md), Aufrufe in [`README.md`](README.md) › Dokumente.

**Ziel:** Alle Dokumente einer Schülerin / eines Schülers liegen einheitlich in der globalen Vorlage
«Schüler:innen-Dokumente» (Wurzel 63) und gelangen beim Austritt vollständig und bereinigt ins zentrale Dossier in CMI
(WF-20).

## 1. Grundlagen

| Quelle | Inhalt für das Dossier | Kürzel |
|---|---|---|
| Staatsarchiv ZH, [Empfehlungen zur Führung von Schüler/innendossiers](https://www.zh.ch/content/dam/zhweb/bilder-dokumente/themen/politik-staat/informationsverwaltung/bereich-gemeindearchive/Schule_Empfehlungen_zur_F%C3%BChrung_von_Sch%C3%BClerinnendossiers.pdf) (12.2021) | Positivliste (aufbewahren, 21 Punkte), Negativliste (vernichten, 16 Punkte); Masterdossier führt die Schulverwaltung; nach Austritt 10 Jahre ruhende Ablage, danach dem Gemeindearchiv anbieten | P1–P21, N1–N16 |
| Staatsarchiv ZH, [Musteraktenplan für Schulgemeinden](https://www.zh.ch/content/dam/zhweb/bilder-dokumente/themen/politik-staat/informationsverwaltung/bereich-gemeindearchive/musteraktenplan_schulgemeinden.pdf) (Stand 08.2022) | Positionen mit SuS-Bezug; Federführung (Masterdossier) ist Pflicht-Metadatum; Zugriffsrechte gehören ins Reglement Informationsverwaltung. Fristen je Position nur in der Excel-Fassung | MAP x.x |
| Staatsarchiv ZH, [Bewertungskonzept für Unterlagen des kommunalen Schulwesens](https://www.zh.ch/content/dam/zhweb/bilder-dokumente/themen/politik-staat/informationsverwaltung/gemeindearchive-fuehren/bewertungskonzept_fuer_unterlagen_des_kommunalen_schulwesens.pdf) | Fristen und Archivwürdigkeit (Dossier 10 Jahre integral, Auswahl archivieren) | BK |
| [RRB 2012/1145](https://www.zh.ch/bin/zhweb/publish/regierungsratsbeschluss-unterlagen./2012/1145/RRB-2012-1145.pdf) (Vernehmlassung Anpassung an das IDG) | Daten aus Strafverfahren separat vom Dossier bei der SL, 1 Jahr nach Austritt vernichten | RRB |

Der Musteraktenplan schreibt keine Rollen vor. Die Rechte in Kapitel 5 sind ein Vorschlag nach «Need to know» und
«wer ein Dokument verantwortet, schreibt», von SL/Schulpflege zu verabschieden und ins Reglement Informationsverwaltung
zu übernehmen.

## 2. Ordnerstruktur

**Entscheid 24.12.2026:** Schema wie der bestehende Escola-Vorlagenordner «10_Schülergrunddaten» (65): zweistellige
Nummer, Unterstrich, Name. Zehner für die Hauptordner, Fünfer für eng verwandte; zweistellig, damit die Reihenfolge
auch bei Sortierung als Text stimmt (sonst käme «100_» vor «20_»).

Legende: **Sicht** I = intern · E = Eltern (`isReachableForGuardians`) · S = Schüler:in (`isReachableForStudents`) ·
🔒 = eingeschränkter Personenkreis · **CMI** ja = beim Austritt ins CMI-Dossier überführen, nein = vorher löschen ·
➕ = Ergänzung aus Musteraktenplan/Bewertungskonzept.

| Ordner in Escola | Inhalt (Kurz) | Sicht | CMI | Status |
|---|---|---|---|---|
| `10_Schülergrunddaten` | Personendatenblatt, Aufnahme, Zuteilung, Übertritt | I | ja | Offen (Ordner 65 besteht) |
| `20_Zeugnisse_Lernberichte` | Lernberichte, Zeugniskopien, Standortbestimmungen | I + E + S | ja ¹ | Offen |
| `25_Einstufung` | Abteilungs- und Niveauwechsel | I | ja | Offen |
| `30_Gespräche_Korrespondenz` | Elterngespräche, Korrespondenz | I | ja | Offen |
| `40_Förderung_Sonderpädagogik` 🔒 | SSG, sonderpädagogische Massnahmen, Therapieberichte | I | ja | Offen |
| `45_Schulpsychologie` 🔒 | Berichte des SPD an die Schule | I | ja | Offen |
| `50_Verfügungen_Disziplin` 🔒 | Verfügungen, Rekurse, Protokollauszüge, Disziplin | I | ja | Offen |
| `60_Kindesschutz` 🔒 | KESB-Kopien, Gefährdungsmeldungen | I (nur SL) | ja | Offen – siehe Kapitel 5.3 |
| `65_Finanzen_Bussen` 🔒 | Schulgeld, Bussen des Statthalters | I | ja | Offen |
| `70_Berufswahl_Austritt` | Berufswahl, Brückenangebot, Austritt, Entlassung | I (+ E/S optional) | ja | Offen |
| `80_Prüfungen` | gescannte Prüfungen mit Note (WF-19) | I + E + S | nein | Offen |
| `90_Temporär` mit `91`–`95` | Negativliste, löschen sobald nicht mehr benötigt | I | nein | Offen |

¹ Zeugniskopien sind archivrechtlich eine eigene Serie (Kapitel 4); die Kopie in `20_` bleibt für Eltern und SuS sichtbar.

## 3. Was in welchen Ordner gehört

### `10_Schülergrunddaten` — I · CMI ja
- P15 Personendatenblatt
- P10 Ein- und Zuteilungsanträge und -beschlüsse (Eintritt, Zuteilung Klasse/Abteilung, Zuzug)
- Übertrittsunterlagen Primarschule: Übertrittsformular der 6. Klasse (WF-12), prognostische Einschätzung
- ➕ MAP 2.2.8 Entscheid Schulbesuch in anderer Gemeinde / auswärtiger Schule (Schulgeld → `65_`)
- ➕ MAP 2.1.6.3 Entscheid Schulweg / Schulbus für einzelne SuS

### `20_Zeugnisse_Lernberichte` — I + E + S · CMI ja
- P13 Lernberichte
- Zeugniskopien (nur definitive Fassung, `nur_definitiv=true`)
- Standortbestimmungen (z. B. Stellwerk)

### `25_Einstufung` — I · CMI ja
- P10 / ➕ MAP 2.2.3.10 Anträge und Entscheide zu Abteilungs- oder Niveauwechseln (Rekurse → `50_`)

### `30_Gespräche_Korrespondenz` — I · CMI ja
- P7 Protokolle Gespräche mit Erziehungsberechtigten
- P8 Korrespondenz mit Erziehungsberechtigten
- P9 Geschäftsrelevante Korrespondenz (Dritte, Fachstellen, andere Schulen)

### `40_Förderung_Sonderpädagogik` 🔒 — I · CMI ja
- P6 Protokolle Schulische Standortgespräche (SSG)
- P11 Unterlagen zu sonderpädagogischen Massnahmen (Anträge, Beschlüsse, Formulare, Gutachten), darunter
  ➕ IF, ISR, ISS, QUIMS (MAP 2.2.3.6–9), ➕ Aufnahmeklasse/DaZ (MAP 2.2.6), ➕ Sonderschulung inkl. extern
  (MAP 2.3.2/2.3.3), ➕ Nachteilsausgleich (wird im Zeugnis nicht vermerkt)
- P14 Therapieberichte, ➕ Logopädie, Psychomotorik, Psychotherapie (MAP 2.3.1; nur Berichte und Beschlüsse)
- ➕ Begabtenförderung (MAP 2.4.4)
- ➕ IV-Anmeldung vor Austritt aus der Sek I, falls vorhanden

### `45_Schulpsychologie` 🔒 — I · CMI ja
- P12 Schulpsychologische Berichte (nur der Bericht an die Schule; das Falldossier bleibt beim SPD, MAP 4.2.1)

### `50_Verfügungen_Disziplin` 🔒 — I · CMI ja
- P1 Gesprächsprotokolle zu Konfliktfällen · P2 Verfügungen und Anordnungen · P3 Unterlagen betreffend Rekurse
- P4 Protokollauszüge Schulbehörde · P5 Protokollauszüge Schulleitungen · P16 Disziplinarische Massnahmen
- ➕ Auszeiten / Time-out (MAP 2.3.3)

### `60_Kindesschutz` 🔒 — I (nur SL) · CMI ja
- P17 Massnahmen der Kinderschutzbehörden (Kopien) · P20 Gefährdungsmeldungen

### `65_Finanzen_Bussen` 🔒 — I · CMI ja
- P18 Beiträge an Schulgeld bei auswärtigem Schulbesuch / Privatschulen
- P19 Bussen gegenüber Erziehungsberechtigten durch den Statthalter

### `70_Berufswahl_Austritt` — I (+ E/S optional) · CMI ja
- P21 Entlassung aus der Schulpflicht im letzten Schuljahr
- Austritt/Wegzug, Übertritt Mittelschule/Lehre
- ➕ Unterstützung bei der Berufswahl (MAP 2.2.3.11), Berufswahlschule/Brückenangebot (MAP 2.2.7)

### `80_Prüfungen` — I + E + S · CMI nein
- Gescannte Prüfungen mit Note für die Eltern (WF-19, L18); kein Teil des Archivdossiers

### `90_Temporär` — I · CMI nein
Grundregel: löschen, sobald nicht mehr benötigt; spätestens beim Austritt wird `90_` ganz geleert. Löschzeitpunkte sind
Vorschläge. Das Bewertungskonzept bestätigt: Dispensationen dürfen vorzeitig vernichtet werden.

| Unterordner | Dokumente (Beispiele) | Löschen |
|---|---|---|
| `91_Medizinisches` 🔒 | N2 Arztzeugnisse (lange Absenz, Sportdispens, verpasste Prüfung) · N16 Aufforderungen zu ärztlichen Untersuchungen · **Erhaltsbestätigung der Arzt-/Zahnarztkontrolle (WF-18, Entscheid 24.12.2026)** | nach Abschluss des Falls / Ende Schuljahr; Kontrollen nach Erledigung |
| `92_Dispensationen_Urlaub` | N8 Dispensationsgesuche und -bewilligungen (Ferienverlängerung, religiöse Feiertage, mehr als die Jokertage, Dispens Fach/Lager) | nach Ablauf des bewilligten Zeitraums / Ende Schuljahr |
| `93_Anmeldungen_Bestätigungen` | N5 Anmeldeformulare (Freifach, ➕ Lager, ➕ Aufgabenstunden/Nachhilfe, ➕ Mittagstisch/Betreuung) · N6 Empfangsbestätigungen · N13 Schulbestätigungen · **Login-Blatt und unterschriebene Nutzungsvereinbarung des Geräts (WF-17, Entscheid 24.12.2026)** | nach Entscheid bzw. Ende Angebot; Login-Blatt nach der ersten Anmeldung; Nutzungsvereinbarung bei Geräterückgabe/Austritt |
| `94_Mutationen` | N7 Mutationsmeldungen (Adresse, Telefon, Kontaktperson, Namenswechsel) | sobald in Escola nachgeführt; rechtlich relevante Belege (z. B. Sorgerechtsentscheid) → `30_` bzw. `60_` |
| `95_Entwürfe_Notizen` | N9 Entwürfe · N10 Aktennotizen ohne Geschäftsrelevanz | sobald Endfassung abgelegt / erledigt |

### Gar nicht ins Dossier

| Dokument | Stattdessen |
|---|---|
| N1 Checklisten und Merkblätter · N15 Serienbriefe | zentrale Ablage der Schule |
| N3 Krank- und Absenzmeldungen | Escola-Absenzen (L17) |
| N4 Adressen und Telefonnummern | Escola-Stammdaten |
| N11 Doppel- und Mehrfachexemplare | nur das Original ablegen |
| N12 Informationen aus dem Internet · N14 Einladungen zu Infoanlässen | – |
| ➕ Lagerunterlagen (MAP 2.2.10) | Anlassunterlagen der Schule (BK: 5 Jahre) |
| ➕ Pediculose-Kontrollen (MAP 4.3.3) | – |

## 4. Separat geführt – nicht im Schülerdossier

| Unterlagen | Wo | Frist / Bewertung |
|---|---|---|
| Zeugniskopien (MAP 6.3) | eigene Serie pro Schuljahr und Klasse in CMI (WF-20) | BK: 15 Jahre, 3. Sek 20 Jahre; Musterauswahl archivwürdig |
| Noten-, Absenzen- und Klassenlisten (MAP 6.4, 2.1.1.1) | klassenweise, als Export aus Escola (Schuljahresdossier WF-20) | BK: 50 Jahre; vollständig archivieren |
| Falldossiers Schulsozialarbeit (MAP 4.1.3) | bei der SSA | eigene Fallakten |
| Falldossiers Schulpsychologischer Dienst (MAP 4.2.1) | beim SPD | MAP: 10 Jahre |
| Schulärztlicher Dienst, Schulzahnpflege (MAP 4.3.1/4.3.2) – medizinischer Inhalt der Rückmeldungen | eigene Fallakte ausserhalb Escola (Ort offen, #8) | MAP: 20 Jahre |
| Falldossiers Therapie (Logopädie, Psychomotorik) | beim Therapiedienst | nur Berichte → `40_` |
| Personendaten aus Strafverfahren | separat bei der SL, nur SL | RRB: 1 Jahr nach Austritt vernichten (geltende Fassung VSG/VSV prüfen) |

Absenzen und Verhalten sind in Escola gelöst und werden separat überführt (L17, WF-20).

## 5. Rollen und Rechte

### 5.1 Personenkategorien in Escola

Escola vergibt Rechte pro Ordner über «Zugriffsrechte → Berechtigung erstellen» (mit Änderungslog). Auswahl der
Personenkategorie (Stand 16.11.2026):

| Kategorie in Escola | Kürzel | Wer (Annahme) | Status |
|---|---|---|---|
| Alle Mitarbeitenden | MA | alle aktiven Mitarbeitenden – zu breit für Dossierinhalte | Erledigt (nicht verwenden) |
| Klassenlehrpersonen-Rechte | KLR | Personen mit KLR-Recht der Klasse (Klassenlehrperson automatisch, siehe README › Fächer-Zuteilung) | Im Test |
| Fachlehrpersonen | FLP | Lehrpersonen mit Fach-Zuteilung in der Klasse | Im Test |
| Förderplanungs-Team | FPT | vermutlich Personen mit FP-Recht der Klasse (z. B. Vorlage `sopae`) | Offen – prüfen |
| Erziehungsberechtigte Eltern/Bezugspersonen | EB | sorgeberechtigte Eltern | Im Test |
| Informationsberechtigte Eltern/Bezugspersonen | IB | nur informationsberechtigte Eltern (F-05) | Im Test |
| Schüler:innen | SuS | die Schülerin / der Schüler selbst | Im Test |

Schulverwaltung (SV) und Schulleitung (SL) gibt es nicht als Kategorie. Vorschlag: SV und SL als Konfigurator:innen der
Vorlage «Schüler:innen-Dokumente» eintragen (heute ist niemand eingetragen); «Alle Mitarbeitenden» wird nirgends vergeben.

### 5.2 Matrix

**S** = schreiben (inkl. lesen) · **L** = nur lesen · **–** = keine Berechtigung anlegen · SV/SL schreiben überall über
das Konfigurator-Recht.

| Ordner | MA | KLR | FLP | FPT | EB | IB | SuS |
|---|---|---|---|---|---|---|---|
| `10_Schülergrunddaten` | – | L | – | L | – | – | – |
| `20_Zeugnisse_Lernberichte` | – | S | L | L | L | L | L |
| `25_Einstufung` | – | S | L | L | – | – | – |
| `30_Gespräche_Korrespondenz` | – | S | – | L | – | – | – |
| `40_Förderung_Sonderpädagogik` 🔒 | – | S | – | S | – | – | – |
| `45_Schulpsychologie` 🔒 | – | L | – | L | – | – | – |
| `50_Verfügungen_Disziplin` 🔒 | – | L | – | – | – | – | – |
| `60_Kindesschutz` 🔒 | – | – | – | – | – | – | – |
| `65_Finanzen_Bussen` 🔒 | – | – | – | – | – | – | – |
| `70_Berufswahl_Austritt` | – | S | – | L | (L) | – | (L) |
| `80_Prüfungen` | – | S | S | L | L | L | L |
| `91_Medizinisches` 🔒 | – | S | – | – | – | – | – |
| `92_Dispensationen_Urlaub` | – | S | – | – | – | – | – |
| `93_Anmeldungen_Bestätigungen` | – | L | – | – | – | – | – |
| `94_Mutationen` | – | – | – | – | – | – | – |
| `95_Entwürfe_Notizen` | – | S | – | S | – | – | – |

(L) = nur falls die Sichtbarkeit für Eltern/SuS freigegeben wird.

### 5.3 Regeln

| Regel | Status |
|---|---|
| Entscheide und Verfügungen legen nur SV oder SL ab; Lehrpersonen und FPT nur eigene Dokumente (Protokolle, Berichte, Anträge). | Offen |
| Löschen nur SV (Fehlablage mit Vermerk, Leeren von `90_`, Überführung nach CMI). Trennt Escola Löschen nicht von Schreiben: Löschungen über das Änderungslog kontrollieren. | Offen |
| `60_Kindesschutz` lässt sich in Escola nicht auf die SL allein beschränken (Konfigurator:innen sehen alles). Empfehlung: Gefährdungsmeldungen und KESB-Kopien ausserhalb Escola direkt in CMI, nur SL; `60_` dann weglassen. | Offen |
| Informationsberechtigte Eltern sehen nur Zeugnisse/Lernberichte und Prüfungen, keine Gesprächs- oder Entscheidunterlagen. | Offen |
| Eltern und SuS schreiben nie ins Dossier. | Offen |
| Rechteänderungen regelmässig im Escola-Änderungslog prüfen (SV). | Offen |

## 6. Ablage über die API

- Ordner lesen, Datei hochladen und löschen: README › Dokumente (L11, Schalter `ESCOLA_DOKUMENTE`). Ordner anlegen
  (`POST …/folders`) und Rechte setzen bietet die API nicht an; die Struktur wird in Escola von Hand angelegt.
- Dateinamen: `JJJJ-MM-TT_Dokumenttyp_Nachname-Vorname.pdf` (Escola speichert `name` ohne Endung plus `extension`);
  nur PDF, Scans mit Texterkennung, keine Duplikate.
- WF-20: überführt werden die Ordner mit «CMI ja»; `80_` und `90_` nie.

## 7. Offene Punkte

| Punkt | Status |
|---|---|
| In Escola prüfen: welche Rechtestufen der Dialog nach der Personenkategorie anbietet (Lesen / Schreiben / Löschen) | Offen |
| Sehen Konfigurator:innen auch Inhalte? Werden Rechte an Unterordner vererbt? Wirkt die globale Vorlage auf bestehende Dossiers? | Offen |
| Wer gehört zu «Förderplanungs-Team» und «Klassenlehrpersonen-Rechte» (Co-KLP, Stellvertretung)? | Offen |
| Rollenmatrix durch SL/Schulpflege verabschieden, ins Reglement Informationsverwaltung übernehmen | Offen |
| Sichtbarkeit für Eltern/SuS je Ordner bestätigen (v. a. `20_`, `70_`, `80_`; L15, #7) | Offen |
| Protokollauszüge Schulbehörde/SL: zentral in `50_` oder thematisch (z. B. `40_`)? | Offen |
| Löschzeitpunkte in `90_` festlegen (Vorschlag: SV zum Schuljahresende) | Offen |
| Ort der schulärztlichen Fallakten (CMI, eigene Anwendung; #8) | Offen |
| Ablageort für Strafverfahrensdaten (SL, ausserhalb Escola); geltende Rechtsgrundlage prüfen | Offen |
| Fristen je MAP-Position aus der Excel-Fassung des Musteraktenplans übernehmen | Offen |
| Ordnernamen `20_` bis `95_` in Escola anlegen, Ordner 65 behalten | Offen |
