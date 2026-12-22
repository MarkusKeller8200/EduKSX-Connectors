"""Die Tests rufen alle Endpunkte derselben App auf, mehr als das Abruflimit (#298) je Minute erlaubt."""
import os

os.environ["CONNECTORS_LIMIT_PRO_MINUTE"] = "0"  # vor dem Laden der App; das Limit prüft shared/tests/test_vertrag.py
