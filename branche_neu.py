"""Branchenseiten im neuen Aufbau (Auftrag Lionel 06.12.2026), zuerst nur /branchen/garagen/ als Vorlage.

Aufbau (Auftrag Lionel 12.12.2026): Kopf mit Beispiel (Ergebnis als Überschrift, ein Satz Nutzen, animierter Ablauf mit
erfundenen Daten, Paket mit Preis, Hauptknopf «Paket zusammenstellen» und Nebenknopf «Anfrage senden») → «Ihre Angebote
für <Branche>» (eine Karte je Angebot, MWST-Hinweis einmal am Ende) → «So läuft es im Alltag» → «Rechnen Sie nach» →
Fragen (mit «Kurz gesagt» und «In der Schweiz») → Anfrage; danach Hintergrund und Quellen.

Sprachen: Deutsch steht im HTML. FR/IT/EN stehen in assets/branche-<slug>-sprachen.js (aus branchen_neu.json erzeugt)
und werden erst geladen, wenn jemand eine andere Sprache wählt oder gewählt hat (assets/branche.js).

Wiederverwendbar für alle Branchen: Vorlage vorlage_branche_neu.html, assets/branche.css, assets/branche.js,
Block «allgemein» in branchen_neu.json (Knöpfe, Formular, Beschriftungen) und die Funktionen hier. Je Branche neu
zu schreiben sind nur die Texte in branchen_neu/<slug>.json (aktiv, solange nicht "aktiv": false).

Verkaufsweg (Auftrag Lionel 07.12.2026): Paket aus dem Feld «paket» (Katalog-ID), Hauptknopf «Bestellen und selbst einrichten»
auf /konfigurator/?branche=<slug> (Vorwahl: assets/konfigurator-schritte.js), bei Katalogstatus «bald» «Bald verfügbar:
vormerken», Rechner «Was kostet Sie das heute?» aus dem Feld «rechner», MWST-Hinweis aus dem Katalog bei jedem Preis.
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
# Herkunftsfrage «Gratis-Werkzeug oder Vorlage», Dankmeldung des Formulars mit Video/Telefon nach Vereinbarung, ab sofort seit 09.12.2026).
# «Gespräch ab 5. Januar» als Angebot ist verboten; Daten wie «ab 1. Januar 2027» (neue Pflicht) sind erlaubt.
VERBOTEN = re.compile(r"pilot|gratis|kostenlos|gratuit|gratuito|free of charge|for free|ab 5\. januar|5 janvier|5 gennaio|5 january|january 5", re.I)
ORDNER = "branchen_neu"  # je Branche eine Datei <slug>.json; _allgemein.json ergänzt den Block «allgemein» für Aufbau 2


# Zusatzstil für Aufbau 2, im Kopf der Seite eingebettet (assets/branche.css und damit die Garagen-Seite bleiben unverändert)
STIL2 = ("\n<style>.bn .bn-kurz-abschnitt{padding-top:0;padding-bottom:.75rem}"
         ".bn .bn-kurz-abschnitt .bn-kurz{margin:0;max-width:52rem}.bn-anker{position:absolute;scroll-margin-top:80px}"
         ".bn .bn-langtext h2{font-size:clamp(1.25rem,2.4vw,1.55rem);margin:2rem 0 .6rem}"
         ".bn .bn-langtext h3{font-size:1.08rem;margin:1.5rem 0 .4rem}"
         ".bn .bn-langtext p,.bn .bn-langtext li{max-width:46rem;line-height:1.7;color:var(--ink2)}"
         ".bn .bn-langtext ul,.bn .bn-langtext ol{padding-left:1.2rem;max-width:46rem}"
         ".bn .bn-langtext .note,.bn .bn-langtext .checkliste,.bn .bn-langtext .vorlage{max-width:46rem}"
         # Rechner «Was kostet Sie das heute?» (nur Farben aus den vorhandenen Variablen, keine Animation)
         ".bn .bn-r-form{display:flex;flex-wrap:wrap;gap:1rem 1.5rem;margin:1.25rem 0}"
         ".bn .bn-r-feld{margin:0;display:flex;flex-direction:column;gap:.35rem}"
         ".bn .bn-r-feld label{font-weight:600;color:var(--ink)}"
         ".bn .bn-r-feld input{width:10rem;max-width:100%;font:inherit;padding:.55rem .7rem;border:1px solid var(--ink3);"
         "border-radius:8px;background:#fff;color:var(--ink)}"
         ".bn .bn-r-feld input:focus-visible{outline:2px solid var(--blue);outline-offset:2px}"
         ".bn .bn-r-ergebnis{border:1px solid var(--bn-rand);border-radius:var(--r-lg);padding:1rem 1.25rem;background:#fff;"
         "box-shadow:var(--shadow-sm);max-width:44rem}"
         ".bn .bn-r-zeile{margin:.2rem 0;color:var(--ink2)}.bn .bn-r-zeile strong{color:var(--ink);font-weight:700}"
         ".bn .bn-r-fazit{margin:.7rem 0 0;color:var(--ink2);line-height:1.55}.bn .bn-r-fazit[hidden]{display:none}</style>")


# Abschnitt «Abläufe» im Standardaufbau (früher fest in vorlage_branche_neu.html; Ausgabe byte-gleich)
ABLAEUFE_ABSCHNITT = ('<section id="ablaeufe" class="bn-flaeche">\n'
                      '  <span class="bn-label" data-i18n="b.ablaeufe.label">Abläufe</span>\n'
                      '  <h2 data-i18n="b.ablaeufe.titel">So läuft es im Alltag</h2>\n'
                      '  <p class="bn-lead" data-i18n="b.ablaeufe.lead">Jeder Ablauf bereitet die Arbeit vor. Was Ihren Betrieb verlässt, geben Sie frei.</p>\n'
                      '  <div class="bn-ablaeufe">\n%s\n  </div>\n</section>')

# Tiefenausbau (Auftrag Lionel 13.12.2026, Pilot Treuhand): Block «tief» in branchen_neu/<slug>.json. Eigenes Branchenpaket mit
# Stufenpreisen, je Ablauf Nutzen, Schritte, Preis, Knopf und animiertes Beispiel (assets/branche-tief.css/.js, nur auf diesen
# Seiten geladen). Gemeinsame Texte in branchen_neu/_tief.json, Preise aus dem Katalog oder bis zur Aufnahme durch web aus
# branchen_neu/_pakete_entwurf.json (nur lokal; veröffentlicht wird erst nach Bestätigung der Lieferbarkeit und Freigabe).
ENTWURF_DATEI = "_pakete_entwurf.json"
TIEF_DATEI = "_tief.json"
MODUL_DATEI = "_module.json"
TIEF_STATUS = ("ok", "offen", "frist", "entwurf")
TIEF_KOPF = ('\n<link rel="stylesheet" href="/assets/branche-tief.css">'
             '\n<script src="/assets/branche-tief.js" defer></script>')  # ?v=… setzt build.py (versioniere_assets)


def entwurf_pakete(root):
    """Branchenpakete, die noch nicht im Katalog stehen ({id: {name, einheit, stufen}})."""
    p = root / ORDNER / ENTWURF_DATEI
    if not p.exists():
        return {}
    return {k: v for k, v in json.loads(p.read_text(encoding="utf-8")).items() if not k.startswith("_")}


def tief_paket(n, KT, root):
    """Branchenpaket des Tiefenausbaus {name, einheit (je Sprache), stufen [{bis, preis_monat_rappen}], bald}: aus dem Katalog
    (Übersetzungen von Name und Einheit aus dem Block «tief»), sonst aus dem lokalen Entwurf. Abbruch, wenn es an beiden Orten steht."""
    x = n["tief"]
    pid = x["paket"]
    entwurf = entwurf_pakete(root)
    alle = {b["id"]: b for b in KT.KAT["bausteine"]}
    alle.update(getattr(KT, "VERBORGEN", {}))  # im Build ausgeblendete Branchenpakete («bald», nur Branchenseite)
    if pid in alle:
        if pid in entwurf:
            raise SystemExit("Paket %s steht im Katalog und in %s: Entwurf löschen" % (pid, ENTWURF_DATEI))
        b = alle[pid]
        for k in ("name", "einheit"):
            if x[k]["de"] != b[k]:
                raise SystemExit("%s: tief.%s.de «%s» weicht vom Katalog ab («%s»)" % (DATEI, k, x[k]["de"], b[k]))
        return {"name": x["name"], "einheit": x["einheit"], "bald": b["status"] != "verfuegbar",
                "stufen": [{"bis": s["bis"], "preis_monat_rappen": s["preis_monat_rappen"]} for s in b["staffeln"]]}
    if pid in entwurf:
        return dict(entwurf[pid], bald=False)
    raise SystemExit("Paket %s weder im Katalog noch in %s" % (pid, ENTWURF_DATEI))


def entwurf_betraege(root, KT=None):
    """Monatspreise, die nur auf Branchenseiten stehen, in Rappen (für die Preisprüfungen in test_seiten.py und kontrolllauf.py):
    Entwurfspakete, im Build ausgeblendete Katalogpakete («bald», nur Branchenseite) und Module «bald verfügbar» (_module.json)."""
    r = {s["preis_monat_rappen"] for p in entwurf_pakete(root).values() for s in p["stufen"]}
    if KT is not None:
        r |= {s["preis_monat_rappen"] for b in getattr(KT, "VERBORGEN", {}).values() for s in b["staffeln"]}
    r |= {s["preis_monat_rappen"] for m in module(root).values() for s in m.get("staffeln", [])}
    return r


def module(root):
    """Module «bald verfügbar» (nicht im Katalog, nur auf ihren Branchenseiten): branchen_neu/_module.json."""
    p = root / ORDNER / MODUL_DATEI
    if not p.exists():
        return {}
    return {k: v for k, v in json.loads(p.read_text(encoding="utf-8")).items() if not k.startswith("_")}


def chf_rappen(rp):
    return "CHF " + "{:,}".format(rp // 100).replace(",", "'") + (".%02d" % (rp % 100) if rp % 100 else "")


def tief_mockup(t, key, m):
    """Animiertes Beispiel eines Ergebnisdokuments: Kopf, Zeilen mit Status, Fusszeile. Ohne JavaScript und bei reduzierter
    Bewegung steht der Endzustand; für Screenreader eine Beschreibung des ganzen Dokuments (übersetzt)."""
    zeilen, aria = [], {s: [] for s in ("de",) + SPRACHEN}
    for i, z in enumerate(m["zeilen"], 1):
        if z["status"] not in TIEF_STATUS:
            raise SystemExit("%s %s: Status %s unbekannt" % (DATEI, key, z["status"]))
        zeilen.append('        <li class="tb-z tb-z-%s" style="--i:%d"><span class="tb-z-text" data-i18n="%s.m%d">%s</span>'
                      '<span class="tb-z-wert" data-i18n="%s.m%d.w">%s</span></li>'
                      % (z["status"], i - 1, key, i, t.setze("%s.m%d" % (key, i), z["text"]), key, i, t.setze("%s.m%d.w" % (key, i), z["wert"])))
        for s in aria:
            aria[s].append("%s: %s" % (z["text"][s], z["wert"][s]))
    beispiel = {"de": "Beispiel mit erfundenen Daten", "fr": "Exemple avec des données fictives",
                "it": "Esempio con dati inventati", "en": "Example with made-up data"}
    beschr = {s: "%s. %s: %s. %s." % (beispiel[s], m["titel"][s], "; ".join(aria[s]), m["fuss"][s]) for s in aria}
    return ('      <figure class="tb-dok" data-tb-dok>\n'
            '        <div class="tb-dok-kopf"><span class="tb-dok-titel" data-i18n="%s.mt">%s</span>'
            '<span class="tb-dok-marke" data-i18n="b.beispiel">Beispiel mit erfundenen Daten</span></div>\n'
            '        <div class="tb-dok-flaeche" role="img" aria-label="%s" data-i18n-aria="%s.aria">\n'
            '        <ul class="tb-zeilen" aria-hidden="true">\n%s\n        </ul>\n'
            '        <p class="tb-dok-fuss" aria-hidden="true" data-i18n="%s.mf">%s</p>\n'
            '        </div>\n      </figure>'
            % (key, t.setze(key + ".mt", m["titel"]), t.setze(key + ".aria", beschr), key, "\n".join(zeilen),
               key, t.setze(key + ".mf", m["fuss"])))


def tief_teile(t, slug, n, tp, allg, aktion, preiszeile, paket_name):
    """Paketkarte mit Stufenpreisen und die Ablauf-Blöcke des Branchenpakets. tp: Paket mit name, einheit, stufen."""
    x = n["tief"]
    stufen = []
    for i, s in enumerate(tp["stufen"], 1):
        bis = "{:,}".format(s["bis"]).replace(",", "'")
        bis_l = {"de": bis, "fr": "{:,}".format(s["bis"]).replace(",", " "), "it": "{:,}".format(s["bis"]).replace(",", "."), "en": "{:,}".format(s["bis"])}
        stufen.append('        <li><span data-i18n="bt.st%d">%s</span><span class="tb-stufe-preis" data-i18n-html="bt.st%d.p">%s</span></li>'
                      % (i, t.setze("bt.st%d" % i, {s_: x["stufe"][s_] % {"bis": bis_l[s_], "einheit": tp["einheit"][s_]} for s_ in ("de",) + SPRACHEN}),
                         i, t.setze("bt.st%d.p" % i, allg["b.t.stufe.preis"], roh=True, fmt={"preis": chf_rappen(s["preis_monat_rappen"])})))
    # Zusatz (z. B. GwG-Prüfung bei Treuhand): im Paket enthalten, aber kein Hauptargument; ohne Beispiel-Dokument, schlicht dargestellt
    liste = "\n".join('        <li%s>%s<a href="#tb-%s"><strong data-i18n="bt.a%d.t">%s</strong></a> <span data-i18n="bt.a%d.n">%s</span></li>'
                      % (' class="tb-zusatz"' if a.get("zusatz") else "",
                         '<span data-i18n="bt.zusatz_kurz">%s</span> ' % t.setze("bt.zusatz_kurz", x["zusatz_kurz"]) if a.get("zusatz") else "",
                         a["id"], i, t.setze("bt.a%d.t" % i, a["titel"]), i, t.setze("bt.a%d.n" % i, a["nutzen"]))
                      for i, a in enumerate(x["ablaeufe"], 1))
    karte = ('    <article class="bn-paket tb-paket">\n'
             '      <div class="tb-paket-kopf">\n'
             '        <p class="bn-angebot-art"><span class="bn-marke" data-i18n="b.paket">Paket</span></p>\n'
             '        <h3 class="bn-angebot-name"><span data-i18n="b.q.auf">«</span><span data-i18n="bn.paket_name">%s</span><span data-i18n="b.q.zu">»</span></h3>\n'
             '        <p class="tb-stufen-titel" data-i18n="bt.stufen_titel">%s</p>\n'
             '        <ul class="tb-stufen">\n%s\n        </ul>\n'
             '        <p class="bn-laufzeit" data-i18n="b.laufzeit">%s</p>\n'
             '        <p class="bn-aktion">%s</p>\n'
             '      </div>\n'
             '      <div class="tb-paket-inhalt">\n'
             '        <p class="tb-enthalten" data-i18n="bt.enthalten">%s</p>\n'
             '        <ul class="tb-liste">\n%s\n        </ul>\n'
             '      </div>\n'
             '    </article>'
             % (paket_name, t.setze("bt.stufen_titel", x["stufen_titel"]), "\n".join(stufen), html.escape(allg["b.laufzeit"]["de"]),
                aktion["paket"], t.setze("bt.enthalten", x["enthalten"]), liste))
    knopf = aktion["paket"].replace('class="btn-p"', 'class="btn-s"', 1)
    bloecke = []
    for i, a in enumerate(x["ablaeufe"], 1):
        key = "bt.a%d" % i
        if len(a["schritte"]) != 4:
            raise SystemExit("%s %s: Ablauf %s braucht genau 4 Schritte" % (DATEI, slug, a["id"]))
        schritte = "\n".join('          <li data-i18n="%s.s%d">%s</li>' % (key, j, t.setze("%s.s%d" % (key, j), s))
                             for j, s in enumerate(a["schritte"], 1))
        hinweis = ('        <p class="tb-hinweis" data-i18n="%s.h">%s</p>\n' % (key, t.setze(key + ".h", a["hinweis"]))
                   if a.get("hinweis") else "")
        art = ('<span data-i18n="bt.zusatz_label">%s</span>' % t.setze("bt.zusatz_label", x["zusatz_label"]) if a.get("zusatz")
               else '<span class="bn-marke" data-i18n="b.paket">Paket</span> <span data-i18n="bt.im_paket">%s</span>' % t.setze("bt.im_paket", x["im_paket"]))
        bloecke.append(
            '    <article class="tb-ablauf%s" id="tb-%s">\n'
            '      <div class="tb-text">\n'
            '        <p class="tb-art">%s</p>\n'
            '        <h3 data-i18n="%s.t">%s</h3>\n'
            '        <p class="tb-nutzen"><strong data-i18n="bt.nutzen_label">%s</strong> <span data-i18n="%s.n">%s</span></p>\n'
            '        <ol class="tb-schritte">\n%s\n        </ol>\n'
            '%s%s'
            '      </div>\n%s\n'
            '    </article>'
            % (" tb-ablauf-zusatz" if a.get("zusatz") else "", a["id"], art, key, html.escape(a["titel"]["de"]),
               t.setze("bt.nutzen_label", x["nutzen_label"]), key, html.escape(a["nutzen"]["de"]), schritte, hinweis,
               "" if a.get("zusatz") else  # Zusatz: kein eigener Preis und kein eigener Knopf (gehört zum Paket)
               '        <p class="tb-preis"><span data-i18n-html="b.preiszeile">%s</span> · <a href="#angebote" data-i18n="bt.stufen_titel">%s</a></p>\n'
               '        <p class="bn-aktion">%s</p>\n' % (preiszeile, html.escape(x["stufen_titel"]["de"]), knopf),
               tief_mockup(t, key, a["mockup"]) if a.get("mockup") else ""))
    return karte, bloecke


def modul_abschnitt(t, n, mods, allg, slug):
    """Abschnitt «Bald verfügbar» (Lionel 13.12.2026): Module, die noch nicht im Katalog stehen, nur auf ihrer Branchenseite.
    Je Modul ein Ablauf-Block wie im Tiefenausbau (Nutzen, vier Schritte, Hinweis, Beispiel-Dokument), Preis aus
    branchen_neu/_module.json und Knopf «Bald verfügbar: vormerken» zum Anfrageformular (Thema vorausgefüllt)."""
    bloecke = []
    for i, m in enumerate(n["module"], 1):
        md = mods.get(m["modul"])
        if not md:
            raise SystemExit("%s: Modul %s fehlt in %s" % (DATEI, m["modul"], MODUL_DATEI))
        a, key = m["ablauf"], "bm.a%d" % i
        if len(a["schritte"]) != 4:
            raise SystemExit("%s: Modul %s braucht genau 4 Schritte" % (DATEI, m["modul"]))
        # Bausteine ohne Staffeln (E-172): Preise sind nur Vorschläge und erscheinen nirgends, darum keine Preiszeile
        preis = {"p%d" % j: chf_rappen(s["preis_monat_rappen"]) for j, s in enumerate(md.get("staffeln", []), 1)}
        if not md.get("bald", True) and md.get("staffeln"):
            # Modul ist inzwischen bestellbar: Preiszeile wie die übrigen Pakete, Knopf zum Konfigurator
            md = dict(md, preis=allg["b.preiszeile"], bestellbar=True)
            preis = {"monat": preis["p1"]}
        schritte = "\n".join('          <li data-i18n="%s.s%d">%s</li>' % (key, j, t.setze("%s.s%d" % (key, j), s)) for j, s in enumerate(a["schritte"], 1))
        hinweis = ('        <p class="tb-hinweis" data-i18n="%s.h">%s</p>\n' % (key, t.setze(key + ".h", a["hinweis"])) if a.get("hinweis") else "")
        bloecke.append(
            '    <article class="tb-ablauf bn-angebot tb-modul" id="bm-%s">\n'
            '      <div class="tb-text">\n'
            '        <p class="tb-art">%s <span data-i18n="%s.name">%s</span></p>\n'
            '        <h3 class="bn-angebot-name" data-i18n="%s.t">%s</h3>\n'
            '        <p class="tb-nutzen"><strong data-i18n="b.m.nutzen">%s</strong> <span data-i18n="%s.n">%s</span></p>\n'
            '        <ol class="tb-schritte">\n%s\n        </ol>\n%s'
            '%s'
            '        <p class="bn-aktion">%s</p>\n'
            '      </div>\n%s\n'
            '    </article>'
            % (a["id"], ('<span class="bn-marke" data-i18n="b.paket">Paket</span>' if md.get("bestellbar") else
                         '<span class="bn-marke tb-marke-bald" data-i18n="b.m.label">%s</span>' % t.setze("b.m.label", allg["b.m.label"])),
               key, t.setze(key + ".name", md["name"]),
               key, t.setze(key + ".t", a["titel"]), t.setze("b.m.nutzen", allg["b.m.nutzen"]), key, t.setze(key + ".n", a["nutzen"]),
               schritte, hinweis,
               ('        <p class="tb-preis" data-i18n-html="%s.preis">%s</p>\n' % (key, t.setze(key + ".preis", md["preis"], roh=True, fmt=preis))
                if md.get("preis") else ""),
               ('<a href="/konfigurator/?branche=%s" class="btn-s" data-i18n="b.zusammenstellen">%s</a>' % (slug, t.setze("b.zusammenstellen", allg["b.zusammenstellen"]))
                if md.get("bestellbar") else
                '<a href="#anfrage" class="btn-s" data-anfrage-thema data-vormerken="%s" data-i18n="b.vormerken">%s</a>' % (m["modul"], t.setze("b.vormerken", allg["b.vormerken"]))),
               tief_mockup(t, key, a["mockup"])))
    return ('<section id="bald" class="bn-flaeche tb-bald" aria-labelledby="bm-titel">\n'
            '  <span class="bn-label" data-i18n="b.m.label">%s</span>\n'
            '  <h2 id="bm-titel" data-i18n="b.m.titel">%s</h2>\n'
            '  <p class="bn-lead" data-i18n="b.m.lead">%s</p>\n'
            '  <div class="tb-bloecke">\n%s\n  </div>\n'
            '</section>'
            % (t.setze("b.m.label", allg["b.m.label"]), t.setze("b.m.titel", allg["b.m.titel"]), t.setze("b.m.lead", allg["b.m.lead"]), "\n".join(bloecke)))


def tief_abschnitt(t, x, bloecke, weitere, allg):
    """Abschnitt «Abläufe» im Tiefenausbau: Blöcke des Branchenpakets, danach die übrigen Abläufe nach Mass (falls vorhanden)."""
    rest = [a for a in weitere if a.startswith("    <article")]
    anker = [a for a in weitere if not a.startswith("    <article")]
    return ('<section id="ablaeufe" class="bn-flaeche tb-ablaeufe">\n%s'
            '  <span class="bn-label" data-i18n="b.ablaeufe.label">Abläufe</span>\n'
            '  <h2 data-i18n="bt.ablaeufe_titel">%s</h2>\n'
            '  <p class="bn-lead" data-i18n="bt.ablaeufe_lead">%s</p>\n'
            '  <div class="tb-bloecke">\n%s\n  </div>\n%s'
            '</section>'
            % ("".join("  " + a + "\n" for a in anker), t.setze("bt.ablaeufe_titel", x["ablaeufe_titel"]), t.setze("bt.ablaeufe_lead", x["ablaeufe_lead"]),
               "\n".join(bloecke),
               ('  <h3 class="tb-weitere-titel" data-i18n="bt.weitere_titel">%s</h3>\n  <div class="bn-ablaeufe">\n%s\n  </div>\n'
                % (t.setze("bt.weitere_titel", x["weitere_titel"]), "\n".join(rest))) if rest else ""))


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
    """Block «allgemein» (branchen_neu.json, branchen_neu/_allgemein.json) und alle Branchendateien branchen_neu/<slug>.json.

    Aktiv ist jede Datei, deren Name nicht mit «_» beginnt, ausser sie setzt "aktiv": false (keine Liste mehr pflegen)."""
    d = json.loads((root / DATEI).read_text(encoding="utf-8"))
    d["allgemein2"] = {}
    for f in sorted((root / ORDNER).glob("*.json")):
        inhalt = json.loads(f.read_text(encoding="utf-8"))
        if f.stem == "_allgemein":
            d["allgemein2"] = inhalt
        elif f.stem.startswith("_"):
            continue  # Hilfsdateien
        elif inhalt.get("aktiv") is False:
            continue
        elif not re.fullmatch(r"[a-z0-9-]+", f.stem) or f.stem in d["branchen"]:
            raise SystemExit("%s: %s ungültig oder doppelt" % (ORDNER, f.stem))
        else:
            d["branchen"][f.stem] = inhalt
    return d


# Pflichtfelder einer Branche ohne Eintrag in branchen.json/artikel.json (neue Branche = nur diese Datei)
NUR_JSON_FELDER = ("name", "nutzen", "kurzantwort", "faq", "meta", "aktualisiert", "weitere")


def eintrag_aus_json(slug, n):
    """Eintrag im Format von branchen.json für eine Branche, die nur als branchen_neu/<slug>.json existiert.

    Deutsche Texte kommen aus den Feldern «de» (kurzantwort.de, faq[].frage.de/antwort.de, schweiz.de, meta.de);
    optional: kurz {de}, beschreibung {de}; quellen [{titel {de,fr,it,en}, url {de,fr,it,en}}] rendert baue(). Die Felder de_quelle werden hier gesetzt,
    weil es keine zweite deutsche Quelle gibt."""
    fehlt = [k for k in NUR_JSON_FELDER if not n.get(k)]
    fehlt += [k for k in ("kurzantwort",) if not n.get(k, {}).get("de")]
    fehlt += ["faq %d frage/antwort.de" % i for i, f in enumerate(n.get("faq", []), 1)
              if not f.get("frage", {}).get("de") or not f.get("antwort", {}).get("de")]
    if not n.get("meta", {}).get("de", {}).get("title") or not n.get("meta", {}).get("de", {}).get("desc"):
        fehlt.append("meta.de.title/desc")
    if fehlt:
        raise SystemExit("%s/%s.json (neue Branche ohne branchen.json): %s fehlt" % (ORDNER, slug, ", ".join(fehlt)))
    de = lambda w: w["de"] if isinstance(w, dict) else w
    n["kurzantwort"]["de_quelle"] = n["kurzantwort"]["de"]
    for f in n["faq"]:
        f["de_quelle"] = f["frage"]["de"]
    b = {"slug": slug, "name": de(n["name"]), "fuer": de(n["name"]), "kurz": de(n.get("kurz") or n["nutzen"]),
         "beschreibung": de(n.get("beschreibung") or n["nutzen"]), "intro": de(n["nutzen"]),
         "seo_titel": n["meta"]["de"]["title"], "seo_beschreibung": n["meta"]["de"]["desc"],
         "besonderheit": {"titel": de(n["karten"][0]["titel"]), "text": de(n["karten"][0]["text"])},
         "probleme": [{"titel": de(k["titel"]), "text": de(k["text"])} for k in n["karten"]],
         "szenarien": [{"titel": de(a["titel"]), "text": de(a["beispiel"])} for a in n["ablaeufe"]],
         "produkte": [s for s in n["weitere"] if not s.startswith("/")][:3], "kurzantwort": n["kurzantwort"]["de"],
         "faq": [{"frage": f["frage"]["de"], "antwort": f["antwort"]["de"]} for f in n["faq"]],
         "aktualisiert": n["aktualisiert"], "quellen": [], "nur_json": True}  # Quellen rendert baue() je Sprache
    if n.get("schweiz", {}).get("de"):
        b["schweiz"] = n["schweiz"]["de"]
        n["schweiz"]["de_quelle"] = b["schweiz"]
    return b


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
        # Nachricht an Kundinnen und Kunden (deutscher Text in «») als Chat- oder SMS-Blase, gleich mit und ohne JavaScript
        blase = ' class="bn-blase"' if text["de"].lstrip().startswith("«") else ""
        innen += '<span%s data-i18n="%s.%d.x">%s</span>' % (blase, key, i, t.setze("%s.%d.x" % (key, i), text))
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


KONFIGURATOR = "/konfigurator/"


def aktion_knopf(t, slug, q, ctx, n, allg):
    """Knöpfe (Auftrag Lionel 12.12.2026, einheitlich auf allen Branchenseiten): Hauptknopf «Paket zusammenstellen» auf
    /konfigurator/?branche=<slug> (Vorwahl: assets/konfigurator-schritte.js), Nebenknopf «Anfrage senden» zum Formular.

    - Paket mit Katalogstatus «bald»: Hauptknopf «Bald verfügbar: vormerken» zum Anfrageformular (nichts bestellbar).
    - ohne Paket oder ohne Rechner: Hauptknopf «Anfrage senden».
    Keine Zeitangabe zur Einrichtung mehr beim Knopf (früher «Nach Zahlungseingang in wenigen Minuten selbst eingerichtet.»).
    """
    neben = '<a href="#anfrage" class="btn-s" data-i18n="b.anfrage">Anfrage senden</a>'
    if q and n.get("rechner") and not ctx.get("bald"):
        text = t.setze("b.zusammenstellen", allg["b.zusammenstellen"])
        href = "%s?branche=%s" % (KONFIGURATOR, slug)
        knopf = '<a href="%s" class="btn-p%%s" data-i18n="b.zusammenstellen" data-konfigurator="%s">%s</a>' % (href, slug, text)
        return {"held": (knopf % ' bn-haupt" id="bn-haupt') + neben, "paket": knopf % "", "leiste": knopf % " bn-leiste-knopf"}
    if q and n.get("rechner") and ctx.get("bald"):
        text = t.setze("b.vormerken", allg["b.vormerken"])
        pid = n["tief"]["paket"] if n.get("tief") else n.get("paket") or slug
        knopf = '<a href="#anfrage" class="btn-p%%s" data-vormerken="%s" data-i18n="b.vormerken">%s</a>' % (pid, text)
        return {"held": knopf % ' bn-haupt" id="bn-haupt', "paket": knopf % "", "leiste": knopf % " bn-leiste-knopf"}
    knopf = '<a href="#anfrage" class="btn-p%s" data-i18n="b.anfrage">Anfrage senden</a>'
    return {"held": knopf % ' bn-haupt" id="bn-haupt', "paket": knopf % "", "leiste": knopf % " bn-leiste-knopf"}


def chf_ganz(franken):
    # «CHF 1'140» wie katalog.chf, für Beträge aus dem Rechner (ganze Franken)
    return "CHF " + "{:,}".format(int(round(franken))).replace(",", "'")


RECHNER_GRENZEN = {"stunden_monat": (0.5, 80), "stundensatz": (30, 250)}


def pruefe_rechner(slug, r):
    """Werte des Rechners vorhanden und plausibel (auch für pruefe_branchen.py)."""
    fehler = []
    if not isinstance(r, dict):
        return ["rechner fehlt"]
    for k, (lo, hi) in RECHNER_GRENZEN.items():
        w = r.get(k)
        if not isinstance(w, (int, float)) or isinstance(w, bool) or not lo <= w <= hi:
            fehler.append("rechner.%s fehlt oder ausserhalb %s bis %s" % (k, lo, hi))
    for s in ("de",) + SPRACHEN:
        if not (r.get("taetigkeit") or {}).get(s):
            fehler.append("rechner.taetigkeit.%s fehlt" % s)
    return fehler


def rechner_html(t, n, q, ctx, allg, preiszeile, paket_name, mwst):
    """Mini-Rechner «Was kostet Sie das heute?»: Stunden × Stundensatz pro Monat neben dem kleinsten Monatspreis des Pakets.

    Ohne JavaScript steht das Beispiel fertig gerechnet da; assets/branche.js rechnet bei Eingabe neu (nur Zahlen,
    die Texte bleiben übersetzbar). Der Paketpreis kommt aus dem Katalog (ctx["preis_rappen"]), nie von Hand."""
    r = n.get("rechner")
    if not (q and r):
        return ""
    fehler = pruefe_rechner(n.get("slug", ""), r)
    if fehler:
        raise SystemExit("%s: %s" % (DATEI, "; ".join(fehler)))
    heute = r["stunden_monat"] * r["stundensatz"]
    preis = ctx["preis_rappen"] / 100
    mehr = heute > preis

    def zahl(w):
        return ("%g" % w)
    return ('<section id="rechner" class="bn-rechner" aria-labelledby="bn-rechner-titel" data-rechner data-preis-rappen="%d">\n'
            '  <span class="bn-label" data-i18n="b.rechner.label">%s</span>\n'
            '  <h2 id="bn-rechner-titel" data-i18n="b.rechner.titel">%s</h2>\n'
            '  <p class="bn-lead"><span data-i18n="b.rechner.taetigkeit">%s</span> <span data-i18n="bn.rechner.taetigkeit">%s</span></p>\n'
            '  <div class="bn-r-form">\n'
            '    <p class="bn-r-feld"><label for="bn-r-stunden" data-i18n="b.rechner.stunden">%s</label>'
            '<input id="bn-r-stunden" type="number" inputmode="decimal" min="0" max="400" step="0.5" value="%s" data-r="stunden"></p>\n'
            '    <p class="bn-r-feld"><label for="bn-r-satz" data-i18n="b.rechner.satz">%s</label>'
            '<input id="bn-r-satz" type="number" inputmode="decimal" min="0" max="1000" step="5" value="%s" data-r="satz"></p>\n'
            '  </div>\n'
            '  <div class="bn-r-ergebnis" aria-live="polite" aria-atomic="true">\n'
            '    <p class="bn-r-zeile"><span data-i18n="b.rechner.heute">%s</span> <strong data-r="heute">%s</strong> '
            '<span data-i18n="b.rechner.monat">%s</span></p>\n'
            '    <p class="bn-r-zeile"><span data-i18n="b.paket">Paket</span> <span data-i18n="b.q.auf">«</span><span data-i18n="bn.paket_name">%s</span><span data-i18n="b.q.zu">»</span>: '
            '<span class="bn-r-preis" data-i18n-html="b.preiszeile">%s</span></p>\n'
            '    <p class="bn-r-fazit" data-r="mehr"%s data-i18n="b.rechner.mehr">%s</p>\n'
            '    <p class="bn-r-fazit" data-r="weniger"%s data-i18n="b.rechner.weniger">%s</p>\n'
            '  </div>\n'
            '  <p class="bn-klein"><span data-i18n="b.rechner.hinweis">%s</span></p>\n'
            '</section>\n\n'
            % (ctx["preis_rappen"], html.escape(allg["b.rechner.label"]["de"]), html.escape(allg["b.rechner.titel"]["de"]),
               html.escape(allg["b.rechner.taetigkeit"]["de"]), t.setze("bn.rechner.taetigkeit", r["taetigkeit"]),
               html.escape(allg["b.rechner.stunden"]["de"]), zahl(r["stunden_monat"]),
               html.escape(allg["b.rechner.satz"]["de"]), zahl(r["stundensatz"]),
               html.escape(allg["b.rechner.heute"]["de"]), chf_ganz(heute), html.escape(allg["b.rechner.monat"]["de"]),
               paket_name, preiszeile, "" if mehr else " hidden", html.escape(allg["b.rechner.mehr"]["de"]),
               " hidden" if mehr else "", html.escape(allg["b.rechner.weniger"]["de"]),
               html.escape(allg["b.rechner.hinweis"]["de"])))


FRISTEN_VORSCHAU = {"bauunternehmen": "bau", "malerei-gipserei": "maler-gipser", "elektro-handwerk": "elektro",
                    "sanitaer-heizung": "sanitaer-heizung", "gartenbau": "gartenbau", "treuhaender": "treuhand",
                    "immobilienverwaltungen": "immobilien", "reinigung-hauswartung": "reinigung"}
FRISTEN_TEXT = {
    "de": 'Fristen 2027 mit Gesetzesstelle und Kalenderdatei: <a href="%s">Fristen-Vorschau 2027 ansehen</a>. Orientierung, keine Rechtsberatung.',
    "fr": 'Délais 2027 avec disposition légale et fichier de calendrier : <a href="%s">voir l’aperçu des délais 2027</a> (en allemand). Orientation, pas de conseil juridique.',
    "it": 'Scadenze 2027 con disposizione di legge e file calendario: <a href="%s">vedere la panoramica delle scadenze 2027</a> (in tedesco). Orientamento, nessuna consulenza legale.',
    "en": 'Deadlines 2027 with legal provision and calendar file: <a href="%s">view the 2027 deadline overview</a> (in German). Orientation, not legal advice.',
}


def baue(b, n, allg, ctx):
    """b: Eintrag aus branchen.json, n: Block aus branchen_neu.json, allg: Block «allgemein», ctx: Werte aus build.py."""
    slug = b["slug"]
    # Aufbau 2 (Auftrag Lionel 06.12.2026, alle Branchen ausser Garagen): Kurzantwort direkt unter dem ersten Bildschirm,
    # zusätzliche gemeinsame Texte aus branchen_neu/_allgemein.json, eigene Texte je Branche im Block «allgemein»
    v2 = n.get("aufbau") == 2
    if v2:
        allg = dict(allg, **ctx.get("allgemein2", {}))
    allg = dict(allg, **n.get("allgemein", {}))
    # Abläufe nach Mass, die ein Modul ersetzt (Feld «ersetzt_durch»), fallen weg, sobald das Modul bestellbar ist (Lionel 13.12.2026)
    weg = [a for a in n["ablaeufe"] if a.get("ersetzt_durch") and not ctx.get("module", {}).get(a["ersetzt_durch"], {}).get("bald", True)]
    if weg:
        n = dict(n, ablaeufe=[a for a in n["ablaeufe"] if a not in weg])
    tief = n.get("tief")
    if tief or n.get("module"):
        allg = dict(allg, **ctx["tief_allgemein"])
    t = Texte()
    for key, werte in allg.items():
        if key in ("b.preiszeile", "b.preiszeile.bald", "b.leiste", "b.ka.stand", "b.langtext.hinweis", "b.weitere.ab", "b.weitere.ab.bald",
                   "b.mwst") or key.startswith(("b.testlauf.", "b.t.")):
            continue
        t.setze(key, werte, roh=True)
    # MWST-Hinweis wörtlich aus dem Katalog (E-59), übersetzt über katalog.py; steht bei jedem Preis der Seite
    mwst = t.setze("b.mwst", ctx["mwst"]) if ctx.get("mwst") else html.escape(allg["b.mwst"]["de"])
    # Preis nur aus dem Katalog (build.py branchen_preis: Paket und kleinster Monatspreis); kein Testlauf, keine Einrichtung
    q, monat = ctx["preis"] or (None, None)
    if q:
        preis = {"monat": monat}
        preiszeile = t.setze("b.preiszeile", allg["b.preiszeile.bald" if ctx.get("bald") else "b.preiszeile"], roh=True, fmt=preis)
        leiste = t.setze("bn.leiste", allg["b.leiste"], fmt=preis)
    else:
        # ohne Paket (Zuordnung in build.py BRANCHEN_PAKET): Preis nach Aufwand, keine Laufzeit
        preis = {}
        preiszeile = t.setze("b.preiszeile", allg["b.preis.aufwand"], roh=True)
        leiste = t.setze("bn.leiste", allg["b.leiste.aufwand"])
    monat_katalog = monat
    if tief:
        # Branchenpaket mit Stufen (Katalog oder Entwurf): kleinster Monatspreis im Kopf, in der Leiste und im Rechner
        tp = ctx["tief_paket"]
        monat = chf_rappen(tp["stufen"][0]["preis_monat_rappen"])
        preis = {"monat": monat}
        preiszeile = t.setze("b.preiszeile", allg["b.preiszeile.bald" if tp["bald"] else "b.preiszeile"], roh=True, fmt=preis)  # wie die übrigen Pakete (ohne Einrichtungsgebühr, Lionel 13.12.2026)
        leiste = t.setze("bn.leiste", allg["b.leiste"], fmt=preis)
        if not any("kostet" in f["frage"] and "«%s»" % tp["name"]["de"] in f["antwort"] for f in b["faq"]):
            raise SystemExit("%s %s: Preisfrage nennt das Paket «%s» nicht" % (DATEI, slug, tp["name"]["de"]))
    # Keine Kennzeichnung «Sofort startbereit» und keine Zeitangabe zur Einrichtung auf der Branchenseite (Auftrag Lionel 12.12.2026)
    stand_iso = ctx.get("stand") or b["aktualisiert"]
    stand_ch = datetime.date.fromisoformat(stand_iso).strftime("%d.%m.%Y")
    stand = t.setze("b.ka.stand", allg["b.ka.stand"], roh=True, fmt={"iso": stand_iso, "ch": stand_ch})

    # Prüfung: deutsche Grundlagen unverändert?
    pruefe_quelle(slug, "Kurzantwort", n["kurzantwort"], b["kurzantwort"])
    if b.get("schweiz"):
        pruefe_quelle(slug, "Schweiz-Text", n["schweiz"], b["schweiz"])
    if v2 and not b.get("nur_json"):
        pruefe_quelle(slug, "Preistext", {"de_quelle": n["preis_text"].get("de_quelle", "").replace("%(monat)s", monat_katalog or "")}, ctx["preis_text"])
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
    paket_name = t.setze("bn.paket_name", ctx["tief_paket"]["name"] if tief else n["paket_name"])
    aktion = aktion_knopf(t, slug, q, ctx, n, allg)
    paket_kurz = ('    <div class="bn-paket-kurz">\n'
                  '      <p class="bn-paket-titel"><span data-i18n="b.paket">Paket</span> <span data-i18n="b.q.auf">«</span><span data-i18n="bn.paket_name">%s</span><span data-i18n="b.q.zu">»</span></p>\n'
                  '      <p class="bn-preis" data-i18n-html="b.preiszeile">%s</p>\n'
                  '      <p class="bn-aktion">%s</p>\n'
                  '    </div>' % (paket_name, preiszeile, aktion["held"]))

    # Nutzenkarten: Daten bleiben (eintrag_aus_json, Übersicht), auf der Seite entfallen sie seit 12.12.2026 (Seite kürzer)
    if len(n["karten"]) != 3:
        raise SystemExit("%s %s: genau drei Nutzenkarten" % (DATEI, slug))

    # Abläufe als animierte Schritte
    ablaeufe = []
    gezeigt = set()
    for i, a in enumerate(n["ablaeufe"], 1):
        if tief and a.get("paket"):
            continue  # im Tiefenausbau ersetzt das Branchenpaket den bisherigen Paket-Ablauf
        if v2 and a.get("de_quelle"):
            # Aufbau 2: Anker wie bisher (#ba-<id> aus branchen_ablaeufe.json), Links von /unternehmen/ und Startseite bleiben gültig
            a = dict(a, id=quell_ablaeufe[a["de_quelle"]]["id"])
        gezeigt.add(a["id"])
        key = "bn.a%d" % i
        marke = ('<span class="bn-marke" data-i18n="b.paket">Paket</span> ' if a.get("paket") else "")
        kopf = ('        <h3 id="ba-%s">%s<span data-i18n="%s.t">%s</span></h3>\n'
                % (a["id"], marke, key, t.setze(key + ".t", a["titel"])))
        f = fluss_html(t, key + ".s", [(None, s) for s in a["schritte"]], klasse=" bn-fluss-klein", kopf=kopf, marke=False)
        bsp = ('      <p class="bn-bsp"><span class="bn-bsp-marke" data-i18n="b.beispiel">Beispiel mit erfundenen Daten</span> '
               '<span data-i18n="%s.b">%s</span></p>' % (key, t.setze(key + ".b", a["beispiel"])))
        if a.get("nach_mass"):   # E-91 Punkt 5: Fristen sind kein Teil des Abos
            bsp += '\n      <p class="bn-nach-mass" data-i18n="b.nach_mass">%s</p>' % t.setze("b.nach_mass", allg["b.nach_mass"])
        ablaeufe.append('    <article class="bn-ablauf">\n%s\n%s\n    </article>' % (f, bsp))

    if v2:
        # Alte Sprungziele (Paketseiten, /unternehmen/, /branchen/, Startseite) landen im Abschnitt Abläufe
        alias = ["ablauf", "ablauf-beispiel", "ablauf-1", "ablauf-2", "ablauf-3"] + \
                ["ba-%s" % x["id"] for x in ctx["ablaeufe"]["ablaeufe"] if x["id"] not in gezeigt]
        ablaeufe.insert(0, "".join('<span class="bn-anker" id="%s"></span>' % x for x in alias))

    # Abschnitt «Ihre Angebote für <Branche>» (Auftrag Lionel 12.12.2026): direkt nach dem Kopf, eine Karte je Angebot.
    # Paket: Name, Preis und Laufzeit aus dem Katalog, Leistungen, Hauptknopf zum Konfigurator. Jeder weitere Ablauf der
    # Branche: Name, Schritt «Automatik» des Ablaufs als Nutzen (was vorbereitet wird), Preisangabe wie bisher («Preis nach Aufwand, Richtwert auf
    # Anfrage»; ist der Ablauf ein Paket im Katalog, dessen Monatspreis), Knopf «Anfrage dazu» mit vorausgefülltem Thema.
    leistungen = "\n".join('      <li><strong data-i18n="bn.l%d.t">%s</strong> <span data-i18n="bn.l%d.x">%s</span></li>'
                           % (i, t.setze("bn.l%d.t" % i, l["titel"]), i, t.setze("bn.l%d.x" % i, l["text"]))
                           for i, l in enumerate(n["paket_leistungen"], 1))
    marke_paket = '<span class="bn-marke" data-i18n="b.paket">Paket</span>'
    # E-243 (Lionel 29.12.2026): Was noch fehlt, steht höchstens einmal pro Seite in einer Zeile «Kommt als Nächstes»,
    # nach der Leistungsliste des Pakets; nie im Fliesstext. Feld «kommt» je Branche (vier Sprachen), leer = keine Zeile.
    kommt = ""
    if n.get("kommt"):
        vor = {"de": "Kommt als Nächstes (in Vorbereitung): ", "fr": "Prochainement (en préparation) : ",
               "it": "In arrivo (in preparazione): ", "en": "Coming next (in preparation): "}
        kommt = ('    <p class="kommt-naechstes" data-i18n="bn.kommt">%s</p>\n'
                 % t.setze("bn.kommt", {s_: vor[s_] + n["kommt"][s_] for s_ in vor}))
    paket = ('    <article class="bn-paket bn-angebot-paket">\n    <div class="bn-paket-kopf">\n'
             '      <p class="bn-angebot-art">%s</p>\n'
             '      <h3 class="bn-angebot-name"><span data-i18n="b.q.auf">«</span><span data-i18n="bn.paket_name">%s</span><span data-i18n="b.q.zu">»</span></h3>\n'
             '      <p class="bn-preis" data-i18n-html="b.preiszeile">%s</p>\n'
             '%s'
             '      <p class="bn-aktion">%s<a class="bn-textlink" href="%s" data-i18n="bn.paket_link">%s</a></p>\n'
             '    </div>\n    <ul class="bn-leistungen">\n%s\n    </ul>\n%s    </article>'
             % (marke_paket, paket_name, preiszeile,
                '      <p class="bn-laufzeit" data-i18n="b.laufzeit">%s</p>\n' % html.escape(allg["b.laufzeit"]["de"]) if q else "",
                aktion["paket"], q["pfad"] if q else n["paket_pfad"], t.setze("bn.paket_link", n["paket_link"]), leistungen, kommt))
    angebote = [paket]
    if tief:
        karte, bloecke = tief_teile(t, slug, n, ctx["tief_paket"], allg, aktion, preiszeile, paket_name)
        if kommt:
            i_ = karte.rfind("</article>")
            karte = karte[:i_] + kommt + karte[i_:] if i_ >= 0 else karte + "\n" + kommt
        angebote = [karte]
    als_karte = set()
    for i, a in enumerate(n["ablaeufe"], 1):
        if a.get("paket"):
            continue
        key = "bn.a%d" % i
        pfad = "/%s/" % a["id"]
        pp = ctx.get("paket_preise", {}).get(pfad)
        if pp:
            # Ablauf ist ein Paket im Katalog: Monatspreis aus dem Katalog, nie «nach Aufwand»
            als_karte.add(pfad)
            preis_k = '<p class="bn-preis bn-angebot-preis" data-i18n-html="%s.preis">%s</p>' % (
                key, t.setze(key + ".preis", allg["b.preiszeile.bald" if pp["bald"] else "b.preiszeile"], roh=True, fmt={"monat": pp["monat"]}))
        else:
            preis_k = '<p class="bn-angebot-preis" data-i18n="b.preis.aufwand">%s</p>' % html.escape(allg["b.preis.aufwand"]["de"])
        mass = ('\n      <p class="bn-nach-mass" data-i18n="b.nach_mass">%s</p>' % t.setze("b.nach_mass", allg["b.nach_mass"])
                if a.get("nach_mass") else "")
        if pp and aktion["paket"].startswith('<a href="%s' % KONFIGURATOR):
            # Paket aus dem Katalog: gleiche Kennzeichnung und gleicher Knopf wie das Paket der Branche
            marke = marke_paket
            knopf = aktion["paket"]
        else:
            marke = '<span class="bn-marke bn-marke-ablauf" data-i18n="b.ablauf">%s</span>' % t.setze("b.ablauf", allg["b.ablauf"])
            knopf = '<a href="#anfrage" class="btn-s" data-anfrage-thema data-i18n="b.anfrage.dazu">%s</a>' % t.setze("b.anfrage.dazu", allg["b.anfrage.dazu"])
        angebote.append('    <article class="bn-angebot">\n'
                        '      <p class="bn-angebot-art">%s</p>\n'
                        '      <h3 class="bn-angebot-name" data-i18n="%s.t">%s</h3>\n'
                        '      <p class="bn-angebot-satz" data-i18n="%s.s.2.x">%s</p>\n'
                        '      %s%s\n'
                        '      <p class="bn-aktion">%s</p>\n'
                        '    </article>'
                        % (marke, key, t.setze(key + ".t", a["titel"]), key, t.setze(key + ".s.2.x", a["schritte"][1]), preis_k, mass, knopf))
    weitere = []
    for s in n["weitere"]:
        if s.startswith("/"):
            if s in als_karte:
                continue  # steht schon als Karte im Abschnitt
            # bestellbares Paket (E-91 Punkt 9): Link auf die Paketseite, Preis aus dem Katalog
            pp = ctx["paket_preise"][s]
            k = s.strip("/")
            ab = ' <span data-i18n="bn.w.%s.ab">%s</span>' % (k, t.setze("bn.w.%s.ab" % k, allg["b.weitere.ab.bald" if pp["bald"] else "b.weitere.ab"],
                                                                         fmt={"monat": pp["monat"]}))
            weitere.append('<a href="%s" data-i18n="bn.w.%s">%s</a>%s' % (s, k, t.setze("bn.w." + k, dict(n["weitere_namen"][s], de=pp["name"])), ab))
            continue
        p = ctx["nach_slug"][s]
        namen = dict(n["weitere_namen"][s], de=p["name"])
        ab = ""
        if s in ctx.get("katalog_preise", {}):
            # Paket im Katalog: «(ab CHF 39 pro Monat)» bzw. «(bald)» aus dem Katalog
            ab = ' <span data-i18n="bn.w.%s.ab">%s</span>' % (s, t.setze("bn.w.%s.ab" % s, allg["b.weitere.ab.bald" if ctx["katalog_preise"][s]["bald"] else "b.weitere.ab"],
                                                                                fmt={"monat": ctx["katalog_preise"][s]["monat"]}))
        weitere.append('<a href="/produkte/%s/" data-i18n="bn.w.%s">%s</a>%s' % (s, s, t.setze("bn.w." + s, namen), ab))
    # Hinweis «noch nicht im Konfigurator» nur, wenn ein weiteres Paket nicht im Katalog ist
    ohne_preis = [s for s in n["weitere"] if s not in ctx.get("katalog_preise", {}) and not s.startswith("/")]
    weitere_html = ('  <p class="bn-weitere"><strong data-i18n="b.weitere">Weitere Pakete:</strong> %s.%s</p>\n'
                    % (" · ".join(weitere), ' <span data-i18n="b.weitere.preis">%s</span>' % html.escape(allg["b.weitere.preis"]["de"]) if ohne_preis else "")
                    if weitere else "")
    # MWST-Hinweis genau einmal auf der Seite: am Ende des Preisbereichs
    angebote_html = ('<section id="angebote" class="bn-angebote" aria-labelledby="bn-angebote-titel">\n'
                     '  <span class="bn-anker" id="paket"></span><span class="bn-anker" id="automatisierung"></span><span class="bn-anker" id="bausteine"></span>\n'
                     '  <span class="bn-label" data-i18n="b.angebote.label">%s</span>\n'
                     '  <h2 id="bn-angebote-titel" data-i18n="bn.angebote.titel">%s</h2>\n%s'
                     '  <div class="bn-angebote-raster">\n%s\n  </div>\n%s'
                     '  <p class="bn-klein bn-mwst" data-i18n="b.mwst">%s</p>\n'
                     '  <span hidden id="bn-anfrage-zu" data-i18n="b.anfrage.zu">%s</span>\n'
                     '</section>\n\n'
                     % (t.setze("b.angebote.label", allg["b.angebote.label"]),
                        t.setze("bn.angebote.titel", tief["titel"] if tief else {s: allg["b.angebote.titel"][s] % n["name"][s] for s in ("de",) + SPRACHEN}),
                        '  <p class="bn-lead" data-i18n="bt.lead">%s</p>\n' % t.setze("bt.lead", tief["lead"]) if tief else "",
                        "\n".join(angebote), weitere_html, mwst, t.setze("b.anfrage.zu", allg["b.anfrage.zu"])))

    # Kurzantwort (GEO), Schweiz, FAQ
    t.nur_uebersetzung("bn.ka", n["kurzantwort"])
    # «Kurz gesagt» ohne Preis (der Preis steht nur im Abschnitt «Ihre Angebote», Auftrag Lionel 12.12.2026)
    kurzantwort = ('  <div class="kurzantwort bn-kurz" id="kurz-gesagt">\n    <p class="ka-titel" data-i18n="b.ka.titel">Kurz gesagt</p>\n'
                   '    <p class="ka-text" data-i18n="bn.ka">%s</p>\n'
                   '    <p class="ka-stand" data-i18n-html="b.ka.stand">%s</p>\n  </div>'
                   % (html.escape(b["kurzantwort"]), stand))
    if b.get("schweiz"):
        t.nur_uebersetzung("bn.schweiz", n["schweiz"])
    schweiz = ('  <p class="bn-schweiz"><strong data-i18n="b.schweiz">In der Schweiz:</strong> <span data-i18n="bn.schweiz">%s</span></p>\n'
               % html.escape(b["schweiz"]) if b.get("schweiz") else "")
    # «Kurz gesagt» und «In der Schweiz» stehen im Abschnitt Fragen, vor den Fragen (Reihenfolge Auftrag Lionel 12.12.2026)
    fragen_vorne = kurzantwort + "\n" + schweiz
    langtext = ""
    if ctx.get("langtext"):
        langtext = ('<section id="hintergrund" class="bn-langtext">\n  <span class="bn-label" data-i18n="b.langtext.label">Hintergrund</span>\n'
                    '  <p class="bn-klein" data-i18n="b.langtext.hinweis">%s</p>\n  <!-- langtext -->\n%s\n  <!-- /langtext -->\n</section>\n\n'
                    % (t.setze("b.langtext.hinweis", allg["b.langtext.hinweis"], fmt={"datum": ctx["geprueft"]}), ctx["langtext"]))
    faq = []
    for i, (f, u) in enumerate(zip(b["faq"], n["faq"]), 1):
        t.nur_uebersetzung("bn.f%d.q" % i, u["frage"])
        t.nur_uebersetzung("bn.f%d.a" % i, u["antwort"], fmt=preis)
        faq.append('    <div class="bn-frage">\n      <h3 data-i18n="bn.f%d.q">%s</h3>\n      <p data-i18n="bn.f%d.a">%s</p>\n    </div>'
                   % (i, html.escape(f["frage"]), i, html.escape(f["antwort"])))

    quellen_li = ['    <li><a href="%s" target="_blank" rel="noopener">%s</a></li>' % (html.escape(x["url"]), html.escape(x["titel"]))
                  for x in ctx["quellen"]]
    # Quellen aus branchen_neu/<slug>.json: Titel und Adresse je Sprache {de, fr, it, en} (fedlex u. a. haben Sprachfassungen)
    for i, x in enumerate(n.get("quellen", []), 1):
        def a(s, x=x):
            if not x["url"][s].startswith("https://"):
                raise SystemExit("%s/%s.json: Quelle %s nur mit https" % (ORDNER, slug, x["url"][s]))
            return '<a href="%s" target="_blank" rel="noopener">%s</a>' % (html.escape(x["url"][s]), html.escape(x["titel"][s]))
        t.nur_uebersetzung("bn.quelle%d" % i, {s: a(s) for s in SPRACHEN})
        quellen_li.append('    <li data-i18n-html="bn.quelle%d">%s</li>' % (i, a("de")))
    quellen = "\n".join(quellen_li)
    # Linkziel Welle 1 (E-184 Punkt 2): Branchenseite verweist auf ihre Fristen-Vorschau /fristen/<slug>/ (nur Deutsch); Garagen nicht
    fristen_link = ""
    if slug in FRISTEN_VORSCHAU:
        ziel = "/fristen/%s/" % FRISTEN_VORSCHAU[slug]
        t.nur_uebersetzung("bn.fristen", {s: x % ziel for s, x in FRISTEN_TEXT.items()})
        fristen_link = '  <p class="bn-weiterlesen bn-fristen" data-i18n-html="bn.fristen">%s</p>\n' % (FRISTEN_TEXT["de"] % ziel)
    weiterlesen = fristen_link + ('  <p class="bn-weiterlesen"><strong data-i18n="b.weiterlesen">Weiterlesen:</strong> %s</p>'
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
        "ablaeufe_abschnitt": ABLAEUFE_ABSCHNITT % "\n".join(ablaeufe) if not tief else tief_abschnitt(t, tief, bloecke, ablaeufe, allg),
        "angebote": angebote_html,
        "fragen_vorne": fragen_vorne,
        "stil2": (STIL2 if v2 else "") + (TIEF_KOPF if tief or n.get("module") else ""),
        "bald_abschnitt": "\n" + modul_abschnitt(t, n, ctx["module"], allg, slug) if n.get("module") else "",
        "langtext": langtext,
        "faq": "\n".join(faq),
        "quellen": quellen,
        "weiterlesen": weiterlesen,
        "anfrage_lead": html.escape(allg["b.anfrage.lead"]["de"]),
        "anfrage": anfrage,
        "paket_name": paket_name,
        "leiste": leiste,
        "leiste_knopf": aktion["leiste"],
        "rechner": rechner_html(t, n, q, ctx, allg, preiszeile, paket_name, mwst),
        "sprachen_js": sprachen_js,
    })
    meta = {s: {k: v.replace("%(monat)s", monat or "") for k, v in n["meta"][s].items()} for s in SPRACHEN}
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
    main = re.sub(r"<!-- (quelle|langtext) -->.*?<!-- /\1 -->", "", main, flags=re.S)
    for s in ("de",) + SPRACHEN:
        texte = [main] if s == "de" else list(t.dict[s].values())
        for text in texte:
            m = VERBOTEN.search(text if s == "de" else str(text))
            if m and not text.startswith("Gratis-Werkzeug") and "Outil ou modèle gratuit" not in text \
                    and "Strumento o modello gratuito" not in text and "Free tool or template" not in text:
                fehler.append("Angebotswort «%s» (%s)" % (m.group(0), s.upper()))
    if fehler:
        raise SystemExit("/branchen/%s/ (neuer Aufbau):\n  %s" % (slug, "\n  ".join(fehler)))
