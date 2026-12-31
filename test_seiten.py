#!/usr/bin/env python3
"""Prüft die erzeugten Seiten. Aufruf nach build.py im Projektordner: python3 test_seiten.py

- Alle internen Links (href/src mit /) zeigen auf eine vorhandene Datei, Anker auf eine vorhandene id
- Kein Platzhalter "[Status" und kein ß auf den Langtext-Seiten
- Wortzahl der Langtext-Seiten zwischen 1500 und 2200
- JSON-LD gültig, Article und FAQPage vorhanden, FAQPage entspricht den sichtbaren Fragen
- Hinweis "keine Rechtsberatung" und "geprüft am" vorhanden, genau 4 Weiterlesen-Links
- Jede Langtext-Seite steht in der sitemap.xml
- Abschnitt "Was sich automatisieren lässt" (Branchenseiten mit Feld "automatisierung"): 3 bis 4 Bausteinkarten
  mit je einem Formular, Ablauf-Kette, Demo mit "Beispiel", Regel, Hinweise, Wortzahl
- Ablauf-Kette als Scroll-Animation: jeder Schritt mit Art, genau einem Beispielsatz, bisherigem Hinweis und genau
  einem Link (Bausteinseite oder Anfrage), Abschluss, Anfrage-Knopf mit Betrieb, kurzes Formular (Name, E-Mail,
  Freitext) mit vorausgefüllter Branche und Kette, fester Anfrage-Knopf, Animation nur ohne reduzierte Bewegung
- Abschnitt "Automatisierungen" (Branchen mit Feld "automatisierungen"): genau 10 Bausteinkarten mit Status
  Status-Badge, Einschätzung zur Handarbeit, Mensch-Entscheid, Daten, offene Punkte, Link auf die eigene Seite oder auf
  das Formular; genau 3 Ablauf-Ketten wie oben (Links auf Bausteinseite, Karte oder Anfrage), ein gemeinsames Formular
  mit Auswahl der Kette, fester Anfrage-Knopf, Ratgeber-Link, Regel, Hinweise, Prüfdatum, Wortzahl
- Bausteinseiten (produkte.json mit Feld "branche"): Hinweise, Regel, Status, Einschätzung, bei Personendaten
  Auftragsbearbeitung/Datenminimierung, kein ß, Wortzahl, Sitemap, verlinkt von Branchenseite und Übersicht
- Keine Platzhalter ({{...}}, [Status, TODO, Lorem) auf irgendeiner Seite
- SEO (alle Seiten ausser /gemeinden/): Titel <= 60 Zeichen und eindeutig, Beschreibung <= 155 Zeichen mit
  Handlungsaufforderung und eindeutig, genau eine H1, keine übersprungene Überschriftenebene, Canonical, hreflang de-CH
  und x-default, lang="de-CH", Open-Graph-Bild, alt-Texte, JSON-LD mit Organization, WebSite, BreadcrumbList,
  FAQPage genau dann wenn sichtbare Fragen, Service mit areaServed Schweiz auf Produkt- und Bausteinseiten,
  keine Bewertungen; im Inhalt der Unternehmensseiten kein Bezug auf Deutschland
- 404.html: vorhanden, noindex, ohne Canonical, nicht in der Sitemap; robots.txt verweist auf die Sitemap
- Ratgeber und Bausteine: jede Seite endet mit dem Anfrage-Formular (Abschnitt #anfrage mit Formular und Knopf;
  Ratgeber seit 30.12.2026 mit Kasten «Gespräch anfragen» und einem Hauptknopf auf /gespraech/),
  Ratgeber sind von einer Branchenseite und der Übersicht verlinkt, Bausteine mit FAQ haben mindestens 3 Fragen,
  Branchen ohne Langtext zeigen ihre Bausteine im Abschnitt #bausteine
- Technik (alle Seiten ausser /gemeinden/): sichtbare Brotkrumen gleich BreadcrumbList, WebPage mit ImageObject,
  og:image und twitter:image auf vorhandene Datei, keine generischen Linktexte ohne Ziel, Bilder mit Massen und
  lazy loading ausser dem ersten Bild, "Das könnte Sie auch interessieren" mit 3 Links auf Branchen-, Baustein- und
  Ratgeberseiten, Über uns in Kopf und Fuss mit Person im JSON-LD, Article mit datePublished und dateModified,
  keine SearchAction ohne Suche, jede Seite von der Startseite in höchstens 3 Klicks erreichbar, keine verwaiste
  Seite, Sitemap mit lastmod (Prüfdatum, wo vorhanden)
- /branchen/: Liste aller Branchen (Link, Symbol, Name, Kurztext aus den Daten), pro Branche eine Vorschau mit Nutzen,
  1 bis 3 Bausteinen oder Produkten samt Status aus produkte.json, Knopf "Mehr zu <Branche>" und Kurzfassung von
  Kette A (wo vorhanden, Schritte wie in den Daten); erste Branche im Panel und im Akkordeon vorgewählt; kein Suchfeld
Nur Python-Standardbibliothek.
"""
import html
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

from build import (VEREINS_SEITEN, ARTEN, STUFEN, AUTO_WORTE, AUTOMATISIERUNGEN_WORTE, MEIN, KETTE_ART, BAUSTEIN_WORTE, BEDINGUNGEN, REGEL, WORTE, ist_baustein, ohne_automatisierung,
                   worte, zwischen)
import gesundheit_entfernt as GE  # Gesundheitsberufe entfernt (Lionel 30.12.2026): 37 Adressen nur noch Weiterleitungen

ROOT = Path(__file__).resolve().parent


# Felder des Ablauf-Formulars; quelle/quelle_detail/kampagne = freiwilliges Feld «Wie haben Sie von uns erfahren?»
FORMFELDER = {"_subject", "branche", "ablauf", "name", "email", "nachricht", "datenschutz-gelesen", "quelle", "quelle_detail", "kampagne"}

def datum(iso):
    # "2026-10-27" -> "27.10.2026", wie auf den Seiten angezeigt
    j, m, t = iso.split("-")
    return "%s.%s.%s" % (t, m, j)
fehler = []


class Seite(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.ids = [], set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        for k in ("href", "src"):
            if a.get(k):
                self.links.append(a[k])


def ziel_existiert(pfad):
    p = ROOT / pfad.lstrip("/")
    return (p / "index.html").is_file() if pfad.endswith("/") else p.is_file()


seiten = {}
weiterleitungen = {}
sprachseiten = {}
gesundheit_wl = {}  # Weiterleitungen der entfernten Gesundheitsseiten (eigene Prüfung unten)
for datei in sorted(ROOT.rglob("index.html")):
    if ".git" in datei.parts:
        continue
    rel = datei.parent.relative_to(ROOT)
    url = "/" if rel == Path(".") else "/%s/" % rel.as_posix()
    text = datei.read_text(encoding="utf-8")
    if GE.entfernt(url):
        gesundheit_wl[url] = text
        continue
    if re.match(r"^/(fr|it|en)/", url):
        sprachseiten[url] = text  # statische Sprachfassungen (sprachseiten.py), eigene Prüfung unten
        continue
    if 'http-equiv="refresh"' in text:
        weiterleitungen[url] = text  # alte Adressen, z. B. /garage/ -> /wartung-service/ (07.12.2026)
        continue
    parser = Seite()
    parser.feed(text)
    seiten[url] = (text, parser)

def ohne_kasten(t):
    # Kasten «Kurz gesagt» (GEO) zählt nicht als Fliesstext und nicht als erster Absatz
    return re.sub(r'<div class="kurzantwort".*?</div>', "", t, flags=re.S)


# noindex-Seiten (z. B. Brief-Zielseite /treuhand/): nicht in der Sitemap, absichtlich nicht verlinkt
NOINDEX = {u for u, (t, _) in seiten.items() if '<meta name="robots" content="noindex' in t}

geprueft = 0
for url, (text, parser) in seiten.items():
    for link in parser.links:
        if link.startswith("//") or not link.startswith(("/", "#")):
            continue
        pfad, _, anker = link.partition("#")
        pfad = pfad.split("?")[0]
        if url == "/" and GE.entfernt(pfad):
            continue  # Startseite gehört web: Gesundheits-Chips dort noch bis zur Änderung durch web (eigene Prüfung unten)
        if pfad and not ziel_existiert(pfad):
            fehler.append("%s: Link ins Leere %s" % (url, link))
        if anker and anker not in (seiten.get(pfad or url, (None, Seite()))[1].ids | {"datenschutz", "impressum"}):
            fehler.append("%s: Anker fehlt %s" % (url, link))
        geprueft += 1

artikel = [a for a in json.loads((ROOT / "artikel.json").read_text(encoding="utf-8")) if a["slug"] not in GE.BRANCHEN + GE.RATGEBER]
sitemap = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
lastmod_alle = dict(re.findall(r"<loc>https://meyssens\.ch([^<]+)</loc><lastmod>([^<]+)</lastmod>", sitemap))
print("%-42s %s" % ("Seite", "Wörter"))
for a in artikel:
    url = "/%s/%s/" % (ARTEN[a["art"]]["ordner"], a["slug"])
    if url not in seiten:
        fehler.append("%s: Seite fehlt" % url)
        continue
    text, parser = seiten[url]
    sichtbar = html.unescape(re.sub(r"<script.*?</script>|<[^>]+>", " ", text, flags=re.S))
    for muss in ("Allgemeine Information, keine Rechtsberatung", "geprüft am " + datum(a["geprueft"])):
        if muss not in sichtbar:
            fehler.append("%s: Hinweis fehlt: %s" % (url, muss))
    if "[Status" in sichtbar or "ß" in sichtbar:
        fehler.append("%s: Platzhalter [Status ...] oder ß" % url)
    if "data-branche-neu=" in text:
        # neuer Aufbau: Langtext als Abschnitt «Hintergrund», Weiterlesen und FAQ wie die übrigen Branchenseiten (unten geprüft)
        if '<section id="hintergrund"' not in text:
            fehler.append("%s: Langtext (Abschnitt Hintergrund) fehlt" % url)
        weiter = ""
    else:
        weiter = zwischen(text, '<section id="weiterlesen">', "</section>")
    if "data-branche-neu=" not in text and len(re.findall(r'<a href="/', weiter)) != 4:
        fehler.append("%s: nicht genau 4 Weiterlesen-Links" % url)
    n = worte(zwischen(text, '<!-- langtext -->', '<!-- /langtext -->')) if "data-branche-neu=" in text else worte(ohne_automatisierung(ohne_kasten(zwischen(text, '<main id="main"', '<section id="quellen"'))))
    if not WORTE[0] <= n <= WORTE[1] and "data-branche-neu=" not in text:  # neuer Aufbau: Langtext unverändert, nur noch Hintergrund
        fehler.append("%s: %d Wörter" % (url, n))
    ld = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', text, re.S).group(1))
    typen = {g["@type"]: g for g in ld["@graph"]}
    if not {"Article", "FAQPage", "BreadcrumbList"} <= set(typen):
        fehler.append("%s: JSON-LD unvollständig %s" % (url, sorted(typen)))
    elif [q["name"] for q in typen["FAQPage"]["mainEntity"]] != [q["frage"] for q in a["faq"]]:
        fehler.append("%s: FAQPage weicht von den sichtbaren Fragen ab" % url)
    if "<loc>https://meyssens.ch%s</loc>" % url not in sitemap:
        fehler.append("%s: fehlt in sitemap.xml" % url)
    print("%-42s %d" % (url, n))


def sichtbar_text(t):
    # Sichtbarer Text mit einfachen Leerzeichen, klein geschrieben (für den Vergleich mit Pflichtsätzen)
    t = html.unescape(re.sub(r"<script.*?</script>|<[^>]+>", " ", t, flags=re.S))
    return re.sub(r"\s+", " ", re.sub(r"\s+([.,:;])", r"\1", t)).lower()


for url, (text, parser) in seiten.items():
    for muster in ("{{", "[Status", "TODO", "Lorem"):
        if muster in text:
            fehler.append("%s: Platzhalter %s" % (url, muster))

produkte = [p for p in json.loads((ROOT / "produkte.json").read_text(encoding="utf-8")) if p["slug"] not in GE.PRODUKTE]
nach_slug = {p["slug"]: p for p in produkte}
regel = " ".join(REGEL)
BETRIEBE = ("Praxis", "Verwaltung", "Büro", "Einrichtung", "Betrieb")


def pruefe_ablauf(a, teil):
    # Ablauf-Kette einer Branchenseite gegen artikel.json prüfen
    k, f = a["automatisierung"]["kette"], []
    if '<div class="ablauf" id="ablauf" data-ablauf>' not in teil:
        return ["Ablauf-Kette fehlt"]
    ablauf = teil[teil.index('<div class="ablauf"'):teil.index('<div class="baustein-raster">')]
    if 'prefers-reduced-motion: reduce' not in ablauf or 'classList.add("bewegt")' not in ablauf:
        f.append("Animation ohne Prüfung auf reduzierte Bewegung")
    f += pruefe_schritte(k, ablauf)
    if k.get("betrieb") not in BETRIEBE:
        name = st["titel"]
        if art != st["art"] or KETTE_ART[art] not in li:
            f.append("Schritt %s: Art fehlt oder falsch" % name)
        if html.escape(st["beispiel"]) not in li or len(re.findall(r"[.!?](\s|$)", st["beispiel"])) != 1:
            f.append("Schritt %s: nicht genau ein Beispielsatz" % name)
        if st.get("hinweis") and html.escape(st["hinweis"]) not in li:
            f.append("Schritt %s: bisheriger Hinweis fehlt" % name)
        links = re.findall(r'<a [^>]*href="([^"]+)"', li)
        soll = ("/produkte/%s/" % st["seite"] if st.get("seite") else
                "#baustein-%d" % st["karte"] if st.get("karte") is not None else "#ablauf-anfrage")
        if links != [soll]:
            f.append("Schritt %s: Link %s statt %s" % (name, links, soll))
    return f


def pruefe_schritte(k, ablauf):
    # Schritte einer Ablauf-Kette: Art, genau ein Beispielsatz, bisheriger Hinweis, genau ein Link
    f = []
    schritte = re.findall(r'<li class="ablauf-schritt (\w+)">(.*?)</li>', ablauf, flags=re.S)
    if len(schritte) != len(k["schritte"]) or len(schritte) < 4:
        f.append("%d statt %d Schritte" % (len(schritte), len(k["schritte"])))
    for (art, li), st in zip(schritte, k["schritte"]):
        name = st["titel"]
        if art != st["art"] or KETTE_ART[art] not in li:
            f.append("Schritt %s: Art fehlt oder falsch" % name)
        if html.escape(st["beispiel"]) not in li or len(re.findall(r"[.!?](\s|$)", st["beispiel"])) != 1:
            f.append("Schritt %s: nicht genau ein Beispielsatz" % name)
        if st.get("hinweis") and html.escape(st["hinweis"]) not in li:
            f.append("Schritt %s: bisheriger Hinweis fehlt" % name)
        links = re.findall(r'<a [^>]*href="([^"]+)"', li)
        soll = ("/produkte/%s/" % st["seite"] if st.get("seite") else
                "#baustein-%d" % st["karte"] if st.get("karte") is not None else "#ablauf-anfrage")
        if links != [soll]:
            f.append("Schritt %s: Link %s statt %s" % (name, links, soll))
    return f


def pruefe_ablauf(a, teil):
    # Ablauf-Kette einer Branchenseite gegen artikel.json prüfen
    k, f = a["automatisierung"]["kette"], []
    if '<div class="ablauf" id="ablauf" data-ablauf>' not in teil:
        return ["Ablauf-Kette fehlt"]
    ablauf = teil[teil.index('<div class="ablauf"'):teil.index('<div class="baustein-raster">')]
    if 'prefers-reduced-motion: reduce' not in ablauf or 'classList.add("bewegt")' not in ablauf:
        f.append("Animation ohne Prüfung auf reduzierte Bewegung")
    f += pruefe_schritte(k, ablauf)
    if k.get("betrieb") not in BETRIEBE:
        f.append("Betrieb %s" % k.get("betrieb"))
    knopf = "Diesen Ablauf für %s %s anfragen" % (MEIN.get(k.get("betrieb"), "meine"), k.get("betrieb"))
    try:
        reihenfolge = [ablauf.index(x) for x in ('<ol class="ablauf-liste">', html.escape(k["abschluss"]),
                                                 '<a class="btn-p ablauf-cta" href="#ablauf-anfrage"><span>%s</span>' % knopf,
                                                 '<form class="ablauf-form" id="ablauf-anfrage"')]
        if reihenfolge != sorted(reihenfolge):
            f.append("Reihenfolge Kette, Abschluss, Knopf, Formular stimmt nicht")
    except ValueError:
        f.append("Abschluss, Knopf oder Formular fehlt")
    form = ablauf[ablauf.find('<form class="ablauf-form"'):ablauf.find("</form>")]
    felder = set(re.findall(r'name="([^"]+)"', form))
    if felder != FORMFELDER:
        f.append("Formularfelder %s" % sorted(felder))
    if 'name="branche" value="%s"' % html.escape(a["name"]) not in form or \
            not re.search(r'name="ablauf" value="%s \(%s\)" readonly' % (re.escape(html.escape(k["titel"])),
                                                                          re.escape(html.escape(a["name"]))), form):
        f.append("Branche oder Kette im Formular nicht vorausgefüllt")
    if not re.search(r'<a class="anfrage-fest" href="#ablauf-anfrage" data-anfrage-fest hidden>', teil):
        f.append("fester Anfrage-Knopf fehlt")
    return f


# Übersicht mit Branchen, Ratgebern, Abläufen und «Auch für Vereine»: seit 30.12.2026 auf /ablaeufe-nach-mass/ (vorher /unternehmen/,
# Vorgabe Lionel: /unternehmen/ nur Büro-Paket; Prüfungen unverändert, nur die Seite gewechselt)
MASS = "/ablaeufe-nach-mass/"
uebersicht = seiten.get(MASS, ("", None))[0]
# Abschnitt "Auch für Vereine" auf MASS; der Rest der Seite ist die Unternehmen-Übersicht ohne Vereinsseiten
vereine_start = zwischen(uebersicht, '<section id="vereine"', "</section>") if '<section id="vereine"' in uebersicht else ""
uebersicht_ohne_vereine = uebersicht.replace(vereine_start, "")
for a in artikel:
    au = a.get("automatisierung")
    if not au:
        continue
    url = "/%s/%s/" % (ARTEN[a["art"]]["ordner"], a["slug"])
    text = seiten[url][0]
    if "data-branche-neu=" in text:
        continue  # neuer Aufbau: Abläufe und «Weitere Bausteine» statt Abschnitt Automatisierung
    if '<section id="automatisierung"' not in text:
        fehler.append("%s: Abschnitt automatisierung fehlt" % url)
        continue
    teil = zwischen(text, '<section id="automatisierung"', "</section>")
    s = sichtbar_text(teil)
    karten = teil.count('<article class="baustein-karte')
    if not 3 <= karten <= 4 or karten != len(au["bausteine"]):
        fehler.append("%s: %d Bausteinkarten" % (url, karten))
    if teil.count("<form ") != karten + 1 or teil.count('name="baustein"') != karten:
        fehler.append("%s: nicht genau ein Formular pro Baustein plus eines zum Ablauf" % url)
    for slug in au["bausteine"]:
        if 'href="/produkte/%s/"' % slug not in teil:
            fehler.append("%s: kein Link auf /produkte/%s/" % (url, slug))
    fehler += ["%s#ablauf: %s" % (url, f) for f in pruefe_ablauf(a, teil)]
    if '<span class="beispiel">Beispiel</span>' not in teil or "data-wahl" not in teil:
        fehler.append("%s: Demo mit Beschriftung Beispiel fehlt" % url)
    for muss in ("Was sich automatisieren lässt", regel, "keine Rechtsberatung", "zuletzt geprüft am " + datum(au["geprueft"]),
                 "Einschätzung",
                 "individuell auf Anfrage", "keine Kunden und keine Referenzen"):
        if muss.lower() not in s:
            fehler.append("%s#automatisierung: fehlt: %s" % (url, muss))
    if "ß" in s:
        fehler.append("%s#automatisierung: ß" % url)
    n = worte(teil)
    if not AUTO_WORTE[0] <= n <= AUTO_WORTE[1]:
        fehler.append("%s#automatisierung: %d Wörter" % (url, n))
    if 'href="#automatisierung"' not in text:
        fehler.append("%s: Inhaltsverzeichnis ohne Eintrag zum Abschnitt" % url)
    print("%-42s %d" % (url + "#automatisierung", n))

for p in (p for p in produkte if ist_baustein(p)):
    url = "/produkte/%s/" % p["slug"]
    if url not in seiten:
        fehler.append("%s: Seite fehlt" % url)
        continue
    text = seiten[url][0]
    s = sichtbar_text(text)
    muss = ["Allgemeine Information, keine Rechtsberatung", "zuletzt geprüft am " + datum(p["geprueft"]), regel,
            "Einschätzung", p["status"]]
    if p["personendaten"]:
        muss += list(BEDINGUNGEN)
    for m in muss:
        if m.lower() not in s:
            fehler.append("%s: fehlt: %s" % (url, m))
    if p["status"] not in ("Demo verfügbar", "Individuell auf Anfrage"):
        fehler.append("%s: Status %s" % (url, p["status"]))
    if "ß" in s:
        fehler.append("%s: ß" % url)
    n = worte(zwischen(text, '<main id="main"', '<section id="quellen"'))
    if not BAUSTEIN_WORTE[0] <= n <= BAUSTEIN_WORTE[1]:
        fehler.append("%s: %d Wörter" % (url, n))
    if "<loc>https://meyssens.ch%s</loc>" % url not in sitemap:
        fehler.append("%s: fehlt in sitemap.xml" % url)
    # E-91 Punkt 9: Branchenseiten, die nur bestellbare Pakete empfehlen («weitere» mit Paketpfaden), verlinken
    # die Bausteinseiten nach Mass nicht mehr; diese bleiben über /produkte/ erreichbar
    _bn = ROOT / "branchen_neu" / ("%s.json" % p["branche"])
    _nur_pakete = _bn.exists() and any(w.startswith("/") for w in json.loads(_bn.read_text(encoding="utf-8")).get("weitere", []))
    if not _nur_pakete and 'href="%s"' % url not in seiten.get("/branchen/%s/" % p["branche"], ("",))[0]:
        fehler.append("%s: nicht von der Branchenseite verlinkt" % url)
    if 'href="%s"' % url not in uebersicht:
        fehler.append("%s: nicht von der Produktübersicht verlinkt" % url)
    if '<span class="beispiel">' not in text:
        fehler.append("%s: Ansicht ohne Beschriftung Beispiel" % url)
    print("%-42s %d" % (url, n))

# --- SEO ---
CTA = re.compile(r"\b(anfragen|vormerken|lesen|ansehen|ausprobieren|entdecken|werden|umsetzen|testen)\b", re.I)
DE_BEZUG = re.compile(r"Deutschland|Bundesland|Bundesländer|DSGVO|\bEuro\b|€|Landkreis")
DE_ERLAUBT = {"/ratgeber/offertanfragen-beantworten/": 1,  # zitierte Studie aus Deutschland, als Quelle gekennzeichnet
              "/preise/": 4}  # Gemeindepreise in Euro (Entscheid Lionel 05.12.2026)
titel_gesehen, beschr_gesehen = {}, {}


def kopf_wert(text, muster):
    m = re.search(muster, text, flags=re.S)
    return html.unescape(m.group(1)).strip() if m else None


for url, (text, parser) in sorted(seiten.items()):
    if url == "/gemeinden/":
        continue
    kopf = text[:text.index("</head>")]
    t = kopf_wert(kopf, r"<title>(.*?)</title>") or ""
    d = kopf_wert(kopf, r'<meta name="description" content="([^"]*)"') or ""
    if not t or len(t) > 60:
        fehler.append("%s: Titel %d Zeichen" % (url, len(t)))
    if not d or len(d) > 155 or not CTA.search(d):
        fehler.append("%s: Beschreibung %d Zeichen oder ohne Handlungsaufforderung" % (url, len(d)))
    for wert, gesehen, art in ((t, titel_gesehen, "Titel"), (d, beschr_gesehen, "Beschreibung")):
        if wert in gesehen:
            fehler.append("%s: %s doppelt mit %s" % (url, art, gesehen[wert]))
        gesehen[wert] = url
    rumpf = re.sub(r"<(script|style|svg)\b.*?</\1>", " ", text[text.index("<body"):], flags=re.S)
    ebenen = [int(x) for x in re.findall(r"<h([1-6])\b", rumpf)]
    if ebenen.count(1) != 1:
        fehler.append("%s: %d H1" % (url, ebenen.count(1)))
    if any(b > a + 1 for a, b in zip(ebenen, ebenen[1:])):
        fehler.append("%s: Überschriftenebene übersprungen" % url)
    soll = "https://meyssens.ch" + url
    if kopf_wert(kopf, r'<link rel="canonical" href="([^"]+)"') != soll:
        fehler.append("%s: Canonical fehlt oder falsch" % url)
    for sprache in ("de-CH", "x-default"):
        if '<link rel="alternate" hreflang="%s" href="%s">' % (sprache, soll) not in kopf:
            fehler.append("%s: hreflang %s fehlt" % (url, sprache))
    if '<html lang="de-CH">' not in text[:200]:
        fehler.append("%s: lang nicht de-CH" % url)
    if '<meta property="og:image" content="https://meyssens.ch/' not in kopf:
        fehler.append("%s: og:image fehlt" % url)
    if re.search(r"<img\b(?![^>]*\balt=)[^>]*>", text):
        fehler.append("%s: Bild ohne alt" % url)
    typen, roh = [], " ".join(re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, flags=re.S))
    for blk in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, flags=re.S):
        for g in json.loads(blk).get("@graph", []):
            typen.append(g["@type"])
            if g["@type"] == "Service" and g.get("areaServed", {}).get("name") != "Schweiz":
                fehler.append("%s: Service ohne areaServed Schweiz" % url)
    for typ in ("Organization", "WebSite", "BreadcrumbList"):
        if typ not in typen:
            fehler.append("%s: JSON-LD ohne %s" % (url, typ))
    hat_faq = '<section id="fragen"' in text and ('<div class="qa">' in text or '<div class="bn-frage">' in text
                                                     or 'hz-frage">' in text)
    if hat_faq != ("FAQPage" in typen):
        fehler.append("%s: FAQPage passt nicht zu den sichtbaren Fragen" % url)
    if url.startswith("/produkte/") and url != "/produkte/" and "Service" not in typen:
        fehler.append("%s: JSON-LD ohne Service" % url)
    if re.search(r"aggregateRating|\"Review\"|reviewRating", roh):
        fehler.append("%s: Bewertungen in JSON-LD" % url)
    if url != "/":
        inhalt = sichtbar_text(text[text.index("<main"):text.index("</main>")]) if "<main" in text else ""
        n = len(DE_BEZUG.findall(html.unescape(re.sub(r"<[^>]+>", " ", text[text.index("<main"):text.index("</main>")]))))
        if n > DE_ERLAUBT.get(url, 0):
            fehler.append("%s: %d Bezüge auf Deutschland im Inhalt" % (url, n))

seite404 = (ROOT / "404.html").read_text(encoding="utf-8") if (ROOT / "404.html").is_file() else ""
if not seite404 or 'content="noindex' not in seite404 or 'rel="canonical"' in seite404 or "404.html" in sitemap:
    fehler.append("404.html fehlt, ist indexierbar, hat Canonical oder steht in der Sitemap")
for ziel in re.findall(r'href="(/[^"#?]*)', seite404):
    if not ziel_existiert(ziel):
        fehler.append("404.html: toter Link %s" % ziel)
if "Sitemap: https://meyssens.ch/sitemap.xml" not in (ROOT / "robots.txt").read_text(encoding="utf-8"):
    fehler.append("robots.txt ohne Sitemap")

# --- Ratgeber, Bausteine, Branchen mit Bausteinen ---
branchen_daten = [b for b in json.loads((ROOT / "branchen.json").read_text(encoding="utf-8")) if b["slug"] not in GE.BRANCHEN]
branchen_seiten = " ".join(t for u, (t, _) in seiten.items() if u.startswith("/branchen/"))
ziele = ["/%s/%s/" % (ARTEN[a["art"]]["ordner"], a["slug"]) for a in artikel if a["art"] == "ratgeber"]
ziele += ["/produkte/%s/" % p["slug"] for p in produkte if ist_baustein(p)]
for url in ziele:
    text = seiten.get(url, ("",))[0]
    hauptteil = text[text.find("<main"):text.find("</main>")]
    letzter = re.findall(r'<section id="([^"]+)"', hauptteil)[-1:] or [None]
    anfrage = zwischen(text, '<section id="anfrage"', "</section>") if '<section id="anfrage"' in text else ""
    if url.startswith("/ratgeber/"):
        # Gemeinsame Artikel-Vorlage Hilfe/Ratgeber (Lionel 30.12.2026): Schluss ist der Kasten «Gespräch anfragen»
        # mit genau einem blauen Hauptknopf auf /gespraech/ (statt Formular)
        if letzter != ["anfrage"] or anfrage.count("pf-k-haupt") != 1 or '<a class="pf-k pf-k-haupt" href="/gespraech/">Gespräch anfragen</a>' not in anfrage:
            fehler.append("%s: endet nicht mit Kasten «Gespräch anfragen» und Hauptknopf" % url)
    elif letzter != ["anfrage"] or "<form " not in anfrage or '<button type="submit"' not in anfrage:
        fehler.append("%s: endet nicht mit Anfrage-Formular und Knopf" % url)
for a in (a for a in artikel if a["art"] == "ratgeber"):
    url = "/ratgeber/%s/" % a["slug"]
    if 'href="%s"' % url not in branchen_seiten:
        fehler.append("%s: von keiner Branchenseite verlinkt" % url)
    if url in VEREINS_SEITEN:
        # Vereins-Ratgeber: nur im Abschnitt "Auch für Vereine" auf /unternehmen/, nicht in der übrigen Übersicht
        if 'href="%s"' % url in uebersicht_ohne_vereine:
            fehler.append("%s: Vereinsseite in der Unternehmen-Übersicht" % url)
        if 'href="%s"' % url not in vereine_start:
            fehler.append("%s: nicht im Abschnitt Auch für Vereine verlinkt" % url)
    elif 'href="%s"' % url not in uebersicht:
        fehler.append("%s: nicht von der Übersicht verlinkt" % url)
for p in (p for p in produkte if ist_baustein(p) and p.get("faq")):
    if len(p["faq"]) < 3 or '<section id="fragen"' not in seiten.get("/produkte/%s/" % p["slug"], ("",))[0]:
        fehler.append("/produkte/%s/: FAQ mit weniger als 3 Fragen oder nicht sichtbar" % p["slug"])
for b in (b for b in branchen_daten if b.get("bausteine") and not b.get("automatisierungen")):
    text = seiten.get("/branchen/%s/" % b["slug"], ("",))[0]
    teil = zwischen(text, '<section id="bausteine">', "</section>") if '<section id="bausteine">' in text else ""
    if "data-branche-neu=" in text:
        teil = zwischen(text, '<section id="angebote"', "</section>")
    for x in b["bausteine"]:
        if 'href="/produkte/%s/"' % x not in teil:
            fehler.append("/branchen/%s/: Baustein %s fehlt im Abschnitt #bausteine" % (b["slug"], x))

# --- Abschnitt "Automatisierungen" der Branchen ohne Langtext ---
for b in (b for b in branchen_daten if b.get("automatisierungen")):
    au, url = b["automatisierungen"], "/branchen/%s/" % b["slug"]
    text = seiten.get(url, ("",))[0]
    if "data-branche-neu=" in text:
        continue  # neuer Aufbau: Abläufe und «Weitere Bausteine» statt Abschnitt Automatisierung
    if '<section id="automatisierung"' not in text:
        fehler.append("%s: Abschnitt automatisierung fehlt" % url)
        continue
    teil = zwischen(text, '<section id="automatisierung"', "</section>")
    s = sichtbar_text(teil)
    karten = re.findall(r'<article class="baustein-karte kompakt r" id="baustein-(\d+)">(.*?)</article>', teil, flags=re.S)
    if [int(n) for n, _ in karten] != list(range(1, 11)) or len(au["liste"]) != 10:
        fehler.append("%s: nicht genau 10 Bausteinkarten 1 bis 10" % url)
    for (n, karte), x in zip(karten, au["liste"]):
        ks = sichtbar_text(karte)
        stand = nach_slug[x["seite"]]["status"] if x.get("seite") else "Individuell auf Anfrage"
        for muss in (STUFEN[stand]["badge"], "Heute von Hand, Einschätzung", "Das übernimmt der Baustein", "Das entscheidet der Mensch",
                     "Daten:", "Aufwand %s, Einschätzung" % x["aufwand"]):
            if muss.lower() not in ks:
                fehler.append("%s#baustein-%s: fehlt: %s" % (url, n, muss))
        if stand not in STUFEN:
            fehler.append("%s#baustein-%s: unbekannter Status %s" % (url, n, stand))
        if x.get("offen") and ("noch zu klären" not in ks or sichtbar_text(html.escape(x["offen"])) not in ks):
            fehler.append("%s#baustein-%s: offener Punkt fehlt" % (url, n))
        ziel = 'href="/produkte/%s/"' % x["seite"] if x.get("seite") else 'href="#ablauf-anfrage" data-baustein='
        if ziel not in karte:
            fehler.append("%s#baustein-%s: Link auf Bausteinseite oder Formular fehlt" % (url, n))
        if bool(x.get("start")) != ("Startempfehlung" in karte):
            fehler.append("%s#baustein-%s: Startempfehlung stimmt nicht" % (url, n))
    if sorted(x["seite"] for x in au["liste"] if x.get("seite")) != sorted(b["bausteine"]) or not 3 <= len(b["bausteine"]) <= 4:
        fehler.append("%s: nicht 3 bis 4 eigene Bausteinseiten" % url)
    if len(au["ketten"]) != 3:
        fehler.append("%s: nicht genau 3 Ketten" % url)
    for i, k in enumerate(au["ketten"], 1):
        start = '<div class="ablauf" id="ablauf-%d" data-ablauf>' % i
        if start not in teil:
            fehler.append("%s: Kette %d fehlt" % (url, i))
            continue
        block = teil[teil.index(start):]
        block = block[:block.index('<div class="ablauf" id="ablauf-%d"' % (i + 1))] if i < 3 else block[:block.index('<form ')]
        f = pruefe_schritte(k, block)
        if 'prefers-reduced-motion: reduce' not in block or 'classList.add("bewegt")' not in block:
            f.append("Animation ohne Prüfung auf reduzierte Bewegung")
        if k.get("betrieb") not in BETRIEBE:
            f.append("Betrieb %s" % k.get("betrieb"))
        knopf = '<span>Diesen Ablauf für %s %s anfragen</span>' % (MEIN.get(k.get("betrieb"), "meine"), k.get("betrieb"))
        wert = html.escape("%s (%s)" % (k["titel"], b["name"]))
        try:
            reihenfolge = [block.index(x) for x in ('<ol class="ablauf-liste">', html.escape(k["abschluss"]),
                                                    'href="#ablauf-anfrage" data-ablauf-wahl="%s">%s' % (wert, knopf))]
            if reihenfolge != sorted(reihenfolge):
                f.append("Reihenfolge Kette, Abschluss, Knopf stimmt nicht")
        except ValueError:
            f.append("Abschluss oder Knopf fehlt")
        if "<option>%s</option>" % wert not in teil:
            f.append("Kette nicht im Formular auswählbar")
        fehler += ["%s#ablauf-%d: %s" % (url, i, x) for x in f]
    if text.count('id="ablauf-anfrage"') != 1 or teil.count("<form ") != 1:
        fehler.append("%s: nicht genau ein gemeinsames Ablauf-Formular" % url)
    form = teil[teil.find('<form class="ablauf-form"'):teil.find("</form>")]
    if set(re.findall(r'name="([^"]+)"', form)) != FORMFELDER or 'name="branche" value="%s"' % html.escape(b["name"]) not in form:
        fehler.append("%s: Formularfelder oder Branche im Ablauf-Formular falsch" % url)
    if '<a class="anfrage-fest" href="#ablauf-anfrage" data-anfrage-fest hidden>' not in text:
        fehler.append("%s: fester Anfrage-Knopf fehlt" % url)
    if 'href="/ratgeber/%s/"' % au["ratgeber"] not in teil:
        fehler.append("%s: Ratgeber-Link fehlt" % url)
    for muss in ["Automatisierungen für", regel, "keine Rechtsberatung", "zuletzt geprüft am " + datum(au["geprueft"]),
                 "Einschätzung", "auf Anfrage", "keine Kunden und keine Referenzen", "Startempfehlung"]:
        if muss.lower() not in s:
            fehler.append("%s#automatisierung: fehlt: %s" % (url, muss))
    if "vertrag zur auftragsbearbeitung" not in s or "datenminimierung" not in s:
        fehler.append("%s#automatisierung: Bedingungen für Personendaten fehlen" % url)
    if "ß" in s:
        fehler.append("%s#automatisierung: ß" % url)
    n = worte(teil)
    if not AUTOMATISIERUNGEN_WORTE[0] <= n <= AUTOMATISIERUNGEN_WORTE[1]:
        fehler.append("%s#automatisierung: %d Wörter" % (url, n))
    if '<a href="#automatisierung">' not in text[:text.index('<section id="alltag"')]:
        fehler.append("%s: Sprungmarke zum Abschnitt fehlt" % url)
    if lastmod_alle.get(url) != max(au["geprueft"], b.get("aktualisiert", au["geprueft"])):
        fehler.append("%s: lastmod nicht gleich Prüfdatum bzw. aktualisiert" % url)
    print("%-42s %d" % (url + "#automatisierung", n))

# --- Technik: Brotkrumen, Bilder, verwandte Links, Über uns, Erreichbarkeit, Sitemap ---
GENERISCH = re.compile(r"(?i)(hier|hier klicken|klicken sie hier|click here|mehr|mehr erfahren|weiter|weiterlesen|link|"
                       r"details|beispielansicht|beispiel ausprobieren|unverbindlich vormerken)")
lastmod = dict(re.findall(r"<loc>https://meyssens\.ch([^<]+)</loc><lastmod>([^<]+)</lastmod>", sitemap))
for url, (text, parser) in sorted(seiten.items()):
    if url == "/gemeinden/":
        continue
    graph = [g for blk in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, flags=re.S)
             for g in json.loads(blk).get("@graph", [])]
    typen = [g["@type"] for g in graph]
    if "SearchAction" in json.dumps(graph):
        fehler.append("%s: SearchAction ohne Suche" % url)
    webseite = [g for g in graph if g["@type"] == "WebPage"]
    if not webseite or webseite[0].get("primaryImageOfPage", {}).get("@type") != "ImageObject":
        fehler.append("%s: WebPage mit ImageObject fehlt" % url)
    if url != "/":
        kette = next((g for g in graph if g["@type"] == "BreadcrumbList"), {"itemListElement": []})["itemListElement"]
        soll = [(x["name"], x["item"].replace("https://meyssens.ch", "")) for x in kette]
        nav = re.search(r'<nav class="brotkrumen(?: bn-krumen)?" aria-label="Brotkrumen"><ol>(.*?)</ol></nav>', text)
        ist = []
        if nav:
            # data-i18n-Attribute (Seiten mit Sprachwahl) sind erlaubt
            ist = [(html.unescape(n), u) for u, n in re.findall(r'<li><a href="([^"]+)"(?: data-i18n="[^"]+")?>([^<]+)</a></li>', nav.group(1))]
            ist += [(html.unescape(n), url) for n in re.findall(r'<li aria-current="page"(?: data-i18n="[^"]+")?>([^<]+)</li>', nav.group(1))]
        if not nav or ist != soll or len(soll) < 2:
            fehler.append("%s: sichtbare Brotkrumen fehlen oder passen nicht zum JSON-LD" % url)
    og = re.search(r'<meta property="og:image" content="https://meyssens\.ch(/[^"]+)">', text)
    tw = re.search(r'<meta name="twitter:image" content="https://meyssens\.ch(/[^"]+)">', text)
    if not og or not tw or og.group(1) != tw.group(1) or not (ROOT / og.group(1).lstrip("/")).is_file():
        fehler.append("%s: og:image/twitter:image fehlt, weicht ab oder Datei fehlt" % url)
    for m in re.finditer(r"<a\b[^>]*>(.*?)</a>", text, flags=re.S):
        sichtbar_link = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", m.group(1)))).strip(" →")
        if GENERISCH.fullmatch(sichtbar_link):
            fehler.append("%s: Linktext ohne Ziel: %s" % (url, sichtbar_link))
    rumpf = text[text.index("<body"):]
    bilder = re.findall(r"<img\b[^>]*>", rumpf)
    for i, b in enumerate(bilder):
        if not re.search(r'\bwidth="\d+"', b) or not re.search(r'\bheight="\d+"', b):
            fehler.append("%s: Bild ohne width/height" % url)
        # web 30.12.2026: Hero-Bild der Startseite (hp-still, fetchpriority=high) lädt sofort wie das erste Bild
        if i > 0 and 'loading="lazy"' not in b and not ('fetchpriority="high"' in b or 'hp-still' in b):
            fehler.append("%s: Bild %d ohne loading=lazy" % (url, i + 1))
        if i == 0 and 'loading="lazy"' in b:
            fehler.append("%s: erstes Bild darf nicht lazy sein" % url)
    if 'href="/ueber-uns/"' not in zwischen(text, "<body", "<main") or \
            'href="/ueber-uns/"' not in text[text.index("<footer"):] if "<footer" in text else True:
        fehler.append("%s: Über uns nicht in Kopf und Fuss verlinkt" % url)
    if url in NOINDEX:
        if url in lastmod:
            fehler.append("%s: noindex, aber in der Sitemap" % url)
    elif url not in lastmod or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", lastmod.get(url, "")):
        fehler.append("%s: lastmod fehlt in der Sitemap" % url)

typen_ueber = json.dumps(re.findall(r'<script type="application/ld\+json">(.*?)</script>', seiten.get("/ueber-uns/", ("",))[0], flags=re.S))
if '\\"@type\\": \\"Person\\"' not in typen_ueber or "AboutPage" not in typen_ueber:
    fehler.append("/ueber-uns/: Seite fehlt oder ohne Person/AboutPage im JSON-LD")
for a in artikel:
    url = "/%s/%s/" % (ARTEN[a["art"]]["ordner"], a["slug"])
    graph = [g for blk in re.findall(r'<script type="application/ld\+json">(.*?)</script>', seiten[url][0], flags=re.S)
             for g in json.loads(blk).get("@graph", [])]
    art = next((g for g in graph if g["@type"] == "Article"), {})
    stand = max(a["geprueft"], a.get("aktualisiert", a["geprueft"]))
    if art.get("datePublished") != a.get("veroeffentlicht") or art.get("dateModified") != stand or \
            art.get("image", {}).get("@type") != "ImageObject":
        fehler.append("%s: Article ohne datePublished/dateModified/ImageObject" % url)
    if lastmod.get(url) != stand:
        fehler.append("%s: lastmod nicht gleich Prüfdatum bzw. aktualisiert" % url)
for p in (p for p in produkte if ist_baustein(p)):
    if lastmod.get("/produkte/%s/" % p["slug"]) != max(p["geprueft"], p.get("aktualisiert", p["geprueft"])):
        fehler.append("/produkte/%s/: lastmod nicht gleich Prüfdatum bzw. aktualisiert" % p["slug"])

# "Das könnte Sie auch interessieren": 3 verschiedene, vorhandene Ziele, nicht die Seite selbst
for url, (text, parser) in seiten.items():
    soll_block = url.startswith(("/branchen/", "/ratgeber/")) and url.count("/") == 3 or \
                 (url.startswith("/produkte/") and url.count("/") == 3 and
                  any(ist_baustein(p) and url == "/produkte/%s/" % p["slug"] for p in produkte))
    if not soll_block:
        continue
    if "data-branche-neu=" in text:
        # neuer Aufbau: dieselben drei Ziele als eine Zeile «Weiterlesen»
        teil = re.search(r'<p class="bn-weiterlesen">.*?</p>', text, flags=re.S)
        ziele = re.findall(r'<a href="([^"]+)">', teil.group(0)) if teil else []
    else:
        teil = zwischen(text, '<section id="verwandt">', "</section>") if '<section id="verwandt">' in text else ""
        ziele = re.findall(r'<a href="([^"]+)" class="feat tile">', teil)
    if len(ziele) != 3 or len(set(ziele)) != 3 or url in ziele or not all(z in seiten for z in ziele):
        fehler.append("%s: 'Das könnte Sie auch interessieren' ohne 3 gültige Links" % url)

# /branchen/: Liste mit Vorschau-Panel bzw. Akkordeon
text = seiten["/branchen/"][0]
nach_p = {p["slug"]: p for p in produkte}
alle_b = []
for b in branchen_daten:
    au = b.get("automatisierungen")
    alle_b.append((b["slug"], b["name"], b["kurz"], b["bausteine"][:3] if au else b["produkte"][:3], au and au["ketten"][0]))
for a in artikel:
    if a["art"] == "branche":
        alle_b.append((a["slug"], a["name"], a["kurz"], a["automatisierung"]["bausteine"][:3], a["automatisierung"]["kette"]))
# Neue Branche nur als branchen_neu/<slug>.json (wie build.py: Eintrag aus der Datei)
import branche_neu as BN_hub
import katalog as KT_hub
import pakete as PK_hub
_alt = {x[0] for x in alle_b}
for _s, _n in sorted(BN_hub.lade(ROOT)["branchen"].items()):
    if _s not in _alt:
        _e = BN_hub.eintrag_aus_json(_s, json.loads(json.dumps(_n)))
        alle_b.append((_e["slug"], _e["name"], _e["kurz"], _e["produkte"][:3], None))
# 07.12.2026: Vereine stehen in der Branchenübersicht (SEO-Prüfung 06.12.2026, Befund 10)
alle_b.sort(key=lambda x: x[1])
zeilen = re.findall(r'<a class="bliste-link" id="bl-([^"]+)" href="/branchen/([^/]+)/" data-branche="\1">'
                    r'<span class="bliste-icon" aria-hidden="true"><svg [^>]+>.*?</svg></span><span class="bliste-text">'
                    r'<span class="bliste-name">([^<]+)</span><span class="bliste-kurz">([^<]+)</span>', text)
if [(z[0], html.unescape(z[2]), html.unescape(z[3])) for z in zeilen] != [x[:3] for x in alle_b] or any(z[0] != z[1] for z in zeilen):
    fehler.append("/branchen/: Liste passt nicht zu den Daten")
for slug, name, kurz, liste, kette in alle_b:
    v = re.search(r'<template id="bv-%s">(.*?)</template>' % re.escape(slug), text, re.S)
    if not v:
        fehler.append("/branchen/: Vorschau fehlt für %s" % slug)
        continue
    v = v.group(1)
    if 'href="/branchen/%s/#angebote"' % slug in v:
        # Branchenseite mit «Ihre Angebote» (12.12.2026): Vorschau zeigt Paket und Abläufe mit Katalogpreis bzw. «Preis nach Aufwand»
        n_ = BN_hub.lade(ROOT)["branchen"].get(slug, {})
        # Endtext 05b (C2): erste Zeile «Büro-Paket» bzw. «Basis» mit festem Monatspreis aus dem Katalog
        if v.count('href="/branchen/%s/#angebote"' % slug) != len(n_.get("ablaeufe", [])) or "«" not in v:
            fehler.append("/branchen/: Vorschau %s: Angebote passen nicht zur Branchenseite" % slug)
        for b_ in re.findall(r"CHF [\d']+", v):
            if b_ not in {KT_hub.chf(KT_hub.ab_monat(x["katalog"])) for x in PK_hub.PAKETE} | {KT_hub.chf(KT_hub.ab_monat(x)) for x in ("paket_buero", "paket_basis")}:
                fehler.append("/branchen/: Vorschau %s: Betrag %s nicht im Katalog" % (slug, b_))
        continue
    punkte = re.findall(r'<li><a href="/produkte/([^/]+)/"><span class="bvor-titel">([^<]+)</span>.*?<span class="status-chip">([^<]+)</span></li>', v)
    if [(x, nach_p[x]["name"], nach_p[x]["status"]) for x in liste] != [(p, html.unescape(t), st) for p, t, st in punkte]:
        fehler.append("/branchen/: Vorschau %s: Bausteine oder Status passen nicht zu produkte.json" % slug)
    if '<a class="btn-p" href="/branchen/%s/">Mehr zu %s ' % (slug, html.escape(name)) not in v or html.escape(kurz) not in v:
        fehler.append("/branchen/: Vorschau %s ohne Nutzen oder Knopf 'Mehr zu'" % slug)
    schritte = [html.unescape(t) for t in re.findall(r'<li class="bvor-schritt [a-z]+" style="--n:\d+">.*?</span>([^<]+)</li>', v)]
    if schritte != ([st["titel"] for st in kette["schritte"]] if kette else []):
        fehler.append("/branchen/: Vorschau %s: Kurzfassung des Ablaufs passt nicht zu Kette A" % slug)
erste = alle_b[0][0]
if ('<div class="bpanel" id="branchen-panel" aria-labelledby="bl-%s">' % erste not in text
        or not re.search(r'<div class="bliste-auf" id="ba-%s">\s*<h3' % re.escape(erste), text)
        or len(re.findall(r'<div class="bliste-auf" id="ba-[^"]+" hidden></div>', text)) != len(alle_b) - 1):
    fehler.append("/branchen/: erste Branche nicht vorgewählt (Panel und Akkordeon)")
if 'type="search"' in text or 'class="feat-grid' in text.split('id="alle"')[1].split("</section>")[0]:
    fehler.append("/branchen/: Suchfeld oder Kachelraster noch vorhanden")

# Welle 2 (Branchen mit Abschnitt "Automatisierungen"): strengere SEO-Werte, eigenes OG-Bild, direkte Links von /branchen/
welle2 = [b for b in branchen_daten if b.get("automatisierungen")]
w2_bausteine = ["/produkte/%s/" % x for b in welle2 for x in b["bausteine"]]
w2_ratgeber = ["/ratgeber/%s/" % a["slug"] for a in artikel if a["art"] == "ratgeber"
               and set(a.get("produkte", [])) & {x for b in welle2 for x in b["bausteine"]}]
# Hauptsuchbegriff aus der Recherche (Ratgeber-Ideen und Suchbegriffe), Kern muss in Title, H1 und erstem Absatz stehen
SUCHBEGRIFF = {"/ratgeber/aufbewahrungsfristen-buchhaltung/": ["Aufbewahr", "Buchhaltung", "Schweiz"],
               "/ratgeber/maengelruege-abnahme-2026/": ["Mängelrüge", "60 Tage"],
               "/ratgeber/sicherheitsnachweis-periodische-kontrolle/": ["Sicherheitsnachweis", "Elektroinstallation"]}
ohne_vorlagen = re.sub(r"<template\b.*?</template>", "", seiten["/branchen/"][0], flags=re.S)
for url in ["/branchen/"] + ["/branchen/%s/" % b["slug"] for b in welle2] + w2_bausteine + w2_ratgeber:
    text = seiten[url][0]
    kopf = text[:text.index("</head>")]
    t = kopf_wert(kopf, r"<title>(.*?)</title>") or ""
    d = kopf_wert(kopf, r'<meta name="description" content="([^"]*)"') or ""
    if not 50 <= len(t) <= 60 or not 120 <= len(d) <= 155:
        fehler.append("%s: Title %d (50 bis 60) oder Description %d Zeichen (120 bis 155)" % (url, len(t), len(d)))
    for k in ("title", "description", "url", "type", "image", "image:alt"):
        if '<meta property="og:%s" content="' % k not in kopf:
            fehler.append("%s: og:%s fehlt" % (url, k))
    bild = kopf_wert(kopf, r'<meta property="og:image" content="https://meyssens\.ch([^"]+)"') or ""
    if url in w2_bausteine + w2_ratgeber and not bild.startswith("/assets/og/%s-" % ("baustein" if "/produkte/" in url else "ratgeber")):
        fehler.append("%s: kein eigenes OG-Bild" % url)
    if url in w2_bausteine + w2_ratgeber and 'href="%s"' % url not in ohne_vorlagen:
        fehler.append("%s: von /branchen/ nicht direkt verlinkt (ausserhalb der Vorschau-Vorlagen)" % url)
    if url in SUCHBEGRIFF:
        h1 = re.sub(r"<[^>]+>", "", re.search(r"<h1[^>]*>(.*?)</h1>", text, flags=re.S).group(1))
        p1 = re.sub(r"<[^>]+>", "", re.search(r"</h1>.*?<p[^>]*>(.*?)</p>", ohne_kasten(text), flags=re.S).group(1))
        for wort in SUCHBEGRIFF[url]:
            for wo, inhalt in (("Title", t), ("H1", h1), ("ersten Absatz", p1)):
                if wort.lower() not in html.unescape(inhalt).lower():
                    fehler.append("%s: Suchbegriff %s fehlt in %s" % (url, wort, wo))

# Automatisierungen und Schnittstellen: acht Beispiele auf /unternehmen/ (mit Karten auf /unternehmen/ und der Startseite), je ein Mini-Beispiel auf jeder Branchenseite.
# Jedes Beispiel als "Beispiel mit erfundenen Daten" gekennzeichnet, mit Beschreibung für Screenreader und Knopf;
# Pilot, Gratis-Prozess-Check, Auftragsbearbeitung, Hosting-Ort und Schnittstellen nur nach Absprache; keine Programmnamen
ablaeufe = json.loads((ROOT / "ablaeufe.json").read_text(encoding="utf-8"))
PROGRAMME = re.compile(r"\b(Bexio|Abacus|Sage|Banana|Run my Accounts|Klara|Outlook|Gmail|Google Kalender|Microsoft|Excel)\b", re.I)
def pruefe_beispiele(url, abschnitt, anzahl):
    figuren = abschnitt.count("data-abl-beispiel>")
    if figuren != anzahl:
        fehler.append("%s: %d statt %d animierte Beispiele" % (url, figuren, anzahl))
    if abschnitt.count('<figcaption class="abl-hinweis">Beispiel mit erfundenen Daten</figcaption>') != anzahl:
        fehler.append("%s: Beispiel nicht als «Beispiel mit erfundenen Daten» gekennzeichnet" % url)
    if abschnitt.count('role="img" aria-label="Beispiel mit erfundenen Daten: ') != anzahl:
        fehler.append("%s: Beschreibung der Beispiele für Screenreader fehlt" % url)
    if abschnitt.count('class="abl-knopf"') != anzahl:
        fehler.append("%s: Knopf zum Anhalten/Abspielen fehlt" % url)
    if 'href="#anfrage" data-thema="Unverbindliches Gespräch per Mail' not in abschnitt:
        fehler.append("%s: Knopf «Unverbindliches Gespräch per Mail» zum Anfrageformular fehlt" % url)
    if PROGRAMME.search(abschnitt):
        fehler.append("%s: konkretes Programm genannt (%s)" % (url, PROGRAMME.search(abschnitt).group(0)))
    if "ß" in abschnitt:
        fehler.append("%s: ß im Abschnitt Automatisierungen" % url)
    if "ablaeufe.css" not in seiten[url][0] or "ablaeufe.js" not in seiten[url][0]:
        fehler.append("%s: ablaeufe.css oder ablaeufe.js nicht eingebunden" % url)
# Rapport-Ablauf «auftrag-rechnung» ist bis zum Bau ausgeblendet (Korrektur mail, 30.12.2026): sieben statt acht Abläufe
AB_AUS = {"auftrag-rechnung"}
AB_U = [x for x in ablaeufe["unternehmen"] if x["id"] not in AB_AUS]
u_text = seiten[MASS][0]
if '<section id="ablaeufe"' not in u_text:
    fehler.append(MASS + ": Abschnitt #ablaeufe fehlt")
else:
    u_ab = zwischen(u_text, '<section id="ablaeufe"', '</section>')
    pruefe_beispiele(MASS, u_ab, len(AB_U))
    if len(AB_U) != 7 or u_ab.count('<article class="abl-block"') != 7:
        fehler.append(MASS + ": nicht genau sieben Abläufe")
    for x in AB_U:
        if '<a class="auto-karte r" href="#ablauf-%s">' % x["id"] not in u_text:
            fehler.append(MASS + ": Karte für Ablauf %s fehlt" % x["id"])
    for muss in ("Sie erhalten einen Richtwert nach Aufwand", "Vertrag zur Auftragsbearbeitung",
                 "Wo die Daten gespeichert werden, nennen wir Ihnen vor dem Start.", "nach Absprache an, wenn eine Schnittstelle besteht",
                 "keine Rechtsberatung", "Sie entscheiden:"):
        if muss not in u_ab:
            fehler.append(MASS + ": im Abschnitt #ablaeufe fehlt «%s»" % muss)
    for x in AB_U:
        if 'id="ablauf-%s"' % x["id"] not in u_ab:
            fehler.append(MASS + ": Baustein #ablauf-%s fehlt" % x["id"])
    ld_u = [json.loads(m) for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', u_text, re.S)]
    liste = [g for d in ld_u for g in d.get("@graph", []) if g.get("@type") == "ItemList" and g.get("@id", "").endswith("#ablaeufe")]
    if not liste or len(liste[0]["itemListElement"]) != 7 or any(e["item"].get("@type") != "Service" or "offers" in e["item"]
                                                                 for e in liste[0]["itemListElement"]):
        fehler.append(MASS + ": JSON-LD ItemList mit sieben Service-Einträgen (ohne Preise) fehlt")
# Startseite Pferd (web, 30.12.2026): alte Prüfungen Branchen-Karussell (bx-*), «So läuft es ab» mit Konfigurator (sx-*),
# Beispiel-Abschnitt und «Gespräch vereinbaren» entfallen. Neu wie mails Erwartungen (pruefung_live_paket.py):
s_text = seiten["/"][0]
alle_branchen = sorted(d.parent.name for d in (ROOT / "branchen").glob("*/index.html") if not GE.entfernt("/branchen/%s/" % d.parent.name))
_h1 = re.findall(r"<h1[^>]*>(.*?)</h1>", s_text, re.S)
if len(_h1) != 1 or "Büro erledigt." not in re.sub(r"<[^>]+>", "", _h1[0]).replace("\u00a0", " "):
    fehler.append("/: nicht genau eine h1 mit «Büro erledigt.»")
if 'href="/konfigurator/' in s_text:
    fehler.append("/: Link auf /konfigurator/ (Lionel 30.12.2026: bis AVV-Ok kein Bestellweg)")
if not re.search(r'<a [^>]*href="#gespraech"[^>]*>\s*Gespräch anfragen', s_text):
    fehler.append("/: Knopf «Gespräch anfragen» → #gespraech fehlt")
for _g in GE.BRANCHEN:
    if 'href="/branchen/%s/"' % _g in s_text:
        fehler.append("/: Branchenliste verlinkt Gesundheitsberuf %s" % _g)
if "Selber einrichten: CHF 0" not in s_text:
    fehler.append("/: «Selber einrichten: CHF 0» fehlt")
if "verfügbar ab Januar 2027" not in s_text:
    fehler.append("/: Hinweis «verfügbar ab Januar 2027» fehlt")
for _ev in ("gespraech-vereinbaren", "preise-klick"):  # web 30.12.2026: beschriebene Ereignisse statt held-*
    if 'data-umami-event="%s"' % _ev not in s_text:
        fehler.append("/: Hero-Knopf ohne data-umami-event=\"%s\"" % _ev)
# Konfigurator adaptiv (11.12.2026): Wahl Gemeinde/Unternehmen, Chips und Kopf je Branche, Vorschau je bestellbarem Baustein,
# Gemeinde-Texte der Gemeinden-Seite; Gemeinden-Seite verlinkt ?fuer=gemeinde. Ablauf im Browser: pruefe_konfigurator_adaptiv.py
k_text = seiten["/konfigurator/"][0]
for muss in ('data-fuer="gemeinde"', 'data-fuer="unternehmen"', 'id="konfigurator-daten"', 'id="konfigurator-vorwahl"', 'id="ka-summe"', 'id="ka-paket"',
             "Mitwirken in Ihrer Gemeinde", "So sieht Mitwirkung aus.", '<script src="/assets/konfigurator.js'):  # Titel: Endtext 08
    if muss not in k_text:
        fehler.append("/konfigurator/: es fehlt %s" % muss)
k_chips = re.findall(r'<a class="ka-chip" href="/konfigurator/\?branche=([a-z0-9-]+)" data-b="', k_text)
k_koepfe = re.findall(r'<article class="ka-branche" data-b="([a-z0-9-]+)" hidden>', k_text)
if sorted(k_chips) != alle_branchen or sorted(k_koepfe) != alle_branchen:
    fehler.append("/konfigurator/: nicht genau ein Chip und ein Kopf je Branche (%d/%d von %d)" % (len(k_chips), len(k_koepfe), len(alle_branchen)))
import katalog as KT
k_frei = sorted(b["id"] for b in KT.bausteine("unternehmen") if not KT.bald(b["id"]))
if sorted(re.findall(r'<figure class="ka-dok" data-vorschau="([a-z_]+)">', k_text)) != k_frei:
    fehler.append("/konfigurator/: Vorschau fehlt für einen bestellbaren Baustein")
if k_text.count("Beispiel mit erfundenen Daten") < len(k_frei) + len(alle_branchen):
    fehler.append("/konfigurator/: Vorschauen nicht als Beispiel mit erfundenen Daten gekennzeichnet")
if 'href="/konfigurator/?fuer=gemeinde"' not in seiten["/gemeinden/"][0]:
    fehler.append("/gemeinden/: Knopf zum Konfigurator (?fuer=gemeinde) fehlt")
KARTE_BA = r'<a class="auto-karte r" href="(/branchen/[a-z-]+/#ba-[a-z0-9-]+)">'
u_karten = re.findall(KARTE_BA, seiten[MASS][0])
if len(u_karten) != 8 or len(set(u_karten)) != 8:
    fehler.append(MASS + ": nicht genau acht verschiedene Karten mit den besten Abläufen je Branche")
# /unternehmen/ (Vorgabe Lionel 30.12.2026): Kopf, «Im Konto», sechs Bausteine mit Preis und Link, So läuft es ab, Software,
# Link auf Abläufe nach Mass, Gespräch; ohne «Kurz gesagt», ohne kleine Zeilen über Titeln, genau eine Ansicht mit Etikett
u_seite = seiten["/unternehmen/"][0]
u_main = zwischen(u_seite, "<main", "</main>")
_reihe = [u_main.find(x) for x in ("<h1>", 'id="konto"', 'id="bausteine"', 'id="ablauf"', 'id="software"', 'href="%s"' % MASS, 'id="gespraech"')]
if -1 in _reihe or _reihe != sorted(_reihe):
    fehler.append("/unternehmen/: Reihenfolge Kopf, Im Konto, Bausteine, So läuft es ab, Software, Abläufe nach Mass, Gespräch stimmt nicht")
if 'class="kurzantwort' in u_main or 'class="s-label' in u_main or "u-hinweis" in u_main or "<form " in u_main:
    fehler.append("/unternehmen/: «Kurz gesagt», kleine Zeile über Titel oder Extras gefunden")
_ansicht = zwischen(u_main, 'id="konto"', "</section>")
if _ansicht.count('<figure class="pf-ansicht') != 1 or "Beispiel mit erfundenen Daten" not in _ansicht or "Freigeben" not in _ansicht \
        or 'class="pf-bild-text"' not in _ansicht or "<img" in _ansicht:
    fehler.append("/unternehmen/: Ansicht «Im Konto» nicht als HTML mit Etikett, «Freigeben» und Beschreibung darunter")
_bs = zwischen(u_main, 'id="bausteine"', "</section>")
_namen = [html.unescape(x) for x in re.findall(r'<article class="u-baustein" id="baustein-[a-z_]+">\s*<h3><a href="[^"]+">([^<]+)</a>', _bs)]
if _namen != ["Mahnwesen", "Offerten nachfassen", "Wartung und Service", "Anfragen", "Unterlagen einfordern", "Rechnungen schreiben"]:
    fehler.append("/unternehmen/: nicht genau die sechs Bausteine (%s)" % _namen)
for _pfad in ("/mahnwesen/", "/offerten-nachfassen/", "/wartung-service/", "/anfragen/", "/unterlagen-einfordern/"):
    if 'href="%s"' % _pfad not in _bs:
        fehler.append("/unternehmen/: Baustein ohne Link auf %s" % _pfad)
for _muss in ("CHF 119 / 219 / 369 im Monat", "bis 30 / 100 / 400 Offerten pro Monat", "CHF 119 / 229 / 379 im Monat",
              "bis 300 / 1'500 / 5'000 Kundinnen und Kunden in der Liste", "nur im Büro-Paket", "Büro-Paket CHF 690 im Monat", "Basis CHF 279 im Monat"):
    if _muss not in html.unescape(re.sub(r"<[^>]+>", "", _bs)):
        fehler.append("/unternehmen/: im Abschnitt Bausteine fehlt «%s»" % _muss)
if not 3 <= zwischen(u_main, 'id="ablauf"', "</section>").count("<li>") <= 4:
    fehler.append("/unternehmen/: «So läuft es ab» nicht mit 3 bis 4 Schritten")
_g = zwischen(u_main, 'id="gespraech"', "</section>")
if _g.count('class="pf-k pf-k-haupt" href="/gespraech/"') != 1:
    fehler.append("/unternehmen/: Gespräch anfragen ohne blauen Hauptknopf auf /gespraech/")
ld_u6 = [json.loads(m) for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', u_seite, re.S)]
liste6 = [g for d in ld_u6 for g in d.get("@graph", []) if g.get("@type") == "ItemList" and g.get("@id", "").endswith("#bausteine")]
if not liste6 or len(liste6[0]["itemListElement"]) != 6 or any(e["item"].get("@type") != "Service" or "offers" in e["item"]
                                                              for e in liste6[0]["itemListElement"]):
    fehler.append("/unternehmen/: JSON-LD ItemList mit sechs Service-Einträgen (ohne Preise) fehlt")
if "<loc>https://meyssens.ch%s</loc>" % MASS not in sitemap:
    fehler.append("%s: fehlt in sitemap.xml" % MASS)
# Startseite: Knopf «Gespräch vereinbaren» im Kopf, im Hero und am Seitenende; Übersetzungen FR/IT/EN vollständig
sprachen = (ROOT / "assets" / "start-sprachen.js").read_text(encoding="utf-8")
for key in set(re.findall(r'data-i18n(?:-html|-alt|-aria)?="([^"]+)"', seiten["/"][0])):
    if sprachen.count('"%s":' % key) != 3:
        fehler.append("/: Übersetzung für %s nicht in allen drei Sprachen (FR/IT/EN)" % key)
for slug in (s for s in ablaeufe["branchen"] if s not in GE.BRANCHEN):
    url = "/branchen/%s/" % slug
    text = seiten.get(url, ("",))[0]
    if "data-branche-neu=" in text:
        continue  # neuer Aufbau: Ablauf im ersten Bildschirm, eigene Prüfung unten
    if '<section id="ablauf-beispiel"' not in text:
        fehler.append("%s: Mini-Beispiel #ablauf-beispiel fehlt" % url)
        continue
    ab = zwischen(text, '<section id="ablauf-beispiel"', "</section>", True)
    pruefe_beispiele(url, ab, 1)
    if 'href="/unternehmen/#ablaeufe"' not in ab:
        fehler.append("%s: Link auf /unternehmen/#ablaeufe fehlt" % url)
    if "Preis nach Aufwand, Richtwert auf Anfrage." not in ab:
        fehler.append("%s: Preis-Hinweis im Mini-Beispiel fehlt" % url)

# Erreichbarkeit: Breitensuche ab der Startseite über interne Links, höchstens 3 Klicks, keine verwaiste Seite
tiefe, offen = {"/": 0}, ["/"]
while offen:
    u = offen.pop(0)
    for ziel in seiten[u][1].links:
        ziel = ziel.split("#")[0].split("?")[0]
        if ziel in seiten and ziel not in tiefe:
            tiefe[ziel] = tiefe[u] + 1
            offen.append(ziel)
for url in seiten:
    if url in NOINDEX:
        continue
    if url.startswith("/auftragserfassung/") and url not in tiefe:
        continue  # E-111: bleibt online, aber bewusst nicht verlinkt, bis Lionel entscheidet
    if url not in tiefe:
        fehler.append("%s: verwaist, von der Startseite nicht erreichbar" % url)
    elif tiefe[url] > 3:
        fehler.append("%s: %d Klicks von der Startseite entfernt" % (url, tiefe[url]))
print("Klicktiefe ab Startseite:", dict(sorted(__import__("collections").Counter(tiefe.values()).items())))

# GEO (05.12.2026): Branchen-, Ratgeber- und Paketseiten mit Kurzantwort, Preis als Text, Datum und 4 bis 6 FAQ
import pakete as PK
geo_seiten = ([u for u in seiten if re.fullmatch(r"/(branchen|ratgeber)/[^/]+/", u)] + [q["pfad"] for q in PK.PAKETE]
              + [x["pfad"] for x in PK.AE_ARTIKEL])
for url in geo_seiten:
    text = seiten[url][0]
    kasten = re.search(r'<div class="kurzantwort[^"]*".*?</div>', text, flags=re.S)
    # Pferd-Stil (Lionel 30.12.2026): Kasten «Kurz gesagt» entfällt auf allen Seiten im Pferd-Stil (im Build entfernt oder per
    # seiten-pferd.css ausgeblendet). Kasten nicht mehr verlangt; FAQ und JSON-LD weiter prüfen.
    k = kasten.group(0) if kasten else ""
    # neuer Aufbau der Branchenseiten (Auftrag Lionel 06.12.2026): Kurzantwort bewusst weiter unten
    if k and (("data-branche-neu=" not in text and text.find(k) > text.find("</h1>") + 40) or text.find("</h1>") < 0):
        fehler.append("%s: Kurzantwort nicht direkt unter dem H1" % url)
    # Branchenseiten (Auftrag Lionel 12.12.2026): Preis nur in «Ihre Angebote», nicht im Kasten wiederholen
    if k and "data-branche-neu=" not in text and not re.search(r"(CHF \d|Preis nach Aufwand|Preis auf Anfrage|Anfrage per Mail)", k):
        fehler.append("%s: Preis als Text fehlt im Kasten" % url)
    if k and not re.search(r'Zuletzt aktualisiert am <time datetime="\d{4}-\d\d-\d\d">\d\d\.\d\d\.\d{4}</time>', k):
        fehler.append("%s: sichtbares Datum «zuletzt aktualisiert» fehlt" % url)
    graph = [x for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, flags=re.S)
             for x in json.loads(m).get("@graph", [])]
    typen = {x.get("@type") for x in graph}
    faq = [x for x in graph if x.get("@type") == "FAQPage"]
    if "Organization" not in typen or not faq:
        fehler.append("%s: Organization oder FAQPage fehlt im JSON-LD" % url)
    elif not 4 <= len(faq[0]["mainEntity"]) <= 6:
        fehler.append("%s: %d FAQ (4 bis 6)" % (url, len(faq[0]["mainEntity"])))
    datum = re.search(r'datetime="([\d-]+)"', k).group(1) if 'datetime="' in k else None
    if datum and not any(x.get("dateModified") == datum for x in graph):
        fehler.append("%s: dateModified im JSON-LD passt nicht zum sichtbaren Datum" % url)
    if any("Lausen" in json.dumps(x.get("address", {}), ensure_ascii=False) for x in graph):
        fehler.append("%s: Lausen als Adresse im JSON-LD" % url)
# Branchenseiten im neuen Aufbau (Auftrag Lionel 06.12.2026, branche_neu.py)
import branche_neu as BN
css_bn = (ROOT / "assets" / "branche.css").read_text(encoding="utf-8")
if "prefers-reduced-motion:reduce" not in css_bn.replace(" ", ""):
    fehler.append("assets/branche.css: keine Regel für prefers-reduced-motion")
js_bn = (ROOT / "assets" / "branche.js").read_text(encoding="utf-8")
if "prefers-reduced-motion" not in js_bn or "IntersectionObserver" not in js_bn or re.search(r"https?://", js_bn):
    fehler.append("assets/branche.js: Animation ohne Einblende-Start, ohne reduzierte Bewegung oder mit fremder Quelle")
neue = [u for u, (t, _) in seiten.items() if "data-branche-neu=" in t]
BN_DATEN = BN.lade(ROOT)["branchen"]
for url in neue:
    text = seiten[url][0]
    slug = url.split("/")[2]
    sp = (ROOT / "assets" / ("branche-%s-sprachen.js" % slug)).read_text(encoding="utf-8")
    d = json.loads(sp[sp.index("=") + 1:].strip().rstrip(";"))
    keys = set(re.findall(r'data-i18n(?:-html|-aria|-placeholder)?="([^"]+)"', text))
    for s in BN.SPRACHEN:
        fehlt = [k for k in keys if not d.get(s, {}).get(k)]
        if fehlt:
            fehler.append("%s: Übersetzung %s fehlt für %s" % (url, s.upper(), ", ".join(sorted(fehlt)[:5])))
        if not d.get("meta", {}).get(s, {}).get("title"):
            fehler.append("%s: Titel %s fehlt" % (url, s.upper()))
    held = zwischen(text, '<section class="bn-held', "</section>")
    if held.count('class="btn-p') != 1:
        fehler.append("%s: erster Bildschirm nicht mit genau einem Hauptknopf" % url)
    # Pferd-Stil (Lionel 30.12.2026): Kopf mit h1 und pf-drei, das Beispiel steht direkt danach als Produktansicht (.pf-ansicht)
    pf = 'class="bn-held bn-pf"' in text
    if pf:
        ansicht = zwischen(text, '<div class="pf-band bn-ansicht-band">', "</section>")
        if 'class="pf-entwurf"' not in ansicht or ">Freigeben<" not in ansicht or "Beispiel mit erfundenen Daten" not in ansicht \
                or 'class="pf-bild-text"' not in ansicht or "Heute" in ansicht:
            fehler.append("%s: Produktansicht nach dem Kopf nicht als Entwurf mit «Freigeben», Beispiel-Hinweis und Beschreibung" % url)
        if held.count("<h1") != 1 or held.count('class="pf-frage"') != 3:
            fehler.append("%s: Kopf nicht mit einer h1 und drei Antworten (pf-drei)" % url)
    elif held.count('class="bn-s ') != 4 or "Beispiel mit erfundenen Daten" not in held:
        fehler.append("%s: Ablauf im ersten Bildschirm nicht mit 4 Stationen und Beispiel-Hinweis" % url)
    # Auftrag Lionel 12.12.2026: Kopf mit Paket und «ab CHF X pro Monat», Hauptknopf «Paket zusammenstellen», Nebenknopf
    # «Anfrage senden»; keine Zeitangabe zur Einrichtung, kein MWST-Hinweis, keine Laufzeit im Kopf
    # Endtext 05b (C2, 30.12.2026): Büro-Paket bzw. Basis mit festem Preis ohne «ab» und Hauptknopf «Gespräch anfragen»
    e05 = 'data-i18n="bn.e5.bausteine"' in held
    if e05 and (not re.search(r"<strong>CHF \d+</strong> im Monat, monatlich kündbar", held)
                or not re.search(r'class="btn-p[^"]*"[^>]*data-i18n="b.gespraech">Gespräch anfragen<', held)):
        fehler.append("%s: Endtext 05b: Paket mit festem Monatspreis oder Hauptknopf «Gespräch anfragen» fehlt im ersten Bildschirm" % url)
    if not e05 and not re.search(r"ab <strong>CHF \d+</strong> pro Monat", held):
        fehler.append("%s: Paket mit Monatspreis fehlt im ersten Bildschirm" % url)
    if 'href="/konfigurator/?branche=%s"' % slug in held and ">Paket zusammenstellen<" not in held:
        fehler.append("%s: Hauptknopf heisst nicht «Paket zusammenstellen»" % url)
    if not e05 and not re.search(r'class="btn-s" data-i18n="b.anfrage"[^>]*>Anfrage senden<', held) and "Bald verfügbar" not in held:
        fehler.append("%s: Nebenknopf «Anfrage senden» fehlt im ersten Bildschirm" % url)
    if re.search(r"Einrichtung ab|Mindestlaufzeit|Testlauf|Minuten|startbereit|MWST", sichtbar_text(held), re.I):
        fehler.append("%s: erster Bildschirm mit Einrichtungsgebühr, Zeitangabe, MWST oder Testlauf" % url)
    # Reihenfolge (Lionel 31.12.2026, Punkt 6): Kopf → Ihre Angebote → Beispiel → Abläufe → Preis (Rechner) → Fragen (mit Quellen) → Gespräch
    nach_held = text[text.index("</section>", text.index('<section class="bn-held')) + len("</section>"):].lstrip()
    if pf and nach_held.startswith('<div class="pf-band bn-ansicht-band">'):
        nach_held = nach_held[nach_held.index("</section></div>") + len("</section></div>"):].lstrip()
    if not nach_held.startswith('<section id="angebote"'):
        fehler.append("%s: «Ihre Angebote» steht nicht direkt nach dem Kopf" % url)
    teile_ = ['<section id="angebote"'] + (['<div class="pf-band bn-ansicht-band">'] if pf else []) + ['<section id="ablaeufe"'] \
        + (['<section id="rechner"'] if '<section id="rechner"' in text else []) + ['<section id="fragen"', '<section id="quellen"', '<section id="anfrage-abschnitt"']
    reihe = [text.find(x) for x in teile_]
    if -1 in reihe or reihe != sorted(reihe) or '<section id="bald"' in text:
        fehler.append("%s: Reihenfolge Angebote, Beispiel, Abläufe, Preis, Fragen, Gespräch stimmt nicht (oder alter Abschnitt «bald»)" % url)
    ang = zwischen(text, '<section id="angebote"', "</section>")
    n_ablaeufe = len(BN_DATEN[slug]["ablaeufe"]) if slug in BN_DATEN else 0
    if ang.count("<article class=") != n_ablaeufe or ang.count('<article class="bn-paket ') != 1:
        fehler.append("%s: «Ihre Angebote» nicht mit Paket und einer Karte je Ablauf (%d)" % (url, n_ablaeufe))
    if sichtbar_text(zwischen(text, "<main", "</main>")).count("meyssens ist nicht mwst-pflichtig") != 1 or "meyssens ist nicht mwst-pflichtig" not in sichtbar_text(ang):
        fehler.append("%s: MWST-Hinweis nicht genau einmal (am Ende von «Ihre Angebote»)" % url)
    for teil, name in ((zwischen(text, '<div class="kurzantwort', "</div>"), "Kurz gesagt"), (zwischen(text, '<section id="fragen"', "</section>"), "Fragen")):
        if re.search(r"CHF [\d']+ pro Monat", sichtbar_text(teil), re.I):
            fehler.append("%s: Preis in «%s» wiederholt" % (url, name))
    if len(re.findall(r'<a href="#[a-z-]+"', zwischen(text, '<div class="bn-sprung"', "</div>"))) != 3:
        fehler.append("%s: nicht genau drei Anker" % url)
    # Funnel (07.12.2026): Leiste mit Anfrage, Vormerken (Paket «bald») oder Konfigurator mit Vorwahl der Branche
    leiste_ = zwischen(text, 'id="bn-leiste"', "</div>") if 'id="bn-leiste"' in text else ""
    # Lionel 30.12.2026 (über zus): Bestellknöpfe der Branchenseiten führen zu «Gespräch anfragen» (/gespraech/)
    if 'href="#anfrage"' not in leiste_ and 'href="/gespraech/"' not in leiste_ and 'href="/konfigurator/?branche=%s"' % slug not in leiste_:
        fehler.append("%s: klebende Leiste mit Anfrage oder Konfigurator fehlt" % url)
    if text.count('class="angebot') or "Passende Produkte" in text:
        fehler.append("%s: altes Produktraster noch vorhanden" % url)
    main = re.sub(r"<!-- (quelle|langtext) -->.*?<!-- /\1 -->", "", zwischen(text, "<main", "</main>"), flags=re.S)
    if BN.VERBOTEN.search(main):
        fehler.append("%s: «%s» im Seiteninhalt" % (url, BN.VERBOTEN.search(main).group(0)))
    if '<section id="quellen"' not in text or text.find('<section id="quellen"') < text.find('<section id="fragen"'):
        fehler.append("%s: Quellen fehlen oder stehen nicht unter den Fragen" % url)
print("Branchenseiten im neuen Aufbau geprüft: %d" % len(neue))
robots = (ROOT / "robots.txt").read_text(encoding="utf-8")
for bot in ("OAI-SearchBot", "ChatGPT-User", "PerplexityBot", "ClaudeBot", "Claude-SearchBot", "Google-Extended"):
    if "User-agent: %s" % bot not in robots:
        fehler.append("robots.txt: %s fehlt" % bot)
if "Sitemap: https://meyssens.ch/sitemap.xml" not in robots or re.search(r"(?m)^Disallow: /\s*$", robots):
    fehler.append("robots.txt: Sitemap fehlt oder Disallow: /")
if not (ROOT / "llms.txt").is_file():
    fehler.append("llms.txt fehlt")
if not list(ROOT.glob("[0-9a-f]" * 32 + ".txt")):
    fehler.append("IndexNow-Schlüsseldatei fehlt")
print("GEO geprüft: %d Seiten" % len(geo_seiten))
# Laufzeit Unternehmens-Pakete (06.12.2026): 3 Monate, danach monatlich kündbar; Garagen-Branchenseite eigener Preis
for url, (text, _) in seiten.items():
    if re.search(r"Mindestlaufzeit (?:von )?12", text):
        fehler.append("%s: noch Mindestlaufzeit 12 Monate" % url)
# Preise je Baustein (Katalog, 07.12.2026): Seite -> Katalog-Baustein; der kleinste Monatspreis steht auf der Seite
import katalog as KT
PREIS_WAECHTER = {
    "/branchen/garagen/": "wartung", "/branchen/sanitaer-heizung/": "wartung", "/wartung-service/": "wartung",
    "/unterlagen-einfordern/": "unterlagen",
    # /branchen/treuhaender/ seit 28.12.2026 nicht mehr: die Seite nennt keinen Preis von «Unterlagen einfordern» (bisher passte nur
    # zufällig «CHF 79» des Mail-Assistenten), sie bietet das Paket «Kanzlei» (bald) an
    "/branchen/architekturbueros/": "offerten", "/anfragen/": "anfragen",
    "/branchen/bauunternehmen/": "mahnwesen", "/mahnwesen/": "mahnwesen",
}
for url, bid in PREIS_WAECHTER.items():
    t_ = seiten.get(url, ("",))[0]
    if KT.chf(KT.ab_monat(bid)) not in t_:
        fehler.append("%s: Monatspreis ab %s (Katalog %s) fehlt" % (url, KT.chf(KT.ab_monat(bid)), bid))
for url in ("/mahnwesen/", "/anfragen/", "/wartung-service/", "/unterlagen-einfordern/"):
    t_ = seiten.get(url, ("",))[0]
    bid = PREIS_WAECHTER[url]
    for _, _, rp in KT.staffeln(bid):
        if KT.chf(rp) not in t_:
            fehler.append("%s: Staffelpreis %s fehlt" % (url, KT.chf(rp)))
    if KT.START["texte"][KT.start(bid)["modus"]].split(":")[0] not in t_:
        fehler.append("%s: Kennzeichnung aus startbereitschaft.json fehlt" % url)
    if PK.KONFIG_KNOPF not in t_ or 'href="/konfigurator/"' not in t_:
        fehler.append("%s: Knopf «%s» fehlt" % (url, PK.KONFIG_KNOPF))
    ld_ = " ".join(re.findall(r'<script type="application/ld\+json">(.*?)</script>', t_, flags=re.S))
    if '"AggregateOffer"' not in ld_ or '"unitCode": "MON"' not in ld_ or '"lowPrice"' not in ld_ or '"highPrice"' not in ld_:
        fehler.append("%s: JSON-LD ohne AggregateOffer mit Monatspreis je Staffel" % url)
# Status aus dem Katalog: «bald» steht genau dann auf der Paketseite, wenn der Baustein im Katalog «bald» ist (E-74: alle verfügbar)
for _bid, _url in (("unterlagen", "/unterlagen-einfordern/"), ("offerten", "/offerten-nachfassen/")):
    _t = seiten.get(_url, ("",))[0]
    if ("bald verfügbar" in _t.lower()) != KT.bald(_bid) or KT.chf(KT.ab_monat(_bid)) not in _t:
        fehler.append("%s: Status «bald» oder Katalogpreis passt nicht zum Katalog" % _url)
pr = seiten["/preise/"][0]
for b in KT.bausteine():
    if KT.bald(b["id"]):   # Lionel 30.12.2026: /preise/ zeigt nur Bestellbares (drei Pakete + Bausteine-Tabelle)
        if b["name"] in sichtbar_text(pr) and b["name"] + ", bald verfügbar" not in html.unescape(pr):
            fehler.append("/preise/: %s ohne «bald verfügbar» genannt" % b["name"])
        continue
    for _, _, rp in KT.staffeln(b["id"]):
        if KT.chf(rp) not in pr:
            fehler.append("/preise/: %s %s fehlt" % (b["name"], KT.chf(rp)))
    if KT.bald(b["id"]) and b["name"] + ", bald verfügbar" not in html.unescape(pr):
        fehler.append("/preise/: %s nicht als bald verfügbar gekennzeichnet" % b["name"])
for g in KT.gemeinde_pakete():
    for url in ("/gemeinden/",):   # /preise/: Gemeinden nur als Link (Lionel 30.12.2026)
        if KT.chf(KT.gemeinde_jahr(g)) not in seiten[url][0]:
            fehler.append("%s: Gemeinde-Jahrespreis %s fehlt" % (url, KT.chf(KT.gemeinde_jahr(g))))
for muss in (KT.buendel_text(), KT.jahres_text(), KT.einrichtung_text("unternehmen"), PK.KONFIG_KNOPF):
    if muss not in html.unescape(pr):
        fehler.append("/preise/: «%s» fehlt" % muss)
# E-77 (08.12.2026): Bausteine mit Katalogstatus «bald» (Mail-Assistent, Chatbot bis Vertex steht) sind nirgends bestellbar:
# kein Branchenpaket, auf der Produktseite «Bald verfügbar» und keine Startbereitschaft
for _f in sorted((ROOT / "branchen_neu").glob("[a-z]*.json")):
    _p = json.loads(_f.read_text(encoding="utf-8")).get("paket")
    if _p and KT.bald(_p):
        fehler.append("branchen_neu/%s: Paket %s ist «bald» und nicht bestellbar" % (_f.name, _p))
for _slug, _bid in (("mail-assistent", "mailassistent"), ("website-chatbot", "chatbot")):
    _t = html.unescape(seiten.get("/produkte/%s/" % _slug, ("",))[0])
    if KT.bald(_bid) and ("Bald verfügbar" not in _t or "Selbst einrichten" in _t or "Wir richten ein" in _t):
        fehler.append("/produkte/%s/: «bald», aber nicht so gekennzeichnet oder mit Startbereitschaft" % _slug)
# E-77: Anfragen ohne KI-Versprechen (Entwürfe aus Vorlagen mit Platzhaltern)
# Navigation «KI-Automatisierung» und der Auftragserfassungs-Hinweis «Anbieter des KI-Modells» sind kein Anfragen-Versprechen
KI_VERSPRECHEN = re.compile(r"(?i)\bKI\b(?!-automatisierung|-modell)|künstliche intelligenz|\bintelligent|versteht|nach (Thema|Anlass|Art des Termins) sortiert")
for _url in ["/anfragen/"] + ["/branchen/%s/" % _f.stem for _f in sorted((ROOT / "branchen_neu").glob("[a-z]*.json"))
                              if json.loads(_f.read_text(encoding="utf-8")).get("paket") == "anfragen"]:
    # Verkaufsteil der Seite; Fragen, Hintergrund (Rechtslage zu KI-Anwendungen) und Quellen sind kein Versprechen
    _t = re.sub(r'<section id="(fragen|hintergrund|quellen)".*?</section>', " ", seiten.get(_url, ("",))[0], flags=re.S)
    _m = KI_VERSPRECHEN.search(sichtbar_text(_t))
    if _m:
        fehler.append("%s: KI-Versprechen bei Anfragen («%s»)" % (_url, _m.group(0)))
# Gemeinden nur Jahresrechnung (Lionel 08.12.2026, E-75): /gemeinden/ in allen Sprachen ohne Monatspreis, Monatsabo oder «monatlich kündbar»
GEMEINDE_MONAT = re.compile(r"(?i)monatlich kündbar|Monatspreis|Monatsabo|pro Monat|par mois|prix mensuel|abonnement mensuel|résiliable chaque mois|"
                            r"al mese|prezzo mensile|abbonamento mensile|disdicibile ogni mese|per month|monthly")
for url, text in [("/gemeinden/", seiten["/gemeinden/"][0])] + [(u, x) for u, x in sprachseiten.items() if u.endswith("/gemeinden/")]:
    m = GEMEINDE_MONAT.search(sichtbar_text(text))
    if m:
        fehler.append("%s: Gemeinden zahlen nur jährlich, gefunden «%s»" % (url, m.group(0)))
# Beträge, die auch ein Unternehmenspreis sind (Katalog .5: Büro-Paket Gross CHF 1'190 = 11'900/10), zählen nicht als Gemeinde-Monatspreis
_u_preise = {st["preis_monat_rappen"] for b_ in json.load(open(ROOT / "assets" / "katalog.json", encoding="utf-8"))["bausteine"]
             if b_.get("zielgruppe") == "unternehmen" for st in b_.get("staffeln", []) if "preis_monat_rappen" in st}
for g in KT.gemeinde_pakete():
    if g["preis_monat_rappen"] in _u_preise:
        continue
    if KT.chf(g["preis_monat_rappen"]) + " pro Monat" in html.unescape(seiten["/preise/"][0]):
        fehler.append("/preise/: Gemeinde-Monatspreis %s" % KT.chf(g["preis_monat_rappen"]))
# Kennzeichnung bei jedem Baustein (Paketseiten, Branchenseiten mit Paket, /preise/) nur aus startbereitschaft.json
for url, (text, _) in seiten.items():
    if "data-branche-neu=" in text and 'data-i18n="b.start"' in text:
        m = re.search(r'data-i18n="b.start">([^<]*)<', text)
        if not m or html.unescape(m.group(1)) not in [KT.START["texte"][e["modus"]].replace("{werktage}", str(e.get("werktage") or e.get("werktage_auftrag")))
                                                      for e in KT.START["bausteine"].values()]:
            fehler.append("%s: Kennzeichnung nicht aus startbereitschaft.json" % url)
if 'href="/gemeinden/"' not in pr:   # Kennzeichnung je Baustein steht auf den Paketseiten; /preise/ nach Lionels Aufbau 30.12.2026
    fehler.append("/preise/: Link auf /gemeinden/ fehlt")

# Neues Preismodell (Auftrag web/Lionel 07.12.2026): jeder CHF-Betrag in Preis-Zusammenhang kommt im Katalog vor; keine alten Begriffe;
# kein Serverstandort. Ausnahmen der Betragsprüfung, mit Grund:
#   /auftragserfassung/ (nicht im Katalog, Preise unverändert), /ratgeber/ (Gesetzes- und Praxisfakten wie Bussen und Schwellenwerte),
#   /werkzeuge/ (Rechenbeispiele der Werkzeuge), Beispiele mit erfundenen Daten (Rechnungsbeträge in Abläufen) und Gesetzesfakten in
#   Branchen-FAQ: dort steht der Betrag nicht in einem Preissatz (siehe PREIS_SATZ).
AUSNAHMEN_BETRAG = ("/auftragserfassung/", "/ratgeber/", "/werkzeuge/", "/vorschau-")
BETRAG = re.compile(r"CHF\s?(\d{1,3}(?:['’\u2009 ]\d{3})*|\d+)(?:\.(\d{2}))?")
PREIS_SATZ = re.compile(r"pro Monat|im Monat|par mois|al mese|per month|monatlich|Monatspreis|Monatsabo|einmalig|Einrichtung|ab CHF|kostet|Preis|Bündelrabatt|Jahreszahlung", re.I)
KATALOG_BETRAEGE = KT.betraege() | BN_hub.entwurf_betraege(ROOT, KT)  # dazu Entwurfspakete (nur lokal, branchen_neu/_pakete_entwurf.json, falls vorhanden)
# Einrichtung (Lionel 30.12.2026): «Selber einrichten: CHF 0» ist der einzige erlaubte Betrag ausserhalb des Katalogs, nur in diesem Satz
EINRICHTEN_NULL = re.compile(r"(?:selber|selbst) einrichten:? CHF 0\b|par vous-même\s?: CHF 0\b|da sé: CHF 0\b|by yourself: CHF 0\b", re.I)
GANZE_SEITE = ("/preise/", "/konfigurator/", "/gemeinden/", "/hilfe/", "/agb/", "/datenschutz/", "/avv/")
ALT_BEGRIFF = re.compile(r"Mindestlaufzeit|Testlauf|\bkostenlos\w*|\bgratis\b|\bPilot\w*|Einrichtung ab CHF 1['’]500|Einrichtung ab CHF 3['’]500|"
                         r"Einrichtung ab CHF 4['’]500|\binkl\.? ?MWST|inklusive MWST|inkl\.? Mehrwertsteuer|verbindliche[nr]? Preis nach|Preis nach Gespräch|30 Tage Rückerstattung|Laufzeit 12 Monate", re.I)
STANDORT = re.compile(r"in der Schweiz gehostet|gehostet in der Schweiz|Hosting in der Schweiz|Hosting in Zürich|Rechenzentrum|Datenhaltung in der Schweiz|"
                      r"Server in der Schweiz|Daten in der Schweiz|hébergement en Suisse|hébergé en Suisse|hosting in Svizzera|hosted in Switzerland", re.I)
# Einzige Ausnahme Standort: Datenschutzerklärung der Website zur Besucherstatistik (eigene VM, Rechtsangabe zur Website selbst)
STANDORT_ERLAUBT = ("gespeichert im Rechenzentrum Amsterdam (Niederlande)",  # DSE 2026-12-29-8 Abschnitt 4: Pflichtangabe Speicherort der Kopie ausser Haus (E-243), keine Werbung
                    "virtuelle Maschine bei Google Cloud im Rechenzentrum Zürich", "Verlust des ganzen Rechenzentrums",  # AVV 5: Grenze der Sicherungen, kein Ort (E-84)
                    "machine virtuelle", "macchina virtuale", "virtual machine")
STANDORT_ORDNER_AUS = ("/ratgeber/",)  # Ratgeber: Rat an Leser («Prüfen Sie, wo die Daten gehostet werden»), keine Aussage über uns


def sichtbar_und_ld(t):
    t = re.sub(r"<script(?![^>]*ld\+json)[^>]*>.*?</script>|<style.*?</style>|<!--.*?-->", " ", t, flags=re.S)
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)))


def betrag_rappen(m):
    return int(re.sub(r"\D", "", m.group(1))) * 100 + int(m.group(2) or 0)


alle = list((u, t) for u, (t, _) in seiten.items()) + list(sprachseiten.items())
for url, text in alle:
    de = re.sub(r"^/(fr|it|en)/", "/", url)
    if de.startswith(AUSNAHMEN_BETRAG):
        continue
    body = text[text.find("<body"):]
    teil = body[body.find("<main"):body.find("</main>")] if "<main" in body else body
    # Beispiele mit erfundenen Daten (Abläufe, Geräte, Beispielrechnungen) zählen nicht als Preisangabe
    teil = re.sub(r'<(figure|article) class="(?:bn-ablauf|bn-fluss|pk-ablauf|geraet|abl-|pf-item|pf-ansicht)[^"]*".*?</\1>', " ", teil, flags=re.S)
    # Startseite «So läuft es ab»: Konfigurator-Beispiel nachrechnen (Positionen aus dem Katalog, Bündelrabatt, Rundung auf 5 Rappen
    # wie assets/preis.js), danach aus der Betragsprüfung nehmen
    for fig in re.findall(r'<figure class="sx-bild sx-bild1">.*?</figure>', teil, flags=re.S):
        rp = [int(re.sub(r"\D", "", a)) * 100 + int(b or 0) for a, b in re.findall(r"CHF ([\d']+)(?:\.(\d\d))?", fig)]
        mit_rabatt = "sx-rabatt" in fig   # ab Katalog .6 ohne Bündelrabatt: keine Rabattzeile (Lionel 28.12.2026)
        pos, rab, tot = (rp[:-2], rp[-2], rp[-1]) if mit_rabatt else (rp[:-1], 0, rp[-1])
        proz = max([r["prozent"] for r in KT.KAT["buendel_rabatt"] if len(pos) >= r["ab_bausteine"]] or [0])
        soll = int((sum(pos) - sum(pos) * proz / 100 + 2.5) // 5 * 5)
        if len(pos) < 2 or any(x not in KT.betraege() for x in pos) or tot != soll or rab != sum(pos) - soll:
            fehler.append("%s: Konfigurator-Beispiel rechnet nicht mit dem Katalog (%s)" % (url, rp))
    teil = re.sub(r'<figure class="sx-bild sx-bild1">.*?</figure>', " ", teil, flags=re.S)
    # Produktansicht der Branchenseiten (Entwurf und Beispielsatz «Beispiel mit erfundenen Daten», Endtext 05b): Beispielbeträge, keine Preise
    teil = re.sub(r'<div class="pf-band bn-ansicht-band">.*?</section></div>', " ", teil, flags=re.S)
    # Langtext «Hintergrund» der Branchenseiten = Ratgeber-Fakten; FAQ ohne Preisfrage = Gesetzes- und Praxisfakten
    teil = re.sub(r'<section id="hintergrund".*?</section>', " ", teil, flags=re.S)
    # Rechner «Was kostet Sie das heute?»: Stunden × Stundensatz der Leserin ist kein Preis von uns (Paketpreis bleibt geprüft)
    teil = re.sub(r'<strong data-r="heute">[^<]*</strong>', " ", teil)
    # Handy kürzer (30.12.2026): Fragen der Branchenseiten auch als <details class="bn-frage hz-frage"><summary><h3>…
    teil = re.sub(r'<(div|details) class="(?:bn-frage|qa)(?: hz-frage)?">\s*(?:<summary>)?<h3[^>]*>(?:(?!</h3>).)*</h3>.*?</\1>',
                  lambda m: m.group(0) if re.search(r"kost|Preis|Abo|co[uû]t|prix|cost|price", m.group(0).split("</h3>")[0], re.I) else " ", teil, flags=re.S)
    roh = sichtbar_und_ld(re.sub(r'<script type="application/ld\+json">.*?</script>', " ", teil, flags=re.S))
    roh += " " + " ".join(html.unescape(x) for x in re.findall(r'<meta name="description" content="([^"]*)"', text))
    for satz in re.split(r"(?<=[.!?;])\s+", roh):
        for m in BETRAG.finditer(satz):
            if betrag_rappen(m) == 0 and EINRICHTEN_NULL.search(satz):
                continue
            if (de in GANZE_SEITE or de.startswith("/hilfe/") or PREIS_SATZ.search(satz)) and betrag_rappen(m) not in KATALOG_BETRAEGE:
                fehler.append("%s: Betrag %s nicht im Katalog («%s»)" % (url, m.group(0), satz.strip()[:120]))
    for ld_ in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, flags=re.S):
        for pr_ in re.findall(r'"(?:price|lowPrice|highPrice)": ([\d.]+)', ld_):
            if round(float(pr_) * 100) not in KATALOG_BETRAEGE:
                fehler.append("%s: JSON-LD-Preis %s nicht im Katalog" % (url, pr_))
        if '"EUR"' in ld_:
            fehler.append("%s: JSON-LD mit EUR" % url)
for url, text in alle + [("/404.html", (ROOT / "404.html").read_text(encoding="utf-8"))]:
    sicht = sichtbar_und_ld(text)
    for m in ALT_BEGRIFF.finditer(sicht):
        if not re.sub(r"^/(fr|it|en)/", "/", url).startswith(("/vorschau-",)):
            fehler.append("%s: alter Begriff «%s» («%s»)" % (url, m.group(0), sicht[max(0, m.start() - 50):m.end() + 40].strip()))
    if not re.sub(r"^/(fr|it|en)/", "/", url).startswith(STANDORT_ORDNER_AUS):
        sicht = sichtbar_und_ld(re.sub(r'<section id="hintergrund".*?</section>', " ", text, flags=re.S))
        for m in STANDORT.finditer(sicht):
            umgebung = sicht[max(0, m.start() - 160):m.end() + 40]
            if not any(x in umgebung for x in STANDORT_ERLAUBT):
                fehler.append("%s: Serverstandort «%s» («%s»)" % (url, m.group(0), umgebung[100:].strip()))
for datei in ["llms.txt"] + ["assets/%s" % d.name for d in sorted((ROOT / "assets").glob("*-sprachen.js"))]:
    inhalt = (ROOT / datei).read_text(encoding="utf-8")
    if datei.endswith(".js"):
        inhalt = re.sub(r"/\*.*?\*/|^\s*//.*$", " ", inhalt, flags=re.S | re.M)  # Kommentare sind unsichtbar
        inhalt = re.sub(r'"[^"\n]*"\s*:|#pilot\b|\.pilot\b', " ", inhalt)  # Schlüssel und Anker sind unsichtbar
    for m in ALT_BEGRIFF.finditer(inhalt):
        fehler.append("%s: alter Begriff «%s»" % (datei, m.group(0)))
    for m in STANDORT.finditer(inhalt):
        if not any(x in inhalt[max(0, m.start() - 160):m.end() + 40] for x in STANDORT_ERLAUBT):
            fehler.append("%s: Serverstandort «%s»" % (datei, m.group(0)))
llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
for m in BETRAG.finditer(llms[:llms.find("## Hauptseiten")]):
    zeile = llms[llms.rfind("\n", 0, m.start()):m.end()]
    if betrag_rappen(m) == 0 and EINRICHTEN_NULL.search(llms[max(0, m.start() - 40):m.end()]):
        continue  # «Selber einrichten: CHF 0» (Lionel 30.12.2026)
    if "Auftragserfassung" not in llms[max(0, m.start() - 400):m.start()] and betrag_rappen(m) not in KATALOG_BETRAEGE:
        fehler.append("llms.txt: Betrag %s nicht im Katalog" % m.group(0))
if "/konfigurator/" in llms or "/hilfe/" in llms or "/agb/" in llms:
    fehler.append("llms.txt: Entwurfsseiten (Konfigurator, Hilfe, AGB) verlinkt")
# Newsletter kein eigener Baustein: nicht unter «Weitere Bausteine» und ohne eigenen Preis
for url, (text, _) in seiten.items():
    w = re.search(r'<p class="bn-weitere">.*?</p>', text, flags=re.S)
    if w and "/produkte/newsletter/" in w.group(0):
        fehler.append("%s: Newsletter als weiterer Baustein" % url)
nl = seiten.get("/produkte/newsletter/", ("",))[0]
if "Kommt in die Pakete Anfragen und Wartung und Service" not in nl or "Preis nach Aufwand" in nl:  # E-243: Newsletter fehlt noch
    fehler.append("/produkte/newsletter/: nicht als Teil der Pakete Anfragen und Wartung und Service gekennzeichnet")
# Konfigurator: IDs des Gerüsts (~/ms/saas/katalog/konfigurator_geruest/index.html), noindex, nicht in der Sitemap, Branchenliste
kf = seiten.get("/konfigurator/", ("",))[0]
for id_ in ("konfigurator", "teil-unternehmen", "h-bausteine", "branche", "bausteine", "teil-gemeinde", "h-gemeinde", "g-name", "g-einwohner",
            "g-label", "einrichtung", "einrichtung-preis", "positionen", "meldung", "weiter", "betrieb-hinweis"):
    if 'id="%s"' % id_ not in kf:
        fehler.append("/konfigurator/: id «%s» des Gerüsts fehlt" % id_)
for name in ('name="zielgruppe" value="unternehmen"', 'name="zielgruppe" value="gemeinde"', 'name="zahlweise" value="monat"', 'name="zahlweise" value="jahr"',
             'data-app="https://app.meyssens.ch"', 'data-assets="/assets/"', "/assets/preis.js", "/assets/konfigurator.js", "/assets/konfigurator.css"):
    if name not in kf:
        fehler.append("/konfigurator/: «%s» fehlt" % name)
if 'name="robots" content="noindex' not in kf or "/konfigurator/" in sitemap:
    fehler.append("/konfigurator/: nicht noindex oder in der Sitemap")
alle_branchen = sorted(re.findall(r'<option value="([a-z0-9-]+)">', kf))
erwartet = sorted({u.split("/")[2] for u in seiten if re.fullmatch(r"/branchen/[^/]+/", u)})
if alle_branchen != erwartet:
    fehler.append("/konfigurator/: Branchenliste weicht von den Branchenseiten ab")
# konfigurator.js gehört seit 30.12.2026 zus (web): eigener Stand, aber nie eine Übergabe an die App
_kj = (ROOT / "assets" / "konfigurator.js").read_text(encoding="utf-8")
if "/start?k=" in _kj.replace("früher <app>/start?k=", ""):
    fehler.append("assets/konfigurator.js: Übergabe an app/start (Bestellweg) vorhanden")
# AVV (Lionel 30.12.2026): bis zu seinem Ok kein Bestellweg; Konfigurator endet mit «Gespräch anfragen» (/gespraech/), #weiter verborgen
ks = (ROOT / "assets" / "konfigurator-schritte.js").read_text(encoding="utf-8")
if ('<p hidden><a id="weiter"' not in kf or "Schritt 1 von 2" not in kf or 'data-schritt="3"' in kf or '"Gespräch anfragen"' not in ks
        or 'location.href = "/gespraech/"' not in ks or "&schritt=3" in ks):
    fehler.append("/konfigurator/: Schritt 2 endet nicht mit «Gespräch anfragen» oder Bestellweg in die App noch offen")
for url, (text, _) in seiten.items():
    if url.startswith(("/branchen/", "/agb/")) or url == "/":
        continue
    if re.search(r"api/v1/bestell|app\.meyssens\.ch/start", text) or re.search(r">\s*(?:Jetzt bestellen|Bestellen|Prüfen und bestellen|Büro-Paket wählen|Paket aktivieren|Jetzt einrichten)\s*</(?:a|button)>", text):
        fehler.append("%s: Bestellknopf oder Bestellweg (AVV: nur «Gespräch anfragen»)" % url)
for url in ["/hilfe/", "/hilfe/konto/", "/hilfe/zahlung/", "/hilfe/kuendigung/", "/hilfe/export/", "/hilfe/postfach/", "/hilfe/pakete/", "/agb/", "/datenschutz/", "/avv/"]:
    t_ = seiten.get(url, ("",))[0]
    if 'name="robots" content="noindex' not in t_ or "<loc>https://meyssens.ch%s</loc>" % url in sitemap:
        fehler.append("%s: fehlt, nicht noindex oder in der Sitemap" % url)
    if url.startswith("/hilfe/") and ('<a class="pf-k pf-k-haupt" href="/gespraech/">Gespräch anfragen</a>' not in zwischen(t_, '<section id="anfrage"', "</section>")
                                      if '<section id="anfrage"' in t_ else True):
        fehler.append("%s: ohne Kasten «Gespräch anfragen» am Schluss (Artikel-Vorlage)" % url)
    # Vor dem Livegang (saas_status.json recht_freigegeben=false): Hinweis «noch nicht in Kraft» (E-84, vorher «Entwurf, nicht in Kraft»)
    if url in ("/agb/", "/datenschutz/", "/avv/") and not json.loads((ROOT / "saas_status.json").read_text(encoding="utf-8"))["recht_freigegeben"] \
            and "noch nicht in Kraft" not in t_:
        fehler.append("%s: Hinweis «noch nicht in Kraft» fehlt" % url)
# Sprachfassungen /fr/, /it/, /en/ (07.12.2026): Sprache, canonical, hreflang auf alle Varianten, Titel/Beschreibung,
# keine Angebotswörter, interne Links gültig, in der Sitemap; jede deutsche Seite mit Sprachwahl hat drei Fassungen
HREF_SPRACHE = {"fr": "fr-CH", "it": "it-CH", "en": "en"}
sitemap_text = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
sprach_titel = {}
for url, text in sprachseiten.items():
    lang = url.split("/")[1]
    de = url[len(lang) + 1:]
    kopf = text[:text.index("</head>")]
    if '<html lang="%s"' % HREF_SPRACHE[lang] not in text:
        fehler.append("%s: html lang fehlt" % url)
    if '<link rel="canonical" href="https://meyssens.ch%s">' % url not in kopf:
        fehler.append("%s: canonical nicht auf sich selbst" % url)
    for l, code in (("de", "de-CH"), ("fr", "fr-CH"), ("it", "it-CH"), ("en", "en")):
        ziel = de if l == "de" else "/%s%s" % (l, de)
        if '<link rel="alternate" hreflang="%s" href="https://meyssens.ch%s">' % (code, ziel) not in kopf:
            fehler.append("%s: hreflang %s fehlt" % (url, code))
    t = (re.search(r"<title>(.*?)</title>", kopf, re.S) or [None, ""])[1]
    d = (re.search(r'<meta name="description" content="([^"]*)"', kopf) or [None, ""])[1]
    if not t or len(html.unescape(t)) > 70 or not d or len(html.unescape(d)) > 170:
        fehler.append("%s: Titel oder Beschreibung fehlt oder zu lang" % url)
    if t in sprach_titel:
        fehler.append("%s: Titel doppelt mit %s" % (url, sprach_titel[t]))
    sprach_titel[t] = url
    if "<loc>https://meyssens.ch%s</loc>" % url not in sitemap_text:
        fehler.append("%s: fehlt in der Sitemap" % url)
    for h in re.findall(r'href="(/[^"#?]*)', text):
        if not ziel_existiert(h):
            fehler.append("%s: interner Link auf fehlende Seite %s" % (url, h))
    sichtbar = re.sub(r"<script(?![^>]*ld\+json)[^>]*>.*?</script>|<style.*?</style>|<[^>]+>", " ", text, flags=re.S)
    if re.search(r"\b(gratis|kostenlos\w*|pilot\w*|gratuit\w*|free of charge|for free)\b", sichtbar, re.I):
        fehler.append("%s: Angebotswort" % url)
for url, (text, _) in seiten.items():
    if "data-sprachen=" in text or url in ("/", "/gemeinden/"):
        for l in ("fr", "it", "en"):
            if "/%s%s" % (l, url) not in sprachseiten:
                fehler.append("%s: Sprachfassung /%s%s fehlt" % (url, l, url))
        if 'hreflang="fr-CH"' not in text:
            fehler.append("%s: hreflang auf Sprachfassungen fehlt" % url)
print("Sprachfassungen geprüft: %d" % len(sprachseiten))
# Geschäftsadresse (Lionel 07.12.2026): Turnhallenstrasse 13, 4460 Gelterkinden; die alte Ortsangabe nirgends
for url, text in list((u, t) for u, (t, _) in seiten.items()) + list(sprachseiten.items()):
    if "Lausen" in text or "4415" in text:
        fehler.append("%s: alte Adresse (Lausen)" % url)
# Serverstandort (Lionel 07.12.2026): keine Standortangabe, bis die Region freigegeben ist
STANDORT = re.compile(r"Hosting in der Schweiz|in der Schweiz gehostet|Rechenzentrum (in )?Zürich|Zürich, Schweiz\)|hébergement en Suisse|"
                      r"hébergement à Zurich|hosting in Svizzera|hosting a Zurigo|hosted in Switzerland|hosting in Switzerland|"
                      r"hosting in Zurich|data centre in Zurich|centre de données|centro dati", re.I)
for url, text in list((u, t) for u, (t, _) in seiten.items()) + list(sprachseiten.items()):
    m = STANDORT.search(text)
    if m:
        fehler.append("%s: Standortangabe «%s»" % (url, m.group(0)))
# Bezeichnung (Lionel 07.12.2026): kein Rechtsformwort für Meyssens, sondern «Schweizer Unternehmen mit Sitz in Gelterkinden»
RECHTSFORM = re.compile(r"Meyssens ist ein Einzelunternehmen|Einzelfirma|Inhaber: Lionel|Entreprise individuelle|Ditta individuale|"
                        r"Sole proprietorship|<strong>Einzelunternehmen</strong>")
for url, text in list((u, t) for u, (t, _) in seiten.items()) + list(sprachseiten.items()):
    m = RECHTSFORM.search(text)
    if m:
        fehler.append("%s: Rechtsformwort «%s»" % (url, m.group(0)))
    # Supportzusage (E-59): Video/Telefon nach Vereinbarung (ab sofort, Lionel 09.12.2026), nie «kein Telefonsupport»
    m = re.search(r"keinen? Telefonsupport|pas de support téléphonique|nessun supporto telefonico|no phone support", text, re.I)
    if m:
        fehler.append("%s: widerspricht Supportzusage «%s»" % (url, m.group(0)))
# Telefonnummer nicht auf der Website (Entscheid Lionel 08.12.2026): keine Nummer, kein tel:-Link, bis Lionel eine Geschäftsnummer nennt
TELEFON = re.compile(r"\+41\s?78\s?864|\+41788643|078\s?864\s?3[67]|href=\"tel:", re.I)
for url, text in list((u, t) for u, (t, _) in seiten.items()) + list(sprachseiten.items()):
    m = TELEFON.search(text)
    if m:
        fehler.append("%s: Telefonnummer oder tel:-Link «%s»" % (url, m.group(0)))
# Zahlart (E-70, Lionel 08.12.2026): zum Start nur Rechnung mit QR-Zahlteil. Stripe nirgends; Karte und TWINT als Zahlart
# für Meyssens nicht auf Preis-, Bestell-, Hilfe-, Rechts-, Gemeinde- und Paketseiten (Inhalte zum Tagesabschluss im Detailhandel bleiben)
ZAHLART = re.compile(r"TWINT|Kreditkarte|Kartenzahlung|per Karte|mit Karte|Karte oder|Kartendaten|par carte|carte bancaire|con carta|"
                     r"carta di credito|by card|credit card", re.I)
_zahl_seiten = ("/preise/", "/konfigurator/", "/hilfe/", "/agb/", "/datenschutz/", "/avv/", "/gemeinden/",
                "/mahnwesen/", "/anfragen/", "/wartung-service/", "/unterlagen-einfordern/", "/offerten-nachfassen/")
for url, text in list((u, t) for u, (t, _) in seiten.items()) + list(sprachseiten.items()):
    if re.search(r"stripe", text, re.I):
        fehler.append("%s: erwähnt Stripe (E-70)" % url)
    if re.sub(r"^/(fr|it|en)/", "/", url).startswith(_zahl_seiten):
        m = ZAHLART.search(text)
        if m:
            fehler.append("%s: Zahlart «%s» (nur Rechnung, E-70)" % (url, m.group(0)))
# Ratgeber: Hauptangebot ist ein Paket aus dem Katalog oder ein Produkt, nie der Mail-Assistent (Lionel 08.12.2026);
# Paket «bald» ohne Preis und ohne Bestellweg
import katalog as KT_r
import pakete as PK_r
for a in (a for a in artikel if a["art"] == "ratgeber"):
    url = "/ratgeber/%s/" % a["slug"]
    teil = zwischen(seiten[url][0], '<section id="angebot"', "</section>")
    erste = re.search(r'<article class="angebot-karte[^"]*">.*?<h3><a href="([^"]+)"', teil, flags=re.S)
    if not erste or erste.group(1) == "/produkte/mail-assistent/":
        fehler.append("%s: Hauptangebot fehlt oder ist der Mail-Assistent" % url)
        continue
    if a.get("paket"):
        q = next(q for q in PK_r.KATALOG_PAKETE if q["katalog"] == a["paket"])
        karte = teil[:teil.find("</article>")]
        if erste.group(1) != q["pfad"]:
            fehler.append("%s: erste Angebotskarte ist nicht das Paket %s" % (url, q["pfad"]))
        elif KT_r.bald(a["paket"]):
            if "CHF" in karte or PK_r.KONFIGURATOR in karte or "Bald verfügbar" not in karte:
                fehler.append("%s: Paket «bald» mit Preis oder Bestellweg" % url)
        elif "Ab %s pro Monat. %s" % (KT_r.chf(KT_r.ab_monat(a["paket"])), html.escape(KT_r.MWST + " " + KT_r.MWST_KLAUSEL)) not in karte:
            fehler.append("%s: Paketkarte ohne Katalogpreis und MWST-Hinweis" % url)
if "Turnhallenstrasse 13" not in seiten["/"][0] or "4460 Gelterkinden" not in (ROOT / "llms.txt").read_text(encoding="utf-8"):
    fehler.append("Neue Adresse fehlt im Impressum oder in llms.txt")
# Weiterleitungen: noindex, Ziel vorhanden, nicht in der Sitemap
for url, text in weiterleitungen.items():
    ziel = re.search(r'content="0; url=([^"]+)"', text)
    if 'name="robots" content="noindex' not in text or not ziel or ziel.group(1) not in seiten:
        fehler.append("%s: Weiterleitung ohne noindex oder ohne gültiges Ziel" % url)
    if "https://meyssens.ch%s<" % url in (ROOT / "sitemap.xml").read_text(encoding="utf-8"):
        fehler.append("%s: Weiterleitung steht in der Sitemap" % url)
if "/garage/" not in weiterleitungen:
    fehler.append("/garage/: Weiterleitung auf /wartung-service/ fehlt")
# Nicht belegte Versprechen und alter Paketname (Garagen-Prüfung 06.12.2026)
for url, (text, _) in seiten.items():
    for wort in ("Kilometerstand", "Werkstattplan", "Service-Erinnerungen", "CHF 2&#x27;400"):
        if wort in text:
            fehler.append("%s: «%s» noch vorhanden" % (url, wort.replace("&#x27;", "'")))
# Kein Google Analytics, kein Cookie-Banner (06.12.2026: nur Umami, cookielos)
for url, (text, _) in seiten.items():
    for merkmal in ("googletagmanager", "gtag(", "dataLayer", "cookie-banner", "meyssens_cookie_consent"):
        if merkmal in text:
            fehler.append("%s: «%s» (Google Analytics oder Cookie-Banner) noch vorhanden" % (url, merkmal))
# E-91: kein Datenschutz-Overlay mehr, jede Seite verlinkt /datenschutz/ (Text von web, Fassung in recht_fassungen/)
for url, (text, _) in list(seiten.items()):
    if "datenschutz-modal" in text:
        fehler.append("%s: altes Datenschutz-Overlay noch vorhanden (E-91)" % url)
    if url != "/datenschutz/" and "<footer" in text and 'href="/datenschutz/"' not in text:
        fehler.append("%s: kein Link auf /datenschutz/ (E-91)" % url)
if "Umami" not in seiten["/datenschutz/"][0] or "Google Analytics" in seiten["/datenschutz/"][0]:
    fehler.append("/datenschutz/: Statistik (Umami) nicht beschrieben")
# E-91: archivierte Fassungen ändern sich nie (Prüfsummen in recht_fassungen/PRUEFSUMMEN.sha256)
import hashlib
_pruef = {}
for _z in (ROOT / "recht_fassungen" / "PRUEFSUMMEN.sha256").read_text(encoding="utf-8").splitlines():
    if _z.strip():
        _h, _n = _z.split(None, 1)
        _pruef[_n.strip()] = _h
for _f in sorted((ROOT / "recht_fassungen").glob("*.md")):
    if _f.name not in _pruef:
        fehler.append("recht_fassungen/%s: keine Prüfsumme" % _f.name)
    elif hashlib.sha256(_f.read_bytes()).hexdigest() != _pruef[_f.name]:
        fehler.append("recht_fassungen/%s: archivierte Fassung verändert (Prüfsumme)" % _f.name)
for _n in _pruef:
    if not (ROOT / "recht_fassungen" / _n).exists():
        fehler.append("recht_fassungen/%s: archivierte Fassung fehlt" % _n)
for _w in ("2026-12-09",):
    for _p in ("agb", "avv"):
        if (ROOT / _p / _w).exists():
            fehler.append("/%s/%s/: zurückgezogene Fassung noch vorhanden (E-91)" % (_p, _w))

# Kein «Pilot», «gratis», «kostenlos» (auch FR/IT/EN) im sichtbaren Text, Titel, Beschreibung, JSON-LD, alt-Texten,
# Übersetzungen und llms.txt (Regel Lionel 07.12.2026). Interne Namen (Klassen, Schlüssel, URLs) zählen nicht.
ANGEBOT_VERBOTEN = re.compile(r"\b(gratis|kostenlos\w*|pilot\w*|gratuit\w*|free of charge|for free)\b", re.I)


def angebot_text(t):
    teile = re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, flags=re.S | re.I)
    teile += re.findall(r'<meta (?:name|property)="(?:description|og:title|og:description|twitter:title|twitter:description)" content="([^"]*)"', t)
    teile += re.findall(r'\s(?:alt|aria-label|placeholder|title)="([^"]*)"', t)
    t = re.sub(r"<script\b.*?</script>|<style\b.*?</style>|<!--.*?-->", " ", t, flags=re.S | re.I)
    teile.append(re.sub(r"<[^>]+>", " ", t))
    return html.unescape(" ".join(teile))


def angebot_pruefen(wo, text):
    for m in ANGEBOT_VERBOTEN.finditer(text):
        fehler.append("%s: «%s» (%s)" % (wo, m.group(0), re.sub(r"\s+", " ", text[max(0, m.start() - 50):m.end() + 50]).strip()))


angebot_seiten = [d for d in sorted(ROOT.rglob("index.html")) + [ROOT / "404.html"]
                  if ".git" not in d.parts and not d.relative_to(ROOT).as_posix().startswith("vorschau-")]
for datei in angebot_seiten:
    angebot_pruefen("/" + datei.relative_to(ROOT).as_posix(), angebot_text(datei.read_text(encoding="utf-8")))
for datei in sorted((ROOT / "assets").glob("*-sprachen.js")):
    js = re.sub(r"/\*.*?\*/|^\s*//.*$", " ", datei.read_text(encoding="utf-8"), flags=re.S | re.M)
    for m in re.finditer(r'"((?:\\.|[^"\\])*)"|\'((?:\\.|[^\'\\])*)\'|`((?:\\.|[^`\\])*)`', js):
        if js[m.end():m.end() + 20].lstrip().startswith(":"):
            continue  # Schlüssel, nicht sichtbar
        wert = m.group(1) or m.group(2) or m.group(3) or ""
        angebot_pruefen("assets/" + datei.name, html.unescape(re.sub(r"<[^>]+>", " ", wert.replace('\\"', '"'))))
angebot_pruefen("llms.txt", (ROOT / "llms.txt").read_text(encoding="utf-8"))

# E-84 (Rechtsprüfung 08.12.2026): keine unbelegten Aussagen, Anbieterangabe, feste Fassungsadressen
E84_VERBOTEN = [(r"Fristenwache[^.<]{0,80}(kommt bald|bald dazu|kommt bald dazu)", "Fristenwache «kommt bald»"),
                (r"in Deutschland offen|Schweiz und (in )?Deutschland", "Angebot für Deutschland"),
                (r"Die KI erkennt, worum es geht", "KI-Aussage /automatisierung/ ohne «geplant»"),
                (r"Auf Wunsch fasst eine KI", "KI-Aussage /gemeinden/ ohne «geplant»"),
                (r"anwaltlich geprüft", "«anwaltlich geprüft»"),
                (r"Eingetragen im Kanton", "Handelsregister-Eintrag (nicht eingetragen)"),
                (r"zweiten Standort|höchstens 12 Monate", "alter Rechtsentwurf")]
for _url, (_text, _d) in seiten.items():
    for _muster, _was in E84_VERBOTEN:
        if re.search(_muster, _text):
            fehler.append("%s: %s (E-84)" % (_url, _was))
    if 'id="impressum-modal"' in _text and "Lionel Nickelsen, Geschäftsbezeichnung «Meyssens»" not in _text:
        fehler.append("%s: Impressum ohne Anbieterangabe «Lionel Nickelsen, Geschäftsbezeichnung «Meyssens»» (E-84)" % _url)
for _name, _pfad in (("AGB", "agb"), ("AVV", "avv")):
    for _ablage in sorted((ROOT / "recht_fassungen").glob(_name + "_*.md")):
        _f = _ablage.stem.split("_", 1)[1]
        if not (ROOT / _pfad / _f / "index.html").exists():
            fehler.append("/%s/%s/ fehlt (feste Adresse der Fassung, E-84)" % (_pfad, _f))
if "/automatisierung/buchhaltung/" in seiten and '"@type": "Service"' in seiten["/automatisierung/buchhaltung/"][0]:
    fehler.append("/automatisierung/buchhaltung/: als Leistung (Service) ausgezeichnet (E-84)")

# E-81 (Entscheid Lionel 08.12.2026): einzige Kontaktadresse ist info@meyssens.ch, überall (Seiten, Skripte, JSON-LD, llms.txt)
for datei in sorted(ROOT.rglob("*")):
    if datei.is_file() and datei.suffix in (".html", ".js", ".json", ".txt", ".xml", ".md") and ".git" not in datei.parts:
        for adr in sorted(set(re.findall(r"[A-Za-z0-9._%+-]+@meyssens\.ch", datei.read_text(encoding="utf-8", errors="ignore")))):
            if adr != "info@meyssens.ch":
                fehler.append("%s: Adresse %s statt info@meyssens.ch (E-81)" % (datei.relative_to(ROOT).as_posix(), adr))

# Messkonzept (Lionel 09.12.2026, MESSKONZEPT.md): nur dokumentierte Ereignisse und Eigenschaften, keine Personendaten
MESS_EREIGNISSE = {"konfigurator-1-branche", "konfigurator-1-gemeinde", "konfigurator-2-paket", "konfigurator-3-zusatz",
                   "konfigurator-4-zusammenfassung", "konfigurator-5-bestellen", "anfrage-abgeschickt", "branche-einrichten",
                   "branche-preise", "branche-anfrage", "branche-rechner", "scrolltiefe", "ratgeber-gelesen", "herkunft",
                   "sprache-wechseln", "ausgehend", "mailto-link", "gespraech-vereinbaren", "demo-ansehen",
                   "beispiele-ansehen", "paket-klick", "branche-klick", "abacus-anfrage", "abacus-seite-klick",
                   "pilotformular-abgeschickt", "konfigurator-ansicht", "konfigurator-weiter", "konfigurator-zurueck",
                   "konfigurator-abbruch", "vormerken", "preise-klick", "kontakt-klick", "telefon-link"}  # Ergänzung 15.12.2026
MESS_EIGENSCHAFTEN = {"branche", "ort", "sprache", "paket", "bereich"}
_konzept = (ROOT / "MESSKONZEPT.md").read_text(encoding="utf-8")
for _e in sorted(MESS_EREIGNISSE):
    if "`%s`" % _e not in _konzept:
        fehler.append("MESSKONZEPT.md: Ereignis %s nicht beschrieben" % _e)
_js = (ROOT / "assets" / "statistik.js").read_text(encoding="utf-8")
for _e in set(re.findall(r'melde\("([a-z0-9-]+)"', _js)) - MESS_EREIGNISSE:
    fehler.append("assets/statistik.js: Ereignis %s nicht im Messkonzept" % _e)
if re.search(r"g-name|g-einwohner|\.value\s*\)?\s*[,}].*melde|email|mail\.value", _js.split("Messkonzept 09.12.2026")[-1].replace("melde(\"konfigurator-1-branche\", { branche: wert(el.value)", "")):
    fehler.append("assets/statistik.js: Formularwerte im Messkonzept-Teil (nur Auswahlwerte erlaubt)")
for _url, _text in list(seiten.items()) + list(sprachseiten.items()):
    _html = _text[0] if isinstance(_text, tuple) else _text
    for _e in set(re.findall(r'data-umami-event="([^"]*)"', _html)) - MESS_EREIGNISSE:
        fehler.append("%s: Ereignis %s nicht im Messkonzept" % (_url, _e))
    for _k in set(re.findall(r'data-umami-event-([a-z]+)=', _html)) - MESS_EIGENSCHAFTEN:
        fehler.append("%s: Eigenschaft %s nicht erlaubt" % (_url, _k))
    _b = re.match(r"^/(?:(?:fr|it|en)/)?branchen/([a-z0-9-]+)/$", _url)
    if _b and "/konfigurator/?branche=" in _html:
        if 'data-umami-event="branche-einrichten" data-umami-event-branche="%s"' % _b.group(1) not in _html:
            fehler.append("%s: Einrichten-Knopf ohne Ereignis branche-einrichten" % _url)
    if 'class="lang-btn' in _html and 'data-umami-event="sprache-wechseln"' not in _html:
        fehler.append("%s: Sprachwahl ohne Ereignis sprache-wechseln" % _url)

# E-91 (Rechtsprüfung Runde 2, 09.12.2026): diese Aussagen dürfen auf keiner Seite und in keiner Sprachdatei mehr stehen
E91_VERBOTEN = [
    (r"Firma ist im Handelsregister eingetragen", "Handelsregister (Punkt 1)"),
    (r"Schweizer Hosting|nie an Dritte|entspricht dem Schweizer Datenschutzgesetz|Strategie Digitale CH 2026", "Gemeinden-Datenschutz (Punkt 3)"),
    (r"DSGVO-Anforderungen|exigences du RGPD|requisiti del RGPD|GDPR requirements|AVV auf Wunsch|Auftragsverarbeitungsvertrag auf Wunsch", "DSGVO/AVV auf Wunsch (Punkt 3)"),
    (r"Künstliche Intelligenz liest|KI liest Belege|Fristen werden überwacht|Fristen melden sich", "KI/Fristen als Leistung (Punkte 4, 5)"),
    (r"Fristwächter|Frist von 3 Monaten überwachen|Download-Fristen überwach|Fristenkalender für 3 Monate|Frist je Gesellschaft berechn", "Fristenüberwachung (Punkt 5)"),
    (r"Entwürfe ja, automatischer Versand nein", "Versandregel (Punkt 6)"),
    (r"In 5 Minuten|in 5 minutes|en 5 minutes|in 5 minuti|schulen (wir )?Ihr Team|train your team|formons votre équipe|formiamo il vostro team", "Einrichtung/Schulung (Punkt 7)"),
    (r"Ende (des|der) bezahlten|année payée|anno pagato|paid year", "Kündigung (Punkt 8)"),
    (r"Chat-Gespräch|per Mail oder Chat|innert drei Werktagen|trois jours ouvrables|tre giorni lavorativi|three working days|bis 1 Postfächer", "Antwortfrist/Chat (Punkt 10)"),
]
_e91 = [(u, t if isinstance(t, str) else t[0]) for u, t in list(seiten.items()) + list(sprachseiten.items())]
_e91 += [("assets/" + f.name, f.read_text(encoding="utf-8")) for f in sorted((ROOT / "assets").glob("*-sprachen.js"))]
_e91 += [("assets/anfrage.js", (ROOT / "assets" / "anfrage.js").read_text(encoding="utf-8")), ("llms.txt", (ROOT / "llms.txt").read_text(encoding="utf-8"))]
for _u, _t in _e91:
    if _u.startswith(("/ratgeber/", "/artikel/")):
        continue  # Ratgeber zitieren Gesetz und Gerichte (z. B. «zwei bis drei Werktage»), keine Leistungsaussagen
    # E-156 (Lionel 13.12.2026): Modul «Fristwächter» ist entschieden und steht als «Bald verfügbar» nur im Abschnitt «bald»
    # der Branchenseiten; dort ist der Name erlaubt, überall sonst gilt E-91 Punkt 5 weiter. Seit 31.12.2026 (Lionel, Punkt 6)
    # ist «Bald verfügbar» kein Abschnitt mit Karten mehr, sondern eine Zeile <p class="bn-bald" id="bald"> in «Ihre Angebote»
    _ohne_bald = re.sub(r'<section id="bald".*?</section>|<p class="bn-bald" id="bald">.*?</p>', " ", _t, flags=re.S)
    for _m, _was in E91_VERBOTEN:
        _h = re.search(_m, _ohne_bald if _m.startswith("Fristwächter") else _t)
        if _h:
            fehler.append("%s: «%s» (E-91, %s)" % (_u, _h.group(0), _was))

# Gesundheitsberufe entfernt (Lionel 30.12.2026, gesundheit_entfernt.py): alle 37 Adressen sind nur noch Weiterleitungen aufs
# richtige Ziel in derselben Sprache (meta refresh 0, canonical, noindex, ohne sonstigen Inhalt), fehlen in Sitemap und llms.txt,
# und kein interner Link zeigt darauf (ausser die Startseiten /, /fr/, /it/, /en/: gehören web, Änderung dort folgt)
_karte = (ROOT / "sitemap.xml").read_text(encoding="utf-8") + (ROOT / "llms.txt").read_text(encoding="utf-8")
if len(GE.ENTFERNT) != 37:
    fehler.append("gesundheit_entfernt.py: %d statt 37 Adressen" % len(GE.ENTFERNT))
for _u, _z in sorted(GE.ENTFERNT.items()):
    _t = gesundheit_wl.get(_u)
    _l = GE.sprache(_u)
    if _t is None:
        fehler.append("%s: Weiterleitung fehlt (Gesundheitsberufe entfernt)" % _u)
        continue
    if _t != GE.weiterleitung(_u):
        fehler.append("%s: Weiterleitung nicht wie gesundheit_entfernt.weiterleitung (sonstiger Inhalt?)" % _u)
    if ('<meta http-equiv="refresh" content="0; url=%s">' % _z not in _t or '<meta name="robots" content="noindex, follow">' not in _t
            or '<link rel="canonical" href="https://meyssens.ch%s">' % _z.split("#")[0] not in _t):
        fehler.append("%s: Weiterleitung nicht auf %s (refresh 0, canonical, noindex)" % (_u, _z))
    if GE.sprache(_z) != _l or '<html lang="%s">' % GE.LANG[_l] not in _t:
        fehler.append("%s: Ziel %s nicht in derselben Sprache" % (_u, _z))
    _zp, _, _za = _z.partition("#")
    _zt = seiten.get(_zp, (None,))[0] if _l == "de" else sprachseiten.get(_zp)
    if not _zt or (_za and 'id="%s"' % _za not in _zt):
        fehler.append("%s: Ziel %s gibt es nicht" % (_u, _z))
    if _u.startswith("/branchen/") and _z != "/branchen/" or _u.startswith("/produkte/") and _z != "/automatisierung/" \
            or _u.startswith("/ratgeber/") and _z != "/ratgeber/" or _l != "de" and _z != "/%s/#branchen" % _l:
        fehler.append("%s: falsches Ziel %s" % (_u, _z))
    if "https://meyssens.ch%s<" % _u in _karte or "https://meyssens.ch%s)" % _u in _karte:
        fehler.append("%s: entfernt, steht aber in sitemap.xml oder llms.txt" % _u)
for _url, _text in sorted(list((u, t) for u, (t, _) in seiten.items()) + list(sprachseiten.items()) + [("/404.html", (ROOT / "404.html").read_text(encoding="utf-8"))]):
    if _url in ("/", "/fr/", "/it/", "/en/"):
        continue
    for _h in sorted(set(re.findall(r'(?:href|action|src)="(?:https://meyssens\.ch)?(/[^"#?]*)', _text))):
        if GE.entfernt(_h):
            fehler.append("%s: interner Link auf entfernte Gesundheitsseite %s" % (_url, _h))
for _datei in ["llms.txt"] + ["assets/%s" % d.name for d in sorted((ROOT / "assets").glob("*.js")) if d.name != "start-sprachen.js"]:
    _t = (ROOT / _datei).read_text(encoding="utf-8")
    for _u in GE.ENTFERNT:
        if re.search(r"(?<![a-z0-9/-])%s" % re.escape(_u), _t):
            fehler.append("%s: Verweis auf entfernte Gesundheitsseite %s" % (_datei, _u))
for _s in GE.BRANCHEN:
    if (ROOT / "assets" / ("branche-%s-sprachen.js" % _s)).exists():
        fehler.append("assets/branche-%s-sprachen.js: Sprachdatei einer entfernten Branche liegt noch auf der Website" % _s)
print("Gesundheitsberufe entfernt: %d Weiterleitungen geprüft" % len(gesundheit_wl))

print("\n%d Seiten, %d interne Links geprüft" % (len(seiten), geprueft))
if fehler:
    print("\nFEHLER:\n" + "\n".join(fehler))
    sys.exit(1)
print("Alles in Ordnung.")

# zus 30.12.2026: Seiten im Pferd-Stil (Klassen pf-*) müssen assets/seiten-pferd.css laden (gemeinsamer Kopf kommt von der Startseite)
_ohne_pf = []
for _d in sorted(ROOT.rglob("index.html")):
    _r = _d.relative_to(ROOT).as_posix()
    if _r.startswith(("archiv/", ".git/", "vorschau-")) or _r in ("index.html", "fr/index.html", "it/index.html", "en/index.html"):
        continue
    _t = _d.read_text(encoding="utf-8")
    if 'http-equiv="refresh"' in _t:
        continue
    if re.search(r'class="[^"]*\bpf-', _t) and "/assets/seiten-pferd.css" not in _t:
        _ohne_pf.append("/" + _r[:-len("index.html")])
if _ohne_pf:
    print("FEHLER: %d Seiten mit pf-Klassen ohne seiten-pferd.css, z. B. %s" % (len(_ohne_pf), ", ".join(_ohne_pf[:5])))
    raise SystemExit(1)
