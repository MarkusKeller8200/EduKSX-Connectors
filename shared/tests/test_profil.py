"""Prüfung der Beschreibung gegen ein Profil (#285)."""
from shared import profil


def _manifest(name, vertrag="2.0"):
    ops = profil.laden(name)["x-eduksx-profile"]["operations"]
    return {"x-eduksx": {"api": profil.laden(name)["x-eduksx-profile"]["api"], "vertrag": vertrag},
            "service": {"endpoints": [{"method": o["method"], "path": o["path"]} for o in ops]}}


def test_profile_je_api():
    assert profil.namen("escola") == ["escola-dossier"] and profil.namen("deepsign") == ["deepsign-signature"]
    assert profil.namen("cmi") == []


def test_vollstaendige_beschreibung():
    for name in ("escola-dossier", "deepsign-signature"):
        assert profil.pruefen(_manifest(name), name) == [] and profil.abweichungen(name, _manifest(name)) == []


def test_umbenannter_pfad_schlaegt_fehl():
    m = _manifest("escola-dossier")
    m["service"]["endpoints"][-1]["path"] = "/api/v1/students/{pid}/files/{file_id}"
    fehler = profil.pruefen(m, "escola-dossier")
    assert len(fehler) == 1 and "«delete» fehlt" in fehler[0]
    assert profil.abweichungen("escola-dossier", m)


def test_falscher_vertrag_schlaegt_fehl():
    assert "Vertrag 2.x" in profil.pruefen(_manifest("escola-dossier", "3.0"), "escola-dossier")[0]
