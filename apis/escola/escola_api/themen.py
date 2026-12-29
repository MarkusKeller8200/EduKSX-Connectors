"""Thematische Gruppen der Escola-API für Swagger, plugin.json und die Doku auf GitHub Pages.

Jeder Endpunkt gehört zu genau einem Thema (Test: tests/test_themen.py). Reihenfolge = Reihenfolge in der Doku.
"""
from __future__ import annotations

THEMEN: list[tuple[str, str]] = [
    ("Anmeldung und System", "Sitzung mit Benutzername, Passwort und 2FA aufbauen, Status und Fortschritt langer Aufrufe."),
    ("Stammdaten", "Klassen, Arbeitsgruppen, Fächer, Lehrpersonen, Räume, Ressourcen sowie Tage und Lektionen des Rasters."),
    ("Stundenplan", "Einträge lesen, einzeln schreiben, mit dem Stundenplaner abgleichen, Lehrperson ersetzen; "
                    "Stundenplan von Arbeitsgruppen."),
    ("Lehrpersonen und Fächer", "Fächer-Zuteilung und Rechte (KLR/FP/SpM/Abs) je Klasse oder Arbeitsgruppe, aktuelles und "
                                "kommendes Schuljahr; Klassenlehrpersonen; Einsatz einer Lehrperson."),
    ("Schüler:innen", "Schüler:innen lesen, anlegen, ändern und austreten lassen."),
    ("Klassen und Schullaufbahn", "Einteilen, umteilen, aus der Klasse entfernen, Klassenbeginn in der Schullaufbahn setzen."),
    ("Arbeitsgruppen", "Arbeitsgruppen lesen, Schüler:innen einteilen und entfernen."),
    ("Bezugspersonen und Eltern-App", "Eltern/Bezugspersonen verknüpfen, anlegen, Sorgerecht; Eltern einer Klasse mit "
                                      "App-Status; App-Status einer Person."),
    ("Schuljahr vorbereiten", "Klassenlisten, Felder pro Klasse, Vorprüfung von Importlisten, Klassenlisten für EduKSX-Registry."),
    ("Absenzen", "Absenz-Semester, Absenzarten und Einträge pro Klasse oder Schüler:in (Escola-REST)."),
    ("Dokumente", "Schüler:innen-Dokumente: Ordner lesen, Dateien herunterladen, hochladen, löschen (Schalter ESCOLA_DOKUMENTE)."),
    ("Zeugnisse", "Zeugnis-/Formular-Archiv lesen, Zeugnisse als PDF (Schalter ESCOLA_ZEUGNISSE)."),
    ("Mitarbeitende", "Mitarbeitende anlegen, suchen, Schul-Mail und AHV, Austritt."),
    ("Personen und Rollen", "Alle Personen lesen und ändern, aktivieren/deaktivieren, Rollen lesen und zuordnen."),
]

# (Methode, Pfad) -> Thema
ZUORDNUNG: dict[tuple[str, str], str] = {}


def _z(thema: str, *eintraege: str) -> None:
    for e in eintraege:
        m, _, pfad = e.partition(" ")
        ZUORDNUNG[(m, pfad)] = thema


_z("Anmeldung und System", "POST /api/v1/auth/login", "GET /api/v1/auth/2fa/methods", "POST /api/v1/auth/2fa/method", "POST /api/v1/auth/2fa/resend",
   "POST /api/v1/auth/2fa", "POST /api/v1/auth/2fa/app", "GET /api/v1/auth/2fa/app/{app_token}", "GET /api/v1/progress", "GET /api/v1/auth/status",
   "POST /api/v1/auth/logout", "GET /api/v1/status")
_z("Stammdaten", "GET /api/v1/classes", "GET /api/v1/subjects", "GET /api/v1/teachers", "GET /api/v1/rooms", "GET /api/v1/resources",
   "GET /api/v1/resources/categories", "GET /api/v1/resources/time-slots", "GET /api/v1/days", "GET /api/v1/lessons")
_z("Stundenplan", "GET /api/v1/entries", "GET /api/v1/classes/{class_id}/timetable/{day}/{lesson_id}",
   "POST /api/v1/classes/{class_id}/timetable/{day}/{lesson_id}",
   "PATCH /api/v1/classes/{class_id}/timetable/{day}/{lesson_id}/{entry_id}",
   "DELETE /api/v1/classes/{class_id}/timetable/{day}/{lesson_id}/{entry_id}",
   "POST /api/v1/classes/{class_id}/timetable/matching", "POST /api/v1/teachers/{teacher_id}/replace", "GET /api/v1/export",
   "GET /api/v1/working-groups/{working_group_id}/timetable")
_z("Lehrpersonen und Fächer", "GET /api/v1/classes/{class_id}/teachers", "GET /api/v1/working-groups/{working_group_id}/teachers",
   "GET /api/v1/classes/{class_id}/class-teachers", "PUT /api/v1/classes/{class_id}/class-teachers",
   "GET /api/v1/teachers/{teacher_id}/subjects", "PATCH /api/v1/teachers/{teacher_id}/subjects", "GET /api/v1/teachers/{teacher_id}/assignment")
_z("Schüler:innen", "GET /api/v1/students", "POST /api/v1/students", "GET /api/v1/students/{pid}", "PATCH /api/v1/students/{pid}",
   "POST /api/v1/students/{pid}/departure")
_z("Klassen und Schullaufbahn", "POST /api/v1/students/{pid}/class", "DELETE /api/v1/students/{pid}/class",
   "GET /api/v1/students/{pid}/class/options", "GET /api/v1/students/{pid}/school-career", "PUT /api/v1/students/{pid}/class/start",
   "POST /api/v1/classes/{class_id}/class-start")
_z("Arbeitsgruppen", "GET /api/v1/working-groups", "GET /api/v1/students/{pid}/working-groups", "POST /api/v1/students/{pid}/working-groups",
   "DELETE /api/v1/students/{pid}/working-groups/{membership_id}")
_z("Bezugspersonen und Eltern-App", "GET /api/v1/students/{pid}/guardians", "POST /api/v1/students/{pid}/guardians",
   "GET /api/v1/persons/{pid}/children", "PATCH /api/v1/students/{pid}/guardians/{relation_id}",
   "DELETE /api/v1/students/{pid}/guardians/{relation_id}", "POST /api/v1/students/{pid}/parents/deactivate",
   "GET /api/v1/classes/{class_id}/parents", "GET /api/v1/persons/{pid}/app")
_z("Schuljahr vorbereiten", "GET /api/v1/class-lists", "GET /api/v1/classes/{class_id}/fields", "POST /api/v1/import/validate",
   "GET /api/v1/import-lists/classes", "POST /api/v1/import-lists")
_z("Absenzen", "GET /api/v1/classes/{class_id}/absences/selection", "GET /api/v1/classes/{class_id}/absences", "GET /api/v1/students/{pid}/absences")
_z("Dokumente", "GET /api/v1/students/{pid}/documents", "GET /api/v1/students/{pid}/documents/{file_id}",
   "POST /api/v1/students/{pid}/documents/{folder_id}", "DELETE /api/v1/students/{pid}/documents/{file_id}")
_z("Zeugnisse", "GET /api/v1/students/{pid}/report-cards", "GET /api/v1/students/{pid}/report-cards/{report_card_id}/pdf",
   "GET /api/v1/classes/{class_id}/report-cards")
_z("Mitarbeitende", "POST /api/v1/employees", "POST /api/v1/employees/address-list", "GET /api/v1/search/persons", "GET /api/v1/help/school-mail", "PUT /api/v1/persons/{pid}/ahv",
   "POST /api/v1/persons/{pid}/school-mail", "POST /api/v1/persons/{pid}/departure", "POST /api/v1/persons/{pid}/roles/departed")
_z("Personen und Rollen", "GET /api/v1/persons/roles", "GET /api/v1/persons", "POST /api/v1/persons", "POST /api/v1/persons/{pid}/deactivate",
   "POST /api/v1/persons/{pid}/activate", "GET /api/v1/persons/{pid}", "GET /api/v1/persons/{pid}/complete", "PATCH /api/v1/persons/{pid}", "GET /api/v1/roles",
   "GET /api/v1/persons/{pid}/roles", "PATCH /api/v1/persons/{pid}/roles")


def anwenden(app) -> list[str]:
    """Tags der Routen auf das Thema setzen und die Themen-Reihenfolge in OpenAPI hinterlegen.
    Gibt Routen ohne Thema zurück (sollte leer sein)."""
    from fastapi.routing import APIRoute
    namen = [t for t, _ in THEMEN]
    ohne = []
    for r in app.routes:
        if not isinstance(r, APIRoute) or not r.include_in_schema:
            continue
        for m in sorted(r.methods - {"HEAD", "OPTIONS"}):
            thema = ZUORDNUNG.get((m, r.path))
            if thema is None:
                ohne.append(f"{m} {r.path}")
            elif thema not in namen:
                raise ValueError(f"Unbekanntes Thema {thema!r}")
            else:
                r.tags = [thema]
    app.openapi_tags = [{"name": t, "description": b} for t, b in THEMEN]
    app.openapi_schema = None
    return ohne
