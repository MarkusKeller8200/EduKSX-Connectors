# ePost-API – Workflows

Status: ✅ umgesetzt und live geprüft · ⚠️ umgesetzt, nicht live geprüft · ❌ offen

| Nr | Geschäftsfall | Status | Aufrufe |
|---|---|---|---|
| EP-1 | Verbindung prüfen | ⚠️ | `GET /api/v1/status`, `GET /api/v1/letters/inbox/count` |
| EP-2 | Versandstatus verfolgen | ⚠️ | `GET /api/v1/delivery/monitoring`, `GET /api/v1/delivery/{delivery_id}/status` |
| EP-3 | Elternbrief versenden | ❌ | `POST /api/v1/delivery` (gesperrt bis Vertrag und Freigabe) |

## Testdaten und Aufräumen

Lesend zuerst, dann Probelauf (`?probelauf=true`), dann schreiben, zurücksetzen und erneut lesen. Nur Testobjekte
bzw. erfundene Daten verwenden.
