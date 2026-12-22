# shared

Bausteine, die mehrere APIs bzw. die Testplattform brauchen.

| Datei | Inhalt |
|---|---|
| `fremd_api.py` | Baukasten für Durchreiche-APIs zu Fremdsystemen (übernommene Intranet-Plugins, 11.12.2026): Endpunkt-Tabelle `endpunkte.json` → FastAPI-Routen mit englischen Pfaden unter `/api/v1/`, Beschreibung (#42), Anmeldung (Client Credentials, Password-Grant, Kopfzeile), Schalter `SCHREIBEN`/`LOESCHEN`, Probelauf, Protokoll ohne Personendaten. Braucht FastAPI und httpx |
| `fremd_testhilfe.py` | Nachgebautes Fremdsystem und gemeinsame Prüfungen für die Tests dieser APIs |
| `zugang.py` | Gemeinsame Prüfung des API-Keys (`X-API-Key`) für alle APIs und den Connector-Server, Schlüsselpflicht auf dem Server (#239). Nur Standardbibliothek |
| `ausgehend.py` | Schutz der ausgehenden Aufrufe (#298): nur HTTPS an öffentliche Adressen, gegen DNS-Rebinding; Ausnahmen mit `CONNECTORS_INTERNE_ZIELE`. Braucht httpx |
| `plugin_export.py` | Plugin-Beschreibung einer API aus OpenAPI + `api.json` (Format `plugin.json` des Intranets), Prüfung, `GET /plugin.json` (#42) |

Nur Standardbibliothek. Die APIs binden `plugin_export` ein, wenn der Ordner vorhanden ist (lokal, CI); im
Docker-Image einer einzelnen API fehlt er – dann erzeugt die Testplattform die Beschreibung aus `/openapi.json`.
Tests: `tests/` (läuft in `python3 pruefen.py`).
