# Entra-API – Workflows

Status: ✅ umgesetzt und live geprüft · ⚠️ umgesetzt, nicht live geprüft · ❌ offen

| Nr | Geschäftsfall | Status | Aufrufe |
|---|---|---|---|
| EN-1 | Verbindung prüfen | ⚠️ | `GET /api/v1/status`, `GET /api/v1/organization` |
| EN-2 | Person nachschlagen | ⚠️ | `GET /api/v1/users?$filter=…`, `GET /api/v1/users/{id}` |
| EN-3 | Person zu Gruppe hinzufügen | ⚠️ | `POST /api/v1/groups/{id}/members?probelauf=true`, dann ohne Probelauf, `GET /api/v1/groups/{id}/members` |

## Testdaten und Aufräumen

Lesend zuerst, dann Probelauf (`?probelauf=true`), dann schreiben, zurücksetzen und erneut lesen. Nur Testobjekte
bzw. erfundene Daten verwenden.
