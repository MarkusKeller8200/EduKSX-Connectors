# Jamf-API – Workflows

Status: ✅ umgesetzt und live geprüft · ⚠️ umgesetzt, nicht live geprüft · ❌ offen

| Nr | Geschäftsfall | Status | Aufrufe |
|---|---|---|---|
| JA-1 | Geräte einer Person | ⚠️ | `GET /mobilgeraete?filter=emailAddress==…` |
| JA-2 | Gerät einer Person zuweisen | ⚠️ | `PATCH /mobilgeraete/{id}?probelauf=true`, dann ohne Probelauf, `GET /mobilgeraete/{id}` |
| JA-3 | Inventar aktualisieren | ⚠️ | `POST /mdm-befehle` mit `DEVICE_INFORMATION` |

## Testdaten und Aufräumen

Lesend zuerst, dann Probelauf (`?probelauf=true`), dann schreiben, zurücksetzen und erneut lesen. Nur Testobjekte
bzw. erfundene Daten verwenden.
