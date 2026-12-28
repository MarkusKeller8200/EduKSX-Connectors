# CMI-API – Workflows

Stand API: 0.1.0 · erste Fassung 25.11.2026. Übersicht aller Systeme: [docs/workflows.md](../../docs/workflows.md).

**Status:** ✅ mit der API vollständig möglich · ⚠️ teilweise · ❌ fehlt noch · 💡 neu, noch nicht geprüft
**Live:** 🧪 noch nicht live getestet · ✔️ live getestet (Datum)

| Nr | Workflow | Status | Live | Offen |
|---|---|---|---|---|
| WF-20 | Überführung nach CMI (CMI-Seite) | ⚠️ | 🧪 | Zugang CMI; Absenzen/Verhalten/Prüfungen; Schuljahresdossier |
| WF-23 | Kontakte aus Escola nach CMI synchronisieren | ✅ | 🧪 | Zugang CMI, TentaQl |
| WF-24 | Schüler- bzw. Personaldossier eröffnen | ✅ | 🧪 | Dossiervorlagen, Typnamen |
| WF-25 | Klasseneinteilung und Klassenwechsel in CMI nachführen | ⚠️ | 🧪 | Modell der Klassenzuteilung in CMI Schule |
| WF-26 | Dokumente (z. B. Zeugnisse) ins Dossier ablegen | ✅ | 🧪 | Dateiformat beim Anlegen, Ordnerstruktur |
| WF-27 | Zeugnisse aus Escola in die Lernendendossiers ablegen | ✅ | 🧪 | Live-Test CMI; Automatik (Zeitplan) |

Testdaten: nur erfundene Personen (z. B. «Muster Lea», fremdkey `test-…`) und eine Testklasse; Schlüssel und
Titel mit «TEST» beginnen lassen. Die API löscht nicht – Testobjekte in CMI von Hand inaktiv setzen bzw. entfernen.

## WF-20 Überführung nach CMI (CMI-Seite)

**Ziel:** Escola-Daten ins zentrale Dossier: Stammdaten, Klassenzuteilung, Dokumente (siehe
[Escola WF-20](../escola/WORKFLOWS.md#wf-20-überführung-nach-cmi)).

**Schritte**
1. Escola lesen (`apis/escola`: `/api/v1/students`, `/api/v1/class-lists`, `/api/v1/students/{id}/guardians`).
2. WF-23 Kontakte (SuS und Eltern) synchronisieren, `fremdkey` = Escola-ID.
3. WF-24 fehlende Schülerdossiers eröffnen.
4. WF-25 Klassenzuteilungen nachführen.
5. WF-26 Dokumente ablegen (mindestens Semesterende: Zeugnisse).

**Lücken:** L1 Absenzen, Verhalten, Prüfungsresultate (Escola #9) · L2 Schuljahresdossier als PDF · L3 Eltern als
Beteiligte am Schülerdossier (Beteiligungsmodell ZU PRÜFEN).

## WF-23 Kontakte aus Escola nach CMI synchronisieren

1. `POST /api/v1/contacts/sync?probelauf=true` mit den Personen (fremdkey = Escola-ID) – Plan ansehen.
2. Ohne Probelauf ausführen; `vollstaendig: true` prüfen, bei `409` die `schritte` ansehen.
3. Wiederholen ist gefahrlos: unveränderte Kontakte lösen keinen Schreibaufruf aus.

## WF-24 Schüler- bzw. Personaldossier eröffnen

1. Kontakt muss bestehen (WF-23).
2. `POST /api/v1/dossiers/students?probelauf=true` bzw. `/api/v1/dossiers/staff` mit `fremdkey` und `beginn`.
3. Ausführen; ein zweiter Versuch meldet `409` mit dem bestehenden Dossier.

## WF-25 Klasseneinteilung und Klassenwechsel in CMI nachführen

1. `GET /api/v1/classes` – Titel der Klassendossiers mit Escola vergleichen.
2. `POST /api/v1/classes/assign?probelauf=true` mit `ab` und den Zuteilungen; Aktionen prüfen.
3. Ausführen; Kontrolle über `GET /api/v1/students/{foreign_key}/classes`.

Ein Klassenwechsel im Schuljahr ändert nur die Klassenzuteilungen (wie «Klassenumteilung» in CMI); offene
Zeugnisse überträgt die API nicht.

**Lücke:** Zugriff der offiziellen API auf Schullaufbahn und Klassenzuteilung (bis dahin `501`).

### Schuljahreswechsel planen

1. In CMI müssen Zielschuljahr, Sammelklassendossier und für das Einplanen die künftigen Klassen mit Klassenstufe bestehen.
2. `POST /api/v1/classes/plan?probelauf=true` mit `schuljahr`, `ab` und den Planungen; Aktionen prüfen.
3. Ausführen, zuerst mit einem Testdossier. Kontrolle in CMI: Lernendendossier → Zuteilungen → Schuljahreswechsel.

### Klassen und Personen für ein anderes System lesen

1. `GET /api/v1/classes/overview`: Klassen des laufenden Schuljahres auswählen.
2. `GET /api/v1/students?klasse=…` je gewählte Klasse, ohne `klasse` für alle. Weiterlesen, bis `naechster_skip` leer ist.
3. `GET /api/v1/employees` für die Mitarbeitenden, gleich weiterlesen.

## WF-26 Dokumente ins Dossier ablegen

1. Dossier finden: `GET /api/v1/dossiers?art=schueler&fremdkey=…`.
2. `POST /api/v1/dossiers/{guid}/documents?probelauf=true` mit Datei, Ordnerpfad und Schlüssel.
3. Ausführen; `vollstaendig` heisst: Titel, Dossier und Inhalt (SHA-256) stimmen.

## WF-27 Zeugnisse aus Escola in die Lernendendossiers ablegen

Zeitpunkt: Semesterende, nachdem die Lehrpersonen die Zeugnisse in Escola definitiv ausgedruckt haben.

1. Escola-API: `GET /api/v1/classes/{id}/report-cards?schuljahr=2026/27&titel=Zeugnis 1. Semester&nur_definitiv=true`
   (je SuS das neueste definitive Zeugnis; Schalter `ESCOLA_ZEUGNISSE=1`).
2. Je Zeile das PDF holen: `GET /api/v1/students/{schueler_id}/report-cards/{id}/pdf`.
3. CMI-API: `POST /api/v1/report-cards?probelauf=true` mit allen PDFs und `zuordnung` (Datei → fremdkey = Escola-ID wie in
   WF-23), `schuljahr`, `semester` (aus dem Titel «… 1. Semester»). Plan prüfen.
4. Ausführen; bereits abgelegte Zeugnisse erscheinen als `vorhanden`, ein erneuter Lauf ist gefahrlos.

Fehlt einer Schülerin noch das definitive Zeugnis, fehlt sie in Schritt 1 – Liste mit der Klassenliste vergleichen.
