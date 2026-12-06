"""Branchenseiten im neuen Aufbau (Auftrag Lionel 06.12.2026), zuerst nur /branchen/garagen/ als Vorlage.

Aufbau: erster Bildschirm (Ergebnis als Überschrift, ein Satz Nutzen, animierter Ablauf mit erfundenen Daten,
Paket mit Preis und Laufzeit, genau ein Hauptknopf), drei Nutzenkarten, Abläufe als animierte Schritte, Paket und
«Weitere Bausteine» in einer Zeile, darunter Kurzantwort, FAQ, Quellen und das Anfrageformular.

Sprachen: Deutsch steht im HTML. FR/IT/EN stehen in assets/branche-<slug>-sprachen.js (aus branchen_neu.json erzeugt)
und werden erst geladen, wenn jemand eine andere Sprache wählt oder gewählt hat (assets/branche.js).

Wiederverwendbar für alle Branchen: Vorlage vorlage_branche_neu.html, assets/branche.css, assets/branche.js,
Block «allgemein» in branchen_neu.json (Knöpfe, Formular, Beschriftungen) und die Funktionen hier. Je Branche neu
zu schreiben sind nur die Texte im Block «branchen.<slug>».
"""
import datetime
import html
import json
import re

DATEI = "branchen_neu.json"
SPRACHEN = ("fr", "it", "en")

# Kleine Symbole für die vier Stationen des Ablaufs (Eingang, Automatik, Sie geben frei, Ergebnis)
SYMBOLE = {
    "eingang": '<path d="M3 13h5l1.5 3h5L16 13h5"/><path d="M5 6h14l2 7v5a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-5z"/>',
    "automatik": '<path d="M12 3v3M12 18v3M4.6 4.6l2.1 2.1M17.3 17.3l2.1 2.1M3 12h3M18 12h3M4.6 19.4l2.1-2.1M17.3 6.7l2.1-2.1"/><circle cx="12" cy="12" r="3"/>',
    "freigabe": '<path d="M20 6 9 17l-5-5"/>',
    "ergebnis": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 10h18"/><path d="m9 15 2 2 4-4"/>',
}
STATIONEN = ("eingang", "automatik", "freigabe", "ergebnis")
# Wörter, die auf der neuen Seite nicht vorkommen dürfen (Geschäftsregel 05./06.12.2026). Ausnahmen, die bewusst
# beschlossen sind, stehen nicht im Seiteninhalt, sondern nur in gemeinsamen Teilen (Fusszeile «Gratis-Werkzeuge»,
# Herkunftsfrage «Gratis-Werkzeug oder Vorlage», Dankmeldung des Formulars mit Video/Telefon ab 5. Januar 2027).
VERBOTEN = re.compile(r"pilot|gratis|kostenlos|gratuit|gratuito|free of charge|for free|januar|janvier|gennaio|january", re.I)


def symbol(art):
    return ('<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
            'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">%s</svg>' % SYMBOLE[art])


class Texte:
    """Sammelt die Übersetzungen einer Seite; gibt den deutschen Text (escaped) für das HTML zurück."""

    def __init__(self):
        self.dict = {s: {} for s in SPRACHEN}

    def setze(self, key, werte, roh=False, fmt=None):
        for s in ("de",) + SPRACHEN:
            if not werte.get(s):
                raise SystemExit("%s: Text %s fehlt auf %s" % (DATEI, key, s.upper()))
        def form(t):
            return t % fmt if fmt else t
        for s in SPRACHEN:
            self.dict[s][key] = form(werte[s])
        return form(werte["de"]) if roh else html.escape(form(werte["de"]))

    def nur_uebersetzung(self, key, werte, fmt=None):
        for s in SPRACHEN:
            if not werte.get(s):
                raise SystemExit("%s: Übersetzung %s fehlt auf %s" % (DATEI, key, s.upper()))
            self.dict[s][key] = werte[s] % fmt if fmt else werte[s]


def lade(root):
    return json.loads((root / DATEI).read_text(encoding="utf-8"))


def pruefe_quelle(slug, was, uebersetzung, deutsch):
    # Übersetzungen hängen an einem deutschen Text aus branchen.json / branchen_ablaeufe.json: veraltet, wenn er sich ändert
    if uebersetzung.get("de_quelle") != deutsch:
        raise SystemExit("%s %s: %s wurde auf Deutsch geändert, bitte FR/IT/EN nachziehen (de_quelle)" % (DATEI, slug, was))


def fluss_html(t, key, titel_text, klasse="", aria=None, kopf=None, marke=True):
    # Ablauf in vier Stationen; titel_text: Liste von (titel_werte|None, text_werte)
    if len(titel_text) != 4:
        raise SystemExit("%s %s: Ablauf braucht genau 4 Schritte" % (DATEI, key))
    zeilen = []
    for i, (art, (titel, text)) in enumerate(zip(STATIONEN, titel_text), 1):
        innen = ""
        if titel:
            innen += '<strong data-i18n="%s.%d.t">%s</strong>' % (key, i, t.setze("%s.%d.t" % (key, i), titel))
        innen += '<span data-i18n="%s.%d.x">%s</span>' % (key, i, t.setze("%s.%d.x" % (key, i), text))
        zeilen.append('        <li class="bn-s bn-s-%s" style="--i:%d"><span class="bn-s-ic">%s</span>'
                      '<span class="bn-s-inhalt"><i data-i18n="b.schritt.%s">%s</i>%s</span></li>'
                      % (art, i - 1, symbol(art), art, {"eingang": "Eingang", "automatik": "Automatik",
                                                         "freigabe": "Sie geben frei", "ergebnis": "Ergebnis"}[art], innen))
    return ('      <figure class="bn-fluss%s" data-fluss>\n%s'
            '%s'
            '        <ol class="bn-schritte"%s>\n%s\n        </ol>\n      </figure>'
            % (klasse, kopf or "",
               '        <figcaption class="bn-beispiel"><span data-i18n="b.beispiel">Beispiel mit erfundenen Daten</span></figcaption>\n' if marke else "", (' aria-describedby="%s-beschr"' % key) if aria else "", "\n".join(zeilen))
            + ('\n      <p class="sr-only" id="%s-beschr" data-i18n="%s.aria">%s</p>' % (key, key, aria) if aria else ""))


def baue(b, n, allg, ctx):
    """b: Eintrag aus branchen.json, n: Block aus branchen_neu.json, allg: Block «allgemein», ctx: Werte aus build.py."""
    slug = b["slug"]
    t = Texte()
    for key, werte in allg.items():
        if key in ("b.preiszeile", "b.leiste", "b.ka.stand"):
            continue
        t.setze(key, werte, roh=True)
    q, einr, monat = ctx["preis"]
    preis = {"einr": einr, "monat": monat}
    preiszeile = t.setze("b.preiszeile", allg["b.preiszeile"], roh=True, fmt=preis)
    leiste = t.setze("bn.leiste", allg["b.leiste"], fmt=preis)
    stand_iso = b["aktualisiert"]
    stand_ch = datetime.date.fromisoformat(stand_iso).strftime("%d.%m.%Y")
    stand = t.setze("b.ka.stand", allg["b.ka.stand"], roh=True, fmt={"iso": stand_iso, "ch": stand_ch})

    # Prüfung: deutsche Grundlagen unverändert?
    pruefe_quelle(slug, "Kurzantwort", n["kurzantwort"], b["kurzantwort"])
    pruefe_quelle(slug, "Schweiz-Text", n["schweiz"], b["schweiz"])
    if [f.get("de_quelle") for f in n["faq"]] != [f["frage"] for f in b["faq"]]:
        raise SystemExit("%s %s: FAQ in branchen.json geändert, bitte FR/IT/EN nachziehen" % (DATEI, slug))
    quell_ablaeufe = {a["titel"]: a for a in ctx["ablaeufe"]["ablaeufe"]}
    for a in n["ablaeufe"]:
        if a.get("de_quelle"):
            if a["de_quelle"] not in quell_ablaeufe:
                raise SystemExit("%s %s: Ablauf «%s» nicht mehr in branchen_ablaeufe.json" % (DATEI, slug, a["de_quelle"]))

    # Erster Bildschirm
    t.nur_uebersetzung("bn.fluss.aria", n["fluss"]["aria"])
    fluss = fluss_html(t, "bn.fluss", [(s["titel"], s["text"]) for s in n["fluss"]["schritte"]],
                       aria=html.escape(n["fluss"]["aria"]["de"]))
    paket_name = t.setze("bn.paket_name", n["paket_name"])
    paket_kurz = ('    <div class="bn-paket-kurz">\n'
                  '      <p class="bn-paket-titel"><span data-i18n="b.paket">Paket</span> «<span data-i18n="bn.paket_name">%s</span>»</p>\n'
                  '      <p class="bn-preis" data-i18n-html="b.preiszeile">%s</p>\n'
                  '      <p class="bn-laufzeit" data-i18n="b.laufzeit">%s</p>\n'
                  '      <p class="bn-aktion"><a href="#anfrage" class="btn-p bn-haupt" id="bn-haupt" data-i18n="b.anfrage">Anfrage senden</a>'
                  '<a href="#paket" class="bn-textlink" data-i18n="b.paket.mehr">Was im Paket steckt</a></p>\n'
                  '    </div>' % (paket_name, preiszeile, html.escape(allg["b.laufzeit"]["de"])))

    # Nutzenkarten (genau drei; Fachwort mit einer Zeile Erklärung)
    if len(n["karten"]) != 3:
        raise SystemExit("%s %s: genau drei Nutzenkarten" % (DATEI, slug))
    karten = []
    for i, k in enumerate(n["karten"], 1):
        fach = ('\n      <p class="bn-fachwort" data-i18n="bn.k%d.f">%s</p>' % (i, t.setze("bn.k%d.f" % i, k["fachwort"]))
                if k.get("fachwort") else "")
        karten.append('    <div class="bn-karte">\n      <h3 data-i18n="bn.k%d.t">%s</h3>\n      <p data-i18n="bn.k%d.x">%s</p>%s\n    </div>'
                      % (i, t.setze("bn.k%d.t" % i, k["titel"]), i, t.setze("bn.k%d.x" % i, k["text"]), fach))

    # Abläufe als animierte Schritte
    ablaeufe = []
    for i, a in enumerate(n["ablaeufe"], 1):
        key = "bn.a%d" % i
        marke = ('<span class="bn-marke" data-i18n="b.paket">Paket</span> ' if a.get("paket") else "")
        kopf = ('        <h3 id="ba-%s">%s<span data-i18n="%s.t">%s</span></h3>\n'
                % (a["id"], marke, key, t.setze(key + ".t", a["titel"])))
        f = fluss_html(t, key + ".s", [(None, s) for s in a["schritte"]], klasse=" bn-fluss-klein", kopf=kopf, marke=False)
        bsp = ('      <p class="bn-bsp"><span class="bn-bsp-marke" data-i18n="b.beispiel">Beispiel mit erfundenen Daten</span> '
               '<span data-i18n="%s.b">%s</span></p>' % (key, t.setze(key + ".b", a["beispiel"])))
        ablaeufe.append('    <article class="bn-ablauf">\n%s\n%s\n    </article>' % (f, bsp))

    # Paket und weitere Bausteine
    leistungen = "\n".join('      <li><strong data-i18n="bn.l%d.t">%s</strong> <span data-i18n="bn.l%d.x">%s</span></li>'
                           % (i, t.setze("bn.l%d.t" % i, l["titel"]), i, t.setze("bn.l%d.x" % i, l["text"]))
                           for i, l in enumerate(n["paket_leistungen"], 1))
    paket = ('  <div class="bn-paket">\n    <div class="bn-paket-kopf">\n'
             '      <h2 data-i18n="bn.paket_titel">%s</h2>\n'
             '      <p class="bn-paket-titel"><span data-i18n="b.paket">Paket</span> «<span data-i18n="bn.paket_name">%s</span>»</p>\n'
             '      <p class="bn-preis" data-i18n-html="b.preiszeile">%s</p>\n'
             '      <p class="bn-laufzeit"><span data-i18n="b.laufzeit">%s</span> <span data-i18n="b.mwst">%s</span></p>\n'
             '      <p><a class="bn-textlink" href="%s" data-i18n="bn.paket_link">%s</a></p>\n'
             '    </div>\n    <ul class="bn-leistungen">\n%s\n    </ul>\n  </div>'
             % (t.setze("bn.paket_titel", n["paket_titel"]), paket_name, preiszeile, html.escape(allg["b.laufzeit"]["de"]),
                html.escape(allg["b.mwst"]["de"]), q["pfad"], t.setze("bn.paket_link", n["paket_link"]), leistungen))
    weitere = []
    for s in n["weitere"]:
        p = ctx["nach_slug"][s]
        namen = dict(n["weitere_namen"][s], de=p["name"])
        weitere.append('<a href="/produkte/%s/" data-i18n="bn.w.%s">%s</a>' % (s, s, t.setze("bn.w." + s, namen)))
    weitere_html = ('  <p class="bn-weitere"><strong data-i18n="b.weitere">Weitere Bausteine:</strong> %s. '
                    '<span data-i18n="b.weitere.preis">%s</span></p>' % (" · ".join(weitere), html.escape(allg["b.weitere.preis"]["de"])))

    # Kurzantwort (GEO), Schweiz, FAQ
    t.nur_uebersetzung("bn.ka", n["kurzantwort"])
    t.nur_uebersetzung("bn.ka.preis", n["preis_text"], fmt=preis)
    kurzantwort = ('  <div class="kurzantwort bn-kurz" id="kurz-gesagt">\n    <p class="ka-titel" data-i18n="b.ka.titel">Kurz gesagt</p>\n'
                   '    <p class="ka-text" data-i18n="bn.ka">%s</p>\n'
                   '    <p class="ka-preis"><strong data-i18n="b.ka.preis">Was es mit Meyssens kostet:</strong> <span data-i18n="bn.ka.preis">%s</span> '
                   '<a href="/preise/" data-i18n="b.ka.alle">Alle Preise ansehen</a></p>\n'
                   '    <p class="ka-stand" data-i18n-html="b.ka.stand">%s</p>\n  </div>'
                   % (html.escape(b["kurzantwort"]), html.escape(ctx["preis_text"]), stand))
    t.nur_uebersetzung("bn.schweiz", n["schweiz"])
    faq = []
    for i, (f, u) in enumerate(zip(b["faq"], n["faq"]), 1):
        t.nur_uebersetzung("bn.f%d.q" % i, u["frage"])
        t.nur_uebersetzung("bn.f%d.a" % i, u["antwort"], fmt=preis)
        faq.append('    <div class="bn-frage">\n      <h3 data-i18n="bn.f%d.q">%s</h3>\n      <p data-i18n="bn.f%d.a">%s</p>\n    </div>'
                   % (i, html.escape(f["frage"]), i, html.escape(f["antwort"])))

    quellen = "\n".join('    <li><a href="%s" target="_blank" rel="noopener">%s</a></li>' % (html.escape(x["url"]), html.escape(x["titel"]))
                        for x in ctx["quellen"])
    weiterlesen = ('  <p class="bn-weiterlesen"><strong data-i18n="b.weiterlesen">Weiterlesen:</strong> %s</p>'
                   % " · ".join('<a href="%s">%s</a>' % (u, html.escape(name)) for u, name in ctx["weiterlesen"])
                   if ctx["weiterlesen"] else "")

    # Kopf mit Sprachwahl, Brotkrumen mit Übersetzung
    krumen = ('      <nav class="brotkrumen bn-krumen" aria-label="Brotkrumen"><ol><li><a href="/" data-i18n="b.krumen.start">Startseite</a></li>'
              '<li><a href="/branchen/" data-i18n="b.krumen.branchen">Branchen</a></li><li aria-current="page" data-i18n="bn.name">%s</li></ol></nav>'
              % t.setze("bn.name", n["name"]))

    anfrage = ctx["anfrage"]
    sprachen_js = "/assets/branche-%s-sprachen.js" % slug
    werte = dict(ctx["werte"], **{
        "slug": slug,
        "krumen": krumen,
        "chip": t.setze("bn.chip", n["chip"]),
        "h1": t.setze("bn.h1", n["h1"]),
        "nutzen": t.setze("bn.nutzen", n["nutzen"]),
        "fluss": fluss,
        "paket_kurz": paket_kurz,
        "karten": "\n".join(karten),
        "ablaeufe": "\n".join(ablaeufe),
        "paket": paket,
        "weitere": weitere_html,
        "kurzantwort": kurzantwort,
        "schweiz": html.escape(b["schweiz"]),
        "faq": "\n".join(faq),
        "quellen": quellen,
        "weiterlesen": weiterlesen,
        "anfrage_lead": html.escape(allg["b.anfrage.lead"]["de"]),
        "anfrage": anfrage,
        "paket_name": paket_name,
        "leiste": leiste,
        "sprachen_js": sprachen_js,
    })
    meta = {s: n["meta"][s] for s in SPRACHEN}
    js = ("/* Erzeugt von build.py aus branchen_neu.json (%s), nicht von Hand ändern. Deutsch steht im HTML. */\n"
          "window.BN_SPRACHEN = %s;\n" % (slug, json.dumps({"meta": meta, **t.dict}, ensure_ascii=False, indent=0, sort_keys=True)))
    return werte, js, t


def pruefe_seite(seite, t, slug):
    """Prüft die fertige Seite: alle Schlüssel übersetzt, ein Hauptknopf, drei Anker, keine Angebotswörter im Inhalt."""
    fehler = []
    keys = set(re.findall(r'data-i18n(?:-html|-aria|-placeholder)?="([^"]+)"', seite))
    for s in SPRACHEN:
        fehlt = sorted(k for k in keys if k not in t.dict[s])
        if fehlt:
            fehler.append("Übersetzung %s fehlt: %s" % (s.upper(), ", ".join(fehlt[:8])))
    held = seite[seite.index('<section class="bn-held">'):seite.index("</section>", seite.index('<section class="bn-held">'))]
    if held.count('class="btn-p') != 1:
        fehler.append("erster Bildschirm: nicht genau ein Hauptknopf")
    sprung = re.search(r'<div class="bn-sprung".*?</div>', seite, re.S).group(0)
    if sprung.count("<a ") != 3:
        fehler.append("nicht genau drei Anker")
    main = seite[seite.index("<main"):seite.index("</main>")]
    main = re.sub(r"<!-- quelle -->.*?<!-- /quelle -->", "", main, flags=re.S)
    for s in ("de",) + SPRACHEN:
        texte = [main] if s == "de" else list(t.dict[s].values())
        for text in texte:
            m = VERBOTEN.search(text if s == "de" else str(text))
            if m and not text.startswith("Gratis-Werkzeug") and "Outil ou modèle gratuit" not in text \
                    and "Strumento o modello gratuito" not in text and "Free tool or template" not in text:
                fehler.append("Angebotswort «%s» (%s)" % (m.group(0), s.upper()))
    if fehler:
        raise SystemExit("/branchen/%s/ (neuer Aufbau):\n  %s" % (slug, "\n  ".join(fehler)))
