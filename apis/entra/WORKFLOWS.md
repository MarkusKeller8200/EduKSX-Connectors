# Entra-API – Workflows

Status: ✅ umgesetzt und live geprüft · ⚠️ umgesetzt, nicht live geprüft · ❌ offen

| Nr | Geschäftsfall | Status | Aufrufe |
|---|---|---|---|
| EN-1 | Verbindung prüfen | ⚠️ | `GET /status`, `GET /organisation` |
| EN-2 | Person nachschlagen | ⚠️ | `GET /benutzer?$filter=…`, `GET /benutzer/{id}` |
| EN-3 | Person zu Gruppe hinzufügen | ⚠️ | `POST /gruppen/{id}/mitglieder?probelauf=true`, dann ohne Probelauf, `GET /gruppen/{id}/mitglieder` |

## Testdaten und Aufräumen

Lesend zuerst, dann Probelauf (`?probelauf=true`), dann schreiben, zurücksetzen und erneut lesen. Nur Testobjekte
bzw. erfundene Daten verwenden.
