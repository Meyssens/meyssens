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

import gesundheit_entfernt as GE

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
# Endtext 05b (mail, 30.12.2026): je Branche Paket, Nutzen-Satz und Beispiel-Entwurf (erfundene Daten); von lade() gefüllt
E05B_DATEI = "_endtext05b.json"
E05B = {}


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
# Handy kürzer (Lionel 30.12.2026: Seiten am Handy höchstens rund 7000 px, Agent F1): Ablauf-Schritte, Beispiel-Dokumente,
# Fragen und Quellen stehen am Handy hinter <details class="hz"> (zu), am Computer offen wie bisher. Text bleibt im HTML.
# Stile/Skript: assets/handy-kurz.css, assets/handy-kurz.js. Garagen und alter Aufbau: unverändert (NUR_STIL).
HZ_KOPF = ('\n<link rel="stylesheet" href="/assets/handy-kurz.css">'
           '\n<script src="/assets/handy-kurz.js" defer></script>')
HZ_TEXT = {"b.hz.ablauf": {"de": "Ablauf ansehen", "fr": "Voir le déroulement", "it": "Vedere lo svolgimento", "en": "View the steps"},
           "b.hz.beispiel": {"de": "Beispiel ansehen", "fr": "Voir l’exemple", "it": "Vedere l’esempio", "en": "View the example"},
           "b.hz.inhalt": {"de": "Inhalt ansehen", "fr": "Voir le contenu", "it": "Vedere il contenuto", "en": "View the contents"},
           "b.hz.rechner": {"de": "Rechner öffnen", "fr": "Ouvrir le calculateur", "it": "Aprire il calcolatore", "en": "Open the calculator"},
           "b.hz.quellen": {"de": "Quellen ansehen", "fr": "Voir les sources", "it": "Vedere le fonti", "en": "View the sources"},
           "b.hz.hintergrund": {"de": "Hintergrund lesen", "fr": "Lire le contexte", "it": "Leggere il contesto", "en": "Read the background"}}


def hz(t, key, inhalt, einzug="        "):
    """Inhalt am Handy hinter «… ansehen» (zu), am Computer offen (assets/handy-kurz.css)."""
    return ('%s<details class="hz"><summary data-i18n="%s">%s</summary>\n%s%s</details>\n'
            % (einzug, key, t.setze(key, HZ_TEXT[key]), inhalt, einzug))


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
    return hz(t, "b.hz.beispiel", '      <figure class="tb-dok" data-tb-dok>\n'
            '        <div class="tb-dok-kopf"><span class="tb-dok-titel" data-i18n="%s.mt">%s</span>'
            '<span class="tb-dok-marke" data-i18n="b.beispiel">Beispiel mit erfundenen Daten</span></div>\n'
            '        <div class="tb-dok-flaeche" role="img" aria-label="%s" data-i18n-aria="%s.aria">\n'
            '        <ul class="tb-zeilen" aria-hidden="true">\n%s\n        </ul>\n'
            '        <p class="tb-dok-fuss" aria-hidden="true" data-i18n="%s.mf">%s</p>\n'
            '        </div>\n      </figure>\n'
            % (key, t.setze(key + ".mt", m["titel"]), t.setze(key + ".aria", beschr), key, "\n".join(zeilen),
               key, t.setze(key + ".mf", m["fuss"])), "      ").rstrip("\n")


def tief_teile(t, slug, n, tp, allg, aktion, preiszeile, paket_name):
    """Paketkarte mit Stufenpreisen und die Ablauf-Blöcke des Branchenpakets. tp: Paket mit name, einheit, stufen."""
    x = n["tief"]
    stufen = []
    for i, s in enumerate(tp["stufen"], 1):
        bis = "{:,}".format(s["bis"]).replace(",", "'")
        bis_l = {"de": bis, "fr": "{:,}".format(s["bis"]).replace(",", " "), "it": "{:,}".format(s["bis"]).replace(",", "'"), "en": "{:,}".format(s["bis"])}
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
             '%s'
             '      </div>\n'
             '    </article>'
             % (paket_name, t.setze("bt.stufen_titel", x["stufen_titel"]), "\n".join(stufen), html.escape(allg["b.laufzeit"]["de"]),
                aktion["paket"], t.setze("bt.enthalten", x["enthalten"]), hz(t, "b.hz.inhalt", '        <ul class="tb-liste">\n%s\n        </ul>\n' % liste)))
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
            '%s%s'
            '      </div>\n%s\n'
            '    </article>'
            % (" tb-ablauf-zusatz" if a.get("zusatz") else "", a["id"], art, key, html.escape(a["titel"]["de"]),
               t.setze("bt.nutzen_label", x["nutzen_label"]), key, html.escape(a["nutzen"]["de"]),
               hz(t, "b.hz.ablauf", '        <ol class="tb-schritte">\n%s\n        </ol>\n%s' % (schritte, hinweis)),
               "" if a.get("zusatz") else  # Zusatz: kein eigener Preis und kein eigener Knopf (gehört zum Paket)
               '        <p class="tb-preis"><span data-i18n-html="b.preiszeile">%s</span> · <a href="#angebote" data-i18n="bt.stufen_titel">%s</a></p>\n'
               '        <p class="bn-aktion">%s</p>\n' % (preiszeile, html.escape(x["stufen_titel"]["de"]), knopf),
               tief_mockup(t, key, a["mockup"]) if a.get("mockup") else ""))
    return karte, bloecke


# «Bald verfügbar» kurz (Lionel 31.12.2026, Punkt 6): statt Karten mit Schritten und Beispiel-Dokument eine Zeile am Ende von
# «Ihre Angebote»: Namen der noch nicht bestellbaren Module (Katalog bzw. branchen_neu/_module.json) und ein Link zur Anfrage.
BALD_KURZ = {"de": ("<strong>Bald verfügbar</strong>, noch nicht bestellbar: %s.", "Vormerken per Anfrage"),
             "fr": ("<strong>Bientôt disponible</strong>, pas encore commandable : %s.", "Être prévenu par une demande"),
             "it": ("<strong>Presto disponibile</strong>, non ancora ordinabile: %s.", "Essere avvisati con una richiesta"),
             "en": ("<strong>Available soon</strong>, not yet available to order: %s.", "Get notified via an enquiry")}


def modul_abschnitt(t, n, mods, allg, slug):
    """Module der Branche (Lionel 13.12.2026, E-156), seit 31.12.2026 kurz: (Zeile «Bald verfügbar» für «Ihre Angebote»,
    Liste bestellbarer Module als Links für «Weitere Pakete»). Kein eigener Abschnitt, keine Karten mehr."""
    bald, bestellbar, ids = [], [], []
    for m in n["module"]:
        md = mods.get(m["modul"])
        if not md:
            raise SystemExit("%s: Modul %s fehlt in %s" % (DATEI, m["modul"], MODUL_DATEI))
        if m["modul"] in ids:
            continue
        ids.append(m["modul"])
        if not md.get("bald", True) and md.get("staffeln"):
            # inzwischen bestellbar: Link zum Gespräch mit Preis wie die übrigen Pakete (Katalog)
            preis = {"monat": chf_rappen(md["staffeln"][0]["preis_monat_rappen"])}
            k = "bm.%s" % m["modul"]
            bestellbar.append('<a href="/gespraech/" data-i18n="%s.name">%s</a> <span data-i18n="%s.ab">%s</span>'
                              % (k, t.setze(k + ".name", md["name"]), k, t.setze(k + ".ab", allg["b.weitere.ab"], fmt=preis)))
        else:
            bald.append(md["name"])
    if not bald:
        return "", bestellbar
    satz = {s: BALD_KURZ[s][0] % ", ".join(html.escape(x[s]) for x in bald) for s in BALD_KURZ}
    return ('  <p class="bn-bald" id="bald"><span data-i18n-html="b.m.kurz">%s</span> '
            '<a class="bn-textlink" href="#anfrage" data-vormerken="%s" data-i18n="b.m.vormerken">%s</a></p>\n'
            % (t.setze("b.m.kurz", satz, roh=True), "-".join(ids)[:60].rstrip("-"),
               t.setze("b.m.vormerken", {s: BALD_KURZ[s][1] for s in BALD_KURZ}))), bestellbar


TIEF_BALD = {"de": "<strong>Bald verfügbar</strong>, noch nicht bestellbar: %s. Was jeder Ablauf bringt und was er kostet, steht oben unter «Ihre Angebote».",
             "fr": "<strong>Bientôt disponible</strong>, pas encore commandable : %s. Ce que chaque déroulement apporte et son prix figurent plus haut sous « Vos offres ».",
             "it": "<strong>Presto disponibile</strong>, non ancora ordinabile: %s. Che cosa porta ogni flusso e quanto costa è indicato sopra in «Le sue offerte».",
             "en": "<strong>Available soon</strong>, not yet available to order: %s. What each workflow does and what it costs is shown above under “Your options”."}


def tief_bald_kurz(t, x):
    """Branchenpaket noch «bald» (Lionel 31.12.2026, Punkt 6): statt Blöcken mit Schritten und Beispiel-Dokument eine Zeile.
    Die Sprungziele #tb-<id> der Paketkarte bleiben als Anker erhalten."""
    namen = {s: ", ".join(("%s %s" % (x["zusatz_kurz"][s], a["titel"][s])) if a.get("zusatz") else a["titel"][s] for a in x["ablaeufe"])
             for s in ("de",) + SPRACHEN}
    anker = "".join('<span class="bn-anker" id="tb-%s"></span>' % a["id"] for a in x["ablaeufe"])
    return ('  <p class="bn-bald tb-bald-kurz">%s<span data-i18n-html="bt.bald_kurz">%s</span></p>\n'
            % (anker, t.setze("bt.bald_kurz", {s: TIEF_BALD[s] % html.escape(namen[s]) for s in namen}, roh=True)))


def tief_abschnitt(t, x, bloecke, weitere, allg, bald=False):
    """Abschnitt «Abläufe» im Tiefenausbau: Blöcke des Branchenpakets (ist es «bald»: eine Zeile), danach die übrigen Abläufe
    nach Mass (falls vorhanden)."""
    rest = [a for a in weitere if a.startswith("    <article")]
    anker = [a for a in weitere if not a.startswith("    <article")]
    return ('<section id="ablaeufe" class="bn-flaeche tb-ablaeufe">\n%s'
            '  <span class="bn-label" data-i18n="b.ablaeufe.label">Abläufe</span>\n'
            '  <h2 data-i18n="bt.ablaeufe_titel">%s</h2>\n'
            '  <p class="bn-lead" data-i18n="bt.ablaeufe_lead">%s</p>\n'
            '%s%s'
            '</section>'
            % ("".join("  " + a + "\n" for a in anker), t.setze("bt.ablaeufe_titel", x["ablaeufe_titel"]), t.setze("bt.ablaeufe_lead", x["ablaeufe_lead"]),
               tief_bald_kurz(t, x) if bald else '  <div class="tb-bloecke">\n%s\n  </div>\n' % "\n".join(bloecke),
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


def lade(root, mit_entfernten=False):
    """Block «allgemein» (branchen_neu.json, branchen_neu/_allgemein.json) und alle Branchendateien branchen_neu/<slug>.json.

    Aktiv ist jede Datei, deren Name nicht mit «_» beginnt, ausser sie setzt "aktiv": false (keine Liste mehr pflegen).
    Gesundheitsberufe (gesundheit_entfernt.py, 30.12.2026) fehlen, ausser mit_entfernten=True (nur Startseite, gehört web)."""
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
        elif f.stem in GE.BRANCHEN and not mit_entfernten:
            continue  # Gesundheitsberufe entfernt (gesundheit_entfernt.py)
        elif not re.fullmatch(r"[a-z0-9-]+", f.stem) or f.stem in d["branchen"]:
            raise SystemExit("%s: %s ungültig oder doppelt" % (ORDNER, f.stem))
        else:
            d["branchen"][f.stem] = inhalt
    e5 = root / ORDNER / E05B_DATEI
    E05B.clear()
    E05B.update(json.loads(e5.read_text(encoding="utf-8"))["branchen"] if e5.exists() else {})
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
        # Lionel 30.12.2026 (über zus): Bestell- und Einrichtungsknöpfe der Branchenseiten führen zu «Gespräch anfragen» (/gespraech/)
        text = t.setze("b.gespraech", E05_TEXTE["b.gespraech"])
        knopf = '<a href="/gespraech/" class="btn-p%%s" data-i18n="b.gespraech">%s</a>' % text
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
    # Entscheid Lionel 30.12.2026 (E-222, Korrektur A18): Felder leer, Ergebnis nur «mit Ihren Angaben», keine Einsparaussage
    return ('<section id="rechner" class="bn-rechner" aria-labelledby="bn-rechner-titel" data-rechner data-preis-rappen="%d">\n'
            '  <span class="bn-label" data-i18n="b.rechner.label">%s</span>\n'
            '  <h2 id="bn-rechner-titel" data-i18n="b.rechner.titel">%s</h2>\n'
            '  <p class="bn-lead"><span data-i18n="b.rechner.taetigkeit">%s</span> <span data-i18n="bn.rechner.taetigkeit">%s</span></p>\n'
            '  <div class="bn-r-form">\n'
            '    <p class="bn-r-feld"><label for="bn-r-stunden" data-i18n="b.rechner.stunden">%s</label>'
            '<input id="bn-r-stunden" type="number" inputmode="decimal" min="0" max="400" step="0.5" value="" data-r="stunden"></p>\n'
            '    <p class="bn-r-feld"><label for="bn-r-satz" data-i18n="b.rechner.satz">%s</label>'
            '<input id="bn-r-satz" type="number" inputmode="decimal" min="0" max="1000" step="5" value="" data-r="satz"></p>\n'
            '  </div>\n'
            '  <div class="bn-r-ergebnis" aria-live="polite" aria-atomic="true">\n'
            '    <p class="bn-r-zeile"><span data-i18n="b.rechner.heute">%s</span> <strong data-r="heute">%s</strong> '
            '<span data-i18n="b.rechner.monat">%s</span></p>\n'
            '    <p class="bn-r-zeile"><span data-i18n="b.paket">Paket</span> <span data-i18n="b.q.auf">«</span><span data-i18n="bn.paket_name">%s</span><span data-i18n="b.q.zu">»</span>: '
            '<span class="bn-r-preis" data-i18n-html="b.preiszeile">%s</span></p>\n'
            '  </div>\n'
            '  <p class="bn-klein"><span data-i18n="b.rechner.hinweis">%s</span></p>\n'
            '</section>\n\n'
            % (ctx["preis_rappen"], html.escape(allg["b.rechner.label"]["de"]), html.escape(allg["b.rechner.titel"]["de"]),
               html.escape(allg["b.rechner.taetigkeit"]["de"]), t.setze("bn.rechner.taetigkeit", r["taetigkeit"]),
               html.escape(allg["b.rechner.stunden"]["de"]),
               html.escape(allg["b.rechner.satz"]["de"]),
               html.escape(allg["b.rechner.heute"]["de"]), "–", html.escape(allg["b.rechner.monat"]["de"]),
               paket_name, preiszeile,
               html.escape(allg["b.rechner.hinweis"]["de"])))


FRISTEN_VORSCHAU = {"bauunternehmen": "bau", "malerei-gipserei": "maler-gipser", "elektro-handwerk": "elektro",
                    "sanitaer-heizung": "sanitaer-heizung", "gartenbau": "gartenbau", "treuhaender": "treuhand",
                    "immobilienverwaltungen": "immobilien", "reinigung-hauswartung": "reinigung"}
FRISTEN_TEXT = {
    "de": 'Fristen 2027 mit Gesetzesstelle und Kalenderdatei: <a href="%s">Fristen-Vorschau 2027 ansehen</a>. Orientierung, keine Rechtsberatung.',
    "fr": 'Délais 2027 avec disposition légale et fichier de calendrier : <a href="%s">voir l\'aperçu des délais 2027</a> (en allemand). Orientation, pas de conseil juridique.',
    "it": 'Scadenze 2027 con disposizione di legge e file calendario: <a href="%s">vedere la panoramica delle scadenze 2027</a> (in tedesco). Orientamento, nessuna consulenza legale.',
    "en": 'Deadlines 2027 with legal provision and calendar file: <a href="%s">view the 2027 deadline overview</a> (in German). Orientation, not legal advice.',
}


# Kopf im Pferd-Stil (Auftrag Lionel 30.12.2026, «ein Guss»): Titel, sofort drei Antworten (Was bekomme ich? Was kostet es?
# Nächster Schritt) nur aus vorhandenen Texten, danach die Produktansicht als echtes HTML (.pf-ansicht aus assets/seiten-pferd.css).
# Stile der Branchenseiten: assets/seite-branchen.css. Garagen behält Inhalt und Aufbau (nur Stil): HELD_ALT, wie bisher.
HELD_ALT = '<section class="bn-held">\n  <div class="bn-held-innen">\n    <div class="bn-held-text">\n{{krumen}}\n      <p class="bn-chip" data-i18n="bn.chip">{{chip}}</p>\n      <h1 data-i18n="bn.h1">{{h1}}</h1>\n      <p class="bn-nutzen" data-i18n="bn.nutzen">{{nutzen}}</p>\n    </div>\n{{fluss}}\n{{paket_kurz}}\n    <div class="bn-sprung" role="navigation" aria-label="Auf dieser Seite" data-i18n-aria="b.sprung">\n      <a href="#angebote" data-i18n="b.sprung.angebote">Angebote und Preise</a><a href="#ablaeufe" data-i18n="b.sprung.ablaeufe">Abläufe</a><a href="#fragen" data-i18n="b.sprung.fragen">Fragen</a>\n    </div>\n  </div>\n</section>'

PF_TEXTE = {
    "b.pf.bekomme": {"de": "Was bekomme ich?", "fr": "Qu’est-ce que je reçois ?", "it": "Che cosa ricevo?", "en": "What do I get?"},
    "b.pf.kostet": {"de": "Was kostet es?", "fr": "Combien cela coûte-t-il ?", "it": "Quanto costa?", "en": "What does it cost?"},
    "b.pf.schritt": {"de": "Nächster Schritt", "fr": "Prochaine étape", "it": "Prossimo passo", "en": "Next step"},
    "b.pf.freigeben": {"de": "Freigeben", "fr": "Valider", "it": "Approvare", "en": "Approve"},
}
# Inhalt nicht anfassen, nur Stil: Garagen (Lionel) und die Gesundheitsberufe (E-272: Seiten unverändert wie heute, Endtext 05b)
GESUNDHEIT = ("arztpraxen", "physiotherapie", "pflegeheime-spitex", "zahnarztpraxen")
NUR_STIL = ("garagen",) + GESUNDHEIT

# Grössen der Pakete aus dem Katalog (KT.staffeln): Übersetzung der Einheit; unbekannte Einheit = Abbruch, nichts erfinden
GROESSE_EINHEIT = {
    "Kundinnen und Kunden in der Liste": {"fr": "clientes et clients dans la liste", "it": "clienti nella lista", "en": "customers in the list"},
    "Rechnungen pro Monat": {"fr": "factures par mois", "it": "fatture al mese", "en": "invoices per month"},
    "Anfragen pro Monat": {"fr": "demandes par mois", "it": "richieste al mese", "en": "enquiries per month"},
    "Offerten pro Monat": {"fr": "offres par mois", "it": "offerte al mese", "en": "quotes per month"},
    "Empfängerinnen und Empfänger": {"fr": "destinataires", "it": "destinatari", "en": "recipients"},
}
GROESSE_BIS = {"de": "bis %s", "fr": "jusqu’à %s", "it": "fino a %s", "en": "up to %s"}

# Wortlaut der Service-Erinnerung wie im Kundenkonto (~/ms/saas/kern/app/bausteine.py wartung, servicetexte_branchen.json),
# nur für Branchen mit Paket «Wartung und Service»; erfundene Namen, nur Deutsch (Entwürfe im Konto sind deutsch)
SERVICE_BEISPIEL = {
    "sanitaer-heizung": {"name": "Muster AG", "objekt": "die Wärmepumpe", "datum": "15.03.2027", "absender": "Muster Haustechnik GmbH",
                         "satz": "Dabei prüfen wir Funktion und Dichtigkeit der Leitungen, kontrollieren Ventile und Pumpen und regulieren die Anlage neu ein.",
                         "betreff": "Heizungsservice: Termin vereinbaren"},
    "gebaeudetechnik": {"name": "Muster GmbH", "objekt": "die Lüftungsanlage Büro", "datum": "15.03.2027", "absender": "Muster Gebäudetechnik AG",
                        "satz": "Wir prüfen Funktion und Einstellungen Ihrer Anlage und regulieren sie bei Bedarf neu ein.",
                        "betreff": "Anlagenservice: Termin vereinbaren"},
}
SERVICE_TERMIN = "Antworten Sie einfach auf diese Mail mit zwei, drei passenden Terminen."


def groessen_html(t, staffeln):
    if not staffeln:
        return ""
    zeilen = []
    for i, (stufe, text, rappen) in enumerate(staffeln, 1):
        m = re.fullmatch(r"bis ([0-9']+) (.+)", text)
        if not m or m.group(2) not in GROESSE_EINHEIT:
            raise SystemExit("%s: Grösse «%s» ohne Übersetzung (GROESSE_EINHEIT)" % (DATEI, text))
        werte = {"de": text}
        for s in SPRACHEN:
            werte[s] = GROESSE_BIS[s] % m.group(1) + " " + GROESSE_EINHEIT[m.group(2)][s]
        zeilen.append('          <tr><th scope="row">%s</th><td data-i18n="bn.gr%d">%s</td><td>%s</td></tr>'
                      % (html.escape(stufe.upper()), i, t.setze("bn.gr%d" % i, werte), chf_rappen(rappen)))
    return ('        <div class="pf-tabelle-wrap"><table class="pf-tabelle bn-groessen">\n%s\n        </table></div>\n' % "\n".join(zeilen))


# Zahlungserinnerung wie im Kundenkonto (~/ms/saas/kern/app/bausteine.py ERINNERUNG_TEXT, Betreff «Zahlungserinnerung zu
# Rechnung …»): nur Branchen mit Paket «Mahnwesen», Nummer und Betrag aus dem bestehenden Beispiel der Seite, erfundene Daten
ERINNERUNG_TEXT = ("Unsere Rechnung {nummer} vom {datum} über {betrag} war am {faellig} fällig und ist bei uns noch offen. "
                   "Bitte überweisen Sie den Betrag bis {frist}. Falls Sie bereits bezahlt haben, ist diese Nachricht gegenstandslos.")
MAHN_BEISPIEL = {  # slug: (Kunde, Nummer, Betrag CHF), Absender
    "bauunternehmen": ("Muster Immo AG", "2027-018", "7'850.00", "Muster Bau AG"),
    "dachdecker-spengler": ("Muster AG", "2027-207", "4'870.00", "Muster Bedachungen GmbH"),
    "detailhandel": ("Muster GmbH", "2026-214", "640.00", "Muster Fachgeschäft"),
    "elektro-handwerk": ("Beispiel AG", "2026-118", "324.30", "Muster Elektro GmbH"),
    "fitness-sport": ("Andrea Muster", "2027-042", "890.00", "Muster Fitness"),
    "gartenbau": ("Muster GmbH", "2027-041", "1'860.00", "Muster Gartenbau AG"),
    "malerei-gipserei": ("Muster GmbH", "2027-118", "3'240.00", "Muster Malerei GmbH"),
    "reinigung-hauswartung": ("Beispiel AG", "2027-052", "1'280.00", "Muster Reinigung GmbH"),
    "schlosserei-metallbau": ("Muster GmbH", "2027-064", "6'150.00", "Muster Metallbau AG"),
    "schreinerei-holzbau": ("Muster GmbH", "2026-214", "8'400.00", "Muster Schreinerei AG"),
    "transport-logistik": ("Beispiel AG", "2027-112", "1'450.00", "Muster Transporte AG"),
}
MAHN_DATEN = {"datum": "05.02.2027", "faellig": "07.03.2027", "frist": "27.03.2027"}


def entwurf_kern(slug):
    """(Betreff, Text) im Wortlaut des Kundenkontos oder None (dann bleibt der bestehende Satz der Seite)."""
    x = SERVICE_BEISPIEL.get(slug)
    if x:
        return x["betreff"], ("Guten Tag %s\n\nAm %s steht der Service für %s an. %s\n\n%s\n\nFreundliche Grüsse\n%s"   # Kern ab 31.12.2026: «Am {datum} steht … an.»
                              % (x["name"], x["datum"], x["objekt"], x["satz"], SERVICE_TERMIN, x["absender"]))
    m = MAHN_BEISPIEL.get(slug)
    if m:
        kern = ERINNERUNG_TEXT.format(nummer=m[1], betrag="CHF " + m[2], **MAHN_DATEN)
        return "Zahlungserinnerung zu Rechnung %s" % m[1], "Guten Tag %s\n\n%s\n\nFreundliche Grüsse\n%s" % (m[0], kern, m[3])
    return None


def pf_held(t, n, slug, q, krumen, paket_name, preiszeile, aktion, allg, tief, staffeln, bekomme_5=None):
    """Erster Bildschirm im Pferd-Stil: eine h1, darunter pf-drei mit genau einem Hauptknopf (Prüfung pruefe_seite)."""
    for k, w in PF_TEXTE.items():
        t.setze(k, w)
    if tief:
        bekomme = '        <p data-i18n="bt.lead">%s</p>\n' % html.escape(tief["lead"]["de"])
    else:
        bekomme = ('        <p class="bn-drei-liste">%s</p>\n'
                   % " · ".join('<span data-i18n="bn.l%d.t">%s</span>' % (i, html.escape(l["titel"]["de"]))
                                for i, l in enumerate(n["paket_leistungen"], 1)))
    if bekomme_5:  # Endtext 05b: Bausteine des Büro-Pakets bzw. der Basis laut Katalog
        bekomme = '        <p class="bn-drei-liste" data-i18n="bn.e5.bausteine">%s</p>\n' % bekomme_5
    laufzeit = ""  # keine Laufzeit im Kopf (Lionel 12.12.2026, test_seiten); steht bei «Ihre Angebote»
    return ('<section class="bn-held bn-pf">\n'
            '  <div class="pf-kopf bn-pf-kopf">\n'
            '%s\n'
            '    <p class="pf-ort" data-i18n="bn.chip">%s</p>\n'
            '    <h1 data-i18n="bn.h1">%s</h1>\n'
            '    <p class="pf-lead" data-i18n="bn.nutzen">%s</p>\n'
            '    <div class="pf-drei bn-drei">\n'
            '      <div>\n'
            '        <p class="pf-frage" data-i18n="b.pf.bekomme">Was bekomme ich?</p>\n'
            '        <p class="pf-antwort">%s<span data-i18n="b.q.auf">«</span><span data-i18n="bn.paket_name">%s</span><span data-i18n="b.q.zu">»</span></p>\n'
            '%s'
            '        <p><a class="bn-textlink" href="#angebote" data-i18n="b.paket.mehr">%s</a></p>\n'
            '      </div>\n'
            '      <div>\n'
            '        <p class="pf-frage" data-i18n="b.pf.kostet">Was kostet es?</p>\n'
            '        <p class="pf-antwort" data-i18n-html="b.preiszeile">%s</p>\n'
            '%s%s'
            '      </div>\n'
            '      <div>\n'
            '        <p class="pf-frage" data-i18n="b.pf.schritt">Nächster Schritt</p>\n'
            '        <p class="bn-aktion pf-knoepfe">%s</p>\n'
            '      </div>\n'
            '    </div>\n'
            '    <div class="bn-sprung" role="navigation" aria-label="Auf dieser Seite" data-i18n-aria="b.sprung">\n'
            '      <a href="#angebote" data-i18n="b.sprung.angebote">Angebote und Preise</a><a href="#ablaeufe" data-i18n="b.sprung.ablaeufe">Abläufe</a><a href="#fragen" data-i18n="b.sprung.fragen">Fragen</a>\n'
            '    </div>\n'
            '  </div>\n'
            '</section>'
            % (krumen, t.setze("bn.chip", n["chip"]), t.setze("bn.h1", n["h1"]), t.setze("bn.nutzen", n["nutzen"]),
               "" if bekomme_5 else '<span data-i18n="b.paket">Paket</span> ', paket_name, bekomme, html.escape(allg["b.paket.mehr"]["de"]), preiszeile,
               groessen_html(t, staffeln), laufzeit, aktion["held"]))


def pf_ansicht(t, n, slug):
    """Produktansicht (Nachtrag zus 30.12.2026): keine Ansicht des neuen Kontos, sondern das Objekt, das heute entsteht: der
    Entwurf mit «Freigeben», Etikett «Beispiel mit erfundenen Daten». Wortlaut des Kontos (nur Deutsch) bei Wartung und Mahnwesen,
    sonst der bestehende Satz der Seite (übersetzt). Beschreibung (bisheriger Alternativtext) direkt darunter."""
    s = n["fluss"]["schritte"]
    for i, x in enumerate(s, 1):
        t.setze("bn.fluss.%d.t" % i, x["titel"])
        t.setze("bn.fluss.%d.x" % i, x["text"])
    t.nur_uebersetzung("bn.fluss.aria", n["fluss"]["aria"])
    e = lambda i, f: html.escape(s[i - 1][f]["de"])
    kern = entwurf_kern(slug)
    satz = '          <p class="%s" data-i18n="bn.fluss.2.x">%s</p>\n' % ("bn-nicht-de" if kern else "bn-entwurf-text", e(2, "text"))
    kern_html = ""
    if kern:
        kern_html = ('          <div class="bn-nur-de" lang="de-CH"><p class="bn-betreff"><b>%s</b></p><p>%s</p></div>\n'
                     % (html.escape(kern[0]), html.escape(kern[1]).replace("\n", "<br>")))
    return ('\n\n<div class="pf-band bn-ansicht-band"><section class="pf-abschnitt bn-ansicht" aria-label="Beispiel mit erfundenen Daten" data-i18n-aria="b.beispiel">\n'
            '  <figure class="pf-ansicht">\n'
            '    <div class="pf-ansicht-leiste"><span data-i18n="bn.fluss.2.t">%s</span><span class="pf-beispiel" data-i18n="b.beispiel">Beispiel mit erfundenen Daten</span></div>\n'
            '    <div class="pf-ansicht-inhalt">\n'
            '      <p class="bn-anlass"><small data-i18n="bn.fluss.1.t">%s</small> <b data-i18n="bn.fluss.1.x">%s</b></p>\n'
            '      <div class="pf-entwurf">\n%s%s      </div>\n'
            '      <p class="bn-freigeben"><span class="pf-k-klein" data-i18n="b.pf.freigeben">Freigeben</span></p>\n'
            '    </div>\n'
            '  </figure>\n'
            '  <p class="pf-bild-text" data-i18n="bn.fluss.aria">%s</p>\n'
            '</section></div>'
            % (e(2, "titel"), e(1, "titel"), e(1, "text"), kern_html, satz, html.escape(n["fluss"]["aria"]["de"])))

# Endtext 05 (mail, 30.12.2026, Auftrag Lionel): feste Texte der Branchenvorlage. Übersetzungen FR/IT/EN von a3 (Sprachwahl bleibt).
ENDTEXT = {
    "bn.h1": {"de": "%s: Büro erledigt.", "fr": "%s : bureau réglé.", "it": "%s: ufficio fatto.", "en": "%s: office done."},
    "b.anfrage.lead": {"de": "Sie sehen am Beispiel Ihres Betriebs, was Meyssens vorbereitet.",
                       "fr": "Vous voyez, sur l’exemple de votre entreprise, ce que Meyssens prépare.",
                       "it": "Vede, sull’esempio della sua azienda, che cosa prepara Meyssens.",
                       "en": "You see, using your own business as the example, what Meyssens prepares."},
    "b.r2.titel": {"de": "Rechnen Sie mit Ihren Angaben", "fr": "Calculez avec vos données", "it": "Calcoli con i suoi dati",
                   "en": "Calculate with your own figures"},
    "b.r2.anzahl": {"de": "Wie viele Erinnerungen, Nachfragen oder Rechnungen schreiben Sie im Monat?",
                    "fr": "Combien de rappels, de relances ou de factures rédigez-vous par mois ?",
                    "it": "Quanti promemoria, solleciti o fatture scrive al mese?",
                    "en": "How many reminders, follow-ups or invoices do you write per month?"},
    "b.r2.dauer": {"de": "Wie lange brauchen Sie für eine?", "fr": "Combien de temps vous faut-il pour chacun ?",
                   "it": "Quanto tempo le serve per ognuno?", "en": "How long do you need for one?"},
    "b.r2.minuten": {"de": "Minuten", "fr": "minutes", "it": "minuti", "en": "minutes"},
    "b.r2.satz": {"de": "Was kostet Sie eine Stunde?", "fr": "Combien vous coûte une heure ?", "it": "Quanto le costa un’ora?",
                  "en": "What does an hour cost you?"},
    "b.r2.erg": {"de": "Ihre Rechnung mit Ihren Angaben:", "fr": "Votre calcul avec vos données :", "it": "Il suo calcolo con i suoi dati:",
                 "en": "Your calculation with your figures:"},
    "b.r2.stunden": {"de": "Stunden", "fr": "heures", "it": "ore", "en": "hours"},
    "b.r2.monat": {"de": "im Monat", "fr": "par mois", "it": "al mese", "en": "per month"},
}

# Rechner nach Endtext 05 / E-272: Felder leer, ohne Vorgabewerte; Ergebnis nur Stunden und Franken der Leserin,
# kein Vergleich mit dem Paketpreis, keine Aussage zur Einsparung. Rechnet im Browser (kleines Skript, nur Zahlen).
RECHNER2_SKRIPT = ('<script>(function(){var f=document.querySelector("[data-rechner2]");if(!f)return;'
                   'function z(n){var v=parseFloat((f.querySelector("[data-r2=\'"+n+"\']").value||"").replace(",","."));return isFinite(v)&&v>0?v:0}'
                   'function r(){var a=z("anzahl"),d=z("dauer"),s=z("satz"),e=f.querySelector(".bn-r2-ergebnis");'
                   'if(!(a&&d&&s)){e.hidden=true;return}var h=a*d/60;'
                   'f.querySelector("[data-r2=\'h\']").textContent=(Math.round(h*10)/10).toString().replace(".",document.documentElement.lang.indexOf("fr")===0?",":".");'
                   'f.querySelector("[data-r2=\'b\']").textContent=Math.round(h*s).toString().replace(/\\B(?=(\\d{3})+(?!\\d))/g,"\'");e.hidden=false}'
                   'f.addEventListener("input",r);r()})();</script>')


def rechner2_html(t):
    k = {x: t.setze(x, ENDTEXT[x]) for x in ENDTEXT if x.startswith("b.r2.")}
    feld = ('    <p class="bn-r-feld"><label for="bn-r2-%s" data-i18n="b.r2.%s">%s</label>'
            '<span class="bn-r2-eingabe">%s<input id="bn-r2-%s" type="number" inputmode="decimal" min="0" step="any" data-r2="%s">%s</span></p>\n')
    return ('<section id="rechner" class="bn-rechner bn-rechner2" aria-labelledby="bn-rechner-titel" data-rechner2>\n'
            '  <h2 id="bn-rechner-titel" data-i18n="b.r2.titel">%s</h2>\n'
            '  <details class="hz"><summary data-i18n="b.hz.rechner">%s</summary>\n'  # Handy kürzer: am Handy zu
            '  <div class="bn-r-form">\n%s%s%s  </div>\n'
            '  <p class="bn-r2-ergebnis" aria-live="polite" hidden><span data-i18n="b.r2.erg">%s</span> <strong data-r2="h"></strong> '
            '<span data-i18n="b.r2.stunden">%s</span>, CHF <strong data-r2="b"></strong> <span data-i18n="b.r2.monat">%s</span>.</p>\n'
            '  </details>\n%s\n</section>\n\n'
            % (k["b.r2.titel"], t.setze("b.hz.rechner", HZ_TEXT["b.hz.rechner"]),
               feld % ("anzahl", "anzahl", k["b.r2.anzahl"], "", "anzahl", "anzahl", ""),
               feld % ("dauer", "dauer", k["b.r2.dauer"], "", "dauer", "dauer", ' <span class="bn-r2-einheit" data-i18n="b.r2.minuten">%s</span>' % k["b.r2.minuten"]),
               feld % ("satz", "satz", k["b.r2.satz"], '<span class="bn-r2-einheit">CHF</span> ', "satz", "satz", ""),
               k["b.r2.erg"], k["b.r2.stunden"], k["b.r2.monat"], RECHNER2_SKRIPT))

# Endtext 05 {{faq}}: drei feste Fragen für alle Branchen im Pferd-Stil (Garagen behält ihre Fragen). Export-Satz der
# Kündigungsfrage fehlt bewusst, bis web den Export bestätigt (E-273).
ENDTEXT_FAQ = [
    ({"de": "Muss ich meine Software wechseln?", "fr": "Dois-je changer de logiciel ?", "it": "Devo cambiare software?",
      "en": "Do I have to change my software?"},
     {"de": "Nein. Ihre Listen lesen wir als CSV-Datei ein, zum Beispiel aus Excel; direkte Anbindungen sind in Vorbereitung.",
      "fr": "Non. Nous importons vos listes sous forme de fichier CSV, par exemple depuis Excel ; les connexions directes sont en préparation.",
      "it": "No. Importiamo le sue liste come file CSV, ad esempio da Excel; i collegamenti diretti sono in preparazione.",
      "en": "No. We import your lists as a CSV file, for example from Excel; direct connections are in preparation."}),
    ({"de": "Geht etwas ohne mich hinaus?", "fr": "Quelque chose part-il sans moi ?", "it": "Parte qualcosa senza di me?",
      "en": "Does anything go out without me?"},
     {"de": "Nein. Jede Mail liegt als Entwurf bereit, und Sie geben frei.",
      "fr": "Non. Chaque e-mail est prêt sous forme de brouillon, et c’est vous qui le validez.",
      "it": "No. Ogni e-mail è pronta come bozza e Lei la approva.",
      "en": "No. Every email is ready as a draft, and you approve it."}),
    ({"de": "Wie kündige ich?", "fr": "Comment résilier ?", "it": "Come disdico?", "en": "How do I cancel?"},
     {"de": "Das Monatsabo ist auf Ende des laufenden Monats kündbar.",
      "fr": "L’abonnement mensuel peut être résilié pour la fin du mois en cours.",
      "it": "L’abbonamento mensile è disdicibile per la fine del mese in corso.",
      "en": "The monthly subscription can be cancelled at the end of the current month."}),
]


# AUS bis zus/Lionel entscheiden: Endtext 05 will drei Fragen, die GEO-Regel (05.12.2026, test_seiten) verlangt 4 bis 6
# Fragen und der Vergleich FAQPage/branchen.json; zudem fielen die Fachfragen je Branche weg. True = Endtext 05.
FAQ_ENDTEXT = False


def faq_endtext(slug):
    return FAQ_ENDTEXT and slug not in NUR_STIL


def b_paket_de(n):
    return n["paket_name"]["de"]


def faq_sichtbar(slug, b, n=None):
    """Fragen, die auf der Seite stehen (für FAQ und JSON-LD): Endtext 05, ausser Garagen und Seiten im alten Aufbau."""
    if not faq_endtext(slug):
        return e05_faq(slug, {"de": b_paket_de(n)}, b["faq"]) if n else b["faq"]
    return [{"frage": q["de"], "antwort": a["de"]} for q, a in ENDTEXT_FAQ]


# ---------- Endtext 05b (mail, 30.12.2026, Auftrag Lionel über zus; Agent C2) ----------
# Je Branche (ausser Garagen und Gesundheitsberufen, NUR_STIL): Nutzen-Satz, Paket (Büro-Paket oder Basis aus dem Katalog;
# null = bisherige Paketzeile bleibt, 05b «Basis ohne Wartung»), Beispiel als Entwurf im Wortlaut des Kundenkontos (nur Deutsch,
# erfundene Daten) mit dem Beispielsatz direkt darunter und den drei Schritten aus Endtext 05 {{fluss}}.
# FR/IT/EN der neuen Sätze: von C2 übersetzt, gegenlesen (koordination/UEBERSETZUNGEN_branchen_pferd_20261230.md).
E05_TEXTE = {
    "b.e5.preis": {"de": "<strong>%(monat)s</strong> im Monat, monatlich kündbar", "fr": "<strong>%(monat)s</strong> par mois, résiliable chaque mois",
                   "it": "<strong>%(monat)s</strong> al mese, disdicibile ogni mese", "en": "<strong>%(monat)s</strong> per month, cancellable monthly"},
    "b.e5.leiste": {"de": "%(monat)s im Monat, monatlich kündbar", "fr": "%(monat)s par mois, résiliable chaque mois",
                    "it": "%(monat)s al mese, disdicibile ogni mese", "en": "%(monat)s per month, cancellable monthly"},
    "b.gespraech": {"de": "Gespräch anfragen", "fr": "Demander un entretien", "it": "Richieda un colloquio", "en": "Request a call"},
    "b.e5.preise": {"de": "Alle Preise", "fr": "Tous les prix", "it": "Tutti i prezzi", "en": "All prices"},
    "b.e5.detail": {"de": "Paket im Detail ansehen", "fr": "Voir le forfait en détail", "it": "Scopra il pacchetto nel dettaglio",
                    "en": "See the package in detail"},
    "b.e5.s1": {"de": "Meyssens bereitet vor: %s.", "fr": "Meyssens prépare : %s.", "it": "Meyssens prepara: %s.", "en": "Meyssens prepares: %s."},
    "b.e5.s2": {"de": "Sie lesen die fertige Mail und geben frei oder ändern.", "fr": "Vous lisez l’e-mail prêt et le validez ou le modifiez.",
                "it": "Legge l’e-mail pronta e la approva o la modifica.", "en": "You read the finished email and approve or change it."},
    "b.e5.s3": {"de": "Die Mail geht über Ihr eigenes Postfach (Microsoft 365 folgt) hinaus; antwortet der Kunde, hört das Nachfassen auf.",
                "fr": "L’e-mail part depuis votre propre messagerie (Microsoft 365 suivra) ; si le client répond, les relances s’arrêtent.",
                "it": "L’e-mail parte dalla Sua casella di posta (Microsoft 365 seguirà); se il cliente risponde, i promemoria si fermano.",
                "en": "The email goes out from your own mailbox (Microsoft 365 to follow); if the customer replies, the follow-up stops."},
    "b.e5.schritte": {"de": "So läuft es", "fr": "Le déroulement", "it": "Come funziona", "en": "How it works"},
    "b.e5.an": {"de": "An", "fr": "À", "it": "A", "en": "To"},
    "b.e5.betreff": {"de": "Betreff", "fr": "Objet", "it": "Oggetto", "en": "Subject"},
    "b.entwurf": {"de": "Entwurf", "fr": "Brouillon", "it": "Bozza", "en": "Draft"},
    "b.e5.nur_de": {"de": "Entwürfe im Konto sind auf Deutsch.", "fr": "Les brouillons du compte sont rédigés en allemand.",
                    "it": "Le bozze nel conto sono in tedesco.", "en": "Drafts in the account are written in German."},
}
E05_ART = {  # Kopf der Ansicht «Entwurf · …» und Schritt 1 «Meyssens bereitet vor: …»
    "offerte": ({"de": "Nachfrage zur Offerte", "fr": "Relance de l’offre", "it": "Promemoria per l’offerta", "en": "Quote follow-up"},
                {"de": "die Nachfrage zur Offerte", "fr": "la relance de l’offre", "it": "il promemoria per l’offerta", "en": "the follow-up on the quote"}),
    "service": ({"de": "Service-Erinnerung", "fr": "Rappel d’entretien", "it": "Promemoria di servizio", "en": "Service reminder"},
                {"de": "die Erinnerung an den nächsten Service", "fr": "le rappel du prochain entretien", "it": "il promemoria per il prossimo servizio",
                 "en": "the reminder for the next service"}),
    "zahlung": ({"de": "Zahlungserinnerung", "fr": "Rappel de paiement", "it": "Sollecito di pagamento", "en": "Payment reminder"},
                {"de": "die Zahlungserinnerung", "fr": "le rappel de paiement", "it": "il sollecito di pagamento", "en": "the payment reminder"}),
    "unterlagen": ({"de": "Erinnerung Unterlagen", "fr": "Rappel de documents", "it": "Promemoria documenti", "en": "Document reminder"},
                   {"de": "die Erinnerung an fehlende Unterlagen", "fr": "le rappel des documents manquants",
                    "it": "il promemoria per i documenti mancanti", "en": "the reminder about missing documents"}),
    "anfrage": ({"de": "Antwort auf Anfrage", "fr": "Réponse à une demande", "it": "Risposta a una richiesta", "en": "Reply to an enquiry"},
                {"de": "die Antwort auf die Anfrage", "fr": "la réponse à la demande", "it": "la risposta alla richiesta", "en": "the reply to the enquiry"}),
}


def e05b(slug):
    """Eintrag aus Endtext 05b oder None (Garagen, Gesundheitsberufe und Seiten ohne Eintrag bleiben, wie sie sind)."""
    return None if slug in NUR_STIL else E05B.get(slug)


def e05_faq(slug, alt_namen, faq):
    """Preisfrage: das genannte Paket durch das Paket aus 05b ersetzen (sonst widerspricht die Antwort dem Kopf). faq: Liste
    {frage, antwort} je Sprache als str (DE) oder dict. alt_namen: bisheriger Paketname je Sprache. Fachfragen bleiben."""
    e = e05b(slug)
    if not e or not e.get("paket") or slug in E05_FAQ_AUS:
        return faq
    neu = E05_PAKETNAME[e["paket"]]
    raus = []
    for f in faq:
        frage = f["frage"] if isinstance(f["frage"], str) else f["frage"].get("de", "")
        if "kostet" in frage or "kostet" in (f.get("de_quelle") or ""):
            def ers(text, s):
                alt = alt_namen[s]
                text = text.replace("das Paket «%s»" % alt, "das «%s»" % neu) if s == "de" and neu == "Büro-Paket" else text
                return re.sub(r"([«“]\s?)%s(\s?[»”])" % re.escape(alt), lambda m: m.group(1) + neu + m.group(2), text)
            a = f["antwort"]
            f = dict(f, antwort=ers(a, "de") if isinstance(a, str) else {s: ers(v, s) for s, v in a.items()})
        raus.append(f)
    return raus


E05_PAKETNAME = {"paket_buero": "Büro-Paket", "paket_basis": "Basis"}
E05_FAQ_AUS = ("treuhaender",)  # Preisfrage beschreibt das Kanzlei-Paket (bald) mit Inhalt; Ersatz nur nach Entscheid (Bericht C2)


def e05_entwurf_html(t, e):
    """Ansicht: der Entwurf, wie er im Konto liegt (Wortlaut Kern, nur Deutsch), Beispielsatz und drei Schritte direkt darunter."""
    for k, w in E05_TEXTE.items():
        if "%" not in w["de"]:
            t.setze(k, w)
    x = e["entwurf"]
    kopf, s1 = E05_ART[x["art"]]
    art = t.setze("bn.e5.art", kopf)
    t.nur_uebersetzung("bn.e5.s1", {s: E05_TEXTE["b.e5.s1"][s] % s1[s] for s in SPRACHEN})
    s1_de = E05_TEXTE["b.e5.s1"]["de"] % s1["de"]
    bsp = t.setze("bn.e5.bsp", e["beispiel"])
    absaetze = "\n".join("          <p>%s</p>" % html.escape(a).replace("\n", "<br>")
                         .replace("[", '<i class="bn-e5-platz">').replace("]", "</i>") for a in x["absaetze"])
    return ('\n\n<div class="pf-band bn-ansicht-band"><section class="pf-abschnitt bn-ansicht bn-e5" aria-label="Beispiel mit erfundenen Daten" data-i18n-aria="b.beispiel">\n'
            '  <figure class="pf-ansicht" aria-describedby="bn-e5-bsp">\n'
            '    <div class="pf-ansicht-leiste"><span><span data-i18n="b.entwurf">Entwurf</span> · <span data-i18n="bn.e5.art">%s</span></span>'
            '<span class="pf-beispiel" data-i18n="b.beispiel">Beispiel mit erfundenen Daten</span></div>\n'
            '    <div class="pf-ansicht-inhalt" lang="de-CH">\n'
            '      <p class="bn-e5-kopf"><span data-i18n="b.e5.an">An</span> %s<br><span data-i18n="b.e5.betreff">Betreff</span> %s</p>\n'
            '      <div class="pf-entwurf">\n%s\n      </div>\n'
            '      <p class="bn-freigeben"><span class="pf-k-klein" data-i18n="b.pf.freigeben">Freigeben</span></p>\n'
            '    </div>\n'
            '  </figure>\n'
            '  <p class="pf-bild-text" id="bn-e5-bsp"><span class="bn-nicht-de" data-i18n="b.e5.nur_de">%s</span> <span data-i18n="bn.e5.bsp">%s</span></p>\n'
            '  <h2 class="bn-e5-titel" data-i18n="b.e5.schritte">%s</h2>\n'
            '  <ol class="bn-e5-schritte">\n'
            '    <li data-i18n="bn.e5.s1">%s</li>\n    <li data-i18n="b.e5.s2">%s</li>\n    <li data-i18n="b.e5.s3">%s</li>\n'
            '  </ol>\n'
            '</section></div>'
            % (art, html.escape(x["an"]), html.escape(x["betreff"]), absaetze,
               html.escape(E05_TEXTE["b.e5.nur_de"]["de"]), bsp, html.escape(E05_TEXTE["b.e5.schritte"]["de"]),
               html.escape(s1_de), html.escape(E05_TEXTE["b.e5.s2"]["de"]), html.escape(E05_TEXTE["b.e5.s3"]["de"])))


# FR/IT/EN (Lionel 31.12.2026): Führt ein Link auf eine deutsche Seite, steht das kurz dabei; der Titel bleibt im Original.
SPRACH_MARKE = {"de": {"fr": " (en allemand)", "it": " (in tedesco)", "en": " (in German)"},
                "en": {"fr": " (en anglais)", "it": " (in inglese)", "en": ""},
                "en-de": {"fr": " (en anglais et en allemand)", "it": " (in inglese e in tedesco)", "en": " (in English and German)"}}
# Quellen, deren Ziel nicht deutsch ist (Anfang der Adresse): Sprache des Ziels und übersetzter Titel; alle übrigen Quellen sind deutsch
QUELLEN_FREMD = {
    "https://www.twint.ch/en/": ("en", {"fr": "TWINT : clôture journalière et export dans le portail commerçant",
                                        "it": "TWINT: chiusura giornaliera ed esportazione nel portale commercianti",
                                        "en": "TWINT: daily closing and export in the merchant portal"}),
    "https://www.arbeit.swiss/secoalv/en/": ("en", {"fr": "SECO : indemnité en cas d’intempéries pour les employeurs",
                                                    "it": "SECO: indennità per intemperie per i datori di lavoro",
                                                    "en": "SECO: bad-weather compensation for employers"}),
    "https://hslu.ch/en/": ("en", {"fr": "HSLU : enquête auprès des commerçants en ligne 2022 (retours)",
                                   "it": "HSLU: sondaggio presso i commercianti online 2022 (resi)",
                                   "en": "HSLU: online retailer survey 2022 (returns)"}),
    "https://support.sportsnow.ch/en/": ("en", {"fr": "SportsNow : tarif 595 et bexio", "it": "SportsNow: tariffa 595 e bexio",
                                                "en": "SportsNow: tariff 595 and bexio"}),
    "https://www.edoeb.admin.ch/en/ai-and-data-protection": ("en", {"fr": "PFPDT : IA et protection des données",
                                                                    "it": "IFPDT: IA e protezione dei dati",
                                                                    "en": "FDPIC: AI and data protection"}),
    "https://www.droit-bilingue.ch/en-de/": ("en-de", {"fr": "droit-bilingue.ch, art. 56 ss LMP (sans valeur juridique)",
                                                       "it": "droit-bilingue.ch, art. 56 segg. LAPub (non giuridicamente vincolante)",
                                                       "en": "droit-bilingue.ch, Art. 56 et seq. BöB (not legally binding)"}),
}


def quelle_fremd(url):
    return next((w for anfang, w in QUELLEN_FREMD.items() if url.startswith(anfang)), None)


def langtext_uebersetzt(slug, deutsch):
    """Hintergrund FR/IT/EN aus branchen_neu/langtext/<slug>.<sprache>.html. Erste Zeile «<!-- de-sha256: … -->» = Prüfsumme
    des deutschen Textes (artikel/<slug>.html); ändert sich der deutsche Text, bricht der Bau ab, bis FR/IT/EN nachgezogen sind."""
    import hashlib
    from pathlib import Path
    soll = hashlib.sha256(deutsch.encode("utf-8")).hexdigest()[:16]
    aus = {}
    for s in SPRACHEN:
        f = Path(__file__).resolve().parent / ORDNER / "langtext" / ("%s.%s.html" % (slug, s))
        if not f.is_file():
            raise SystemExit("%s/langtext/%s.%s.html fehlt (Hintergrund %s)" % (ORDNER, slug, s, s.upper()))
        kopf, _, rest = f.read_text(encoding="utf-8").partition("\n")
        if kopf.strip() != "<!-- de-sha256: %s -->" % soll:
            raise SystemExit("%s: Hintergrund (artikel/%s.html) geändert, bitte %s/langtext/%s.%s.html nachziehen (de-sha256: %s)"
                             % (DATEI, slug, ORDNER, slug, s, soll))
        if VERBOTEN.search(rest):
            raise SystemExit("%s/langtext/%s.%s.html: verbotenes Wort %s" % (ORDNER, slug, s, VERBOTEN.search(rest).group(0)))
        aus[s] = rest.rstrip("\n")
    return aus


def baue(b, n, allg, ctx):
    """b: Eintrag aus branchen.json, n: Block aus branchen_neu.json, allg: Block «allgemein», ctx: Werte aus build.py."""
    slug = b["slug"]
    # Aufbau 2 (Auftrag Lionel 06.12.2026, alle Branchen ausser Garagen): Kurzantwort direkt unter dem ersten Bildschirm,
    # zusätzliche gemeinsame Texte aus branchen_neu/_allgemein.json, eigene Texte je Branche im Block «allgemein»
    v2 = n.get("aufbau") == 2
    alt_aufbau = slug in NUR_STIL or not v2  # Garagen und alter Aufbau: Inhalt wie bisher, nur Stil (Pferd-Stil 30.12.2026)
    e5 = None if alt_aufbau else e05b(slug)  # Endtext 05b
    # Tiefenausbau (Treuhand, Kanzlei-Paket «bald» mit eigener Preisfrage): Paketzeile bleibt bis zum Entscheid (Bericht C2)
    p5 = ctx["paket05"][e5["paket"]] if e5 and e5.get("paket") and not n.get("tief") else None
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
        preiszeile = t.setze("b.preiszeile", allg["b.preiszeile.bald" if tp["bald"] else "b.preiszeile"], roh=True, fmt=preis)  # wie die übrigen Pakete (Einrichtung: Satz KT.einrichtung_satz einmal im Preisabschnitt, Lionel 30.12.2026)
        leiste = t.setze("bn.leiste", allg["b.leiste"], fmt=preis)
        if not any("kostet" in f["frage"] and "«%s»" % tp["name"]["de"] in f["antwort"] for f in b["faq"]):
            raise SystemExit("%s %s: Preisfrage nennt das Paket «%s» nicht" % (DATEI, slug, tp["name"]["de"]))
    if p5:
        # Endtext 05b: Büro-Paket bzw. Basis, fester Monatspreis aus dem Katalog, ohne «ab», ohne Grössen
        preiszeile = t.setze("b.preiszeile", E05_TEXTE["b.e5.preis"], roh=True, fmt={"monat": p5["monat"]})
        leiste = t.setze("bn.leiste", E05_TEXTE["b.e5.leiste"], fmt={"monat": p5["monat"]})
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
    if p5:
        paket_name = t.setze("bn.paket_name", {s_: p5["name"] for s_ in ("de",) + SPRACHEN})
        ges = t.setze("b.gespraech", E05_TEXTE["b.gespraech"])
        knopf = '<a href="/gespraech/" class="btn-p%%s" data-i18n="b.gespraech">%s</a>' % ges
        aktion = {"held": (knopf % ' bn-haupt" id="bn-haupt') + '<a href="/preise/" class="btn-s" data-i18n="b.e5.preise">%s</a>'
                  % t.setze("b.e5.preise", E05_TEXTE["b.e5.preise"]), "paket": knopf % "", "leiste": knopf % " bn-leiste-knopf"}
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
        if not alt_aufbau:  # Handy kürzer: Schritte am Handy hinter «Ablauf ansehen»
            i_ = f.index("        <ol class=\"bn-schritte\"")
            j_ = f.index("        </ol>\n", i_) + len("        </ol>\n")
            f = f[:i_] + hz(t, "b.hz.ablauf", f[i_:j_]) + f[j_:]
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
    liste_html = '    <ul class="bn-leistungen">\n%s\n    </ul>\n' % leistungen
    if not alt_aufbau:  # Handy kürzer: Leistungsliste am Handy hinter «Inhalt ansehen»
        liste_html = hz(t, "b.hz.inhalt", liste_html, "    ")
    paket = ('    <article class="bn-paket bn-angebot-paket">\n    <div class="bn-paket-kopf">\n'
             '      <p class="bn-angebot-art">%s</p>\n'
             '      <h3 class="bn-angebot-name"><span data-i18n="b.q.auf">«</span><span data-i18n="bn.paket_name">%s</span><span data-i18n="b.q.zu">»</span></h3>\n'
             '      <p class="bn-preis" data-i18n-html="b.preiszeile">%s</p>\n'
             '%s'
             '      <p class="bn-aktion">%s<a class="bn-textlink" href="%s" data-i18n="bn.paket_link">%s</a></p>\n'
             '    </div>\n%s%s    </article>'
             % (marke_paket, paket_name, preiszeile,
                '      <p class="bn-laufzeit" data-i18n="b.laufzeit">%s</p>\n' % html.escape(allg["b.laufzeit"]["de"]) if q else "",
                aktion["paket"], q["pfad"] if q else n["paket_pfad"], t.setze("bn.paket_link", n["paket_link"]), liste_html, kommt))
    if p5:
        # Endtext 05b: Karte Büro-Paket/Basis (Bausteine und Preis aus dem Katalog); die bisherigen Leistungen bleiben als Inhalt
        paket = ('    <article class="bn-paket bn-angebot-paket">\n    <div class="bn-paket-kopf">\n'
                 '      <p class="bn-angebot-art">%s</p>\n'
                 '      <h3 class="bn-angebot-name"><span data-i18n="b.q.auf">«</span><span data-i18n="bn.paket_name">%s</span><span data-i18n="b.q.zu">»</span></h3>\n'
                 '      <p class="bn-preis" data-i18n-html="b.preiszeile">%s</p>\n'
                 '      <p class="bn-e5-bausteine" data-i18n="bn.e5.bausteine">%s</p>\n'
                 '      <p class="bn-aktion">%s<a class="bn-textlink" href="%s" data-i18n="b.e5.detail">%s</a></p>\n'
                 '    </div>\n%s%s    </article>'
                 % (marke_paket, paket_name, preiszeile, t.setze("bn.e5.bausteine", p5["bausteine"]), aktion["paket"], p5["pfad"],
                    t.setze("b.e5.detail", E05_TEXTE["b.e5.detail"]), liste_html, kommt))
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
        if pp and aktion["paket"].startswith('<a href="/gespraech/"'):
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
    # Endtext 05b: Bausteine, die das Büro-Paket bzw. die Basis schon enthält, entfallen hier (Abläufe nach Mass bleiben)
    weitere_liste = [w for w in n["weitere"] if not p5 or w not in p5["enthalten_pfade"]]
    for s in weitere_liste:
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
    # Module der Branche (Lionel 31.12.2026, Punkt 6): «Bald verfügbar» als eine Zeile, bestellbare Module unter «Weitere Pakete»
    bald_html, modul_weitere = modul_abschnitt(t, n, ctx["module"], allg, slug) if n.get("module") else ("", [])
    weitere += modul_weitere
    # Hinweis «noch nicht im Konfigurator» nur, wenn ein weiteres Paket nicht im Katalog ist
    ohne_preis = [s for s in weitere_liste if s not in ctx.get("katalog_preise", {}) and not s.startswith("/")]
    weitere_html = ('  <p class="bn-weitere"><strong data-i18n="b.weitere">Weitere Pakete:</strong> %s.%s</p>\n'
                    % (" · ".join(weitere), ' <span data-i18n="b.weitere.preis">%s</span>' % html.escape(allg["b.weitere.preis"]["de"]) if ohne_preis else "")
                    if weitere else "")
    # MWST-Hinweis genau einmal auf der Seite: am Ende des Preisbereichs
    angebote_html = ('<section id="angebote" class="bn-angebote" aria-labelledby="bn-angebote-titel">\n'
                     '  <span class="bn-anker" id="paket"></span><span class="bn-anker" id="automatisierung"></span><span class="bn-anker" id="bausteine"></span>\n'
                     '  <span class="bn-label" data-i18n="b.angebote.label">%s</span>\n'
                     '  <h2 id="bn-angebote-titel" data-i18n="bn.angebote.titel">%s</h2>\n%s'
                     '  <div class="bn-angebote-raster">\n%s\n  </div>\n%s%s'
                     '%s'
                     '  <p class="bn-klein bn-mwst" data-i18n="b.mwst">%s</p>\n'
                     '  <span hidden id="bn-anfrage-zu" data-i18n="b.anfrage.zu">%s</span>\n'
                     '</section>\n\n'
                     % (t.setze("b.angebote.label", allg["b.angebote.label"]),
                        t.setze("bn.angebote.titel", tief["titel"] if tief else {s: allg["b.angebote.titel"][s] % n["name"][s] for s in ("de",) + SPRACHEN}),
                        '  <p class="bn-lead" data-i18n="bt.lead">%s</p>\n' % t.setze("bt.lead", tief["lead"]) if tief else "",
                        "\n".join(angebote), weitere_html, bald_html,
                        # Lionel 30.12.2026 (über zus): statt «ohne Einrichtungsgebühr» einmal im Preisabschnitt, Betrag aus dem Katalog
                        '  <p class="bn-klein bn-einrichtung" data-i18n="b.einrichtung">%s</p>\n' % t.setze("b.einrichtung", ctx["einrichtung"])
                        if ctx.get("einrichtung") else "",
                        mwst, t.setze("b.anfrage.zu", allg["b.anfrage.zu"])))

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
        # Hintergrund gehört zu «Fragen» (Lionel 31.12.2026, Punkt 6): direkt darunter, auf allen Breiten zu (Text bleibt im HTML)
        langtext = ('<section id="hintergrund" class="bn-langtext bn-zusatz">\n'
                    '  <details class="bn-zu"><summary data-i18n="b.hz.hintergrund">%s</summary>\n'
                    '  <p class="bn-klein" data-i18n="b.langtext.hinweis">%s</p>\n  <!-- langtext -->\n<div data-i18n-html="bn.langtext">\n%s\n</div>\n  <!-- /langtext -->\n  </details>\n</section>\n\n'
                    % (t.setze("b.hz.hintergrund", HZ_TEXT["b.hz.hintergrund"]),
                       t.setze("b.langtext.hinweis", allg["b.langtext.hinweis"], fmt={"datum": ctx["geprueft"]}), ctx["langtext"]))
        # FR/IT/EN des Hintergrunds (Lionel 31.12.2026: keine deutschen Blöcke mehr auf den Sprachseiten)
        t.nur_uebersetzung("bn.langtext", {s: "\n" + w + "\n" for s, w in langtext_uebersetzt(slug, ctx["langtext"]).items()})
    faq = []
    namen_alt = dict(n["paket_name"], de=b_paket_de(n))
    paare = (zip(e05_faq(slug, namen_alt, b["faq"]), e05_faq(slug, namen_alt, n["faq"])) if alt_aufbau or not faq_endtext(slug) else
             (({"frage": q["de"], "antwort": a_["de"]}, {"frage": q, "antwort": a_}) for q, a_ in ENDTEXT_FAQ))
    for i, (f, u) in enumerate(paare, 1):
        t.nur_uebersetzung("bn.f%d.q" % i, u["frage"])
        t.nur_uebersetzung("bn.f%d.a" % i, u["antwort"], fmt=preis)
        if alt_aufbau:
            faq.append('    <div class="bn-frage">\n      <h3 data-i18n="bn.f%d.q">%s</h3>\n      <p data-i18n="bn.f%d.a">%s</p>\n    </div>'
                       % (i, html.escape(f["frage"]), i, html.escape(f["antwort"])))
        else:  # Handy kürzer: Frage als <summary>, am Handy zu, am Computer offen (assets/handy-kurz.css)
            faq.append('    <details class="bn-frage hz-frage">\n      <summary><h3 data-i18n="bn.f%d.q">%s</h3></summary>\n'
                       '      <p data-i18n="bn.f%d.a">%s</p>\n    </details>'
                       % (i, html.escape(f["frage"]), i, html.escape(f["antwort"])))

    # Quellen ohne Sprachfassung: auf FR/IT/EN Originaltitel mit Hinweis auf die Sprache des Ziels (Lionel 31.12.2026)
    quellen_li = []
    for i, x in enumerate(ctx["quellen"], 1):
        def ql(titel, x=x):
            return '<a href="%s" target="_blank" rel="noopener">%s</a>' % (html.escape(x["url"]), html.escape(titel))
        fremd = quelle_fremd(x["url"])
        sprache, titel = fremd if fremd else ("de", {})
        t.nur_uebersetzung("bn.dq%d" % i, {s: ql(titel.get(s, x["titel"])) + SPRACH_MARKE[sprache][s] for s in SPRACHEN})
        quellen_li.append('    <li data-i18n-html="bn.dq%d">%s</li>' % (i, ql(x["titel"])))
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
    # Weiterlesen: Branchenseiten mit Sprachfassung unter ihrem übersetzten Namen, alle übrigen Ziele sind deutsch (Hinweis dahinter)
    def wl(s):
        teile = []
        for u, name in ctx["weiterlesen"]:
            m = re.fullmatch(r"/branchen/([a-z0-9-]+)/", u)
            uebersetzt = m and ctx.get("branchen_namen", {}).get(m.group(1))
            if s == "de":
                teile.append('<a href="%s">%s</a>' % (u, html.escape(name)))
            elif uebersetzt:
                teile.append('<a href="%s">%s</a>' % (u, html.escape(uebersetzt[s])))
            else:
                teile.append('<a href="%s">%s</a>%s' % (u, html.escape(name), SPRACH_MARKE["de"][s]))
        return " · ".join(teile)
    if ctx["weiterlesen"]:
        t.nur_uebersetzung("bn.weiter", {s: wl(s) for s in SPRACHEN})
    weiterlesen = fristen_link + ('  <p class="bn-weiterlesen"><strong data-i18n="b.weiterlesen">Weiterlesen:</strong> <span data-i18n-html="bn.weiter">%s</span></p>'
                   % wl("de") if ctx["weiterlesen"] else "")

    # Kopf mit Sprachwahl, Brotkrumen mit Übersetzung
    krumen = ('      <nav class="brotkrumen bn-krumen" aria-label="Brotkrumen"><ol><li><a href="/" data-i18n="b.krumen.start">Startseite</a></li>'
              '<li><a href="/branchen/" data-i18n="b.krumen.branchen">Branchen</a></li><li aria-current="page" data-i18n="bn.name">%s</li></ol></nav>'
              % t.setze("bn.name", n["name"]))

    anfrage = ctx["anfrage"]
    sprachen_js = "/assets/branche-%s-sprachen.js" % slug
    if alt_aufbau:
        held = HELD_ALT
        for k_, w_ in (("krumen", krumen), ("chip", t.setze("bn.chip", n["chip"])), ("h1", t.setze("bn.h1", n["h1"])),
                       ("nutzen", t.setze("bn.nutzen", n["nutzen"])), ("fluss", fluss), ("paket_kurz", paket_kurz)):
            held = held.replace("{{%s}}" % k_, w_)
        ansicht = ""
    else:
        # Endtext 05: h1 «{Branche}: Büro erledigt.» (Nutzen-Satz bleibt bis 05b), Anfrage-Text, Rechner mit Ihren Angaben
        n = dict(n, h1={s_: ENDTEXT["bn.h1"][s_] % n["name"][s_] for s_ in ("de",) + SPRACHEN})
        if e5:
            n = dict(n, nutzen=e5["nutzen"])  # Endtext 05b: Nutzen-Satz je Branche
        held = pf_held(t, n, slug, q, krumen, paket_name, preiszeile, aktion, allg, tief, [] if p5 else ctx.get("staffeln") or [],
                       bekomme_5=p5 and t.setze("bn.e5.bausteine", p5["bausteine"]))
        ansicht = e05_entwurf_html(t, e5) if e5 else pf_ansicht(t, n, slug)
        allg = dict(allg, **{"b.anfrage.lead": ENDTEXT["b.anfrage.lead"]})
        t.setze("b.anfrage.lead", ENDTEXT["b.anfrage.lead"])
    werte = dict(ctx["werte"], **{
        "slug": slug,
        "held": held,
        "ansicht": ansicht,
        "ablaeufe_abschnitt": ABLAEUFE_ABSCHNITT % "\n".join(ablaeufe) if not tief else tief_abschnitt(t, tief, bloecke, ablaeufe, allg, bald=ctx["tief_paket"]["bald"]),
        "angebote": angebote_html,
        "fragen_vorne": fragen_vorne,
        "stil2": (STIL2 if v2 else "") + (TIEF_KOPF if tief or n.get("module") else "") + ("" if alt_aufbau else HZ_KOPF),
        "langtext": langtext,
        "faq": "\n".join(faq),
        "quellen": quellen,
        # Quellen gehören zu «Fragen» (Lionel 31.12.2026, Punkt 6): direkt darunter, Liste auf allen Breiten zu (Text bleibt im HTML)
        "quellen_auf": '  <details class="bn-zu"><summary data-i18n="b.hz.quellen">%s</summary>\n' % t.setze("b.hz.quellen", HZ_TEXT["b.hz.quellen"]),
        "quellen_zu": "  </details>\n",
        "weiterlesen": weiterlesen,
        "anfrage_lead": html.escape(allg["b.anfrage.lead"]["de"]),
        "anfrage": anfrage,
        "paket_name": paket_name,
        "leiste": leiste,
        "leiste_knopf": aktion["leiste"],
        "rechner": rechner_html(t, n, q, ctx, allg, preiszeile, paket_name, mwst) if alt_aufbau else (rechner2_html(t) if q and n.get("rechner") else ""),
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
    held = seite[seite.index('<section class="bn-held'):seite.index("</section>", seite.index('<section class="bn-held'))]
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
