# Inventory360-API – Workflows

Status: ✅ umgesetzt und live geprüft · ⚠️ umgesetzt, nicht live geprüft · ❌ offen

| Nr | Geschäftsfall | Status | Aufrufe |
|---|---|---|---|
| IN-1 | Verbindung und Rechte prüfen | ⚠️ | `GET /api/v1/status`, `POST /api/v1/access` |
| IN-2 | Gerät nach Inventarnummer | ⚠️ | `GET /api/v1/hardware/{inventorynumber}` |
| IN-3 | Inventar durchsuchen | ⚠️ | `GET /api/v1/hardware?search=…&per_page=…` |

## Testdaten und Aufräumen

Lesend zuerst, dann Probelauf (`?probelauf=true`), dann schreiben, zurücksetzen und erneut lesen. Nur Testobjekte
bzw. erfundene Daten verwenden.
