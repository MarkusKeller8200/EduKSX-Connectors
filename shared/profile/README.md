# Profile der Connectors (Kopie)

Ein Profil nennt die wenigen Operationen, auf die sich ein Modul für einen Ablauf verlässt. Massgebend ist
[EduKSX-Architektur `spec/v1`](https://github.com/MarkusKeller8200/EduKSX-Architektur/tree/main/spec/v1)
(`connector-profile-<name>.schema.json`, SP10). Die Dateien hier sind unveränderte Kopien, damit die Prüfungen ohne
Netzwerk laufen.

| Profil | API | Version | Übernommen aus |
|---|---|---|---|
| `escola-dossier` | Escola | 1.0 | `dfc1c7c` (28.12.2026) |
| `deepsign-signature` | Deepsign | 1.0 | `dfc1c7c` (28.12.2026) |

- `python3 pruefen.py` prüft die Plugin-Beschreibung gegen die Operationen des Profils; ein entfallener oder umbenannter
  Pfad schlägt fehl (`shared/profil.py`).
- `apis/<name>/tests/test_profil.py` prüft die Antworten mit erfundenen Daten gegen die Bausteine (`$defs`).
- Passt etwas nicht, die Kopie nie anpassen, sondern ein Issue in EduKSX-Architektur anlegen. Eine neue Fassung von dort
  kopieren und die Tabelle nachführen.
