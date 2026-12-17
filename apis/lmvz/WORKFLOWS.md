# LMVZ-API – Workflows

Status: ✅ umgesetzt und live geprüft · ⚠️ umgesetzt, nicht live geprüft · ❌ offen

| Nr | Geschäftsfall | Status | Aufrufe |
|---|---|---|---|
| LM-1 | Artikel nachschlagen | ⚠️ | `GET /api/v1/shop/articles/{series}/{article}` |
| LM-2 | Lizenzübersicht der Schule | ⚠️ | `POST /api/v1/digital/school/{orgId}/licenses/{view}` |
| LM-3 | Benutzer und Gruppen | ⚠️ | `GET /api/v1/digital/school/{orgId}/users`, `POST /api/v1/digital/groups` |

## Testdaten und Aufräumen

Lesend zuerst, dann Probelauf (`?probelauf=true`), dann schreiben, zurücksetzen und erneut lesen. Nur Testobjekte
bzw. erfundene Daten verwenden.
