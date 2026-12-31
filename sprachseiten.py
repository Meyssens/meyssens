"""Statische Sprachseiten /fr/, /it/, /en/ (SEO-Prüfung 06.12.2026, Befund 1; Auftrag Lionel 07.12.2026).

Bisher gab es FR/IT/EN nur per JavaScript. Jetzt erzeugt build.py aus denselben Übersetzungsdateien eigene Seiten,
damit Suchmaschinen und KI-Crawler ohne JavaScript die Übersetzung sehen:
- Startseite, /gemeinden/ und alle Branchenseiten im neuen Aufbau, je auf FR, IT und EN.
- data-i18n, data-i18n-html, data-i18n-aria, data-i18n-placeholder und data-i18n-alt werden ins HTML übernommen,
  Titel und Beschreibung aus den Meta-Übersetzungen.
- hreflang (de-CH, fr-CH, it-CH, en, x-default) steht auf allen Varianten, canonical zeigt auf die eigene Adresse.
- Interne Links auf übersetzte Seiten zeigen auf die Sprachfassung.
- Sprachknöpfe führen zur Adresse der anderen Sprache.
- Die gewählte Sprache wird gespeichert. Wer früher FR/IT/EN gewählt hat, landet von der deutschen Seite aus auf der Sprachfassung.

Die Übersetzungen liegen als JavaScript vor (assets/*-sprachen.js). Gelesen werden sie mit Chromium (Playwright),
damit sie genau so gelten wie im Browser.
"""
import json
import re
from pathlib import Path

from bs4 import BeautifulSoup
from bs4.formatter import HTMLFormatter

import gesundheit_entfernt as GE


class _Format(HTMLFormatter):
    # Attribute in der Reihenfolge des Originals, leere Elemente ohne «/>», wie die deutschen Seiten
    def attributes(self, tag):
        return list(tag.attrs.items())


FORMAT = _Format(entity_substitution=HTMLFormatter.REGISTRY["minimal"].entity_substitution, void_element_close_prefix="")

DOMAIN = "https://meyssens.ch"
SPRACHEN = ("fr", "it", "en")
HREFLANG = {"de": "de-CH", "fr": "fr-CH", "it": "it-CH", "en": "en"}
OG_LOCALE = {"fr": "fr_CH", "it": "it_CH", "en": "en_GB"}
# /gemeinden/ hat keine Meta-Übersetzungen in der Sprachdatei: hier, mit denselben Aussagen wie die deutsche Beschreibung
GEMEINDEN_META = {  # Endtext 08 (30.12.2026), wie die deutsche Beschreibung
    "fr": {"title": "Plateforme de participation pour les communes | Meyssens",
           "desc": "La population fait des propositions, répond à des sondages et débat. Adresse dédiée, quatre langues, prix annuel selon le nombre d’habitants. Voir les prix."},
    "it": {"title": "Piattaforma di partecipazione per i comuni | Meyssens",
           "desc": "La popolazione fa proposte, partecipa a sondaggi e discute. Indirizzo dedicato, quattro lingue, prezzo annuale in base al numero di abitanti. Scopra i prezzi."},
    "en": {"title": "Participation platform for municipalities | Meyssens",
           "desc": "Residents make proposals, take part in surveys and join the discussion. Your own address, four languages, annual price based on population. See prices."},
}
LESEN = r"""async (quelle) => {
  const s = document.createElement('script'); s.textContent = quelle + `
    ;window.__I18N = (typeof I18N !== 'undefined') ? I18N : (window.BN_SPRACHEN || null);
    window.__META = (typeof START_META !== 'undefined') ? START_META : ((window.BN_SPRACHEN || {}).meta || null);`;
  document.head.appendChild(s);
  return JSON.stringify({i18n: window.__I18N, meta: window.__META});
}"""


def seiten(root):
    # (Pfad, Sprachdatei) aller Seiten mit Sprachwahl
    liste = [("/", "assets/start-sprachen.js"), ("/gemeinden/", "assets/gemeinden-sprachen.js")]
    for d in sorted((root / "branchen").glob("*/index.html")):
        if GE.entfernt("/branchen/%s/" % d.parent.name):
            continue  # Gesundheitsberufe entfernt (30.12.2026): nur Weiterleitung, keine Sprachfassung
        if "data-branche-neu=" in d.read_text(encoding="utf-8"):
            liste.append(("/branchen/%s/" % d.parent.name, "assets/branche-%s-sprachen.js" % d.parent.name))
    return liste


def lies_uebersetzungen(root, liste):
    from playwright.sync_api import sync_playwright
    daten = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for pfad, datei in liste:
            seite = browser.new_page()
            seite.set_content("<!DOCTYPE html><html><head></head><body></body></html>")
            roh = json.loads(seite.evaluate(LESEN, (root / datei).read_text(encoding="utf-8")))
            daten[pfad] = roh
            seite.close()
        browser.close()
    return daten


def url_von(pfad, lang):
    return pfad if lang == "de" else "/%s%s" % (lang, pfad)


def kopf_skript(pfad, lang, alle):
    # Erstes Skript im <head>: Sprachadressen, gespeicherte Wahl, Sprachknöpfe als Wechsel der Adresse
    karte = {l: url_von(pfad, l) for l in ("de",) + SPRACHEN}
    return ('<script>/* Sprachseiten (sprachseiten.py) */window.MS_SPRACHEN=%s;(function(){var c=%s,m=window.MS_SPRACHEN;'
            'try{var l=localStorage.getItem("meyssens_lang");if(c==="de"&&l&&l!=="de"&&m[l]){location.replace(m[l]+location.search+location.hash);return}'
            'if(c!=="de")localStorage.setItem("meyssens_lang",c)}catch(e){}'
            'document.addEventListener("click",function(e){var b=e.target.closest&&e.target.closest(".lang-btn");if(!b)return;'
            'var z=b.getAttribute("data-lang");if(!m[z])return;e.preventDefault();e.stopImmediatePropagation();'
            'try{localStorage.setItem("meyssens_lang",z)}catch(x){}'
            # Messkonzept: Umami sieht diesen Klick nicht (stopImmediatePropagation), daher hier melden (fetch mit keepalive)
            'if(z!==c){try{window.umami&&umami.track("sprache-wechseln",{sprache:z})}catch(x){}location.href=m[z]+location.hash}},true)})();</script>'
            % (json.dumps(karte), json.dumps(lang)))


def hreflang_links(pfad):
    teile = ['<link rel="alternate" hreflang="%s" href="%s%s">' % (HREFLANG[l], DOMAIN, url_von(pfad, l)) for l in ("de",) + SPRACHEN]
    teile.append('<link rel="alternate" hreflang="x-default" href="%s%s">' % (DOMAIN, pfad))
    return "\n".join(teile)


def ersetze_hreflang(text, pfad):
    # vorhandene hreflang-Links (nur de-CH und x-default) durch den vollständigen Satz ersetzen
    ohne = re.sub(r'<link rel="alternate" hreflang="[^"]+" href="[^"]*">\n?', "", text)
    return ohne.replace("<link rel=\"canonical\"", hreflang_links(pfad) + "\n<link rel=\"canonical\"", 1)


def deutsch_ergaenzen(text, pfad):
    # Deutsche Seite: hreflang auf alle Sprachfassungen und das Sprachskript (idempotent)
    text = re.sub(r'<script>/\* Sprachseiten \(sprachseiten\.py\) \*/.*?</script>\n', "", text, flags=re.S)
    text = ersetze_hreflang(text, pfad)
    return text.replace("<head>\n", "<head>\n" + kopf_skript(pfad, "de", None) + "\n", 1)


def uebersetzen(text, pfad, lang, dict_, meta, uebersetzte):
    suppe = BeautifulSoup(text, "html.parser")
    for el in suppe.select("[data-i18n]"):
        w = dict_.get(el["data-i18n"])
        if w:
            el.string = w
    for el in suppe.select("[data-i18n-html]"):
        w = dict_.get(el["data-i18n-html"])
        if w:
            el.clear()
            for kind in list(BeautifulSoup(w, "html.parser").contents):
                el.append(kind)
    for attr, ziel in (("data-i18n-aria", "aria-label"), ("data-i18n-placeholder", "placeholder"), ("data-i18n-ph", "placeholder"),
                       ("data-i18n-alt", "alt")):
        for el in suppe.select("[%s]" % attr):
            w = dict_.get(el[attr])
            if w:
                el[ziel] = w
    suppe.html["lang"] = HREFLANG[lang]
    for b in suppe.select(".lang-btn"):
        an = b.get("data-lang") == lang
        klassen = [k for k in b.get("class", []) if k != "active"] + (["active"] if an else [])
        b["class"] = klassen
        if b.name == "button":
            b["aria-pressed"] = "true" if an else "false"
    url = DOMAIN + url_von(pfad, lang)
    if meta:
        if suppe.title:
            suppe.title.string = meta["title"]
        for sel, wert in (('meta[name="description"]', meta["desc"]), ('meta[property="og:title"]', meta["title"]),
                          ('meta[property="og:description"]', meta["desc"]), ('meta[name="twitter:title"]', meta["title"]),
                          ('meta[name="twitter:description"]', meta["desc"])):
            for m in suppe.select(sel):
                m["content"] = wert
    for sel, wert in (('link[rel="canonical"]', ("href", url)), ('meta[property="og:url"]', ("content", url)),
                      ('meta[property="og:locale"]', ("content", OG_LOCALE[lang]))):
        for m in suppe.select(sel):
            m[wert[0]] = wert[1]
    # Interne Links auf Seiten mit Sprachfassung: in derselben Sprache bleiben
    for a in suppe.select("a[href]"):
        h = a["href"]
        teil = re.match(r"^(/[^#?]*)([#?].*)?$", h)
        if teil and teil.group(1) in uebersetzte:
            a["href"] = url_von(teil.group(1), lang) + (teil.group(2) or "")
    # Strukturierte Daten: nur Organisation, Website und die Seite selbst als Übersetzung der deutschen Seite
    for s in suppe.select('script[type="application/ld+json"]'):
        try:
            graph = json.loads(s.string)["@graph"]
        except (ValueError, KeyError, TypeError):
            s.decompose()
            continue
        behalten = [g for g in graph if g.get("@type") in ("Organization", "WebSite", "Person")]
        behalten.append({"@type": "WebPage", "@id": url, "url": url, "name": meta["title"] if meta else suppe.title.string,
                         "inLanguage": HREFLANG[lang], "isPartOf": {"@id": DOMAIN + "/#website"},
                         "translationOfWork": {"@id": DOMAIN + pfad}})
        s.string = json.dumps({"@context": "https://schema.org", "@graph": behalten}, ensure_ascii=False)
    aus = suppe.decode(formatter=FORMAT)
    aus = re.sub(r'<script>/\* Sprachseiten \(sprachseiten\.py\) \*/.*?</script>\n?', "", aus, flags=re.S)
    aus = ersetze_hreflang(aus, pfad)
    aus = aus.replace("<head>\n", "<head>\n" + kopf_skript(pfad, lang, None) + "\n", 1)
    if not aus.lower().startswith("<!doctype html>"):
        aus = "<!DOCTYPE html>\n" + aus
    return aus


def erzeuge(root):
    liste = seiten(root)
    daten = lies_uebersetzungen(root, liste)
    uebersetzte = {p for p, _ in liste}
    neu = []
    for pfad, _ in liste:
        datei = root / pfad.lstrip("/") / "index.html"
        text = datei.read_text(encoding="utf-8")
        datei.write_text(deutsch_ergaenzen(text, pfad), encoding="utf-8")
        for lang in SPRACHEN:
            d = (daten[pfad]["i18n"] or {}).get(lang)
            if not d:
                raise SystemExit("sprachseiten: keine Übersetzung %s für %s" % (lang, pfad))
            meta = (daten[pfad]["meta"] or {}).get(lang) or (GEMEINDEN_META[lang] if pfad == "/gemeinden/" else None)
            if not meta:
                raise SystemExit("sprachseiten: Titel/Beschreibung %s fehlt für %s" % (lang, pfad))
            ziel = root / lang / pfad.lstrip("/") / "index.html"
            ziel.parent.mkdir(parents=True, exist_ok=True)
            ziel.write_text(uebersetzen(datei.read_text(encoding="utf-8"), pfad, lang, d, meta, uebersetzte), encoding="utf-8")
            neu.append(url_von(pfad, lang))
    GE.schreibe_weiterleitungen(root, SPRACHEN)  # /fr/ /it/ /en/ der entfernten Seiten: Weiterleitung, nicht in der Sitemap
    return neu
