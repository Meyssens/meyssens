#!/usr/bin/env python3
"""Erzeugt die teilbaren Bilder aus den Daten. Aufruf im Projektordner: python3 bilder.py

- assets/og/branche-<slug>.png: Open-Graph-Bild 1200x630 pro Branche (Branchenname und Kurztext aus
  branchen.json bzw. artikel.json), im Markenstil mit Inter und Akzentfarbe
- assets/og/ratgeber-<slug>.png, assets/og/baustein-<slug>.png: Open-Graph-Bild 1200x630 für die Ratgeber und
  Bausteinseiten der Branchen mit Abschnitt "Automatisierungen" (Titel und Beschreibung aus artikel.json bzw. produkte.json)
- assets/ablauf/<slug>.png: die Ablauf-Kette der Branchen mit Abschnitt "Was sich automatisieren lässt" als Bild
- assets/ablauf/<slug>-<n>.png: die drei Ketten der Branchen mit Abschnitt "Automatisierungen" (branchen.json)

Werkzeug für die Entwicklung, nicht für build.py: braucht Playwright mit Chromium. build.py bindet die Bilder ein,
sobald die Dateien vorhanden sind. Nach Änderungen an Branchennamen, Kurztexten oder Ketten neu ausführen.
"""
import html
import json
import sys
import tempfile
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
SCHRIFTEN = (ROOT / "assets" / "schriften").as_uri()
LOGO = (ROOT / "logo-web.png").as_uri()
ART = {"baustein": ("Läuft automatisch, als Entwurf", "#0267ff", "#ffffff"), "mensch": ("Mensch entscheidet", "#ffc95c", "#040911"),
       "spaeter": ("Später geplant", "transparent", "#0054d1"), "vorhanden": ("Ihre Software", "#d5dbe3", "#040911")}

STIL = """
@font-face{font-family:'Inter';font-weight:800;src:url(%s/inter-800-latin.woff2) format('woff2')}
@font-face{font-family:'Inter';font-weight:300 500;src:url(%s/inter-latin.woff2) format('woff2')}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Inter',sans-serif;color:#040911;background:#f5f5f7;-webkit-font-smoothing:antialiased}
""" % (SCHRIFTEN, SCHRIFTEN)

OG = """<!doctype html><html lang="de-CH"><head><meta charset="utf-8"><style>%s
.og{width:1200px;height:630px;position:relative;overflow:hidden;padding:64px 72px;display:flex;flex-direction:column;
    background:radial-gradient(circle at 92%% 8%%,rgba(0,84,209,.16),transparent 42%%),#f5f5f7}
.logo{height:44px;width:auto;align-self:flex-start}
.chip{margin-top:auto;align-self:flex-start;font-size:22px;font-weight:500;color:#0054d1;background:rgba(0,84,209,.08);
      border:1px solid rgba(0,84,209,.2);border-radius:999px;padding:8px 20px}
h1{font-family:'Inter',sans-serif;font-weight:800;font-size:%dpx;line-height:1.02;letter-spacing:-.045em;margin-top:22px;max-width:1056px;white-space:nowrap}
p{font-size:30px;line-height:1.35;color:#344053;margin-top:20px;max-width:960px}
.fuss{display:flex;justify-content:space-between;align-items:center;margin-top:34px;font-size:22px;color:#46556b}
.zwei h1{white-space:normal;font-size:60px;line-height:1.06}
.zwei p{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.balken{position:absolute;left:0;right:0;bottom:0;height:12px;background:#0054d1}
</style></head><body><div class="og %s">
<img class="logo" src="%s" alt="">
<span class="chip">%s</span>
<h1>%s</h1>
<p>%s</p>
<div class="fuss"><span>Digitale Werkzeuge für Schweizer KMU und Vereine</span><span>meyssens.ch</span></div>
<div class="balken"></div>
</div></body></html>"""

ABLAUF = """<!doctype html><html lang="de-CH"><head><meta charset="utf-8"><style>%s
.ablauf{width:1200px;padding:56px 64px 48px;background:#ffffff}
.kopf{display:flex;justify-content:space-between;align-items:flex-start;gap:24px}
.logo{height:34px;width:auto}
.label{font-size:18px;font-weight:500;color:#0054d1;letter-spacing:.08em;text-transform:uppercase}
h1{font-family:'Inter',sans-serif;font-weight:800;font-size:46px;line-height:1.08;letter-spacing:-.045em;margin:10px 0 26px}
.legende{display:flex;flex-wrap:wrap;gap:10px 22px;margin-bottom:28px;font-size:17px;color:#344053}
.legende span{display:inline-flex;align-items:center;gap:8px}
.punkt{width:16px;height:16px;border-radius:50%%;border:2px solid transparent;display:inline-block}
ol{list-style:none;position:relative}
ol::before{content:"";position:absolute;left:23px;top:24px;bottom:24px;width:3px;background:#b0d0ff}
li{position:relative;display:grid;grid-template-columns:48px 1fr;column-gap:22px;padding-bottom:16px}
.nr{width:48px;height:48px;border-radius:50%%;display:grid;place-items:center;font-family:'Inter',sans-serif;font-weight:600;font-size:20px;position:relative;z-index:1}
.karte{border:1px solid #dfe4ed;border-left:5px solid;border-radius:16px;padding:14px 18px;background:#f8fbff}
.art{font-size:14px;font-weight:600;letter-spacing:.06em;text-transform:uppercase}
h2{font-size:22px;font-weight:600;margin:4px 0 4px}
.karte p{font-size:18px;line-height:1.45;color:#344053}
.fuss{display:flex;justify-content:space-between;margin-top:22px;padding-top:18px;border-top:1px solid #dfe4ed;font-size:16px;color:#46556b}
</style></head><body><div class="ablauf" id="bild">
<div class="kopf"><div><span class="label">Ablauf · %s</span><h1>%s</h1></div><img class="logo" src="%s" alt=""></div>
<div class="legende">%s</div>
<ol>%s</ol>
<div class="fuss"><span>Einschätzung aus unserer Recherche, kein erprobter Ablauf. Sie geben frei, was Ihren Betrieb verlässt.</span><span>meyssens.ch</span></div>
</div></body></html>"""


def punkt(art):
    _, farbe, _ = ART[art]
    rand = "#0054d1" if art == "spaeter" else farbe
    return '<span class="punkt" style="background:%s;border-color:%s;%s"></span>' % (
        farbe, rand, "border-style:dashed" if art == "spaeter" else "")


def verkleinere(ziel):
    # Flache Grafik ohne Verläufe im Text: 128 Farben ohne Dithering, gut ein Drittel der Dateigrösse
    Image.open(ziel).convert("RGB").quantize(colors=128, dither=Image.Dither.NONE).save(ziel, optimize=True)


def ohne_aufruf(text):
    # Beschreibung ohne den Schlusssatz "Jetzt ... ." für das Bild
    # und ohne "Für ... ." bei langen Texten, damit zwei Zeilen reichen
    for anfang, ab in ((("Jetzt", "Überblick"), 0), (("Für",), 120)):
        teile = text.rsplit(". ", 1)
        if len(teile) == 2 and teile[1].startswith(anfang) and len(text) > ab:
            text = teile[0] + "."
    return text


# Optional: nur bestimmte Bilder neu erzeugen, z. B. python3 bilder.py ratgeber-regierapport-vorlage werkzeug-qr-rechnung
NUR = set(sys.argv[1:])


def main():
    branchen = json.loads((ROOT / "branchen.json").read_text(encoding="utf-8"))
    artikel = json.loads((ROOT / "artikel.json").read_text(encoding="utf-8"))
    eintraege = [(b["slug"], b["name"], b["kurz"]) for b in branchen]
    eintraege += [(a["slug"], a["name"], a["kurz"]) for a in artikel if a["art"] == "branche"]
    # Neue Branchen nur als branchen_neu/<slug>.json (Name und Kurztext aus den deutschen Feldern)
    alt = {e[0] for e in eintraege}
    for f in sorted((ROOT / "branchen_neu").glob("*.json")):
        n = json.loads(f.read_text(encoding="utf-8"))
        if not f.stem.startswith("_") and f.stem not in alt and n.get("aktiv") is not False and isinstance(n.get("name"), dict):
            kurz = n.get("kurz") or n["nutzen"]
            eintraege.append((f.stem, n["name"]["de"], kurz["de"] if isinstance(kurz, dict) else kurz))
    (ROOT / "assets" / "og").mkdir(parents=True, exist_ok=True)
    (ROOT / "assets" / "ablauf").mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p, tempfile.TemporaryDirectory() as tmp:
        b = p.chromium.launch()
        seite = b.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)

        def zeige(inhalt):
            datei = Path(tmp) / "bild.html"
            datei.write_text(inhalt, encoding="utf-8")
            seite.goto(datei.as_uri())
            seite.evaluate("document.fonts.ready")
            seite.wait_for_timeout(150)

        for slug, name, kurz in (e for e in eintraege if not NUR or "branche-" + e[0] in NUR):
            groesse = 96 if len(name) <= 18 else 80 if len(name) <= 26 else 66
            zeige(OG % (STIL, groesse, "", LOGO, "Branche · Schweiz", html.escape(name), html.escape(kurz)))
            # Titel auf eine Zeile einpassen: lange Namen werden verkleinert
            seite.evaluate("""() => { const h = document.querySelector('h1'); let g = parseFloat(getComputedStyle(h).fontSize);
                while (h.scrollWidth > 1056 && g > 40) { g -= 2; h.style.fontSize = g + 'px'; } }""")
            ziel = ROOT / "assets" / "og" / ("branche-%s.png" % slug)
            seite.screenshot(path=str(ziel), clip={"x": 0, "y": 0, "width": 1200, "height": 630})
            print("geschrieben:", ziel.relative_to(ROOT))

        # Ratgeber und Bausteinseiten der Branchen mit Abschnitt "Automatisierungen": Titel darf umbrechen
        produkte = json.loads((ROOT / "produkte.json").read_text(encoding="utf-8"))
        neu = {s for b in branchen if b.get("automatisierungen") for s in b["bausteine"]}
        seiten = [("ratgeber-" + a["slug"], "Ratgeber · Schweiz", a["name"], ohne_aufruf(a["beschreibung"]))
                  for a in artikel if a["art"] == "ratgeber" and (neu & set(a.get("produkte", [])) or a.get("paket"))]
        seiten += [("baustein-" + p["slug"], "Baustein · " + p["status"], p["name"],
                    ohne_aufruf(p["seo_beschreibung"])) for p in produkte if p["slug"] in neu]
        seiten.append(("werkzeug-qr-rechnung", "Online-Werkzeug · Schweiz", "QR-Rechnung erstellen",
                       "Zahlteil nach SIX-Standard als PDF. Läuft im Browser, Ihre Angaben bleiben auf Ihrem Gerät."))
        for datei, chip, titel, text in seiten:
            if NUR and datei not in NUR:
                continue
            zeige(OG % (STIL, 60, "zwei", LOGO, html.escape(chip), html.escape(titel), html.escape(text)))
            ziel = ROOT / "assets" / "og" / ("%s.png" % datei)
            seite.screenshot(path=str(ziel), clip={"x": 0, "y": 0, "width": 1200, "height": 630})
            verkleinere(ziel)
            print("geschrieben:", ziel.relative_to(ROOT))

        ketten = [(a["slug"], a["name"], a["automatisierung"]["kette"]) for a in artikel if a.get("automatisierung")]
        ketten += [("%s-%d" % (b["slug"], i), b["name"], k) for b in branchen if b.get("automatisierungen")
                   for i, k in enumerate(b["automatisierungen"]["ketten"], 1)]
        for slug, name, k in (x for x in ketten if not NUR):
            arten = []
            for st in k["schritte"]:
                if st["art"] not in arten:
                    arten.append(st["art"])
            legende = "".join("<span>%s%s</span>" % (punkt(x), ART[x][0]) for x in arten)
            schritte = []
            for i, st in enumerate(k["schritte"], 1):
                text, farbe, schrift = ART[st["art"]]
                rand = "#0054d1" if st["art"] == "spaeter" else farbe
                schritte.append(
                    '<li><span class="nr" style="background:%s;color:%s;border:2px %s %s">%d</span>'
                    '<div class="karte" style="border-left-color:%s"><span class="art" style="color:%s">%s</span>'
                    '<h2>%s</h2><p>%s</p></div></li>'
                    % ("#ffffff" if st["art"] == "spaeter" else farbe, schrift if st["art"] != "spaeter" else "#0054d1",
                       "dashed" if st["art"] == "spaeter" else "solid", rand, i, rand,
                       "#0054d1" if st["art"] in ("spaeter", "baustein") else "#6b4100" if st["art"] == "mensch" else "#344053",
                       text, html.escape(st["titel"]), html.escape(st["beispiel"])))
            zeige(ABLAUF % (STIL, html.escape(name), html.escape(k["titel"]), LOGO, legende, "".join(schritte)))
            ziel = ROOT / "assets" / "ablauf" / ("%s.png" % slug)
            seite.locator("#bild").screenshot(path=str(ziel))
            verkleinere(ziel)
            print("geschrieben:", ziel.relative_to(ROOT))
        b.close()


if __name__ == "__main__":
    main()
