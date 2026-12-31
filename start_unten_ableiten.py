"""Leitet assets/start-unten.css aus zus' assets/seiten-pferd.css und assets/seite-unternehmen.css ab (web, 30.12.2026).
Aufruf im Website-Ordner: python3 start_unten_ableiten.py  – liest die beiden Dateien aus demselben Ordner und schreibt start-unten.css neu.
Selektoren «:not(.start)» bzw. «body.u-seite/.a1-seite/:is(.u-seite,.u-mass)» werden zu «body.stil.start .st-unten» (unterer Teil der Startseite)."""
import pathlib
A = pathlib.Path(__file__).parent / "assets"
def umbau(t):
    t = t.replace("html body.stil:not(.start)", "html body.stil.start .st-unten").replace("body.stil:not(.start)", "body.stil.start .st-unten")
    return t.replace("body:is(.u-seite,.u-mass)", "body.stil.start .st-unten").replace("body.u-seite", "body.stil.start .st-unten").replace("body.a1-seite", "body.stil.start .st-unten")
kopf = ("/* ABGELEITET – nicht von Hand bearbeiten (start_unten_ableiten.py). Quelle: assets/seiten-pferd.css und assets/seite-unternehmen.css (zus),\n"
        "   «:not(.start)» bzw. «body.u-seite/.a1-seite» → «body.stil.start .st-unten» für den unteren Teil der Startseite. */\n")
(A / "start-unten.css").write_text(kopf + umbau((A / "seiten-pferd.css").read_text(encoding="utf-8")) + "\n/* ---- seite-unternehmen.css ---- */\n"
                                   + umbau((A / "seite-unternehmen.css").read_text(encoding="utf-8")), encoding="utf-8")
print("start-unten.css neu abgeleitet")
