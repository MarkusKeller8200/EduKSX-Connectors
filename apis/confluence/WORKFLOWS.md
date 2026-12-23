# Confluence-API – Workflows

Status: ✅ umgesetzt und live geprüft · ⚠️ umgesetzt, nicht live geprüft · ❌ offen

| Nr | Geschäftsfall | Status | Aufrufe |
|---|---|---|---|
| CO-1 | Anleitung im Wiki suchen und lesen | ⚠️ | `GET /api/v1/search`, `GET /api/v1/pages/{id}` |
| CO-2 | Datei an einer Seite ablegen oder ersetzen | ⚠️ | `POST /api/v1/pages/{id}/attachments`, `PUT /api/v1/pages/{id}/attachments` |
| CO-3 | Anhang herunterladen | ⚠️ | `GET /api/v1/pages/{id}/attachments`, `GET /api/v1/pages/{id}/attachments/{attachmentId}/content` |
| CO-4 | Seite anlegen oder ändern | ⚠️ | `POST /api/v1/pages`, `PUT /api/v1/pages/{id}` |
