"""Seite /buero/ «Büro komplett» (Entscheid Lionel E-164, 13.12.2026): drei Stufen mit Startpreis aus dem Katalog
(buero_start, buero_plus, buero_komplett; Status «bald», sichtbar nur auf dieser Seite), Bildschirm-Beispiele mit erfundenen
Daten, was nicht dazugehört, Kapazität und «Bald verfügbar: vormerken» über das bestehende Anfrageformular (Thema vorausgefüllt
über data-thema, assets/ablaeufe.js). Komponenten wie die Branchenseiten im Tiefenausbau (assets/branche.css, branche-tief.css/.js).
Nur Deutsch, noindex, nicht in Sitemap und llms.txt, nirgends verlinkt, bis Lionel entscheidet."""
import html
import json

STATUS = ("ok", "offen", "frist", "entwurf")
VERBOTEN = ("ersetzt Ihre Bürokraft", "spart", "vollautomatisch", "nie mehr", "Pilot", "gratis", "kostenlos", "Einzelunternehmen", "Stunden pro")


def lade(root):
    d = json.loads((root / "buero.json").read_text(encoding="utf-8"))
    roh = json.dumps(d, ensure_ascii=False)
    for w in VERBOTEN:
        if w.lower() in roh.lower():
            raise SystemExit("buero.json: verbotene Formulierung «%s»" % w)
    return d


def mockup(m):
    e = html.escape
    zeilen = []
    for i, (text, status, wert) in enumerate(m["zeilen"]):
        if status not in STATUS:
            raise SystemExit("buero.json: Status %s unbekannt" % status)
        zeilen.append('        <li class="tb-z tb-z-%s" style="--i:%d"><span class="tb-z-text">%s</span><span class="tb-z-wert">%s</span></li>'
                      % (status, i, e(text), e(wert)))
    beschr = "Beispiel mit erfundenen Daten. %s: %s. %s." % (m["titel"], "; ".join("%s: %s" % (t, w) for t, _, w in m["zeilen"]), m["fuss"])
    return ('    <figure class="tb-dok bu-bild" data-tb-dok>\n'
            '      <div class="bu-leiste" aria-hidden="true"><i></i><i></i><i></i></div>\n'
            '      <div class="tb-dok-kopf"><span class="tb-dok-titel">%s</span><span class="tb-dok-marke">Beispiel mit erfundenen Daten</span></div>\n'
            '      <div class="tb-dok-flaeche" role="img" aria-label="%s">\n      <ul class="tb-zeilen" aria-hidden="true">\n%s\n      </ul>\n'
            '      <p class="tb-dok-fuss" aria-hidden="true">%s</p>\n      </div>\n'
            '      <figcaption class="bu-text">%s</figcaption>\n    </figure>'
            % (e(m["titel"]), e(beschr), "\n".join(zeilen), e(m["fuss"]), e(m["text"])))


def inhalt(d, KT, anfrage, mwst):
    e = html.escape
    kat = {b["id"]: b for b in KT.KAT["bausteine"]}
    kat.update(getattr(KT, "VERBORGEN", {}))
    karten = []
    for s in d["stufen"]:
        b = kat.get(s["id"])
        if not b:
            raise SystemExit("buero.json: Stufe %s fehlt im Katalog" % s["id"])
        if len(b["staffeln"]) != 1:
            raise SystemExit("Katalog %s: genau eine Staffel erwartet" % s["id"])
        st = b["staffeln"][0]
        bald = b["status"] != "verfuegbar"
        preis = ("%s<strong>%s</strong> pro Monat" % ("Bald verfügbar · " if bald else "", KT.chf(st["preis_monat_rappen"])))
        knopf = ('<a href="#anfrage-bereich" class="btn-p" data-thema="%s vormerken" data-vormerken="%s">Bald verfügbar: vormerken</a>' % (e(s["name"]), s["id"]) if bald
                 else '<a href="#anfrage-bereich" class="btn-p" data-thema="%s">Anfrage senden</a>' % e(s["name"]))
        karten.append(
            '    <article class="bu-stufe" id="%s">\n'
            '      <p class="bu-marke"><span class="bn-marke tb-marke-bald">%s</span></p>\n'
            '      <h3>%s</h3>\n'
            '      <p class="bu-preis">%s</p>\n'
            '      <p class="bu-fuer">Für Betriebe bis %d Mitarbeitende</p>\n'
            '      <p class="bu-teil">Wird vorbereitet oder erledigt</p>\n      <ul class="tb-liste">\n%s\n      </ul>\n'
            '      <p class="bu-teil">Sie geben frei</p>\n      <ul class="bu-frei">\n%s\n      </ul>\n'
            '      <p class="bn-aktion">%s</p>\n'
            '    </article>'
            % (s["id"].replace("_", "-"), "Bald verfügbar" if bald else "Paket", e(s["name"]), preis, st["bis"],
               "\n".join("        <li>%s</li>" % e(x) for x in s["vorbereitet"]),
               "\n".join("        <li>%s</li>" % e(x) for x in s["freigabe"]), knopf))
    nicht = "\n".join("      <li>%s</li>" % e(x) for x in d["nicht"])
    return (
        '<link rel="stylesheet" href="/assets/branche.css">\n<link rel="stylesheet" href="/assets/branche-tief.css">\n'
        '<link rel="stylesheet" href="/assets/buero.css">\n<script src="/assets/branche-tief.js" defer></script>\n'
        '<div class="bn bu">\n'
        '<section id="stufen" aria-labelledby="bu-stufen-titel">\n  <span class="bn-label">Drei Stufen</span>\n'
        '  <h2 id="bu-stufen-titel">Welche Stufe passt zu Ihrem Betrieb?</h2>\n'
        '  <p class="bn-lead">%s</p>\n  <div class="bu-raster">\n%s\n  </div>\n'
        '  <p class="bn-klein">Die Grenzen nach Mitarbeitenden sind ein Vorschlag. %s</p>\n</section>\n'
        '<section id="beispiele" class="bn-flaeche" aria-labelledby="bu-bsp-titel">\n  <span class="bn-label">Beispiele</span>\n'
        '  <h2 id="bu-bsp-titel">So sieht es aus</h2>\n  <p class="bn-lead">Bildschirm-Beispiele mit erfundenen Daten.</p>\n'
        '  <div class="bu-bilder">\n%s\n  </div>\n</section>\n'
        '<section id="nicht" aria-labelledby="bu-nicht-titel">\n  <span class="bn-label">Grenzen</span>\n'
        '  <h2 id="bu-nicht-titel">Was nicht dazugehört</h2>\n  <ul class="bu-nicht">\n%s\n  </ul>\n'
        '  <p class="bn-lead">%s</p>\n  <p class="bn-lead">%s</p>\n  <p class="bn-lead">%s</p>\n</section>\n'
        '<section id="kapazitaet" class="bn-flaeche" aria-labelledby="bu-kap-titel">\n  <span class="bn-label">Kapazität</span>\n'
        '  <h2 id="bu-kap-titel">Begrenzte Plätze</h2>\n  <p class="bn-lead">%s</p>\n  <p class="bn-lead">%s</p>\n'
        '  <p class="bn-klein">%s</p>\n</section>\n'
        '</div>\n'
        '<section id="anfrage-bereich">\n  <div class="kopf-mitte r">\n    <span class="s-label">Vormerken</span>\n'
        '    <h2>Bald verfügbar: vormerken</h2>\n'
        '    <p class="s-lead">Nennen Sie uns die Stufe und die Zahl Ihrer Mitarbeitenden. Wir antworten per E-Mail.</p>\n  </div>\n%s\n</section>\n'
        '<script src="/assets/anfrage.js" defer></script>\n<script src="/assets/ablaeufe.js" defer></script>'
        % (e(d["vormerken"]), "\n".join(karten), mwst, "\n".join(mockup(m) for m in d["mockups"]),
           nicht, e(d["ausschluss"]), e(d["heikel"]), e(d["ki"]), e(d["kapazitaet"]), e(d["vormerken"]), e(d["firma"]), anfrage))
