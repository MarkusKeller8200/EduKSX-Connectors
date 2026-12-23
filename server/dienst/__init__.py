"""Öffentlicher Dienst der EduKSX-Connectors: Personen melden sich selbst am Fremdsystem an und verwenden danach alle
Schnittstellen über ein Sitzungstoken. Gespeichert wird nichts. Konzept: ``docs/KONZEPT-OEFFENTLICHER-SERVICE.md``."""
import os
import sys
from pathlib import Path

REPO = Path(os.environ.get("CONNECTORS_REPO", Path(__file__).resolve().parent.parent.parent))
if str(REPO) not in sys.path:  # für shared/, wie in connectors_server.py
    sys.path.append(str(REPO))

VERSION = "0.1.0"
