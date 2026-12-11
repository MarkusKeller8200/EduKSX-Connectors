# LMVZ-API – Workflows

Status: ✅ umgesetzt und live geprüft · ⚠️ umgesetzt, nicht live geprüft · ❌ offen

| Nr | Geschäftsfall | Status | Aufrufe |
|---|---|---|---|
| LM-1 | Artikel nachschlagen | ⚠️ | `GET /shop/artikel/{reihe}/{artikel}` |
| LM-2 | Lizenzübersicht der Schule | ⚠️ | `POST /digital/schule/{orgId}/lizenzen/{view}` |
| LM-3 | Benutzer und Gruppen | ⚠️ | `GET /digital/schule/{orgId}/benutzer`, `POST /digital/gruppen` |

## Testdaten und Aufräumen

Lesend zuerst, dann Probelauf (`?probelauf=true`), dann schreiben, zurücksetzen und erneut lesen. Nur Testobjekte
bzw. erfundene Daten verwenden.
