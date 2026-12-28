# CMI-API

Schnittstelle zu **CMI** (CM Informatik AG) – CMI Schule bzw. CMI Cloud, wo die Sek Bülach das zentrale Dossier
und das Archiv führt. Aufgebaut wie die Escola-API, genutzt von IDA, CONNECT und weiteren EduKSX-Modulen.

Grundfunktionen:
- **Kontakte synchronisieren bzw. anlegen** – Abgleich über den Schlüssel des Quellsystems (`fremdkey`), nur
  geänderte Felder werden geschrieben, Adresse inklusive
- **Schüler- und MA/LP-Dossier erstellen** – aus Dossiervorlage, mit Duplikatprüfung
- **SuS in Klassen einteilen und umteilen** – ab Datum, bisherige Klassenzuteilung endet am Vortag (Schullaufbahn bleibt)
- **Zeugnisse gesammelt ablegen** – viele PDFs auf einmal, Zuordnung per `fremdkey`, Ordner Beurteilung
- **Dokumente ins Dossier hochladen** – Ordnerpfad wird angelegt, Duplikatprüfung, Kontrolle des Inhalts

Grundlage: die öffentliche REST-API des CMI-Proxys, wie sie der zertifizierte Power-Platform-Connector von
CM Informatik beschreibt (`microsoft/PowerPlatformConnectors`, Ordner `certified-connectors/CM Informatik AG`,
`apiDefinition.swagger.json`, Stand November 2026).

## Stand

Version 0.13.0 – Gerüst nach der Swagger-Beschreibung, ergänzt um die Erkundung im CMI der Sek Bülach vom 25.11.2026
([ERKUNDUNG.md](ERKUNDUNG.md)). **Noch nicht live geprüft** (kein Zugang zur offiziellen Schnittstelle). Tests laufen gegen
ein nachgebautes CMI mit erfundenen Personen.

### ZU PRÜFEN (mit CM Informatik bzw. den CMI-Verantwortlichen der Sek Bülach)

| Punkt | Annahme in 0.1.0 | Einstellung |
|---|---|---|
| Basis-URL / Proxy-Gruppe | `https://aadbridge.prod.cmicloud.ch/api/proxy` (der Connector nutzt `…/groups/cmi-powerplattform-customconnector`) | `CMI_BASE_URL` |
| Anmeldung | Entra ID, Client-Credentials einer App-Registrierung der Schule, Scope `api://cmi-proxy-aadbridge-prod-…/.default`; der Connector meldet sich im Namen eines Benutzers an (`access_as_user`) – ob App-only erlaubt ist, klärt CMI | `CMI_ENTRA_TENANT_ID`, `CMI_CLIENT_ID`, `CMI_CLIENT_SECRET`, `CMI_SCOPE` oder `CMI_TOKEN` |
| Mandant | Header `X-CMI-TENANT-NAME`; **bestätigt: `sekbuelach`** | `CMI_MANDANT` (`GET /api/v1/tenants` zeigt sie) |
| TentaQl | `feld = "wert"`, verknüpft mit ` AND `; Suchtext als JSON-String | `CMI_TENTAQL_GLEICH`, `CMI_TENTAQL_UND`, `CMI_SUCHE_ALS_JSON` |
| Dossiervorlagen und Typnamen | **Typen bestätigt:** `Lernendendossier`, `Personaldossier`, `Schulklassendossier`; Vorlagen offen. Schüler-, Personal- und Klassendossier über Vorlage (`?Vorlage=`) und `typeName`; Vorlage setzt Laufnummer, Registraturplan und Eigner | `CMI_DOSSIER_*` |
| Verknüpfung Kontakt ↔ Dossier | über `schluesselFremdsystem` = `fremdkey`; optional zusätzlich eine Beteiligung | `CMI_BETEILIGUNG_ENTITAET`, `CMI_BETEILIGUNG_ROLLE` |
| Klassenzuteilung | **bestätigt (Test 25.11.2026):** Lernendendossier → Schullaufbahn (Schuljahr, von–bis, Eintrittsgrund) → Klassenzuteilung Lernende → Klassenstufe («Teilklasse») → Schulklassendossier; Entitätsnamen der offiziellen API offen | `CMI_SCHULLAUFBAHN_ENTITAET`, `CMI_KLASSENZUTEILUNG_ENTITAET`, `CMI_KLASSENSTUFE_ENTITAET` |
| Schuljahreswechsel planen | Ablauf aufgezeichnet (28.12.2026); die Nummern im `contextId` gehören zum Seitenaufbau, bei anderen Mandanten offen | – |
| Ordner | Ordner der obersten Ebene haben keinen Eltern-Ordner im Dossier; Dokument kennt Feld `ordner` | – |
| Datei beim Anlegen | Base64 in `eDokument.renditions[]` (`fileName`, `file`); Alternative: anlegen, auschecken, einchecken (multipart, im Swagger belegt) | `CMI_UPLOAD_ART=rendition\|checkin` |
| Rate-Limit | Connector: 100 Aufrufe pro Minute und Verbindung | – |

Nicht jede Lizenz hat alle Endpunkte (Hinweis von CM Informatik). Mit `GET /api/v1/search/{entity}?tentaql=…` lässt sich
der Mandant lesend erkunden.

## Endpunkte

🔓 lesen · 🔑 Teil nur mit eigenem Schalter und API-Key · ✏️ schreiben (`CMI_SCHREIBEN=1`, API-Key, `?probelauf=true`) · ⏳ vorbereitet, meldet `501` bis eingerichtet.
Listen mit `?format=csv` (Semikolon, UTF-8 mit BOM).

| Endpunkt | Zugriff | CMI | Inhalt |
|---|---|---|---|
| `GET /api/v1/status` | 🔓 | – | Version, eingerichtet ja/nein, Schalter, Anzahl Aufrufe |
| `GET /api/v1/tenants` | 🔓 | `GET /cmiTenants` | Mandanten der Anmeldung |
| `GET /api/v1/search/{entity}?tentaql=` | 🔓 | `POST /{E}/Search` | freie Suche (Kontakt, Adresse, Person, Geschaeft, Ordner, Dokument, Aktivitaet …) |
| `GET /api/v1/contacts` | 🔓 | `POST /Kontakt/Search` | Suche nach `fremdkey`, `name`, `vorname`, `email` oder `tentaql` |
| `GET /api/v1/contacts/{guid}` | 🔓 | `GET /Kontakt/{guid}` | ein Kontakt |
| `GET /api/v1/contacts/{guid}/complete` | 🔓 🔑 | `GET /Kontakt/{guid}` + Verweise | alles zu einem Kontakt: Adressen, Dossiers (Dossierkontakte/Beteiligungen), Schule, Bezugspersonen, Notfallkontakte, Haushalt, Fremdkey-Mappings, externe Benutzer, Adressdatensperre; Zahlungs- und Gesundheitsdaten nur mit `CMI_SCHUETZENSWERT=1` und API-Key, sonst nur Anzahl |
| `GET /api/v1/contacts/{guid}/addresses` | 🔓 | `GET /Adresse/{guid}` | Adressen mit Adressart und Gültigkeit (`?nur_aktive=true`, CSV) |
| `GET /api/v1/contacts/{guid}/dossiers` | 🔓 | Dossierkontakt / Beteiligung | Dossiers mit Rolle, Typ, Laufnummer, Status (CSV) |
| `POST /api/v1/contacts` | ✏️ | `POST /Kontakt`, `POST /Adresse` | neuen Kontakt anlegen (201); `409`, wenn der fremdkey schon existiert |
| `PATCH /api/v1/contacts/{guid}` | ✏️ | `PUT /Kontakt/{guid}`, Adresse | nur genannte Felder ändern bzw. leeren, fremdkey setzen |
| `POST /api/v1/students` | ✏️ ⏳ | Kontakt + `POST /Geschaeft?Vorlage=` | wie Escola: Kontakt anlegen bzw. nachführen **und** Lernendendossier erstellen (201) |
| `POST /api/v1/employees` | ✏️ ⏳ | Kontakt + `POST /Geschaeft?Vorlage=` | wie Escola: Kontakt **und** Personaldossier; `standort` wählt die Vorlage (Hinterbirch/Mettmenriet) |
| `POST /api/v1/contacts/sync` | ✏️ | `Kontakt`, `Adresse` (Search, GET, POST, PUT) | bis 500 Kontakte abgleichen: anlegen, ändern, unverändert |
| `GET /api/v1/dossiers` | 🔓 | `POST /Geschaeft/Search` | `?art=schueler\|personal\|klasse`, `fremdkey`, `titel` oder `tentaql` |
| `GET /api/v1/dossiers/{guid}` | 🔓 | `GET /Geschaeft/{guid}` | ein Dossier |
| `GET /api/v1/dossiers/{guid}/folders` | 🔓 | `GET /Ordner/{guid}` | Ordner mit Pfad |
| `GET /api/v1/dossiers/{guid}/documents` | 🔓 | `GET /Geschaeft/{guid}` | Dokumente des Dossiers |
| `POST /api/v1/dossiers/students` | ✏️ ⏳ | `POST /Geschaeft?Vorlage=` | Schülerdossier zu einem Kontakt |
| `POST /api/v1/dossiers/staff` | ✏️ ⏳ | `POST /Geschaeft?Vorlage=` | Personaldossier (Mitarbeitende, Lehrperson) |
| `POST /api/v1/classes` | ✏️ ⏳ | `POST /Geschaeft?Vorlage=` | Schulklassendossier (Vorlage je `standort`) oder mit `extern: true` Externes Schulklassendossier (`externe_schule`, Eigner = Schuleinheit); `409` bei gleichem Titel im Schuljahr |
| `GET /api/v1/classes` | 🔓 ⏳ | `POST /Geschaeft/Search` | Klassendossiers |
| `GET /api/v1/classes/{guid}/levels` | 🔓 | Teilklasse | Klassenstufen einer Klasse |
| `GET /api/v1/classes/{guid}/students` | 🔓 ⏳ | Klassenstufe → Zuteilung → Schullaufbahn | Schüler:innen am Stichtag (`?stichtag=`, `?alle=true`) |
| `GET /api/v1/students/{foreign_key}/classes` | 🔓 ⏳ | Schullaufbahn, Zuteilung | Schullaufbahn mit Klasse, Klassenstufe, Eintrittsgrund, von–bis |
| `POST /api/v1/classes/assign` | ✏️ ⏳ | Schullaufbahn + Klassenzuteilung (POST, PUT) | in die aktuelle Klasse einteilen, umteilen, korrigieren ab Datum |
| `POST /api/v1/classes/plan` | ✏️ | nur Weboberfläche: Assistent «Klassenumteilung», «Planklasse zuweisen» | Schuljahreswechsel: in ein Sammelklassendossier eintragen, optional einer Klasse zuplanen |
| `GET /api/v1/classes/overview` | 🔓 | nur Weboberfläche | Klassen des laufenden Schuljahres mit Lehrpersonen, Anzahl SuS, Mädchen, Knaben (`?schuljahr=`, `?stichtag=`, CSV) |
| `GET /api/v1/students` | 🔓 🔑 | nur Weboberfläche | alle SuS oder die gewählter Klassen (`?klasse=` mehrfach) mit Kontaktdaten, Bezugspersonen und allen sichtbaren Angaben |
| `GET /api/v1/employees` | 🔓 🔑 | nur Weboberfläche | alle Mitarbeitenden mit Kontaktdaten; übriges Personaldossier nur mit dem Recht «schützenswert» |
| `POST /api/v1/dossiers/{guid}/documents` | ✏️ | `Ordner`, `Dokument`, `FileContent` | Datei hochladen (multipart) |
| `POST /api/v1/report-cards` | ✏️ | `Dokument`, `FileContent` | Zeugnis-PDFs gesammelt in die Lernendendossiers (Ordner `CMI_ZEUGNIS_ORDNER`) |
| `GET /api/v1/documents/{guid}` | 🔓 | `GET /Dokument/{guid}` | Metadaten |
| `GET /api/v1/documents/{guid}/content` | 🔓 | `GET /Dokument/FileContent/{guid}` | Datei herunterladen (`?version=`) |

Nicht angeboten: Löschen jeder Art (der Client verweigert `DELETE`), Aktivitäten, Check-out/-in von Hand.

### Kontakte synchronisieren

```json
POST /api/v1/contacts/sync?probelauf=true
{"kontakte": [{"fremdkey": "escola-650", "name": "Muster", "vorname": "Lea", "geburtsdatum": "2012-03-04",
               "email": "lea@example.org", "adresse": {"strasse": "Testweg 1", "plz": "8180", "ort": "Bülach"}}]}
```

Ablauf: zuerst alle Kontakte prüfen (fremdkey doppelt in der Eingabe → `400`; mehrere CMI-Kontakte mit gleichem
fremdkey → `409`, nichts wird geschrieben). Dann je Kontakt anlegen (Pflicht-Ja/Nein-Felder von CMI auf `false`) oder
nur die abweichenden Felder ändern; Adresse: erste aktive Adresse ändern bzw. neu anlegen. Danach neu lesen und
vergleichen. Antwort je Kontakt: `aktion`, `aenderungen {feld: [alt, neu]}`, `schritte[]`; `vollstaendig`.
Übernimmt CMI etwas nicht → `409`.

Felder (Namen wie in CMI): `anrede`, `briefanrede`, `titel`, `name`, `vorname`, `organisation`, `funktion`,
`email` (geschäftlich), `email2` (privat), `natel`, `telefonPrivat`, `telefonGeschaeft`, `faxPrivat`, `faxGeschaeft`,
`homepage`, `unternehmensId`, `unternehmensIdKategorie`, `geburtsdatum`, `mitarbeiter`, `inaktiv`,
`subjektart` (`Natürlich`/`Juristisch`), `kategorien` (GUIDs der Personenkategorien, ersetzt die bisherigen).
Nicht genannte Felder bleiben unverändert; **leeren** mit `"leeren": ["titel", "homepage", …]`.

Adressen: `adresse` oder `adressen` (bis 10) mit `adressart` (GUID; bestimmt, welche aktive Adresse geändert wird –
ohne Adressart die erste aktive), `strasse`, `plz`, `ort`, `land`, `adresskategorie`, `gueltig_von`, `gueltig_bis`,
`inaktiv`. Eine Adresse beenden: `gueltig_bis` setzen oder `inaktiv: true`. Gelöscht wird nichts.

### Dossier erstellen

```json
POST /api/v1/dossiers/students   {"fremdkey": "escola-650", "beginn": "2026-08-17"}
```

Body: `fremdkey`, optional `kontakt_guid`, `titel`, `beginn`, `bemerkung`, `standort` (Personaldossier),
`geschaeftseigner`. Die Person wird wie in der CMI-Oberfläche über das Feld `person` verknüpft.
In einem Schritt mit Kontakt: `POST /api/v1/students` bzw. `POST /api/v1/employees` (Kontaktfelder + `beginn`, `bemerkung`,
`standort`).

Prüft vorher: Kontakt mit diesem fremdkey vorhanden und eindeutig (sonst `400`/`409`), noch kein Dossier derselben
Art mit diesem Schlüssel (sonst `409`). Titel «Name Vorname» (SuS mit Jahrgang), `zugriffsteuerung` aus
`CMI_DOSSIER_ZUGRIFF` (Standard `Restriktiv`), Status «InBearbeitung». Danach optional Beteiligung, dann Kontrolle.

### Einteilen und umteilen

```json
POST /api/v1/classes/assign?probelauf=true
{"ab": "2027-02-01", "zuteilungen": [{"fremdkey": "escola-650", "klasse": "2b"}]}
```

Wie «Klasseneinteilung → Direkte Schulklasseneinteilung» in CMI: pro Schüler:in ein **Schullaufbahneintrag**
(Schuljahr der Klasse, von–bis, Eintrittsgrund) mit **Klassenzuteilung** auf eine **Klassenstufe** der Klasse.
`klasse` = GUID oder Titel (mit oder ohne Schuljahr, z. B. «2b» oder «2b 2026/27»); `klassenstufe` nur nötig, wenn
die Klasse mehrere hat; `eintrittsgrund` = `schuleintritt` (Standard beim Einteilen), `zuzug`, `klassenwechsel`
(Standard beim Umteilen), `umteilung`, `kindergarteneintritt`, `primareintritt`, `sekundareintritt`; `bis` Standard
Ende der Klasse bzw. 31.7. Voraussetzung: Lernendendossier mit `fremdkey` (`POST /api/v1/students`).

Aktionen: `einteilen` (keine aktive Zuteilung; Schullaufbahn des Schuljahrs wird verwendet oder angelegt),
`umteilen` (wie «Klassenumteilung» in CMI: bisherige Klassenzuteilung endet am Vortag, neue Zuteilung ab Datum in
derselben Schullaufbahn; nur beim Wechsel in ein anderes Schuljahr endet auch die Schullaufbahn),
`korrigieren` (bisherige Zuteilung beginnt am selben Tag → Klassenstufe ersetzen), `unveraendert`.
`GET /api/v1/students/{foreign_key}/classes` liefert eine Zeile pro Klassenzuteilung (mit `schullaufbahn`, `von`, `bis`).
Nicht nachgebildet: Übertragung offener Zeugnisse («Bestehende Leistungen übertragen» im CMI-Assistenten). Unbekannte Klasse,
Klasse ohne Klassenstufe oder fehlendes Lernendendossier → `400`, mehrere aktive Einträge → `409`, alles vor dem
Schreiben. Klassen ohne Klassenstufe: beim Anlegen `klassenlehrplan` mitgeben (`POST /api/v1/classes`).

### Schuljahreswechsel planen

```json
POST /api/v1/classes/plan?probelauf=true
{"schuljahr": "<GUID 2027/28>", "ab": "2027-08-01",
 "planungen": [{"fremdkey": "escola-650", "sammelklasse": "Sammelklasse 2027/28", "planklasse": "2b 2027/28"}]}
```

Wie «In Planung für Schuljahreswechsel aufnehmen» in CMI ([#366](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/366)):

- **Nur eintragen:** ohne `planklasse` steht die Person im Sammelklassendossier, noch ohne künftige Klasse.
- **Einplanen:** mit `planklasse` setzt der Aufruf danach das künftige Schulklassendossier («Planklasse zuweisen»). Es muss zum
  Zielschuljahr gehören und genau eine Klassenstufe haben.

Klassen per GUID oder vollständigem Titel. Aktionen: `eintragen`, `eintragen_und_zuplanen`, `zuplanen`, `unveraendert`. Unbekannte
Klasse, fehlendes Dossier oder keine eindeutige Schullaufbahn am Vortag → `400`; eine andere Planung per diesem Datum → `409`, sie wird
nie überschrieben. Alles wird vor dem Schreiben geprüft, danach liest die API den Eintrag neu. Die heutige Klasse bleibt unverändert.

Geht nur mit der Anmeldung über die Weboberfläche (öffentlicher Service); über die offizielle CMI-API kommt `501`. Eine Planung entfernen:
in CMI von Hand («Planklasse entfernen» bzw. «Löschen»), die API löscht nicht. Mit einem Nachbau geprüft, der Endpunkt selbst noch nicht
gegen CMI. Status: Im Test.

### Klassen, SuS und Mitarbeitende gesammelt lesen

Für EduKSX-Registry ([#383](https://github.com/MarkusKeller8200/EduKSX-Connectors/issues/383)). Es kommt nur, was die angemeldete Person in CMI
sehen darf; Felder, die CMI für sie ausblendet, fehlen auch hier.

```
GET /api/v1/classes/overview
[{"guid": "…", "titel": "2a 2026/27", "typ": "Schulklassendossier", "schuljahr": "2026/27", "standort": "…", "klassenstufen": ["2. SST"],
  "klassenlehrpersonen": "Beispiel Bea", "lehrpersonen": [{"name": "Beispiel Bea", "klassenverantwortung": true, "funktion": "…",
  "personaldossier": "…"}], "anzahl": 21, "maedchen": 11, "knaben": 10, "ohne_angabe": 0}]

GET /api/v1/students?klasse=<GUID>&klasse=<GUID>&skip=0&take=200
{"stichtag": "2026-12-28", "total": 42, "skip": 0, "naechster_skip": null, "personen": [{"dossier_guid": "…", "kontakt_guid": "…",
  "klasse": {"guid": "…", "titel": "2a 2026/27", "von": "…", "bis": "…"}, "kontakt": {…}, "dossier": {"bezugspersonen": […], …},
  "geschuetzt": ["sozialversNr"]}]}
```

- **Klassen:** Standard ist das laufende Schuljahr (Wechsel am 1. August), mit externen Klassen (`extern=false` lässt sie weg), ohne
  Sammelklassen. Die Zahlen sind der Bestand aus CMI; mit `stichtag` zählt die API die Zuteilungen an diesem Tag selbst.
- **SuS:** ohne `klasse` alle Klassen des Schuljahres. Wer keiner Klasse zugeteilt ist, fehlt. Bezugspersonen kommen mit Beziehungsart,
  Sorgerecht und Kontaktdaten.
- **Mitarbeitende:** nur offene Personaldossiers, mit `alle=true` auch abgeschlossene.
- **Seiten:** höchstens 500 Personen je Aufruf. `naechster_skip` nennt den nächsten Aufruf, `null` heisst fertig.
- **Besonders schützenswert** sind Gesundheit, AHV-Nummer, Aufenthaltsstatus, Sonderpädagogik, Zahlungsdaten und das Personaldossier ausser Titel,
  Beginn, Ende und Status. Ohne das Recht steht unter `geschuetzt`, welche Felder gefüllt sind; Verweise darin fragt die API nicht ab.
- Dokumente, Ordner, Aufgaben, Notizen und Beteiligungen erscheinen nur als Anzahl.

Über die offizielle CMI-API kommt `501`. Mit einem Nachbau geprüft, noch nicht gegen CMI. Status: Im Test.

### Dokument hochladen

```bash
curl -H "X-API-Key: $KEY" -F datei=@zeugnis.pdf -F ordner="b_Dossier Schule/08_Beurteilung" \
     -F dokumentdatum=2026-07-03 -F schluessel=zeugnis-650-2026-S2 "http://localhost:8082/api/v1/dossiers/$GUID/documents?probelauf=true"
```

Felder: `datei`, `titel` (Standard: Dateiname ohne Endung), Zielordner als Pfad `ordner` (z. B.
`b_Dossier Schule/08_Beurteilung`, Gross-/Kleinschreibung egal) oder direkt `ordner_guid` (aus
`GET /api/v1/dossiers/{guid}/folders`), `dokumentdatum`, `eingangsdatum`, `ausgangsdatum`, `bemerkung`, `autor`, `thema`,
`schluessel`. Duplikat (gleicher `schluessel` irgendwo oder gleicher Titel im Dossier) → `409`. Fehlt ein Ordner,
kommt `400` mit den fehlenden Teilen; anlegen nur mit `ordner_anlegen=true` (die Vorlagen geben die Ordner vor).
Kontrolle: Titel, Dossier und SHA-256 des heruntergeladenen Inhalts. Grösse bis `CMI_MAX_MB` (Standard 50).

### Zeugnisse gesammelt ablegen

```bash
curl -H "X-API-Key: $KEY" -F dateien=@lea.pdf -F dateien=@tim.pdf \
     -F 'zuordnung=[{"datei":"lea.pdf","fremdkey":"escola-650"},{"datei":"tim.pdf","fremdkey":"escola-651"}]' \
     -F schuljahr=2026/27 -F semester=1 -F dokumentdatum=2027-01-29 "http://localhost:8082/api/v1/report-cards?probelauf=true"
```

Je Datei: `datei` (Dateiname), `fremdkey` (Lernendendossier), optional `schuljahr`, `semester`, `titel`
(sonst die gemeinsamen Werte). Abgelegt in `CMI_ZEUGNIS_ORDNER` (Standard `b_Dossier Schule/08_Beurteilung`,
bestätigt 26.11.2026 – mit `ordner` übersteuerbar; der Ordner wird nicht angelegt). Titel «Zeugnis 2026/27 1. Semester», Thema
«Zeugnis», Schlüssel `zeugnis-<fremdkey>-2026-27-S1`. Schon abgelegte Zeugnisse (gleicher Schlüssel) meldet die
API als `vorhanden`, ein erneuter Lauf schreibt also nichts doppelt. Vor dem Schreiben wird alles geprüft (kein
PDF, Datei ohne Zuordnung, unbekannter fremdkey, Ordner fehlt, doppelt in der Eingabe, gleicher Titel ohne
Schlüssel) → `400`, nichts abgelegt. Nach dem Ablegen Kontrolle wie beim Einzel-Upload (SHA-256).

## Schutz

- `CMI_API_KEY`: jeder Aufruf braucht den Header `X-API-Key`; ohne Key kein Schreiben.
- Schreiben nur mit `CMI_SCHREIBEN=1`; `?probelauf=true` geht immer und schreibt nie.
- Personendossiers standardmässig mit Zugriffsteuerung «Restriktiv».
- Zahlungsinformationen und medizinische Informationen nur mit `CMI_SCHUETZENSWERT=1` **und** API-Key; sonst
  meldet `/api/v1/contacts/{guid}/complete` nur die Anzahl, CMI wird dafür gar nicht gefragt.
- Geheimnisse nur in `.env`; Token nur im Arbeitsspeicher.

## Fehler

`400` Eingabe ungültig bzw. von CMI abgelehnt · `401` X-API-Key bzw. Anmeldung bei CMI · `403` Schreiben aus ·
`404` nicht gefunden · `409` Duplikat, mehrdeutig oder CMI hat nicht übernommen (mit `betroffene` bzw. `schritte`) ·
`501` nicht eingerichtet · `502` CMI-Serverfehler.

## Lokal starten

```bash
cd apis/cmi
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env    # Mandant, Anmeldung und Einstellungen eintragen
set -a; source .env; set +a
uvicorn cmi_api.app:app --port 8082 --no-access-log
pytest -q
```

## Verwendete Aufrufe von CMI

`GET /cmiTenants` · `GET|PUT /{Kontakt|Adresse|Geschaeft|Ordner|Dokument}/{guid}` · `POST /{…}` (mit `?Vorlage=`) ·
`POST /{…}/Search` · `GET /Dokument/FileContent/{guid}` · `POST /Dokument/CheckOut/{guid}` ·
`POST /Dokument/CheckIn/{guid}` · konfiguriert: Klassenzuteilung und Beteiligung (`GET|POST|PUT`, `Search`).
Token: `POST https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token`.

## Versionen

| Version | Datum | Änderung |
|---|---|---|
| 0.13.0 | 2026-12-28 | `GET /api/v1/classes/overview`, `GET /api/v1/students`, `GET /api/v1/employees`: Klassen, SuS und Mitarbeitende gesammelt lesen, nur über die Weboberfläche (#383) |
| 0.12.0 | 2026-12-28 | `POST /api/v1/classes/plan`: Schuljahreswechsel planen (Sammelklassendossier, Planklasse) über die Weboberfläche; GUIDs ohne Bindestriche, Verweise als Liste und Suchen über Verweise auf diesem Weg korrigiert (#366) |
| 0.11.0 | 2026-12-23 | Anmeldung über die Weboberfläche für den öffentlichen Dienst (`cmi_api/web.py`); in einer Sitzung gelten nur deren Zugang und Rechte (#317) |
| 0.10.1 | 2026-12-22 | Aufrufe an das Fremdsystem nur noch an öffentliche HTTPS-Ziele (`shared/ausgehend.py`, Ausnahmen mit `CONNECTORS_INTERNE_ZIELE`, #298) |
| 0.10.0 | 2026-12-17 | **Bruch (Vertrag 2.0, #250):** alle 29 Endpunkte heissen englisch und liegen unter `/api/v1/…` (Zuordnung alt → neu: `docs/PFADE-ZUORDNUNG-2026-12.md`); alte Pfade liefern 404; Feldnamen unverändert; Endpunkt-IDs aus dem Pfad ändern sich mit |
| 0.9.1 | 2026-12-07 | Schuljahr-Prüfung mit einfacherem regulärem Ausdruck (CodeQL-Fund #93) |
| 0.9.0 | 2026-11-27 | Plugin-Beschreibung für Testplattform und Intranet: `GET /plugin.json`, Beschriftungen und Beispiele für alle Endpunkte, `api.json` → `plugin` (#42, #45) |
| 0.8.0 | 2026-11-25 | `POST /zeugnisse`: Zeugnis-PDFs gesammelt ins Lernendendossier (Ordner Beurteilung), Duplikate über Schlüssel, alles vor dem Schreiben geprüft (#38) |
| 0.7.1 | 2026-11-25 | Klassenwechsel wie «Klassenumteilung» in CMI: Schullaufbahn bleibt, bisherige Klassenzuteilung endet am Vortag, neue Zuteilung mit eigener Dauer; Wechsel _TEST_Schueler TEST_A1a → TEST_A1b aufgezeichnet (#36) |
| 0.7.0 | 2026-11-25 | Klasseneinteilung nach dem Modell von CMI Schule (Schullaufbahn → Klassenzuteilung → Klassenstufe), Eintrittsgrund, `GET /klassen/{guid}/stufen`, Klassenstufe beim Anlegen einer Klasse (`klassenlehrplan`); Einteilung von _TEST_Schueler in TEST_A1a aufgezeichnet (#36) |
| 0.6.0 | 2026-11-25 | `POST /klassen`: Schul- und Externes Schulklassendossier anlegen (Vorlage je Standort, Schuljahr, Beginn/Ende, externe Schule); Klassendossiers und Klasseneinteilung in CMI erkundet (#36) |
| 0.5.0 | 2026-11-25 | Dokument-Upload in beliebigen Ordner/Unterordner: Zielordner per Pfad oder `ordner_guid`, fehlende Ordner nur mit `ordner_anlegen=true`, Felder Autor, Thema, Eingangs-/Ausgangsdatum; Ablage in CMI erkundet (#32) |
| 0.4.0 | 2026-11-25 | Erstellen wie bei Escola: `POST /kontakte`, `PATCH /kontakte/{guid}`, `POST /schueler`, `POST /mitarbeitende`; Dossier verknüpft die Person über `person`, Bemerkung, Personaldossier-Vorlage je Standort; Kontakt mit `geschlecht`, `rufname` (#30) |
| 0.3.0 | 2026-11-25 | Kontakt-Sync mit allen Feldern der CMI-Oberfläche (Titel, Briefanrede, Funktion, Fax, Homepage, Unternehmens-ID, Subjektart, Kategorien), Felder leeren, mehrere Adressen nach Adressart mit Land, Kategorie und Gültigkeit; Schreibweise aus Test am Kontakt _TEST (#27) |
| 0.2.0 | 2026-11-25 | Kontakt vollständig lesen (`/kontakte/{guid}/vollstaendig`, `/adressen`, `/dossiers`), Schalter `CMI_SCHUETZENSWERT`; Erkundung im CMI der Sek Bülach (`ERKUNDUNG.md`) (#25) |
| 0.1.0 | 2026-11-25 | Erste Fassung nach Swagger des CMI-Connectors: Kontakte synchronisieren, Schüler-/Personaldossier, Klassen einteilen/umteilen, Dokumente hochladen; Probelauf, Kontrolle nach dem Schreiben; Tests gegen nachgebautes CMI (#23) |
