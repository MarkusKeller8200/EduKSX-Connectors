# Jamf-API – Workflows

Status: ✅ umgesetzt und live geprüft · ⚠️ umgesetzt, nicht live geprüft · ❌ offen

| Nr | Geschäftsfall | Status | Aufrufe |
|---|---|---|---|
| JA-1 | Geräte einer Person | ⚠️ | `GET /api/v1/mobile-devices?filter=emailAddress==…` |
| JA-2 | Gerät einer Person zuweisen | ⚠️ | `PATCH /api/v1/mobile-devices/{id}?probelauf=true`, dann ohne Probelauf, `GET /api/v1/mobile-devices/{id}` |
| JA-3 | Inventar aktualisieren | ⚠️ | `POST /api/v1/mdm-commands` mit `DEVICE_INFORMATION` |

## Testdaten und Aufräumen

Lesend zuerst, dann Probelauf (`?probelauf=true`), dann schreiben, zurücksetzen und erneut lesen. Nur Testobjekte
bzw. erfundene Daten verwenden.
