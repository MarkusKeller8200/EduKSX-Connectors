# EduKSX-Connectors

Schnittstellen (APIs) der Sekundarschule Bülach zu Fremdsystemen. Jede API ist ein eigenständiger
Dienst in `apis/<system>/` mit eigenen Abhängigkeiten, Tests, Version und Doku. Genutzt werden sie von
IDA, CONNECT und weiteren EduKSX-Modulen über HTTP.

**Umgang mit Daten:** Es ist nicht vorgesehen, dass die Connectors Personendaten speichern; sie führen einzelne Aufrufe
an den Fremdsystemen aus und geben das Ergebnis zurück. Testvorlagen und das Archiv `_old/` enthalten nur Testdaten (erfunden oder
pseudonymisiert); getestet wird nie mit echten Daten. Zugangsdaten gehören nie ins Repo (nur `.env.example`).

## APIs

| Ordner | System | Version | Stand | Doku |
|---|---|---|---|---|
| [`apis/escola`](apis/escola) | Escola (sekbuelach.ch) – Stammdaten, Stundenplan, Schüler:innen, Personen, Rollen, Fächer-Zuteilung, Bezugspersonen, Schuljahr vorbereiten, Zeugnisse, Dokumente, Absenzen, App-Status, Klassenlisten für EduKSX-Registry | 2.5.0 | Login mit 2FA live bestätigt, Lesen live geprüft; Schreib-Testläufe offen | [README](apis/escola/README.md) · [Workflows](apis/escola/WORKFLOWS.md) |
| [`apis/slplaner`](apis/slplaner) | SL-Planer (Seabird AG) – Ressourcen, Einheiten, Pensenplanung, Pensen, Personaldossier/MAB (nur lesen) | 0.4.0 | nach Doku 18.2.2026 gebaut, noch nicht live geprüft | [README](apis/slplaner/README.md) · [Workflows](apis/slplaner/WORKFLOWS.md) |
| [`apis/cmi`](apis/cmi) | CMI (CM Informatik, CMI Schule) – Kontakte synchronisieren und vollständig lesen, Schüler-/Personaldossiers, Klassenzuteilung, Schuljahreswechsel planen, Klassen/SuS/Mitarbeitende gesammelt lesen, Dokumente hochladen | 0.13.0 | nach Swagger des CMI-Connectors gebaut, noch nicht live geprüft | [README](apis/cmi/README.md) · [Workflows](apis/cmi/WORKFLOWS.md) |
| [`apis/deepsign`](apis/deepsign) | Deepsign (DeepCloud) – PDFs fortgeschritten signieren lassen (AES, ZertES): anlegen mit Unterzeichnenden, starten, Status, erinnern, zurückziehen, signiertes PDF, löschen, Webhook; dazu alle übrigen Endpunkte des Intranet-Plugins direkt | 0.6.0 | nach öffentlicher Doku gebaut, noch nicht live geprüft | [README](apis/deepsign/README.md) · [Workflows](apis/deepsign/WORKFLOWS.md) |
| [`apis/clicktime`](apis/clicktime) | ClickTime (Zeiterfassung, API V3) – Mitarbeitende, Buchungen, Salden, Genehmigungen, Projekte, Aufträge (52 Endpunkte, aus dem Intranet-Plugin 0.16) | 0.3.0 | Durchreiche, nicht über den Connector live geprüft | [README](apis/clicktime/README.md) · [Workflows](apis/clicktime/WORKFLOWS.md) |
| [`apis/entra`](apis/entra) | Microsoft Entra ID (Graph) – Organisation, Benutzer, Gruppen, Mitglied hinzufügen (aus dem Intranet-Plugin 1.0) | 0.4.1 | Durchreiche, nicht live geprüft | [README](apis/entra/README.md) · [Workflows](apis/entra/WORKFLOWS.md) |
| [`apis/jamf`](apis/jamf) | Jamf Pro – iPads und Macs, Gerät zuweisen, Inventar aktualisieren (aus dem Intranet-Plugin 1.0) | 0.3.0 | Durchreiche, nicht live geprüft | [README](apis/jamf/README.md) · [Workflows](apis/jamf/WORKFLOWS.md) |
| [`apis/inventory360`](apis/inventory360) | Inventory360 (API 2.0) – Hardware, Software, Lizenzen, Verträge, Standorte, Personen (41 Endpunkte, aus dem Intranet-Plugin 1.1) | 0.3.0 | Durchreiche, nicht live geprüft | [README](apis/inventory360/README.md) · [Workflows](apis/inventory360/WORKFLOWS.md) |
| [`apis/epost`](apis/epost) | ePost / KLARA (Post) – Versandstatus, Identitätsabgleich, Briefkasten, ePost Sign; Versand gesperrt (aus dem Intranet-Prototyp 0.3) | 0.3.0 | Durchreiche, Vorgabe Testumgebung, nicht live geprüft | [README](apis/epost/README.md) · [Workflows](apis/epost/WORKFLOWS.md) |
| [`apis/lmvz`](apis/lmvz) | LMVZ (inoffiziell) – Webshop und LMVZ Digital (aus dem Intranet-Plugin 0.2) | 0.3.0 | Durchreiche aus einer Aufzeichnung, nicht live geprüft | [README](apis/lmvz/README.md) · [Workflows](apis/lmvz/WORKFLOWS.md) |
| [`apis/ida`](apis/ida) | IDA (Lizenz- und Geräteportal) – Personen, Geräte, Lizenzen | 0.1.0 | vorbereitet, IDA hat noch keine Schnittstelle | [README](apis/ida/README.md) · [Workflows](apis/ida/WORKFLOWS.md) |
| [`apis/glossary`](apis/glossary) | EduKSX-Glossary – Begriffe und Abkürzungen suchen, Vorschläge | 0.2.0 | Durchreiche, Lesen live geprüft | [README](apis/glossary/README.md) · [Workflows](apis/glossary/WORKFLOWS.md) |
| [`apis/confluence`](apis/confluence) | Confluence (Atlassian) – Seiten, Anhänge, Suche und Gruppen des ICT-Wikis | 0.2.0 | Durchreiche, nicht live geprüft | [README](apis/confluence/README.md) · [Workflows](apis/confluence/WORKFLOWS.md) |
| [`apis/sbb`](apis/sbb) | SBB und öffentlicher Verkehr – Haltestellen, Verbindungen, Abfahrten, offene Daten der SBB | 0.2.0 | Durchreiche, live geprüft | [README](apis/sbb/README.md) · [Workflows](apis/sbb/WORKFLOWS.md) |
| [`apis/geoadmin`](apis/geoadmin) | GeoAdmin (Bund) – Adressen, Orte, Gemeinden, Höhen | 0.2.0 | Durchreiche, live geprüft | [README](apis/geoadmin/README.md) · [Workflows](apis/geoadmin/WORKFLOWS.md) |
| [`apis/schulferien`](apis/schulferien) | OpenHolidays – Schulferien und Feiertage je Kanton | 0.2.0 | Durchreiche, live geprüft | [README](apis/schulferien/README.md) · [Workflows](apis/schulferien/WORKFLOWS.md) |

**Öffentlicher Service:** [`server/dienst`](server/dienst) – Anmeldung mit dem eigenen Konto, Sitzungstoken, einheitliche
Basisdienste und alle Endpunkte jeder API, ohne Speicherung ([Anleitung](docs/OEFFENTLICHER-SERVICE.md) ·
[Konzept](docs/KONZEPT-OEFFENTLICHER-SERVICE.md)). Der öffentliche Betrieb ist noch ausgeschaltet.

Neue APIs entstehen aus [`apis/_vorlage`](apis/_vorlage). Durchreiche-APIs zu Fremdsystemen mit vielen gleichartigen
Endpunkten (wie die Intranet-Plugins) nutzen den Baukasten [`shared/fremd_api.py`](shared/fremd_api.py).

- **Workflows aller Systeme:** [docs/workflows.md](docs/workflows.md) – erweiterbare Liste der Geschäftsfälle
- **Workflows aus Sicht Escola:** [docs/workflows-escola.md](docs/workflows-escola.md) – Aufwand heute, Automatisierung, Wünsche an Escola (zum Teilen mit dem Anbieter)
- **Testplattform:** [`testplattform/`](testplattform) – eine Webseite für alle APIs, je API eine Testseite aus
  ihrer Plugin-Beschreibung (`GET /plugin.json`); Start mit `start-testplattform.command` / `.bat`. Dieselbe
  Beschreibung übernimmt das Intranet als Plugin. Der Doppelklick startet alle APIs mit; die Oberfläche gibt es auch
  auf [GitHub Pages](https://markuskeller8200.github.io/EduKSX-Connectors/) (APIs laufen trotzdem lokal). Escola behält zusätzlich `/testseite` (Workflows)
- **Einsatz in Webanwendungen:** [docs/betrieb-webanwendung.md](docs/betrieb-webanwendung.md) – die APIs laufen als
  Server-Dienst (z. B. Docker), Webanwendungen rufen sie per HTTP auf
- **Archiv:** [`_old/`](_old) – Stände vor dem Umzug ins Repo (nur zum Nachschlagen)

## Aufbau

```
apis/<system>/        eine API = ein Dienst (Python/FastAPI), eigene requirements, Tests, README, WORKFLOWS
apis/_vorlage/        Gerüst für die nächste API
shared/               gemeinsame Bausteine (Plugin-Beschreibung plugin_export.py)
testplattform/        Webseite zum Testen aller APIs (Plugins)
docs/                 Architektur, Konventionen, Betrieb, Workflow-Übersicht
_old/                 Archiv (frühere Kopien, nicht mehr pflegen)
.github/workflows/    Tests aller APIs bei jedem Push
```

## Gemeinsame Regeln

Siehe [docs/konventionen.md](docs/konventionen.md) – kurz:
- Lesen ist immer erlaubt, **Schreiben** nur mit Schalter (`<SYSTEM>_SCHREIBEN=1`) und API-Key.
- Jeder schreibende Aufruf kennt `?probelauf=true` und prüft nach dem Schreiben, ob das Fremdsystem übernommen hat.
- Fehler: `400` ungültige Eingabe · `403` Schreiben aus/kein Key · `404` nicht gefunden · `409` Konflikt
  (z. B. schon vergeben, Fremdsystem hat nicht übernommen) mit Liste der Betroffenen.
- Endpunktpfade englisch unter `/api/v1/` (Vertrag 2.0, `docs/PFADE-ZUORDNUNG-2026-12.md`), Feldnamen wie im Fremdsystem, IDs immer die des Fremdsystems.
- Tests laufen ohne Netzwerk gegen gekürzte, pseudonymisierte Antworten des Fremdsystems.

## Lokal in Docker starten (alle Systeme)

`start-docker.bat` (Windows) bzw. `start-docker.command` (macOS, Linux) baut den Connector-Service als Docker-Image,
startet ihn und öffnet <http://localhost:8096>. `docker-aktualisieren.bat` bzw. `.command` holt zuerst den neusten Stand
von `main` und ersetzt den Container. Einheitlicher Einstieg für Werkzeuge: `docker/lokal.sh`. Einzelheiten: [docs/OEFFENTLICHER-SERVICE.md](docs/OEFFENTLICHER-SERVICE.md#mit-docker).

## Lokal starten (Beispiel Escola)

Einfachster Weg: Repo auschecken und die Startdatei doppelklicken.

| System | Datei |
|---|---|
| Windows | `start-escola.bat` |
| macOS | `start-escola.command` (beim ersten Mal: Rechtsklick → Öffnen) |
| Linux | `./start-escola.command` |

Voraussetzung ist Python 3.12 oder neuer. Beim ersten Start richtet das Skript `apis/escola/.venv`
ein, installiert die Pakete und legt `apis/escola/.env` an. Dabei fragt es, ob Schreiben erlaubt
sein soll, und nach dem Port. Es erzeugt einen API-Key und zeigt ihn an. Danach öffnen sich Login
und Testseite im Browser. Beenden mit Ctrl+C bzw. Fenster schliessen.

`.env` neu erstellen: Datei löschen und erneut starten. Ohne Browser: `start-escola.command --ohne-browser`.

Von Hand:

```bash
cd apis/escola
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python start_lokal.py        # liest .env selbst
pytest -q
```
