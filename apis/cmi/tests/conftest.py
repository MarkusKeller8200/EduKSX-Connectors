"""Alle Tests laufen im selben Prozess als ein Absender: Das Abruflimit prüft shared/tests/test_vertrag.py."""
import os

os.environ["CONNECTORS_LIMIT_PRO_MINUTE"] = "0"
