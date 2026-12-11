# ePost-API – Workflows

Status: ✅ umgesetzt und live geprüft · ⚠️ umgesetzt, nicht live geprüft · ❌ offen

| Nr | Geschäftsfall | Status | Aufrufe |
|---|---|---|---|
| EP-1 | Verbindung prüfen | ⚠️ | `GET /status`, `GET /briefe/posteingang/anzahl` |
| EP-2 | Versandstatus verfolgen | ⚠️ | `GET /versand/monitoring`, `GET /versand/{delivery_id}/status` |
| EP-3 | Elternbrief versenden | ❌ | `POST /versand` (gesperrt bis Vertrag und Freigabe) |

## Testdaten und Aufräumen

Lesend zuerst, dann Probelauf (`?probelauf=true`), dann schreiben, zurücksetzen und erneut lesen. Nur Testobjekte
bzw. erfundene Daten verwenden.
