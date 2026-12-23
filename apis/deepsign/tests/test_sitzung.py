"""Rechte je Sitzung des öffentlichen Service (#317)."""
from __future__ import annotations

import pytest
from fastapi import HTTPException

from deepsign_api import app as A
from shared import sitzung
from shared.sitzung import Sitzung


def test_versand_und_schreiben_nur_mit_recht() -> None:
    A.versand_check()  # ohne Sitzung wie bisher
    with sitzung.mit(Sitzung("deepsign", "api", {}, ["schreiben"])), pytest.raises(HTTPException) as e:
        A.versand_check()
    assert e.value.status_code == 403
    with sitzung.mit(Sitzung("deepsign", "api", {}, ["schreiben", "versand"])):
        A.versand_check()
