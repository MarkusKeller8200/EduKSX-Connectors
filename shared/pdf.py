"""Einfaches PDF aus Textzeilen (A4 hoch, Helvetica), ohne weitere Pakete. Für Listen und Monatsblätter."""
from __future__ import annotations

# Zeichenbreiten von Helvetica in Tausendsteln der Schriftgrösse; fett ist etwas breiter
_BREIT = {**{c: 278 for c in " .,:;/!|[]'ftIjil·"}, **{c: 556 for c in "0123456789abdeghnopquLT_«»–äöüß"}, **{c: 500 for c in "ckszxyvJ"},
          **{c: 667 for c in "ABEKPSVXYÄ&"}, **{c: 722 for c in "CDHNRUwÜ"}, **{c: 778 for c in "GOQÖ"}, "m": 833, "M": 833, "W": 944,
          "r": 333, "-": 333, "(": 333, ")": 333, "i": 222, "j": 222, "l": 222, "F": 611, "Z": 611, "T": 611, "−": 584}


def breite(text: str, groesse: float, fett: bool = False) -> float:
    return sum(_BREIT.get(c, 556) for c in text) * groesse / 1000 * (1.05 if fett else 1)


def _kodiert(text: str) -> bytes:
    roh = text.replace("−", "-").encode("cp1252", "replace")
    return b"(" + roh.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)").replace(b"\r", b" ").replace(b"\n", b" ") + b")"


class Pdf:
    """Koordinaten in Punkten ab links oben."""
    HOEHE, BREITE = 842, 595

    def __init__(self, titel: str):
        self.titel = titel
        self._seiten: list[bytearray] = [bytearray()]

    def seite(self) -> None:
        self._seiten.append(bytearray())

    def text(self, x: float, y: float, text: str, groesse: float = 9, fett: bool = False, rechts: bool = False,
             hoechstens: float | None = None) -> None:
        if hoechstens is not None and breite(text, groesse, fett) > hoechstens:
            while text and breite(text + "…", groesse, fett) > hoechstens:
                text = text[:-1]
            text += "…"
        if rechts:
            x -= breite(text, groesse, fett)
        self._seiten[-1] += b"BT /F%d %.1f Tf %.2f %.2f Td " % (2 if fett else 1, groesse, x, self.HOEHE - y) + _kodiert(text) + b" Tj ET\n"

    def linie(self, x1: float, y1: float, x2: float, y2: float) -> None:
        self._seiten[-1] += b"0.5 w %.2f %.2f m %.2f %.2f l S\n" % (x1, self.HOEHE - y1, x2, self.HOEHE - y2)

    def ausgabe(self) -> bytes:
        n = len(self._seiten)
        schrift = b"<< /Type /Font /Subtype /Type1 /BaseFont /%s /Encoding /WinAnsiEncoding >>"
        objekte = [b"<< /Type /Catalog /Pages 2 0 R /Lang (de-CH) >>",
                   b"<< /Type /Pages /Count %d /Kids [%s] >>" % (n, b" ".join(b"%d 0 R" % (6 + 2 * i) for i in range(n))),
                   schrift % b"Helvetica", schrift % b"Helvetica-Bold", b"<< /Title " + _kodiert(self.titel) + b" >>"]
        for i, inhalt in enumerate(self._seiten):
            objekte.append(b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %d %d] /Contents %d 0 R "
                           b"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> >>" % (self.BREITE, self.HOEHE, 7 + 2 * i))
            objekte.append(b"<< /Length %d >>\nstream\n" % len(inhalt) + bytes(inhalt) + b"endstream")
        aus, stellen = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"), []
        for i, o in enumerate(objekte, 1):
            stellen.append(len(aus))
            aus += b"%d 0 obj\n" % i + o + b"\nendobj\n"
        anfang = len(aus)
        aus += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objekte) + 1) + b"".join(b"%010d 00000 n \n" % s for s in stellen)
        return bytes(aus + b"trailer\n<< /Size %d /Root 1 0 R /Info 5 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objekte) + 1, anfang))
