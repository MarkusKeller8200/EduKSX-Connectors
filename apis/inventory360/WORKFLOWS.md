# Inventory360-API – Workflows

Status: ✅ umgesetzt und live geprüft · ⚠️ umgesetzt, nicht live geprüft · ❌ offen

| Nr | Geschäftsfall | Status | Aufrufe |
|---|---|---|---|
| IN-1 | Verbindung und Rechte prüfen | ⚠️ | `GET /status`, `POST /zugang` |
| IN-2 | Gerät nach Inventarnummer | ⚠️ | `GET /hardware/{inventorynumber}` |
| IN-3 | Inventar durchsuchen | ⚠️ | `GET /hardware?search=…&per_page=…` |

## Testdaten und Aufräumen

Lesend zuerst, dann Probelauf (`?probelauf=true`), dann schreiben, zurücksetzen und erneut lesen. Nur Testobjekte
bzw. erfundene Daten verwenden.
