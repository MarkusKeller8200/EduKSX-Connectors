# SL-Planer-API

Lesender Zugriff auf den **SL-Planer** (Seabird AG): Ressourcen der Schule, Einheiten, Pensenplanung
(Zuweisung der Lektionen und Aufgaben an Personen), Pensen und – geschützt – Personaldossier/MAB.
Genutzt von IDA, CONNECT und weiteren EduKSX-Modulen, z. B. um Lehrpersonen Klassen und Fächern zuzuordnen
(Abgleich mit Escola) oder Anstellungen weiterzuverarbeiten.

Grundlage: «SL-Planer API-Dokumentation», Seabird AG, 18.2.2026, Abschnitte 5.1.3–5.6.
Der SL-Planer bietet nur lesende Endpunkte an; **diese API schreibt nie** (der Client verweigert alles ausser GET).

## Stand

Version 0.3.1 – Gerüst nach Dokumentation, **noch nicht live geprüft** (kein Zugang). Tests laufen gegen einen
nachgebauten SL-Planer mit den Beispielen aus der Doku (erfundene Personen).

### ZU PRÜFEN (mit Seabird bzw. Kapitel 1–5.1.2 der Doku)

| Punkt | Annahme in 0.1.0 |
|---|---|
| Basis-URL | frei konfigurierbar (`SLPLANER_BASE_URL`) |
| Anmeldung | Header `Authorization: Bearer <Token>` (`SLPLANER_TOKEN`, `SLPLANER_AUTH_SCHEMA`) |
| Schuljahr | Abfrageparameter `sj` (z. B. `2025/26`), wird unverändert weitergegeben |
| Paginierung | reine Liste, `{data, next}`, `{data, links.next}` oder `{data, meta.current_page/last_page}` (`page`) |
| Endpunkte der Bereiche | nur `/klassenlektionen` und `/betreuung` belegt; übrige wie der `typ` im Pensum benannt |
| Personen (5.1.1) | Felder unbekannt, werden unverändert durchgereicht |
| `/pfiles_by_local_user/mab/{…}` | erwartet vermutlich die `local_user_id`, nicht die `person_id` |
| Rate-Limits, Fehlerformat | unbekannt |

## Endpunkte

🔓 lesen · 🔑 nur mit eigenem Schalter und API-Key · ⏳ vorbereitet. Listen mit `?format=csv` (Semikolon, UTF-8 mit BOM).
Wo sinnvoll `?sj=2025/26`.

| Endpunkt | Zugriff | SL-Planer | Inhalt |
|---|---|---|---|
| `GET /api/v1/status` | 🔓 | – | Version, eingerichtet ja/nein, Schalter, Anzahl Aufrufe |
| `GET /api/v1/resource-types` | 🔓 | `/ressourcentypen` | Ressourcen der Schule mit Soll/Ist und berechnetem `einh_rest` (Soll − Ist, negativ = überplant) |
| `GET /api/v1/resource-types/{id}` | 🔓 | `/ressourcentypen/{id}` | einzelner Ressourcentyp |
| `GET /api/v1/units`, `/api/v1/units/{id}` | 🔓 | `/einheiten` | Einheiten (VZE, WL, Stunden …) |
| `GET /api/v1/persons`, `/api/v1/persons/{id}` | 🔓 | `/personen` | Personen |
| `GET /api/v1/planning/{area}` | 🔓 | `/{bereich}` | Aufgaben inkl. `zuweisung[]`; CSV: eine Zeile pro Zuweisung |
| `GET /api/v1/planning/{area}/{id}` | 🔓 | `/{bereich}/{id}` | einzelne Aufgabe |
| `GET /api/v1/workloads` | 🔓 | `/pensen` | Pensen ab Freigabe zur Anstellung; CSV: Übersicht pro Person (BG, WL, Arbeitszeit Soll/Ist, Stunden je Gruppe) |
| `GET /api/v1/workloads/{id}` | 🔓 | `/pensen/{id}` | Pensum einer Person |
| `GET /api/v1/appraisals` | 🔑 | `/pfiles/mab` | Mitarbeiterbeurteilungen eines Schuljahres (Übersicht) |
| `GET /api/v1/appraisals/{id}` | 🔑 | `/pfiles/mab/{id}` | eine Beurteilung, **ohne** PDF |
| `GET /api/v1/appraisals/{id}/pdf` | 🔑 | `/pfiles/mab/{id}` | PDF der Beurteilung |
| `GET /api/v1/persons/{id}/appraisals` | 🔑 | `/pfiles_by_person/mab/{id}` bzw. mit `alle_schuljahre=true` `/pfiles_by_local_user/mab/{id}` | Beurteilungen einer Person |
| `GET /api/v1/persons/{id}/documents` | 🔑 | `/pfiles_by_person/{id}` | freigegebene Dokumente einer Person |
| `GET /api/v1/documents/{id}`, `/api/v1/documents/{id}/pdf` | 🔑 | `/pfiles/{id}` | einzelnes Dokument bzw. sein PDF |

Bereiche (`{bereich}`): `klassenlektionen`, `weitere_wl`, `sonderpaedagogik`, `klassenassistenz`, `betreuung`,
`weitere_anstellungen`, `aufgaben_klp`, `aemter`, `weiterer_berufsauftrag`.

Nicht angeboten: Pensenumfrage, Stellvertretung (keine Schnittstelle laut Seabird), Stundenplanung (in Entwicklung),
Import von Betreuungsangeboten und SuS-Zahlen Tagesstrukturen (5.5.1/5.5.2 – das sind Importformate, die der
SL-Planer bei anderen Systemen abholt; eigenes Issue, falls gewünscht).

## Schutz

- `SLPLANER_API_KEY`: jeder Aufruf braucht den Header `X-API-Key`.
- Mitarbeiterbeurteilungen und Personaldossier sind besonders schützenswert: nur mit `SLPLANER_PERSONALDOSSIER=1`
  **und** gesetztem API-Key, sonst `403` – der SL-Planer wird dann gar nicht gefragt. PDFs nur über eigene `/pdf`-Endpunkte.
- Token nur in `.env`, nie im Repo oder in Protokollen.

## Fehler

`401` Token bzw. X-API-Key falsch · `403` Personaldossier aus oder kein API-Key · `404` im SL-Planer nicht gefunden ·
`422` unbekannter Bereich · `501` SL-Planer nicht eingerichtet (Basis-URL/Token fehlen).

## Beispiele

```bash
curl -H "X-API-Key: $KEY" "http://localhost:8081/api/v1/resource-types?sj=2025/26"
curl -H "X-API-Key: $KEY" "http://localhost:8081/api/v1/planning/klassenlektionen?sj=2025/26&format=csv" -o klassenlektionen.csv
curl -H "X-API-Key: $KEY" "http://localhost:8081/api/v1/workloads?format=csv" -o pensen.csv
```

## Lokal starten

```bash
cd apis/slplaner
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env    # Basis-URL und Token eintragen
set -a; source .env; set +a
uvicorn slplaner_api.app:app --port 8081 --no-access-log
pytest -q
```

## Verwendete Aufrufe des SL-Planers

Nur `GET`: `/ressourcentypen`, `/einheiten`, `/personen`, `/{bereich}`, `/pensen`, `/pfiles/mab`, `/pfiles/mab/{id}`,
`/pfiles_by_person/mab/{id}`, `/pfiles_by_local_user/mab/{id}`, `/pfiles_by_person/{id}`, `/pfiles/{id}` (je mit `/{id}`).

## Versionen

| Version | Datum | Änderung |
|---|---|---|
| 0.4.0 | 2026-12-23 | Anmeldung über die Weboberfläche für den öffentlichen Dienst (`slplaner_api/web.py`); in einer Sitzung gelten nur deren Zugang und Rechte (#317) |
| 0.3.1 | 2026-12-22 | Aufrufe an das Fremdsystem nur noch an öffentliche HTTPS-Ziele (`shared/ausgehend.py`, Ausnahmen mit `CONNECTORS_INTERNE_ZIELE`, #298); gilt auch für den `next`-Link |
| 0.3.0 | 2026-12-17 | **Bruch (Vertrag 2.0, #250):** alle 18 Endpunkte heissen englisch und liegen unter `/api/v1/…` (Zuordnung alt → neu: `docs/PFADE-ZUORDNUNG-2026-12.md`); alte Pfade liefern 404; Feldnamen unverändert; Endpunkt-IDs aus dem Pfad ändern sich mit |
| 0.2.0 | 2026-11-27 | Plugin-Beschreibung für Testplattform und Intranet: `GET /plugin.json`, Beschriftungen für alle Endpunkte, `api.json` → `plugin` (#42, #46) |
| 0.1.0 | 2026-11-16 | Erste Fassung nach SL-Planer API-Dokumentation 18.2.2026: Ressourcen, Einheiten, Personen, Pensenplanung, Pensen, Personaldossier/MAB (geschützt); CSV-Ausgabe; Tests gegen nachgebauten SL-Planer |
