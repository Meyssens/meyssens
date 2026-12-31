#!/usr/bin/env python3
"""Erzeugt die Produktseiten, die Übersicht für Unternehmen und die sitemap.xml.

Aufruf im Projektordner: python3 build.py   (bei Last unter 6, sonst mit «nice -n 10»)
Nur Python-Standardbibliothek (die Sprachseiten /fr/ /it/ /en/ lesen die Übersetzungen mit Playwright, sprachseiten.py).

Ein Befehl erzeugt alle Branchenseiten neu, samt JSON-LD (Service mit Offer zum Katalogpreis, FAQPage), sitemap.xml,
llms.txt, hreflang und Sprachseiten, Kurzantworten («Kurz gesagt») und /konfigurator/ mit der Vorwahl je Branche.
Danach prüfen:  python3 test_seiten.py && python3 pruefe_branchen.py
                (vor dem Build einzelne Dateien: python3 pruefe_branche_neu.py <slug>)
Monatlich:      python3 kontrolllauf.py  (Bericht in ~/ms/unternehmen/reports/kontrolllauf_JJJJMMTT.md)

Neue Branche = eine neue Datei branchen_neu/<slug>.json, kein Code (Auftrag Lionel 07.12.2026). Aktiv ist jede Datei
ohne «_» am Anfang, ausser "aktiv": false. Felder für den Verkaufsweg:
  "paket":    Katalog-ID des vorgewählten Pakets (assets/katalog.json) oder null (Preis nach Aufwand)
  "argument": {"de": "..."} geschärftes Argument im Preistext (optional)
  "rechner":  {"stunden_monat": n, "stundensatz": CHF, "taetigkeit": {de, fr, it, en}} oder null (Rechner und
              Konfigurator-Knopf aus)
  "icon":     SVG-Pfade 24×24 für /branchen/ (optional, sonst allgemeines Symbol)
Ohne Eintrag in branchen.json/artikel.json braucht die Datei zusätzlich die deutschen Texte (name.de, nutzen.de,
kurzantwort.de, faq[].frage.de/antwort.de, meta.de.title/desc, aktualisiert; optional kurz, beschreibung, schweiz,
quellen), siehe branche_neu.eintrag_aus_json. branchen.json, artikel.json, ablaeufe.json und branchen_ablaeufe.json
werden genutzt, wenn eine Branche dort steht, sind aber für neue Branchen nicht nötig.

Quellen:
  produkte.json            Produktdaten
  branchen.json            Branchendaten
  artikel.json             Langtext-Seiten (Branchen und Ratgeber), Text in artikel/<slug>.html
  vorlage_artikel.html     Vorlage für branchen/<slug>/ und ratgeber/<slug>/ aus artikel.json
  vorlage_branche.html     Vorlage für branchen/<slug>/index.html
  vorlage_produkt.html     Vorlage für produkte/<slug>/index.html
  vorlage_baustein.html    Vorlage für Automatisierungs-Pakete (Einträge in produkte.json mit Feld "branche");
                           der Abschnitt "Was sich automatisieren lässt" der Branchenseite kommt aus artikel.json
                           (Feld "automatisierung")
  vorlage_unternehmen.html Vorlage für unternehmen/index.html
  index.html               Kopfbereich, Header, Footer, Cookie-Banner, Impressum, Datenschutz, Skripte
                           (Abschnitte zwischen <!-- name:start --> und <!-- name:ende -->).
                           Die Bereiche <!-- auto:name:start --> bis <!-- auto:name:ende --> der Startseite
                           (Produktansicht, Demos, In Planung, Zahlen) schreibt build.py selbst neu.
  ansichten.html           Demos (Stufe «Demo verfügbar») und Beispielansichten (In Planung) im Gerätefenster
  gemeinden/index.html     Formular-Ziel, Einwilligung und Formular-Skript des bestehenden Kontaktformulars.
                           build.py schreibt dort die Bereiche auto:buehne und auto:ablauf-1 bis -3 neu
                           (Beispielansichten aus ansichten.html), alles andere bleibt von Hand gepflegt.
"""
import datetime
import hashlib
import html
import collections
import json
import re
from pathlib import Path

from werkzeuge import WERKZEUGE, WERKZEUGE_UEBERSICHT
import pakete as PK
import branche_neu as BN
import gesundheit_entfernt as GE
import katalog as KT
import saas_seiten
import seite_info as SI

ROOT = Path(__file__).resolve().parent
DOMAIN = "https://meyssens.ch"
FELDER = ("slug", "name", "kurzbeschreibung", "problem", "loesung", "fuer_wen", "status")
# Status-Stufen: Badge, Hinweistext und Formularknopf
STUFEN = {
    # Geschäftsregel ab 05.12.2026: kein Gratis-Pilot, keine Pilotpartner; jede Stufe nennt den Preis nach Aufwand
    "Demo verfügbar": {
        "badge": "Demo verfügbar",
        "text": "Eine erste Version läuft als Demo mit erfundenen Daten. Für Ihren Betrieb richten wir sie ein: "
                "Preis nach Aufwand, Richtwert auf Anfrage.",
        "knopf": "Richtwert anfragen",
    },
    "Individuell auf Anfrage": {
        "badge": "Individuell auf Anfrage",
        "text": "Diesen Ablauf richten wir individuell für Ihren Betrieb ein: Preis nach Aufwand, Richtwert auf Anfrage. Ihre Anfrage ist unverbindlich.",
        "knopf": "Unverbindlich anfragen",
    },
}
# Preisangabe auf jeder Produkt- und Paketseite (Geschäftsregel 05.12.2026: kein Gratis-Pilot). Produkte, die ein Paket
# des Katalogs sind, zeigen den Katalogpreis und die Kennzeichnung; der Newsletter ist Teil der Pakete Anfragen und
# Wartung und Service (SaaS-Branch 07.12.2026). Alle übrigen: Preis nach Aufwand (nicht im Katalog).
PREIS_ANGEBOT = "Preis nach Aufwand, Richtwert auf Anfrage per Mail."
ANGEBOT_GEPRUEFT = "2026-12-07"
PRODUKT_KATALOG = {"mail-assistent": "mailassistent", "website-chatbot": "chatbot"}
# E-243 offen: Newsletter läuft im Kern noch nicht (Block 3); test_seiten.py verlangt diesen Satz (Entscheid zus)
PRODUKT_TEIL_VON = {"newsletter": "Der Newsletter wird kein eigenes Paket: Er kommt als Teil der Pakete Anfragen und Wartung und Service."}  # E-243: fehlt noch (Block 3)
# Satz unter der Beispielansicht (Korrektur mail 30.12.2026, A16)
PRODUKT_STAND = {"newsletter": "Kommt als Teil der Pakete Anfragen und Wartung und Service.",
                 "mail-assistent": "Bald als Paket im Monatsabo."}
# Angebotskarte und Stand-Zeile auf Ratgeberseiten (Korrektur mail 30.12.2026, B5–B7): Badge, Knopftext, Knopfziel
# (None = Anfrage auf der Produktseite), Stand im Ehrlichkeitsvermerk. Mail-Assistent und Chatbot: Katalogpreis «bald».
KARTE_STAND = {
    "newsletter": ("In Vorbereitung", "Unverbindlich anfragen", None, "in Vorbereitung"),
    "mail-assistent": ("Bald verfügbar", "Preise ansehen", "/preise/", "bald verfügbar"),
    "website-chatbot": ("Demo verfügbar · bald verfügbar", "Preise ansehen", "/preise/", "mit Demo (Paket bald verfügbar)"),
}


def produkt_preis_text(p):
    bid = PRODUKT_KATALOG.get(p["slug"])
    if bid:
        return "%sPaket im Monatsabo: %s, monatlich kündbar. %s" % (
            "Bald verfügbar. " if KT.bald(bid) else "", PK.preis_satz(bid), KT.einrichtung_satz())
    return PRODUKT_TEIL_VON.get(p["slug"], PREIS_ANGEBOT)


def produkt_stufe(p):
    # Badge, Hinweistext und Knopf; Katalog-Produkte und Newsletter mit eigenem Text statt «Preis nach Aufwand»
    stufe = dict(STUFEN[p["status"]])
    bid = PRODUKT_KATALOG.get(p["slug"])
    if bid:
        # E-77: Mail-Assistent und Chatbot «bald» bis Vertex steht: keine Startbereitschaft zeigen, nicht bestellbar
        stufe.update(badge="Bald verfügbar" if KT.bald(bid) else "Paket im Monatsabo",
                     text=("Bald verfügbar, noch nicht bestellbar. Schreiben Sie uns, wenn Sie das Paket vormerken möchten." if KT.bald(bid)
                           else KT.start(bid)["text"]), knopf="Anfrage senden")
    elif p["slug"] in PRODUKT_TEIL_VON:
        stufe.update(badge="Kommt in die Pakete Anfragen und Wartung und Service", text=PRODUKT_TEIL_VON[p["slug"]], knopf="Anfrage senden")
    return stufe


def preis_angebot(p):
    # Jedes Angebot zeigt sichtbar, wo die Demo oder das Beispiel steht (Auftrag Lionel, 05.12.2026)
    hinweis = ("Demo mit erfundenen Daten oben ausprobieren" if p["status"] == "Demo verfügbar"
               else "Beispielansicht mit erfundenen Daten oben ansehen")
    if p["slug"] in PRODUKT_KATALOG:
        hinweis += '</a> · <a href="/preise/">Alle Preise ansehen'
    elif p["slug"] in PRODUKT_TEIL_VON:
        hinweis += '</a> · <a href="/anfragen/">Paket Anfragen</a> · <a href="/wartung-service/">Paket Wartung und Service'
    return ('<div class="note r pilot-angebot"><p>%s</p><p><a href="#ansicht">%s</a></p><p class="geprueft">Angebot zuletzt geprüft am %s.</p></div>'
            % (html.escape(produkt_preis_text(p)), hinweis, datetime.date.fromisoformat(ANGEBOT_GEPRUEFT).strftime("%d.%m.%Y")))
# GEO (Auftrag Lionel, 05.12.2026): oben eine direkte Antwort in zwei bis drei Sätzen, Preis als Text und sichtbares
# Datum «zuletzt aktualisiert» auf jeder Branchen-, Ratgeber- und Paketseite; dazu 4 bis 6 FAQ (geo_pruefung)
GEO_STAND = "2026-12-05"
GEO_FAQ = (4, 6)


def chf_zahl(text):
    return int(re.sub(r"\D", "", text))


# Entscheid Lionel 30.12.2026 (Korrektur B14): Wartung nicht für Gastro, Praxen und Pflege im Preis-Kasten nennen
OHNE_WARTUNG_RATGEBER = ['allergene-restaurant', 'gaestemeldung-hotel', 'reservation-no-show', 'arztrechnung-mahnen', 'kostenvoranschlag-zahnarzt', 'laborauftrag-zahnarzt', 'patientenformular-datenschutz', 'praxistelefon-entlasten', 'recall-zahnarztpraxis', 'terminerinnerung-sms-datenschutz', 'pflegeheim-eintritt', 'datenschutz-pflege', 'arbeitszeiterfassung-pflege', 'spitex-abrechnung-2026']


def geo_preis(art, p=None):
    # Preise als Text, nur aus dem Katalog (katalog.py); die Auftragserfassung ist nicht im Katalog (pakete.py)
    if art == "paket":
        if not p.get("katalog"):
            return PK.NICHT_IM_KATALOG
        satz = PK.preis_satz(p["katalog"])
        return ("%s, monatlich kündbar. %s %s %s"
                % ("Bald verfügbar, " + satz if KT.bald(p["katalog"]) else satz[0].upper() + satz[1:], KT.einrichtung_satz(), KT.jahres_text(), KT.MWST + " " + KT.MWST_KLAUSEL))
    if art == "auftragserfassung":
        # Entscheid Lionel 30.12.2026 (Korrektur A15): nicht im Katalog, deshalb kein Betrag
        return "Preis auf Anfrage, nach Aufwand; monatlich kündbar."
    if art == "verein":
        return "Preis nach Aufwand, Richtwert auf Anfrage."
    if art == "branche":
        q, monat = branchen_preis(p)
        return ("Passendes Paket «%s»%s. %sb %s pro Monat, monatlich kündbar."
                % (q["name"], BRANCHEN_ARGUMENT.get(p, ""), "Bald verfügbar, a" if KT.bald(q["katalog"]) else "A", monat))
    # E-243: Kommendes nie im Fliesstext (früher «; bald: Mail-Assistent, Chatbot»)
    return (("Pakete im Monatsabo ab %s pro Monat (%s), monatlich kündbar. " + KT.einrichtung_satz() + "%s")
            % (KT.chf(KT.kleinster_monat()), ", ".join(b["name"] for b in KT.bausteine() if not KT.bald(b["id"])
                                                      and not (art == "ohne_wartung" and b["id"] == "wartung")),  # web 30.12. (B12)
               (" " + KT.buendel_text()) if KT.buendel_text() else ""))


PAKET_NACH_SLUG = {q["slug"]: q for q in PK.PAKETE}
PAKET_NACH_SLUG_PFADE = {q["pfad"] for q in PK.PAKETE}
# Je Branche das vorgewählte Paket und das geschärfte Argument stehen in der Branchendatei branchen_neu/<slug>.json
# (Felder «paket»: Katalog-ID oder null, «argument»: {"de": ...}); Zuordnung Lionel 06./07.12.2026. Hier nur abgeleitet,
# damit eine neue Branche keine Codeänderung braucht. Vereine (alter Aufbau, keine Datei) und Schulen: kein Paket.
BRANCHEN_NEU = BN.lade(ROOT)
# Branchenpakete im Status «bald» erscheinen nur auf ihrer Branchenseite, nicht in /preise/, llms.txt, Preissätzen, Startseite oder
# Konfigurator, bis sie bestellbar sind (Entscheid Lionel 13.12.2026). katalog.json bleibt byte-gleich mit web; hier nur ausgeblendet.
KT.VERBORGEN = {b["id"]: b for b in KT.KAT["bausteine"]
                if b.get("sichtbar") == "nur_branchenseite"  # Feld von web (E-156)
                or (b["status"] != "verfuegbar" and any(n.get("tief", {}).get("paket") == b["id"] for n in BRANCHEN_NEU["branchen"].values()))
                # Büro-Pakete (Feld paket_enthaelt) erst zeigen, wenn bestellbar; nie einzeln angebotene Bausteine nie (wie konfigurator.js, E-201)
                or (b.get("paket_enthaelt") and b["status"] != "verfuegbar") or b.get("nur_im_paket")}
KT.KAT["bausteine"] = [b for b in KT.KAT["bausteine"] if b["id"] not in KT.VERBORGEN]
PAKET_NACH_KATALOG = {q["katalog"]: q for q in PK.PAKETE if q.get("katalog")}
BRANCHEN_PAKET, BRANCHEN_ARGUMENT = {}, {}
for _slug, _n in BRANCHEN_NEU["branchen"].items():
    if _n.get("paket"):
        if _n["paket"] not in PAKET_NACH_KATALOG:
            raise SystemExit("branchen_neu/%s.json: Paket «%s» ist kein Paket im Katalog mit Paketseite" % (_slug, _n["paket"]))
        KT.baustein(_n["paket"])  # Abbruch, wenn die ID im Katalog fehlt
        BRANCHEN_PAKET[_slug] = PAKET_NACH_KATALOG[_n["paket"]]["slug"]
    if _n.get("argument", {}).get("de"):
        BRANCHEN_ARGUMENT[_slug] = ", " + _n["argument"]["de"]


def paket05():
    # Endtext 05b (Agent C2, 30.12.2026): Büro-Paket und Basis für die Branchenseiten, Preis und Inhalt nur aus dem Katalog
    r = {}
    for bid, name, pfad in (("paket_buero", "Büro-Paket", "/unternehmen/"), ("paket_basis", "Basis", "/preise/")):
        b = KT.baustein(bid)
        if not b.get("paket_enthaelt") or KT.bald(bid) or len(b["staffeln"]) != 1:
            raise SystemExit("Endtext 05b: %s nicht bestellbar oder nicht mit einem festen Preis im Katalog" % bid)
        enthalten = [e["id"] for e in b["paket_enthaelt"]]
        texte = {s: BP_TEXT["paket_basis"][s] + "." + (" " + BP_TEXT["paket_buero"][s] + "." if bid == "paket_buero" else "") for s in ("de", "fr", "it", "en")}
        r[bid] = {"id": bid, "name": name, "pfad": pfad, "monat": KT.chf(b["staffeln"][0]["preis_monat_rappen"]), "bausteine": texte,
                  "rappen": b["staffeln"][0]["preis_monat_rappen"],
                  "enthalten_pfade": [q["pfad"] for q in PK.PAKETE if q.get("katalog") in enthalten]}
    return r


def branchen_paket_ld(slug, name, burl):
    # Empfohlenes Paket der Branche als Service mit Angebot (SEO-Prüfung 06.12.2026, Befund 9)
    e5 = BN.e05b(slug)
    if e5 and e5.get("paket") and not BRANCHEN_NEU["branchen"][slug].get("tief"):
        # Endtext 05b: Büro-Paket bzw. Basis wie im sichtbaren Kopf (fester Monatspreis aus dem Katalog)
        p = paket05()[e5["paket"]]
        return [{"@type": "Service", "@id": DOMAIN + burl + "#paket", "name": "%s für %s" % (p["name"], name),
                 "description": p["bausteine"]["de"], "url": DOMAIN + p["pfad"], "provider": {"@id": DOMAIN + "/#org"}, "areaServed": SCHWEIZ,
                 "offers": {"@type": "Offer", "url": DOMAIN + p["pfad"], "priceCurrency": "CHF", "price": p["rappen"] // 100,
                            "availability": "https://schema.org/InStock", "priceSpecification": [monat_spez(p["name"], p["rappen"])],
                            "description": "Monatsabo, monatlich kündbar."}}]
    if slug not in BRANCHEN_PAKET:
        return []
    q = PAKET_NACH_SLUG[BRANCHEN_PAKET[slug]]
    return [{"@type": "Service", "@id": DOMAIN + burl + "#paket", "name": "Paket %s für %s" % (q["name"], name),
             "description": q["kurz"], "url": DOMAIN + q["pfad"], "provider": {"@id": DOMAIN + "/#org"}, "areaServed": SCHWEIZ,
             "isRelatedTo": {"@id": DOMAIN + q["pfad"] + "#dienst"}, "offers": angebot_ld(q)}]


def module_mit_katalog():
    # Module der Branchenseiten: Staffeln und Status aus dem Katalog (auch ausgeblendete, E-156), sonst aus branchen_neu/_module.json («bald»)
    kat = {b["id"]: b for b in KT.KAT["bausteine"]}
    kat.update(KT.VERBORGEN)
    r = {}
    for k, m in BN.module(ROOT).items():
        if m.get("katalog"):
            if k not in kat:
                raise SystemExit("branchen_neu/_module.json: Modul %s soll aus dem Katalog kommen, fehlt dort" % k)
            r[k] = dict(m, staffeln=kat[k]["staffeln"], bald=kat[k]["status"] != "verfuegbar")
        else:
            r[k] = dict(m, bald=True)
    return r


def tief_paket(slug):
    # Branchenpaket des Tiefenausbaus (Katalog; vor der Aufnahme durch web nur lokal aus branchen_neu/_pakete_entwurf.json)
    return BN.tief_paket(BRANCHEN_NEU["branchen"][slug], KT, ROOT)


def branchen_monat(slug):
    # «ab»-Monatspreis, den die Branchenseite nennt: Branchenpaket des Tiefenausbaus, sonst das zugeordnete Katalogpaket
    n = BRANCHEN_NEU["branchen"].get(slug, {})
    if n.get("tief"):
        return BN.chf_rappen(tief_paket(slug)["stufen"][0]["preis_monat_rappen"])
    return branchen_preis(slug)[1]


def branchen_preis(slug):
    # Paket der Branche und kleinster Monatspreis aus dem Katalog («CHF 49»)
    q = PAKET_NACH_SLUG[BRANCHEN_PAKET[slug]]
    return q, KT.chf(KT.ab_monat(q["katalog"]))


def branchen_preis_pruefung(slug, faq):
    # Preisfrage der Branche nennt genau das zugeordnete Paket, aber keinen Betrag: der Preis steht nur noch im Abschnitt
    # «Ihre Angebote» und beim Knopf zum Konfigurator (Auftrag Lionel 12.12.2026)
    q, monat = branchen_preis(slug)
    antworten = [f["antwort"] for f in faq if "kostet" in f["frage"] and "«%s»" % q["name"] in f["antwort"]]
    if not antworten:
        raise SystemExit("%s: Preisfrage mit Paket «%s» fehlt" % (slug, q["name"]))
    for a in antworten:
        andere = [o["name"] for o in PK.PAKETE if o is not q and "«%s»" % o["name"] in a]
        if monat in a or "%(monat)s" in a or "«Ihre Angebote»" not in a or andere or re.search(r"Mindestlaufzeit|Einrichtung ab|Testlauf", a):
            raise SystemExit("%s: Preisfrage nennt nicht nur das Paket «%s» mit Verweis auf «Ihre Angebote» (ohne Betrag)" % (slug, q["name"]))


def mit_monat(text, monat):
    # Platzhalter %(monat)s in deutschen Texten aus branchen.json/artikel.json (Beträge nie von Hand)
    return text.replace("%(monat)s", monat) if isinstance(text, str) else text


def geo_kasten(text, preis, datum):
    return ('  <div class="kurzantwort" id="kurz-gesagt">\n    <p class="ka-titel">Kurz gesagt</p>\n    <p class="ka-text">%s</p>\n'
            '    <p class="ka-preis"><strong>Was es mit Meyssens kostet:</strong> %s <a href="/preise/">Alle Preise ansehen</a></p>\n'
            '    <p class="ka-stand">Zuletzt aktualisiert am <time datetime="%s">%s</time></p>\n  </div>'
            % (html.escape(text), html.escape(preis), datum, datum_ch(datum)))


def geo_pruefung(name, eintrag, faq):
    # Abbruch, wenn eine Seite die GEO-Vorgaben nicht erfüllt
    text = eintrag.get("kurzantwort", "")
    # Satzende: Punkt usw. vor Grossbuchstabe oder Textende; nicht bei Datum («1. Januar») und Abkürzungen («Art. 321»)
    saetze = len(re.findall(r"(?<!\bArt)(?<!\bAbs)(?<!\blit)(?<!\bNr)(?<!\bZiff)(?<!\bz\. B)(?<!\bbzw)(?<!\bca)(?<!\binkl)(?<!\bSt)"
                            r"[.!?](?!\s+(?:Januar|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember|Quartal|Semester|Halbjahr|Stufe|Klasse|Mahnung)\b)"
                            r"(?=\s+[A-ZÄÖÜ«]|\s*$)", text.strip()))
    if not text or not 2 <= saetze <= 3:
        raise SystemExit("%s: Kurzantwort fehlt oder hat nicht 2 bis 3 Sätze (%d)" % (name, saetze))
    if not GEO_FAQ[0] <= len(faq) <= GEO_FAQ[1]:
        raise SystemExit("%s: %d FAQ (verlangt %d bis %d)" % (name, len(faq), *GEO_FAQ))


PFEIL = ('<svg width="14" height="14" viewBox="0 0 14 14" fill="none"><path d="M2 7h10M8 3l4 4-4 4" '
         'stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>')


def und_liste(namen):
    # «A», «A und B», «A, B und C»
    namen = list(namen)
    return " und ".join([", ".join(namen[:-1]), namen[-1]] if len(namen) > 1 else namen)


def lies(pfad):
    return (ROOT / pfad).read_text(encoding="utf-8")


def abschnitt(text, name):
    m = re.search(r"<!-- %s:start -->\n(.*?)<!-- %s:ende -->" % (name, name), text, re.S)
    if not m:
        raise SystemExit("Abschnitt %s fehlt in index.html" % name)
    return m.group(1).rstrip("\n")


def teil(text, name):
    # Abschnitt aus ansichten.html oder None
    m = re.search(r"<!-- %s:start -->\n(.*?)<!-- %s:ende -->" % (name, name), text, re.S)
    return m.group(1).rstrip("\n") if m else None


def setze_auto(text, name, inhalt):
    # Ersetzt den Inhalt eines automatisch erzeugten Bereichs der Startseite
    muster = re.compile(r"(<!-- auto:%s:start -->\n).*?(<!-- auto:%s:ende -->)" % (name, name), re.S)
    if not muster.search(text):
        raise SystemExit("Bereich auto:%s fehlt" % name)
    return muster.sub(lambda m: m.group(1) + inhalt + "\n" + m.group(2), text)


# Kurzantworten oben auf Übersichtsseiten (SEO-Prüfung 06.12.2026, Befund 5), Preise aus pakete.py
KURZ_STAND = "2026-12-29"


GEMEINDE_STAFFEL_TEXT = {"de": ("%s bis %s Einwohner", "darüber Anfrage per Mail"),
                         "fr": ("%s jusqu'à %s habitants", "au-delà, demande par e-mail"),
                         "it": ("%s fino a %s abitanti", "oltre, richiesta per e-mail"),
                         "en": ("%s up to %s inhabitants", "above that, enquire by e-mail")}


def gemeinde_staffeln_text(sprache):
    muster, darueber = GEMEINDE_STAFFEL_TEXT[sprache]
    zahl = (lambda n: "{:,}".format(n)) if sprache == "en" else KT.tausender
    sep = " ; " if sprache == "fr" else "; "
    return sep.join(muster % (KT.chf(KT.gemeinde_jahr(g)), zahl(g["bis_einwohner"])) for g in KT.gemeinde_pakete()) + sep + darueber


def preis_kurz():
    # Werte für die mehrsprachigen Kurzantworten, nur aus dem Katalog
    w = {"monat": KT.chf(KT.kleinster_monat()), "g1": KT.chf(KT.gemeinde_ab())}
    w.update({"gs_" + s: gemeinde_staffeln_text(s) for s in ("de", "fr", "it", "en")})
    return w


KURZ_RAHMEN = {
    "titel": {"de": "Kurz gesagt", "fr": "En bref", "it": "In breve", "en": "In short"},
    "preis": {"de": "Was es mit Meyssens kostet:", "fr": "Ce que coûte Meyssens :", "it": "Quanto costa Meyssens:", "en": "What Meyssens costs:"},
    "stand": {"de": "Zuletzt aktualisiert am", "fr": "Dernière mise à jour le", "it": "Ultimo aggiornamento il", "en": "Last updated on"},
}
KURZ_MEHRSPRACHIG = {
    "start": {
        # Variante A (Lionel 09.12.2026): kurze Unterzeile unter der Hero-Überschrift und schlanke Preiszeile;
        # der volle Absatz («text», «preis») steht als kleiner Absatz am Ende der Seite, darunter das Datum (kurz_start)
        # Hero reduziert (Lionel 09.12.2026): ein kurzer Satz unter dem Titel, Preiszeile unter den Knöpfen;
        # der bisherige Satz («angebot») steht als Einleitung über den Angebotskarten
        "held": {"de": "Digitale Beteiligung für Gemeinden. Büroarbeit automatisiert für Unternehmen.",
                 "fr": "Participation numérique pour les communes. Travail de bureau automatisé pour les entreprises.",
                 "it": "Partecipazione digitale per i comuni. Lavoro d'ufficio automatizzato per le aziende.",
                 "en": "Digital participation for municipalities. Automated office work for businesses."},
        "angebot": {"de": "Pakete, die wiederkehrende Büroarbeit als Entwurf vorbereiten. Was den Betrieb verlässt, geben Sie frei.",
                 "fr": "Des forfaits qui préparent le travail de bureau répétitif sous forme de brouillons. Ce qui quitte l'entreprise, c'est vous qui le validez.",
                 "it": "Pacchetti che preparano come bozza il lavoro d'ufficio ricorrente. Ciò che lascia l'azienda lo approva Lei.",
                 "en": "Packages that prepare recurring office work as drafts. Whatever leaves your business, you approve."},
        "zeile": {"de": ["Gemeinden ab %(g1)s pro Jahr", "Unternehmen ab %(monat)s pro Monat"],
                  "fr": ["Communes dès %(g1)s par an", "Entreprises dès %(monat)s par mois"],
                  "it": ["Comuni da %(g1)s all'anno", "Aziende da %(monat)s al mese"],
                  "en": ["Municipalities from %(g1)s per year", "Businesses from %(monat)s per month"]},
        "text": {"de": "Meyssens bietet Betrieben Pakete im Monatsabo, die wiederkehrende Büroarbeit als Entwurf vorbereiten, etwa Mahnwesen, Anfragen sowie Wartung und Service. Was den Betrieb verlässt, geben Sie frei.",
                 "fr": "Meyssens propose aux entreprises des forfaits en abonnement mensuel qui préparent le travail de bureau répétitif sous forme de brouillons, par exemple les rappels de paiement, les demandes ainsi que l'entretien et le service. Ce qui quitte l'entreprise, c'est vous qui le validez.",
                 "it": "Meyssens offre alle aziende pacchetti in abbonamento mensile che preparano come bozza il lavoro d'ufficio ricorrente, per esempio solleciti, richieste e manutenzione e assistenza. Ciò che lascia l'azienda lo approva Lei.",
                 "en": "Meyssens offers businesses packages on a monthly subscription that prepare recurring office work as drafts, such as payment reminders, enquiries, and maintenance and service. Whatever leaves your business, you approve."},
        "preis": {"de": "Ab %(monat)s pro Monat je Paket, monatlich kündbar. " + KT.einrichtung_satz("de"),
                  "fr": "Dès %(monat)s par mois et par forfait, résiliable chaque mois. " + KT.einrichtung_satz("fr"),
                  "it": "Da %(monat)s al mese per pacchetto, disdicibile ogni mese. " + KT.einrichtung_satz("it"),
                  "en": "From %(monat)s per month per package, cancellable monthly. " + KT.einrichtung_satz("en")},
    },
    "gemeinden": {
        "text": {"de": "Meyssens betreibt für Gemeinden eine Plattform für digitale Bürgerbeteiligung auf Basis der Open-Source-Software Decidim, als verwalteten Dienst mit Updates, Backups und Sicherheit. Der Jahrespreis richtet sich nach der Einwohnerzahl; die Gemeinde zahlt per Jahresrechnung.",
                 "fr": "Meyssens exploite pour les communes une plateforme de participation citoyenne numérique basée sur le logiciel libre Decidim, en tant que service géré avec mises à jour, sauvegardes et sécurité. Le prix annuel dépend du nombre d'habitants ; la commune paie sur facture annuelle.",
                 "it": "Meyssens gestisce per i comuni una piattaforma di partecipazione digitale basata sul software open source Decidim, come servizio gestito con aggiornamenti, backup e sicurezza. Il prezzo annuale dipende dal numero di abitanti; il comune paga con fattura annuale.",
                 "en": "Meyssens runs a digital citizen participation platform for municipalities based on the open-source software Decidim, as a managed service with updates, backups and security. The annual price depends on the population; the municipality pays by annual invoice."},
        "preis": {"de": "Pro Jahr: %(gs_de)s. Kündbar auf Ende des laufenden Abrechnungsjahres.",
                  "fr": "Par an : %(gs_fr)s. Résiliable pour la fin de l'année de facturation en cours.",
                  "it": "All'anno: %(gs_it)s. Disdicibile alla fine dell'anno di fatturazione in corso.",
                  "en": "Per year: %(gs_en)s. Cancellable at the end of the current billing year."},
    },
}


def kurz_mehrsprachig(name, zusatz=None):
    # Kasten «Kurz gesagt» für Seiten mit Sprachwahl: Deutsch im HTML, FR/IT/EN als Einträge für die Sprachdatei;
    # zusatz: weitere erzeugte Schlüssel ({de, fr, it, en}), z. B. der Preisbereich von /gemeinden/
    k, w, rahmen = KURZ_MEHRSPRACHIG[name], preis_kurz(), KURZ_RAHMEN
    datum = {"de": datum_ch(KURZ_STAND), "fr": datum_ch(KURZ_STAND), "it": datum_ch(KURZ_STAND), "en": datum_ch(KURZ_STAND)}
    werte = {"ka.titel": rahmen["titel"], "ka.text": k["text"], "ka.preis.label": rahmen["preis"],
             "ka.preis": {l: t % w for l, t in k["preis"].items()}, "ka.stand.label": rahmen["stand"]}
    html_ = ('<section class="kurz-oben" aria-labelledby="ka-titel-%s">\n  <div class="kurzantwort" id="kurz-gesagt">\n'
             '    <p class="ka-titel" id="ka-titel-%s" data-i18n="ka.titel">%s</p>\n    <p class="ka-text" data-i18n="ka.text">%s</p>\n'
             '    <p class="ka-preis"><strong data-i18n="ka.preis.label">%s</strong> <span data-i18n="ka.preis">%s</span></p>\n'
             '    <p class="ka-stand"><span data-i18n="ka.stand.label">%s</span> <time datetime="%s">%s</time></p>\n  </div>\n</section>'
             % (name, name, html.escape(werte["ka.titel"]["de"]), html.escape(werte["ka.text"]["de"]), html.escape(werte["ka.preis.label"]["de"]),
                html.escape(werte["ka.preis"]["de"]), html.escape(werte["ka.stand.label"]["de"]), KURZ_STAND, datum["de"]))
    werte.update(zusatz or {})
    js = {l: "\n".join("    %s: %s," % (json.dumps(key), json.dumps(v[l], ensure_ascii=False)) for key, v in werte.items())
          for l in ("fr", "it", "en")}
    return html_, js


START_STAND = "2026-12-28"  # beim Live-Gang von Katalog .6 auf das Datum des Live-Gangs setzen
START_STAND_ALT = "2026-12-09"  # Startseite: Unterzeile und Preiszeile (Variante A)


def kurz_start():
    # Startseite (Variante A, Lionel 09.12.2026): Unterzeile und Preiszeile im Hero (ohne Rahmen),
    # voller Absatz als kleiner Absatz am Seitenende (bleibt für Suchmaschinen und KI-Assistenten lesbar), Datum als graue Zeile ganz unten
    k, w, rahmen = KURZ_MEHRSPRACHIG["start"], preis_kurz(), KURZ_RAHMEN
    werte = {"ka.kurz": k["held"], "ka.angebot": k["angebot"], "ka.text": k["text"], "ka.preis": {l: t % w for l, t in k["preis"].items()},
             "ka.stand.label": rahmen["stand"]}
    for i in range(len(k["zeile"]["de"])):
        werte["ka.zeile.%d" % i] = {l: z[i] % w for l, z in k["zeile"].items()}
    e = lambda key: html.escape(werte[key]["de"])
    punkte = ' <span class="sh-preis-trenner" aria-hidden="true">·</span> '.join(
        '<span data-i18n="ka.zeile.%d">%s</span>' % (i, e("ka.zeile.%d" % i)) for i in range(len(k["zeile"]["de"])))
    held = '  <p class="lead" data-i18n="ka.kurz">%s</p>' % e("ka.kurz")
    preis = '  <p class="sh-preiszeile">%s</p>' % punkte
    angebot = '  <p class="st-angebot-intro" data-i18n="ka.angebot">%s</p>' % e("ka.angebot")
    unten = ('<div class="kurzantwort kurz-unten" id="kurz-gesagt">\n'
             '  <p class="ka-text"><span data-i18n="ka.text">%s</span> <span data-i18n="ka.preis">%s</span></p>\n'
             '</div>'   # Lionel 30.12.2026: Absatz «Zuletzt aktualisiert» entfernt
             % (e("ka.text"), e("ka.preis")))
    js = {l: "\n".join("    %s: %s," % (json.dumps(key), json.dumps(v[l], ensure_ascii=False)) for key, v in werte.items())
          for l in ("fr", "it", "en")}
    return held, preis, angebot, unten, js


def kurz_deutsch(name, anzahl_branchen=0):
    # Kasten «Kurz gesagt» für deutsche Übersichtsseiten (/preise/, /unternehmen/, /branchen/)
    namen = [b["name"] for b in KT.bausteine()]
    liste = ", ".join(namen[:-1]) + " und " + namen[-1]
    verfuegbar = [b["name"] for b in KT.bausteine() if not KT.bald(b["id"])]
    bald_namen = [b["name"] for b in KT.bausteine() if KT.bald(b["id"])]
    texte = {
        "preise": ("Unternehmen stellen Pakete im Monatsabo zusammen: %s; einzelne Pakete haben drei Grössen, Büro-Pakete einen festen "
                  "Monatspreis, alles monatlich kündbar. " + KT.einrichtung_satz() + " Gemeinden zahlen einen Jahrespreis nach Einwohnerzahl per Jahresrechnung; "
                  "Jahreszahlung und die Einrichtung durch uns stehen unten.") % (
                      ", ".join(verfuegbar[:-1]) + " und " + verfuegbar[-1]),
        "unternehmen": "Meyssens automatisiert wiederkehrende Büroarbeit für Schweizer KMU: Erinnerungen, Mahnungen, Antworten auf "
                       "Anfragen und Anfragen nach Unterlagen entstehen als Entwurf, und was den Betrieb verlässt, geben Sie frei. "
                       "Dafür gibt es Pakete im Monatsabo (%s; %s bald verfügbar); andere Abläufe richten wir nach Aufwand ein." % (
                           ", ".join(verfuegbar[:-1]) + " und " + verfuegbar[-1], ", ".join(bald_namen[:-1]) + " und " + bald_namen[-1]),
        "branchen": "Für %d Branchen zeigen wir, welches Paket passt, mit Ablauf, Beispiel mit erfundenen Daten und Monatspreis, etwa "
                    "Mahnwesen für Bau und Handwerk, Wartung und Service für Garagen sowie Sanitär und Heizung oder Unterlagen "
                    "einfordern für Treuhandbüros. Jede Branchenseite nennt ihre Quellen und das Datum der letzten Prüfung." % anzahl_branchen,
    }
    return geo_kasten(texte[name], geo_preis("uebersicht"), KURZ_STAND)


def setze_auto_js(text, inhalt_je_sprache):
    # Füllt die Bereiche /* auto:kurz */ in den Sprachdateien, je Sprachobjekt (fr, it, en) in dieser Reihenfolge im Objekt I18N
    teile = re.split(r"(/\* auto:kurz:start \*/\n).*?(    /\* auto:kurz:ende \*/)", text, flags=re.S)
    if len(teile) != 10:
        raise SystemExit("Sprachdatei: Bereiche auto:kurz fehlen")
    i18n = text.index("const I18N")
    # zus 30.12.2026: Bereich muss nicht direkt nach «fr: {» stehen (Startseite Pferd hat Schlüssel davor)
    reihen = [m.group(1) for m in re.finditer(r"\n  (fr|it|en): \{\n", text[i18n:])]
    if len(reihen) != 3:
        raise SystemExit("Sprachdatei: Sprachobjekte fr/it/en nicht gefunden")
    aus = teile[0]
    for n, l in enumerate(reihen):
        aus += teile[1 + 3 * n] + inhalt_je_sprache[l] + "\n" + teile[2 + 3 * n] + teile[3 + 3 * n]
    return aus


def zwischen(text, start, ende, mit_ende=False):
    i = text.index(start)
    j = text.index(ende, i)
    return text[i:j + (len(ende) if mit_ende else 0)]


def fuelle(vorlage, werte):
    def ersetze(m):
        if m.group(1) not in werte:
            raise SystemExit("Platzhalter ohne Wert: %s" % m.group(1))
        return werte[m.group(1)]
    return re.sub(r"\{\{(\w+)\}\}", ersetze, vorlage)


# Namen der Zielseiten für beschreibende Linktexte (in main() gefüllt)
ZIELNAMEN = {"#datenschutz": "zur Datenschutzerklärung"}
GENERISCH = re.compile(r'(<a\b[^>]*href="([^"]*)"[^>]*>)(Mehr erfahren|Unverbindlich vormerken|Unverbindlich anfragen|Beispielansicht|Beispiel ausprobieren)'
                       r'(\s*(?:<svg\b.*?</svg>)?\s*)</a>', re.S)


def beschreibend(inhalt):
    # Generische Linktexte ("Mehr erfahren") für Screenreader und Suchmaschinen um das Ziel ergänzen, sichtbar unverändert
    def ergaenze(m):
        ziel = m.group(2)
        name = ZIELNAMEN.get(ziel) or ZIELNAMEN.get(ziel.split("#")[0])
        if not name:
            return m.group(0)
        zusatz = name if ziel.startswith("#") else ("zu " + name)
        return '%s%s<span class="sr-only"> %s</span>%s</a>' % (m.group(1), m.group(3), html.escape(zusatz), m.group(4))
    return GENERISCH.sub(ergaenze, inhalt)


# Kontaktadresse (E-81, Entscheid Lionel 08.12.2026): überall info@meyssens.ch, auch Gemeinden, Impressum, Datenschutz, JSON-LD.
# Eine Variable für build.py; saas_seiten.KONTAKT und assets/anfrage.js nennen dieselbe Adresse (test_seiten prüft: keine andere).
KONTAKT_MAIL = "info@meyssens.ch"
KONTAKT_UNTERNEHMEN = KONTAKT_MAIL
UNTERNEHMEN_ORDNER = ("unternehmen/", "branchen/", "produkte/", "ratgeber/", "automatisierung/", "mahnwesen/", "anfragen/",
                      "garage/", "wartung-service/", "unterlagen-einfordern/", "offerten-nachfassen/", "preise/", "werkzeuge/", "treuhand/", "auftragserfassung/")
KONTAKT_STELLEN = ('<a href="mailto:%s" class="nav-btn nav-kontakt">Kontakt</a>',
                   '<div class="cval"><a href="mailto:%s">%s</a></div>',
                   'margin-top:.5rem">%s</p>',
                   '<a href="mailto:%s">Kontakt</a>',
                   # Meldung des Kontaktformulars bei Sendefehler (DE/FR/IT/EN)
                   'Bitte schreiben Sie uns direkt an %s', 'Écrivez-nous directement à %s',
                   'Scriveteci direttamente a %s', 'Please write to us directly at %s')


def kontakt_unternehmen(pfad, inhalt):
    if not pfad.startswith(UNTERNEHMEN_ORDNER):
        return inhalt
    for stelle in KONTAKT_STELLEN:
        n = stelle.count("%s")
        inhalt = inhalt.replace(stelle % (("info@meyssens.ch",) * n), stelle % ((KONTAKT_UNTERNEHMEN,) * n))
    return inhalt


def schreibe(pfad, inhalt):
    if not pfad.startswith("gemeinden/"):
        inhalt = beschreibend(inhalt)
    inhalt = kontakt_unternehmen(pfad, inhalt)
    ziel = ROOT / pfad
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_text(inhalt, encoding="utf-8")
    print("geschrieben:", pfad)


def kachel(p):
    # Produktkachel mit Status-Badge, für die Unternehmen-Seite und die Branchenseiten
    e = {k: html.escape(str(v)) for k, v in p.items()}
    return ('    <a href="/produkte/%s/" class="feat tile">\n'
            '      <span class="status-chip">%s</span>\n'
            '      <h3>%s</h3>\n'
            '      <p>%s</p>\n'
            '      <span class="way-go">Mehr erfahren %s</span>\n'
            '    </a>' % (p["slug"], html.escape(STUFEN[p["status"]]["badge"]), e["name"], e["kurzbeschreibung"], PFEIL))


def karte(tag, titel, text):
    return ('    <div class="feat">\n'
            '%s'
            '      <h3>%s</h3>\n'
            '      <p>%s</p>\n'
            '    </div>' % ('      <div class="feat-tag-row">%s</div>\n' % tag if tag else "", html.escape(titel), html.escape(text)))


def demo(d, art):
    # Optionaler Verweis auf eine Beispielplattform (Feld "demo"), ohne Tracking, öffnet im neuen Tab.
    # Seiten ohne Feld bleiben unverändert (leerer Platzhalter am Zeilenende).
    if not d:
        return ""
    fehlt = [f for f in ("text", "url", "hinweis") if not str(d.get(f, "")).strip()]
    if fehlt or not d["url"].startswith("https://") or (art == "branche" and not d.get("titel")):
        raise SystemExit("Feld demo unvollständig: %s" % ", ".join(fehlt or ["url/titel"]))
    e = {k: html.escape(str(v)) for k, v in d.items()}
    knopf = ('<a href="%s" class="btn-p" target="_blank" rel="noopener">Beispielplattform öffnen %s'
             '<span class="sr-only"> (öffnet in neuem Tab)</span></a>' % (e["url"], PFEIL))
    if art == "branche":
        return ('\n  <div class="demo-box r" id="beispielplattform">\n'
                '    <div class="demo-box__text">\n'
                '      <h3>%s</h3>\n'
                '      <p>%s</p>\n'
                '      <p class="demo-box__hinweis"><strong>%s</strong></p>\n'
                '    </div>\n'
                '    <div class="demo-box__aktion">%s</div>\n'
                '  </div>' % (e["titel"], e["text"], e["hinweis"], knopf))
    return ('\n  <div class="note demo-note">%s <strong>%s</strong>\n'
            '    <div class="demo-note__aktion">%s</div>\n'
            '  </div>' % (e["text"], e["hinweis"], knopf))


def geraet(titel, inhalt, marke="Beispiel"):
    # Gerätefenster mit sichtbarer Beschriftung "Beispiel"
    return ('<figure class="geraet">\n'
            '  <div class="geraet-leiste"><i aria-hidden="true"></i><i aria-hidden="true"></i><i aria-hidden="true"></i>'
            '<span class="geraet-titel">%s</span><span class="beispiel">%s</span></div>\n'
            '  <div class="geraet-inhalt">\n%s\n  </div>\n'
            '</figure>' % (titel, marke, inhalt))


ABLAUF_KOPF = '\n<link rel="stylesheet" href="/assets/ablaeufe.css">'
ABLAUF_SKRIPT = '<script src="/assets/ablaeufe.js" defer></script>'
ERFUNDEN = "Beispiel mit erfundenen Daten"
PREIS_ABLAUF = "Preis nach Aufwand, Richtwert auf Anfrage."
PROZESS_CHECK = "Unverbindliches Gespräch per Mail"


def ablauf_geraet(titel, buehne, klasse, beschreibung):
    # Animiertes Beispiel (assets/ablaeufe.js): für Screenreader eine Beschreibung des ganzen Ablaufs, die Bühne selbst
    # ist ausgeblendet; ohne JavaScript und bei reduzierter Bewegung bleibt der Endzustand stehen
    return ('<figure class="abl-geraet r" data-abl-beispiel>\n'
            '  <div class="geraet-leiste"><i aria-hidden="true"></i><i aria-hidden="true"></i><i aria-hidden="true"></i>'
            '<span class="geraet-titel">%s</span><span class="beispiel">Beispiel</span>'
            '<button type="button" class="abl-knopf" hidden>Abspielen</button></div>\n'
            '  <div class="abl-buehne %s" role="img" aria-label="%s">\n<div class="abl-inhalt" aria-hidden="true">\n%s\n</div>\n  </div>\n'
            '  <figcaption class="abl-hinweis">%s</figcaption>\n'
            '</figure>' % (html.escape(titel), klasse, html.escape("%s: %s" % (ERFUNDEN, beschreibung)), buehne, ERFUNDEN))


def ablaeufe_abschnitt(daten, schnipsel):
    # Abschnitt "Automatisierungen und Schnittstellen" auf /unternehmen/: sechs Pakete mit animiertem Beispiel
    bloecke = []
    for i, x in enumerate(daten["unternehmen"], 1):
        buehne = teil(schnipsel, "buehne-" + x["id"])
        if not buehne:
            raise SystemExit("ablaeufe.html: buehne-%s fehlt" % x["id"])
        bloecke.append(
            (AUSGEBLENDET if x.get("ausgeblendet") else "") +
            '  <article class="abl-block" id="ablauf-%s"%s>\n    <div class="abl-text r">\n'
            '      <span class="abl-nr" aria-hidden="true">%02d</span>\n      <h3>%s</h3>\n'
            # Handy kürzer (Lionel 30.12.2026, Agent F1): Text und Beispiel am Handy hinter «… ansehen» (assets/handy-kurz.css);
            # die Karten «Sieben Beispiele im Überblick» stehen darüber. Am Computer offen wie bisher. (zus: mit webs ausgeblendet/etikett)
            '      <details class="hz"><summary>Ablauf ansehen</summary>\n      <p>%s</p>\n%s'
            '      <ul class="abl-punkte">\n        <li><strong>Automatisch:</strong> %s</li>\n'
            '        <li><strong>Sie entscheiden:</strong> %s</li>\n      </ul>\n      </details>\n    </div>\n'
            '    <details class="hz abl-hz"><summary>Beispiel ansehen</summary>\n    %s\n    </details>\n  </article>'
            % (x["id"], " hidden" if x.get("ausgeblendet") else "", i, html.escape(x["titel"]), html.escape(x["text"]),
               ('      <p class="ba-nach-mass"><strong>%s</strong></p>\n' % html.escape(x["etikett"])) if x.get("etikett") else "",
               html.escape(x["automatisch"]),
               html.escape(x["mensch"]), ablauf_geraet(x["geraet"], buehne, "abl-" + x["id"], x["beschreibung"])))
    return ('<section id="ablaeufe" class="ablaeufe">\n  <div class="kopf-mitte r">\n    <span class="s-label">Automatisierung</span>\n'
            '    <h2>Die acht Abläufe im Detail</h2>\n'
            '    <p class="s-lead">Jeder Ablauf bereitet Büroarbeit als Entwurf vor. Was Ihren Betrieb verlässt, geben Sie frei. '
            'Alle Beispiele zeigen erfundene Daten.</p>\n  </div>\n'
            '  <div class="abl-liste">\n%s\n  </div>\n'
            '  <div class="abl-start r">\n    <div>\n      <h3>So starten Sie</h3>\n      <ol class="abl-schritte">\n'
            '        <li><strong>%s.</strong> Sie zeigen uns einen Ablauf, wir sagen Ihnen offen, was sich automatisieren lässt und was nicht.</li>\n'
            '        <li><strong>Vorschlag.</strong> Sie erhalten einen Richtwert nach Aufwand und sehen den Ablauf vorher als Beispiel.</li>\n'
            '        <li><strong>Start.</strong> Wir richten den Ablauf ein und prüfen ihn mit Ihnen an echten Fällen; erst dann läuft er.</li>\n      </ol>\n'
            '      <a class="btn-p" href="#anfrage" data-thema="%s">Unverbindliches Gespräch per Mail anfragen %s</a>\n    </div>\n'
            '    <div class="abl-datenschutz">\n      <h3>Datenschutz und Programme</h3>\n'
            '      <details class="hz"><summary>Mehr lesen</summary>\n'
            '      <p>Personendaten bearbeiten wir nur mit einem Vertrag zur Auftragsbearbeitung (Auftragsverarbeitungsvertrag). '
            'Wo die Daten gespeichert werden, nennen wir Ihnen vor dem Start.</p>\n'
            '      <p>Bestehende Programme binden wir nach Absprache an, wenn eine Schnittstelle besteht. Eine Anbindung sagen wir erst zu, '
            'wenn wir die Schnittstelle geprüft haben.</p>\n'
            '      <p class="abl-klein-text">Allgemeine Information, keine Rechtsberatung.</p>\n      </details>\n    </div>\n  </div>\n'
            '</section>\n%s\n' % ("\n".join(bloecke), PROZESS_CHECK, PROZESS_CHECK, PFEIL, ABLAUF_SKRIPT))


# Büroautomatisierung: acht Karten, grosses Beispiel, Arbeitsweise, Apps, QR-Hinweis und Branchen
# (Startseite, Block "Für Unternehmen", und /unternehmen/). Texte aus ablaeufe.json, nichts vollautomatisch.
SYMBOL_EINGANG = ('<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
                  'stroke-linejoin="round" aria-hidden="true"><path d="M3 13h5l1.5 3h5L16 13h5"/><path d="M5 6h14l2 7v5a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-5z"/></svg>')
SYMBOL_ARBEIT = ('<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
                 'stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M2 12h3M19 12h3M4.9 19.1L7 17M17 7l2.1-2.1"/></svg>')
SYMBOL_ERGEBNIS = ('<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
                   'stroke-linejoin="round" aria-hidden="true"><path d="M7 3h7l4 4v14H7z"/><path d="M14 3v4h4"/><path d="M9.5 14l2 2 3.5-3.5"/></svg>')
ARBEITSWEISE = (("Gespräch", "Sie zeigen uns einen Ablauf, wir sagen offen, was sich automatisieren lässt und was nicht."),
                ("Angebot", "Sie erhalten ein schriftliches Angebot für den vereinbarten Umfang."),
                ("Umsetzung", "Wir richten den Ablauf ein und testen ihn gemeinsam mit Ihnen."),
                ("Betrieb", "Wir betreuen den Ablauf weiter und passen ihn an, wenn sich bei Ihnen etwas ändert."))
BRANCHEN_ZEILE = ("treuhaender", "elektro-handwerk", "bauunternehmen", "immobilienverwaltungen",
                  "hotels-gastronomie", "garagen", "sanitaer-heizung", "transport-logistik", "detailhandel", "gartenbau", "reinigung-hauswartung",
                  "schreinerei-holzbau", "fitness-sport")  # Gesundheitsberufe entfernt (30.12.2026)
GROSS_BESCHREIBUNG = ("Eine E-Mail der Beispiel Handels GmbH mit der Rechnung 2026-041 trifft ein. Der Beleg wird erkannt: Lieferant, "
                      "Datum, Mehrwertsteuer und Total CHF 432.40. Daraus entsteht die Buchung 4000 Materialaufwand an 2000 Kreditoren "
                      "als Entwurf. Gebucht wird erst, wenn Sie freigeben.")


AUSGEBLENDET = "    <!-- ausgeblendet bis Rapport gebaut (Lionel E-273) -->\n"


def auto_karten(daten, ziel=""):
    # Acht Karten mit Ablauf in drei Schritten (Eingang, Verarbeitung, Ergebnis); ziel: "" auf /unternehmen/, sonst "/unternehmen/"
    karten = []
    for i, x in enumerate(daten["unternehmen"], 1):
        eingang, arbeit, ergebnis = x["schritte"]
        karten.append(
            (AUSGEBLENDET if x.get("ausgeblendet") else "") +
            '    <a class="auto-karte r" href="%s#ablauf-%s"%s>\n      <span class="auto-nr" aria-hidden="true">%02d</span>\n'
            '      <h3>%s</h3>\n      <ol class="auto-fluss" aria-hidden="true">\n'
            '        <li><span class="af-ic">%s</span><span><i>Eingang</i>%s</span></li>\n'
            '        <li><span class="af-ic">%s</span><span><i>Verarbeitung</i>%s</span></li>\n'
            '        <li class="af-ergebnis"><span class="af-ic">%s</span><span><i>Ergebnis</i>%s</span></li>\n'
            '      </ol>\n      <p>%s</p>\n%s      <span class="way-go">Zum Ablauf %s</span>\n    </a>'
            % (ziel, x["id"], " hidden" if x.get("ausgeblendet") else "", i, html.escape(x["titel"]), SYMBOL_EINGANG, html.escape(eingang), SYMBOL_ARBEIT,
               html.escape(arbeit), SYMBOL_ERGEBNIS, html.escape(ergebnis), html.escape(x["satz"]),
               ('      <span class="ba-nach-mass">%s</span>\n' % html.escape(x["etikett"])) if x.get("etikett") else "", PFEIL))
    return '  <div class="auto-karten">\n%s\n  </div>' % "\n".join(karten)


def gross_beispiel(schnipsel):
    buehne = teil(schnipsel, "buehne-gross")
    if not buehne:
        raise SystemExit("ablaeufe.html: buehne-gross fehlt")
    return ablauf_geraet("Vom Beleg zur Buchung", buehne, "abl-gross", GROSS_BESCHREIBUNG)


def arbeitsweise(stufe):
    return '  <ol class="u-arbeit">\n%s\n  </ol>' % "\n".join(
        '    <li class="r"><span class="u-arbeit-nr" aria-hidden="true">%d</span><h%d>%s</h%d><p>%s</p></li>'
        % (i, stufe, t, stufe, html.escape(p)) for i, (t, p) in enumerate(ARBEITSWEISE, 1))


APPS_STREIFEN = ('  <p class="u-streifen r"><span><b>Brauchen Sie mehr?</b> Apps und Web-Anwendungen nach Mass (iPhone, Android, Web).</span> '
                 '<a href="/unternehmen/#apps">Zu den Apps nach Mass %s</a></p>' % PFEIL)
QR_HINWEIS = ('  <p class="u-hinweis r">Online-Werkzeug: <a href="/werkzeuge/qr-rechnung/">QR-Rechnung im Browser erstellen</a></p>')


# Kopf: index.html enthält für die Startseite Sprachwahl und den Knopf «Gespräch vereinbaren» (zwischen nur-start-Markern);
# alle anderen Seiten behalten den Knopf «Kontakt»
KONTAKT_KNOPF = '  <a href="mailto:%s" class="nav-btn nav-kontakt">Kontakt</a>' % KONTAKT_MAIL


def kopf_allgemein(kopf):
    # Ein Guss (Lionel 30.12.2026, zus): alle Seiten mit dem Kopf der Startseite (Pakete, Preise, Branchen, Für Gemeinden,
    # «Gespräch anfragen» -> /gespraech/), ohne Sprachwahl; Stile in assets/seiten-pferd.css
    for marke in ("nur-start", "nur-start-mobil"):
        a, b = "<!-- %s:start -->" % marke, "<!-- %s:ende -->" % marke
        if a not in kopf or b not in kopf:
            raise SystemExit("index.html: Marke %s im Kopf fehlt" % marke)
        i, j = kopf.index(a), kopf.index(b) + len(b)
        block = re.sub(r'\s*<div class="(?:mobile-)?lang-switch".*?</div>', "", kopf[i + len(a):j - len(b)], flags=re.S)
        block = block.replace('href="#gespraech"', 'href="/gespraech/"')
        kopf = kopf[:i] + block.strip("\n") + "\n" + kopf[j:].lstrip("\n")
    return re.sub(r' data-i18n="(?:nav|s)\.[a-z.]+"', "", kopf)


def kopf_sprachen(kopf, gespraech="/gespraech/"):
    # Kopf der Startseite MIT Sprachwahl (DE/FR/IT/EN) für Branchenseiten im neuen Aufbau und /gemeinden/:
    # wie kopf_allgemein Pakete, Preise, Branchen, Für Gemeinden und «Gespräch anfragen» (Lionel 30.12.2026; vorher fehlte
    # am Computer jede Navigation, weil .nav-items ausgeblendet sind). gespraech: Ziel des Knopfs (/gemeinden/: #anfrage).
    for marke in ("nur-start", "nur-start-mobil"):
        a, b = "<!-- %s:start -->" % marke, "<!-- %s:ende -->" % marke
        if a not in kopf or b not in kopf:
            raise SystemExit("index.html: Marke %s im Kopf fehlt" % marke)
        i, j = kopf.index(a), kopf.index(b) + len(b)
        block = kopf[i + len(a):j - len(b)].replace('href="#gespraech"', 'href="%s"' % gespraech)
        kopf = kopf[:i] + block.strip("\n") + "\n" + kopf[j:].lstrip("\n")
    return kopf


def kopf_gemeinden(seite, kopf):
    # /gemeinden/ (eigene, viersprachige Quelldatei): Kopf zentral wie alle Seiten, mit Sprachwahl; ersetzt den alten
    # Kopf von <nav id="nav"> bis vor <main> (bisher lokal in seite-info.css geflickt). Läuft bei jedem Bau gleich (idempotent).
    i = seite.index('<nav id="nav"')
    j = seite.index("\n<main", i)
    return seite[:i] + kopf_sprachen(kopf, "#anfrage").strip("\n") + "\n" + seite[j:]


BX_ART_SYMBOL = {  # Kopf des Vorschaubilds je Art (Formular, Liste, Beleg, Nachricht)
    "formular": '<path d="M7 3h7l4 4v14H7z"/><path d="M14 3v4h4"/><path d="M10 12h5M10 16h5"/>',
    "liste": '<path d="M9 6h11M9 12h11M9 18h11"/><path d="M4.5 6h.01M4.5 12h.01M4.5 18h.01"/>',
    "beleg": '<path d="M6 3h12v18l-3-2-3 2-3-2-3 2z"/><path d="M9 8h6M9 12h6"/>',
    "mail": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>',
}
BX_HAKEN = '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m5 12 5 5 9-10"/></svg>'


def bx_svg(pfade, gross=18):
    return ('<svg width="%d" height="%d" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
            'stroke-linejoin="round" aria-hidden="true">%s</svg>' % (gross, gross, pfade))


def startseite_branchen(root):
    # Abschnitt «Abläufe für Ihre Branche» der Startseite (Lionel 10.12.2026): Chips für alle Branchen, darunter je Branche eine
    # grosse Karte (Ergebnis zuerst, Eingang → Verarbeitung → Ergebnis, animiertes Vorschaubild mit erfundenen Daten).
    # Quelle: start_branchen.json (gekürzt aus branchen_neu/<slug>.json; der volle Text bleibt auf der Branchenseite).
    # Alle Karten stehen im HTML (Suchmaschinen); ohne JavaScript führen die Chips auf die Branchenseite.
    d = json.loads((root / "start_branchen.json").read_text(encoding="utf-8"))
    bn = BN.lade(root, mit_entfernten=True)["branchen"]  # Startseite gehört web: Gesundheitsberufe dort noch unverändert (30.12.2026)
    if set(d["branchen"]) != set(bn):
        raise SystemExit("start_branchen.json: Branchen stimmen nicht mit branchen_neu/ überein: %s" % sorted(set(d["branchen"]) ^ set(bn)))
    sprachen = ("de", "fr", "it", "en")
    n = len(bn)
    reihe = d["sichtbar"] + sorted((s for s in bn if s not in d["sichtbar"]), key=lambda s: bn[s]["name"]["de"])
    werte = {}  # Schlüssel -> {sprache: text}

    def w(key, je_sprache):
        werte[key] = je_sprache
        return '<span data-i18n="%s">%s</span>' % (key, html.escape(je_sprache["de"]))

    def wt(key, je_sprache, tag, attr=""):
        werte[key] = je_sprache
        return '<%s%s data-i18n="%s">%s</%s>' % (tag, attr, key, html.escape(je_sprache["de"]), tag)

    tx = {k: {l: d["texte"][l][k] % {"n": n} for l in sprachen} for k in d["texte"]["de"]}
    chips, karten = [], []
    for i, s in enumerate(reihe):
        x = d["branchen"][s]
        if x["art"] not in BX_ART_SYMBOL:
            raise SystemExit("start_branchen.json %s: art ungültig" % s)
        if x["ablauf"] not in [a["id"] for a in bn[s]["ablaeufe"]]:
            raise SystemExit("start_branchen.json %s: Ablauf %s fehlt in branchen_neu" % (s, x["ablauf"]))
        t = {}
        for l in sprachen:
            t[l] = dict(d["vorlagen"].get(x.get("vorlage"), {}).get(l, {}))
            t[l].update(x[l])
            for k in ("s1", "s2", "s3"):
                if len(t[l][k].split()) > 8:
                    raise SystemExit("start_branchen.json %s %s %s: mehr als 8 Wörter" % (s, l, k))
        je = lambda k: {l: t[l][k] for l in sprachen}
        name = {l: bn[s]["name"][l] for l in sprachen}
        aktiv = i == 0
        weitere = i >= len(d["sichtbar"])
        chips.append('      <a class="bx-chip%s%s" href="/branchen/%s/" data-b="%s"%s>%s%s</a>'
                     % (" ist-aktiv" if aktiv else "", " bx-chip-weitere" if weitere else "", s, s,
                        ' aria-current="true"' if aktiv else "", bx_svg(bn[s]["icon"], 16), w("bx.%s.name" % s, name)))
        nach_mass = next(a for a in bn[s]["ablaeufe"] if a["id"] == x["ablauf"]).get("nach_mass")
        etikett = ('        <p class="bx-etikett">%s <small>%s</small></p>\n' % (wt("bx.nm", tx["nm_label"], "span", ' class="bx-pille"'),
                                                                                    w("bx.nm.frist", tx["nm_frist"]))) if nach_mass else (
            '        <p class="bx-etikett">%s</p>\n' % wt("bx.bp", tx["bp_label"], "span", ' class="bx-pille"') if x.get("buero_paket") else "")
        schritte = "".join(
            '          <li class="bx-s%d"><span class="bx-ic">%s</span><b>%s</b>%s</li>\n'
            % (j, sym, w("bx.%s" % name_s, {"de": de_s, "fr": fr_s, "it": it_s, "en": en_s}), wt("bx.%s.s%d" % (s, j), je("s%d" % j), "span"))
            for j, (sym, name_s, de_s, fr_s, it_s, en_s) in enumerate(
                [(SYMBOL_EINGANG, "eingang", "Eingang", "Entrée", "Entrata", "Input"),
                 (SYMBOL_ARBEIT, "verarbeitung", "Verarbeitung", "Traitement", "Elaborazione", "Processing"),
                 (SYMBOL_ERGEBNIS, "ergebnis", "Ergebnis", "Résultat", "Risultato", "Result")], 1))
        zeilen = "".join(
            '            <div class="bx-z bx-z%d"><dt>%s</dt><dd>%s</dd></div>\n'
            % (j, wt("bx.%s.z%dl" % (s, j), {l: t[l]["z"][j - 1][0] for l in sprachen}, "span"),
               wt("bx.%s.z%dw" % (s, j), {l: t[l]["z"][j - 1][1] for l in sprachen}, "span"))
            for j in (1, 2, 3))
        anker = x.get("anker", x["ablauf"])
        karten.append(
            '    <article class="bx-karte%s" id="bx-%s" data-b="%s">\n      <div class="bx-text">\n'
            '        <p class="bx-branche">%s</p>\n%s        <h3>%s</h3>\n        <ol class="bx-fluss">\n%s        </ol>\n'
            '        <a class="btn-p bx-knopf" href="/branchen/%s/#ba-%s">%s %s</a>\n      </div>\n'
            '      <figure class="bx-vorschau bx-art-%s">\n        <div class="bx-dok">\n'
            '          <p class="bx-dok-kopf"><span class="bx-dok-ic">%s</span>%s'
            '<span class="bx-status"><span class="bx-st1">%s</span><span class="bx-st2">%s %s</span></span></p>\n'
            '          <dl>\n%s          </dl>\n        </div>\n        <figcaption>%s</figcaption>\n      </figure>\n    </article>'
            % (" ist-aktiv" if aktiv else "", s, s, w("bx.%s.name" % s, name), etikett,
               w("bx.%s.titel" % s, je("titel")), schritte, s, anker, w("bx.knopf", tx["knopf"]), PFEIL,
               x["art"], bx_svg(BX_ART_SYMBOL[x["art"]], 16), wt("bx.%s.v" % s, je("v"), "b"),
               w("bx.entwurf", tx["entwurf"]), BX_HAKEN, w("bx.frei", tx["frei"]), zeilen, w("bx.bsp", tx["bsp"])))
    html_teil = (
        '  <div class="bx r" data-bx>\n'
        '    <div class="bx-chips" role="group" aria-label="Branche wählen" data-i18n-aria="bx.chips">\n%s\n'
        '      <button type="button" class="bx-chip bx-mehr" aria-expanded="false"><span class="bx-mehr-zu">%s</span>'
        '<span class="bx-mehr-auf">%s</span></button>\n    </div>\n'
        '    <div class="bx-spur">\n%s\n    </div>\n'
        '    <div class="bx-unten">\n'
        '      <a class="bx-alle" href="/branchen/">%s %s</a>\n'
        '      <a class="bx-fehlt" href="#gespraech">%s</a>\n    </div>\n'
        '    <p class="bx-mehrlinks"><span data-i18n="bx.mehrlinks">%s</span> <a href="/unternehmen/#branchen" data-i18n="s.br.unternehmen">Die besten Abläufe je Branche</a>'
        ' · <a href="/automatisierung/" data-i18n="s.br.ki">Automatisierung für KMU</a> · <a href="/preise/" data-i18n="s.br.preise">Preise</a></p>\n'
        '  </div>\n<script src="/assets/branchen-start.js" defer></script>'
        % ("\n".join(chips), w("bx.mehr", tx["mehr"]), w("bx.weniger", tx["weniger"]), "\n".join(karten),
           w("bx.alle", tx["alle"]), PFEIL, w("bx.fehlt", tx["fehlt"]), html.escape(tx["mehrlinks"]["de"])))
    werte["bx.chips"] = tx["chips"]
    werte["bx.mehrlinks"] = tx["mehrlinks"]
    werte["bx.lead"] = tx["lead"]
    js = {l: "\n".join("    %s: %s," % (json.dumps(k), json.dumps(v[l], ensure_ascii=False)) for k, v in werte.items()) for l in ("fr", "it", "en")}
    return html_teil, tx["lead"]["de"], js


# Startseite: Büro-Paket gut sichtbar (Lionel 28.12.2026, mit Katalog .6). Preise und Inhalt nur aus dem Katalog.
BP_TEXT = {
    "titel": {"de": "Das Büro-Paket", "fr": "Le Büro-Paket", "it": "Il Büro-Paket", "en": "The Büro-Paket"},
    "lead": {"de": "Mehrere Bausteine zu einem festen Monatspreis, günstiger als dieselben Bausteine einzeln. Alles bereitet Meyssens vor, Sie geben frei.",
             "fr": "Plusieurs modules à un prix mensuel fixe, moins cher que les mêmes modules séparément. Meyssens prépare tout, c'est vous qui validez.",
             "it": "Più moduli a un prezzo mensile fisso, meno caro degli stessi moduli presi singolarmente. Meyssens prepara tutto, Lei approva.",
             "en": "Several modules at one fixed monthly price, less than the same modules on their own. Meyssens prepares everything, you approve."},
    "pm": {"de": "pro Monat", "fr": "par mois", "it": "al mese", "en": "per month"},
    "einr": {"de": "Selber einrichten: CHF 0. Durch uns: einmalig %(e)s pro Büro-Paket, Termin nach Absprache. Monatlich kündbar.",   # Lionel 30.12.2026
             "fr": "Mise en place par vous-même : CHF 0. Par nos soins : %(e)s une fois par Büro-Paket, date à convenir. Résiliable chaque mois.",
             "it": "Configurazione da sé: CHF 0. Da parte nostra: %(e)s una tantum per Büro-Paket, data da concordare. Disdicibile ogni mese.",
             "en": "Set-up by yourself: CHF 0. By us: one-off %(e)s per Büro-Paket, date by arrangement. Cancellable monthly."},
    "knopf": {"de": "Büro-Paket wählen", "fr": "Choisir le Büro-Paket", "it": "Scegliere il Büro-Paket", "en": "Choose the Büro-Paket"},
    "preise": {"de": "Alle Preise", "fr": "Tous les prix", "it": "Tutti i prezzi", "en": "All prices"},
    "paket_basis": {"de": "Mahnwesen, Offerten nachfassen, Wartung und Service", "fr": "Gestion des rappels, relance des offres, entretien et service",
                    "it": "Gestione dei solleciti, sollecito delle offerte, manutenzione e assistenza", "en": "Payment reminders, quote follow-up, maintenance and service"},
    "paket_buero": {"de": "Dazu Anfragen, Unterlagen einfordern und Rechnungen schreiben", "fr": "En plus : demandes, demande de documents et factures",
                    "it": "In più: richieste, richiesta di documenti e fatture", "en": "Plus enquiries, document requests and invoicing"},
    "paket_gross": {"de": "Die sechs Bausteine des Büro-Pakets mit den grösseren Mengen", "fr": "Les six modules du Büro-Paket avec les quantités plus élevées",
                    "it": "I sei moduli del Büro-Paket con le quantità maggiori", "en": "The six modules of the Büro-Paket with the larger volumes"},
}

def startseite_buero():
    werte, zeilen = {}, []
    # zus 30.12.2026: v darf auch ein deutscher Text sein (Schlüssel steht schon in start-sprachen.js, z. B. s.gespraech)
    w = lambda k, v, tag="span", cls="": ((werte.__setitem__(k, v) if isinstance(v, dict) else None), '<%s%s data-i18n="%s">%s</%s>' % (tag, (' class="%s"' % cls) if cls else "", k, html.escape(v["de"] if isinstance(v, dict) else v), tag))[1]
    einr = KT.chf(einrichtung_paket_rappen())
    for b in KT.KAT["bausteine"]:
        if not b.get("paket_enthaelt") or b["status"] != "verfuegbar" or b["id"] not in BP_TEXT:
            continue
        zeilen.append('      <li class="bp-z"><b class="bp-name">%s</b>%s<span class="bp-preis"><b>%s</b> %s</span></li>'
                      % (html.escape(b["name"]), w("bp.%s" % b["id"], BP_TEXT[b["id"]], cls="bp-inhalt"), KT.chf(b["staffeln"][0]["preis_monat_rappen"]), w("bp.pm", BP_TEXT["pm"])))
    if not zeilen:
        return "", {l: "" for l in ("fr", "it", "en")}
    einr_t = {l: BP_TEXT["einr"][l] % {"e": einr} for l in BP_TEXT["einr"]}
    teil = ('<section id="buero-paket" class="bp" aria-labelledby="bp-titel">\n  <div class="bp-kopf">\n    <h2 id="bp-titel" data-i18n="bp.titel">%s</h2>\n'
            '    %s\n  </div>\n  <ul class="bp-liste">\n%s\n  </ul>\n  %s\n'
            '  <p class="bp-knopf"><a class="btn-p" href="%s">%s</a> <a class="st-mehr" href="/preise/">%s</a></p>\n</section>'
            % (html.escape(BP_TEXT["titel"]["de"]), w("bp.lead", BP_TEXT["lead"], "p"), "\n".join(zeilen), w("bp.einr", einr_t, "p", "bp-einr"),
               "#gespraech", w("s.gespraech", "Gespräch anfragen"), w("bp.preise", BP_TEXT["preise"])))   # Lionel 30.12.2026: bis zum Ok der neuen AVV keine Bestellknöpfe
    werte["bp.titel"] = BP_TEXT["titel"]
    js = {l: "\n".join("    %s: %s," % (json.dumps(k), json.dumps(v[l], ensure_ascii=False)) for k, v in werte.items()) for l in ("fr", "it", "en")}
    return teil, js

def einrichtung_paket_rappen():
    _, st = KT.einrichtung_preise()
    return st[0]["preis_rappen"]


SX_SYMBOL = {  # Kopf der Vorschaubilder je Schritt (1 Konfigurator, 2 Bestellbestätigung, Lionel 29.12.2026)
    1: '<path d="M4 6h10M4 12h10M4 18h10"/><path d="m16 5.5 1.5 1.5 3-3M16 11.5l1.5 1.5 3-3"/>',
    2: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>',
    3: '<circle cx="12" cy="12" r="3"/><path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3M5.3 5.3l2.1 2.1M16.6 16.6l2.1 2.1M5.3 18.7l2.1-2.1M16.6 7.4l2.1-2.1"/>',
    4: '<path d="M7 3h7l4 4v14H7z"/><path d="M14 3v4h4"/><path d="M10 12h5M10 16h5"/>',
}


def startseite_ablauf(root):
    # Abschnitt «So läuft es ab» der Startseite (Lionel 10.12.2026): vier Schritte auf einer Zeitlinie, die sich beim Scrollen
    # blau füllt; je Schritt ein kleines Vorschaubild. Texte: start_ablauf.json. Konfigurator-Bild: Namen aus branchen_neu,
    # Preise und Bündelrabatt aus assets/katalog.json, gerechnet wie assets/preis.js (Rundung auf 5 Rappen).
    d = json.loads((root / "start_ablauf.json").read_text(encoding="utf-8"))
    sprachen = ("de", "fr", "it", "en")
    tx = {k: {l: d["texte"][l][k] for l in sprachen} for k in d["texte"]["de"]}
    for l in sprachen:
        if set(d["texte"][l]) != set(d["texte"]["de"]):
            raise SystemExit("start_ablauf.json: Schlüssel in %s stimmen nicht mit de überein" % l)
    werte = {}

    def w(key, je, tag="span", attr=""):
        werte[key] = je
        return '<%s%s data-i18n="%s">%s</%s>' % (tag, attr, key, html.escape(je["de"]), tag)

    def k(x, tag="span", attr=""):
        return w("sx.%s" % x, tx[x], tag, attr)

    def fest(je):  # gleicher Text in allen Sprachen (Beträge), ohne Schlüssel
        return html.escape(je)

    # Konfigurator-Beispiel: kleinste Staffel je Paket, Bündelrabatt aus dem Katalog
    bn = BN.lade(root)["branchen"]
    pos = []
    for bid, slug in d["bausteine"]:
        b = KT.baustein(bid)
        if KT.bald(bid):
            raise SystemExit("start_ablauf.json: Paket %s ist nicht verfügbar" % bid)
        if bn[slug]["paket"] != bid:
            raise SystemExit("start_ablauf.json: %s hat nicht das Paket %s" % (slug, bid))
        pos.append((bid, bn[slug]["paket_name"], b["staffeln"][0]["preis_monat_rappen"]))
    zw = sum(p for _, _, p in pos)
    proz = 0
    for r in sorted(KT.KAT["buendel_rabatt"], key=lambda r: r["ab_bausteine"]):
        if len(pos) >= r["ab_bausteine"]:
            proz = r["prozent"]
    runde5 = lambda r: int((r + 2.5) // 5 * 5)
    total = runde5(zw - zw * proz / 100)
    rabatt = {l: tx["k_rabatt"][l] % {"p": proz} for l in sprachen}
    haken = BX_HAKEN
    zeilen_k = "".join(
        '            <li class="sx-z sx-z%d sx-wahl"><span class="sx-box">%s</span>%s<b>%s</b></li>\n'
        % (i, haken, w("sx.k.%s" % bid, name), fest(KT.chf(p))) for i, (bid, name, p) in enumerate(pos, 1))
    if proz:  # ab Katalog .6 ohne Bündelrabatt: keine Rabattzeile (Lionel 28.12.2026)
        zeilen_k += ('            <li class="sx-z sx-z3 sx-rabatt">%s<b>− %s</b></li>\n' % (w("sx.k_rabatt", rabatt), fest(KT.chf(zw - total))))
    zeilen_k += ('            <li class="sx-z sx-z4 sx-summe">%s<b>%s</b></li>\n' % (k("k_summe"), fest(KT.chf(total))))

    def bild(nr, inhalt, unten="bsp"):
        return ('        <figure class="sx-bild sx-bild%d">\n          <div class="sx-dok">\n'
                '            <p class="sx-dok-kopf"><span class="sx-dok-ic">%s</span>%s</p>\n%s          </div>\n'
                '          <figcaption>%s</figcaption>\n        </figure>\n'
                % (nr, bx_svg(SX_SYMBOL[nr], 15), k({1: "k_kopf", 2: "m_kopf", 3: "s3", 4: "f_kopf"}[nr], "b"), inhalt, k(unten)))

    inhalt = {  # Lionel 29.12.2026: 1 Paket wählen (Konfigurator), 2 Bestellen (Bestätigung), 3 Einrichten, 4 Freigeben
        2: ('            <dl class="sx-kopfzeilen"><div class="sx-z sx-z1"><dt>%s</dt><dd>%s</dd></div>'
            '<div class="sx-z sx-z2"><dt>%s</dt><dd>%s</dd></div></dl>\n'
            '            <p class="sx-z sx-z3 sx-nachricht">%s</p>\n'
            % (k("m_von"), k("m_von_w"), k("m_betreff"), k("m_betreff_w"), k("m_text"))),
        1: '            <ul class="sx-konf">\n%s            </ul>\n' % zeilen_k,
        3: ('            <div class="sx-optionen"><p class="sx-z sx-z1 sx-opt">%s</p><span class="sx-oder">%s</span>'
            '<p class="sx-z sx-z2 sx-opt">%s</p></div>\n' % (k("e_a"), k("e_oder"), k("e_b"))),
        4: ('            <dl class="sx-kopfzeilen"><div class="sx-z sx-z1"><dt>%s</dt><dd>%s</dd></div>'
            '<div class="sx-z sx-z2"><dt>%s</dt><dd>%s</dd></div></dl>\n'
            '            <p class="sx-z sx-z3 sx-striche" aria-hidden="true"><i></i><i></i><i></i></p>\n'
            '            <p class="sx-z sx-z4 sx-freigabe"><span class="sx-fg-knopf">%s</span>'
            '<span class="sx-fg-frei">%s %s</span></p>\n'
            % (k("f_an"), k("f_an_w"), k("f_re"), k("f_re_w"), k("f_knopf"), haken, w("sx.f_frei", tx["f_frei"]))),
    }
    schritte = "".join(
        '      <li class="sx-schritt" data-sx-nr="%d">\n'
        '        <span class="sx-nr" aria-hidden="true">%d</span>\n'
        '        <h3>%s</h3>\n'
        '        %s\n%s      </li>\n'
        % (nr, nr, k("s%d" % nr), k("t%d" % nr, "p", ' class="sx-text"'), bild(nr, inhalt[nr], "bsp_kurz" if nr in (1, 3) else "bsp"))
        for nr in (1, 2, 3, 4))
    punkte = "".join('        <li>%s%s</li>\n' % (haken, k("p%d" % i)) for i in (1, 2))   # p3 (Gemeinden) entfällt: Lionel 30.12.2026
    html_teil = (
        '  <div class="sx" data-sx>\n'
        '    <div class="sx-zeit">\n      <span class="sx-spur" aria-hidden="true"><i></i></span>\n'
        '      <ol class="sx-linie" aria-label="%s" data-i18n-aria="sx.liste">\n%s      </ol>\n    </div>\n'
        '    <div class="sx-streifen r">\n      <ul class="sx-punkte">\n%s      </ul>\n'
        '      <p class="sx-preise">%s <a href="/preise/">%s %s</a></p>\n    </div>\n'
        '    <div class="sx-knoepfe r">\n'
        '      <a href="/konfigurator/" class="btn-p">%s %s</a>\n'
        '      <a href="#gespraech" class="btn-s"><span data-i18n="s.gespraech">Gespräch vereinbaren</span></a>\n'
        '    </div>\n  </div>\n<script src="/assets/ablauf-start.js" defer></script>'
        % (html.escape(tx["liste"]["de"]), schritte, punkte, k("preise"), k("preise_link"), PFEIL, k("knopf"), PFEIL))
    werte["sx.liste"] = tx["liste"]
    js = {l: "\n".join("    %s: %s," % (json.dumps(kk), json.dumps(v[l], ensure_ascii=False)) for kk, v in werte.items()) for l in ("fr", "it", "en")}
    return html_teil, js


START_BEISPIEL = "malerei-gipserei"  # Startseite (seit 08.12.2026 Mahnwesen statt TWINT, E-70): Beispiel für Unternehmen (Mini-Beispiel aus ablaeufe.json "branchen")


def start_beispiel(daten):
    x = daten["branchen"][START_BEISPIEL]
    return ('  <div class="abl-block st-beispiel">\n    <div class="abl-text r">\n'
            '      <span class="s-label" data-i18n="s.u.titel">Für Unternehmen</span>\n'
            '      <h3 data-i18n="s.bsp.u.titel">%s</h3>\n      <p data-i18n="s.bsp.u.text">%s</p>\n'
            '      <p class="abl-mensch"><strong data-i18n="s.bsp.u.sie">Sie entscheiden:</strong> <span data-i18n="s.bsp.u.mensch">%s.</span></p>\n'
            '      <p><a href="/branchen/%s/#ablauf-beispiel" class="st-link"><span data-i18n="s.u.knopf">Beispiele ansehen</span> %s</a></p>\n'
            '    </div>\n    %s\n  </div>\n%s'
            % (html.escape(x["titel"]), html.escape(x["text"]), html.escape(x["mensch"]), START_BEISPIEL, PFEIL,
               mini_geraet(x), ABLAUF_SKRIPT))


# Abschnitt "Abläufe, die für Ihre Branche zählen" (branchen_ablaeufe.json, Grundlage: ~/ms/unternehmen/recherche_branchen.md):
# nur Abläufe mit belegtem Bedarf und mindestens mittlerer Machbarkeit; Beispieldaten erfunden und als Beispiel markiert
BA_FELDER = ("titel", "schritte", "satz", "beispiel", "daten", "freigabe")


BA_VERKAUF = ("hoch", "mittel", "niedrig")
NACH_MASS = "Idee für einen Ablauf nach Mass, nicht im Abo. Fristen überwachen Sie selbst."  # E-91 Punkt 5


def ba_karte(slug, x, ruhig=False, bewegt=False):
    fehlt = [f for f in BA_FELDER + ("id", "verkauf") if not x.get(f)]
    if fehlt or len(x["schritte"]) != 3 or x["verkauf"] not in BA_VERKAUF:
        raise SystemExit("branchen_ablaeufe.json %s: %s" % (slug, ", ".join(fehlt) or "Schritte oder verkauf ungültig"))
    eingang, arbeit, ergebnis = x["schritte"]
    fakten = [("Daten aus", x["daten"]), ("Sie geben frei", x["freigabe"])]
    if x.get("datenschutz"):
        fakten.append(("Datenschutz", x["datenschutz"]))
    return ('    <article class="auto-karte ba-karte%s r" id="ba-%s">\n      <h3>%s</h3>\n      <ol class="auto-fluss"%s aria-label="Ablauf in drei Schritten">\n'
            '        <li><span class="af-ic">%s</span><span><i>Eingang</i>%s</span></li>\n'
            '        <li><span class="af-ic">%s</span><span><i>Verarbeitung</i>%s</span></li>\n'
            '        <li class="af-ergebnis"><span class="af-ic">%s</span><span><i>Ergebnis</i>%s</span></li>\n'
            '      </ol>\n      <p>%s</p>%s\n      <p class="ba-beispiel"><span class="beispiel">Beispiel</span> %s</p>\n'
            '      <dl class="ba-fakten">\n%s\n      </dl>\n    </article>'
            % (" ba-ruhig" if ruhig else "", x["id"], html.escape(x["titel"]), ' data-anim="fluss"' if bewegt else "", SYMBOL_EINGANG, html.escape(eingang), SYMBOL_ARBEIT,
               html.escape(arbeit), SYMBOL_ERGEBNIS, html.escape(ergebnis), html.escape(x["satz"]),
               ('\n      <p class="ba-nach-mass"><strong>%s</strong></p>' % NACH_MASS) if x.get("nach_mass") else "",
               html.escape(x["beispiel"]),
               "\n".join('        <div><dt>%s</dt><dd>%s</dd></div>' % (t, html.escape(w)) for t, w in fakten)))


def branchen_ablaeufe_html(slug, daten):
    # Reihenfolge wie in den Daten (beste Chancen zuerst); Abläufe mit niedriger Verkaufbarkeit weiter unten, ohne Hervorhebung
    eintrag = daten.get(slug)
    if not eintrag:
        return ""
    vorne = [x for x in eintrag["ablaeufe"] if x.get("verkauf") != "niedrig"]
    hinten = [x for x in eintrag["ablaeufe"] if x.get("verkauf") == "niedrig"]
    # Der beste Ablauf (erste Karte) baut sich beim Scrollen Schritt für Schritt auf
    karten = "\n".join(ba_karte(slug, x, bewegt=(i == 0)) for i, x in enumerate(vorne))
    weitere = ""
    if hinten:
        weitere = ('  <div class="ba-weitere">\n    <h3 class="ba-weitere-titel r">Weitere Abläufe</h3>\n  <div class="ba-karten">\n%s\n  </div>\n  </div>\n'
                   % "\n".join(ba_karte(slug, x, ruhig=True) for x in hinten))
    quellen = "\n".join('      <li><a href="%s" rel="noopener">%s</a></li>' % (html.escape(q["url"]), html.escape(q["titel"]))
                        for q in eintrag["quellen"])
    if not all(q["url"].startswith("https://") for q in eintrag["quellen"]):
        raise SystemExit("branchen_ablaeufe.json %s: Quellen nur mit https" % slug)
    return ('<section id="branchen-ablaeufe">\n  <div class="kopf-mitte r">\n    <span class="s-label">Automatisierung</span>\n'
            '    <h2>Abläufe, die für Ihre Branche zählen</h2>\n'
            '    <p class="s-lead">Mehrstufige Abläufe, die Büroarbeit als Entwurf vorbereiten. Sie geben frei. '
            'Alle Beispiele zeigen erfundene Daten.</p>\n  </div>\n  <div class="ba-karten">\n%s\n  </div>\n%s'
            '  <details class="u-mehr r ba-quellen">\n    <summary>Worauf diese Auswahl beruht</summary>\n'
            '    <p class="u-mehr-text">Öffentliche Quellen zu wiederkehrenden Abläufen in Ihrer Branche, geprüft am %s. '
            'Ob eine Anbindung möglich ist, hängt von Ihren Programmen ab; wir prüfen das vor einer Zusage.</p>\n'
            '    <ul>\n%s\n    </ul>\n  </details>\n</section>\n'
            % (karten, weitere, datum_ch(eintrag["geprueft"]), quellen))


def startseite_karten(daten, branchen_namen, anzahl=8, i18n=False):
    # Karten mit den besten Abläufen je Branche (Liste "startseite" in branchen_ablaeufe.json, genau acht Einträge):
    # alle acht auf /unternehmen/, die ersten vier auf der Startseite (dort mit Übersetzungsschlüsseln für FR/IT/EN)
    if len(daten["startseite"]) != 8:
        raise SystemExit("branchen_ablaeufe.json startseite: genau 8 Einträge")
    karten = []
    for eintrag in daten["startseite"][:anzahl]:
        slug, ident = eintrag.split(":")
        x = next((a for a in daten[slug]["ablaeufe"] if a["id"] == ident), None)
        if not x:
            raise SystemExit("branchen_ablaeufe.json startseite: %s fehlt" % eintrag)
        eingang, arbeit, ergebnis = x["schritte"]
        k = (lambda teil: ' data-i18n="k.%s.%s"' % (slug, teil)) if i18n else (lambda teil: "")
        karten.append(
            '    <a class="auto-karte r" href="/branchen/%s/#ba-%s">\n      <span class="auto-nr"%s>%s</span>\n'
            '      <h3%s>%s</h3>\n      <ol class="auto-fluss" aria-hidden="true">\n'
            '        <li><span class="af-ic">%s</span><span><i%s>Eingang</i><span%s>%s</span></span></li>\n'
            '        <li><span class="af-ic">%s</span><span><i%s>Verarbeitung</i><span%s>%s</span></span></li>\n'
            '        <li class="af-ergebnis"><span class="af-ic">%s</span><span><i%s>Ergebnis</i><span%s>%s</span></span></li>\n'
            '      </ol>\n%s      <span class="way-go"><span%s>Zum Ablauf</span> %s</span>\n    </a>'
            % (slug, ident, k("branche"), html.escape(branchen_namen[slug]), k("titel"), html.escape(x["titel"]),
               SYMBOL_EINGANG, (' data-i18n="k.eingang"' if i18n else ""), k("s1"), html.escape(eingang),
               SYMBOL_ARBEIT, (' data-i18n="k.verarbeitung"' if i18n else ""), k("s2"), html.escape(arbeit),
               SYMBOL_ERGEBNIS, (' data-i18n="k.ergebnis"' if i18n else ""), k("s3"), html.escape(ergebnis),
               ('      <span class="ba-nach-mass"%s>%s</span>\n' % (' data-i18n="k.nach_mass"' if i18n else "", NACH_MASS)) if x.get("nach_mass") else "",
               (' data-i18n="k.zum"' if i18n else ""), PFEIL))
    return '  <div class="auto-karten">\n%s\n  </div>' % "\n".join(karten)


def datum_ch(iso):
    j, m, t = iso.split("-")
    return "%s.%s.%s" % (t, m, j)


def ablaeufe_ld(daten, url):
    # ItemList der sechs Pakete als Service (ohne Preise und Bewertungen)
    return {"@type": "ItemList", "@id": url + "#ablaeufe", "name": "Automatisierungen und Schnittstellen",
            "itemListElement": [{"@type": "ListItem", "position": i, "item": {
                "@type": "Service", "@id": url + "#ablauf-" + x["id"], "name": x["titel"], "description": x["text"],
                "url": url + "#ablauf-" + x["id"], "provider": {"@id": DOMAIN + "/#org"}, "areaServed": SCHWEIZ,
                "availableLanguage": "de-CH", "serviceType": "Automatisierung von Büroabläufen"}}
                for i, x in enumerate([y for y in daten["unternehmen"] if not y.get("ausgeblendet")], 1)]}


def ablauf_beispiel(slug, daten, nach_slug):
    # Mini-Beispiel auf der Branchenseite: drei Schritte und die Freigabe durch einen Menschen
    x = daten["branchen"].get(slug)
    if not x:
        return ""
    links = ['<li><a href="/unternehmen/#ablaeufe">Alle Automatisierungen und Schnittstellen %s</a></li>' % PFEIL]
    if x.get("baustein"):
        p = nach_slug[x["baustein"]]
        links.append('<li><a href="/produkte/%s/">Zum Ablauf %s %s</a></li>' % (p["slug"], html.escape(p["name"]), PFEIL))
    return ('<section id="ablauf-beispiel" class="abl-mini-abschnitt">\n  <div class="abl-block">\n    <div class="abl-text r">\n'
            '      <span class="s-label">Automatisierung</span>\n      <h2>Beispiel: %s</h2>\n      <p>%s</p>\n'
            '      <p class="abl-mensch"><strong>Sie entscheiden:</strong> %s.</p>\n'
            '      <p class="abl-aktion"><a class="btn-p" href="#anfrage" data-thema="%s: %s">Unverbindliches Gespräch per Mail anfragen %s</a></p>\n'
            '      <p class="abl-klein-text">%s</p>\n      <ul class="abl-links">\n        %s\n      </ul>\n    </div>\n'
            '    %s\n  </div>\n</section>\n%s\n'
            % (html.escape(x["titel"]), html.escape(x["text"]), html.escape(x["mensch"]), PROZESS_CHECK, html.escape(x["titel"]),
               PFEIL, PREIS_ABLAUF, "\n        ".join(links), mini_geraet(x), ABLAUF_SKRIPT))


def mini_geraet(x):
    # Animiertes Mini-Beispiel: drei Schritte und die Freigabe durch einen Menschen
    teile, text = [], []
    for i, s in enumerate(x["schritte"], 1):
        if i > 1:
            teile.append('<i class="abl-pfeil" data-ab="%d"></i>' % i)
        teile.append('<div class="abl-karte" data-ab="%d"><span class="abl-klein">%s</span><b>%s</b>%s</div>'
                     % (i, html.escape(s["label"]), html.escape(s["titel"]),
                        "".join('<span class="abl-zeile"><i>%s</i><i>%s</i></span>' % (html.escape(k), html.escape(v))
                                for k, v in s["zeilen"])))
        text.append("%d. %s: %s (%s)." % (i, s["label"], s["titel"], "; ".join("%s %s" % (k, v) for k, v in s["zeilen"])))
    n = len(x["schritte"]) + 1
    teile.append('<span class="abl-freigabe abl-breit" data-ab="%d">%s</span>' % (n, html.escape(x["mensch"])))
    text.append("%d. %s." % (n, x["mensch"]))
    return ablauf_geraet(x["titel"], "\n".join(teile), "abl-mini", " ".join(text))


def ansicht(ansichten, p):
    # Demo verfügbar: interaktive Demo, sonst statische Beispielansicht
    demo_teil = teil(ansichten, "demo-" + p["slug"])
    inhalt = demo_teil or teil(ansichten, "ansicht-" + p["slug"])
    if not inhalt:
        raise SystemExit("ansichten.html: weder demo-%s noch ansicht-%s" % (p["slug"], p["slug"]))
    return geraet(html.escape(p["name"]), inhalt, "Beispiel" if demo_teil else "Beispielansicht"), bool(demo_teil)


# Startseite, Abschnitt "Auch für Vereine": allgemeine Produkte mit kurzem Vereinstext (Name, Status und Link aus produkte.json)
VEREINE_START = [
    ("umfragen-abstimmungen", "Mitgliederbefragung, Terminabfrage oder Abstimmung zwischen zwei Versammlungen, per Link."),
    ("newsletter", "Mitglieder und Gönner informieren, mit Anmeldung über einen Bestätigungslink."),
    ("website-fuer-vereine", "Vereinswebsite mit Anlässen, Neuigkeiten und Kontakt, die der Vorstand selbst pflegt."),
    ("website-chatbot", "Beantwortet häufige Fragen auf Ihrer Website anhand Ihrer eigenen Inhalte."),
]


def start_vereine(produkte, vereins_links=()):
    nach = {p["slug"]: p for p in produkte}
    karten = []
    for slug, text in VEREINE_START:
        p = nach[slug]
        karten.append('    <a href="/produkte/%s/" class="feat tile">\n      <span class="status-chip">%s</span>\n      <h3>%s</h3>\n      <p>%s</p>\n'
                      '      <span class="way-go">Zum Produkt %s</span>\n    </a>'
                      % (slug, html.escape(STUFEN[p["status"]]["badge"]), html.escape(p["name"]), html.escape(text), PFEIL))
    links = ""
    if vereins_links:
        links = ('\n<p class="vereine-links r">Ratgeber für Vereine: %s</p>'
                 % " · ".join('<a href="%s">%s</a>' % (u, html.escape(n)) for u, n in vereins_links))
    return '<div class="feat-grid vier r">\n%s\n</div>%s' % ("\n".join(karten), links)


def scrolly(ansichten, liste, mehr=False):
    # Sticky-Abschnitt: links der Text (bleibt stehen), rechts wechselt die Ansicht im Gerätefenster.
    # mehr=True: zusätzlich der Link "Mehr erfahren" auf die Produktseite (Unternehmen-Seite)
    schritte = []
    for i, p in enumerate(liste, 1):
        bild, _ = ansicht(ansichten, p)
        links = ('      <a class="mehr" href="/produkte/%s/">Mehr erfahren %s</a>\n' % (p["slug"], PFEIL)) if mehr else ""
        schritte.append('  <div class="schritt%s">\n'
                        '    <div class="schritt-text">\n'
                        '      <span class="schritt-nr">%02d / %02d</span>\n'
                        '      <span class="status-chip">%s</span>\n'
                        '      <h3><a href="/produkte/%s/">%s</a></h3>\n'
                        '      <p>%s</p>\n'
                        '%s'
                        '      <a class="mehr" href="/produkte/%s/#anfrage">%s %s</a>\n'
                        '    </div>\n'
                        '    <div class="schritt-bild" style="--z:%d">\n%s\n    </div>\n'
                        '  </div>' % (" aktiv" if i == 1 else "", i, len(liste), html.escape(STUFEN[p["status"]]["badge"]),
                                      p["slug"], html.escape(p["name"]), html.escape(p["kurzbeschreibung"]), links,
                                      p["slug"], STUFEN[p["status"]]["knopf"], PFEIL, i, bild))
    # Klasse "an" sofort setzen, nicht erst in demos.js (defer), sonst springt das Layout nach dem ersten Rendern
    return ('<div class="scrolly" data-scrolly style="--n:%d">\n'
            '<script>if("IntersectionObserver" in window)document.currentScript.parentNode.classList.add("an")</script>\n'
            '%s\n</div>') % (len(liste), "\n".join(schritte))


def vorschau(ansichten, p):
    # Verkleinerte, nicht bedienbare Beispielansicht für Angebotskarten (Branchenseiten): Knöpfe, Links und
    # Eingabefelder werden zu reinem Text, data-Attribute entfallen, damit assets/demos.js nichts daran bindet
    inhalt = teil(ansichten, "demo-" + p["slug"]) or teil(ansichten, "ansicht-" + p["slug"])
    if not inhalt:
        return ""
    inhalt = re.sub(r'<dl class="chat-antworten">.*?</dl>|<p class="(?:demo-hinweis|sr-only)[^"]*"[^>]*>.*?</p>|<p class="umfrage-stand".*?</p>', "", inhalt, flags=re.S)
    inhalt = inhalt.replace('class="umfrage"', 'class="umfrage abgestimmt"')
    inhalt = re.sub(r'<input\b[^>]*>', '<i class="vorschau-wahl"></i>', inhalt)
    def als_text(m):
        klasse = re.search(r'class="([^"]*)"', m.group(1))
        return '<span class="%s">' % (klasse.group(1) if klasse else "vorschau-knopf")
    inhalt = re.sub(r'<(?:button|a)\b([^>]*)>', als_text, inhalt)
    inhalt = re.sub(r'</(button|a)>', '</span>', inhalt)
    inhalt = re.sub(r'\s(?:data-[a-z-]+|aria-[a-z]+|role|name|value|type)(?:="[^"]*")?', "", inhalt)
    return ('      <div class="angebot-vorschau" aria-hidden="true" inert><div class="angebot-vorschau-flaeche">\n%s\n'
            '      </div></div>\n' % inhalt.strip())


def anfrage_formular(seite, org_label, i18n, org_leer=None):
    # Anfrageformular "Anfrage senden" (Gemeinden- und Unternehmen-Seite). Mit JavaScript sendet assets/anfrage.js an
    # ANFRAGE_ZIEL und öffnet nur bei einem Fehler ein E-Mail (mailto-Rückfall nur im Skript, nicht im action:
    # Chrome wertet ein mailto-action als unsichere Anfrage). Ohne JavaScript geht das Formular direkt an FORMULAR_ZIEL.
    # i18n: data-i18n-Schlüssel für die Gemeinden-Seite
    def k(schluessel):
        return ' data-i18n="%s"' % schluessel if i18n else ""
    pfeil = ('<svg width="14" height="14" viewBox="0 0 14 14" fill="none" aria-hidden="true"><path d="M2 7h10M8 3l4 4-4 4" '
             'stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>')
    stern = ' <span class="anfrage-stern" aria-hidden="true">*</span>'
    def feld(name, label, schluessel, typ, auto):
        return ('    <div class="fgrp"><label class="flabel" for="anf-%s"><span%s>%s</span>%s</label>'
                '<input class="finput" id="anf-%s" name="%s" type="%s" autocomplete="%s" required aria-describedby="anf-%s-fehler">'
                '<p class="ffehler" id="anf-%s-fehler" hidden></p></div>\n'
                % (name, k(schluessel), label, stern, name, name, typ, auto, name, name))
    einw = ('Ich bin einverstanden, dass Meyssens meine Angaben zur Bearbeitung dieser Anfrage verarbeitet. Mehr dazu in der '
            '<a href="/datenschutz/">Datenschutzerklärung</a>.')
    return ('<div class="anfrage" id="anfrage">\n'
            '  <form class="anfrage-form" data-anfrage action="%s" method="post" novalidate aria-labelledby="anfrage-titel">\n'
            '    <h3 class="anfrage-titel" id="anfrage-titel"%s>Anfrage senden</h3>\n'
            '    <p class="anfrage-hinweis"%s>Felder mit * sind Pflichtfelder.</p>\n'
            '    <input type="hidden" name="_subject" value="Anfrage über meyssens.ch (%s)">\n'
            '    <input type="hidden" name="seite" value="%s">\n'
            '%s%s%s'
            '    <div class="fgrp"><label class="flabel" for="anf-thema"><span%s>Thema oder Anliegen (optional)</span></label>'
            '<textarea class="ftextarea" id="anf-thema" name="thema"></textarea></div>\n'
            '    <div class="anfrage-hp" aria-hidden="true"><label for="anf-hp">Dieses Feld bitte leer lassen</label>'
            '<input id="anf-hp" type="text" name="_gotcha" tabindex="-1" autocomplete="off"></div>\n'
            '    <div class="fgrp anfrage-einw"><input type="checkbox" id="anf-einwilligung" name="einwilligung" value="ja" required '
            'aria-describedby="anf-einwilligung-fehler"><label for="anf-einwilligung"%s>%s%s</label>'
            '<p class="ffehler" id="anf-einwilligung-fehler" hidden></p></div>\n'
            '    <button type="submit" class="btn-p anfrage-senden"><span%s>Anfrage senden</span> %s</button>\n'
            '    <p class="anfrage-status" role="status" aria-live="polite"></p>\n'
            '  </form>\n'
            '  <div class="anfrage-dank" tabindex="-1" hidden><h3></h3><p></p></div>\n'
            '</div>' % (FORMULAR_ZIEL, k("anf.titel"), k("anf.pflicht"), seite, seite,
                        feld("organisation", org_label, "anf.org", "text", "organization").replace(
            'name="organisation"', 'name="organisation" data-leer="%s"' % org_leer if org_leer else 'name="organisation"'),
                        feld("name", "Name", "anf.name", "text", "name"),
                        feld("email", "E-Mail", "anf.email", "email", "email"),
                        k("anf.thema"), ' data-i18n-html="anf.einw"' if i18n else "", einw, "" if i18n else "",
                        k("anf.senden"), pfeil))


def angebot(p, ansichten=None):
    # Angebotskarte im Gerätefenster-Stil (Branchen- und Ratgeberseiten): gleiche Texte und Links wie die Kachel,
    # dazu der Weg zur Beispielansicht und zur Anfrage; mit ansichten zusätzlich eine verkleinerte Beispielansicht
    stufe = dict(STUFEN[p["status"]])
    ziel = "/produkte/%s/#anfrage" % p["slug"]
    if p["slug"] in KARTE_STAND:
        k = KARTE_STAND[p["slug"]]
        stufe.update(badge=k[0], knopf=k[1])
        ziel = k[2] or ziel
    karte = ('    <article class="angebot-karte r">\n'
            '      <div class="geraet-leiste"><i aria-hidden="true"></i><i aria-hidden="true"></i><i aria-hidden="true"></i>'
            '<span class="geraet-titel">%s</span></div>\n'
            '      <div class="angebot-inhalt">\n'
            '        <span class="status-chip">%s</span>\n'
            '        <h3><a href="/produkte/%s/">%s</a></h3>\n'
            '        <p>%s</p>\n'
            '        <div class="angebot-links"><a class="mehr" href="/produkte/%s/">Mehr erfahren %s</a>'
            '<a class="mehr" href="/produkte/%s/#ansicht">%s %s</a>'
            '<a class="mehr" href="%s">%s %s</a></div>\n'
            '      </div>\n'
            '    </article>' % (html.escape(p["name"]), html.escape(stufe["badge"]), p["slug"], html.escape(p["name"]),
                               html.escape(p["kurzbeschreibung"]), p["slug"], PFEIL, p["slug"],
                               "Beispiel ausprobieren" if p["status"] == "Demo verfügbar" and not ist_baustein(p) else "Beispielansicht", PFEIL,
                               ziel, stufe["knopf"], PFEIL))
    if ansichten:
        bild = vorschau(ansichten, p)
        if bild:
            karte = karte.replace('</span></div>\n', '</span><span class="beispiel">%s</span></div>\n'
                                  % ("Beispiel" if p["status"] == "Demo verfügbar" else "Beispielansicht"), 1)
            karte = karte.replace('      <div class="angebot-inhalt">', bild + '      <div class="angebot-inhalt">', 1)
    return karte


def inhaltsverzeichnis(inhalt, mit_automatisierung=False):
    # Sprungmarken aus den Zwischentiteln des Langtexts (h2 mit id) und zu den Abschnitten danach
    ziele = re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', inhalt)
    if len(ziele) != len(re.findall(r"<h2\b", inhalt)):
        raise SystemExit("Langtext: jede h2 braucht eine id für das Inhaltsverzeichnis")
    weitere = ((("automatisierung", "Was sich automatisieren lässt"),) if mit_automatisierung else ()) + (
               ("fragen", "Häufige Fragen"), ("weiterlesen", "Passend zum Thema"), ("angebot", "Was Meyssens dazu anbietet"),
               ("quellen", "Quellen und Hinweis"), ("anfrage", "Anfrage"))
    return ('<nav class="toc" aria-label="Inhalt dieser Seite">\n'
            '      <p class="toc-titel">Inhalt</p>\n'
            '      <ol>\n%s\n      </ol>\n'
            '      <ul class="toc-mehr">\n%s\n      </ul>\n'
            '    </nav>' % ("\n".join('        <li><a href="#%s">%s</a></li>' % z for z in ziele),
                          "\n".join('        <li><a href="#%s">%s</a></li>' % z for z in weitere)))


def produkt_ansicht(ansichten, p):
    bild, interaktiv = ansicht(ansichten, p)
    # Korrektur mail 30.12.2026 (A16): Newsletter und Mail-Assistent nicht «individuell auf Anfrage» (Katalog/Pakete)
    stand = PRODUKT_STAND.get(p["slug"]) or ("Wir richten es individuell auf Anfrage ein." if p["status"] == "Individuell auf Anfrage"
             else "Für das Produkt gibt es eine Demo mit erfundenen Daten.")
    hinweis = ("Interaktives Beispiel mit erfundenen Inhalten. %s" % stand if interaktiv else
               "Beispielansicht, wie das Produkt aussehen könnte. %s" % stand)
    return '<div class="r">\n%s\n</div>\n<p class="ansicht-hinweis">%s</p>' % (bild, hinweis)


# Automatisierungs-Abläufe (produkte.json mit Feld "branche")
BAUSTEIN_FELDER = ("branche", "mensch", "aufwand", "daten", "quellen", "geprueft")
AUFWAND = ("klein", "klein bis mittel", "mittel", "mittel bis gross", "gross")
REGEL = ("Sie geben frei.",
         "Jeder Ablauf bereitet vor: Entwürfe, Listen und Hinweise. Was Ihren Betrieb verlässt, geben Sie frei.")
# Kein Serverstandort (Entscheid nach dem Umzug, SaaS-Branch 07.12.2026)
BEDINGUNGEN = ("Vertrag zur Auftragsbearbeitung, bevor echte Daten verarbeitet werden",
               "Datenminimierung: nur die Angaben, die der Ablauf wirklich braucht")
KETTE_ART = {"baustein": "Läuft automatisch, als Entwurf", "mensch": "Mensch entscheidet", "spaeter": "Später geplant",
             "vorhanden": "Ihre Software"}
# Possessivpronomen für den Anfrage-Knopf: "für mein Büro", "für meinen Betrieb", sonst "für meine Praxis"
MEIN = {"Büro": "mein", "Betrieb": "meinen"}
AUTO_WORTE = (450, 1300)  # 3 bis 4 Ablaufkarten mit Formular, Ablauf-Kette und Demo
BAUSTEIN_WORTE = (450, 1000)


def ist_baustein(p):
    return bool(p.get("branche"))


def a_bausteine(artikel, branchen=()):
    # Alle Abläufe, die auf einer Branchenseite stehen: Abschnitt "Was sich automatisieren lässt" der Langtext-Branchen
    # oder Feld "bausteine" der Branchen ohne Langtext
    return ({s for a in artikel for s in a.get("automatisierung", {}).get("bausteine", [])} |
            {s for b in branchen for s in b.get("bausteine", [])})


def qa_liste(faq):
    return "\n".join('    <div class="qa">\n      <h3>%s</h3>\n      <p>%s</p>\n    </div>'
                     % (html.escape(q["frage"]), html.escape(q["antwort"])) for q in faq)


def faq_ld(faq):
    return {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q["frage"],
            "acceptedAnswer": {"@type": "Answer", "text": q["antwort"]}} for q in faq]}


def link_kachel(url, chip, titel, text, knopf):
    return ('    <a href="%s" class="feat tile">\n%s      <h3>%s</h3>\n      <p>%s</p>\n      <span class="way-go">%s %s</span>\n    </a>'
            % (url, '      <span class="status-chip">%s</span>\n' % html.escape(chip) if chip else "", html.escape(titel),
               html.escape(text), knopf, PFEIL))


def anfang(text, mindestens=90):
    # Erste Sätze eines Texts, bis mindestens die angegebene Länge erreicht ist (für die Ablaufkarten)
    out = ""
    for s in re.split(r"(?<=[.!?])\s+", text):
        out = (out + " " + s).strip()
        if len(out) >= mindestens:
            break
    return out


def aufwand(p):
    return "Aufwand %s, Einschätzung" % p["aufwand"]


def ohne_automatisierung(text):
    # Langtext-Wortzahl ohne die Abschnitte "Was sich automatisieren lässt" und "Abläufe, die für Ihre Branche zählen"
    # (werden getrennt gezählt bzw. sind Karten, kein Langtext)
    text = re.sub(r'<section id="branchen-ablaeufe".*?</section>', " ", text, flags=re.S)
    return re.sub(r'<section id="automatisierung".*?</section>', " ", text, flags=re.S)


def baustein_formular(p, branche, formular_ziel, einwilligung):
    # Eigenes Anfrage-Formular pro Ablauf, aufklappbar in der Ablaufkarte der Branchenseite
    s, e = p["slug"], html.escape(p["name"])
    feld = ('<div class="fgrp"><label class="flabel" for="%s-%s">%s</label>'
            '<input class="finput" type="%s" id="%s-%s" name="%s" required></div>')
    return ('      <details class="baustein-anfrage">\n'
            '        <summary>Diesen Ablauf anfragen</summary>\n'
            '        <form action="%s" method="POST">\n'
            '          <input type="hidden" name="_subject" value="Ablaufanfrage über meyssens.ch: %s (%s)">\n'
            '          <input type="hidden" name="branche" value="%s">\n'
            '          <div class="frow">%s%s</div>\n'
            '          %s\n          %s\n'
            '          <div class="fgrp"><label class="flabel" for="%s-baustein">Ablauf</label>'
            '<input class="finput" type="text" id="%s-baustein" name="baustein" value="%s" readonly></div>\n'
            '          %s\n'
            '          <button type="submit" class="btn-p"><span>%s</span> %s</button>\n'
            '          <p role="status" aria-live="polite"></p>\n'
            '        </form>\n'
            '      </details>' % (formular_ziel, e, html.escape(branche), html.escape(branche),
                                 feld % (s, "vorname", "Vorname", "text", s, "vorname", "vorname"),
                                 feld % (s, "nachname", "Nachname", "text", s, "nachname", "nachname"),
                                 feld % (s, "organisation", "Praxis, Verwaltung, Büro oder Betrieb", "text", s, "organisation", "organisation"),
                                 feld % (s, "email", "E-Mail", "email", s, "email", "email"),
                                 s, s, e, einwilligung, STUFEN[p["status"]]["knopf"], PFEIL))


def baustein_karte(p, branche, formular_ziel, einwilligung):
    daten = ('      <p class="baustein-daten"><strong>Personendaten:</strong> nur mit Vertrag zur Auftragsbearbeitung '
             'und Datenminimierung.</p>\n') if p["personendaten"] else ""
    return ('    <article class="baustein-karte r">\n'
            '      <div class="baustein-kopf"><span class="status-chip">%s</span><span class="baustein-aufwand">%s</span></div>\n'
            '      <h3><a href="/produkte/%s/">%s</a></h3>\n'
            '      <dl class="baustein-teile">\n'
            '        <div><dt>Heute von Hand</dt><dd>%s</dd></div>\n'
            '        <div><dt>Das übernimmt der Ablauf</dt><dd>%s</dd></div>\n'
            '        <div><dt>Das entscheidet der Mensch</dt><dd>%s</dd></div>\n'
            '      </dl>\n'
            '%s'
            '      <a class="mehr" href="/produkte/%s/">Mehr erfahren %s</a>\n'
            '%s\n'
            '    </article>' % (html.escape(STUFEN[p["status"]]["badge"]), html.escape(aufwand(p)), p["slug"],
                               html.escape(p["name"]), html.escape(anfang(p["problem"])), html.escape(anfang(p["loesung"])),
                               html.escape(anfang(p["mensch"])), daten, p["slug"], PFEIL,
                               baustein_formular(p, branche, formular_ziel, einwilligung)))


# Symbole der Ablauf-Schritte (inline SVG, 24er-Raster)
KETTE_SYMBOL = {
    "baustein": '<path d="M13 3 5 13.5h6L10 21l8-10.5h-6z"/>',
    "mensch": '<circle cx="12" cy="8" r="3.6"/><path d="M5 20c.6-3.8 3.4-6 7-6s6.4 2.2 7 6"/>',
    "spaeter": '<circle cx="12" cy="12" r="7.5"/><path d="M12 8v4.2l2.8 1.8"/>',
    "vorhanden": '<rect x="4" y="5" width="16" height="12" rx="2"/><path d="M9 20.5h6"/>',
}


def kette_teile(k, nach_slug, karten=None):
    # Schritte und Legende einer Ablauf-Kette.
    # Schritte: {titel, art, seite (Ablaufseite oder null), beispiel (1 Satz), hinweis (optional)}
    # karten: {nr: name} der Ablaufkarten auf derselben Seite; ein Schritt mit "karte" verweist auf die Karte
    schritte, arten = [], []
    for i, st in enumerate(k["schritte"], 1):
        art, seite, nr = st["art"], st.get("seite"), st.get("karte")
        if art not in KETTE_ART:
            raise SystemExit("Kette %s: unbekannte Art %s" % (k["titel"], art))
        if nr is not None and (seite or nr not in (karten or {})):
            raise SystemExit("Kette %s: Schritt %s mit Seite und Karte oder unbekannter Karte" % (k["titel"], st["titel"]))
        if art == "baustein" and not seite and nr is None:
            raise SystemExit("Kette %s: Schritt %s ohne Ablaufseite" % (k["titel"], st["titel"]))
        if seite and seite not in nach_slug:
            raise SystemExit("Kette %s: unbekannter Ablauf %s" % (k["titel"], seite))
        if len(re.findall(r"[.!?](\s|$)", st["beispiel"])) != 1:
            raise SystemExit("Kette %s: Beispiel zu %s ist nicht genau ein Satz" % (k["titel"], st["titel"]))
        if art not in arten:
            arten.append(art)
        if seite:
            link = '<a class="ablauf-link" href="/produkte/%s/">Zum Ablauf: %s %s</a>' % (
                seite, html.escape(nach_slug[seite]["name"]), PFEIL)
        elif nr is not None:
            link = '<a class="ablauf-link" href="#baustein-%d">Zum Ablauf %d: %s %s</a>' % (
                nr, nr, html.escape(karten[nr]), PFEIL)
        else:
            link = ('<a class="ablauf-link" href="#ablauf-anfrage" data-schritt="%s">Noch kein eigener Ablauf: '
                    'Interesse melden %s</a>' % (html.escape(st["titel"]), PFEIL))
        hinweis = '<p class="ablauf-hinweis">%s</p>' % html.escape(st["hinweis"]) if st.get("hinweis") else ""
        schritte.append(
            '      <li class="ablauf-schritt %s">\n'
            '        <span class="ablauf-marke" aria-hidden="true"><svg viewBox="0 0 24 24">%s</svg></span>\n'
            '        <svg class="ablauf-linie" aria-hidden="true" viewBox="0 0 2 10" preserveAspectRatio="none">'
            '<line x1="1" y1="0" x2="1" y2="10" vector-effect="non-scaling-stroke"/></svg>\n'
            '        <div class="ablauf-karte">\n'
            '          <span class="ablauf-art">%s</span>\n'
            '          <h4><span class="ablauf-nr">%d</span> %s</h4>\n'
            '          <p>%s</p>%s\n'
            '          %s\n'
            '        </div>\n'
            '      </li>' % (art, KETTE_SYMBOL[art], KETTE_ART[art], i, html.escape(st["titel"]),
                             html.escape(st["beispiel"]), hinweis, link))
    legende = "".join('<li class="%s"><span class="ablauf-punkt" aria-hidden="true"></span>%s</li>' % (art, KETTE_ART[art])
                      for art in arten)
    return schritte, legende


def kette_bild(k, branche, slug):
    # Ablauf als teilbares Bild (bilder.py), Alt-Text mit allen Schritten
    bild = ""
    datei = ROOT / "assets" / "ablauf" / ("%s.png" % slug)
    if slug and datei.is_file():
        breite, hoehe = png_masse(datei)
        alt = "Ablauf %s für %s als Grafik: %s." % (k["titel"], branche, "; ".join(
            "%d. %s (%s)" % (i, st["titel"], KETTE_ART[st["art"]]) for i, st in enumerate(k["schritte"], 1)))
        bild = ('    <figure class="ablauf-bild">\n'
                '      <img src="/assets/ablauf/%s.png" width="%d" height="%d" loading="lazy" decoding="async" alt="%s">\n'
                '      <figcaption>Der Ablauf als Bild zum Teilen: <a href="/assets/ablauf/%s.png" download>Grafik «%s» herunterladen (PNG)</a></figcaption>\n'
                '    </figure>\n' % (slug, breite, hoehe, html.escape(alt), slug, html.escape(k["titel"])))
    return bild


def kette(k, nach_slug, branche, formular_ziel, einwilligung, slug=None):
    # Ablauf-Kette als Scroll-Animation: ohne JS eine lesbare Liste, mit JS (demos.js) erscheint Schritt für Schritt.
    schritte, legende = kette_teile(k, nach_slug)
    knopf = "Diesen Ablauf für %s %s anfragen" % (MEIN.get(k["betrieb"], "meine"), k["betrieb"])
    bild = kette_bild(k, branche, slug)
    wert = "%s (%s)" % (k["titel"], branche)
    return ('  <div class="ablauf" id="ablauf" data-ablauf>\n'
            '    <script>if("IntersectionObserver" in window&&!matchMedia("(prefers-reduced-motion: reduce)").matches)'
            'document.currentScript.parentNode.classList.add("bewegt")</script>\n'
            '    <div class="ablauf-kopf">\n'
            '      <h3>Ablauf: %s</h3>\n'
            '      <p>%s</p>\n'
            '      <ul class="ablauf-legende" aria-label="Legende">%s</ul>\n'
            '    </div>\n'
            '    <ol class="ablauf-liste">\n%s\n    </ol>\n'
            '    <div class="ablauf-ende">\n'
            '      <span class="ablauf-marke" aria-hidden="true"><svg viewBox="0 0 24 24"><path pathLength="1" d="m6 12.5 4 4 8-9"/></svg></span>\n'
            '      <div class="ablauf-ziel">\n'
            '        <p class="ablauf-ziel-text">%s</p>\n'
            '        <a class="btn-p ablauf-cta" href="#ablauf-anfrage"><span>%s</span> %s</a>\n'
            '        <p class="ablauf-mikro">Wir richten die Abläufe individuell für Ihren Betrieb ein. Die Anfrage ist unverbindlich, wir antworten per E-Mail.</p>\n'
            '      </div>\n'
            '    </div>\n'
            '    <p class="kette-legende">Die Verknüpfung ist eine Einschätzung aus unserer Recherche, kein erprobter Ablauf.</p>\n'
            '%s'
            '    <form class="ablauf-form" id="ablauf-anfrage" action="%s" method="POST">\n'
            '      <h4>%s</h4>\n'
            '      <input type="hidden" name="_subject" value="Ablauf-Anfrage über meyssens.ch: %s">\n'
            '      <input type="hidden" name="branche" value="%s">\n'
            '      <div class="fgrp"><label class="flabel" for="ab-ablauf">Ablauf</label>'
            '<input class="finput" type="text" id="ab-ablauf" name="ablauf" value="%s" readonly></div>\n'
            '      <div class="frow"><div class="fgrp"><label class="flabel" for="ab-name">Name</label>'
            '<input class="finput" type="text" id="ab-name" name="name" autocomplete="name" required></div>'
            '<div class="fgrp"><label class="flabel" for="ab-email">E-Mail</label>'
            '<input class="finput" type="email" id="ab-email" name="email" autocomplete="email" required></div></div>\n'
            '      <div class="fgrp"><label class="flabel" for="ab-nachricht">Nachricht (optional)</label>'
            '<textarea class="ftextarea" id="ab-nachricht" name="nachricht" rows="3" '
            'placeholder="Zum Beispiel: welche Software Sie heute nutzen"></textarea></div>\n'
            '      %s\n'
            '      <button type="submit" class="btn-p"><span>Ablauf anfragen</span> %s</button>\n'
            '      <p role="status" aria-live="polite"></p>\n'
            '    </form>\n'
            '  </div>\n'
            '  <a class="anfrage-fest" href="#ablauf-anfrage" data-anfrage-fest hidden>Ablauf anfragen %s</a>'
            % (html.escape(k["titel"]), html.escape(k["text"]), legende, "\n".join(schritte),
               html.escape(k["abschluss"]), html.escape(knopf), PFEIL, bild,
               formular_ziel, html.escape(knopf), html.escape(wert), html.escape(branche), html.escape(wert),
               einwilligung.replace('id="', 'id="ab-').replace('for="', 'for="ab-'), PFEIL, PFEIL))


def stand_bausteine(slugs, nach_slug, alle):
    # Satz zum Stand der Abläufe einer Seite, aus produkte.json: mit Demo namentlich, die übrigen auf Anfrage
    pilot = [nach_slug[s]["name"] for s in slugs if s in nach_slug and nach_slug[s]["status"] == "Demo verfügbar"]
    if not pilot:
        return "%s richten wir individuell auf Anfrage ein" % alle
    return "Für %s gibt es eine Demo, die übrigen Abläufe auf dieser Seite richten wir individuell auf Anfrage ein" % (
        " und ".join("«%s»" % html.escape(n) for n in pilot))


def automatisierung(a, nach_slug, ansichten, formular_ziel, einwilligung):
    au = a.get("automatisierung")
    roh = _automatisierung(a, nach_slug, ansichten, formular_ziel, einwilligung)
    return roh.replace("{{STAND_BAUSTEINE}}", stand_bausteine(au["bausteine"], nach_slug, "Die Abläufe auf dieser Seite")) if au else roh


def _automatisierung(a, nach_slug, ansichten, formular_ziel, einwilligung):
    # Abschnitt "Was sich automatisieren lässt" einer Branchenseite (artikel.json, Feld "automatisierung")
    au = a.get("automatisierung")
    if not au:
        return ""
    bausteine = [nach_slug[s] for s in au["bausteine"]]
    d = nach_slug[au["demo"]]
    bild, interaktiv = ansicht(ansichten, d)
    if not interaktiv:
        raise SystemExit("Branche %s: für die Demo fehlt demo-%s in ansichten.html" % (a["slug"], d["slug"]))
    datum = datetime.date.fromisoformat(au["geprueft"]).strftime("%d.%m.%Y")
    return ('<section id="automatisierung" class="dunkel">\n'
            '  <div class="kopf-mitte r">\n'
            '    <span class="s-label">Automatisierung</span>\n'
            '    <h2>Was sich automatisieren lässt</h2>\n'
            '    <p class="s-lead">%s</p>\n'
            '  </div>\n'
            '  <p class="regel r"><strong>%s</strong> %s</p>\n'
            '%s\n'
            '  <div class="baustein-raster">\n%s\n  </div>\n'
            '  <article class="demo auto-demo r">\n'
            '    <div class="demo-text">\n'
            '      <span class="status-chip">%s</span>\n'
            '      <h3>%s</h3>\n'
            '      <p>%s</p>\n'
            '      <a class="mehr" href="/produkte/%s/">Mehr erfahren %s</a>\n'
            '    </div>\n'
            '    <div class="demo-bild">\n%s\n    </div>\n'
            '  </article>\n'
            '  <p class="auto-hinweis r">Allgemeine Information, keine Rechtsberatung. {{STAND_BAUSTEINE}}, Meyssens hat noch keine Kunden und keine Referenzen. Angaben zum Aufwand und zur Reihenfolge sind '
            'Einschätzungen, keine gemessenen Werte. Vor einem Einsatz mit Personendaten prüfen wir die rechtlichen Fragen '
            'im Einzelfall. Zuletzt geprüft am %s.</p>\n'
            '</section>' % (html.escape(au["intro"]), REGEL[0], REGEL[1],
                            kette(au["kette"], nach_slug, a["name"], formular_ziel, einwilligung, a["slug"]),
                            "\n".join(baustein_karte(p, a["name"], formular_ziel, einwilligung) for p in bausteine),
                            html.escape(STUFEN[d["status"]]["badge"]),
                            html.escape(d["name"]), html.escape(d["kurzbeschreibung"]), d["slug"], PFEIL, bild, datum))


# Branchen ohne Langtext mit Feld "automatisierungen": 10 Abläufe (nur einige mit eigener Seite), 3 Ablauf-Ketten
# und ein gemeinsames Anfrage-Formular
AUTOMATISIERUNGEN_WORTE = (900, 2400)
EINTRAG_FELDER = ("nr", "name", "heute", "auto", "mensch", "daten", "aufwand")


def eintrag_karte(x, nach_slug):
    # Kompakte Karte eines der 10 Abläufe: mit eigener Seite verlinkt, sonst Interesse über das Ablauf-Formular
    s = x.get("seite")
    name = html.escape(x["name"])
    titel = '<a href="/produkte/%s/">%s</a>' % (s, name) if s else name
    chips = '<span class="status-chip">%s</span>' % html.escape(STUFEN[nach_slug[s]["status"]]["badge"] if s else "Individuell auf Anfrage")
    if x.get("start"):
        chips += '<span class="status-chip start-chip">Startempfehlung</span>'
    offen = ('      <p class="baustein-offen"><strong>Noch zu klären:</strong> %s</p>\n' % html.escape(x["offen"])
             if x.get("offen") else "")
    link = ('      <a class="mehr" href="/produkte/%s/">Mehr erfahren %s</a>\n' % (s, PFEIL) if s else
            '      <a class="mehr" href="#ablauf-anfrage" data-baustein="%s">Interesse an diesem Ablauf melden %s</a>\n'
            % (name, PFEIL))
    return ('    <article class="baustein-karte kompakt r" id="baustein-%d">\n'
            '      <div class="baustein-kopf"><span class="baustein-nr" aria-hidden="true">%d</span>%s'
            '<span class="baustein-aufwand">Aufwand %s, Einschätzung</span></div>\n'
            '      <h3>%s</h3>\n'
            '      <dl class="baustein-teile">\n'
            '        <div><dt>Heute von Hand, Einschätzung</dt><dd>%s</dd></div>\n'
            '        <div><dt>Das übernimmt der Ablauf</dt><dd>%s</dd></div>\n'
            '        <div><dt>Das entscheidet der Mensch</dt><dd>%s</dd></div>\n'
            '      </dl>\n'
            '      <p class="baustein-daten"><strong>Daten:</strong> %s</p>\n'
            '%s%s'
            '    </article>' % (x["nr"], x["nr"], chips, html.escape(x["aufwand"]), titel, html.escape(x["heute"]),
                               html.escape(x["auto"]), html.escape(x["mensch"]), html.escape(x["daten"]), offen, link))


def ablauf_block(k, nach_slug, branche, nr, slug, karten):
    # Eine von mehreren Ablauf-Ketten einer Seite; der Knopf wählt die Kette im gemeinsamen Formular vor
    schritte, legende = kette_teile(k, nach_slug, karten)
    wert = "%s (%s)" % (k["titel"], branche)
    return ('  <div class="ablauf" id="ablauf-%d" data-ablauf>\n'
            '    <script>if("IntersectionObserver" in window&&!matchMedia("(prefers-reduced-motion: reduce)").matches)'
            'document.currentScript.parentNode.classList.add("bewegt")</script>\n'
            '    <div class="ablauf-kopf">\n'
            '      <h3>Ablauf: %s</h3>\n'
            '      <p>%s</p>\n'
            '      <ul class="ablauf-legende" aria-label="Legende">%s</ul>\n'
            '    </div>\n'
            '    <ol class="ablauf-liste">\n%s\n    </ol>\n'
            '    <div class="ablauf-ende">\n'
            '      <span class="ablauf-marke" aria-hidden="true"><svg viewBox="0 0 24 24"><path pathLength="1" d="m6 12.5 4 4 8-9"/></svg></span>\n'
            '      <div class="ablauf-ziel">\n'
            '        <p class="ablauf-ziel-text">%s</p>\n'
            '        <a class="btn-p ablauf-cta" href="#ablauf-anfrage" data-ablauf-wahl="%s"><span>Diesen Ablauf für %s %s anfragen</span> %s</a>\n'
            '        <p class="ablauf-mikro">Wir richten die Abläufe individuell für Ihren Betrieb ein. Die Anfrage ist unverbindlich, wir antworten per E-Mail.</p>\n'
            '      </div>\n'
            '    </div>\n'
            '    <p class="kette-legende">Die Verknüpfung ist eine Einschätzung aus unserer Recherche, kein erprobter Ablauf.</p>\n'
            '%s'
            '  </div>' % (nr, html.escape(k["titel"]), html.escape(k["text"]), legende, "\n".join(schritte),
                         html.escape(k["abschluss"]), html.escape(wert), MEIN.get(k["betrieb"], "meine"), html.escape(k["betrieb"]), PFEIL,
                         kette_bild(k, branche, slug)))


def automatisierungen(b, nach_slug, ratgeber, formular_ziel, einwilligung):
    au = b.get("automatisierungen")
    roh = _automatisierungen(b, nach_slug, ratgeber, formular_ziel, einwilligung)
    return roh.replace("{{STAND_BAUSTEINE}}", stand_bausteine([x["seite"] for x in au["liste"] if x.get("seite")], nach_slug,
                                                             "Die zehn Abläufe auf dieser Seite")) if au else roh


def _automatisierungen(b, nach_slug, ratgeber, formular_ziel, einwilligung):
    # Abschnitt "Automatisierungen" einer Branche ohne Langtext (branchen.json, Feld "automatisierungen")
    au = b.get("automatisierungen")
    if not au:
        return ""
    name = b["name"]
    werte = ["%s (%s)" % (k["titel"], name) for k in au["ketten"]]
    optionen = "".join('<option>%s</option>' % html.escape(w) for w in werte + ["Mehrere Ablaufketten oder einzelne Abläufe (%s)" % name])
    betrieb = au["ketten"][0]["betrieb"]
    r = ratgeber[au["ratgeber"]]
    datum = datetime.date.fromisoformat(au["geprueft"]).strftime("%d.%m.%Y")
    return ('<section id="automatisierung" class="dunkel">\n'
            '  <div class="kopf-mitte r">\n'
            '    <span class="s-label">Automatisierung</span>\n'
            '    <h2>Automatisierungen für %s</h2>\n'
            '    <p class="s-lead">%s</p>\n'
            '  </div>\n'
            '  <p class="regel r"><strong>%s</strong> %s</p>\n'
            '  <p class="auto-start r">%s</p>\n'
            '  <div class="baustein-raster">\n%s\n  </div>\n'
            '  <div class="ablauf-gruppe" id="ablauf">\n'
            '  <div class="kopf-mitte r">\n'
            '    <h3 class="ablauf-gruppe-titel">Drei Ablaufketten, in denen die Abläufe zusammenspielen</h3>\n'
            '    <p class="s-lead">%s</p>\n'
            '  </div>\n'
            '%s\n'
            '  <form class="ablauf-form" id="ablauf-anfrage" action="%s" method="POST">\n'
            '    <h4>Einen Ablauf für %s %s anfragen</h4>\n'
            '    <input type="hidden" name="_subject" value="Ablauf-Anfrage über meyssens.ch: %s">\n'
            '    <input type="hidden" name="branche" value="%s">\n'
            '    <div class="fgrp"><label class="flabel" for="ab-ablauf">Ablauf</label>'
            '<select class="fselect" id="ab-ablauf" name="ablauf">%s</select></div>\n'
            '    <div class="frow"><div class="fgrp"><label class="flabel" for="ab-name">Name</label>'
            '<input class="finput" type="text" id="ab-name" name="name" autocomplete="name" required></div>'
            '<div class="fgrp"><label class="flabel" for="ab-email">E-Mail</label>'
            '<input class="finput" type="email" id="ab-email" name="email" autocomplete="email" required></div></div>\n'
            '    <div class="fgrp"><label class="flabel" for="ab-nachricht">Nachricht (optional)</label>'
            '<textarea class="ftextarea" id="ab-nachricht" name="nachricht" rows="3" '
            'placeholder="Zum Beispiel: welche Software Sie heute nutzen"></textarea></div>\n'
            '    %s\n'
            '    <button type="submit" class="btn-p"><span>Ablauf anfragen</span> %s</button>\n'
            '    <p role="status" aria-live="polite"></p>\n'
            '  </form>\n'
            '  </div>\n'
            '  <p class="auto-ratgeber r">Passend dazu im Ratgeber: <a href="/ratgeber/%s/">%s</a></p>\n'
            '  <p class="auto-hinweis r">Allgemeine Information, keine Rechtsberatung. {{STAND_BAUSTEINE}}, Meyssens hat noch keine Kunden und keine Referenzen. Angaben zum Aufwand, zur Handarbeit von heute '
            'und zur Reihenfolge sind Einschätzungen, keine gemessenen Werte. Was mit «Noch zu klären» markiert ist, haben wir '
            'nicht belegt. Vor einem Einsatz mit Personendaten gelten ein Vertrag zur Auftragsbearbeitung '
            'und Datenminimierung, und wir prüfen die rechtlichen Fragen im Einzelfall. Zuletzt geprüft am %s.</p>\n'
            '</section>\n'
            '<a class="anfrage-fest" href="#ablauf-anfrage" data-anfrage-fest hidden>Ablauf anfragen %s</a>\n'
            % (html.escape(name), html.escape(au["intro"]), REGEL[0], REGEL[1], html.escape(au["start"]),
               "\n".join(eintrag_karte(x, nach_slug) for x in au["liste"]), html.escape(au["ketten_intro"]),
               "\n".join(ablauf_block(k, nach_slug, name, i, "%s-%d" % (b["slug"], i), {x["nr"]: x["name"] for x in au["liste"]})
                         for i, k in enumerate(au["ketten"], 1)),
               formular_ziel, MEIN.get(betrieb, "meine"), html.escape(betrieb), html.escape(name), html.escape(name), optionen,
               einwilligung.replace('id="', 'id="ab-').replace('for="', 'for="ab-'), PFEIL,
               r["slug"], html.escape(r["name"]), datum, PFEIL))


def pruefe_automatisierungen(b, nach_slug, ratgeber_slugs):
    au = b["automatisierungen"]
    fehlt = [f for f in ("intro", "start", "ketten_intro", "geprueft", "ratgeber") if not au.get(f)]
    if len(au.get("liste", [])) != 10:
        fehlt.append("liste (genau 10)")
    if len(au.get("ketten", [])) != 3:
        fehlt.append("ketten (genau 3)")
    if fehlt:
        raise SystemExit("Automatisierungen %s: %s" % (b["slug"], ", ".join(fehlt)))
    if au["ratgeber"] not in ratgeber_slugs:
        raise SystemExit("Automatisierungen %s: unbekannter Ratgeber %s" % (b["slug"], au["ratgeber"]))
    for i, x in enumerate(au["liste"], 1):
        fehlt = [f for f in EINTRAG_FELDER if not x.get(f)]
        if x.get("nr") != i or x.get("aufwand") not in AUFWAND or fehlt:
            raise SystemExit("Automatisierungen %s, Ablauf %s: %s" % (b["slug"], i, ", ".join(fehlt) or "nr oder aufwand"))
        s = x.get("seite")
        if s and (s not in b.get("bausteine", []) or nach_slug[s]["aufwand"] != x["aufwand"]):
            raise SystemExit("Automatisierungen %s: %s nicht in bausteine oder Aufwand weicht ab" % (b["slug"], s))
    if sorted(x["seite"] for x in au["liste"] if x.get("seite")) != sorted(b.get("bausteine", [])):
        raise SystemExit("Automatisierungen %s: jede Ablaufseite braucht genau einen Eintrag in der Liste" % b["slug"])
    betriebe = {k.get("betrieb") for k in au["ketten"]}
    if len(betriebe) != 1 or not all(k.get(f) for k in au["ketten"] for f in ("titel", "text", "abschluss", "schritte")):
        raise SystemExit("Automatisierungen %s: Kette unvollständig oder Betrieb uneinheitlich" % b["slug"])
    roh = json.dumps(au, ensure_ascii=False)
    if "ß" in roh:
        raise SystemExit("Automatisierungen %s: ß im Text" % b["slug"])


def kurz(text, laenge=155, mindestens=120):
    # Meta-Beschreibung: ganze Sätze bis zur Länge, mindestens der erste Satz.
    # Ist das Ergebnis kürzer als "mindestens", wird der nächste Satz wortweise mit "…" angehängt.
    saetze = re.split(r"(?<=[.!?])\s+", text)
    out = saetze[0]
    for i, s in enumerate(saetze[1:], 1):
        if len(out) + 1 + len(s) > laenge:
            if len(out) < mindestens:
                teil = ""
                for w in s.split():
                    if len(out) + 1 + len(teil) + len(w) + 2 > laenge:
                        break
                    teil = (teil + " " + w).strip()
                if teil:
                    out += " " + teil.rstrip(",;:") + " …"
            break
        out += " " + s
    return out


def titel_branche(b):
    # Seitentitel höchstens ca. 60 Zeichen
    t = "Digitale Infrastruktur für %s – Meyssens" % b["fuer"]
    return t if len(t) <= 60 else "Digitale Lösungen für %s – Meyssens" % b["name"]


# Organisation und Website: auf jeder erzeugten Seite, nur belegte Angaben (Impressum), keine Bewertungen
ORG = {"@type": "Organization", "@id": DOMAIN + "/#org", "name": "Meyssens", "url": DOMAIN + "/", "logo": DOMAIN + "/logo.png",
       "email": KONTAKT_MAIL, "founder": {"@id": DOMAIN + "/ueber-uns/#person"},
       "address": {"@type": "PostalAddress", "streetAddress": "Turnhallenstrasse 13", "postalCode": "4460",
                   "addressLocality": "Gelterkinden", "addressRegion": "BL", "addressCountry": "CH"},
       "areaServed": {"@type": "Country", "name": "Schweiz"}, "knowsLanguage": "de-CH",
       "contactPoint": {"@type": "ContactPoint", "contactType": "customer support", "email": KONTAKT_MAIL,
                        "availableLanguage": "de"}}
WEBSITE = {"@type": "WebSite", "@id": DOMAIN + "/#website", "name": "Meyssens", "url": DOMAIN + "/", "inLanguage": "de-CH",
           "publisher": {"@id": DOMAIN + "/#org"}}
SCHWEIZ = {"@type": "Country", "name": "Schweiz"}


PERSON = {"@type": "Person", "@id": DOMAIN + "/ueber-uns/#person", "name": "Lionel Nickelsen", "url": DOMAIN + "/ueber-uns/",
          "worksFor": {"@id": DOMAIN + "/#org"}}


def ld(*teile):
    # Strukturierte Daten als JSON-LD (ein Block mit @graph), immer mit Organisation und Website
    return '<script type="application/ld+json">%s</script>' % json.dumps(
        {"@context": "https://schema.org", "@graph": [ORG, WEBSITE, PERSON] + list(teile)}, ensure_ascii=False)


def seo_kopf(url):
    # Nur eine Sprachfassung (Deutsch, Schweiz): hreflang auf sich selbst und als x-default
    return ('<link rel="alternate" hreflang="de-CH" href="%s">\n<link rel="alternate" hreflang="x-default" href="%s">'
            % (url, url))


def dienst(p, url, branche=None):
    # Service für Produkt- und Paketseiten; keine Preise, keine Bewertungen
    d = {"@type": "Service", "@id": url + "#dienst", "name": p["name"], "description": p["kurzbeschreibung"], "url": url,
         "provider": {"@id": DOMAIN + "/#org"}, "areaServed": SCHWEIZ, "availableLanguage": "de-CH",
         "audience": {"@type": "BusinessAudience", "audienceType": branche or ("Vereine und Unternehmen in der Schweiz" if p.get("slug") in VEREINS_PRODUKTE
                                                                           else "Unternehmen in der Schweiz")}}
    if p.get("status"):
        d["additionalProperty"] = {"@type": "PropertyValue", "name": "Status", "value": p["status"]}
    return d


def software(p, url):
    # SoftwareApplication für Produkt- und Paketseiten (webbasiert); bewusst ohne offers und aggregateRating:
    # keine Preise auf der Website und keine Bewertungen (Meyssens hat noch keine Kunden)
    return {"@type": "SoftwareApplication", "@id": url + "#software", "name": p["name"], "description": p["kurzbeschreibung"],
            "url": url, "applicationCategory": "BusinessApplication", "operatingSystem": "Web (Browser)",
            "inLanguage": "de-CH", "publisher": {"@id": DOMAIN + "/#org"}, "provider": {"@id": DOMAIN + "/#org"}}


def knopf_oben(seite, knoepfe=None):
    # Kopf im Pferd-Stil (Lionel 30.12.2026): Titel, Nutzensatz (lead), Knöpfe; ohne Kasten «Kurz gesagt»
    # (ersetzt die Reihenfolge Knöpfe vor Einleitung vom 12.12.2026). knoepfe: Knopfzeile, falls die Seite keine hat (/branchen/).
    i = seite.index("</h1>") + len("</h1>\n")
    ende = seite.index("</section>", i)
    held = seite[i:ende]
    kn = re.search(r'  <div class="held-knoepfe">.*?</div>\n', held, re.S)
    ka = re.search(r'  <div class="kurzantwort".*?\n  </div>\n', held, re.S)
    if not kn and not knoepfe:
        raise SystemExit("knopf_oben: Kopf ohne Knöpfe")
    kn_html = kn.group(0) if kn else knoepfe
    rest = held.replace(ka.group(0), "", 1) if ka else held
    if kn:
        rest = rest.replace(kn.group(0), "", 1)
    lead = re.search(r'  <p class="lead[^"]*">.*?</p>\n', rest, re.S)
    if lead:
        rest = rest.replace(lead.group(0), lead.group(0) + kn_html, 1)
    else:
        rest = rest + kn_html
    return seite[:i] + rest + seite[ende:]


def h1_html(text):
    # Teil nach dem Doppelpunkt hervorgehoben, wie im bisherigen Stil
    vor, _, nach = text.partition(": ")
    return "%s: <span class=\"hl\">%s</span>" % (html.escape(vor), html.escape(nach)) if nach else html.escape(text)


def brotkrumen(*stufen):
    return {"@type": "BreadcrumbList", "@id": DOMAIN + stufen[-1][1] + "#brotkrumen", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": n, "item": DOMAIN + u} for i, (n, u) in enumerate(stufen, 1)]}


# Sichtbare Brotkrumen, gleiche Stufen wie BreadcrumbList im JSON-LD
STUFE_BRANCHEN = ("Branchen", "/branchen/")
STUFE_RATGEBER = ("Ratgeber", "/ratgeber/")
STUFE_PRODUKTE = ("Produkte", "/produkte/")
STUFE_UEBER = ("Über uns", "/ueber-uns/")
OG_STANDARD = ("/og-image.png", "Meyssens – Digitale Infrastruktur für Organisationen")
# Stand der Seiten ohne eigenes Prüfdatum (Startseite, Übersichten, Über uns, Produkte): bei inhaltlichen Änderungen anpassen
# Formular-Ziel (eigener Kontakt-Endpunkt, E-117) und Einwilligung der Produkt-, Paket- und Branchenformulare (vorher aus dem Gemeinden-Formular gelesen)
FORMULAR_ZIEL = "https://app.meyssens.ch/api/v1/kontakt"
EINWILLIGUNG = '<div class="fgrp"><label style="display:flex;gap:.6rem;align-items:flex-start;font-size:.8rem;line-height:1.6;color:var(--ink3);cursor:pointer"><input type="checkbox" name="datenschutz-gelesen" required style="margin-top:.25rem;flex:none"><span data-i18n-html="contact.form.consent">Ich habe die <a href="/datenschutz/" style="color:var(--blue)">Datenschutzerklärung</a> gelesen und bin mit der Verarbeitung meiner Angaben zur Bearbeitung der Anfrage einverstanden.</span></label></div>'

SEITEN_STAND = "2026-11-13"
# Übersichten, die seither geändert wurden (lastmod in der Sitemap)
# 07.12.2026: Pakete, Kurzantworten oben, Bereinigung Angebotswörter. Gilt auch als dateModified im JSON-LD dieser Seiten.
SEITEN_GEAENDERT = {"/": "2026-12-28", "/gemeinden/": "2026-12-07", "/branchen/": "2026-12-07", "/unternehmen/": "2026-12-07",
                    "/preise/": "2026-12-28"}


def stand(eintrag, pruef):
    # lastmod: das spätere von Prüfdatum und "aktualisiert" (Änderung an Titel oder Text ohne neue Prüfung der Inhalte)
    return max(pruef, eintrag.get("aktualisiert", pruef))


def krumen(*stufen):
    teile = ['<li><a href="%s">%s</a></li>' % (u, html.escape(n)) for n, u in stufen[:-1]]
    teile.append('<li aria-current="page">%s</li>' % html.escape(stufen[-1][0]))
    return '  <nav class="brotkrumen" aria-label="Brotkrumen"><ol>%s</ol></nav>' % "".join(teile)


def bild_objekt(bild):
    pfad, alt = bild
    return {"@type": "ImageObject", "url": DOMAIN + pfad, "width": 1200, "height": 630, "caption": alt}


def seitenkopf(stufen, titel, bild=OG_STANDARD, datum=None):
    # Kopfwerte (Brotkrumen, Open-Graph-Bild) und JSON-LD (BreadcrumbList, WebPage mit Bild) einer Seite
    url = DOMAIN + stufen[-1][1]
    webseite = {"@type": "WebPage", "@id": url, "url": url, "name": titel, "inLanguage": "de-CH",
                "isPartOf": {"@id": DOMAIN + "/#website"}, "breadcrumb": {"@id": url + "#brotkrumen"},
                "primaryImageOfPage": bild_objekt(bild)}
    datum = datum or SEITEN_GEAENDERT.get(stufen[-1][1])
    if datum:
        webseite["dateModified"] = datum
    return ({"krumen": krumen(*stufen), "og_bild": DOMAIN + bild[0], "og_alt": html.escape(bild[1])},
            [brotkrumen(*stufen), webseite])


def og_branche(slug, name):
    # Teilbares Bild pro Branche (bilder.py), sonst das allgemeine Bild
    pfad = "/assets/og/branche-%s.png" % slug
    return (pfad, "%s: digitale Werkzeuge von Meyssens" % name) if (ROOT / pfad.lstrip("/")).is_file() else OG_STANDARD


def og_eigen(art, slug, alt, ersatz):
    # Eigenes teilbares Bild für Ratgeber und Paketseiten (bilder.py), sonst das Ersatzbild
    pfad = "/assets/og/%s-%s.png" % (art, slug)
    return (pfad, alt) if (ROOT / pfad.lstrip("/")).is_file() else ersatz


def png_masse(pfad):
    # Breite und Höhe aus dem PNG-Kopf (IHDR)
    with open(pfad, "rb") as f:
        kopf = f.read(24)
    return int.from_bytes(kopf[16:20], "big"), int.from_bytes(kopf[20:24], "big")


# Branchen-Übersicht /branchen/: Liste mit Vorschau (ab 900px) bzw. Akkordeon (darunter), Skript in assets/demos.js.
# Ein Symbol pro Branche (inline SVG, 24×24, Strich)
# Symbole der Branchen im alten Aufbau ohne Branchendatei; alle anderen stehen im Feld «icon» von branchen_neu/<slug>.json
SYMBOLE = {
    "vereine": '<circle cx="9" cy="8" r="3"/><path d="M3 19.5a6 6 0 0 1 12 0"/><circle cx="17" cy="9" r="2.5"/><path d="M16 14.2a5 5 0 0 1 5 5.3"/>',
}


KURZ_ART = {"baustein": "Automatik", "mensch": "Mensch entscheidet", "spaeter": "Später", "vorhanden": "Ihre Software"}


SYMBOL_ALLGEMEIN = '<rect x="3.5" y="7" width="17" height="12.5" rx="2"/><path d="M8.5 7V5.5a2 2 0 0 1 2-2h3a2 2 0 0 1 2 2V7"/><path d="M3.5 12.5h17"/>'


def symbol_pfad(slug):
    # Feld «icon» der Branchendatei (SVG-Pfade, 24×24, Strich), sonst SYMBOLE (Branchen im alten Aufbau), sonst Aktentasche
    return BRANCHEN_NEU["branchen"].get(slug, {}).get("icon") or SYMBOLE.get(slug) or SYMBOL_ALLGEMEIN


def symbol(slug, groesse=20):
    return ('<svg viewBox="0 0 24 24" width="%d" height="%d" fill="none" stroke="currentColor" stroke-width="1.6" '
            'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">%s</svg>'
            % (groesse, groesse, symbol_pfad(slug)))


def erster_satz(text):
    return re.split(r"(?<=[.!?])\s+", text.strip())[0]


def branchen_liste(branchen, artikel_branchen, nach_slug):
    # Liste aller Branchen; pro Branche eine Vorschau (Nutzen, 3 Beispiel-Abläufe, Kurzfassung von Kette A).
    # Ohne JavaScript bleibt eine verlinkte Liste mit Kurztext.
    eintraege = []
    for b in branchen:
        au = b.get("automatisierungen")
        if au:
            eintraege.append((b, "Beispiel-Abläufe", b["bausteine"][:3], au["ketten"][0], "#ablauf-1"))
        else:
            eintraege.append((b, "Passende Produkte", b["produkte"][:3], None, ""))
    for a in artikel_branchen:
        au = a["automatisierung"]
        eintraege.append((a, "Beispiel-Abläufe", au["bausteine"][:3], au["kette"], "#ablauf"))
    eintraege.sort(key=lambda e: e[0]["name"])

    def angebote_punkte(s):
        # Gleiche Angebote wie im Abschnitt «Ihre Angebote» der Branchenseite (Auftrag Lionel 12.12.2026): Paket mit
        # Katalogpreis, dann jeder weitere Ablauf (Paket im Katalog mit Preis, sonst «Preis nach Aufwand»)
        n = BRANCHEN_NEU["branchen"][s]
        q = PAKET_NACH_SLUG[BRANCHEN_PAKET[s]]
        zeilen = [('/branchen/%s/#angebote' % s, "Paket «%s»" % q["name"], "ab %s pro Monat" % KT.chf(KT.ab_monat(q["katalog"])), "Paket")]
        e5 = BN.e05b(s)
        if e5 and e5.get("paket") and not n.get("tief"):
            # Endtext 05b (C2): wie der Kopf der Branchenseite Büro-Paket bzw. Basis mit festem Monatspreis
            p5 = paket05()[e5["paket"]]
            zeilen = [('/branchen/%s/#angebote' % s, "«%s»" % p5["name"], "%s im Monat" % p5["monat"], "Paket")]
        pfade = {x["pfad"]: x for x in PK.PAKETE}
        for a in n["ablaeufe"]:
            if a.get("paket"):
                continue
            x = pfade.get("/%s/" % a["id"])
            zeilen.append(('/branchen/%s/#angebote' % s, a["titel"]["de"],
                           "ab %s pro Monat" % KT.chf(KT.ab_monat(x["katalog"])) if x else "Preis nach Aufwand", "Paket" if x else "Ablauf"))
        return "\n".join('        <li><a href="%s"><span class="bvor-titel">%s</span><span class="bvor-zeile">%s</span></a>'
                         '<span class="status-chip">%s</span></li>' % (u, html.escape(ti), html.escape(z), c) for u, ti, z, c in zeilen)

    def vorschau(b, titel, liste, kette, anker):
        s, name = b["slug"], html.escape(b["name"])
        if s in BRANCHEN_NEU["branchen"] and s in BRANCHEN_PAKET:
            titel, punkte = "Angebote und Preise", angebote_punkte(s)
        else:
            punkte = "\n".join(
                '        <li><a href="/produkte/%s/"><span class="bvor-titel">%s</span><span class="bvor-zeile">%s</span></a>'
                '<span class="status-chip">%s</span></li>'
                % (x, html.escape(nach_slug[x]["name"]), html.escape(erster_satz(nach_slug[x]["kurzbeschreibung"])),
                   html.escape(nach_slug[x]["status"])) for x in liste)
        teile = ['      <h3 class="bvor-name">%s</h3>' % name,
                 '      <p class="bvor-nutzen">%s</p>' % html.escape(b["kurz"]),
                 '      <p class="bvor-label">%s</p>' % titel,
                 '      <ul class="bvor-bausteine">\n%s\n      </ul>' % punkte,
                 '      <a class="btn-p" href="/branchen/%s/">Mehr zu %s %s</a>' % (s, name, PFEIL)]
        if kette:
            schritte = "\n".join('          <li class="bvor-schritt %s" style="--n:%d"><span class="bvor-punkt" aria-hidden="true">'
                                  '</span><span class="sr-only">%s: </span>%s</li>'
                                  % (st["art"], i, KURZ_ART[st["art"]], html.escape(st["titel"]))
                                  for i, st in enumerate(kette["schritte"]))
            arten = []
            for st in kette["schritte"]:
                if st["art"] not in arten:
                    arten.append(st["art"])
            legende = "".join('<span><span class="bvor-punkt %s"></span>%s</span>' % (x, KURZ_ART[x]) for x in arten)
            teile.append('      <div class="bvor-ablauf">\n        <p class="bvor-label">Ablauf: %s</p>\n'
                         '        <ol class="bvor-kette">\n%s\n        </ol>\n'
                         '        <p class="bvor-legende" aria-hidden="true">%s</p>\n'
                         '        <a class="way-go" href="/branchen/%s/%s">Ganzen Ablauf ansehen %s</a>\n      </div>'
                         % (html.escape(kette["titel"]), schritte, legende, s, anker, PFEIL))
        return "\n".join(teile)

    erste = eintraege[0][0]["slug"]
    zeilen, vorlagen = [], []
    for b, titel, liste, kette, anker in eintraege:
        s = b["slug"]
        inhalt = vorschau(b, titel, liste, kette, anker)
        zeilen.append(
            '    <li class="bliste-eintrag">\n'
            '      <a class="bliste-link" id="bl-%s" href="/branchen/%s/" data-branche="%s">'
            '<span class="bliste-icon" aria-hidden="true">%s</span><span class="bliste-text"><span class="bliste-name">%s</span>'
            '<span class="bliste-kurz">%s</span></span><span class="bliste-pfeil" aria-hidden="true">%s</span></a>\n'
            '      <div class="bliste-auf" id="ba-%s"%s>%s</div>\n    </li>'
            % (s, s, s, symbol(s), html.escape(b["name"]), html.escape(b["kurz"]), PFEIL, s,
               "" if s == erste else " hidden", "\n" + inhalt + "\n      " if s == erste else ""))
        vorlagen.append('<template id="bv-%s">\n%s\n</template>' % (s, inhalt))
    return ('  <div class="bliste-wahl r" id="branchen-wahl">\n'
            '    <p class="sr-only" id="branchen-hilfe">Pfeiltasten wechseln die Vorschau, Enter öffnet die Branchenseite.</p>\n'
            '    <ul class="bliste" id="branchen-liste" aria-label="Branchen">\n%s\n    </ul>\n'
            '    <div class="bpanel" id="branchen-panel" aria-labelledby="bl-%s">\n      <div class="bpanel-inhalt">\n%s\n      </div>\n    </div>\n'
            '  </div>\n%s'
            % ("\n".join(zeilen), erste, vorschau(*eintraege[0]), "\n".join(vorlagen)))


def branchen_uebersicht_pferd(seite, anzahl):
    # Pferd-Stil (Lionel 30.12.2026, a3): /branchen/ beantwortet unter der h1 zuerst Was bekomme ich? / Was kostet es? /
    # Nächster Schritt, nur aus vorhandenen Texten (Kurz gesagt, Laufzeit, Knöpfe); Stile in assets/seite-branchen.css
    kn = re.search(r'  <div class="held-knoepfe">\n.*?\n  </div>\n', seite, re.S)
    if not kn or seite.count("<h1") != 1:
        raise SystemExit("/branchen/: Knöpfe oder h1 im Kopf nicht gefunden")
    drei = ('  <div class="pf-drei bu-drei">\n'
            '    <div><p class="pf-frage">Was bekomme ich?</p><p class="pf-antwort">Für %d Branchen zeigen wir, welches Paket passt.</p>'
            '<p><a class="bu-link" href="#alle">Branche wählen</a></p></div>\n'
            '    <div><p class="pf-frage">Was kostet es?</p><p class="pf-antwort">Monatsabo, monatlich kündbar.</p>'
            '<p><a class="bu-link" href="/preise/">Alle Preise ansehen</a></p></div>\n'
            '    <div><p class="pf-frage">Nächster Schritt</p>\n%s    </div>\n'
            '  </div>\n' % (anzahl, kn.group(0)))
    seite = seite.replace(kn.group(0), drei, 1)
    seite = seite.replace('<main id="main">', '<main id="main" class="bu-seite">', 1)
    # Handy kürzer (Lionel 30.12.2026, Agent F1): «Abläufe und Ratgeber nach Branche» am Handy hinter einer Zeile, am Computer offen
    a = seite.index('<section id="bausteine"')
    i = seite.index('  <div class="auto-gruppen">', a)
    j = seite.index("\n</section>", i)
    seite = seite[:i] + hz_html("Alle Abläufe nach Branche ansehen", seite[i:j]) + seite[j:]
    return seite.replace("</head>", '<link rel="stylesheet" href="/assets/seite-branchen.css">\n' + HZ_KOPF + '</head>', 1)


def ratgeber_abschnitt(slug, ratgeber, flaeche=False):
    # Rückverweis von Produkt- und Paketseiten auf alle Ratgeber, die das Produkt im Feld "produkte" nennen
    passend = [r for r in ratgeber if slug in r["produkte"]
               and (slug in VEREINS_PRODUKTE or r["slug"] not in VEREINS_RATGEBER)]
    if not passend:
        return ""
    return ('<section id="ratgeber"%s>\n  <div class="r">\n    <span class="s-label">Ratgeber</span>\n'
            '    <h2>Ratgeber zum Thema</h2>\n  </div>\n  <div class="branch-list r">\n%s\n  </div>\n</section>\n\n'
            % (' class="flaeche"' if flaeche else "",
               "\n".join('    <a href="/ratgeber/%s/">%s %s</a>' % (r["slug"], html.escape(r["name"]), PFEIL) for r in passend)))


def branchen_ratgeber(b, ratgeber):
    passend = branchen_ratgeber_liste(b, ratgeber)
    if not passend:
        return ""
    return ('<section id="ratgeber-branche">\n  <div class="r">\n    <span class="s-label">Ratgeber</span>\n'
            '    <h2>Ratgeber für %s</h2>\n  </div>\n  <div class="branch-list r">\n%s\n  </div>\n</section>\n\n'
            % (html.escape(b["name"]),
               "\n".join('    <a href="/ratgeber/%s/">%s %s</a>' % (r["slug"], html.escape(r["name"]), PFEIL) for r in passend)))


def branchen_ratgeber_liste(b, ratgeber):
    # Alle Ratgeber zur Branche: gemeinsame Produkte/Pakete oder Weiterlesen-Link auf die Branchenseite
    eigene = set(b.get("produkte", []) + b.get("bausteine", []))
    url = "/branchen/%s/" % b["slug"]
    passend = [r for r in ratgeber if set(r["produkte"]) & eigene or any(l["url"] == url for l in r["weiterlesen"])
               or b.get("automatisierungen", {}).get("ratgeber") == r["slug"]]
    if url not in VEREINS_NAH:
        passend = [r for r in passend if r["slug"] not in VEREINS_RATGEBER]
    return passend


def branchen_quellen(b):
    # Quellen einer Branchenseite (Feld "quellen" in branchen.json), wenn vorhanden
    if not b.get("quellen"):
        return ""
    if not all(q["url"].startswith("https://") for q in b["quellen"]):
        raise SystemExit("Branche %s: Quellen brauchen https-Links" % b["slug"])
    return ('<section id="quellen-branche">\n  <div class="artikel-text r">\n    <span class="s-label">Quellen</span>\n'
            '    <h2>Quellen</h2>\n    <div class="note"><strong>Allgemeine Information, keine Rechtsberatung.</strong> '
            'Die rechtlichen Angaben auf dieser Seite stützen sich auf diese Quellen.</div>\n    <ul class="quellen">\n%s\n    </ul>\n'
            '  </div>\n</section>\n\n'
            % "\n".join('      <li><a href="%s" target="_blank" rel="noopener">%s</a></li>' % (html.escape(q["url"]), html.escape(q["titel"]))
                        for q in b["quellen"]))


def verwandt_abschnitt(links):
    # "Das könnte Sie auch interessieren": 3 Kacheln mit beschreibendem Linktext
    return ('<section id="verwandt">\n  <div class="r">\n    <span class="s-label">Weiterlesen</span>\n'
            '    <h2>Das könnte Sie auch interessieren</h2>\n  </div>\n  <div class="feat-grid r">\n%s\n  </div>\n</section>\n\n'
            % "\n".join(link_kachel(u, art, name, text, "Mehr zu " + html.escape(name)) for u, art, name, text in links))


RG_CACHE = {}


def verwandte(netz, info, url, anzahl=3):
    # Thematisch passende Seiten aus den Verknüpfungen der Daten: zuerst je eine andere Seitenart
    # (Branche, Paket oder Produkt, Ratgeber), dann weitere direkte Nachbarn, dann Nachbarn der Nachbarn
    wunsch = {"branche": ("baustein", "ratgeber", "produkt", "branche"), "baustein": ("branche", "ratgeber", "baustein", "produkt"),
              "ratgeber": ("branche", "baustein", "produkt", "ratgeber")}[info[url]["typ"]]
    eigene = set(netz.get(url, []))
    ausser = set() if url in VEREINS_NAH else VEREINS_SEITEN
    # Ähnlichste Nachbarn zuerst: Anteil gemeinsamer Verknüpfungen (Jaccard), bei Gleichstand Reihenfolge der Daten
    def aehnlich(n):
        andere = set(netz.get(n, []))
        return len(eigene & andere) / max(1, len(eigene | andere))
    nachbarn = sorted((n for n in netz.get(url, []) if n != url and n not in ausser), key=lambda n: -aehnlich(n))
    zweite = [m for n in nachbarn for m in netz.get(n, []) if m != url and m not in nachbarn and m not in ausser]
    wahl = []
    for typ in wunsch:
        for n in nachbarn:
            if info[n]["typ"] == typ and n not in wahl:
                wahl.append(n)
                break
    for n in nachbarn + zweite:
        if len(wahl) >= anzahl:
            break
        if n not in wahl:
            wahl.append(n)
    return [(n, info[n]["art"], info[n]["name"], info[n]["text"]) for n in wahl[:anzahl]]


AUTOR = "Lionel Nickelsen"
# Langtext-Seiten: Ausgabeordner, Zurück-Link und Formularfeld je Art
ARTEN = {
    "branche": {"ordner": "branchen", "zurueck": ("/unternehmen/#branchen", "Alle Branchen"),
                "anfrage": "Interesse für Ihren Betrieb?", "betreff": "Branchenanfrage über meyssens.ch: %s",
                "feld": ("branche", "Branche")},
    "ratgeber": {"ordner": "ratgeber", "zurueck": ("/unternehmen/#ratgeber", "Alle Ratgeber"),
                 "anfrage": "Fragen zum Thema?", "betreff": "Anfrage zum Ratgeber über meyssens.ch: %s",
                 "feld": ("thema", "Thema")},
}
WORTE = (1500, 2200)


def worte(text):
    # Wörter im sichtbaren Text eines HTML-Fragments, ohne Navigation (Inhaltsverzeichnis)
    text = re.sub(r"<nav\b.*?</nav>", " ", text, flags=re.S)
    # das freiwillige Formularfeld «Wie haben Sie von uns erfahren?» ist kein Seiteninhalt
    text = re.sub(r"<!-- quelle -->.*?<!-- /quelle -->", " ", text, flags=re.S)
    return len(re.findall(r"\w[\w'’.-]*", html.unescape(re.sub(r"<[^>]+>", " ", text))))


def pruefe_artikel(a, nach_slug):
    fehlt = [f for f in ("slug", "art", "name", "titel", "beschreibung", "h1", "lead", "geprueft", "veroeffentlicht")
             if not a.get(f)]
    if a.get("art") not in ARTEN:
        fehlt.append("art (branche oder ratgeber)")
    if len(a.get("weiterlesen", [])) != 4:
        fehlt.append("weiterlesen (genau 4)")
    if len(a.get("faq", [])) < 3:
        fehlt.append("faq (mindestens 3)")
    if not a.get("quellen"):
        fehlt.append("quellen")
    # Ratgeber nennen ein Paket aus dem Katalog (Feld "paket", Auftrag Lionel 08.12.2026); "produkte" ist dann optional
    if a.get("paket") is not None and a["paket"] not in {q["katalog"] for q in PK.KATALOG_PAKETE}:
        fehlt.append("paket (Katalog-Paket mit Paketseite)")
    if not (0 if a.get("paket") else 1) <= len(a.get("produkte", [])) <= 4:
        fehlt.append("produkte (1 bis 4, mit Paket 0 bis 4)")
    if fehlt:
        raise SystemExit("Artikel %s: %s" % (a.get("slug", "?"), ", ".join(fehlt)))
    unbekannt = [s for s in a["produkte"] if s not in nach_slug]
    if unbekannt:
        raise SystemExit("Artikel %s: unbekannte Produkte %s" % (a["slug"], ", ".join(unbekannt)))
    if not re.fullmatch(r"[a-z0-9-]+", a["slug"]):
        raise SystemExit("Ungültiger Artikel-Slug: %s" % a["slug"])
    if not all(q["url"].startswith("https://") for q in a["quellen"]):
        raise SystemExit("Artikel %s: Quellen brauchen https-Links" % a["slug"])


def artikel_paket(bid):
    # Paket aus dem Katalog für eine Ratgeberseite (pakete.py: Seite, Name; katalog.json: Kurztext, Status, Preis)
    q = next(q for q in PK.KATALOG_PAKETE if q["katalog"] == bid)
    return {"pfad": q["pfad"], "name": q["name"], "kurz": KT.baustein(bid)["kurz"], "bald": KT.bald(bid),
            "ab": KT.chf(KT.ab_monat(bid))}


def paket_karte(pk):
    # Angebotskarte für ein Katalog-Paket: verfügbar mit Preis ab, MWST-Hinweis und Weg zum Konfigurator;
    # Status «bald» ohne Preis und ohne Bestellweg, nur Paketseite (dort vormerken)
    if pk["bald"]:
        chip, preis, links = "Bald verfügbar", "", '<a class="mehr" href="%s">Paket ansehen und vormerken %s</a>' % (pk["pfad"], PFEIL)
    else:
        chip = "Paket im Monatsabo"
        preis = '        <p class="angebot-preis">Ab %s pro Monat. %s</p>\n' % (pk["ab"], html.escape(KT.MWST + " " + KT.MWST_KLAUSEL))
        links = ('<a class="mehr" href="%s">Paket ansehen %s</a><a class="mehr" href="%s">Paket zusammenstellen %s</a>'
                 % (pk["pfad"], PFEIL, PK.KONFIGURATOR, PFEIL))
    return ('    <article class="angebot-karte r">\n'
            '      <div class="geraet-leiste"><i aria-hidden="true"></i><i aria-hidden="true"></i><i aria-hidden="true"></i>'
            '<span class="geraet-titel">%s</span></div>\n'
            '      <div class="angebot-inhalt">\n'
            '        <span class="status-chip">%s</span>\n'
            '        <h3><a href="%s">%s</a></h3>\n'
            '        <p>%s</p>\n%s'
            '        <div class="angebot-links">%s</div>\n'
            '      </div>\n'
            '    </article>' % (html.escape(pk["name"]), chip, pk["pfad"], html.escape(pk["name"]), html.escape(pk["kurz"]), preis, links))


def ehrlich(produkte, pk=None):
    # Ehrlichkeitsvermerk aus dem Status der Produkte auf der Seite (produkte.json) und dem Paket aus dem Katalog
    def liste(namen):
        return " und ".join([", ".join(namen[:-1]), namen[-1]] if len(namen) > 1 else namen)
    teile = []
    if pk:
        teile.append("Paket «%s» %s" % (pk["name"], "bald verfügbar, noch nicht bestellbar" if pk["bald"] else "im Monatsabo"))
    for stufe, text in (("Demo verfügbar", "mit Demo"), ("Individuell auf Anfrage", "individuell auf Anfrage")):
        namen = [p["name"] for p in produkte if p["status"] == stufe and p["slug"] not in KARTE_STAND]
        if namen:
            teile.append("%s %s" % (liste(namen), text))
    teile += ["%s %s" % (p["name"], KARTE_STAND[p["slug"]][3]) for p in produkte if p["slug"] in KARTE_STAND]
    return ("Meyssens ist ein Schweizer Unternehmen mit Sitz in Gelterkinden. Wir haben noch keine Kunden und keine Referenzen. "
            "Stand der hier genannten Produkte: %s. "
            "Ein Werkzeug ersetzt keine rechtliche Prüfung, und am Ende entscheidet immer ein Mensch."
            % ", ".join(teile))


START = ("Startseite", "/")
UNTERNEHMEN = ("Unternehmen", "/unternehmen/")
# Vereine nur im Abschnitt "Auch für Vereine" (Startseite) und auf diesen eigenen Seiten; Übersichten und
# automatische Verweise im Bereich Unternehmen lassen sie weg (Seiten und URLs bleiben bestehen)
VEREINS_RATGEBER = {"online-abstimmung-verein", "website-verein-erstellen", "generalversammlung-verein", "newsletter-verein-datenschutz"}
SCHUL_RATGEBER = {"elternkommunikation-datenschutz", "fotos-kinder-schule-einwilligung", "elternumfrage-durchfuehren"}
VEREINS_PRODUKTE = {"website-fuer-vereine", "umfragen-abstimmungen", "newsletter"}
# /branchen/vereine/ ist seit E-77 (08.12.2026) eine normale Branchenseite mit Paket Mahnwesen (branchen_neu/vereine.json)
VEREINS_SEITEN = ({"/produkte/website-fuer-vereine/"} |
                  {"/ratgeber/%s/" % s for s in VEREINS_RATGEBER})
VEREINS_ZURUECK = ("/unternehmen/#vereine", "Zurück zu «Auch für Vereine»")
# Seiten, die Vereins-Ratgeber verlinken dürfen: der Vereinsbereich und die Branchenseite Vereine
VEREINS_NAH = VEREINS_SEITEN | {"/branchen/vereine/"}

# Gratis-Werkzeug QR-Rechnung (/werkzeuge/qr-rechnung/): Inhalt in werkzeug_qr_rechnung.html, Vorlage vorlage_werkzeug.html
# (strenge Content Security Policy: keine Verbindungen nach aussen), Logik in assets/qr-rechnung.js und assets/qrcode.js
QR_WERKZEUG = {
    "pfad": "/werkzeuge/qr-rechnung/",
    "name": "QR-Rechnung erstellen",
    "titel": "QR-Rechnung erstellen: direkt im Browser | Meyssens",
    "beschreibung": "QR-Rechnung nach SIX-Standard 2.4 erstellen: Zahlteil als PDF, Prüfung von IBAN und Referenz, Daten bleiben im Browser. Jetzt ausprobieren.",
    "h1": "QR-Rechnung erstellen: direkt im Browser",
    "lead": "Zahlteil mit Empfangsschein nach den Vorgaben der SIX (Version 2.4) als PDF oder SVG. Das Werkzeug prüft IBAN, "
            "Referenz und Zeichen und läuft vollständig auf Ihrem Gerät: Ihre Angaben werden nicht übertragen.",
    "geprueft": "2026-11-16",
    "veroeffentlicht": "2026-11-16",
    "faq": [
        {"frage": "Brauche ich eine Anmeldung, und gibt es eine Begrenzung?",
         "antwort": "Nein. Es gibt keine Anmeldung, keine Begrenzung und keine Werbung auf dem Zahlteil. Meyssens bietet daneben "
                    "Automatisierungen für Betriebe an, die viele Rechnungen schreiben."},
        {"frage": "Werden meine Angaben gespeichert oder übertragen?",
         "antwort": "Nein. Prüfung, QR-Code und PDF entstehen in Ihrem Browser. Die Seite verbietet Verbindungen nach aussen "
                    "technisch per Content Security Policy, auch die Statistik ist auf dieser Seite abgeschaltet."},
        {"frage": "Nach welchem Standard wird die QR-Rechnung erstellt?",
         "antwort": "Nach den Schweizer Implementation Guidelines QR-Rechnung der SIX, Version 2.4, gültig ab 14. November 2026: "
                    "strukturierte Adresse, Fehlerkorrekturstufe M, QR-Code 46 x 46 mm mit Schweizer Kreuz, Schriften Helvetica."},
        {"frage": "Kann ich das PDF per E-Mail verschicken?",
         "antwort": "Ja. Laut SIX eignen sich QR-Rechnungen als PDF für das E- und M-Banking. Damit Zahlende sie auch auf Papier "
                    "nutzen können, enthält das PDF Trennlinien und den Hinweis «Vor der Einzahlung abzutrennen»."},
        {"frage": "Kann ich eine QR-Referenz mit einer normalen IBAN verwenden?",
         "antwort": "Nein. Die QR-Referenz ist nur mit einer QR-IBAN zulässig, und seit Version 2.4 nur in CHF. Mit einer normalen "
                    "IBAN verwenden Sie eine RF-Referenz oder keine Referenz."},
        {"frage": "Warum werden manche Zeichen abgelehnt?",
         "antwort": "Die SIX lässt nur einen Teil des Unicode-Zeichensatzes zu. Typografische Anführungszeichen und Striche ersetzt "
                    "das Werkzeug automatisch, seltene Buchstaben aus osteuropäischen Sprachen kann es im PDF nicht darstellen."},
    ],
    "quellen": [
        ("SIX, Schweizer Implementation Guidelines QR-Rechnung, Version 2.4 (gültig ab 14. November 2026)",
         "https://www.six-group.com/dam/download/banking-services/standardization/qr-bill/ig-qr-bill-v2.4-de.pdf"),
        ("SIX, QR-Rechnung: Informationen und Download Center",
         "https://www.six-group.com/de/products-services/banking-services/payment-standardization/standards/qr-bill.html"),
        ("SIX, Swiss QR-bill Validation Portal",
         "https://validation.iso-payments.ch/gp/qrrechnung/validation"),
        ("qrcode-generator von Kazuhiko Arase (MIT-Lizenz), für den QR-Code verwendet",
         "https://github.com/kazuhikoarase/qrcode-generator"),
    ],
}


def werkzeug_fragen(faq):
    return ('<section id="fragen" class="flaeche">\n  <div class="r">\n    <span class="s-label">Fragen</span>\n'
            '    <h2>Häufige Fragen</h2>\n  </div>\n  <div class="qa-list r">\n%s\n  </div>\n</section>'
            % "\n".join('    <div class="qa">\n      <h3>%s</h3>\n      <p>%s</p>\n    </div>'
                        % (html.escape(q["frage"]), html.escape(q["antwort"])) for q in faq))


def werkzeug_quellen(quellen, geprueft):
    return ('<section id="quellen">\n  <div class="artikel-text">\n    <span class="s-label">Quellen</span>\n'
            '    <h2>Quellen und Stand</h2>\n    <p>Zuletzt geprüft am %s von %s, Meyssens. Allgemeine Information, keine Rechtsberatung.</p>\n'
            '    <ul class="quellen">\n%s\n    </ul>\n  </div>\n</section>'
            % (datetime.date.fromisoformat(geprueft).strftime("%d.%m.%Y"), AUTOR,
               "\n".join('      <li><a href="%s" target="_blank" rel="noopener">%s</a></li>' % (html.escape(u), html.escape(n))
                         for n, u in quellen)))



def ohne_cookie_teile(gemeinsam):
    # Google Analytics, Cookie-Banner und Einwilligungs-Skript sind entfernt (Auftrag Lionel 06.12.2026: nur Umami, cookielos).
    # Wächter: taucht davon wieder etwas in index.html auf, bricht der Bau ab.
    for name in ("head", "rechtliches", "skripte"):
        for merkmal in GA_MERKMALE:
            if merkmal in gemeinsam[name]:
                raise SystemExit("index.html (%s): «%s» wieder eingebaut; Google Analytics und Cookie-Banner sind entfernt" % (name, merkmal))
    return gemeinsam


GA_MERKMALE = ("googletagmanager", "gtag(", "dataLayer", "cookie-banner", "meyssens_cookie_consent", "Google Analytics")


WERKZEUG_HINWEIS = ('<div class="wz-hinweis" role="note"><strong>Keine Rechts- oder Steuerberatung.</strong> '
                    'Das Werkzeug liefert eine allgemeine Berechnung nach den genannten Quellen (Stand siehe unten). '
                    'Verträge, Gesamtarbeitsverträge und die Praxis von Behörden und Gerichten können abweichen. '
                    'Ihre Eingaben bleiben in Ihrem Browser: keine Übertragung, keine Cookies.</div>')


def werkzeug_gespraech(w):
    g = w.get("gespraech")
    if not g:
        return ""
    ziel = "/unternehmen/?utm_source=werkzeug&utm_medium=werkzeug&utm_campaign=%s#anfrage" % w["slug"]
    return ('<section id="naechster-schritt">\n  <div class="artikel-text wz-gespraech">\n    <span class="s-label">Weiter</span>\n'
            '    <h2>%s</h2>\n    <p>%s</p>\n    <p>%s</p>\n    <p><a class="btn-p" href="%s">%s %s</a></p>\n  </div>\n</section>'
            % (html.escape(g["titel"]), html.escape(g["text"]), html.escape(PREIS_ABLAUF), html.escape(ziel), html.escape(g.get("knopf", "Gespräch vereinbaren")), PFEIL))


# Unter jedem Werkzeug-Ergebnis das passende Paket (Entscheid Lionel 07.12.2026); Preis aus dem Katalog; Schema bleibt mit Preis 0
WERKZEUG_PAKET = {
    "qr-rechnung": ("mahnwesen", "Rechnungen erstellen Sie hier selbst. Häufen sich offene Rechnungen, bereitet das Paket Erinnerungen und Mahnungen als Entwurf vor und gleicht Zahlungen aus dem E-Banking ab."),
    "rechnung": ("mahnwesen", "Rechnungen erstellen Sie hier selbst. Häufen sich offene Rechnungen, bereitet das Paket Erinnerungen und Mahnungen als Entwurf vor und gleicht Zahlungen aus dem E-Banking ab."),
    "mahnung": ("mahnwesen", "Eine Mahnung schreiben Sie hier selbst. Das Paket bereitet Erinnerungen und Mahnstufen für alle offenen Rechnungen als Entwurf vor und gleicht Zahlungen ab."),
    "mwst-rechner": ("mahnwesen", "Den Betrag rechnen Sie hier selbst. Das Paket erstellt QR-Rechnungen und bereitet Erinnerungen und Mahnungen als Entwurf vor."),
    "offerte": ("anfragen", "Die Offerte erstellen Sie hier selbst. Das Paket Anfragen bereitet Antworten aus Ihren Vorlagen als Entwurf vor und fasst offene Anfragen nach."),
    "arbeitstage": ("unterlagen", "Für Treuhandbüros mit Lohn- und Steuermandaten: Das Paket erkennt pro Mandant, welche Unterlagen fehlen, und bereitet Anfragen und Erinnerungen als Entwurf vor."),
    "arbeitszeit": ("unterlagen", "Für Treuhandbüros mit Lohnmandaten: Das Paket erkennt pro Mandant, welche Unterlagen fehlen, und bereitet Anfragen und Erinnerungen als Entwurf vor."),
    "ferien": ("unterlagen", "Für Treuhandbüros mit Lohnmandaten: Das Paket erkennt pro Mandant, welche Unterlagen fehlen, und bereitet Anfragen und Erinnerungen als Entwurf vor."),
    "lohnfortzahlung": ("unterlagen", "Für Treuhandbüros mit Lohnmandaten: Das Paket erkennt pro Mandant, welche Unterlagen fehlen, und bereitet Anfragen und Erinnerungen als Entwurf vor."),
}


def werkzeug_paket(slug):
    q = PAKET_NACH_SLUG[WERKZEUG_PAKET[slug][0]]
    bid = q["katalog"]
    return ('    <div class="ccard wz-paket" style="margin-top:1.25rem">\n      <p class="s-label" style="margin:0 0 .4rem">Passendes Paket</p>\n'
            '      <h2 style="font-size:1.15rem;margin:0 0 .4rem"><a href="%s">%s</a></h2>\n      <p style="margin:0 0 .4rem">%s Jede Nachricht geben Sie frei.</p>\n'
            '      <p style="margin:0"><strong>%s, monatlich kündbar.</strong></p>\n    </div>\n'
            % (q["pfad"], html.escape(q["name"]), html.escape(WERKZEUG_PAKET[slug][1]),
               ("Bald verfügbar, ab %s pro Monat" if KT.bald(bid) else "Ab %s pro Monat") % KT.chf(KT.ab_monat(bid))))


def mit_paket(slug, inhalt):
    # Kasten am Ende des Abschnitts #werkzeug, also direkt unter dem Ergebnis
    start = inhalt.find('<section id="werkzeug"')
    ende = inhalt.find("</section>", start)
    if start < 0 or ende < 0:
        raise SystemExit("Werkzeug %s: Abschnitt #werkzeug fehlt" % slug)
    return inhalt[:ende] + werkzeug_paket(slug) + inhalt[ende:]


def werkzeug_seite(w, inhalt, skripte, gemeinsam, bekannte_seiten):
    inhalt = mit_paket(w["slug"], inhalt)
    bild = og_eigen("werkzeug", w["slug"], "Werkzeug von Meyssens: %s" % w["name"], OG_STANDARD)
    kopf, seitenld = seitenkopf((START, UNTERNEHMEN, ("Werkzeuge", WERKZEUGE_UEBERSICHT["pfad"]), (w["name"], w["pfad"])),
                                w["titel"], bild)
    werte = dict(ohne_cookie_teile(gemeinsam), **kopf, **{
        "titel": html.escape(w["titel"]), "beschreibung": html.escape(w["beschreibung"]), "url": DOMAIN + w["pfad"],
        "seo_kopf": seo_kopf(DOMAIN + w["pfad"]), "chip": "Online-Werkzeug", "h1": html.escape(w["h1"]),
        "lead": html.escape(w["lead"]), "hinweis": WERKZEUG_HINWEIS, "inhalt": inhalt,
        "gespraech": werkzeug_gespraech(w),
        "werkzeug_skripte": "\n".join('<script src="%s" defer></script>' % u for u in skripte),
        "fragen": werkzeug_fragen(w["faq"]), "quellen": werkzeug_quellen(w["quellen"], w["geprueft"]),
        "ld": ld(*seitenld,
                 {"@type": "WebApplication", "@id": DOMAIN + w["pfad"] + "#werkzeug", "name": w["name"], "url": DOMAIN + w["pfad"],
                  "description": w["beschreibung"], "applicationCategory": "BusinessApplication", "operatingSystem": "Browser",
                  "inLanguage": "de-CH", "isAccessibleForFree": True, "browserRequirements": "JavaScript",
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "CHF"},
                  "provider": {"@id": DOMAIN + "/#org"}, "datePublished": w["veroeffentlicht"], "dateModified": w["geprueft"]},
                 {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q["frage"],
                  "acceptedAnswer": {"@type": "Answer", "text": q["antwort"]}} for q in w["faq"]]})})
    for ziel in re.findall(r'href="(/[^"#?]*)', inhalt + werte["gespraech"]):
        if ziel not in bekannte_seiten and ziel not in PAKET_NACH_SLUG_PFADE and not (ziel.startswith(("/downloads/", "/assets/")) and (ROOT / ziel.lstrip("/")).is_file()):
            raise SystemExit("Werkzeug %s: interner Link auf unbekannte Seite %s" % (w["name"], ziel))
    schreibe(w["pfad"].strip("/") + "/index.html", fuelle(lies("vorlage_werkzeug.html"), werte))


def werkzeug_uebersicht(gemeinsam):
    u = WERKZEUGE_UEBERSICHT
    alle = [dict(QR_WERKZEUG, slug="qr-rechnung", kurz="Zahlteil mit Empfangsschein nach SIX-Standard als PDF, im Browser.")] + WERKZEUGE
    # Fristen-Vorschau 2027 (E-184 Punkt 5) als Karte in der Übersicht, damit sie von der Startseite erreichbar ist
    alle = alle + [{"pfad": "/fristen/", "name": "Fristen-Vorschau 2027", "kurz": "Fristen aus dem Bundesrecht je Branche, mit Gesetzesstelle, Stand-Datum und Kalenderdatei."}]
    karten = "\n".join(
        '    <a class="wz-karte ccard" href="%s"><h2>%s</h2><p>%s</p><span class="way-go">Werkzeug öffnen %s</span></a>'
        % (w["pfad"], html.escape(w["name"]), html.escape(w["kurz"]), PFEIL) for w in alle)
    kopf, seitenld = seitenkopf((START, UNTERNEHMEN, ("Werkzeuge", u["pfad"])), u["titel"])
    werte = dict(ohne_cookie_teile(gemeinsam), **kopf, **{
        "titel": html.escape(u["titel"]), "beschreibung": html.escape(u["beschreibung"]), "url": DOMAIN + u["pfad"],
        "seo_kopf": seo_kopf(DOMAIN + u["pfad"]), "chip": "Online-Werkzeuge", "h1": html.escape(u["h1"]),
        "lead": html.escape(u["lead"]), "hinweis": WERKZEUG_HINWEIS,
        "inhalt": '<section id="werkzeuge" class="flaeche">\n  <div class="wz-raster">\n%s\n  </div>\n</section>' % karten,
        "gespraech": "", "werkzeug_skripte": "", "fragen": "", "quellen": "",
        "ld": ld(*seitenld, {"@type": "ItemList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "url": DOMAIN + w["pfad"], "name": w["name"]} for i, w in enumerate(alle)]})})
    schreibe(u["pfad"].strip("/") + "/index.html", fuelle(lies("vorlage_werkzeug.html"), werte))



# Zielseiten für den Briefpost-Test (meyssens.ch/treuhand/, /garage/): nicht indexieren, nicht in der Sitemap, von keiner
# Seite verlinkt; erreichbar über den QR-Code im Brief (utm_source=brief). Formular mit vorbelegter Quelle «Brief».
BRIEF_SEITEN = [
    {"pfad": "/treuhand/", "branche": "treuhaender", "seite": "Brief Treuhand",
     "titel": "Für Treuhandbüros: Unterlagen früher | Meyssens",
     "beschreibung": "Hilfen und ein Beispiel für Treuhandbüros: Belege automatisch erfassen, Checkliste Steuerunterlagen. Jetzt ansehen.",
     "h1": 'Für Treuhandbüros: <span class="hl">weniger nachfassen.</span>',
     "lead": "Sie haben unseren Brief erhalten. Hier finden Sie unsere Werkzeuge und ein Beispiel, wie ein Ablauf für Ihre "
             "KMU-Mandanten aussieht.",
     "hilfen": [("/ratgeber/steuerunterlagen-einsammeln/", "Checkliste Steuerunterlagen", "Zwei Seiten für Ihre Mandanten, als Word-Datei; auf Wunsch mit Ihrem Logo."),
                ("/werkzeuge/arbeitstage/", "Arbeitstage 2027", "Arbeitstage und Feiertage für BS, BL, SO, AG, BE und ZH, pro Monat."),
                ("/werkzeuge/lohnfortzahlung/", "Lohnfortzahlung bei Krankheit", "Basler, Berner und Zürcher Skala nach Dienstjahr."),
                ("/werkzeuge/", "Alle Werkzeuge", "QR-Rechnung, Mahnung mit Verzugszins, MWST-Rechner und mehr.")],
     "zusatz": ('<section id="partner" class="flaeche">\n  <div class="artikel-text r">\n    <span class="s-label">Partner</span>\n'
                '    <h2>Für Treuhandbüros als Partner</h2>\n'
                '    <p>Viele Ihrer KMU-Mandanten verlieren Zeit mit Belegen, Rapporten und Rechnungen. Meyssens richtet für diese Betriebe '
                'schlanke Abläufe ein. Sie empfehlen, wir setzen um, die Mandantenbeziehung bleibt bei Ihnen. Wir machen keine Buchhaltung, '
                'keine Steuerberatung und keine Revision.</p>\n'
                '    <p>Wir zahlen keine Provision, damit Ihre Empfehlung unabhängig bleibt. Für Ihre Mandanten gelten dieselben '
                'festen Preise wie für alle, siehe <a href="/preise/">Preise</a>. Ihr Büro erhält Material mit Ihrem Logo.</p>\n  </div>\n</section>\n')},
# 07.12.2026 (Lionel): kein Angebot «4 Monate ohne Monatsbetrag»; geprüft: es wurden keine Briefe verschickt
# (brief_auswahlliste_80.csv ohne Auswahl, Absender noch Platzhalter, nur Musterbrief)
]


FRISTEN_SEITEN = []


def buero_seite(gemeinsam, vorlage_seite):
    # «Büro komplett» (Entscheid Lionel E-164): buero.py, buero.json; noindex, nicht in Sitemap/llms.txt, nirgends verlinkt
    import buero as BU
    d = BU.lade(ROOT)
    kopf, seitenld = seitenkopf((START, ("Büro komplett", d["pfad"])), d["titel"])
    werte = dict(gemeinsam, **kopf, **{
        "titel": html.escape(d["titel"]), "beschreibung": html.escape(d["beschreibung"]), "url": DOMAIN + d["pfad"],
        "seo_kopf": '<meta name="robots" content="noindex, follow">\n' + seo_kopf(DOMAIN + d["pfad"]), "chip": html.escape(d["chip"]),
        "h1": html.escape(d["h1"]), "lead": html.escape(d["lead"]),
        "inhalt": BU.inhalt(d, KT, anfrage_formular("Büro komplett", "Betrieb", False), html.escape(KT.MWST + " " + KT.MWST_KLAUSEL)),
        "ld": ld(*seitenld)})
    schreibe(d["pfad"].strip("/") + "/index.html", fuelle(vorlage_seite, werte))


# --- /gespraech/ «Gespräch anfragen» (Pferd-Stil, Auftrag Lionel über zus 30.12.2026) ---------------------------------
# Ziel des Knopfs im Kopf aller Seiten. Texte: Endtext 03 von mail (30.12.2026); Formular und Logik wie /unternehmen/#kontakt
# (gleiche Feldnamen, assets/anfrage.js, FORMULAR_ZIEL). Stile: assets/seiten-pferd.css + assets/seite-pakete.css.
GESPRAECH_PFAD = "/gespraech/"
GESPRAECH_STAND = "2026-12-30"


def gespraech_seite(gemeinsam, vorlage_seite):
    # Texte 1:1 aus ENDTEXTE_hauptseiten_20261230/03_gespraech-anfragen.md (mail, 30.12.2026). Formular technisch wie
    # anfrage_formular (gleiche Feldnamen, assets/anfrage.js, FORMULAR_ZIEL); nur Beschriftungen aus dem Endtext.
    titel = "Gespräch anfragen | Meyssens"
    beschreibung = ("Per Video sehen, wie Meyssens Erinnerungen, Offerten und Rechnungen für Ihren Betrieb vorbereitet. "
                    "Meyssens, Gelterkinden. Jetzt Gespräch anfragen.")
    kopf, seitenld = seitenkopf((START, ("Gespräch anfragen", GESPRAECH_PFAD)), titel, datum=GESPRAECH_STAND)
    stern = ' <span class="anfrage-stern" aria-hidden="true">*</span>'

    def feld(name, label, typ, auto, leer):
        return ('    <div class="fgrp"><label class="flabel" for="anf-%s"><span>%s</span>%s</label>'
                '<input class="finput" id="anf-%s" name="%s"%s type="%s" autocomplete="%s" required aria-describedby="anf-%s-fehler">'
                '<p class="ffehler" id="anf-%s-fehler" hidden></p></div>\n'
                % (name, label, stern, name, name, ' data-leer="%s"' % html.escape(leer) if leer else "", typ, auto, name, name))
    formular = (
        '<div class="anfrage" id="anfrage">\n'
        '  <form class="anfrage-form" data-anfrage action="%s" method="post" novalidate aria-labelledby="anfrage-titel">\n'
        '    <h3 class="anfrage-titel" id="anfrage-titel">Gespräch anfragen</h3>\n'
        '    <p class="anfrage-hinweis">Felder mit * sind Pflichtfelder.</p>\n'
        '    <input type="hidden" name="_subject" value="Anfrage über meyssens.ch (Gespräch anfragen)">\n'
        '    <input type="hidden" name="seite" value="Gespräch anfragen">\n'
        '%s%s%s'
        '    <div class="fgrp"><label class="flabel" for="anf-thema"><span>Worum geht es? (freiwillig)</span></label>'
        '<textarea class="ftextarea" id="anf-thema" name="thema"></textarea></div>\n'
        '    <div class="anfrage-hp" aria-hidden="true"><label for="anf-hp">Dieses Feld bitte leer lassen</label>'
        '<input id="anf-hp" type="text" name="_gotcha" tabindex="-1" autocomplete="off"></div>\n'
        '    <div class="fgrp anfrage-einw"><input type="checkbox" id="anf-einwilligung" name="einwilligung" value="ja" required '
        'aria-describedby="anf-einwilligung-fehler"><label for="anf-einwilligung">Ich bin einverstanden, dass Meyssens meine Angaben '
        'zur Bearbeitung dieser Anfrage verarbeitet. Mehr dazu in der <a href="/datenschutz/">Datenschutzerklärung</a>.</label>'
        '<p class="ffehler" id="anf-einwilligung-fehler" hidden></p></div>\n'
        '    <button type="submit" class="btn-p anfrage-senden"><span>Gespräch anfragen</span></button>\n'
        '    <p class="pf-hinweis gs-unter-knopf">Wir antworten per Mail mit Terminvorschlägen. Ihre Angaben verwenden wir nur für '
        'diese Anfrage. <a href="/datenschutz/">Datenschutzerklärung</a></p>\n'
        '    <p class="anfrage-status" role="status" aria-live="polite"></p>\n'
        '  </form>\n'
        '  <div class="anfrage-dank" tabindex="-1" hidden><h3></h3><p></p></div>\n'
        '</div>' % (FORMULAR_ZIEL,
                    feld("name", "Name", "text", "name", None),
                    feld("organisation", "Betrieb", "text", "organization", "Bitte geben Sie Ihren Betrieb an."),
                    feld("email", "Mailadresse", "email", "email", None)))
    held = (
        '<header class="pf-kopf gs-kopf">\n%s\n'
        '  <h1>Gespräch anfragen</h1>\n'
        '  <p class="pf-lead">Sie sehen am Beispiel Ihres Betriebs, was Meyssens vorbereitet.</p>\n'
        '  <div class="pf-knoepfe"><a class="pf-k pf-k-haupt" href="#anfrage">Gespräch anfragen</a>'
        '<a class="pf-k" href="mailto:%s">%s</a></div>\n'
        '</header>\n'
        '<section class="pf-abschnitt gs-drei" aria-label="Das Gespräch">\n'
        '  <div class="pf-drei">\n'
        '    <div><p class="pf-frage">So läuft das Gespräch</p>'
        '<p>Im Gespräch zeigen wir Ihnen das Kundenkonto mit Beispieldaten. Sie sagen, welche Büroarbeit '
        'bei Ihnen liegen bleibt. Danach wissen Sie, welches Paket passt, oder dass keines passt.</p></div>\n'
        '    <div><p class="pf-frage">Was Sie mitbringen</p>'
        '<p>Nichts, ausser einer Vorstellung, wo es im Büro hakt. Zugangsdaten oder Kundendaten brauchen wir im Gespräch nicht.</p></div>\n'
        '    <div><p class="pf-frage">Nächster Schritt</p>'
        '<p>Wir antworten per Mail mit Terminvorschlägen.</p></div>\n'
        '  </div>\n'
        '</section>\n' % (kopf["krumen"], KONTAKT_MAIL, KONTAKT_MAIL))
    inhalt = (
        '<link rel="stylesheet" href="/assets/seite-pakete.css">\n'
        '<div class="pf-band" id="gespraech">\n'
        '<section class="pf-abschnitt gs-raster">\n'
        '  <div class="gs-text">\n'
        '    <h2>Kontakt</h2>\n'
        '    <p class="gs-adresse">Meyssens, Turnhallenstrasse 13, 4460 Gelterkinden. <a href="mailto:%s">%s</a></p>\n'
        '  </div>\n'
        '  <div class="gs-formular pf-formular">\n%s\n  </div>\n'
        '</section>\n'
        '</div>\n'
        '<script src="/assets/anfrage.js" defer></script>' % (KONTAKT_MAIL, KONTAKT_MAIL, formular))
    werte = dict(gemeinsam, **kopf, **{
        "titel": html.escape(titel), "beschreibung": html.escape(beschreibung), "url": DOMAIN + GESPRAECH_PFAD,
        "seo_kopf": seo_kopf(DOMAIN + GESPRAECH_PFAD), "chip": "", "h1": "Gespräch anfragen", "lead": "",
        "inhalt": inhalt, "ld": ld(*seitenld)})
    seite = fuelle(vorlage_seite, werte)
    a = seite.index('<section class="page-hero">')
    b = seite.index("</section>", a) + len("</section>")
    seite = seite[:a] + held.rstrip("\n") + seite[b:]
    if seite.count("<h1") != 1:
        raise SystemExit("/gespraech/: genau eine h1 erwartet")
    schreibe(GESPRAECH_PFAD.strip("/") + "/index.html", seite)


def brief_zielseiten(gemeinsam, vorlage_seite, ablaeufe, bekannte_seiten):
    for b in BRIEF_SEITEN:
        x = ablaeufe["branchen"][b["branche"]]
        hilfen = "\n".join('    <a class="wz-karte ccard" href="%s"><h3>%s</h3><p>%s</p><span class="way-go">Öffnen %s</span></a>'
                           % (u, html.escape(t), html.escape(k), PFEIL) for u, t, k in b["hilfen"])
        for u, _, _ in b["hilfen"]:
            if u not in bekannte_seiten:
                raise SystemExit("Briefseite %s: unbekannter Link %s" % (b["pfad"], u))
        inhalt = (
            '<link rel="stylesheet" href="/assets/werkzeug.css">\n<link rel="stylesheet" href="/assets/ablaeufe.css">\n'
            '<section id="hilfen">\n  <div class="kopf-mitte r">\n    <span class="s-label">Werkzeuge</span>\n'
            '    <h2>Sofort nutzbar, ohne Anmeldung</h2>\n  </div>\n  <div class="wz-raster r">\n%s\n  </div>\n</section>\n'
            '<section id="beispiel" class="flaeche">\n  <div class="abl-block st-beispiel">\n    <div class="abl-text r">\n'
            '      <span class="s-label">Beispiel</span>\n      <h2>%s</h2>\n      <p>%s</p>\n'
            '      <p class="abl-mensch"><strong>Sie entscheiden:</strong> %s.</p>\n    </div>\n    %s\n  </div>\n%s\n</section>\n'
            '%s'
            '<section id="anfrage-bereich">\n  <div class="kopf-mitte r">\n    <span class="s-label">Gespräch</span>\n'
            '    <h2>Unverbindliches Gespräch per Mail</h2>\n'
            '    <p class="s-lead">Sie zeigen uns einen Ablauf, wir sagen Ihnen offen, was sich automatisieren lässt und was nicht. '
            'Die Monatspreise der Pakete stehen unter <a href="/preise/">Preise</a>. Gespräche per Video oder Telefon nach Vereinbarung.</p>\n  </div>\n%s\n</section>\n'
            '<script src="/assets/anfrage.js" defer></script>'
            % (hilfen, html.escape(x["titel"]), html.escape(x["text"]), html.escape(x["mensch"]), mini_geraet(x), ABLAUF_SKRIPT,
               b["zusatz"], anfrage_formular(b["seite"], "Betrieb", False)))
        kopf, seitenld = seitenkopf((START, (b["seite"], b["pfad"])), b["titel"])
        werte = dict(gemeinsam, **kopf, **{
            "titel": html.escape(b["titel"]), "beschreibung": html.escape(b["beschreibung"]), "url": DOMAIN + b["pfad"],
            "seo_kopf": '<meta name="robots" content="noindex, follow">\n' + seo_kopf(DOMAIN + b["pfad"]), "chip": "Für Sie zusammengestellt", "h1": b["h1"],
            "lead": html.escape(b["lead"]), "inhalt": inhalt, "ld": ld(*seitenld)})
        schreibe(b["pfad"].strip("/") + "/index.html", fuelle(vorlage_seite, werte))



# --- Kaufseiten «Automatisierung» (loesungen.json, SEO 24.11.2026) und Preisseite -------------------------------
STUFE_AUTO = ("Automatisierung", "/automatisierung/")
LOESUNGEN_STAND = "2026-11-24"


LZ_SYMBOLE = {
    "eingang": '<path d="M4 13h4l2 3h4l2-3h4"/><path d="M6 5h12l2 8v6H4v-6z"/>',
    "lesen": '<path d="M4 8V5h3M17 5h3v3M20 16v3h-3M7 19H4v-3"/><path d="M8 10h8M8 14h5"/>',
    "vorschlag": '<path d="M6 3h9l4 4v14H6z"/><path d="M14 3v5h5M9 13h7M9 17h5"/>',
    "freigabe": '<circle cx="12" cy="12" r="9"/><path d="M8 12.5l2.7 2.7L16 9.8"/>',
    "archiv": '<rect x="3" y="4" width="18" height="5" rx="1"/><path d="M5 9v11h14V9M10 13h4"/>',
    "qr": '<rect x="4" y="4" width="6" height="6" rx="1"/><rect x="14" y="4" width="6" height="6" rx="1"/><rect x="4" y="14" width="6" height="6" rx="1"/><path d="M14 14h2v2M20 14v6h-6v-2M17 17h0"/>',
    "pruefen": '<path d="M12 3l7 3v6c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6z"/><path d="M9 12l2 2 4-4"/>',
    "zahlung": '<rect x="3" y="6" width="18" height="12" rx="2"/><path d="M3 10h18M7 15h4"/>',
    "gespraech": '<path d="M4 5h16v11H9l-5 4z"/><path d="M8 9.5h8M8 12.5h5"/>',
    "angebot": '<path d="M6 3h9l4 4v14H6z"/><path d="M14 3v5h5M9.5 14l2 2 3.5-4"/>',
    "pilot": '<path d="M5 21V4h11l-2 4 2 4H5"/>',
    "betrieb": '<path d="M20 12a8 8 0 1 1-2.3-5.6"/><path d="M20 4v4h-4"/>',
    "ablaeufe": '<path d="M12 3l9 5-9 5-9-5z"/><path d="M3 13l9 5 9-5"/>',
    "anbindung": '<path d="M9 15l6-6"/><path d="M11 6l1.5-1.5a4 4 0 0 1 5.7 5.7L16.5 12M13 18l-1.5 1.5a4 4 0 0 1-5.7-5.7L7.5 12"/>',
    "daten": '<ellipse cx="12" cy="5" rx="7" ry="3"/><path d="M5 5v14c0 1.7 3.1 3 7 3s7-1.3 7-3V5M5 12c0 1.7 3.1 3 7 3s7-1.3 7-3"/>',
    "wunsch": '<path d="M4 6h9M17 6h3M4 12h3M11 12h9M4 18h11M19 18h1"/><circle cx="15" cy="6" r="2"/><circle cx="9" cy="12" r="2"/><circle cx="17" cy="18" r="2"/>',
}


def lz_symbol(name):
    return ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
            'stroke-linejoin="round" aria-hidden="true" focusable="false">%s</svg>' % LZ_SYMBOLE[name])


def lz_ablauf(schritte):
    # Ablauf als Zeitleiste (assets/loesungen.js): Linie wächst beim Scrollen, Symbole füllen sich nacheinander
    return ('  <ol class="lz-ablauf%s" data-lz>\n    <li class="lz-spur" aria-hidden="true"><i></i></li>\n%s\n  </ol>\n'
            % (" drei" if len(schritte) == 3 else "", "\n".join(
                '    <li class="lz-schritt"><span class="lz-ic">%s</span><div class="lz-text"><span class="lz-nr">Schritt %d</span>'
                '<h3>%s</h3><p>%s</p></div></li>' % (lz_symbol(s["symbol"]), i, html.escape(s["titel"]), html.escape(s["text"]))
                for i, s in enumerate(schritte, 1))))


VN_KREUZ = '<svg viewBox="0 0 14 14" fill="none" aria-hidden="true"><path d="M4 7h6" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>'
VN_HAKEN = '<svg viewBox="0 0 14 14" fill="none" aria-hidden="true"><path d="M3.5 7.3l2.4 2.4L10.6 5" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'


def vorher_nachher(vn):
    # Vergleich ohne Zahlen, als Beispiel gekennzeichnet
    def spalte(art, titel, punkte, sym):
        return ('    <div class="vn-spalte vn-%s">\n      <div class="vn-kopf"><h3>%s</h3><span class="beispiel">Beispiel</span></div>\n      <ul>\n%s\n      </ul>\n    </div>'
                % (art, titel, "\n".join('        <li style="--i:%d"><span class="vn-sym">%s</span><span class="vn-t">%s</span></li>' % (i, sym, html.escape(t))
                                         for i, t in enumerate(punkte))))
    return (kopf_mitte("vorher-nachher", "Vorher und nachher", "Was sich im Alltag ändert",
                       "Ein typischer Ablauf, als Beispiel ohne Zahlenversprechen. Wie viel Zeit Sie sparen, zeigt erst der Einsatz mit Ihren eigenen Fällen.", klasse="") +
            '  <div class="vn r" data-vn>\n%s\n    <span class="vn-pfeil" aria-hidden="true"><svg viewBox="0 0 20 20" fill="none"><path d="M4 10h12M11 5l5 5-5 5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></span>\n%s\n  </div>\n</section>\n'
            % (spalte("vorher", "Vorher", vn["vorher"], VN_KREUZ), spalte("nachher", "Nachher", vn["nachher"], VN_HAKEN)))


def kopf_mitte(anker, label, titel, lead="", klasse="flaeche"):
    return ('<section id="%s"%s>\n  <div class="kopf-mitte r">\n    <span class="s-label">%s</span>\n    <h2>%s</h2>\n%s  </div>\n'
            % (anker, ' class="%s"' % klasse if klasse else "", label, html.escape(titel),
               '    <p class="s-lead">%s</p>\n' % html.escape(lead) if lead else ""))


def loesung_inhalt(x, schnipsel, info):
    teile = []
    # Ablauf als Zeitleiste
    teile.append(kopf_mitte("ablauf", "Ablauf", x["ablauf_titel"], klasse="") + lz_ablauf(x["ablauf"]) + '</section>\n')
    # Animiertes Beispiel (assets/ablaeufe.js), gleiche Bühnen-Technik wie auf /unternehmen/
    b = x["beispiel"]
    buehne = teil(schnipsel, "buehne-" + b["buehne"])
    if not buehne:
        raise SystemExit("ablaeufe.html: buehne-%s fehlt (%s)" % (b["buehne"], x["pfad"]))
    # Info-Seite («info_hinweis», E-84): keine Leistung von Meyssens, deshalb kein Gesprächs-Link und kein Service im JSON-LD
    if x.get("info_hinweis"):
        teile.insert(0, '<section id="hinweis">\n  <div class="artikel-text r">\n    <div class="note">%s</div>\n  </div>\n</section>\n'
                     % html.escape(x["info_hinweis"]))
    aktion = ("" if x.get("info_hinweis") else
              '  <p class="u-hinweis r"><a href="#kontakt" data-thema="%s">Unverbindliches Gespräch per Mail anfragen %s</a></p>\n'
              % (html.escape(x["thema"]), PFEIL))
    teile.append(kopf_mitte("beispiel", "Beispiel", b["h2"], b["lead"]) +
                 '  <div class="u-beispiel">\n%s\n  </div>\n%s</section>\n%s\n'
                 % (ablauf_geraet(b["geraet"], buehne, b.get("klasse", "abl-" + b["buehne"]), b["beschreibung"]), aktion, ABLAUF_SKRIPT))
    # Vorher und nachher
    teile.append(vorher_nachher(x["vorher_nachher"]))
    # Nutzen
    teile.append(kopf_mitte("nutzen", "Nutzen", x["nutzen_titel"]) +
                 '  <div class="feat-grid vier r">\n%s\n  </div>\n</section>\n' % "\n".join(karte("", n["titel"], n["text"]) for n in x["nutzen"]))
    # Weitere Abläufe (nur Leitseite)
    if x.get("karten"):
        teile.append(kopf_mitte("ablaeufe", "Abläufe", x["karten_titel"], klasse="") +
                     '  <div class="feat-grid vier r">\n%s\n  </div>\n  <p class="u-hinweis r"><a href="/unternehmen/#ueberblick">Alle acht Abläufe im Überblick</a>'
                     ' · <a href="/preise/">Preise</a></p>\n</section>\n'
                     % "\n".join(link_kachel(k["url"], "", k["titel"], k["text"], "Mehr zu " + html.escape(k["titel"])) for k in x["karten"]))
    # Textabschnitte
    for i, a in enumerate(x.get("abschnitte", [])):
        rumpf = "".join('    <p>%s</p>\n' % html.escape(p) for p in a.get("absaetze", []))
        if a.get("liste"):
            rumpf += '    <ul>\n%s    </ul>\n' % "".join('      <li>%s</li>\n' % html.escape(l) for l in a["liste"])
        if a["id"] == "e-banking" and x.get("werkzeug"):
            rumpf += '    <p><a class="btn-s" href="/werkzeuge/qr-rechnung/">Online-Werkzeug: QR-Rechnung erstellen %s</a></p>\n' % PFEIL
        teile.append('<section id="%s"%s>\n  <div class="artikel-text r">\n    <span class="s-label">%s</span>\n    <h2>%s</h2>\n%s  </div>\n</section>\n'
                     % (a["id"], ' class="flaeche"' if i % 2 else "", html.escape(a["label"]), html.escape(a["h2"]), rumpf))
    # Passende Branchen, Pakete und Ratgeber: drei Kacheln, weitere als Textlinks
    ziele = [("/produkte/%s/" % s_, None) for s_ in x.get("bausteine", [])] + [("/ratgeber/%s/" % s_, "Ratgeber") for s_ in x["ratgeber"]]
    links = [link_kachel(u, chip or info[u]["art"], info[u]["name"], info[u]["text"],
                         "Ratgeber lesen" if chip else "Mehr zu " + html.escape(info[u]["name"])) for u, chip in ziele[:3]]
    weitere = " · ".join('<a href="%s">%s</a>' % (u, html.escape(info[u]["name"])) for u, _ in ziele[3:])
    branchen_links = " · ".join('<a href="/branchen/%s/">%s</a>' % (s_, html.escape(info["/branchen/%s/" % s_]["name"])) for s_ in x["branchen"])
    teile.append('<section id="passend">\n  <div class="kopf-mitte r">\n    <span class="s-label">Weiterlesen</span>\n'
                 '    <h2>Passend zum Thema</h2>\n  </div>\n  <div class="feat-grid r">\n%s\n  </div>\n%s'
                 '  <p class="u-hinweis r">Für Ihre Branche: %s</p>\n</section>\n'
                 % ("\n".join(links), '  <p class="u-hinweis r">Ausserdem: %s</p>\n' % weitere if weitere else "", branchen_links))
    # Fragen
    teile.append('<section id="fragen" class="flaeche">\n  <div class="r">\n    <span class="s-label">Fragen</span>\n    <h2>Häufige Fragen</h2>\n'
                 '  </div>\n  <div class="qa-list r">\n%s\n  </div>\n</section>\n' % qa_liste(x["faq"]))
    # Quellen (wo Rechtsaussagen)
    if x.get("quellen"):
        teile.append('<section id="quellen">\n  <div class="artikel-text">\n    <span class="s-label">Quellen</span>\n    <h2>Quellen und Hinweis</h2>\n'
                     '    <div class="note"><strong>Allgemeine Information, keine Rechtsberatung.</strong> Zuletzt geprüft am %s.</div>\n'
                     '    <ul class="quellen">\n%s\n    </ul>\n  </div>\n</section>\n'
                     % (datum_ch(x["geprueft"]), "\n".join('      <li><a href="%s" rel="noopener" target="_blank">%s</a></li>'
                                                           % (html.escape(q["url"]), html.escape(q["titel"])) for q in x["quellen"])))
    return "".join(teile)


def loesung_dienst(x, url):
    return {"@type": "Service", "@id": url + "#dienst", "name": x["name"], "description": x["lead"], "url": url,
            "serviceType": "Büroautomatisierung", "provider": {"@id": DOMAIN + "/#org"}, "areaServed": SCHWEIZ,
            "availableLanguage": "de-CH", "audience": {"@type": "BusinessAudience", "audienceType": "Unternehmen in der Schweiz"}}


# Seiten der Katalog-Pakete: Paketseite, sonst Produktseite
KATALOG_SEITE = {"mahnwesen": "/mahnwesen/", "anfragen": "/anfragen/", "wartung": "/wartung-service/",
                 "unterlagen": "/unterlagen-einfordern/", "mailassistent": "/produkte/mail-assistent/", "chatbot": "/produkte/website-chatbot/"}


def start_marke(s, zusatz=""):
    # Kennzeichnung, Text nur aus startbereitschaft.json: «Selbst einrichten: …» bzw. «Wir richten ein: …» (ohne Zeitangabe, E-138)
    kopf, _, rest = s["text"].partition(":")
    return ('<p class="start-marke start-%s"><strong>%s</strong>:%s%s</p>'
            % (s["modus"].replace("_", "-"), html.escape(kopf), html.escape(rest), " " + html.escape(zusatz) if zusatz else ""))


GEMEINDE_RAHMEN = {
    "gp.titel": {"de": "Jahrespreis nach Einwohnerzahl", "fr": "Prix annuel selon le nombre d'habitants",
                 "it": "Prezzo annuale secondo il numero di abitanti", "en": "Annual price by population"},
    "gp.sp.ew": {"de": "Einwohnerzahl", "fr": "Nombre d'habitants", "it": "Numero di abitanti", "en": "Population"},
    "gp.sp.preis": {"de": "Preis", "fr": "Prix", "it": "Prezzo", "en": "Price"},
    "gp.pm": {"de": "pro Jahr", "fr": "par an", "it": "all'anno", "en": "per year"},
    "gp.bis": {"de": "bis %s Einwohner", "fr": "jusqu'à %s habitants", "it": "fino a %s abitanti", "en": "up to %s inhabitants"},
    "gp.mehr": {"de": "mehr als %s Einwohner", "fr": "plus de %s habitants", "it": "oltre %s abitanti", "en": "more than %s inhabitants"},
    "gp.anfrage": {"de": "Anfrage per Mail", "fr": "Demande par e-mail", "it": "Richiesta per e-mail", "en": "Enquire by e-mail"},
    "gp.enthalten": {"de": "Enthalten:", "fr": "Compris\u00a0:", "it": "Compreso:", "en": "Included:"},
    "gp.abo": {"de": "Jahresabo per Jahresrechnung, kündbar auf Ende des laufenden Abrechnungsjahres.", "fr": "Abonnement annuel sur facture annuelle, résiliable pour la fin de l'année de facturation en cours.",
               "it": "Abbonamento annuale con fattura annuale, disdicibile alla fine dell'anno di fatturazione in corso.",
               "en": "Annual subscription by annual invoice, cancellable at the end of the current billing year."},
}


def _gp(key, sprache, *werte):
    text = GEMEINDE_RAHMEN[key][sprache]
    return text % werte if werte else text


def mwst_uebersetzt():
    # MWST-Hinweis (E-59) und direkt danach die Klausel für den Fall der MWST-Pflicht (E-60), DE/FR/IT/EN aus katalog.py
    a, b = KT.uebersetze(KT.MWST), KT.uebersetze(KT.MWST_KLAUSEL)
    return {s: a[s] + " " + b[s] for s in a}


def gemeinde_texte():
    """Schlüssel -> {de, fr, it, en} für den Preisbereich auf /gemeinden/ (Beträge und Katalogtexte aus dem Katalog)."""
    sp = ("de", "fr", "it", "en")
    zahl = lambda n, s: "{:,}".format(n) if s == "en" else KT.tausender(n)
    g_einr, _ = KT.einrichtung_preise()
    texte = {k: GEMEINDE_RAHMEN[k] for k in ("gp.titel", "gp.sp.ew", "gp.sp.preis", "gp.pm", "gp.anfrage", "gp.enthalten", "gp.abo")}
    for i, g in enumerate(KT.gemeinde_pakete(), 1):
        texte["gp.z%d" % i] = {s: _gp("gp.bis", s, zahl(g["bis_einwohner"], s)) for s in sp}
    texte["gp.mehr"] = {s: _gp("gp.mehr", s, zahl(KT.gemeinde_pakete()[-1]["bis_einwohner"], s)) for s in sp}
    enth = [KT.uebersetze(x) for x in KT.gemeinde_enthalten()]
    texte["gp.enth"] = {s: ("\u00a0; " if s == "fr" else "; ").join(e[s] for e in enth) + "." for s in sp}
    tx = KT.uebersetze(KT.einrichtung_text("gemeinde"))
    # Lionel 30.12.2026: Einrichtung überall gleich («Selber einrichten: CHF 0. Durch uns: einmalig …»), Betrag der Gemeinde aus dem Katalog
    texte["gp.einr"] = {s: KT.EINRICHTUNG_SATZ[s] % (KT.chf(0), KT.chf(g_einr)) + " " + tx[s] for s in sp}
    a, i_ = KT.START["gemeinde"]["assistent"], KT.START["gemeinde"]["instanz"]
    sa, si = KT.start_uebersetzt(a), KT.start_uebersetzt(i_)
    ta, ti = KT.uebersetze(a["text"]), KT.uebersetze(i_["text"])
    texte["gp.start1"] = {s: sa[s] + " " + ta[s] for s in sp}
    texte["gp.start2"] = {s: si[s] + " " + ti[s] for s in sp}
    texte["gp.mwst"] = mwst_uebersetzt()
    return texte


def gemeinde_preise_html():
    # Preisbereich in der Karte des Abschnitts «Preis» auf /gemeinden/ (auto:g-preise); Deutsch im HTML, FR/IT/EN in auto:kurz
    x = gemeinde_texte()
    d = lambda k: '<span data-i18n="%s">%s</span>' % (k, html.escape(x[k]["de"]))
    zeilen = "\n".join('        <tr><th scope="row">%s</th><td>%s <small>%s</small></td></tr>'
                       % (d("gp.z%d" % i), KT.chf(KT.gemeinde_jahr(g)), d("gp.pm")) for i, g in enumerate(KT.gemeinde_pakete(), 1))
    start = lambda k, modus: ('      <p class="start-marke start-%s" data-i18n="%s">%s</p>'
                             % (modus.replace("_", "-"), k, html.escape(x[k]["de"])))
    return ('      <p class="gp-titel" data-i18n="gp.titel">%s</p>\n'
            '      <table class="gp-stufen"><caption class="sr-only" data-i18n="gp.titel">%s</caption>\n'
            '        <thead><tr><th scope="col" data-i18n="gp.sp.ew">%s</th><th scope="col" data-i18n="gp.sp.preis">%s</th></tr></thead>\n'
            '        <tbody>\n%s\n        <tr><th scope="row">%s</th><td>%s</td></tr>\n        </tbody>\n      </table>\n'
            '      <p class="gp-text"><strong data-i18n="gp.enthalten">%s</strong> <span data-i18n="gp.enth">%s</span></p>\n'
            '      <p class="gp-text"><span data-i18n="gp.abo">%s</span></p>\n'
            '      <p class="gp-text" data-i18n="gp.einr">%s</p>\n'
            # Handy kürzer (Lionel 30.12.2026, Agent F1): die zwei Einrichtungs-Hinweise am Handy hinter «Mehr lesen»
            '      <details class="hz"><summary data-i18n="g.hz.mehr">Mehr lesen</summary>\n%s\n%s\n      </details>\n'
            '      <p class="gp-text gp-klein" data-i18n="gp.mwst">%s</p>'
            % (html.escape(x["gp.titel"]["de"]), html.escape(x["gp.titel"]["de"]), html.escape(x["gp.sp.ew"]["de"]), html.escape(x["gp.sp.preis"]["de"]),
               zeilen, d("gp.mehr"), d("gp.anfrage"), html.escape(x["gp.enthalten"]["de"]), html.escape(x["gp.enth"]["de"]),
               html.escape(x["gp.abo"]["de"]), html.escape(x["gp.einr"]["de"]),
               start("gp.start1", KT.START["gemeinde"]["assistent"]["modus"]), start("gp.start2", KT.START["gemeinde"]["instanz"]["modus"]),
               html.escape(x["gp.mwst"]["de"])))


def gemeinde_preise_js():
    return {k: v for k, v in gemeinde_texte().items()}


def gemeinde_angebot_ld():
    # Gemeinden: AggregateOffer in CHF pro Jahr je Einwohnerstaffel (Katalog; nur Jahresrechnung, Lionel 08.12.2026)
    pakete = KT.gemeinde_pakete()
    return {"@type": "AggregateOffer", "name": "Beteiligungsplattform für Gemeinden", "url": DOMAIN + "/gemeinden/", "priceCurrency": "CHF",
            "lowPrice": min(KT.gemeinde_jahr(g) for g in pakete) // 100, "highPrice": max(KT.gemeinde_jahr(g) for g in pakete) // 100,
            "offerCount": len(pakete), "availability": "https://schema.org/InStock",
            "priceSpecification": [jahr_spez(g["name"], KT.gemeinde_jahr(g)) for g in pakete],
            "description": "Jahrespreis nach Einwohnerzahl, per Jahresrechnung, kündbar auf Ende des laufenden Abrechnungsjahres."}


def kopf_text(slug, n, feld):
    # Konfigurator-Kopf: Texte der Branchenseite; solange das Branchenpaket «bald» ist, der bisherige Stand (tief.solange_bald)
    if n.get("tief") and BN.tief_paket(n, KT, ROOT)["bald"]:
        return n["tief"]["solange_bald"][feld]
    return n[feld]["de"]


def konfigurator_vorwahl():
    # {Branchen-Slug: Katalog-ID des vorgewählten Pakets} aus branchen_neu/<slug>.json (Feld «paket»), für assets/konfigurator-schritte.js
    # Tiefenausbau: das Branchenpaket, sobald es bestellbar ist (solange «bald», bleibt das bisherige Paket vorgewählt)
    def wahl(n):
        return n["tief"]["paket"] if n.get("tief") and not BN.tief_paket(n, KT, ROOT)["bald"] else n["paket"]
    nur_gespraech = json.loads((ROOT / "konfigurator_adaptiv.json").read_text(encoding="utf-8")).get("nur_gespraech", [])  # A20
    return json.dumps({s: wahl(n) for s, n in sorted(BRANCHEN_NEU["branchen"].items()) if n.get("paket") and s not in nur_gespraech},
                      ensure_ascii=False).replace("</", "<\\/")


KA_SYMBOL = {  # Kopf der Baustein-Vorschauen im Konfigurator
    "mahnwesen": '<path d="M7 3h7l4 4v14H7z"/><path d="M14 3v4h4"/><path d="M10 12h5M10 16h5"/>',
    "anfragen": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>',
    "wartung": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/><path d="m9 15 2 2 4-4"/>',
    "unterlagen": '<path d="M12 15V4"/><path d="m7 9 5-5 5 5"/><path d="M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4"/>',
    "offerten": '<path d="M7 3h7l4 4v14H7z"/><path d="M14 3v4h4"/><path d="m10 15 2 2 3-4"/>',
    "paket_basis": '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/><path d="M8 12h8M8 16h5"/>',
    "paket_buero": '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/><path d="M8 12h8M8 16h5"/>',
    "paket_gross": '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/><path d="M8 12h8M8 16h5"/>',
    # Branchenpakete und Module (bisher «bald», Vorschau schon vorbereitet, damit der Build beim Wechsel auf bestellbar nicht abbricht)
    "kanzlei": '<rect x="5" y="3" width="14" height="18" rx="2.5"/><path d="M9 8h6M9 12h6M9 16h3"/>',
    "fristwaechter": '<circle cx="12" cy="13" r="8"/><path d="M12 9v4l2.5 2.5"/><path d="M9 2h6"/>',
    "wartungsheft": '<path d="M5 4h11l3 3v13H5z"/><path d="M9 10h6M9 14h6"/><path d="M12 2v2"/>',
    "gavcheck": '<path d="M9 11l2 2 4-4"/><path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/>',
}
KA_WER_SYMBOL = {
    "gemeinde": '<path d="M3 21h18"/><path d="M5 21V10l7-5 7 5v11"/><path d="M9 21v-6h6v6"/>',
    "unternehmen": '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/><path d="M3 13h18"/>',
}
# Verweise in branchen_neu «weitere» auf Baustein-Seiten -> Katalog-ID (andere Verweise sind keine Bausteine)
KA_WEITERE = {"mail-assistent": "mailassistent", "website-chatbot": "chatbot", "offerten-nachfassen": "offerten", "anfragen": "anfragen",
              "mahnwesen": "mahnwesen", "unterlagen-einfordern": "unterlagen", "wartung-service": "wartung"}


def konfigurator_adaptiv(root):
    # Konfigurator adaptiv (Lionel 11.12.2026): Wahl Gemeinde/Unternehmen, Branche als Chips, je Branche Überschrift, Nutzen und
    # Ablauf mit erfundenen Daten aus branchen_neu/<slug>.json, Bausteine in Branchenreihenfolge (Paket zuerst und vorgewählt,
    # dann die auf der Branchenseite genannten Bausteine, dann die übrigen, «bald» zuletzt). Gemeinde: Texte und Beispielansichten
    # wörtlich aus gemeinden/index.html, Stufen und «Enthalten» aus dem Katalog. Steuerung: assets/konfigurator-schritte.js.
    d = json.loads((root / "konfigurator_adaptiv.json").read_text(encoding="utf-8"))
    bn = BN.lade(root)["branchen"]
    alle = [b["id"] for b in KT.bausteine("unternehmen")]
    frei = [i for i in alle if not KT.bald(i)]
    reihe, namen = {}, {}
    for s, n in bn.items():
        r = [n["paket"]] if n.get("paket") in alle else []
        if n.get("tief") and n["tief"]["paket"] in alle:
            r.insert(0, n["tief"]["paket"])  # Branchenpaket zuerst (solange «bald»: sichtbar, nicht wählbar, am Ende)
        for w in n.get("weitere", []):
            i = KA_WEITERE.get(w.strip("/"))
            if i and i not in r:
                r.append(i)
        r = [i for i in r if i in frei] + [i for i in frei if i not in r] + [i for i in r if i not in frei] + [i for i in alle if i not in r and i not in frei]
        # Entscheid Lionel 30.12.2026 (Korrektur A20): Gesundheitsberufe ohne Paket, nur «Gespräch anfragen»;
        # keine Wartung bei Schulen, Vereinen, Gastro. Bausteine, die nicht in der Reihe stehen, blendet konfigurator-schritte.js aus.
        if s in d.get("nur_gespraech", []):
            r = []
        elif s in d.get("ohne_wartung", []):
            r = [i for i in r if i != "wartung"]
        reihe[s], namen[s] = r, n["name"]["de"]
    reihe[""] = frei + [i for i in alle if i not in frei]
    for bid in frei:
        if bid not in d["vorschau"]:
            raise SystemExit("konfigurator_adaptiv.json: Vorschau für Baustein %s fehlt" % bid)
    e = html.escape
    sortiert = sorted(bn, key=lambda s: bn[s]["name"]["de"].lower().replace("ä", "a").replace("ö", "o").replace("ü", "u"))

    # Ansicht «wer»
    wer = "".join(
        '      <button type="button" class="ka-wer-karte" data-fuer="%s"><span class="ka-wer-ic">%s</span>'
        '<span class="ka-wer-text"><strong>%s</strong><span>%s</span></span><span class="ka-wer-pfeil" aria-hidden="true">%s</span></button>\n'
        % (f, bx_svg(KA_WER_SYMBOL[f], 28), e(d["wer"][f]["titel"]), e(d["wer"][f]["text"]), PFEIL) for f in ("gemeinde", "unternehmen"))
    # Ansicht «branche»: Chips (ohne JavaScript normale Links mit ?branche=)
    chips = "".join('        <a class="ka-chip" href="%s?branche=%s" data-b="%s">%s<span>%s</span></a>\n'
                    % (PK.KONFIGURATOR, s, s, bx_svg(bn[s]["icon"], 16), e(bn[s]["name"]["de"])) for s in sortiert)
    chips += '        <a class="ka-chip ka-chip-ohne" href="%s?branche=andere" data-b="">%s</a>\n' % (PK.KONFIGURATOR, e(d["ansichten"]["branche"]["ohne"]))
    # Ansicht «bausteine»: Kopf je Branche (Texte der Branchenseite)
    t = BN.Texte()
    koepfe = []
    for s in sortiert:
        n = bn[s]
        fluss = BN.fluss_html(t, "ka.%s" % s, [(x["titel"], x["text"]) for x in n["fluss"]["schritte"]])
        koepfe.append(
            '      <article class="ka-branche" data-b="%s" hidden>\n        <div class="ka-branche-text">\n'
            '          <p class="ka-chip-klein">%s<span>%s</span></p>\n          <p class="ka-branche-titel">%s</p>\n          <p>%s</p>\n'
            '          <a class="ka-textlink" href="/branchen/%s/">%s %s</a>\n        </div>\n%s\n      </article>\n'
            % (s, bx_svg(n["icon"], 14), e(n["chip"]["de"]), e(kopf_text(s, n, "h1")), e(kopf_text(s, n, "nutzen")), s, e(d["branche_link"]), PFEIL, fluss))
    koepfe.append('      <article class="ka-branche ka-branche-ohne" data-b="" hidden>\n        <div class="ka-branche-text">\n'
                  '          <p class="ka-branche-titel">%s</p>\n          <p>%s</p>\n        </div>\n      </article>\n'
                  % (e(d["unternehmen_allgemein"]["titel"]), e(d["unternehmen_allgemein"]["text"])))
    rb = sorted(KT.KAT["buendel_rabatt"], key=lambda r: r["ab_bausteine"])
    rabatt = (d["rabatt"] % {"a1": rb[0]["ab_bausteine"], "p1": rb[0]["prozent"], "a2": rb[1]["ab_bausteine"], "p2": rb[1]["prozent"]} + (KT.PAKET_HINWEIS if KT.pakete_sichtbar() else "")) if len(rb) >= 2 else ""
    # Vorschauen je Baustein (erfundene Daten); JavaScript setzt sie in die Karten von konfigurator.js
    vorschauen = []
    for bid in frei:
        v = d["vorschau"][bid]
        zeilen = "".join('<div style="--i:%d"><dt>%s</dt><dd>%s</dd></div>' % (i, e(a), e(b)) for i, (a, b) in enumerate(v["zeilen"]))
        balken = '<div class="ka-balken" style="--w:%d%%"><i></i></div>' % v["balken"] if v.get("balken") else ""
        vorschauen.append(
            '      <figure class="ka-dok" data-vorschau="%s"><div class="ka-dok-innen">'
            '<p class="ka-dok-kopf"><span class="ka-dok-ic">%s</span><b>%s</b><span class="ka-pille">%s</span></p>'
            '<dl>%s</dl>%s<p class="ka-status">%s<span>%s</span></p></div><figcaption>%s</figcaption></figure>\n'
            % (bid, bx_svg(KA_SYMBOL[bid], 15), e(v["kopf"]), e(d["entwurf"]), zeilen, balken, BX_HAKEN, e(v["status"]), e(d["bsp"])))
    # Gemeinde: Stufen aus dem Katalog, Texte und Beispielansichten wörtlich aus gemeinden/index.html
    g = d["gemeinde"]
    stufen = "".join('        <li data-bis="%d"><span>%s</span><b>%s</b> <small>%s</small></li>\n'
                     % (p["bis_einwohner"], e(g["stufe"] % {"n": KT.tausender(p["bis_einwohner"])}), KT.chf(KT.gemeinde_jahr(p)), e(g["pro_jahr"]))
                     for p in sorted(KT.KAT["gemeinde_pakete"], key=lambda p: p["bis_einwohner"]))
    gseite = (root / "gemeinden" / "index.html").read_text(encoding="utf-8")
    gtext = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", gseite)))
    for pflicht in (g["titel"], g["text"], g["mitwirkung_titel"], g["mitwirkung_text"]):
        if pflicht not in gtext:
            raise SystemExit("konfigurator_adaptiv.json: Gemeinde-Text steht nicht auf gemeinden/index.html: %s" % pflicht)
    pf = re.findall(r'<article class="pf-item r">.*?</article>', gseite, flags=re.S)
    if len(pf) != 4:
        raise SystemExit("gemeinden/index.html: vier Beispielansichten «So sieht Mitwirkung aus» erwartet, gefunden %d" % len(pf))
    kacheln = []
    for i, a in enumerate(pf):
        a = a.replace('<article class="pf-item r">', '<article class="pf-item ka-pf">', 1)
        a = re.sub(r'<details class="hz"><summary[^>]*>[^<]*</summary>\n', "", a).replace("\n</details>\n", "\n")  # Handy kürzer nur auf /gemeinden/
        a = re.sub(r'(<div class="pf-text">.*?</p>)(</div>)',
                   lambda m: m.group(1) + '<button type="button" class="ka-pf-knopf" aria-expanded="false" aria-controls="ka-pf-%d">%s</button>'
                   % (i, e(g["zeigen"])) + m.group(2), a, count=1, flags=re.S)
        a = a.replace('<div class="geraet pf-geraet"', '<div class="geraet pf-geraet" id="ka-pf-%d"' % i, 1)
        kacheln.append(a)
    enthalten = "".join("<li>%s</li>" % e(x) for x in KT.gemeinde_enthalten())
    gemeinde_kopf = (
        '    <div class="ka-gemeinde-kopf">\n      <p class="ka-chip-klein">%s<span>%s</span></p>\n'
        '      <p class="ka-branche-titel">%s</p>\n      <p>%s</p>\n    </div>\n'
        % (bx_svg(KA_WER_SYMBOL["gemeinde"], 14), e(g["chip"]), e(g["titel"]), e(g["text"])))
    gemeinde_unten = (
        '    <div class="ka-stufen">\n      <h3>%s</h3>\n      <ol class="ka-stufen-liste">\n%s      </ol>\n    </div>\n'
        '    <div class="ka-mitwirkung">\n      <h3>%s</h3>\n      <p class="klein">%s</p>\n      <div class="ka-pf-raster">\n%s\n      </div>\n'
        '      <p class="ka-enthalten"><strong>%s:</strong></p><ul class="ka-enthalten-liste">%s</ul>\n    </div>\n'
        % (e(g["stufen_titel"]), stufen, e(g["mitwirkung_titel"]), e(g["mitwirkung_text"]), "\n".join(kacheln), e(g["enthalten"]), enthalten))
    js_daten = {"reihe": reihe, "namen": namen, "verborgen": sorted(KT.VERBORGEN), "ansichten": d["ansichten"], "pfad": d["pfad"], "summe": d["summe"],
                "paket": d["paket"], "sprache": d["sprache"], "vorschlag": d["vorschlag"], "pro_monat": d["pro_monat"]}
    return {
        "wer": wer, "chips": chips, "koepfe": "".join(koepfe), "rabatt": e(rabatt), "vorschauen": "".join(vorschauen),
        "gemeinde_kopf": gemeinde_kopf, "gemeinde_unten": gemeinde_unten,
        "gespraech_text": e(d["gespraech"]["text"]), "gespraech_knopf": e(d["gespraech"]["knopf"]), "gespraech_mail": KONTAKT_MAIL, "branche_text": e(d["ansichten"]["branche"]["text"]),
        "wer_titel": e(d["ansichten"]["wer"]["titel"]), "bausteine_titel": e(d["bausteine_titel"]),
        "daten": json.dumps(js_daten, ensure_ascii=False).replace("</", "<\\/"),
    }


def konfigurator_seite(gemeinsam, vorlage_seite, alle_branchen):
    # /konfigurator/ im Layout der Website (Auftrag web 07.12.2026): Markup des Gerüsts (~/ms/saas/katalog/konfigurator_geruest/index.html)
    # mit unveränderten IDs, Logik assets/konfigurator.js (unverändert kopiert), Stil assets/konfigurator.css. noindex, nicht in Sitemap
    # und llms.txt, bis app.meyssens.ch erreichbar ist. Branchenliste: alle Branchenseiten, alphabetisch, value = Slug.
    optionen = "".join('<option value="%s">%s</option>' % (b["slug"], html.escape(b["name"]))
                       for b in sorted(alle_branchen, key=lambda b: b["name"].lower().replace("ä", "a").replace("ö", "o").replace("ü", "u")))
    url = DOMAIN + PK.KONFIGURATOR
    ka = konfigurator_adaptiv(ROOT)
    inhalt = (
        '<link rel="stylesheet" href="/assets/branche.css">\n<link rel="stylesheet" href="/assets/konfigurator.css">\n'
        '<section id="konfigurieren">\n'
        '<div id="konfigurator" class="konf r" data-app="https://app.meyssens.ch" data-assets="/assets/" data-ansicht="wer" data-schritt="1">\n'
        '  <p class="konf-hinweis">Bestellen ist noch nicht offen: Ihre Auswahl besprechen wir im Gespräch. Preise gemäss Katalog %(version)s.</p>\n'
        # E-123 (09.12.2026) hatte 4 Schritte, davon 3 und 4 auf app.meyssens.ch/start. AVV (Lionel 30.12.2026): bis zu seinem Ok nur
        # Schritt 1 und 2, Schritt 2 endet mit «Gespräch anfragen» (/gespraech/); keine Bestellung vom Konfigurator.
        # Gleiche Klassen wie die App (.schritte, .bestell-raster, .zusammenfassung, .knopfleiste). Steuerung: assets/konfigurator-schritte.js
        '  <div class="schritte" role="navigation" aria-label="Schritte">\n'
        '    <p class="schritte-text" id="schritte-text">Schritt 1 von 2</p>\n'
        '    <ol>\n'
        '      <li data-schritt="1" class="aktiv"><span class="schritte-nr">1</span> <span class="schritte-name">Auswahl</span></li>\n'
        '      <li data-schritt="2"><span class="schritte-nr">2</span> <span class="schritte-name">Einrichtung</span></li>\n'
        '    </ol>\n'
        '  </div>\n'
        '  <p id="schritt-meldung" class="fehler schritt-meldung" role="alert"></p>\n'
        '  <div class="bestell-raster">\n'
        '  <div class="bestell-inhalt">\n'
        # Konfigurator adaptiv (Lionel 11.12.2026): Ansichten wer → branche → bausteine bzw. wer → gemeinde (data-ansicht am #konfigurator).
        # Radios «zielgruppe» und Auswahl «branche» des Gerüsts bleiben (konfigurator.js liest sie), gesetzt von konfigurator-schritte.js.
        '  <div class="schritt" data-schritt="1">\n'
        '  <p class="ka-pfad" id="ka-pfad" hidden></p>\n'
        '  <h2 class="schritt-titel" tabindex="-1" id="ka-titel">%(wer_titel)s</h2>\n'
        '  <p class="ka-sprache klein" id="ka-sprache" hidden></p>\n'
        '  <div class="ka-ansicht ka-wer" data-ansicht="wer">\n%(wer)s  </div>\n'
        '  <fieldset class="wahl ka-versteckt" aria-hidden="true"><legend>Für wen?</legend>\n'
        '    <label><input type="radio" name="zielgruppe" value="unternehmen" checked tabindex="-1"> Unternehmen</label>\n'
        '    <label><input type="radio" name="zielgruppe" value="gemeinde" tabindex="-1"> Gemeinde</label>\n'
        '  </fieldset>\n\n'
        '  <section id="teil-unternehmen" aria-labelledby="ka-titel">\n'
        '    <div class="ka-ansicht" data-ansicht="branche">\n      <p class="ka-text">%(branche_text)s</p>\n'
        '      <div class="ka-chips" role="group" aria-label="Branche wählen">\n%(chips)s      </div>\n    </div>\n'
        '    <select id="branche" class="ka-versteckt" aria-hidden="true" tabindex="-1"><option value="">Bitte wählen</option>%(optionen)s</select>\n'
        '    <div class="ka-ansicht" data-ansicht="bausteine">\n%(koepfe)s'
        '      <h3 id="h-bausteine">%(bausteine_titel)s</h3>\n'
        '      <p class="klein ka-rabatt">%(rabatt)s</p>\n'
        '      <p id="fehler-bausteine" class="fehler feld-fehler"></p>\n'
        '      <div id="bausteine" class="karten"></div>\n'
        '      <p id="ka-gespraech" class="ka-gespraech" hidden>%(gespraech_text)s <a class="btn-p" href="mailto:%(gespraech_mail)s">%(gespraech_knopf)s</a></p>\n'
        '    </div>\n'
        '  </section>\n\n'
        '  <section id="teil-gemeinde" hidden aria-labelledby="h-gemeinde">\n'
        '    <h3 id="h-gemeinde" class="ka-versteckt">Ihre Gemeinde</h3>\n'   # Überschrift des Gerüsts; sichtbar ist der Titel der Ansicht
        '%(gemeinde_kopf)s'
        '    <div class="ka-gemeinde-felder">\n'
        '    <div><label for="g-name">Name der Gemeinde</label><input id="g-name" autocomplete="organization" aria-describedby="fehler-g-name">\n'
        '    <p id="fehler-g-name" class="fehler feld-fehler"></p></div>\n'
        '    <div><label for="g-einwohner">Einwohnerzahl</label><input id="g-einwohner" type="number" inputmode="numeric" min="1" aria-describedby="fehler-g-einwohner">\n'
        '    <p id="fehler-g-einwohner" class="fehler feld-fehler"></p></div>\n'
        '    </div>\n'
        '    <p id="g-label" class="klein"></p>\n'
        '%(gemeinde_unten)s'
        '  </section>\n\n'
        '  <p id="zahlweise-gemeinde" class="klein" hidden>Zahlweise: Jahresrechnung mit QR-Zahlteil, kündbar auf Ende des laufenden Abrechnungsjahres.</p>\n'
        '  <fieldset class="wahl" id="zahlweise-wahl"><legend>Zahlweise</legend>\n'
        '    <label><input type="radio" name="zahlweise" value="monat" checked> Monatlich, monatlich kündbar</label>\n'
        '    <label><input type="radio" name="zahlweise" value="jahr"> Jährlich: 12 Monate zum Preis von 10</label>\n'
        '  </fieldset>\n'
        '  </div>\n\n'
        '  <div class="schritt" data-schritt="2" hidden>\n'
        '  <h2 class="schritt-titel" tabindex="-1">Einrichtung</h2>\n'
        '  <fieldset class="einrichtung-wahl"><legend class="sr-only">Wer richtet ein?</legend>\n'
        '    <label class="wahlkarte"><input type="radio" name="einrichtung-art" value="selbst" checked>'
        '<span class="wahlkarte-text"><strong>Selber einrichten</strong><span class="wahlkarte-preis">CHF 0</span>'
        '<span class="klein">Sie richten das Konto mit unserer Anleitung selbst ein.</span></span></label>\n'
        '    <label class="wahlkarte"><input type="radio" name="einrichtung-art" value="uns">'
        '<span class="wahlkarte-text"><strong>Einrichtung durch uns</strong><span class="wahlkarte-preis" id="einrichtung-karte-preis"></span>'
        '<span class="klein" id="einrichtung-karte-text"></span><span class="klein">Termin nach Absprache.</span></span></label>\n'
        '  </fieldset>\n'
        '  <p class="einrichtung-satz">Selber einrichten: CHF 0. Durch uns: einmalig CHF 490.</p>\n'   # mail/Lionel 30.12.2026: Satz überall gleich (= KT.einrichtung_satz(); Test prüft)
        # Checkbox des Gerüsts bleibt (konfigurator.js liest k.einrichtung daraus); die Karten oben setzen sie
        '  <label class="zeile sr-only" aria-hidden="true"><input type="checkbox" id="einrichtung" tabindex="-1"> Einrichtung durch uns (einmalig) <span id="einrichtung-preis"></span></label>\n'
        '  </div>\n'
        '  </div>\n\n'
        '  <aside class="zusammenfassung" aria-label="Zusammenfassung">\n'
        '  <section class="total" aria-live="polite" aria-atomic="true">\n'
        '    <h2 id="ka-paket-titel">Ihr Preis</h2>\n'
        '    <div class="ka-paket" id="ka-paket" hidden></div>\n'
        '    <p class="ka-summe" id="ka-summe" hidden><span class="ka-summe-text"></span><b class="ka-summe-zahl"></b><span class="ka-summe-rabatt"></span></p>\n'
        '    <div id="positionen"></div>\n'
        '    <p id="meldung" class="fehler" role="alert"></p>\n'
        '  </section>\n'
        '  </aside>\n'
        '  </div>\n'
        '  <div class="knopfleiste">\n'
        '    <button type="button" class="btn-s" id="schritt-zurueck" hidden>Zurück</button>\n'
        '    <button type="button" class="btn-p" id="schritt-weiter">Weiter</button>\n'
        '  </div>\n'
        # #weiter des Gerüsts bleibt (konfigurator.js schreibt die Übergabe-Adresse hinein, konfigurator-schritte.js liest die Auswahl daraus),
        # ist aber verborgen und kein Bestellweg mehr (AVV, Lionel 30.12.2026)
        '  <p hidden><a id="weiter" class="knopf" href="#" aria-disabled="true" tabindex="-1">Auswahl</a></p>\n'
        '  <p id="betrieb-hinweis" class="klein"></p>\n'
        '  <div class="ka-vorschauen" id="ka-vorschauen" hidden>\n%(vorschauen)s  </div>\n'
        # Handy: Summe unten am Bildschirm sichtbar, solange die Zusammenfassung ausserhalb des Bildes liegt (Text doppelt, daher aria-hidden)
        '  <p class="ka-leiste" id="ka-leiste" aria-hidden="true" hidden><span></span><b></b></p>\n'
        '  <p class="klein konf-mwst">%(mwst)s</p>\n'
        '</div>\n'
        '</section>\n'
        '<script src="/assets/preis.js" defer></script>\n<script src="/assets/konfigurator.js" defer></script>\n'
        # Vorwahl ?branche=<slug> (Knopf der Branchenseiten): Zuordnung aus den Branchendateien, Skript getrennt von konfigurator.js
        # Vorwahl je Branche (Paket der Branchenseite) und Daten der Ansichten; Steuerung in konfigurator-schritte.js (konfigurator.js unverändert)
        '<script type="application/json" id="konfigurator-vorwahl">%(vorwahl)s</script>\n'
        '<script type="application/json" id="konfigurator-daten">%(daten)s</script>\n'
        '<script src="/assets/konfigurator-schritte.js" defer></script>\n'
        % dict(ka, version=html.escape(KT.VERSION), optionen=optionen, mwst=html.escape("%s Unternehmen: %s. Gemeinden: %s. %s %s" % (KT.ZAHLUNG, KT.ZAHLUNG_U, KT.ZAHLUNG_G, KT.MWST, KT.MWST_KLAUSEL)), vorwahl=konfigurator_vorwahl()))
    kopf, seitenld = seitenkopf((START, ("Preise", "/preise/"), ("Konfigurator", PK.KONFIGURATOR)), "Konfigurator: Bausteine zusammenstellen | Meyssens")
    # Livegang-Schalter bestellen_moeglich (saas_status.json) blendet den Hinweis nicht mehr aus: bis Lionels AVV-Ok gibt es keine Bestellung
    werte = dict(gemeinsam, **kopf, **{
        "titel": "Konfigurator: Bausteine zusammenstellen | Meyssens",
        "beschreibung": html.escape("Bausteine und Grösse wählen oder als Gemeinde die Einwohnerzahl eingeben, den Monatspreis sofort sehen. "
                                    "Jetzt zusammenstellen und ansehen."),
        "url": url, "seo_kopf": '<meta name="robots" content="noindex, follow">\n' + seo_kopf(url), "chip": "Konfigurator",
        "h1": "Zusammenstellen und Preis sehen", "kurzantwort": "",
        "lead": "Bausteine anklicken, Grösse wählen, der Monatspreis steht sofort daneben. Für Gemeinden nach Einwohnerzahl.",
        "inhalt": inhalt, "ld": ld(*seitenld)})
    seite = fuelle(vorlage_seite, werte)
    # Pferd-Stil (zus/Lionel 30.12.2026): gleiche Texte im Kopf .pf-kopf, Gestaltung in assets/seite-pakete.css (nach konfigurator.css);
    # Markup, IDs und Skripte des Konfigurators unverändert
    a = seite.index('<section class="page-hero">')
    b = seite.index("</section>", a) + len("</section>")
    seite = (seite[:a] + '<header class="pf-kopf pk-kopf kf-kopf">\n%s\n  <h1>%s</h1>\n  <p class="pf-lead">%s</p>\n</header>'
             % (kopf["krumen"], html.escape(werte["h1"]), html.escape(werte["lead"])) + seite[b:])
    seite = seite.replace('<link rel="stylesheet" href="/assets/konfigurator.css">\n',
                          '<link rel="stylesheet" href="/assets/konfigurator.css">\n' + PK_CSS + '\n', 1)
    schreibe(PK.KONFIGURATOR.strip("/") + "/index.html", seite)


def paket_teil(e):
    # (Name, «bis 50 Rechnungen pro Monat») eines Paket-Bestandteils; auch für ausgeblendete, nie einzeln angebotene Bausteine (KT.VERBORGEN)
    x = KT.VERBORGEN.get(e["id"]) or KT.baustein(e["id"])
    st = next(s for s in x["staffeln"] if s["id"] == e["staffel"])
    einheit = x.get("einheit_einzahl") if st["bis"] == 1 and x.get("einheit_einzahl") else x["einheit"]
    return x["name"], "bis %s %s" % (KT.tausender(st["bis"]), einheit)


def paket_tabelle(b):
    # Büro-Paket (Feld paket_enthaelt, E-201 N4): keine Grössenwahl, sondern Inhalt mit Grösse je Paket und ein fester Monatspreis
    zeilen = "\n".join('        <tr><th scope="row">%s</th><td>%s</td></tr>'
                       % (html.escape(paket_teil(e)[0]), html.escape(paket_teil(e)[1])) for e in b["paket_enthaelt"])
    return ('      <table class="pz-stufen pz-staffeln"><caption class="sr-only">Inhalt und Monatspreis %s</caption>\n'
            '        <thead><tr><th scope="col">Enthalten</th><th scope="col">Grösse</th></tr></thead>\n      <tbody>\n%s\n'
            '        <tr><th scope="row">Preis</th><td>%s <small>pro Monat</small></td></tr>\n      </tbody></table>\n'
            '      <p class="pz-enthalten">Feste Zusammenstellung.</p>\n'
            % (html.escape(b["name"]), zeilen, KT.chf(b["staffeln"][0]["preis_monat_rappen"])))


def staffel_tabelle(bid, titel):
    zeilen = "\n".join('        <tr><th scope="row">%s</th><td>%s <small>pro Monat</small></td></tr>' % (html.escape(text), KT.chf(rp))
                       for _, text, rp in KT.staffeln(bid))
    return ('      <table class="pz-stufen pz-staffeln"><caption class="sr-only">Monatspreise %s</caption>\n'
            '        <thead><tr><th scope="col">Grösse</th><th scope="col">Preis</th></tr></thead>\n      <tbody>\n%s\n      </tbody></table>\n'
            % (html.escape(titel), zeilen))


# Lionel 29.12.2026: Newsletter und Weiteres bei Anfragen/Wartung «in Vorbereitung», nicht «enthalten» (Stand VERSPRECHEN_UND_STAND.md Nr. 3, Zeile 52)
IN_VORBEREITUNG_KARTE = {
    "anfragen": ["Newsletter an die eigene Kundenliste (mit Abmeldelink)", "Terminbuchung durch Interessenten"],
    "wartung": ["Newsletter an die eigene Kundenliste (mit Abmeldelink)", "Reaktivierung früherer Kundschaft (nur mit Bestätigung des Werbehinweises beim Kauf)",
                "Bewertungsbitte an Kundschaft"],
}


def enthalten_text(bid):
    b = KT.baustein(bid)
    teile = []
    if IN_VORBEREITUNG_KARTE.get(bid):
        teile.append("In Vorbereitung: " + "; ".join(IN_VORBEREITUNG_KARTE[bid]) + ".")
    if b.get("enthaelt"):
        teile.append("Enthalten: " + "; ".join(b["enthaelt"]) + ".")
    # Fristenwache bleibt individuelles Angebot (Entscheid Lionel 07.12.2026), nicht als Katalogleistung zeigen
    bald_liste = [x for x in b.get("enthaelt_bald", []) if "Fristenwache" not in x]
    if bald_liste:
        teile.append("In Vorbereitung: " + "; ".join(bald_liste) + ".")
    return " ".join(teile)


def baustein_karte_preis(b):
    # Karte eines Katalog-Pakets auf /preise/: Staffeln, Enthalten/Bald, Kennzeichnung; «bald» ausgegraut, nicht bestellbar
    bald = KT.bald(b["id"])
    seite = KATALOG_SEITE.get(b["id"])
    name = '<a href="%s">%s</a>' % (seite, html.escape(b["name"])) if seite else html.escape(b["name"])
    enthalten = enthalten_text(b["id"])
    return ('    <article class="pz-baustein%s"%s>\n      <p class="pz-kopf"><span class="s-label">%s</span></p>\n      <h3>%s</h3>\n%s'
            '      <p>%s</p>\n%s%s      %s\n    </article>'
            % (" pf-preis" + (" pz-bald" if bald else (" pf-empfohlen" if b["id"] == "paket_buero" else "")), ' aria-label="%s, bald verfügbar"' % html.escape(b["name"]) if bald else "",
               "Bald verfügbar, noch nicht bestellbar" if bald else ("Empfehlung für Betriebe" if b["id"] == "paket_buero" else "Paket"),
               name, '      <p class="pf-betrag">%s <small>im Monat</small></p>\n' % KT.chf(b["staffeln"][0]["preis_monat_rappen"]) if b.get("paket_enthaelt") and not bald else "",
               html.escape(b["kurz"]),
               paket_tabelle(b) if b.get("paket_enthaelt") else staffel_tabelle(b["id"], b["name"]), '      <p class="pz-enthalten">%s</p>\n' % html.escape(enthalten) if enthalten else "",
               start_marke(KT.start(b["id"]))))


def konfig_knopf(klasse="btn-p"):
    return '<a class="%s" href="%s">%s %s</a>' % (klasse, PK.KONFIGURATOR, PK.KONFIG_KNOPF, PFEIL)


def bedingungen_unternehmen():
    return [x for x in [KT.buendel_text()] if x] + ["Monatsabo monatlich kündbar. " + KT.jahres_text(),
            KT.einrichtung_satz() + " «Einrichtung durch uns»: %s Mit mehreren Paketen: %s, Termin nach Absprache." % (KT.einrichtung_text("unternehmen"), KT.einrichtung_unternehmen_satz()),
            PK.anbindung(), KT.ZAHLUNG + " " + KT.ZAHLUNG_U[0].upper() + KT.ZAHLUNG_U[1:] + ".", KT.MWST + " " + KT.MWST_KLAUSEL]


def gemeinde_tabelle():
    zeilen = "\n".join('      <tr><th scope="row">bis %s Einwohner</th><td>%s <small>pro Jahr</small></td></tr>'
                       % (KT.tausender(g["bis_einwohner"]), KT.chf(KT.gemeinde_jahr(g))) for g in KT.gemeinde_pakete())
    return ('    <table class="pz-stufen"><caption class="sr-only">Jahrespreise für Gemeinden nach Einwohnerzahl</caption>\n'
            '      <thead><tr><th scope="col">Einwohnerzahl</th><th scope="col">Preis</th></tr></thead>\n    <tbody>\n%s\n'
            '      <tr><th scope="row">mehr als %s Einwohner</th><td>Anfrage per Mail</td></tr>\n    </tbody></table>\n'
            % (zeilen, KT.tausender(KT.gemeinde_pakete()[-1]["bis_einwohner"])))


def preis_reihe():
    # (Büro-Pakete, einzelne Bausteine, kommt später) in Katalogreihenfolge
    alle = list(KT.bausteine())
    pakete = [b for b in alle if b.get("paket_enthaelt") and not KT.bald(b["id"])]
    spaeter = [b for b in alle if KT.bald(b["id"])]
    einzeln = [b for b in alle if b not in pakete and b not in spaeter]
    return pakete, einzeln, spaeter


# ---------- Seiten im Pferd-Stil, Gruppe a1 (/unternehmen/, /preise/), Auftrag Lionel 30.12.2026 ----------
# Bausteine aus assets/seiten-pferd.css (pf-drei, pf-ansicht); seitenbezogene Regeln in assets/seite-unternehmen.css.
# Texte nur aus vorhandenen Sätzen der Website, Preise aus katalog.py, Beispiele aus der Kundenkonto-Vorschau (erfundene Namen).
A1_CSS = '<link rel="stylesheet" href="/assets/seite-unternehmen.css?v=a1">\n'


def a1_paketpreise():
    # «Basis CHF 279, Büro-Paket CHF 690 im Monat» (E-273, gleicher Satz wie auf der Startseite), Beträge aus dem Katalog
    p = {b["id"]: KT.chf(b["staffeln"][0]["preis_monat_rappen"]) for b in KT.bausteine() if b.get("paket_enthaelt")}
    return "Basis %s, Büro-Paket %s im Monat" % (p["paket_basis"], p["paket_buero"])


def a1_drei(teile):
    # teile: [(Frage, Antwort, Text, [(url, Knopftext), ...]), ...] -> Block pf-drei
    spalten = []
    for frage, antwort, text, knoepfe in teile:
        kn = "".join('<a class="pf-k" href="%s">%s</a>' % (u, html.escape(t)) for u, t in knoepfe)
        spalten.append('    <div>\n      <p class="pf-frage">%s</p>\n      <p class="pf-antwort">%s</p>\n%s%s    </div>\n'
                       % (html.escape(frage), html.escape(antwort), '      <p>%s</p>\n' % html.escape(text) if text else "",
                          '      <div class="pf-knoepfe a1-knoepfe">%s</div>\n' % kn if kn else ""))
    return ('<section class="pf-abschnitt a1-drei" aria-label="Kurz: Was bekomme ich, was kostet es, nächster Schritt">\n'
            '  <div class="pf-drei">\n%s  </div>\n</section>\n' % "".join(spalten))


# Produktansicht = das Objekt, das heute im Konto entsteht: ein Entwurf mit «Freigeben» (Nachtrag zus 30.12.: keine Ansichten des
# neuen Kontos wie Leiste, «Heute»-Zähler, Zeitachsen). Wortlaut aus dem Kern (bausteine.py ERINNERUNG_TEXT, offerten.py vorlage1),
# Platzhalter mit erfundenen Daten gefüllt.
A1_ENTWURF_MAHNUNG = ("Zahlungserinnerung", "Verwaltung Muster AG", "Zahlungserinnerung: Rechnung R-2026-122", [
    "Guten Tag",
    "Unsere Rechnung R-2026-122 vom 09.12.2026 über CHF 1’245.80 war am 08.01.2027 fällig und ist bei uns noch offen. "
    "Bitte überweisen Sie den Betrag bis 23.01.2027. Falls Sie bereits bezahlt haben, ist diese Nachricht gegenstandslos.",
    "Freundliche Grüsse\nBeispiel Haustechnik GmbH"])
A1_ENTWURF_OFFERTE = ("Nachfrage zur Offerte", "Peter Muster", "Ihre Offerte O-2026-041: Wärmepumpe Werkstatt", [
    "Guten Tag Peter Muster",
    "Haben Sie unsere Offerte O-2026-041 (Wärmepumpe Werkstatt) erhalten? Gerne beantworte ich Ihre Fragen.",
    "Freundliche Grüsse\nBeispiel Haustechnik GmbH"])


def a1_entwurf(entwurf, titel, sub, beschreibung, nach=""):
    art, an, betreff, absaetze = entwurf
    mail = "\n".join("        <p>%s</p>" % html.escape(a).replace("\n", "<br>") for a in absaetze)
    return ('<div class="pf-band"><section class="pf-abschnitt a1-ansicht-abschnitt" id="konto" aria-labelledby="a1-konto-titel">\n'
            '  <h2 id="a1-konto-titel">%s</h2>\n  <p class="pf-sub">%s</p>\n'
            '  <figure class="pf-ansicht a1-ansicht" aria-describedby="a1-konto-text">\n'
            '    <div class="pf-ansicht-leiste"><span>Entwurf · %s</span><span class="pf-beispiel">Beispiel mit erfundenen Daten</span></div>\n'
            '    <div class="pf-ansicht-inhalt">\n'
            '      <p class="a1-mail-kopf"><span>An</span> %s<br><span>Betreff</span> %s</p>\n'
            '      <div class="pf-entwurf">\n%s\n      </div>\n'
            '      <p class="a1-aktionen" aria-hidden="true"><span class="pf-k-klein">Freigeben</span><span class="pf-k-klein">Ändern</span></p>\n'
            '    </div>\n  </figure>\n'
            '  <p class="pf-bild-text" id="a1-konto-text">%s</p>\n</section></div>\n%s'
            % (html.escape(titel), html.escape(sub), html.escape(art), html.escape(an), html.escape(betreff), mail, html.escape(beschreibung), nach))


# ---------- /unternehmen/ neu (B3, Vorgabe Lionel 30.12.2026, Reihenfolge fest) ----------
# 1 Kopf, 2 Ansicht «Im Konto», 3 sechs Bausteine mit Preis, 4 So läuft es ab, 5 Ihre Software behalten Sie, 6 Gespräch anfragen.
# «Abläufe nach Mass» (Karten, Abläufe im Detail, Branchen, Ratgeber, Apps, Vereine, Vorlagen, Anfrage) steht auf MASS_PFAD.
MASS_PFAD = "/ablaeufe-nach-mass/"
STUFE_MASS = ("Abläufe nach Mass", MASS_PFAD)
MASS_STAND = "2026-12-30"
U_ZAHLWORT = {6: "sechs", 7: "sieben", 8: "acht"}
# Anker, die bisher auf /unternehmen/ lagen und jetzt auf MASS_PFAD stehen (Links anderer Seiten leitet ein Skript im Kopf weiter)
MASS_ANKER = ("ueberblick", "ablaeufe", "so-arbeiten-wir", "apps", "branchen", "automatisierungen", "ratgeber", "vorlagen", "vereine", "kontakt", "anfrage")
U_WEITERLEITUNG = ("<script>(function(){var h=location.hash.slice(1);if(h==='produkte')location.replace('/produkte/');"
                   "else if(h==='wege'||/^(%s|ablauf-[a-z0-9-]+)$/.test(h))location.replace('%s'+location.search+'#'+(h==='wege'?'ueberblick':h))})()</script>"
                   % ("|".join(MASS_ANKER), MASS_PFAD))

# Ansicht «Im Konto»: «Heute» kommt im Konto erst ab 12.01.2027 (LISTE_konto_vorschau_fehlt Nr. 5) und ist noch nicht eingeschaltet;
# gezeigt wird die heute laufende Kontoansicht «Entwürfe zur Freigabe» (Kern vorlagen/entwuerfe.html: Art, Empfänger, Betreff, Text,
# «Freigeben und senden», «Verwerfen»). Wortlaut der Mail aus dem Kern (bausteine.py ERINNERUNG_TEXT), erfundene Daten.
U_KONTO_ZEILEN = [("Zahlungserinnerung", "Verwaltung Muster AG", "Rechnung R-2026-122", "fällig"),
                  ("1. Nachfassen Offerte", "Peter Muster", "Offerte O-2026-041", "fällig"),
                  ("Service-Erinnerung", "Anna Beispiel", "Service: Termin vereinbaren", "erledigt")]
U_KONTO_SATZ = ("Im Konto sehen Sie, was Meyssens vorbereitet hat. Sie lesen die fertige Mail, ändern bei Bedarf und geben frei; "
                "sie geht über Ihr eigenes Postfach (Microsoft 365 folgt) hinaus. Antwortet ein Kunde, hört das Nachfassen auf.")


def u_konto():
    art, an, betreff, absaetze = A1_ENTWURF_MAHNUNG
    zeilen = "\n".join(
        '        <li class="pf-zeile%s"><b>%s · %s</b><small>%s</small></li>'
        % (" u-aktiv" if i == 0 else "", html.escape(a), html.escape(w), html.escape(z))  # ohne Status fällig/erledigt: gibt es in der Kernansicht nicht (zus 30.12.)
        for i, (a, w, z, st) in enumerate(U_KONTO_ZEILEN))
    mail = "\n".join("          <p>%s</p>" % html.escape(t).replace("\n", "<br>") for t in absaetze)
    return ('<div class="pf-band"><section class="pf-abschnitt u-konto-abschnitt" id="konto" aria-labelledby="u-konto-titel">\n'
            '  <h2 id="u-konto-titel">Im Konto</h2>\n'
            '  <figure class="pf-ansicht u-konto" aria-describedby="u-konto-text">\n'
            '    <div class="pf-ansicht-leiste"><span>Entwürfe zur Freigabe</span><span class="pf-beispiel">Beispiel mit erfundenen Daten</span></div>\n'
            '    <div class="pf-ansicht-inhalt u-konto-raster">\n'
            '      <ul class="pf-liste u-konto-liste">\n%s\n      </ul>\n'
            '      <div class="u-konto-entwurf">\n'
            '        <p class="a1-mail-kopf"><span>%s</span><br><span>An</span> %s<br><span>Betreff</span> %s</p>\n'
            '        <div class="pf-entwurf">\n%s\n        </div>\n'
            '        <p class="a1-aktionen" aria-hidden="true"><span class="pf-k-klein">Freigeben und senden</span><span class="pf-k-klein">Verwerfen</span></p>\n'
            '      </div>\n    </div>\n  </figure>\n'
            '  <p class="pf-bild-text" id="u-konto-text">%s</p>\n</section></div>\n'
            % (zeilen, html.escape(art), html.escape(an), html.escape(betreff), mail, html.escape(U_KONTO_SATZ)))


# Sechs Bausteine im Büro-Paket: Satz = Kurztext aus dem Katalog, Preise und Mengen aus dem Katalog (wie /preise/), Link auf die Paketseite
U_BAUSTEINE = ("mahnwesen", "offerten", "wartung", "anfragen", "unterlagen", "rechnung_kunde")


def u_bausteine_daten():
    nach_id = {b["id"]: b for b in list(KT.bausteine()) + list(KT.VERBORGEN.values())}
    pfade = {q["katalog"]: q["pfad"] for q in PK.PAKETE if q.get("katalog")}
    daten = []
    for id_ in U_BAUSTEINE:
        b = nach_id[id_]
        st = b["staffeln"]
        if b.get("nur_im_paket"):
            preis, menge = "nur im Büro-Paket", ""
        else:
            preis = "CHF %s im Monat" % " / ".join(KT.chf(x["preis_monat_rappen"]).replace("CHF ", "") for x in st)
            menge = "bis %s %s" % (" / ".join("{:,}".format(x["bis"]).replace(",", "'") for x in st), b["einheit"])
        daten.append({"id": id_, "name": b["name"], "satz": b["kurz"].rstrip(".") + ".", "preis": preis, "menge": menge,
                      "pfad": pfade.get(id_, "/preise/")})
    if [d["name"] for d in daten] != ["Mahnwesen", "Offerten nachfassen", "Wartung und Service", "Anfragen", "Unterlagen einfordern",
                                     "Rechnungen schreiben"] or daten[-1]["preis"] != "nur im Büro-Paket":
        raise SystemExit("/unternehmen/: sechs Bausteine passen nicht zum Katalog")
    return daten


def u_bausteine():
    pakete = {b["id"]: KT.chf(b["staffeln"][0]["preis_monat_rappen"]) for b in KT.bausteine() if b.get("paket_enthaelt")}
    karten = "\n".join(
        '    <article class="u-baustein" id="baustein-%s">\n      <h3><a href="%s">%s</a></h3>\n      <p>%s</p>\n'
        '      <p class="u-preis"><b>%s</b>%s</p>\n    </article>'
        % (d["id"], d["pfad"], html.escape(d["name"]), html.escape(d["satz"]), html.escape(d["preis"]),
           "<br><small>%s</small>" % html.escape(d["menge"]) if d["menge"] else "")
        for d in u_bausteine_daten())
    return ('<section class="pf-abschnitt u-bausteine-abschnitt" id="bausteine" aria-labelledby="u-bausteine-titel">\n'
            '  <h2 id="u-bausteine-titel">Die sechs Bausteine im Büro-Paket</h2>\n'
            '  <p class="pf-sub">Jeden Baustein ausser «Rechnungen schreiben» gibt es auch einzeln. Bausteine, die Sie noch nicht haben, '
            'nehmen Sie jederzeit dazu.</p>\n'
            '  <div class="u-bausteine">\n%s\n  </div>\n'
            '  <p class="u-paketpreis"><b>Büro-Paket %s im Monat</b> mit allen sechs Bausteinen. Basis %s im Monat (Mahnwesen, Offerten nachfassen, '
            'Wartung und Service). Monatlich kündbar, keine MWST (Meyssens ist nicht MWST-pflichtig).</p>\n'
            '  <p class="a1-textlink"><a href="/preise/">Alle Preise ansehen</a></p>\n</section>\n'
            % (karten, pakete["paket_buero"], pakete["paket_basis"]))


def u_bausteine_ld(url):
    # ItemList der sechs Bausteine als Service (ohne Preise; Preise stehen sichtbar auf der Seite und auf /preise/)
    return {"@type": "ItemList", "@id": url + "#bausteine", "name": "Die sechs Bausteine im Büro-Paket",
            "itemListElement": [{"@type": "ListItem", "position": i, "item": {
                "@type": "Service", "@id": url + "#baustein-" + d["id"], "name": d["name"], "description": d["satz"],
                "url": DOMAIN + d["pfad"] if d["pfad"] != "/preise/" else url + "#baustein-" + d["id"],
                "provider": {"@id": DOMAIN + "/#org"}, "areaServed": SCHWEIZ, "availableLanguage": "de-CH",
                "serviceType": "Büroarbeit als Entwurf zur Freigabe"}}
                for i, d in enumerate(u_bausteine_daten(), 1)]}


# So läuft es ab: Sätze aus der Startseite («So läuft es ab»), Endtext 01/02 und den Bedingungen von /preise/
U_SCHRITTE = (("Paket wählen", "Sie wählen ein Büro-Paket oder einzelne Pakete im Monatsabo und sehen die Monatssumme."),
              ("Einrichten", "Sie richten das Konto selbst ein, oder wir übernehmen es: Postfach, Kundenliste und Vorlagen. "
                             "Selber einrichten: CHF 0. Durch uns: einmalig CHF 490."),
              ("Freigeben", "Meyssens bereitet Entwürfe vor. Was Ihren Betrieb verlässt, geben Sie frei."),
              ("Monatlich kündbar", "Das Monatsabo ist auf Ende des laufenden Monats kündbar."))


def u_ablauf():
    if KT.einrichtung_unternehmen_satz().split(" (")[0] != "CHF 490":
        raise SystemExit("/unternehmen/: Einrichtungspreis passt nicht zum Katalog")
    schritte = "\n".join('    <li><span class="u-nr" aria-hidden="true">%d</span><div><h3>%s</h3><p>%s</p></div></li>'
                         % (i, html.escape(t), html.escape(p)) for i, (t, p) in enumerate(U_SCHRITTE, 1))
    return ('<div class="pf-band"><section class="pf-abschnitt u-ablauf-abschnitt" id="ablauf" aria-labelledby="u-ablauf-titel">\n'
            '  <h2 id="u-ablauf-titel">So läuft es ab</h2>\n  <ol class="u-schritte">\n%s\n  </ol>\n</section></div>\n' % schritte)


# Endtext 01 «Ihre Software behalten Sie», 1:1
U_SOFTWARE = ('<section class="pf-abschnitt u-text" id="software" aria-labelledby="u-software-titel">\n'
              '  <h2 id="u-software-titel">Ihre Software behalten Sie</h2>\n'
              '  <p class="pf-sub">Kundenliste und offene Rechnungen lesen wir als CSV-Datei ein, zum Beispiel aus Excel. Zahlungen gleicht Meyssens '
              'über die Bankdatei aus Ihrem E-Banking ab. Direkte Anbindungen an andere Programme sind in Vorbereitung.</p>\n</section>\n')


def u_mass():
    # «Abläufe nach Mass» nur als Link; die leeren Anker halten bestehende Links anderer Seiten gültig (Skript im Kopf leitet weiter)
    anker = "".join('<span id="%s"></span>' % a for a in MASS_ANKER)
    return ('<section class="pf-abschnitt u-text u-mass-link" aria-labelledby="u-mass-titel">%s\n'
            '  <h2 id="u-mass-titel">Abläufe nach Mass</h2>\n'
            '  <p class="pf-sub">Andere Abläufe richten wir nach Absprache ein; sie gehören nicht zum Monatsabo.</p>\n'
            '  <p class="a1-textlink"><a href="%s">Abläufe nach Mass ansehen</a></p>\n</section>\n' % (anker, MASS_PFAD))


U_GESPRAECH = ('<section class="pf-abschnitt u-gespraech" id="gespraech" aria-labelledby="u-gespraech-titel">\n'
               '  <h2 id="u-gespraech-titel">Gespräch anfragen</h2>\n'
               '  <p class="pf-sub">Sie sehen am Beispiel Ihres Betriebs, was Meyssens vorbereitet.</p>\n'
               '  <div class="pf-knoepfe"><a class="pf-k pf-k-haupt" href="/gespraech/">Gespräch anfragen</a></div>\n</section>\n')


def a1_ablaeufe_unternehmen(ablaeufe):
    # Endtext 01 «Abläufe nach Mass»: Rapport-Karte ausblenden (E-273), «Dashboards und Berichte» heisst «Rückblick» (A30)
    return dict(ablaeufe, unternehmen=[dict(x, titel="Rückblick") if x["id"] == "auswertung" else x
                                       for x in ablaeufe["unternehmen"] if x["id"] != "auftrag-rechnung"])


def a1_auto_karten(ablaeufe):
    # Karten unverändert, je Karte gekennzeichnet «Ablauf nach Mass, nicht im Abo»
    k = auto_karten(a1_ablaeufe_unternehmen(ablaeufe))
    return k.replace('\n      <h3>', '\n      <p class="a1-mass">Ablauf nach Mass, nicht im Abo</p>\n      <h3>')


# Endtext 02 (mail 30.12.2026), Zahlen aus Katalog 2026-12-28.6; a1_endtext_pruefen() vergleicht mit katalog.py
A1_PAKETE = [("Basis", "CHF 279", "Mahnwesen, Offerten nachfassen, Wartung und Service."),
             ("Büro-Paket", "CHF 690", "Die sechs Bausteine: dazu Anfragen, Unterlagen einfordern, Rechnungen schreiben."),
             ("Büro-Paket Gross", "CHF 1'190", "Die sechs Bausteine mit den grösseren Mengen.")]
A1_EINZELN = [("Mahnwesen", "129 / 229 / 379", "bis 50 / 200 / 1'000 Rechnungen pro Monat"),
              ("Offerten nachfassen", "119 / 219 / 369", "bis 30 / 100 / 400 Offerten pro Monat"),
              ("Wartung und Service", "119 / 229 / 379", "bis 300 / 1'500 / 5'000 Kundinnen und Kunden in der Liste"),
              ("Anfragen", "199 / 329 / 529", "bis 50 / 200 / 600 Anfragen pro Monat"),
              ("Unterlagen einfordern", "149 / 249 / 399", "bis 50 / 200 / 1'000 Empfängerinnen und Empfänger"),
              # zus 30.12.: Katalog gilt (nur_im_paket) -> ohne Einzelpreis
              ("Rechnungen schreiben", "", "nur im Büro-Paket")]
A1_BEDINGUNGEN = [
    ("Einrichtung", "Sie richten das Konto selbst ein, oder wir übernehmen es: Postfach, Kundenliste und Vorlagen. Selber einrichten: CHF 0. "
                    "Durch uns: einmalig CHF 490 für ein Paket, CHF 990 für zwei, CHF 1'500 ab drei; ein Büro-Paket zählt als eines."),
    ("Abrechnung und Kündigung", "Monatlich oder jährlich im Voraus; jährlich zahlen Sie zwölf Monate zum Preis von zehn. Das Monatsabo ist auf Ende "
                                 "des laufenden Monats kündbar, das Jahresabo auf Ende des laufenden Abrechnungsjahres. Alle Preise in CHF; "
                                 "Meyssens ist nicht MWST-pflichtig."),
    ("In Vorbereitung", "Newsletter an die eigene Kundenliste (mit Abmeldelink)."),
]


def a1_endtext_pruefen():
    # Endtext-Preise müssen dem Katalog entsprechen, sonst Abbruch (keine Preise erfinden)
    nach_name = {b["name"]: b for b in list(KT.bausteine()) + list(KT.VERBORGEN.values())}  # Rechnungen schreiben: nur_im_paket (verborgen)
    for e, b_, _ in A1_PAKETE:
        if KT.chf(nach_name["Büro-Paket Basis" if e == "Basis" else e]["staffeln"][0]["preis_monat_rappen"]) != b_:
            raise SystemExit("Endtext 02: Paketpreis %s passt nicht zum Katalog" % e)
    for n, pr_, _ in A1_EINZELN:
        if not pr_:
            if not nach_name[n].get("nur_im_paket"):
                raise SystemExit("Endtext 02: %s ohne Einzelpreis, aber einzeln bestellbar" % n)
            continue
        ist = " / ".join(KT.chf(st["preis_monat_rappen"]).replace("CHF ", "") for st in nach_name[n]["staffeln"])
        if ist != pr_:
            raise SystemExit("Endtext 02: %s %s, Katalog %s" % (n, pr_, ist))
    if KT.einrichtung_unternehmen_satz().split(";")[0] != "CHF 490 (1 Paket), CHF 990 (2 Pakete), CHF 1'500 (ab 3 Paketen)":
        raise SystemExit("Endtext 02: Einrichtungspreise passen nicht zum Katalog")


# /preise/ im Pferd-Stil, Vorgabe Lionel 30.12.2026 (Agent B2): genau sechs Teile in dieser Reihenfolge, sonst nichts:
# 1 Kopf (h1, Nutzensatz, Knöpfe), 2 drei Pakete, 3 Bausteine als Tabelle, 4 Einrichtung und Kündigung, 5 fünf Fragen, 6 Gespräch anfragen.
# Gemeinden nur als Link. Texte aus Endtext 02 (A1_PAKETE, A1_EINZELN, A1_BEDINGUNGEN, von a1_endtext_pruefen() gegen den Katalog geprüft)
# und vorhandenen Sätzen; Mengen und Paketinhalt aus katalog.py. Stile: assets/seite-preise.css.
PREISE_CSS = '<link rel="stylesheet" href="/assets/seite-preise.css?v=b2">\n'


def text_esc(x):
    # Textknoten: Apostroph in Beträgen (CHF 1'190) bleibt lesbar im Quelltext
    return html.escape(x, quote=False)


def preise_im_paket():
    # Baustein-ID -> [(Paketname kurz, Grösse)], aus dem Feld paket_enthaelt der Büro-Pakete im Katalog
    r = collections.defaultdict(list)
    for p in KT.bausteine():
        for e in p.get("paket_enthaelt") or []:
            r[e["id"]].append(("Basis" if p["id"] == "paket_basis" else p["name"], e["staffel"].upper()))
    return r


def preise_tabelle():
    nach_name = {b["name"]: b for b in list(KT.bausteine()) + list(KT.VERBORGEN.values())}
    im_paket = preise_im_paket()
    zeilen = []
    for n, pr_, _ in A1_EINZELN:
        b = nach_name[n]
        pakete = ", ".join("%s (%s)" % (p, g) for p, g in im_paket.get(b["id"], [])) or "–"
        if pr_:
            st = KT.staffeln(b["id"])
            menge = re.sub(r"^bis [\d']+ ", "", st[0][1])
            einzeln = '<ul class="pr-staffel">%s</ul>' % "".join(
                "<li><b>%s</b> %s <span>%s</span></li>" % (k.upper(), KT.chf(r_), text_esc(re.match(r"bis [\d']+", t).group(0)))
                for k, t, r_ in st)
        else:
            menge, einzeln = "", '<span class="pr-nur">nicht einzeln</span>'
        zeilen.append('      <tr><th scope="row">%s%s</th><td data-titel="Preis einzeln">%s</td><td data-titel="im Paket">%s</td></tr>'
                      % (text_esc(n), '<small>%s</small>' % text_esc(menge) if menge else "", einzeln, text_esc(pakete)))
    return ('  <div class="pr-tabelle-wrap"><table class="pf-tabelle pr-tabelle"><caption class="sr-only">Einzelne Bausteine: '
            'Monatspreis je Grösse S / M / L und enthalten im Paket</caption>\n'
            '    <thead><tr><th scope="col">Baustein</th><th scope="col">Preis einzeln im Monat</th><th scope="col">im Paket</th></tr></thead>\n'
            '    <tbody>\n%s\n    </tbody></table></div>\n' % "\n".join(zeilen))


def preise_inhalt(krumen, faq):
    bed = dict((t, x) for t, x in A1_BEDINGUNGEN)
    pakete = "\n".join(
        '    <article class="pf-preis%s"><h3>%s%s</h3><p class="pf-betrag">%s <small>im Monat</small></p><p>%s</p></article>'
        % (" pf-empfohlen" if e == "Büro-Paket" else "", text_esc(e), ' <span class="pr-empfohlen">empfohlen</span>' if e == "Büro-Paket" else "",
           text_esc(b_), text_esc(t)) for e, b_, t in A1_PAKETE)
    return (
        '<header class="pf-kopf pr-kopf">\n%s\n  <h1>Feste Preise, monatlich kündbar</h1>\n'
        '  <p class="pf-lead">Sie wissen vorher, was es kostet, und können jeden Monat aufhören.</p>\n'
        '  <div class="pf-knoepfe"><a class="pf-k pf-k-haupt" href="/gespraech/">Gespräch anfragen</a>'
        '<a class="pf-k" href="%s">%s</a></div>\n</header>\n\n' % (krumen, PK.KONFIGURATOR, PK.KONFIG_KNOPF) +
        '<section class="pf-abschnitt pr-abschnitt" id="pakete" aria-labelledby="pr-pakete">\n  <h2 id="pr-pakete">Drei Pakete</h2>\n'
        '  <div class="pf-preise pr-pakete">\n%s\n  </div>\n'
        '  <p class="pr-notiz">Monatsabo, auf Ende des laufenden Monats kündbar. In Basis und Büro-Paket ist jeweils Grösse S enthalten, '
        'im Büro-Paket Gross Grösse M.</p>\n</section>\n\n' % pakete +
        '<section class="pf-abschnitt pr-abschnitt" id="bausteine" aria-labelledby="pr-bausteine">\n  <h2 id="pr-bausteine">Einzelne Bausteine</h2>\n'
        '  <p class="pf-sub">Drei Grössen je Baustein; die Grösse richtet sich nach der Menge.</p>\n' + preise_tabelle() + '</section>\n\n' +
        '<section class="pf-abschnitt pr-abschnitt" id="bedingungen" aria-labelledby="pr-bedingungen">\n'
        '  <h2 id="pr-bedingungen">Einrichtung und Kündigung</h2>\n  <div class="pr-bedingungen">\n'
        '    <div><h3>Einrichtung</h3><p>%s</p></div>\n    <div><h3>Abrechnung und Kündigung</h3><p>%s</p></div>\n  </div>\n'
        '  <p class="pr-notiz">In Vorbereitung: %s</p>\n'
        '  <p class="pr-notiz">Für Gemeinden gibt es ein eigenes Angebot: <a href="/gemeinden/">Bürgerbeteiligung für Gemeinden</a>.</p>\n</section>\n\n'
        % (text_esc(bed["Einrichtung"]), text_esc(bed["Abrechnung und Kündigung"]), text_esc(bed["In Vorbereitung"])) +
        '<section id="fragen" class="pf-abschnitt pr-abschnitt" aria-labelledby="pr-fragen">\n  <h2 id="pr-fragen">Häufige Fragen</h2>\n'
        '  <div class="pr-fragen">\n%s\n  </div>\n</section>\n\n' % qa_liste(faq) +
        '<div class="pf-band"><section class="pf-abschnitt pr-schluss" id="gespraech" aria-labelledby="pr-gespraech">\n'
        '  <h2 id="pr-gespraech">Fragen zu den Preisen?</h2>\n'
        '  <p class="pf-sub">Sie erhalten eine Antwort per E-Mail. Gespräche per Video oder Telefon nach Vereinbarung.</p>\n'
        '  <div class="pf-knoepfe"><a class="pf-k pf-k-haupt" href="/gespraech/">Gespräch anfragen</a></div>\n</section></div>\n')


def preise_faq():
    # Genau fünf Fragen (Vorgabe Lionel 30.12.2026), nur aus vorhandenen Sätzen (Katalog, Endtexte 01/02, bisherige Preis-FAQ)
    return [
        {"frage": "Wie lange läuft das Abo?", "antwort": "Das Monatsabo ist auf Ende des laufenden Monats kündbar. " + KT.jahres_text()},
        {"frage": "Wer richtet das Konto ein?", "antwort": KT.einrichtung_text("unternehmen")
                   + " Das ist freiwillig; Sie können das Konto auch selbst einrichten."},
        {"frage": "Welche Grösse brauche ich?", "antwort": "Die Grösse richtet sich nach der Menge, zum Beispiel Rechnungen oder Anfragen pro Monat. "
                   "Bausteine, die Sie noch nicht haben, nehmen Sie jederzeit dazu."},
        {"frage": "Muss ich meine Software wechseln?", "antwort": "Nein. Kundenliste und offene Rechnungen lesen wir als CSV-Datei ein, zum Beispiel "
                   "aus Excel. Zahlungen gleicht Meyssens über die Bankdatei aus Ihrem E-Banking ab. Direkte Anbindungen an andere Programme "
                   "sind in Vorbereitung."},
        {"frage": "Wie bezahle ich?", "antwort": KT.ZAHLUNG + " Monatlich oder jährlich im Voraus."},
    ]


# Formularfeld «Wie haben Sie von uns erfahren?» (Code wie im Branch werkzeuge; hier nur im Formular von /garage/,
# siehe MERGE_HINWEIS.md). Vorbelegung aus utm_source und Feld «kampagne» setzt assets/demos.js.
# --- Pakete für Unternehmen (pakete.py, Entscheid 24.11.2026): Paketseiten, Paketkarten, Preise ------------------------
ANIM_NOCHMAL = ('<button type="button" class="anim-nochmal" data-anim-nochmal hidden><svg width="14" height="14" viewBox="0 0 24 24" '
                'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
                '<path d="M3 12a9 9 0 1 0 3-6.7"/><path d="M3 4v5h5"/></svg>Nochmal abspielen</button>')
PAKET_KOPF = ABLAUF_KOPF + '\n<link rel="stylesheet" href="/assets/pakete.css">'


def hm(minuten):
    return "%d h %02d Min." % divmod(minuten, 60) if minuten >= 60 else "%d Min." % minuten


def paket_ablauf(p, kompakt=False, schleife=False):
    # Ablauf als animierte Kette (CSS, data-anim="paket" über demos.js): Schritte leuchten nacheinander auf, Linie wächst
    knoten = "\n".join(
        '      <li class="pk-knoten%s" style="--i:%d"><span class="pk-ic">%s</span><span class="pk-t"><b>%s</b>%s</span></li>'
        % (" pk-ziel" if i == len(p["schritte"]) - 1 else "", i, lz_symbol(x["symbol"]), html.escape(x["titel"]),
           "" if kompakt else '<small>%s</small>' % html.escape(x["zeile"]))
        for i, x in enumerate(p["schritte"]))
    aria = "Ablauf: " + ", dann ".join(x["titel"] for x in p["schritte"]) + "."
    if schleife:
        # Endlosschleife (demos.js, data-schleife): Stufe für Stufe, Punkt wandert mit, Pause am Ende. Ohne JS oder bei reduzierter Bewegung: Endzustand
        return ('    <figure class="pk-ablauf pk-schleife%s" data-schleife role="img" aria-label="%s">\n      <ol aria-hidden="true">\n'
                '      <li class="pk-spur"><i></i></li>\n      <li class="pk-puls"><span><i></i></span></li>\n%s\n      </ol>\n'
                '      <figcaption class="anim-fuss"><span>Beispiel mit erfundenen Daten</span></figcaption>\n    </figure>\n'
                % (" pk-fuenf" if len(p["schritte"]) == 5 else "", html.escape(aria), knoten))
    return ('    <figure class="pk-ablauf%s" data-anim="paket" role="img" aria-label="%s">\n      <ol aria-hidden="true">\n'
            '      <li class="pk-spur"><i></i></li>\n%s\n      </ol>\n%s    </figure>\n'
            % ((" pk-kompakt" if kompakt else "") + (" pk-fuenf" if len(p["schritte"]) == 5 else ""), html.escape(aria), knoten,
               "" if kompakt else '      <figcaption class="anim-fuss"><span>Beispiel mit erfundenen Daten</span> %s</figcaption>\n' % ANIM_NOCHMAL))


def paket_preis(p, knopf=True):
    # Preis aus dem Katalog (Staffeln, Kennzeichnung); «Offerten nachfassen» ist nicht im Katalog: ohne Preis, Anfrage per Mail
    bid = p.get("katalog")
    if not bid:
        return ('    <div class="pk-preis">\n      <p class="pkt-zahl"><span>Preis</span><b>Anfrage per Mail</b></p>\n'
                '      <ul class="pk-bedingungen"><li>%s</li><li>%s</li></ul>\n%s    </div>\n'
                % (html.escape(PK.NICHT_IM_KATALOG), "Geplant als Funktion des Pakets Anfragen (bald).",
                   '      <a class="btn-p" href="#kontakt" data-thema="%s">Per Mail anfragen %s</a>\n' % (html.escape(p["thema"]), PFEIL) if knopf else ""))
    zeilen = "".join('      <p class="pkt-zahl"><span>%s</span><b>%s <small>pro Monat</small></b></p>\n' % (html.escape(text), KT.chf(rp))
                     for _, text, rp in KT.staffeln(bid))
    enthalten = enthalten_text(bid)
    return ('    <div class="pk-preis%s">\n%s%s'
            '      <ul class="pk-bedingungen">%s%s</ul>\n      %s\n'
            '      <p class="pk-beispiel"><a href="%s#ablauf">Beispiel mit erfundenen Daten ansehen</a></p>\n%s    </div>\n'
            % (" pk-bald" if KT.bald(bid) else "",
               '      <p class="pk-bald-hinweis"><strong>Bald verfügbar</strong>, noch nicht bestellbar.</p>\n' if KT.bald(bid) else "", zeilen,
               "".join("<li>%s</li>" % html.escape(x) for x in bedingungen_unternehmen()),
               "<li>%s</li>" % html.escape(enthalten) if enthalten else "", start_marke(KT.start(bid)),
               p["pfad"] if not knopf else "", '      %s\n' % konfig_knopf() if knopf else ""))


def paket_beispielrechnung(p):
    b = p["beispiel"]

    def spalte(art, titel, zeilen):
        summe = sum(z[2] for z in zeilen)
        return ('    <div class="pk-br-spalte pk-br-%s">\n      <h3>%s</h3>\n      <table><tbody>\n%s\n      <tr class="pk-br-summe"><th scope="row">'
                'Pro Monat</th><td></td><td>%s</td></tr>\n      </tbody></table>\n    </div>\n'
                % (art, titel, "\n".join('      <tr><th scope="row">%s</th><td>%s</td><td>%s</td></tr>' % (html.escape(t), html.escape(r), hm(m))
                                       for t, r, m in zeilen), hm(summe)))
    return (kopf_mitte("beispielrechnung", "Beispielrechnung", "Vorher und nachher: eine Beispielrechnung",
                       "Mit angenommenen Werten, kein Ergebnis eines Kunden. Ihre eigenen Zahlen klären wir im Gespräch.") +
            '  <div class="pk-br r">\n    <p class="pk-br-schild"><span class="beispiel">Beispielrechnung</span> %s</p>\n%s%s  </div>\n</section>\n'
            % (html.escape(b["annahme"]), spalte("vorher", "Vorher, von Hand", b["vorher"]), spalte("nachher", "Nachher, mit dem Paket", b["nachher"])))


def paket_inhalt(p):
    schritte = "\n".join('    <div class="feat"><h3>%s</h3><p>%s</p></div>' % (html.escape(x["titel"]), html.escape(x["text"])) for x in p["schritte"])
    return (kopf_mitte("ablauf", "Ablauf", "So läuft es ab", klasse="") +
            '  <div class="pk-buehne r">\n%s  </div>\n  <div class="feat-grid vier r">\n%s\n  </div>\n</section>\n' % (paket_ablauf(p), schritte) +
            kopf_mitte("leistungen", "Im Paket" if p.get("katalog") else "Umfang", "Was dazugehört") +
            '  <div class="feat-grid vier r">\n%s\n  </div>\n%s</section>\n' % ("\n".join(karte("", t, x) for t, x in p["leistungen"]),
                ('  <p class="u-hinweis r">Passt für: %s.</p>\n' % html.escape(p["fuer"]) if p.get("fuer") else "") +
                # E-243: Was noch fehlt, einmal pro Seite nach der Leistungsliste, nie im Fliesstext
                ('  <p class="kommt-naechstes r">Kommt als Nächstes (in Vorbereitung): %s</p>\n' % html.escape(p["kommt"]) if p.get("kommt") else "")) +
            "" +  # Beispielrechnung entfernt (Entscheid Lionel 30.12.2026, E-222, Korrektur A17)
            kopf_mitte("preis", "Preis", "Monatspreis und Start", klasse="flaeche") +
            '  <div class="pk-preis-raster r">\n%s    <div class="pk-weg">\n%s    </div>\n  </div>\n</section>\n'
            % (paket_preis(p), lz_ablauf(PK.START_WEG)) +
            '<section id="weitere">\n  <div class="kopf-mitte r">\n    <span class="s-label">Pakete</span>\n    <h2>Weitere Pakete</h2>\n  </div>\n'
            '  <div class="feat-grid r">\n%s\n  </div>\n  <p class="u-hinweis r"><a href="/preise/">Alle Preise</a> · <a href="/automatisierung/">Übersicht Automatisierung</a></p>\n</section>\n'
            % "\n".join(link_kachel(q["pfad"], "Bald verfügbar" if KT.bald(q["katalog"]) else "", q["name"], q["kurz"], "Mehr zum Paket")
                        for q in PK.KATALOG_PAKETE if q is not p) +
            '<section id="fragen" class="flaeche">\n  <div class="r">\n    <span class="s-label">Fragen</span>\n    <h2>Häufige Fragen</h2>\n'
            '  </div>\n  <div class="qa-list r">\n%s\n  </div>\n</section>\n' % qa_liste(p["faq"]))


def pakete_karten(titel="Pakete im Monatsabo, nach Ergebnis", lead=""):
    # Karten der Katalog-Pakete mit eigener Seite (Leitseite /automatisierung/)
    karten = "\n".join(
        '    <article class="pk-karte" style="--k:%d">\n      <span class="s-label">%s</span>\n      <h3><a href="%s">%s</a></h3>\n'
        '      <p>%s</p>\n%s    <p class="pkt-zahl"><span>%s</span><b>ab %s <small>pro Monat</small></b></p>\n      %s\n'
        '      <p class="pk-links"><a class="btn-s" href="%s">Mehr zum Paket</a></p>\n    </article>'
        % (i, "Bald verfügbar" if KT.bald(q["katalog"]) else "Paket", q["pfad"], html.escape(q["name"]), html.escape(q["kurz"]),
           paket_ablauf(q, kompakt=True), html.escape(KT.staffeln(q["katalog"])[0][1]), KT.chf(KT.ab_monat(q["katalog"])),
           start_marke(KT.start(q["katalog"])), q["pfad"])
        for i, q in enumerate(PK.KATALOG_PAKETE))
    return (kopf_mitte("pakete", "Pakete", titel, lead or ("Monatsabo je Paket, monatlich kündbar. " + KT.einrichtung_satz() + " " + KT.buendel_text()).strip(), klasse="") +
            '  <div class="pk-karten r">\n%s\n  </div>\n  <p class="u-hinweis r"><a href="/preise/">Alle Preise und Staffeln</a> · %s</p>\n</section>\n'
            % (karten, html.escape(PK.anbindung())))


def monat_spez(name, rappen):
    franken = rappen / 100
    return {"@type": "UnitPriceSpecification", "name": name, "price": int(franken) if franken == int(franken) else franken,
            "priceCurrency": "CHF", "unitCode": "MON", "referenceQuantity": {"@type": "QuantitativeValue", "value": 1, "unitCode": "MON"}}


def jahr_spez(name, rappen):
    s = monat_spez(name, rappen)
    s["unitCode"] = "ANN"
    s["referenceQuantity"]["unitCode"] = "ANN"
    return s


def angebot_ld(p):
    # Katalog-Paket: AggregateOffer mit lowPrice/highPrice und priceSpecification pro Monat (unitCode MON) je Staffel.
    # Auftragserfassung (nicht im Katalog): Offer mit Einrichtung und kleinster Monatsstufe aus pakete.py, unverändert.
    bid = p.get("katalog")
    if bid:
        st = KT.staffeln(bid)
        franken = [r / 100 for _, _, r in st]
        return {"@type": "AggregateOffer", "url": DOMAIN + p["pfad"], "priceCurrency": "CHF",
                "lowPrice": int(min(franken)), "highPrice": int(max(franken)), "offerCount": len(st),
                "availability": "https://schema.org/PreOrder" if KT.bald(bid) else "https://schema.org/InStock",
                "priceSpecification": [monat_spez("%s %s" % (p["name"], text), r) for _, text, r in st],
                "description": "Monatsabo, monatlich kündbar. " + KT.einrichtung_satz() + " " + KT.jahres_text()}
    monat = "CHF %d" % p["stufen"][0][1]
    spez = [{"@type": "UnitPriceSpecification", "name": "Einrichtung", "price": chf_zahl(p["einrichtung"]), "priceCurrency": "CHF"},
            monat_spez("Betrieb", chf_zahl(monat) * 100)]
    return {"@type": "Offer", "url": DOMAIN + p["pfad"], "priceCurrency": "CHF", "price": chf_zahl(p["einrichtung"]),
            "availability": "https://schema.org/InStock", "priceSpecification": spez, "description": "Richtpreis ab, monatlich kündbar."}


def paket_dienst(p, url):
    extra = {"offers": angebot_ld(p)} if p.get("katalog") or p.get("stufen") else {}
    return {**extra, "@type": "Service", "@id": url + "#dienst", "name": ("Paket " if p.get("katalog") else "") + p["name"], "description": p["lead"], "url": url,
            "serviceType": "Büroautomatisierung", "provider": {"@id": DOMAIN + "/#org"}, "areaServed": SCHWEIZ,
            "availableLanguage": "de-CH", "audience": {"@type": "BusinessAudience", "audienceType": "Unternehmen in der Schweiz"}}


# --- Paketseiten im Pferd-Stil (Auftrag Lionel über zus 30.12.2026) ------------------------------------------------------
# Kopf je Paket: Endtext 04 von mail (ENDTEXTE_hauptseiten_20261230/04_pakete-und-bausteine.md) 1:1; Preise nur als Verweis
# auf /preise/. Produktansicht .pf-ansicht: Wortlaut der Entwürfe wie im Kern (bausteine.py, offerten.py, unterlagen.py,
# servicetexte_branchen.json), Daten erfunden wie in der Kundenkonto-Vorschau; nur, was heute läuft.
PK_ENDTEXT = {
    "mahnwesen": ("Mahnwesen", "Meyssens erinnert an offene Rechnungen und mahnt nach Ihren Fristen, mit QR-Zahlteil. Zahlungen gleicht es über "
                  "die Bankdatei aus Ihrem E-Banking ab; bezahlte Rechnungen fallen aus dem Mahnlauf. Die letzte Mahnung als eigene Stufe "
                  "ist in Vorbereitung."),
    # «Gesendet»: Teilsatz nur nach Bestätigung web (E-273), darum gestrichen (Bauanweisung im Endtext)
    "offerten": ("Offerten nachfassen", "Offene Offerten tragen Sie im Konto ein oder lesen sie als Liste ein. Meyssens fragt höchstens "
                 "zweimal nach, nach 7 und 14 Tagen; die Abstände legen Sie fest. Antwortet der Kunde, hört das Nachfassen auf."),
    "wartung": ("Wartung und Service", "Aus Ihrer Kundenliste mit den fälligen Daten erinnert Meyssens jeden Kunden rechtzeitig vorher "
                "und bittet um passende Termine. Jede Erinnerung enthält einen Abmeldelink; wer sich abmeldet, erhält nichts mehr."),
    "anfragen": ("Anfragen", "Auf Anfragen, die per Mail eingehen, entsteht eine Antwort aus Ihren Textvorlagen, mit Name, Datum und "
                 "Anliegen. Branchenvorlagen sind dabei, eigene legen Sie dazu. Anfragen aus dem Kontaktformular Ihrer Website sind in "
                 "Vorbereitung."),
    "unterlagen": ("Unterlagen einfordern", "Meyssens fordert fehlende Unterlagen an, mit einem persönlichen Hochlade-Link für jede "
                   "Empfängerin und jeden Empfänger. Sie sehen, was da ist und was fehlt, und Meyssens erinnert, bis alles da ist."),
}
PK_ALLE_GLEICH = ("Jede Mail liegt zuerst als Entwurf bereit und geht nach Ihrer Freigabe über Ihr eigenes Postfach (Microsoft 365 folgt) hinaus. "
                  "Ihre Software behalten Sie; Listen lesen wir als CSV-Datei ein.")
PK_ABSENDER = "Beispiel Haustechnik GmbH"
# (Art, An, Betreff, Text, Beschreibung unter der Ansicht); Wortlaut wie im Kern, Daten erfunden
PK_ANSICHT = {
    # bausteine.py _anrede + ERINNERUNG_TEXT
    "mahnwesen": ("Zahlungserinnerung", "Verwaltung Muster AG",
        "Zahlungserinnerung zu Rechnung R-2026-122",
        "Guten Tag Verwaltung Muster AG\n\nUnsere Rechnung R-2026-122 vom 09.12.2026 über CHF 1'245.80 war am 08.01.2027 fällig und ist "
        "bei uns noch offen. Bitte überweisen Sie den Betrag bis 23.01.2027. Falls Sie bereits bezahlt haben, ist diese Nachricht "
        "gegenstandslos.\n\nFreundliche Grüsse\n" + PK_ABSENDER,
        "Zahlungserinnerung als Entwurf. Die Rechnung mit QR-Zahlteil liegt als PDF bei. Sie geben frei."),
    # offerten.py vorlage2
    "offerten": ("Nachfrage zur Offerte", "Peter Muster",
        "Ihre Offerte O-2026-041: Wärmepumpe Werkstatt",
        "Guten Tag Peter Muster\n\nIch melde mich nochmals zu unserer Offerte O-2026-041 über CHF 18'400.00. Passt sie so für Sie, oder "
        "sollen wir etwas anpassen?\n\nFreundliche Grüsse\n" + PK_ABSENDER,
        "Zweite Nachfrage zur Offerte als Entwurf. Sie geben frei."),
    # bausteine.py wartung + servicetexte_branchen.json (Sanitär und Heizung)
    "wartung": ("Service-Erinnerung", "Familie Muster",
        "Heizungsservice: Termin vereinbaren",
        "Guten Tag Familie Muster\n\nAm 10.02.2027 steht der Service für die Heizung (Gas) an. Dabei prüfen wir Funktion und "
        "Dichtigkeit der Leitungen, kontrollieren Ventile und Pumpen und regulieren die Anlage neu ein.\n\nAntworten Sie einfach auf diese "
        "Mail mit zwei, drei passenden Terminen.\n\nFreundliche Grüsse\n" + PK_ABSENDER,
        "Service-Erinnerung als Entwurf. Den Abmeldelink setzt Meyssens beim Versand dazu. Sie geben frei."),
    # vorlagen_branchen.json, Sanitär und Heizung, Vorlage «Reparatur/Störung»; Stellen in eckigen Klammern ergänzen Sie
    "anfragen": ("Antwort auf eine Anfrage", "Anna Beispiel",
        "Ihre Störung: Wasserhahn in der Küche tropft",
        "Guten Tag Anna Beispiel\n\nVielen Dank für Ihre Meldung vom 12.01.2027. Es tut uns leid, dass Sie Probleme haben.\n\n"
        "Wir können am [Termin ergänzen] bei Ihnen vorbeikommen. Bitte bestätigen Sie uns kurz, ob das passt, und senden Sie uns die "
        "genaue Adresse sowie, falls möglich, ein Foto der betroffenen Stelle.\n\nFreundliche Grüsse\n" + PK_ABSENDER,
        "Antwort aus Ihrer Textvorlage als Entwurf. Die Stelle in eckigen Klammern ergänzen Sie, dann geben Sie frei."),
    # unterlagen.py Erinnerung
    "unterlagen": ("Erinnerung Unterlagen", "Peter Muster",
        "Erinnerung: Unterlagen für «Boiler ersetzen»",
        "Guten Tag Peter Muster\n\nKurze Erinnerung zu «Boiler ersetzen» (Frist 20.01.2027).\n\nEs fehlen noch:\n"
        "- Foto des Typenschilds am alten Gerät\n\nHier können Sie sie hochladen:\n[Ihr persönlicher Link]\n\nFreundliche Grüsse\n" + PK_ABSENDER,
        "Erinnerung an fehlende Unterlagen als Entwurf, mit dem persönlichen Hochlade-Link. Sie geben frei."),
}
# Aufbau je Paketseite (Auftrag zus 30.12.2026, Vorbild /unternehmen/ und /preise/): Kopf, Entwurf als Ansicht, So läuft es ab,
# Preis aus dem Katalog, Fragen, Gespräch anfragen. Weg: Beispielrechnung (E-222), Kontaktformular, Animation, «Kurz gesagt»,
# «Was dazugehört», «Weitere Pakete».
PK_CSS = '<link rel="stylesheet" href="/assets/seite-pakete.css?v=c1">'
# «Kommt als Nächstes (in Vorbereitung)» aus pakete.py bleibt, ausser wo es dem Endtext 04 widerspricht (Bericht an zus):
# Mahnwesen (Endtext: «letzte Mahnung als eigene Stufe in Vorbereitung» steht schon im Kopf), Offerten («Gesendet» erst nach E-273)
PK_OHNE_KOMMT = ("mahnwesen", "offerten")
PK_VERBOTEN = re.compile(r"gratis|kostenlos|nicht verrechnet|Pilot|inkl\. MWST|ß|rasch|schneller|besonders gefragt|Einrichtungsgebühr|"
                         r"\bMin\.|Minuten|Stunden|Beispielrechnung|Sie finden keine Bürokraft", re.I)


def pk_ansicht(slug):
    art, an, betreff, text, unten = PK_ANSICHT[slug]
    absaetze = "\n".join("        <p>%s</p>" % text_esc(x).replace("\n", "<br>") for x in text.split("\n\n"))
    return ('<div class="pf-band"><section class="pf-abschnitt pk-ansicht" id="entwurf" aria-labelledby="pk-entwurf-titel">\n'
            '  <h2 id="pk-entwurf-titel">So sieht der Entwurf aus</h2>\n'
            '  <figure class="pf-ansicht" aria-describedby="pk-entwurf-text">\n'
            '    <div class="pf-ansicht-leiste"><span>Entwurf · %s</span><span class="pf-beispiel">Beispiel mit erfundenen Daten</span></div>\n'
            '    <div class="pf-ansicht-inhalt">\n'
            '      <p class="pk-mail-kopf"><span>An</span> %s<br><span>Betreff</span> %s</p>\n'
            '      <div class="pf-entwurf">\n%s\n      </div>\n'
            '      <p class="pk-entwurf-knoepfe" aria-hidden="true"><span class="pf-k-klein">Freigeben</span><span class="pf-k-klein">Ändern</span></p>\n'
            '    </div>\n  </figure>\n'
            '  <p class="pf-bild-text" id="pk-entwurf-text">%s</p>\n</section></div>\n'
            % (text_esc(art), text_esc(an), text_esc(betreff), absaetze, text_esc(unten)))


def pk_ablauf(p):
    schritte = "\n".join('    <li><span class="pk-nr" aria-hidden="true">%d</span><div><h3>%s</h3><p>%s</p></div></li>'
                         % (i, html.escape(x["titel"]), html.escape(x["text"])) for i, x in enumerate(p["schritte"], 1))
    kommt = p.get("kommt") if p["slug"] not in PK_OHNE_KOMMT else ""
    return ('<section class="pf-abschnitt pk-ablauf-abschnitt" id="ablauf" aria-labelledby="pk-ablauf-titel">\n'
            '  <h2 id="pk-ablauf-titel">So läuft es ab</h2>\n  <p class="pf-sub">%s</p>\n  <ol class="pk-schritte">\n%s\n  </ol>\n%s</section>\n'
            % (html.escape(PK_ALLE_GLEICH), schritte,
               '  <p class="pk-notiz">In Vorbereitung: %s</p>\n' % html.escape(kommt.rstrip(".") + ".") if kommt else ""))


def pk_preis(p):
    # Preis je Grösse aus dem Katalog (KT.staffeln), enthalten im Paket aus paket_enthaelt, Bedingungen wie /preise/ (A1_BEDINGUNGEN)
    bid = p["katalog"]
    zeilen = "\n".join('      <tr><th scope="row">%s</th><td data-titel="Menge">%s</td><td data-titel="Preis im Monat"><b>%s</b></td></tr>'
                       % (k.upper(), text_esc(t), KT.chf(r)) for k, t, r in KT.staffeln(bid))
    im_paket = ", ".join("%s (Grösse %s)" % (n, g) for n, g in preise_im_paket().get(bid, []))
    bald = KT.bald(bid)
    return ('<div class="pf-band"><section class="pf-abschnitt pk-preis-abschnitt" id="preis" aria-labelledby="pk-preis-titel">\n'
            '  <h2 id="pk-preis-titel">Preis</h2>\n'
            '%s  <p class="pf-sub">Drei Grössen; die Grösse richtet sich nach der Menge.</p>\n'
            '  <div class="pf-tabelle-wrap pk-tabelle-wrap"><table class="pf-tabelle pk-tabelle"><caption class="sr-only">%s: Monatspreis je Grösse</caption>\n'
            '    <thead><tr><th scope="col">Grösse</th><th scope="col">Menge</th><th scope="col">Preis im Monat</th></tr></thead>\n'
            '    <tbody>\n%s\n    </tbody></table></div>\n'
            '%s  <p class="pk-notiz">Monatsabo, auf Ende des laufenden Monats kündbar. Alle Preise in CHF; Meyssens ist nicht MWST-pflichtig.</p>\n'
            '  %s\n'
            '  <div class="pf-knoepfe"><a class="pf-k" href="%s">%s</a><a class="pf-k" href="/preise/">Alle Preise ansehen</a></div>\n'
            '</section></div>\n'
            % ('  <p class="pk-notiz"><strong>Bald verfügbar</strong>, noch nicht bestellbar.</p>\n' if bald else "",
               html.escape(p["name"]), zeilen,
               '  <p class="pk-notiz">Im Paket enthalten: %s.</p>\n' % text_esc(im_paket) if im_paket else "",
               start_marke(KT.start(bid)), PK.KONFIGURATOR, PK.KONFIG_KNOPF))


def pk_preis_antwort(bid):
    # Antwort «Was kostet …?» nur aus Katalog und den Sätzen von /preise/ (ohne «ab», ohne «keine Einrichtungsgebühr»)
    staffeln = "; ".join("%s %s" % (KT.chf(r), t) for _, t, r in KT.staffeln(bid))
    return ("Monatspreis nach Grösse: %s. Das Monatsabo ist auf Ende des laufenden Monats kündbar. %s %s %s"
            % (staffeln, KT.jahres_text(), dict(A1_BEDINGUNGEN)["Einrichtung"], KT.MWST))


def pk_faq(p):
    # vorhandene Fragen, bereinigt: Preisantwort aus dem Katalog, keine unbelegten Aussagen («besonders gefragt», «eignet sich besonders»),
    # keine Gesundheitsberufe, «Gesendet» erst nach Bestätigung web (E-273)
    aus = []
    for q in p["faq"]:
        f, a = q["frage"], q["antwort"]
        if f.startswith("Was kostet"):
            a = pk_preis_antwort(p["katalog"])
        elif "besonders" in f:
            continue
        elif f == "Woher kommen die Offerten?":
            a = "Von Hand im Konto oder als Liste aus Ihrer Software. Antwortet der Kunde, hört das Nachfassen auf."
        a = re.sub(r"\s*Besonders gefragt ist das in [^.]*\.", "", a)
        aus.append({"frage": f, "antwort": a})
    if not GEO_FAQ[0] <= len(aus) <= GEO_FAQ[1]:
        raise SystemExit("%s: %d Fragen (4 bis 6)" % (p["pfad"], len(aus)))
    return aus


def pk_inhalt(p, krumen_html, faq):
    titel, text = PK_ENDTEXT[p["slug"]]
    return ('<header class="pf-kopf pk-kopf">\n%s\n  <h1>%s</h1>\n  <p class="pf-lead">%s</p>\n'
            '  <div class="pf-knoepfe"><a class="pf-k pf-k-haupt" href="/gespraech/">Gespräch anfragen</a>'
            '<a class="pf-k" href="#preis">Preis ansehen</a></div>\n</header>\n'
            % (krumen_html, html.escape(titel), html.escape(text)) +
            pk_ansicht(p["slug"]) + pk_ablauf(p) + pk_preis(p) +
            '<section id="fragen" class="pf-abschnitt pk-fragen-abschnitt" aria-labelledby="pk-fragen-titel">\n'
            '  <h2 id="pk-fragen-titel">Häufige Fragen</h2>\n  <div class="pk-fragen">\n%s\n  </div>\n</section>\n' % qa_liste(faq) +
            '<div class="pf-band"><section class="pf-abschnitt pk-gespraech" id="gespraech" aria-labelledby="pk-gespraech-titel">\n'
            '  <h2 id="pk-gespraech-titel">Gespräch anfragen</h2>\n'
            '  <p class="pf-sub">Sie sehen am Beispiel Ihres Betriebs, was Meyssens vorbereitet.</p>\n'
            '  <div class="pf-knoepfe"><a class="pf-k pf-k-haupt" href="/gespraech/">Gespräch anfragen</a>'
            '<a class="pf-k" href="%s">%s</a></div>\n</section></div>\n' % (PK.KONFIGURATOR, PK.KONFIG_KNOPF))


def pk_pferd(seite, p, krumen_html, faq):
    # Inhalt von <main> ganz aus pk_inhalt() (wie /preise/); Kopf/Fuss, JSON-LD und Skripte aus der Vorlage bleiben
    a = seite.index('<main id="main" class="lz-seite">') + len('<main id="main" class="lz-seite">\n')
    seite = seite[:a] + pk_inhalt(p, krumen_html, faq) + seite[seite.index("</main>"):]
    for alt_, neu_ in (('<body class="stil">', '<body class="stil pk-seite">'),):
        if seite.count(alt_) != 1:
            raise SystemExit("%s: Stelle nicht eindeutig: %s" % (p["pfad"], alt_))
        seite = seite.replace(alt_, neu_, 1)
    main = seite[seite.index("<main"):seite.index("</main>")]
    if seite.count("<h1") != 1 or "<form" in main or PK_VERBOTEN.search(re.sub(r"<[^>]+>", " ", html.unescape(main))):
        raise SystemExit("%s: h1, Formular oder verbotenes Wort im Inhalt (%s)" % (
            p["pfad"], (PK_VERBOTEN.search(re.sub(r"<[^>]+>", " ", html.unescape(main))) or [""])[0]))
    return seite


# /automatisierung/ (Pakete und Bausteine) im Pferd-Stil: Kopf und Bausteine aus Endtext 04 (mail, 30.12.2026) 1:1,
# Preise nur als Verweis; Titel/Beschreibung (SEO) und übrige Abschnitte bleiben aus loesungen.json
AU_BAUSTEINE = [("mahnwesen", "/mahnwesen/"), ("offerten", "/offerten-nachfassen/"), ("wartung", "/wartung-service/"),
                ("anfragen", "/anfragen/"), ("unterlagen", "/unterlagen-einfordern/"), ("rechnungen", None)]
AU_RECHNUNGEN = ("Rechnungen schreiben", "Rechnungen entstehen aus einer Offerte oder einer Vorlage, mit MWST je Satz und QR-Zahlteil mit "
                 "Referenz. Sie gehen erst nach Ihrer Freigabe hinaus und laufen danach im Mahnwesen weiter.")


AU_CSS = '<link rel="stylesheet" href="/assets/seite-automatisierung.css">'
AU_WEITERE = 'Weitere Abläufe richten wir auf Anfrage ein: <a href="/gespraech/">Gespräch anfragen</a>.'


def au_unten(x, info):
    # Unterer Teil von /automatisierung/ im Pferd-Stil (Lionel 31.12.2026, Punkt 5): weiss, Linien statt Karten, keine Marken.
    # Nur was man heute kaufen kann; alles Geplante (Mail-Assistent, Belege, QR einlesen, KI) ist weg, Weiteres in AU_WEITERE.
    def liste(eintraege):
        return "\n".join('    <li><h3>%s</h3><p>%s</p></li>' % (html.escape(e["titel"]), html.escape(e["text"])) for e in eintraege)
    schritte = "\n".join('    <li><span class="au-nr" aria-hidden="true">%d</span><div><h3>%s</h3><p>%s</p></div></li>'
                          % (i, html.escape(e["titel"]), html.escape(e["text"])) for i, e in enumerate(x["ablauf"], 1))
    vn = x["vorher_nachher"]
    spalte = lambda t, xs: '    <div><h3>%s</h3><ul>\n%s\n    </ul></div>' % (t, "\n".join("      <li>%s</li>" % html.escape(v) for v in xs))
    ds = [a for a in x["abschnitte"] if a["id"] == "datenschutz"][0]
    ratgeber = "\n".join('    <li><a href="/ratgeber/%s/"><h3>%s</h3><p>%s</p></a></li>'
                          % (s_, html.escape(info["/ratgeber/%s/" % s_]["name"]), html.escape(info["/ratgeber/%s/" % s_]["text"])) for s_ in x["ratgeber"])
    branchen = " · ".join('<a href="/branchen/%s/">%s</a>' % (s_, html.escape(info["/branchen/%s/" % s_]["name"])) for s_ in x["branchen"])
    return (
        '<section id="ablauf" class="pf-abschnitt au-abschnitt" aria-labelledby="au-ablauf-titel">\n'
        '  <h2 id="au-ablauf-titel">%s</h2>\n  <ol class="au-schritte">\n%s\n  </ol>\n  <p class="au-weitere">%s</p>\n</section>\n'
        % (html.escape(x["ablauf_titel"]), schritte, AU_WEITERE) +
        '<section id="vorher-nachher" class="pf-abschnitt au-abschnitt" aria-labelledby="au-vn-titel">\n'
        '  <h2 id="au-vn-titel">Was sich im Alltag ändert</h2>\n'
        '  <p class="pf-sub">Wie viel Zeit Sie sparen, zeigt erst der Einsatz mit Ihren eigenen Fällen.</p>\n'
        '  <div class="au-vn">\n%s\n%s\n  </div>\n</section>\n' % (spalte("Vorher", vn["vorher"]), spalte("Mit Meyssens", vn["nachher"])) +
        '<section id="nutzen" class="pf-abschnitt au-abschnitt" aria-labelledby="au-nutzen-titel">\n'
        '  <h2 id="au-nutzen-titel">%s</h2>\n  <ul class="au-liste">\n%s\n  </ul>\n</section>\n' % (html.escape(x["nutzen_titel"]), liste(x["nutzen"])) +
        '<section id="datenschutz" class="pf-abschnitt au-abschnitt" aria-labelledby="au-ds-titel">\n'
        '  <h2 id="au-ds-titel">%s</h2>\n  <div class="au-text">\n%s\n  </div>\n</section>\n'
        % (html.escape(ds["h2"]), "\n".join("    <p>%s</p>" % html.escape(t) for t in ds["absaetze"])) +
        '<section id="passend" class="pf-abschnitt au-abschnitt" aria-labelledby="au-passend-titel">\n'
        '  <h2 id="au-passend-titel">Passend zum Thema</h2>\n  <ul class="au-liste au-links">\n%s\n  </ul>\n'
        '  <p class="au-branchen">Für Ihre Branche: %s</p>\n</section>\n' % (ratgeber, branchen) +
        '<section id="fragen" class="pf-abschnitt au-abschnitt" aria-labelledby="au-fragen-titel">\n'
        '  <h2 id="au-fragen-titel">Häufige Fragen</h2>\n  <div class="au-fragen">\n%s\n  </div>\n</section>\n' % qa_liste(x["faq"]))


def au_pferd(seite, krumen_html, x, info):
    karten = []
    for slug, pfad in AU_BAUSTEINE:
        titel, text = AU_RECHNUNGEN if slug == "rechnungen" else PK_ENDTEXT[slug]
        kopf_ = '<a href="%s">%s</a>' % (pfad, html.escape(titel)) if pfad else html.escape(titel)
        karten.append('    <article class="au-baustein"><h3>%s</h3><p>%s</p></article>' % (kopf_, html.escape(text)))
    held = (
        '<header class="pf-kopf pk-kopf">\n%s\n'
        '  <h1>Sechs Bausteine, ein Konto</h1>\n'
        '  <p class="pf-lead">Sie nehmen, was bei Ihnen liegen bleibt, einzeln oder zusammen im Büro-Paket.</p>\n'
        '  <div class="pf-knoepfe"><a class="pf-k pf-k-haupt" href="/gespraech/">Gespräch anfragen</a>'
        '<a class="pf-k" href="/preise/">Preise ansehen</a></div>\n'
        '  <p class="pk-textlink"><a href="%s">Paket zusammenstellen</a></p>\n'
        '</header>' % (krumen_html, PK.KONFIGURATOR))
    a = seite.index('<section class="page-hero">')
    b = seite.index("</section>", a) + len("</section>")
    seite = seite[:a] + held + seite[b:]
    a = seite.index('<section id="pakete">')
    b = seite.index("</section>", a) + len("</section>")
    bausteine = ('<section id="pakete" class="pf-abschnitt au-bausteine">\n  <h2>Pakete im Monatsabo, nach Ergebnis</h2>\n  <div class="au-raster">\n%s\n  </div>\n'
                 '  <p class="au-gleich"><strong>Für alle Bausteine gleich:</strong> %s</p>\n%s</section>'
                 % ("\n".join(karten), html.escape(PK_ALLE_GLEICH), ae_streifen()))
    seite = seite[:a] + bausteine + seite[b:]
    # C1 (zus 30.12.2026): ohne Animation «Geplant: der Posteingang …» (zeigt, was nicht läuft), Kontaktformular samt
    # «nicht verrechnet» durch «Gespräch anfragen» (/gespraech/) ersetzt; «ohne Einrichtungsgebühr» wie auf den Paketseiten weg
    a = seite.index('<section id="beispiel"')
    seite = seite[:a] + seite[seite.index("</section>", a) + len("</section>\n"):]
    # unterer Teil (Ablauf bis Fragen) ganz neu aus au_unten(); alte Karten, Kreise und Marken fallen weg
    a = seite.index('<section id="ablauf">')
    seite = seite[:a] + au_unten(x, info) + seite[seite.index('<section id="kontakt"'):]
    a = seite.index('<section id="kontakt"')
    b = seite.index("</section>", a) + len("</section>")
    seite = (seite[:a] + '<div class="pf-band"><section class="pf-abschnitt pk-gespraech" id="gespraech" aria-labelledby="au-gespraech-titel">\n'
             '  <h2 id="au-gespraech-titel">Gespräch anfragen</h2>\n'
             '  <p class="pf-sub">Sie sehen am Beispiel Ihres Betriebs, was Meyssens vorbereitet.</p>\n'
             '  <div class="pf-knoepfe"><a class="pf-k pf-k-haupt" href="/gespraech/">Gespräch anfragen</a>'
             '<a class="pf-k" href="%s">%s</a></div>\n</section></div>' % (PK.KONFIGURATOR, PK.KONFIG_KNOPF) + seite[b:])
    seite = seite.replace('href="#kontakt"', 'href="/gespraech/"').replace(" je Grösse, ohne Einrichtungsgebühr und monatlich kündbar;",
                                                                         " je Grösse, monatlich kündbar;")
    seite = seite.replace('<link rel="stylesheet" href="/assets/pakete.css">',
                          '<link rel="stylesheet" href="/assets/pakete.css">\n' + PK_CSS + "\n" + AU_CSS, 1).replace('<body class="stil">', '<body class="stil au-seite">', 1)
    seite = au_handy_kurz(seite)
    main = seite[seite.index("<main"):seite.index("</main>")]
    if seite.count("<h1") != 1 or "<form" in main or re.search(r"nicht verrechnet|Einrichtungsgebühr|Kurz gesagt", main):
        raise SystemExit("/automatisierung/: h1, Formular oder verbotener Satz")
    return seite


# Handy kürzer (Lionel 30.12.2026: Seiten am Handy höchstens rund 7000 px, Agent F1): auf /automatisierung/ stehen Fragen,
# Vorher/Nachher, «Passend zum Thema» und die Textabschnitte am Handy hinter <details> (assets/handy-kurz.css), am Computer offen.
HZ_KOPF = '<link rel="stylesheet" href="/assets/handy-kurz.css">\n<script src="/assets/handy-kurz.js" defer></script>\n'


def hz_html(summary, inhalt):
    return '<details class="hz"><summary>%s</summary>\n%s\n</details>' % (summary, inhalt)


def au_handy_kurz(seite):
    def abschnitt(anker, start, ende, summary):
        nonlocal seite
        a = seite.index('<section id="%s"' % anker)
        i = seite.index(start, a)
        j = seite.index(ende, i)
        if seite.find("</section>", a) < j:
            raise SystemExit("/automatisierung/: Abschnitt %s für Handy kürzer nicht gefunden" % anker)
        seite = seite[:i] + hz_html(summary, seite[i:j]) + seite[j:]
    abschnitt("datenschutz", "    <p>", "\n  </div>\n</section>", "Mehr lesen")
    abschnitt("passend", '  <ul class="au-liste au-links">', '\n  <p class="au-branchen">', "Ratgeber ansehen")
    seite, n = re.subn(r'<div class="qa">\n(\s*)(<h3>.*?</h3>)\n(\s*<p>.*?</p>)\n(\s*)</div>',
                       r'<details class="qa hz-frage">\n\1<summary>\2</summary>\n\3\n\4</details>', seite)
    if not n:
        raise SystemExit("/automatisierung/: Fragen für Handy kürzer nicht gefunden")
    return seite.replace("</head>", HZ_KOPF + "</head>", 1)


def pk_dienst(p, url):
    # wie paket_dienst; Angebotsbeschreibung ohne «ohne Einrichtungsgebühr» (Einrichtung durch uns auf Wunsch kostet, /preise/)
    d = paket_dienst(p, url)
    d["offers"] = dict(d["offers"], description="Monatsabo, auf Ende des laufenden Monats kündbar. " + KT.jahres_text())
    return d


def paket_seiten(gemeinsam, vorlage_loesung):
    for p in PK.PAKETE:
        if len(p["titel"]) > 60 or len(p["beschreibung"]) > 155 or "ß" in json.dumps(p, ensure_ascii=False):
            raise SystemExit("pakete.py %s: Titel/Beschreibung zu lang oder ß" % p["pfad"])
        url = DOMAIN + p["pfad"]
        faq = pk_faq(p) if p["slug"] in PK_ENDTEXT else p["faq"]
        geo_pruefung(p["pfad"], p, faq)
        kopf, seitenld = seitenkopf((START, UNTERNEHMEN, STUFE_AUTO, (("Paket " if p.get("katalog") else "") + p["name"], p["pfad"])), p["titel"], datum=PK.PAKETE_STAND)
        werte = dict(gemeinsam, **kopf, **{
            "titel": html.escape(p["titel"]), "beschreibung": html.escape(p["beschreibung"]), "url": url,
            "seo_kopf": (seo_kopf(url) if p["sitemap"] else '<meta name="robots" content="noindex, follow">\n' + seo_kopf(url)),
            "kurzantwort": geo_kasten(p["kurzantwort"], geo_preis("paket", p), PK.PAKETE_STAND),
            "chip": ("Paket " if p.get("katalog") else "") + html.escape(p["name"]) + (" · bald verfügbar" if p.get("katalog") and KT.bald(p["katalog"]) else ""),
            "h1": h1_html(p["h1"]), "lead": html.escape(p["lead"]), "thema": html.escape(p["thema"]),
            "haupt_knopf": "Anfrage senden", "zweit_url": "#preis" if p.get("katalog") else "#ablauf",
            "zweit_text": "Monatspreis ansehen" if p.get("katalog") else "Ablauf ansehen",
            "inhalt": "" if p["slug"] in PK_ENDTEXT else paket_inhalt(p),
            "ablauf_kopf": "\n" + PK_CSS if p["slug"] in PK_ENDTEXT else PAKET_KOPF, "kontakt_titel": "%s: Fragen per Mail" % p["name"],
            "anfrage": anfrage_formular(("Paket " if p.get("katalog") else "") + p["name"], "Unternehmen / Organisation", False, "Bitte geben Sie Ihr Unternehmen oder Ihre Organisation an."),
            "ld": ld(*seitenld, pk_dienst(p, url) if p["slug"] in PK_ENDTEXT else paket_dienst(p, url), faq_ld(faq)),
        })
        seite = fuelle(vorlage_loesung, werte)
        if p.get("katalog"):
            # klarer Knopf «Zusammenstellen und Preis sehen» schon im ersten Bildschirm (nur /preise/ und Paketseiten)
            seite = seite.replace('<a href="#preis" class="btn-s">Monatspreis ansehen</a>', konfig_knopf("btn-s"), 1)
        if p["slug"] in PK_ENDTEXT:
            seite = pk_pferd(seite, p, kopf["krumen"], faq)
        schreibe(p["pfad"].strip("/") + "/index.html", seite)
    # Alte Adresse des Pakets «Service-Erinnerungen» (bis 06.12.2026, auch QR-Code im Serienbrief): Weiterleitung mit Suchparametern,
    # noindex, nicht in Sitemap und llms.txt (Auftrag Lionel 07.12.2026)
    ziel = PAKET_NACH_SLUG["wartung"]["pfad"]
    schreibe("garage/index.html",
             '<!DOCTYPE html>\n<html lang="de-CH">\n<head>\n<meta charset="UTF-8">\n<meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
             '<meta name="robots" content="noindex, follow">\n<title>Paket Wartung und Service | Meyssens</title>\n'
             '<link rel="canonical" href="%s%s">\n<meta http-equiv="refresh" content="0; url=%s">\n'
             '<script>location.replace("%s" + location.search + location.hash)</script>\n</head>\n<body>\n'
             '<p>Diese Seite ist umgezogen: <a href="%s">Paket Wartung und Service</a>.</p>\n</body>\n</html>\n' % (DOMAIN, ziel, ziel, ziel, ziel))
    # /buero-paket/ gab 404 (recherche/mail 31.12.2026); Lionel 31.12.: Weiterleitung auf die Paketseite des Büro-Pakets (/unternehmen/),
    # noindex, nicht in Sitemap und llms.txt
    ziel = "/unternehmen/"
    schreibe("buero-paket/index.html",
             '<!DOCTYPE html>\n<html lang="de-CH">\n<head>\n<meta charset="UTF-8">\n<meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
             '<meta name="robots" content="noindex, follow">\n<title>Büro-Paket | Meyssens</title>\n'
             '<link rel="canonical" href="%s%s">\n<meta http-equiv="refresh" content="0; url=%s">\n'
             '<script>location.replace("%s" + location.search + location.hash)</script>\n</head>\n<body>\n'
             '<p>Das Büro-Paket finden Sie hier: <a href="%s">Büro-Paket</a>.</p>\n</body>\n</html>\n' % (DOMAIN, ziel, ziel, ziel, ziel))


# --- ENTWURF Auftragserfassung (pakete.py AUFTRAGSERFASSUNG): noindex, nicht in der Sitemap, nirgends verlinkt -----------
def chf(betrag):
    return "CHF " + "{:,}".format(int(round(betrag))).replace(",", "'")


def ae_vorschau(v):
    zeilen = "\n".join(
        '        <tr%s><td data-l="Pos.">%s</td><td data-l="Artikel-Nr.">%s</td><td data-l="Bezeichnung">%s</td><td data-l="Menge">%s</td><td data-l="Prüfung">%s</td></tr>'
        % (' class="ae-unklar"' if hinweis else "", nr, html.escape(art), html.escape(text), html.escape(menge),
           '<span><span class="ae-marke">Unklar</span> %s</span>' % html.escape(hinweis) if hinweis else '<span class="ae-ok">Klar</span>')
        for nr, art, text, menge, hinweis in v["zeilen"])
    inhalt = ('    <p class="ae-kopf">%s</p>\n    <div class="ae-tab-wrap"><table class="ae-tab ae-stapel">\n'
              '      <thead><tr><th scope="col">Pos.</th><th scope="col">Artikel-Nr.</th><th scope="col">Bezeichnung</th>'
              '<th scope="col">Menge</th><th scope="col">Prüfung</th></tr></thead>\n      <tbody>\n%s\n      </tbody>\n    </table></div>\n'
              '    <p class="ae-fuss">%s</p>' % (html.escape(v["kopf"]), zeilen, html.escape(v["fuss"])))
    alt_text = ("Beispiel mit erfundenen Daten: Vorschau vor der Freigabe einer per E-Mail eingegangenen Bestellung mit %d Positionen. "
                "%d Positionen sind mit den Stammdaten abgeglichen, %d ist als unklar markiert (%s). Übergeben wird erst nach Freigabe."
                % (len(v["zeilen"]), sum(1 for z in v["zeilen"] if not z[4]), sum(1 for z in v["zeilen"] if z[4]),
                   "; ".join(z[4] for z in v["zeilen"] if z[4])))
    return geraet("Vorschau vor der Freigabe", inhalt, "Beispiel mit erfundenen Daten").replace(
        '<figure class="geraet">', '<figure class="geraet" aria-label="%s">' % html.escape(alt_text), 1)


def ae_rechnung(a):
    # Entscheid Lionel 30.12.2026 (E-222, Korrektur A19): keine Beispielrechnung mit Einsparzahlen mehr
    return ""
    r = a["rechnung"]
    gespart_min = r["von_hand"] - r["pruefen"]
    einrichtung = int(a["einrichtung"].replace("CHF ", "").replace("'", ""))
    anteil = einrichtung / r["verteilt"]
    zeilen = []
    for n in r["mengen"]:
        tarif = next(chf_ for bis, chf_ in a["stufen"] if n <= bis)
        minuten = n * r["tage"] * gespart_min
        wert = minuten / 60 * r["stundensatz"]
        kosten = tarif + anteil
        diff = wert - kosten
        zeilen.append('      <tr%s><th scope="row">%d pro Tag</th><td data-l="Zeit gespart pro Monat">%s</td><td data-l="Wert der Zeit">%s</td>'
                      '<td data-l="Kosten pro Monat">%s</td><td data-l="Ergebnis pro Monat">%s%s</td></tr>'
                      % (' class="ae-lohnt"' if diff > 0 else "", n, hm(int(round(minuten))), chf(wert), chf(kosten),
                         "+" if diff > 0 else "−", chf(abs(diff))))
    zahl = lambda x: ("%g" % x).replace(".", ",")
    annahmen = ("Annahmen, keine Messwerte: %d Arbeitstage pro Monat, %s Minuten pro Bestellung von Hand, %s Minuten für die Prüfung mit dem Paket, "
                "Arbeitskosten CHF %d pro Stunde, Einrichtung auf %d Monate verteilt (%s pro Monat)."
                % (r["tage"], zahl(r["von_hand"]), zahl(r["pruefen"]), r["stundensatz"], r["verteilt"], chf(anteil)))
    return (kopf_mitte("wirtschaftlichkeit", "Wirtschaftlichkeit", "Ab wie vielen Bestellungen sich die Automatisierung lohnt",
                       "Eine ehrliche Rechnung mit Annahmen: Bei wenigen Bestellungen lohnt sich das Paket nicht. In der Beispielrechnung deckt die gesparte Zeit die Kosten ab etwa 30 Aufträgen pro Tag.") +
            '  <div class="ae-rechnung r">\n    <p class="pk-br-schild"><span class="beispiel">Beispielrechnung</span> %s</p>\n'
            '    <div class="ae-tab-wrap"><table class="ae-tab ae-zahlen ae-stapel">\n      <thead><tr><th scope="col">Aufträge</th><th scope="col">Zeit gespart pro Monat</th>'
            '<th scope="col">Wert der Zeit</th><th scope="col">Kosten pro Monat</th><th scope="col">Ergebnis pro Monat</th></tr></thead>\n'
            '      <tbody>\n%s\n      </tbody>\n    </table></div>\n'
            '    <p class="u-hinweis">In der Beispielrechnung bleibt unter etwa 30 Aufträgen pro Tag im ersten Jahr wenig oder nichts übrig. Ab dem zweiten Jahr fällt der Anteil der Einrichtung weg. '
            'Bestellungen mit vielen Positionen dauern von Hand länger; dann liegt die Schwelle tiefer, bei kurzen Bestellungen höher. '
            'Ihre eigenen Zahlen messen wir bei der Einrichtung.</p>\n  </div>\n</section>\n' % (html.escape(annahmen), "\n".join(zeilen)))


def ae_preis(a):
    # Entscheid Lionel 30.12.2026 (Korrektur A15): Preis auf Anfrage statt Einrichtung/Stufen
    return (kopf_mitte("preis", "Preis", "Was die automatische Auftragserfassung kostet", klasse="flaeche") +
            '  <div class="pz-gemeinde ae-preis r">\n    <p class="pz-preis">Preis auf Anfrage</p>\n'
            '    <p>Einrichtung und Betrieb nach Aufwand; den Richtwert nennen wir Ihnen nach einem Gespräch über Ihre Bestellungen.</p>\n'
            '    <ul>\n      <li>%s</li>\n'
            '      <li>Monatlich kündbar.</li>\n'
            '      <li>Nicht enthalten: die Lizenz «Abacus API» mit ihren laufenden Kosten und der Aufwand Ihres Abacus-Vertriebspartners. Die Lizenzkosten nennt Abacus, nicht wir.</li>\n'
            '      <li>%s</li>\n    </ul>\n'
            '    <a class="btn-p" href="#kontakt" data-thema="%s">Anfrage senden %s</a>\n  </div>\n</section>\n'
            % (html.escape(PK.AE_MESSUNG), html.escape(PK.MWST), html.escape(a["thema"]), PFEIL))
    stufen = "\n".join('      <tr><th scope="row">bis %d Aufträge pro Tag</th><td>ab %s <small>pro Monat</small></td></tr>' % (bis, chf(betrag))
                       for bis, betrag in a["stufen"]) + \
             '\n      <tr><th scope="row">mehr als %d Aufträge pro Tag</th><td>Preis auf Anfrage</td></tr>' % a["stufen"][-1][0]
    return (kopf_mitte("preis", "Preis", "Was die automatische Auftragserfassung kostet", klasse="flaeche") +
            '  <div class="pz-gemeinde ae-preis r">\n    <p class="pz-preis">ab %s <small>Einrichtung</small></p>\n'
            '    <table class="pz-stufen"><tbody>\n%s\n    </tbody></table>\n'
            '    <ul>\n      <li>%s</li>\n'
            '      <li>Monatlich kündbar.</li>\n'
            '      <li>Nicht enthalten: die Lizenz «Abacus API» mit ihren laufenden Kosten und der Aufwand Ihres Abacus-Vertriebspartners. Die Lizenzkosten nennt Abacus, nicht wir.</li>\n'
            '      <li>%s</li>\n    </ul>\n'
            '    <a class="btn-p" href="#kontakt" data-thema="%s">Anfrage senden %s</a>\n  </div>\n</section>\n'
            % (a["einrichtung"], stufen, html.escape(PK.AE_MESSUNG), html.escape(PK.MWST), html.escape(a["thema"]), PFEIL))


def ae_inhalt(a):
    liste = lambda punkte: "".join("      <li>%s</li>\n" % html.escape(x) for x in punkte)
    return ('<section id="fuer-wen">\n  <div class="kopf-mitte r">\n    <span class="s-label">Für wen</span>\n    <h2>Bestellungen automatisch erfassen, für Grosshandel und Industrie</h2>\n'
            '    <p class="s-lead">%s</p>\n  </div>\n  <div class="artikel-text r">\n    <p>%s</p>\n    <p><strong>%s:</strong> %s</p>\n  </div>\n</section>\n'
            % (html.escape(a["fuer"]), html.escape(a["einleitung"]), html.escape(PK.AE_ANBINDUNG), html.escape(PK.AE_LIZENZ)) +
            vorher_nachher({"vorher": a["vorher"], "nachher": a["nachher"]}) +
            kopf_mitte("beispiel", "Beispiel", "So sieht eine automatisch erfasste Bestellung aus",
                       "Die Kette zeigt den Weg einer Bestellung, die Vorschau das Ergebnis vor der Freigabe.") +
            '  <div class="pk-buehne r">\n%s  </div>\n  <div class="ae-mock r">\n%s\n  </div>\n</section>\n' % (paket_ablauf(a), ae_vorschau(a["vorschau"])) +
            kopf_mitte("ablauf", "Ablauf", "Von der E-Mail zum Auftrag im ERP in vier Schritten", klasse="") + lz_ablauf(a["ablauf"]) + '</section>\n' +
            '<section id="messung" class="flaeche">\n  <div class="artikel-text r">\n    <span class="s-label">Messung</span>\n'
            '    <h2>Gemessen mit Ihren eigenen Bestellungen</h2>\n    <ul>\n%s    </ul>\n'
            '    <p><strong>%s</strong></p>\n'
            '    <p class="u-hinweis">Vorher können Sie die <a href="#beispiel">Beispiel-Vorschau</a> ansehen.</p>\n  </div>\n</section>\n'
            % (liste(a["messung"]), html.escape(PK.AE_MESSUNG)) +
            '<section id="datenschutz-sicherheit">\n  <div class="artikel-text r">\n    <span class="s-label">Datenschutz und Sicherheit</span>\n'
            '    <h2>Was mit den Bestelldaten geschieht</h2>\n%s    <p class="u-hinweis">Quelle: %s</p>\n  </div>\n</section>\n'
            % ("".join("    <p>%s</p>\n" % html.escape(x) for x in a["datenschutz"]),
               " · ".join('<a href="%s" rel="noopener" target="_blank">%s</a>' % (html.escape(q["url"]), html.escape(q["titel"])) for q in a["quellen"])) +
            ae_preis(a) + ae_rechnung(a) + ae_module() + ae_weiterlesen() +
            '<section id="fragen" class="flaeche">\n  <div class="r">\n    <span class="s-label">Fragen</span>\n    <h2>Häufige Fragen</h2>\n'
            '  </div>\n  <div class="qa-list r">\n%s\n  </div>\n</section>\n' % qa_liste(a["faq"]))


def ae_module():
    # Abschnitt «Weitere Module» (pakete.py AE_MODULE): Kette wie bei den Paketen, Vorher (E-Mail) und Nachher (geprüfter Gutschrift-Entwurf)
    m = PK.AE_MODULE
    r = m["reklamation"]
    if "%" in json.dumps(m, ensure_ascii=False) or "ß" in json.dumps(m, ensure_ascii=False):
        raise SystemExit("pakete.py AE_MODULE: Prozentzahl oder ß im Text")
    # Vorher/Nachher als Ablauf (demos.js, data-modul-vn): data-t = Startzeit in ms. Ohne JS oder bei reduzierter Bewegung: Endzustand (freigegeben)
    t = 0
    zeilen, marken = [], {}
    for z in r["mail"]:
        def marke(mo):
            name, text = mo.group(1), mo.group(2)
            marken[name] = True
            n = r["marken"].index(name)
            return ('<mark class="ae-mk" data-t="%d">%s<small class="ae-chip" aria-hidden="true">%s</small></mark>'
                    % (1700 + n * 600, text, html.escape(name)))
        inhalt = re.sub(r"\[\[([^|\]]+)\|([^\]]+)\]\]", marke, html.escape(z)) if z else "&#8203;"
        zeilen.append('      <span class="ae-z" data-t="%d">%s</span>' % (t, inhalt))
        t += 170
    if sorted(marken) != sorted(r["marken"]):
        raise SystemExit("pakete.py AE_MODULE: Marken in der Mail passen nicht zu «marken»")
    mail = '    <div class="ae-mail">\n%s\n    </div>' % "\n".join(zeilen)
    pruefung = "\n".join('        <tr data-t="%d"><th scope="row">%s</th><td data-l="Gelesen">%s</td><td data-l="Prüfung"><span class="ae-ok">%s</span></td></tr>'
                         % (3700 + i * 350, html.escape(t_), html.escape(w), html.escape(p)) for i, (t_, w, p) in enumerate(r["pruefung"]))
    haken = '<svg viewBox="0 0 20 20" fill="none" aria-hidden="true" focusable="false"><path d="M5 10.5l3.2 3.2L15 7" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
    zeiger = ('<span class="ae-zeiger" data-t="7700" aria-hidden="true"><svg viewBox="0 0 24 24" focusable="false"><path d="M5 3l14 8-6 1.6L10 19z" '
              'fill="#0b1b33" stroke="#fff" stroke-width="1.5" stroke-linejoin="round"/></svg></span>')
    nachher = ('    <div class="ae-tab-wrap"><table class="ae-tab ae-stapel">\n      <thead><tr><th scope="col">Feld</th><th scope="col">Gelesen</th>'
               '<th scope="col">Prüfung</th></tr></thead>\n      <tbody>\n%s\n      </tbody>\n    </table></div>\n'
               '    <p class="ae-entwurf" data-t="5200"><span>%s</span></p>\n'
               '    <div class="ae-aktion">\n      <p class="ae-stempel" data-t="6900"><span class="ae-st-e">%s</span><span class="ae-st-f">%s %s</span></p>\n'
               '      <span class="ae-frei-knopf" aria-hidden="true"><span class="ae-frei-haken">%s</span>%s%s</span>\n    </div>\n'
               '    <p class="ae-fuss ae-fuss-wechsel"><span class="ae-fu-e">%s</span><span class="ae-fu-f">%s</span></p>'
               % (pruefung, html.escape(r["entwurf"]), html.escape(r["stempel"]), haken, html.escape(r["stempel_frei"]),
                  haken, html.escape(r["knopf"]), zeiger, html.escape(r["fuss"]), html.escape(r["fuss_frei"])))
    alt = ("Beispiel mit erfundenen Daten: Reklamation per E-Mail zu Lieferschein LS-27-0318, zwei beschädigte Kartuschen. "
           "Erkannt werden Artikel, Menge und Frist. Lieferschein gefunden und geprüft, Gutschrift über CHF 15.00 als Entwurf, nicht gebucht. "
           "Erst nach der Freigabe durch einen Menschen gilt sie als freigegeben.")
    vn = ('  <div class="ae-modul-vn r" data-modul-vn role="group" aria-label="%s">\n    <div class="ae-modul-spalte">\n      <h4>Vorher: die E-Mail</h4>\n%s\n    </div>\n'
          '    <span class="vn-pfeil" data-t="3400" aria-hidden="true"><svg viewBox="0 0 20 20" fill="none"><path d="M4 10h12M11 5l5 5-5 5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></span>\n'
          '    <div class="ae-modul-spalte">\n      <h4>Nachher: geprüfter Entwurf</h4>\n%s\n    </div>\n'
          '    <p class="anim-fuss ae-vn-fuss"><span>Beispiel mit erfundenen Daten</span> %s</p>\n  </div>\n'
          % (html.escape(alt), geraet("Reklamation", mail, "Beispiel"), geraet("Gutschrift-Entwurf", nachher, "Beispiel"),
             ANIM_NOCHMAL.replace("data-anim-nochmal", "data-vn-nochmal").replace("Nochmal abspielen", "Nochmals abspielen")))
    return (kopf_mitte("weitere-module", "Weitere Module", "Weitere Module für Bestellwesen und Kundendienst", m["lead"], klasse="") +
            '  <div class="artikel-text r">\n    <h3>%s</h3>\n    <p>%s</p>\n  </div>\n  <div class="pk-buehne r">\n%s  </div>\n%s'
            '  <div class="artikel-text r">\n    <p><strong>%s</strong></p>\n    <h3>%s</h3>\n    <p>%s</p>\n    <p class="u-hinweis ae-modul-hinweis">%s</p>\n  </div>\n</section>\n'
            % (html.escape(r["titel"]), html.escape(r["text"]), paket_ablauf(r, schleife=True), vn, html.escape(r["regel"]),
               html.escape(m["lieferanten"]["titel"]), html.escape(m["lieferanten"]["text"]), html.escape(m["hinweis"])))


def ae_robots():
    return "" if PK.AE_SCHALTER["index"] else '<meta name="robots" content="noindex, nofollow">\n'


def ae_streifen():
    # Hinweisstreifen auf /unternehmen/, /automatisierung/ und /preise/ (Schalter «verlinkt»)
    if not PK.AE_SCHALTER["verlinkt"]:
        # E-111 (09.12.2026): gehört nicht zum SaaS, nicht verlinken, bis Lionel entscheidet (Seiten bleiben online)
        return ""
    fett, text, knopf = PK.AE_STREIFEN
    return ('  <p class="u-streifen r"><span><b>%s</b> %s</span> <a href="%s">%s %s</a></p>\n'
            % (html.escape(fett), html.escape(text), PK.AUFTRAGSERFASSUNG["pfad"], html.escape(knopf), PFEIL))


def ae_weiterlesen(aktuell=None):
    kacheln = [link_kachel(x["pfad"], "Ratgeber", x["kurztitel"], x["kurz"], "Weiterlesen") for x in PK.AE_ARTIKEL if x is not aktuell]
    if aktuell is not None:
        a = PK.AUFTRAGSERFASSUNG
        kacheln.insert(0, link_kachel(a["pfad"], "Angebot", a["name"], "Ablauf, Messung und Preis auf Anfrage auf einer Seite.", "Zum Angebot"))
    if not kacheln:
        return ""
    return ('<section id="weiterlesen">\n  <div class="kopf-mitte r">\n    <span class="s-label">Weiterlesen</span>\n    <h2>%s</h2>\n  </div>\n'
            '  <div class="feat-grid r">\n%s\n  </div>\n</section>\n' % ("Mehr zum Thema" if aktuell else "Ratgeber zur Auftragserfassung", "\n".join(kacheln)))


def ae_artikel_seite(gemeinsam, vorlage_loesung, a, x):
    if len(x["titel"]) > 60 or len(x["beschreibung"]) > 155 or "ß" in json.dumps(x, ensure_ascii=False):
        raise SystemExit("pakete.py AE_ARTIKEL %s: Titel/Beschreibung zu lang oder ß" % x["pfad"])
    url = DOMAIN + x["pfad"]
    teile = []
    for i, s in enumerate(x["abschnitte"]):
        rumpf = "".join("    <p>%s</p>\n" % html.escape(p) for p in s.get("absaetze", []))
        if s.get("liste"):
            rumpf += "    <ul>\n%s    </ul>\n" % "".join("      <li>%s</li>\n" % html.escape(l) for l in s["liste"])
        if s.get("nach_liste"):
            rumpf += "".join("    <p>%s</p>\n" % html.escape(p) for p in s["nach_liste"])
        if s.get("beispiel"):
            rumpf += '    <div class="ae-mock ae-mock-artikel">\n%s\n    </div>\n' % ae_vorschau(a["vorschau"])
        teile.append('<section id="%s"%s>\n  <div class="artikel-text r">\n    <span class="s-label">%s</span>\n    <h2>%s</h2>\n%s  </div>\n</section>\n'
                     % (s["id"], ' class="flaeche"' if i % 2 else "", html.escape(s["label"]), html.escape(s["h2"]), rumpf))
    text = "".join(teile)
    n = worte('<p>%s</p>' % html.escape(x["lead"]) + text)
    if not 600 <= n <= 900:
        raise SystemExit("AE_ARTIKEL %s: %d Wörter (600 bis 900)" % (x["pfad"], n))
    print("Wörter %s: %d" % (x["pfad"], n))
    if x.get("quellen"):
        text += ('<section id="quellen">\n  <div class="artikel-text r">\n    <span class="s-label">Quellen</span>\n    <h2>Quellen</h2>\n'
                 '    <div class="note">Zuletzt geprüft am %s. Allgemeine Information, keine Beratung.</div>\n    <ul class="quellen">\n%s\n    </ul>\n  </div>\n</section>\n'
                 % (datum_ch(x["geprueft"]), "\n".join('      <li><a href="%s" rel="noopener" target="_blank">%s</a></li>' % (html.escape(q["url"]), html.escape(q["titel"]))
                                                       for q in x["quellen"])))
    text += ('<section id="angebot" class="flaeche">\n  <div class="kopf-mitte r">\n    <span class="s-label">Angebot</span>\n    <h2>Gemessen mit Ihren eigenen Bestellungen</h2>\n'
             '    <p class="s-lead">%s</p>\n  </div>\n  <p class="u-hinweis r"><a class="btn-p" href="%s">Zur Auftragserfassung %s</a></p>\n</section>\n'
             % (html.escape(PK.AE_MESSUNG), a["pfad"], PFEIL))
    geo_pruefung(x["pfad"], x, x.get("faq", []))
    text += ('<section id="fragen">\n  <div class="artikel-text r">\n    <span class="s-label">Fragen</span>\n    <h2>Häufige Fragen</h2>\n%s\n  </div>\n</section>\n'
             % qa_liste(x["faq"]))
    text += ae_weiterlesen(x)
    x_stand = stand(x, x["geprueft"])
    kopf, seitenld = seitenkopf((START, UNTERNEHMEN, STUFE_AUTO, (a["name"], a["pfad"]), (x["kurztitel"], x["pfad"])), x["titel"],
                                datum=x_stand)
    werte = dict(gemeinsam, **kopf, **{
        "titel": html.escape(x["titel"]), "beschreibung": html.escape(x["beschreibung"]), "url": url,
        "seo_kopf": ae_robots() + seo_kopf(url),
        "kurzantwort": geo_kasten(x["kurzantwort"], geo_preis("auftragserfassung"), x_stand),
        "chip": "Ratgeber Auftragserfassung", "h1": h1_html(x["h1"]), "lead": html.escape(x["lead"]), "thema": html.escape(x["thema"]),
        "haupt_knopf": "Anfrage senden", "zweit_url": a["pfad"], "zweit_text": "Zur Auftragserfassung",
        "inhalt": text, "ablauf_kopf": PAKET_KOPF, "kontakt_titel": "Auftragserfassung: Anfrage senden",
        "anfrage": anfrage_formular("Auftragserfassung", "Unternehmen", False, "Bitte geben Sie Ihr Unternehmen an."),
        "ld": ld(*seitenld, {"@type": "Article", "headline": x["h1"], "description": x["beschreibung"], "inLanguage": "de-CH",
                             "datePublished": x["geprueft"], "dateModified": x_stand, "mainEntityOfPage": {"@id": url},
                             "author": {"@id": DOMAIN + "/ueber-uns/#person"}, "publisher": {"@id": DOMAIN + "/#org"},
                             "image": bild_objekt(OG_STANDARD)}, faq_ld(x["faq"])),
    })
    schreibe(x["pfad"].strip("/") + "/index.html", fuelle(vorlage_loesung, werte))


def entwurf_auftragserfassung(gemeinsam, vorlage_loesung):
    a = PK.AUFTRAGSERFASSUNG
    if len(a["titel"]) > 60 or len(a["beschreibung"]) > 155 or "ß" in json.dumps(a, ensure_ascii=False):
        raise SystemExit("pakete.py AUFTRAGSERFASSUNG: Titel/Beschreibung zu lang oder ß")
    url = DOMAIN + a["pfad"]
    geo_pruefung(a["pfad"], a, a["faq"][:GEO_FAQ[1]])  # Hauptseite hat mehr FAQ (Grosshandel-Fragen), nur Kurzantwort geprüft
    kopf, seitenld = seitenkopf((START, UNTERNEHMEN, STUFE_AUTO, (a["name"], a["pfad"])), a["titel"], datum=PK.AE_STAND)
    dienst_ = paket_dienst(a, url)
    dienst_["name"] = a["name"]
    dienst_["audience"] = {"@type": "BusinessAudience", "audienceType": "Grosshandel und Industrie in der Schweiz"}
    werte = dict(gemeinsam, **kopf, **{
        "titel": html.escape(a["titel"]), "beschreibung": html.escape(a["beschreibung"]), "url": url,
        "seo_kopf": ae_robots() + seo_kopf(url),
        "chip": "Grosshandel und Industrie", "h1": h1_html(a["h1"]), "lead": html.escape(a["lead"]), "thema": html.escape(a["thema"]),
        "haupt_knopf": "Anfrage senden", "zweit_url": "#vorher-nachher", "zweit_text": "Vorher und nachher",
        "kurzantwort": geo_kasten(a["kurzantwort"], geo_preis("auftragserfassung"), PK.AE_STAND),
        "inhalt": ae_inhalt(a), "ablauf_kopf": PAKET_KOPF, "kontakt_titel": "Auftragserfassung: Anfrage senden",
        "anfrage": anfrage_formular("Auftragserfassung", "Unternehmen", False, "Bitte geben Sie Ihr Unternehmen an."),
        "ld": ld(*seitenld, dienst_, faq_ld(a["faq"])),
    })
    schreibe(a["pfad"].strip("/") + "/index.html", fuelle(vorlage_loesung, werte))
    for x in PK.AE_ARTIKEL:
        ae_artikel_seite(gemeinsam, vorlage_loesung, a, x)


def llms_txt(branchen, artikel, loesungen=()):
    # Kurze Übersicht der wichtigsten Seiten für KI-Systeme (llmstxt.org), aus denselben Daten wie die Seiten
    def zeile(titel, pfad, text):
        return "- [%s](%s%s): %s" % (titel, DOMAIN, pfad, text)
    preise = geo_preis("betrieb") + " " + " ".join(
        "%s: %s pro Monat." % (b["name"], ", ".join(KT.chf(r) for _, _, r in KT.staffeln(b["id"]))) for b in KT.bausteine())
    gemeinde = gemeinde_staffeln_text("de") + ". Nur Jahresrechnung, kündbar auf Ende des laufenden Abrechnungsjahres."
    teile = ["# Meyssens", "",
             "> Digitale Lösungen aus der Schweiz: eine Plattform für Bürgerbeteiligung für Gemeinden und Büroautomatisierung "
             "für KMU (Was Ihren Betrieb verlässt, geben Sie frei.) "
             "Sprachen der Website: Deutsch (Schweiz); Startseite, Seite für Gemeinden und Branchenseiten auch Französisch, Italienisch und Englisch.", "",
             "Anschrift: Meyssens, Lionel Nickelsen, Turnhallenstrasse 13, 4460 Gelterkinden, Schweiz.",
             "Kontakt: " + KONTAKT_MAIL + " (Anfragen, Support, Rechnungen).", "",
             "Preise (Katalog %s, %s): Gemeinden pro Jahr %s Unternehmen: %s Auftragserfassung (nicht im Katalog): %s"
             % (KT.VERSION, KT.MWST.rstrip("."), gemeinde, preise, geo_preis("auftragserfassung")), "",
             "## Hauptseiten", "",
             zeile("Startseite", "/", "Überblick über beide Angebote."),
             zeile("Gemeinden", "/gemeinden/", "Plattform für Umfragen, Abstimmungen und Mitwirkung; Jahrespreis nach Einwohnerzahl."),
             zeile("Unternehmen", "/unternehmen/", "Büroautomatisierung für Schweizer KMU."),
             zeile("Preise", "/preise/", "Alle Preise und Bedingungen."),
             zeile("Über uns", "/ueber-uns/", "Wer hinter Meyssens steht."), "",
             "## Pakete für Unternehmen", ""]
    teile += [zeile(("Paket " if q.get("katalog") else "") + q["name"], q["pfad"], q["kurz"]) for q in PK.PAKETE]
    if PK.AE_SCHALTER["index"]:
        teile.append(zeile("Auftragserfassung", PK.AUFTRAGSERFASSUNG["pfad"], PK.AUFTRAGSERFASSUNG["kurzantwort"]))
        teile += [zeile(x["kurztitel"], x["pfad"], x["beschreibung"]) for x in PK.AE_ARTIKEL]

    def branche_zeile(b, beschreibung, stand_b):
        # aktuelle Beschreibung der Seite, empfohlenes Paket mit «ab»-Preis und Stand (SEO-Prüfung 06.12.2026, Befund 7)
        tief = BRANCHEN_NEU["branchen"].get(b["slug"], {}).get("tief")
        if tief and tief_paket(b["slug"])["bald"]:
            # Branchenpaket «bald»: nicht in llms.txt (Lionel 13.12.2026); Zeile wie bisher mit dem Katalogpaket der Branche
            beschreibung = mit_monat(BRANCHEN_NEU["branchen"][b["slug"]]["tief"]["solange_bald"]["llms"], branchen_preis(b["slug"])[1])
            tief = None
        if tief:
            tp = tief_paket(b["slug"])
            paket = " Passendes Paket: %s, %sab %s pro Monat, Preis nach Anzahl %s." % (tp["name"]["de"], "bald verfügbar, " if tp["bald"] else "",
                                                                                     branchen_monat(b["slug"]), tp["einheit"]["de"])
            r = BRANCHEN_NEU["branchen"][b["slug"]].get("rechner")
            if r:
                paket += " Rechner «Was kostet Sie das heute?»: %s, Beispiel %g Stunden pro Monat (Schätzung)." % (r["taetigkeit"]["de"], r["stunden_monat"])
        elif b["slug"] in BRANCHEN_PAKET:
            q, monat = branchen_preis(b["slug"])
            paket = " Passendes Paket: %s, %sab %s pro Monat." % (q["name"], "bald verfügbar, " if KT.bald(q["katalog"]) else "", monat)
            r = BRANCHEN_NEU["branchen"].get(b["slug"], {}).get("rechner")
            if r:
                paket += " Rechner «Was kostet Sie das heute?»: %s, Beispiel %g Stunden pro Monat (Schätzung)." % (r["taetigkeit"]["de"], r["stunden_monat"])
        else:
            paket = " Preis nach Aufwand, Richtwert auf Anfrage."
        return zeile(b["name"], "/branchen/%s/" % b["slug"], "%s%s Stand %s." % (beschreibung, paket, datum_ch(stand_b)))
    teile += ["", "## Branchen", "", zeile("Branchen-Übersicht", "/branchen/", "Alle Branchen mit passendem Paket, Ablauf und Preis.")]
    teile += [branche_zeile(b, b.get("seo_beschreibung") or b["beschreibung"], b["aktualisiert"]) for b in branchen]
    teile += [branche_zeile(a, a["beschreibung"], stand(a, a["geprueft"])) for a in artikel if a["art"] == "branche"]
    if loesungen:
        teile += ["", "## Automatisierung", ""] + [zeile(x["name"], x["pfad"], x["beschreibung"]) for x in loesungen]
    teile += ["", "## Ratgeber", "", zeile("Alle Ratgeber", "/ratgeber/", "Schweizer Recht und Praxis für KMU, Verwaltungen und Vereine, mit Quellen.")]
    teile += [zeile(a["name"], "/ratgeber/%s/" % a["slug"], a["beschreibung"]) for a in artikel if a["art"] == "ratgeber"]
    teile += ["", "## Werkzeuge", "", zeile("Werkzeuge", WERKZEUGE_UEBERSICHT["pfad"], "Rechner und Vorlagen zum direkten Gebrauch im Browser."),
              zeile(QR_WERKZEUG["name"], QR_WERKZEUG["pfad"], QR_WERKZEUG["beschreibung"])]
    teile += [zeile(w["name"], w["pfad"], w["beschreibung"]) for w in WERKZEUGE]
    teile += ["", "## Optional", "", zeile("Sitemap", "/sitemap.xml", "Alle Seiten mit Änderungsdatum.")]
    schreibe("llms.txt", "\n".join(teile) + "\n")


def sprach_seiten():
    # Statische Sprachfassungen /fr/, /it/, /en/ (sprachseiten.py) und ihre Einträge in der Sitemap
    import sprachseiten
    neu = sprachseiten.erzeuge(ROOT)
    karte = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
    karte = re.sub(r"  <url><loc>%s/(?:fr|it|en)/[^<]*</loc>.*?</url>\n" % re.escape(DOMAIN), "", karte)
    zeilen = []
    for u in neu:
        de = re.sub(r"^/(?:fr|it|en)/", "/", u)
        m = re.search(r"<loc>%s%s</loc><lastmod>([^<]+)</lastmod>" % (re.escape(DOMAIN), re.escape(de)), karte)
        if not m:
            raise SystemExit("Sprachseite %s: deutsche Seite fehlt in der Sitemap" % u)
        zeilen.append("  <url><loc>%s%s</loc><lastmod>%s</lastmod><changefreq>monthly</changefreq><priority>0.5</priority></url>"
                      % (DOMAIN, u, m.group(1)))
    (ROOT / "sitemap.xml").write_text(karte.replace("</urlset>", "\n".join(zeilen) + "\n</urlset>"), encoding="utf-8")
    print("Sprachseiten: %d" % len(neu))


def main():
    produkte = [p for p in json.loads(lies("produkte.json")) if p["slug"] not in GE.PRODUKTE]  # Gesundheitsberufe entfernt (30.12.2026)
    GE.schreibe_weiterleitungen(ROOT)  # an ihrer Stelle nur Weiterleitungen (alle 37, auch /fr/ /it/ /en/)
    slugs = set()
    for p in produkte:
        fehlt = [f for f in FELDER if not str(p.get(f, "")).strip()]
        if fehlt:
            raise SystemExit("%s: Felder fehlen: %s" % (p.get("slug", "?"), ", ".join(fehlt)))
        if p["status"] not in STUFEN:
            raise SystemExit("%s: unbekannter Status %r (erlaubt: %s)" % (p["slug"], p["status"], ", ".join(STUFEN)))
        if not re.fullmatch(r"[a-z0-9-]+", p["slug"]) or p["slug"] in slugs:
            raise SystemExit("Ungültiger oder doppelter Slug: %s" % p["slug"])
        slugs.add(p["slug"])
        if ist_baustein(p):
            fehlt = [f for f in BAUSTEIN_FELDER if not p.get(f)]
            if p.get("aufwand") not in AUFWAND:
                fehlt.append("aufwand (%s)" % ", ".join(AUFWAND))
            if not isinstance(p.get("personendaten"), bool):
                fehlt.append("personendaten (true oder false)")
            if not all(q["url"].startswith("https://") for q in p.get("quellen", [])):
                fehlt.append("quellen mit https-Links")
            if fehlt:
                raise SystemExit("Ablauf %s: %s" % (p["slug"], ", ".join(fehlt)))
    nach_slug = {p["slug"]: p for p in produkte}
    allgemein = [p for p in produkte if not ist_baustein(p)]

    branchen = [b for b in json.loads(lies("branchen.json")) if b["slug"] not in GE.BRANCHEN]
    bslugs = set()
    for b in branchen:
        fehlt = [f for f in ("slug", "name", "fuer", "kurz", "beschreibung", "intro", "besonderheit") if not b.get(f)]
        for f, n in (("probleme", 3), ("szenarien", 3)):
            if len(b.get(f, [])) != n:
                fehlt.append("%s (genau %d)" % (f, n))
        if not 2 <= len(b.get("produkte", [])) <= 3:
            fehlt.append("produkte (2 bis 3)")
        if fehlt:
            raise SystemExit("Branche %s: %s" % (b.get("slug", "?"), ", ".join(fehlt)))
        unbekannt = [s for s in b["produkte"] if s not in nach_slug]
        if unbekannt:
            raise SystemExit("Branche %s: unbekannte Produkte %s" % (b["slug"], ", ".join(unbekannt)))
        if not re.fullmatch(r"[a-z0-9-]+", b["slug"]) or b["slug"] in bslugs:
            raise SystemExit("Ungültiger oder doppelter Branchen-Slug: %s" % b["slug"])
        bslugs.add(b["slug"])

    artikel = [a for a in json.loads(lies("artikel.json")) if a["slug"] not in GE.BRANCHEN + GE.RATGEBER]
    # Neue Branche = nur eine Datei branchen_neu/<slug>.json: ohne Eintrag in branchen.json/artikel.json wird er aus der Datei erzeugt
    alt_slugs = bslugs | {a["slug"] for a in artikel if a["art"] == "branche"}
    for s_, n_ in sorted(BRANCHEN_NEU["branchen"].items()):
        if s_ not in alt_slugs:
            branchen.append(BN.eintrag_aus_json(s_, n_))
            bslugs.add(s_)
    # Monatspreis aus dem Katalog in die deutschen Texte (Platzhalter %(monat)s in Preis-FAQ und Beschreibungen)
    def setze_monat(o, monat, slug):
        if isinstance(o, dict):
            return {k: setze_monat(v, monat, slug) for k, v in o.items()}
        if isinstance(o, list):
            return [setze_monat(v, monat, slug) for v in o]
        if isinstance(o, str) and "%(monat)s" in o:
            if not monat:
                raise SystemExit("%s: Platzhalter %%(monat)s ohne Ablauf" % slug)
            return mit_monat(o, monat)
        return o
    branchen = [setze_monat(b, branchen_monat(b["slug"]) if b["slug"] in BRANCHEN_PAKET else None, b["slug"]) for b in branchen]
    artikel = [setze_monat(a, branchen_preis(a["slug"])[1] if a["art"] == "branche" and a["slug"] in BRANCHEN_PAKET else None, a["slug"])
               for a in artikel]
    for a in artikel:
        pruefe_artikel(a, nach_slug)
    aslugs = {(a["art"], a["slug"]) for a in artikel}
    if len(aslugs) != len(artikel) or {a["slug"] for a in artikel if a["art"] == "branche"} & bslugs:
        raise SystemExit("Doppelter Artikel-Slug")
    artikel_branchen = [a for a in artikel if a["art"] == "branche"]
    ablaeufe = json.loads(lies("ablaeufe.json"))
    ablaeufe["branchen"] = {k: v for k, v in ablaeufe["branchen"].items() if k not in GE.BRANCHEN}
    schnipsel_ablaeufe = lies("ablaeufe.html")
    branchen_ablaeufe = json.loads(lies("branchen_ablaeufe.json"))
    # Mini-Beispiel nur für Branchen im alten Aufbau nötig (neue Branchenseiten zeigen ihre Abläufe aus der Branchendatei)
    alter_aufbau = (bslugs | {a["slug"] for a in artikel_branchen}) - set(BRANCHEN_NEU["branchen"])
    if not alter_aufbau <= set(ablaeufe["branchen"]) or not set(ablaeufe["branchen"]) <= bslugs | {a["slug"] for a in artikel_branchen}:
        raise SystemExit("ablaeufe.json: Mini-Beispiel fehlt für eine Branche im alten Aufbau oder gehört zu keiner Branche")
    if "ß" in json.dumps(ablaeufe, ensure_ascii=False) + schnipsel_ablaeufe:
        raise SystemExit("ablaeufe.json/ablaeufe.html: ß im Text")
    for a in artikel:
        au = a.get("automatisierung")
        if not au:
            continue
        fehlt = [f for f in ("intro", "kette", "demo", "geprueft") if not au.get(f)]
        if not 3 <= len(au.get("bausteine", [])) <= 4:
            fehlt.append("bausteine (3 bis 4)")
        if fehlt or a["art"] != "branche":
            raise SystemExit("Automatisierung %s: %s" % (a["slug"], ", ".join(fehlt) or "nur auf Branchenseiten"))
        for s in au["bausteine"]:
            if s not in nach_slug or nach_slug[s].get("branche") != a["slug"]:
                raise SystemExit("Automatisierung %s: %s ist kein Ablauf dieser Branche" % (a["slug"], s))
        if au["demo"] not in au["bausteine"]:
            raise SystemExit("Automatisierung %s: Demo muss einer der Abläufe sein" % a["slug"])
    for b in branchen:
        for x in b.get("bausteine", []):
            if x not in nach_slug or nach_slug[x].get("branche") != b["slug"]:
                raise SystemExit("Branche %s: %s ist kein Ablauf dieser Branche" % (b["slug"], x))
    for p in produkte:
        if ist_baustein(p) and p["slug"] not in a_bausteine(artikel, branchen):
            raise SystemExit("Ablauf %s steht auf keiner Branchenseite" % p["slug"])
        for q in p.get("faq", []):
            if not q.get("frage") or not q.get("antwort"):
                raise SystemExit("Ablauf %s: FAQ unvollständig" % p["slug"])
    ratgeber = [a for a in artikel if a["art"] == "ratgeber"]
    nach_ratgeber = {a["slug"]: a for a in ratgeber}
    for b in (b for b in branchen if b.get("automatisierungen")):
        pruefe_automatisierungen(b, nach_slug, nach_ratgeber)

    # Seiten und ihre Verknüpfungen aus den Daten: Branche ↔ Abläufe/Produkte ↔ Ratgeber
    info, netz = {}, {}
    def verbinde(a, b):
        for x, y in ((a, b), (b, a)):
            netz.setdefault(x, [])
            if y not in netz[x]:
                netz[x].append(y)
    for p in produkte:
        info["/produkte/%s/" % p["slug"]] = {"typ": "baustein" if ist_baustein(p) else "produkt",
                                             "art": "Paket" if ist_baustein(p) else "Produkt",
                                             "name": p["name"], "text": anfang(p["kurzbeschreibung"], 70)}
    for b in branchen:
        info["/branchen/%s/" % b["slug"]] = {"typ": "branche", "art": "Branche", "name": b["name"], "text": b["kurz"]}
    for a in artikel:
        info["/%s/%s/" % (ARTEN[a["art"]]["ordner"], a["slug"])] = {
            "typ": "branche" if a["art"] == "branche" else "ratgeber", "art": "Branche" if a["art"] == "branche" else "Ratgeber",
            "name": a["name"], "text": a.get("kurz") or anfang(a["beschreibung"], 70)}
    for b in branchen:
        for x in b.get("bausteine", []) + b["produkte"]:
            verbinde("/branchen/%s/" % b["slug"], "/produkte/%s/" % x)
    for a in artikel:
        url_a = "/%s/%s/" % (ARTEN[a["art"]]["ordner"], a["slug"])
        ziele = ["/produkte/%s/" % x for x in a.get("automatisierung", {}).get("bausteine", []) + a["produkte"]]
        ziele += [l["url"] for l in a["weiterlesen"]] + re.findall(r'href="(/[^"#]*)', lies("artikel/%s.html" % a["slug"]))
        for z in ziele:
            if z in info:
                verbinde(url_a, z)
    # Allgemeine Produkte (in mehr als 5 Branchen, z. B. Mail-Assistent) verbinden Ratgeber nicht mit jeder Branche
    zaehler = {}
    for b in branchen:
        for x in set(b["produkte"] + b.get("bausteine", [])):
            zaehler[x] = zaehler.get(x, 0) + 1
    allgemein_p = {x for x, n in zaehler.items() if n > 5}
    for r in ratgeber:
        for b in branchen:
            if (set(r["produkte"]) - allgemein_p) & set(b["produkte"] + b.get("bausteine", [])) or \
                    b.get("automatisierungen", {}).get("ratgeber") == r["slug"]:
                verbinde("/ratgeber/%s/" % r["slug"], "/branchen/%s/" % b["slug"])
    ZIELNAMEN.update({u: x["name"] for u, x in info.items()})
    for p in (p for p in produkte if ist_baustein(p)):
        verbinde("/produkte/%s/" % p["slug"], "/branchen/%s/" % p["branche"])
        for l in p.get("weiterlesen", []):
            if l["url"] in info:
                verbinde("/produkte/%s/" % p["slug"], l["url"])

    start = lies("index.html")
    gemeinden = lies("gemeinden/index.html")
    gemeinsam = {name: abschnitt(start, name) for name in ("head", "kopf", "fuss", "rechtliches", "skripte")}
    # zus 30.12.2026: Die Unterseiten im Pferd-Stil brauchen assets/seiten-pferd.css. Die neue Startseite (web) lädt sie nicht mehr
    # im gemeinsamen Kopf; deshalb hier nach site.css einsetzen, wenn sie fehlt.
    if "/assets/seiten-pferd.css" not in gemeinsam["head"]:
        _m = re.search(r'<link rel="stylesheet" href="/assets/site\.css[^"]*">\n?', gemeinsam["head"])
        if not _m:
            raise SystemExit("gemeinsamer Kopf: site.css fehlt, seiten-pferd.css kann nicht eingesetzt werden")
        _vor = gemeinsam["head"][:_m.end()]
        gemeinsam["head"] = ((_vor if _vor.endswith("\n") else _vor + "\n") + '<link rel="stylesheet" href="/assets/seiten-pferd.css">'
                             + ("\n" if gemeinsam["head"][_m.end():] else "") + gemeinsam["head"][_m.end():])
    gemeinsam["kopf"] = kopf_allgemein(gemeinsam["kopf"])
    gemeinsam["kurzantwort"] = ""  # nur Branchen-, Ratgeber- und Paketseiten füllen den Kasten «Kurz gesagt»

    # Produkt-, Paket- und Branchenformulare: Ziel und Einwilligung (FORMULAR_ZIEL, EINWILLIGUNG), Absende-Skript aus der Gemeinden-Seite
    formular_ziel = FORMULAR_ZIEL
    einwilligung = EINWILLIGUNG
    formular_skript = zwischen(gemeinden, "// --- Kontaktformular", "</script>")

    ansichten = lies("ansichten.html")
    vorlage_produkt = lies("vorlage_produkt.html")
    for p in allgemein:
        e = {k: html.escape(str(v)) for k, v in p.items()}
        stufe = {k: html.escape(v) for k, v in produkt_stufe(p).items()}
        url = "%s/produkte/%s/" % (DOMAIN, p["slug"])
        hinweis = ""
        if p.get("hinweis"):
            hinweis = '  <div class="note">%s</div>' % e["hinweis"]
        kopf, seitenld = seitenkopf((START, STUFE_PRODUKTE, (p["name"], "/produkte/%s/" % p["slug"])),
                               p.get("seo_titel") or "%s – Meyssens" % p["name"])
        werte = dict(gemeinsam, **kopf, **{
            "titel": html.escape(p.get("seo_titel") or "%s – Meyssens" % p["name"]),
            "beschreibung": html.escape(p.get("seo_beschreibung") or kurz(p["kurzbeschreibung"])),
            "url": url,
            "seo_kopf": seo_kopf(url),
            "name": e["name"],
            "h1": html.escape(p.get("h1") or p["name"]),
            "status_badge": stufe["badge"],
            "status_text": stufe["text"],
            "pilot_angebot": preis_angebot(p),
            "knopf": stufe["knopf"],
            "kurzbeschreibung": e["kurzbeschreibung"],
            "problem": e["problem"],
            "loesung": e["loesung"],
            "fuer_wen": e["fuer_wen"],
            "hinweis": hinweis,
            "schweiz": e["schweiz"],
            "demo": demo(p.get("demo"), "produkt"),
            "ansicht": produkt_ansicht(ansichten, p),
            "ld": ld(*seitenld, dienst(p, url), software(p, url)),
            "ratgeber_links": ratgeber_abschnitt(p["slug"], ratgeber),
            "formular_ziel": formular_ziel,
            "einwilligung": einwilligung,
            "formular_skript": formular_skript,
        })
        schreibe("produkte/%s/index.html" % p["slug"], fuelle(vorlage_produkt, werte))

    vorlage_branche = lies("vorlage_branche.html")
    vorlage_branche_neu = lies("vorlage_branche_neu.html")
    branchen_neu = BRANCHEN_NEU

    def bn_seite(b, burl, kopf, seitenld, titel_b, beschreibung, quellen_b, preis_text, stand_b, ld_extra, langtext):
        # Neuer Aufbau (Auftrag Lionel 06.12.2026): branche_neu.py, vorlage_branche_neu.html; Branchen und Langtext-Branchen
        n = branchen_neu["branchen"][b["slug"]]
        weiter = [(u, name) for u, _, name, _ in verwandte(netz, info, burl)]
        # Ratgeber, die sonst auf keiner Branchenseite stehen und ausdrücklich auf diese Branche verweisen (Feld weiterlesen),
        # ersetzen den letzten Link, der kein Ratgeber ist (genau 3 Links bleiben)
        if "ohne_branche" not in RG_CACHE:
            ueberall = {u for bu in info if info[bu]["typ"] == "branche" for u, _, _, _ in verwandte(netz, info, bu)}
            RG_CACHE["ohne_branche"] = [r for r in ratgeber if "/ratgeber/%s/" % r["slug"] not in ueberall]
            zaehl = collections.Counter(u for bu in info if info[bu]["typ"] == "branche" for u, _, _, _ in verwandte(netz, info, bu))
            RG_CACHE["mehrfach"] = {u for u, n_ in zaehl.items() if n_ > 1}
        for r in RG_CACHE["ohne_branche"]:
            ru = "/ratgeber/%s/" % r["slug"]
            if any(l["url"] == burl for l in r["weiterlesen"]) and ru not in {u for u, _ in weiter}:
                # sonst einen Ratgeber, den auch eine andere Branchenseite verlinkt (z. B. /branchen/vereine/, E-77)
                ersetzbar = ([i for i in range(len(weiter)) if not weiter[i][0].startswith("/ratgeber/")]
                             or [i for i in range(len(weiter)) if weiter[i][0] in RG_CACHE["mehrfach"]])
                if ersetzbar:
                    weiter[ersetzbar[-1]] = (ru, r["name"])
        ba = branchen_ablaeufe.get(b["slug"], {"ablaeufe": [], "quellen": []})
        if not all(x["url"].startswith("https://") for x in ba["quellen"] + quellen_b):
            raise SystemExit("Branche %s: Quellen nur mit https" % b["slug"])
        allg = dict(branchen_neu["allgemein"])
        allg.update(branchen_neu["allgemein2"] if n.get("aufbau") == 2 else {})
        allg.update(n.get("allgemein", {}))
        werte_bn, sprachen_js, texte_bn = BN.baue(b, n, branchen_neu["allgemein"], {
            "allgemein2": branchen_neu["allgemein2"],
            # Tiefenausbau (Pilot Treuhand, 13.12.2026): Branchenpaket mit Stufen, gemeinsame Texte aus branchen_neu/_tief.json
            "tief_paket": tief_paket(b["slug"]) if n.get("tief") else None,
            "tief_allgemein": json.loads((ROOT / BN.ORDNER / BN.TIEF_DATEI).read_text(encoding="utf-8")) if n.get("tief") or n.get("module") else {},
            # Module «bald»: Staffeln aus dem Katalog (E-156, sichtbar nur_branchenseite), sonst aus branchen_neu/_module.json
            "module": module_mit_katalog(),
            "preis": branchen_preis(b["slug"]) if b["slug"] in BRANCHEN_PAKET else None,
            # Pferd-Stil (30.12.2026): Grössen des Pakets aus dem Katalog für «Was kostet es?» (nicht im Tiefenausbau)
            "staffeln": KT.staffeln(n["paket"]) if n.get("paket") and not n.get("tief") else [],
            "bald": tief_paket(b["slug"])["bald"] if n.get("tief") else b["slug"] in BRANCHEN_PAKET and KT.bald(PAKET_NACH_SLUG[BRANCHEN_PAKET[b["slug"]]]["katalog"]),
            "start": KT.start_uebersetzt(KT.START["bausteine"][PAKET_NACH_SLUG[BRANCHEN_PAKET[b["slug"]]]["katalog"]])
                     if b["slug"] in BRANCHEN_PAKET else None,
            "katalog_preise": {s: {"monat": KT.chf(KT.ab_monat(bid)), "bald": KT.bald(bid)} for s, bid in PRODUKT_KATALOG.items()},
            # E-91 Punkt 9: «Weitere Pakete» darf auch bestellbare Pakete nennen (Eintrag = Paketpfad, z. B. "/anfragen/")
            "paket_preise": {q["pfad"]: {"monat": KT.chf(KT.ab_monat(q["katalog"])), "bald": KT.bald(q["katalog"]), "name": q["name"]}
                             for q in PK.PAKETE},
            # Funnel (Auftrag Lionel 07.12.2026): Hauptknopf zum Konfigurator, Rechner mit kleinstem Monatspreis, MWST-Hinweis (E-59)
            "start_modus": KT.start(n["paket"])["modus"] if n.get("paket") else None,
            "paket05": paket05(),  # Endtext 05b (C2)
            "einrichtung": {s_: KT.einrichtung_satz(s_) for s_ in ("de", "fr", "it", "en")},  # Lionel 30.12.2026 statt «ohne Einrichtungsgebühr»
            "preis_rappen": (tief_paket(b["slug"])["stufen"][0]["preis_monat_rappen"] if n.get("tief")
                             else KT.ab_monat(n["paket"]) if n.get("paket") else None),
            "mwst": mwst_uebersetzt(),
            "preis_text": preis_text,
            "stand": stand_b,
            "ablaeufe": ba,
            "quellen": ba["quellen"] + quellen_b,
            "weiterlesen": weiter,
            "nach_slug": nach_slug,
            "branchen_namen": {s_: x_["name"] for s_, x_ in branchen_neu["branchen"].items() if not GE.entfernt("/branchen/%s/" % s_)},
            "langtext": langtext,
            "geprueft": datetime.date.fromisoformat(b["geprueft"]).strftime("%d.%m.%Y") if langtext else "",
            "anfrage": anfrage_formular("Branche " + b["name"], allg["anf.org"]["de"], True, "Bitte geben Sie Ihren Betrieb an."),
            "werte": dict(gemeinsam, **kopf, **{
                "kopf": kopf_sprachen(abschnitt(start, "kopf")),
                "titel": html.escape(titel_b),
                "beschreibung": html.escape(beschreibung),
                "url": DOMAIN + burl,
                "seo_kopf": seo_kopf(DOMAIN + burl),
                "ld": ld(*seitenld, *ld_extra,
                         {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q["frage"],
                          "acceptedAnswer": {"@type": "Answer", "text": q["antwort"]}} for q in BN.faq_sichtbar(b["slug"], b, n)]}),
            }),
        })
        seite = fuelle(vorlage_branche_neu, werte_bn)
        BN.pruefe_seite(seite, texte_bn, b["slug"])
        schreibe(burl.strip("/") + "/index.html", seite)
        (ROOT / "assets" / ("branche-%s-sprachen.js" % b["slug"])).write_text(sprachen_js, encoding="utf-8")
    for b in branchen:
        fuer = b["fuer"]
        burl = "/branchen/%s/" % b["slug"]
        geo_pruefung(burl, b, b["faq"])
        if b["slug"] in BRANCHEN_PAKET and not branchen_neu["branchen"].get(b["slug"], {}).get("tief"):
            branchen_preis_pruefung(b["slug"], b["faq"])  # Tiefenausbau: Prüfung der Preisfrage in branche_neu.baue
        kopf, seitenld = seitenkopf((START, STUFE_BRANCHEN, (b["name"], burl)), b.get("seo_titel") or titel_branche(b),
                               og_branche(b["slug"], b["name"]), stand(b, b["aktualisiert"]))
        if b["slug"] in branchen_neu["branchen"]:
            bn_seite(b, burl, kopf, seitenld, b.get("seo_titel") or titel_branche(b), b.get("seo_beschreibung") or b["beschreibung"],
                     b.get("quellen", []), geo_preis("verein") if b["slug"] not in BRANCHEN_PAKET else geo_preis("branche", b["slug"]),
                     b["aktualisiert"], [] if branchen_neu["branchen"][b["slug"]].get("tief") else branchen_paket_ld(b["slug"], b["name"], burl), "")
            continue
        werte = dict(gemeinsam, **kopf, **{
            "verwandt": branchen_ratgeber(b, ratgeber) + branchen_quellen(b) + verwandt_abschnitt(verwandte(netz, info, burl)),
            "ablauf_kopf": ABLAUF_KOPF,
            "ablauf_beispiel": ablauf_beispiel(b["slug"], ablaeufe, nach_slug),
            "branchen_ablaeufe": branchen_ablaeufe_html(b["slug"], branchen_ablaeufe),
            "kurzantwort": geo_kasten(b["kurzantwort"], geo_preis("verein") if burl in VEREINS_SEITEN
                                       else geo_preis("branche", b["slug"]), b["aktualisiert"]),
            "titel": html.escape(b.get("seo_titel") or titel_branche(b)),
            "beschreibung": html.escape(b.get("seo_beschreibung") or b["beschreibung"]),
            "url": "%s/branchen/%s/" % (DOMAIN, b["slug"]),
            "seo_kopf": seo_kopf("%s/branchen/%s/" % (DOMAIN, b["slug"])),
            "h1": h1_html(b.get("h1") or "Digitale Infrastruktur für %s" % fuer),
            "name": html.escape(b["name"]),
            "fuer": html.escape(fuer),
            "intro": html.escape(b["intro"]),
            "probleme": "\n".join(karte("", x["titel"], x["text"]) for x in b["probleme"]),
            "szenarien": "\n".join(karte("Beispielszenario", x["titel"], x["text"]) for x in b["szenarien"]),
            "demo": demo(b.get("demo"), "branche"),
            # FAQPage nur aus den sichtbaren Fragen der Seite
            "ld": ld(*seitenld,
                     {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q["frage"],
                      "acceptedAnswer": {"@type": "Answer", "text": q["antwort"]}} for q in b["faq"]]}),
            "besonderheit_titel": html.escape(b["besonderheit"]["titel"]),
            "besonderheit_text": html.escape(b["besonderheit"]["text"]),
            "schweiz": html.escape(b["schweiz"]),
            "produkte": "\n".join(angebot(nach_slug[s], ansichten) for s in b["produkte"]),
            "sprung_auto": '<a href="#automatisierung">Automatisierungen</a>' if b.get("automatisierungen") else "",
            "bausteine_abschnitt": automatisierungen(b, nach_slug, nach_ratgeber, formular_ziel, einwilligung) if b.get("automatisierungen") else ('<section id="bausteine">\n  <div class="r">\n    <span class="s-label">Automatisierung</span>\n'
                                    '    <h2>Pakete für %s</h2>\n    <p class="s-lead">%s Was Ihren Betrieb verlässt, geben Sie frei.</p>\n  </div>\n  <div class="angebot-raster">\n%s\n  </div>\n'
                                    '</section>\n' % (html.escape(b["name"]), html.escape(b.get("bausteine_intro", "")),
                                                     "\n".join(angebot(nach_slug[x]) for x in b["bausteine"]))
                                    if b.get("bausteine") else ""),
            "faq": qa_liste(b["faq"]),
            "formular_ziel": formular_ziel,
            "einwilligung": einwilligung,
            "formular_skript": formular_skript,
        })
        seite = fuelle(vorlage_branche, werte)
        if "/branchen/%s/" % b["slug"] in VEREINS_SEITEN:
            alt = '<a href="/unternehmen/" class="back-link">← Zurück zu Unternehmen</a>'
            if seite.count(alt) != 1:
                raise SystemExit("Branche %s: Zurück-Link nicht gefunden" % b["slug"])
            seite = seite.replace(alt, '<a href="%s" class="back-link">← %s</a>' % VEREINS_ZURUECK)
        if b.get("automatisierungen"):
            n = worte(zwischen(seite, '<section id="automatisierung"', "</section>"))
            hinweis = "" if AUTOMATISIERUNGEN_WORTE[0] <= n <= AUTOMATISIERUNGEN_WORTE[1] else "  ACHTUNG: ausserhalb %d bis %d" % AUTOMATISIERUNGEN_WORTE
            print("Wörter /branchen/%s/#automatisierung: %d%s" % (b["slug"], n, hinweis))
        schreibe("branchen/%s/index.html" % b["slug"], seite)

    # Alle Seiten, auf die Langtext-Seiten intern verlinken dürfen
    bekannte_seiten = {"/", "/gemeinden/", "/unternehmen/", QR_WERKZEUG["pfad"], WERKZEUGE_UEBERSICHT["pfad"]}
    bekannte_seiten |= {w["pfad"] for w in WERKZEUGE}
    bekannte_seiten |= {"/produkte/%s/" % s for s in slugs} | {"/branchen/%s/" % s for s in bslugs}
    bekannte_seiten |= {"/%s/%s/" % (ARTEN[a["art"]]["ordner"], a["slug"]) for a in artikel}
    # Paketseiten der Katalog-Pakete und Preise (Ratgeber verlinken das passende Paket, Auftrag Lionel 08.12.2026)
    bekannte_seiten |= {q["pfad"] for q in PK.PAKETE} | {"/preise/"}

    vorlage_artikel = lies("vorlage_artikel.html")
    for a in artikel:
        art = ARTEN[a["art"]]
        pfad = "/%s/%s/" % (art["ordner"], a["slug"])
        inhalt = lies("artikel/%s.html" % a["slug"]).rstrip("\n")
        for link in a["weiterlesen"]:
            if link["url"] not in bekannte_seiten:
                raise SystemExit("Artikel %s: Weiterlesen auf unbekannte Seite %s" % (a["slug"], link["url"]))
        for ziel in re.findall(r'href="(/[^"#]*)', inhalt):
            if ziel not in bekannte_seiten and not (ziel.startswith("/downloads/") and (ROOT / ziel.lstrip("/")).is_file()):
                raise SystemExit("Artikel %s: interner Link auf unbekannte Seite %s" % (a["slug"], ziel))
        roh = inhalt + json.dumps(a, ensure_ascii=False)
        if "[Status" in roh or "ß" in roh:
            raise SystemExit("Artikel %s: Platzhalter [Status ...] oder ß im Text" % a["slug"])
        datum = datetime.date.fromisoformat(a["geprueft"])
        stufe_a = STUFE_BRANCHEN if a["art"] == "branche" else STUFE_RATGEBER
        bild_a = (og_branche(a["slug"], a["name"]) if a["art"] == "branche"
                  else og_eigen("ratgeber", a["slug"], "Ratgeber von Meyssens: %s" % a["name"], OG_STANDARD))
        geo_pruefung(pfad, a, a["faq"])
        kopf, seitenld = seitenkopf((START, stufe_a, (a["name"], pfad)), a["titel"], bild_a, stand(a, a["geprueft"]))
        if a["art"] == "branche" and a["slug"] in branchen_neu["branchen"]:
            # Langtext-Branche im neuen Aufbau: Langtext (nur Deutsch) als Abschnitt «Hintergrund» unter den Fragen
            bn_seite(a, pfad, kopf, seitenld, a["titel"], a["beschreibung"], a["quellen"], geo_preis("branche", a["slug"]),
                     stand(a, a["geprueft"]),
                     [{"@type": "Article", "headline": a["h1"], "description": a["beschreibung"],
                       "inLanguage": "de-CH", "datePublished": a["veroeffentlicht"], "dateModified": stand(a, a["geprueft"]),
                       "mainEntityOfPage": {"@id": DOMAIN + pfad}, "author": {"@id": DOMAIN + "/ueber-uns/#person"},
                       "publisher": {"@id": DOMAIN + "/#org"}, "image": bild_objekt(bild_a)}] + branchen_paket_ld(a["slug"], a["name"], pfad), inhalt)
            continue
        werte = dict(gemeinsam, **kopf, **{
            "verwandt": verwandt_abschnitt(verwandte(netz, info, pfad)),
            "ablauf_kopf": ABLAUF_KOPF if a["art"] == "branche" else "",
            "ablauf_beispiel": ablauf_beispiel(a["slug"], ablaeufe, nach_slug) if a["art"] == "branche" else "",
            "branchen_ablaeufe": branchen_ablaeufe_html(a["slug"], branchen_ablaeufe) if a["art"] == "branche" else "",
            "titel": html.escape(a["titel"]),
            "beschreibung": html.escape(a["beschreibung"]),
            "url": DOMAIN + pfad,
            "seo_kopf": seo_kopf(DOMAIN + pfad),
            "name": html.escape(a["name"]),
            "chip": html.escape(a["name"] if a["art"] == "branche" else "Ratgeber"),
            "kurzantwort": geo_kasten(a["kurzantwort"], geo_preis("verein") if pfad in VEREINS_SEITEN or a["slug"] in SCHUL_RATGEBER
                                       else geo_preis("branche", a["slug"]) if a["art"] == "branche"
                                       else geo_preis("ohne_wartung") if a["slug"] in OHNE_WARTUNG_RATGEBER
                                       else geo_preis("betrieb"), stand(a, a["geprueft"])),
            "h1": html.escape(a["h1"]),
            "lead": html.escape(a["lead"]),
            "autor": AUTOR,
            "geprueft": datum.strftime("%d.%m.%Y"),
            "inhalt": inhalt,
            "toc": inhaltsverzeichnis(inhalt, bool(a.get("automatisierung"))),
            "automatisierung": automatisierung(a, nach_slug, ansichten, formular_ziel, einwilligung),
            "faq": "\n".join('    <div class="qa">\n      <h3>%s</h3>\n      <p>%s</p>\n    </div>'
                             % (html.escape(q["frage"]), html.escape(q["antwort"])) for q in a["faq"]),
            "weiterlesen": "\n".join('    <a href="%s" class="feat tile">\n      <h3>%s</h3>\n      <p>%s</p>\n'
                                     '      <span class="way-go">Weiterlesen %s</span>\n    </a>'
                                     % (l["url"], html.escape(l["titel"]), html.escape(l["grund"]), PFEIL)
                                     for l in a["weiterlesen"]),
            "ehrlich": html.escape(ehrlich([nach_slug[s] for s in a["produkte"]], artikel_paket(a["paket"]) if a.get("paket") else None)),
            "produkte": "\n".join(([paket_karte(artikel_paket(a["paket"]))] if a.get("paket") else [])
                                  + [angebot(nach_slug[s]) for s in a["produkte"]]),
            "quellen": "\n".join('      <li><a href="%s" target="_blank" rel="noopener">%s</a></li>'
                                 % (html.escape(q["url"]), html.escape(q["titel"])) for q in a["quellen"]),
            "zurueck_url": (VEREINS_ZURUECK if a["slug"] in VEREINS_RATGEBER else art["zurueck"])[0],
            "zurueck_text": (VEREINS_ZURUECK if a["slug"] in VEREINS_RATGEBER else art["zurueck"])[1],
            "anfrage_titel": art["anfrage"],
            "betreff": html.escape(art["betreff"] % a["name"]),
            "feld": art["feld"][0],
            "feld_label": art["feld"][1],
            # Article und FAQPage nur aus dem sichtbaren Inhalt der Seite
            "ld": ld(*seitenld,
                     {"@type": "Article", "headline": a["h1"], "description": a["beschreibung"],
                      "inLanguage": "de-CH", "datePublished": a["veroeffentlicht"], "dateModified": stand(a, a["geprueft"]),
                      "mainEntityOfPage": {"@id": DOMAIN + pfad}, "author": {"@id": DOMAIN + "/ueber-uns/#person"},
                      "publisher": {"@id": DOMAIN + "/#org"}, "image": bild_objekt(bild_a)},
                     {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q["frage"],
                      "acceptedAnswer": {"@type": "Answer", "text": q["antwort"]}} for q in a["faq"]]}),
            "formular_ziel": formular_ziel,
            "einwilligung": einwilligung,
            "formular_skript": formular_skript,
        })
        seite = fuelle(vorlage_artikel, werte)
        if a["art"] == "ratgeber":  # gemeinsame Artikel-Vorlage Hilfe/Ratgeber (C4, 30.12.2026): seite_info.artikel
            seite = SI.artikel(seite)
        # Wortzahl ohne den Kasten «Kurz gesagt» (Zusammenfassung, kein Fliesstext)
        n = worte(ohne_automatisierung(re.sub(r'<div class="kurzantwort".*?</div>', "", zwischen(seite, '<main id="main"', '<section id="quellen"'), flags=re.S)))
        hinweis = "" if WORTE[0] <= n <= WORTE[1] else "  ACHTUNG: ausserhalb %d bis %d" % WORTE
        print("Wörter %s: %d%s" % (pfad, n, hinweis))
        if a.get("automatisierung"):
            n = worte(zwischen(seite, '<section id="automatisierung"', "</section>"))
            hinweis = "" if AUTO_WORTE[0] <= n <= AUTO_WORTE[1] else "  ACHTUNG: ausserhalb %d bis %d" % AUTO_WORTE
            print("Wörter %s#automatisierung: %d%s" % (pfad, n, hinweis))
        schreibe(pfad.strip("/") + "/index.html", seite)

    vorlage_baustein = lies("vorlage_baustein.html")
    nach_branche = {a["slug"]: a for a in artikel_branchen}
    nach_branche.update({b["slug"]: b for b in branchen})
    for p in (p for p in produkte if ist_baustein(p)):
        b = nach_branche[p["branche"]]
        langtext = "automatisierung" in b
        reihe = b["automatisierung"]["bausteine"] if langtext else b.get("bausteine", [])
        e = {k: html.escape(str(v)) for k, v in p.items() if isinstance(v, str)}
        stufe = {k: html.escape(v) for k, v in STUFEN[p["status"]].items()}
        pfad = "/produkte/%s/" % p["slug"]
        roh = json.dumps(p, ensure_ascii=False)
        if "[Status" in roh or "ß" in roh:
            raise SystemExit("Ablauf %s: Platzhalter [Status ...] oder ß im Text" % p["slug"])
        andere = [nach_slug[s] for s in reihe if s != p["slug"]]
        daten = ('    <ul class="bedingungen">\n%s\n    </ul>\n' % "\n".join("      <li>%s</li>" % html.escape(x) for x in BEDINGUNGEN)
                 if p["personendaten"] else "")
        kopf, seitenld = seitenkopf((START, STUFE_BRANCHEN, (b["name"], "/branchen/%s/" % b["slug"]), (p["name"], pfad)),
                               p.get("seo_titel") or "%s – Meyssens" % p["name"],
                               og_eigen("baustein", p["slug"], "Ablauf für %s: %s" % (b["name"], p["name"]), og_branche(b["slug"], b["name"])))
        werte = dict(gemeinsam, **kopf, **{
            "verwandt": ratgeber_abschnitt(p["slug"], ratgeber) + verwandt_abschnitt(verwandte(netz, info, pfad)),
            "titel": html.escape(p.get("seo_titel") or "%s – Meyssens" % p["name"]),
            "beschreibung": html.escape(p.get("seo_beschreibung") or kurz(p["kurzbeschreibung"])),
            "url": DOMAIN + pfad,
            "seo_kopf": seo_kopf(DOMAIN + pfad),
            "name": e["name"],
            "branche": html.escape(b["name"]),
            "branche_url": "/branchen/%s/" % b["slug"],
            "branche_anker": "#automatisierung" if langtext or b.get("automatisierungen") else "#bausteine",
            "status_badge": stufe["badge"],
            "status_text": stufe["text"],
            "pilot_angebot": preis_angebot(p),
            "knopf": stufe["knopf"],
            "kurzbeschreibung": e["kurzbeschreibung"],
            "problem": e["problem"],
            "loesung": e["loesung"],
            "mensch": e["mensch"],
            "fuer_wen": e["fuer_wen"],
            "aufwand": e["aufwand"],
            "daten": e["daten"],
            "bedingungen": daten,
            "regel": "<strong>%s</strong> %s" % REGEL,
            "geprueft": datetime.date.fromisoformat(p["geprueft"]).strftime("%d.%m.%Y"),
            "ansicht": produkt_ansicht(ansichten, p),
            # Weitere Abläufe der Branche und Weiterlesen-Links
            "weitere": ('<section id="weitere" class="flaeche">\n  <div class="r">\n    <span class="s-label">%s</span>\n'
                        '    <h2>%s</h2>\n    <p class="s-lead">%s</p>\n  </div>\n  <div class="feat-grid zwei r">\n%s\n  </div>\n</section>\n'
                        % (html.escape(b["name"]),
                           "Weitere Abläufe für %s" % html.escape(b["name"]) if andere and not p.get("weiterlesen")
                           else "Weitere Abläufe und passende Seiten" if andere else "Passend zum Thema",
                           'Ausgewählt für diese Branche, mit Ablauf-Grafik und Beispiel auf der <a href="/branchen/%s/#automatisierung">'
                           'Branchenseite</a>.' % b["slug"] if langtext else
                           'Alle zehn geplanten Abläufe für %s und drei Ablaufketten stehen auf der <a href="/branchen/%s/#automatisierung">'
                           'Branchenseite</a>.' % (html.escape(b["name"]), b["slug"]) if b.get("automatisierungen") else
                           'Alle Abläufe für %s stehen auf der <a href="/branchen/%s/#bausteine">Branchenseite</a>.'
                           % (html.escape(b["name"]), b["slug"]),
                           "\n".join([link_kachel("/produkte/%s/" % x["slug"], STUFEN[x["status"]]["badge"], x["name"],
                                              x["kurzbeschreibung"], "Mehr erfahren") for x in andere] +
                                     [link_kachel(l["url"], None, l["titel"], l["grund"], "Weiterlesen")
                                      for l in p.get("weiterlesen", [])]))),
            "faq_abschnitt": ('\n<section id="fragen">\n  <div class="r">\n    <span class="s-label">Fragen</span>\n'
                              '    <h2>Häufige Fragen</h2>\n  </div>\n  <div class="qa-list r">\n%s\n  </div>\n</section>\n'
                              % qa_liste(p["faq"]) if p.get("faq") else ""),
            "quellen": "\n".join('      <li><a href="%s" target="_blank" rel="noopener">%s</a></li>'
                                 % (html.escape(q["url"]), html.escape(q["titel"])) for q in p["quellen"]),
            "ld": ld(*seitenld, dienst(p, DOMAIN + pfad, b["name"]), software(p, DOMAIN + pfad), *([faq_ld(p["faq"])] if p.get("faq") else [])),
            "formular_ziel": formular_ziel,
            "einwilligung": einwilligung,
            "formular_skript": formular_skript,
        })
        seite = fuelle(vorlage_baustein, werte)
        n = worte(zwischen(seite, '<main id="main"', '<section id="quellen"'))
        hinweis = "" if BAUSTEIN_WORTE[0] <= n <= BAUSTEIN_WORTE[1] else "  ACHTUNG: ausserhalb %d bis %d" % BAUSTEIN_WORTE
        print("Wörter %s: %d%s" % (pfad, n, hinweis))
        schreibe(pfad.strip("/") + "/index.html", seite)

    def bausteine_gruppen(mit_ratgeber=False):
        # Abläufe nach Branche: zuerst die Branchen mit Abschnitt "Was sich automatisieren lässt", dann die übrigen.
        # Auf /branchen/ zusätzlich die Ratgeber, die auf Abläufe der Branche verweisen (direkte Links für alle Unterseiten)
        gruppen = []
        for a, anker, liste in ([(a, "#automatisierung", a["automatisierung"]["bausteine"])
                                 for a in artikel_branchen if a.get("automatisierung")] +
                                [(b, "#automatisierung" if b.get("automatisierungen") else "#bausteine", b["bausteine"])
                                 for b in branchen if b.get("bausteine")]):
            zeilen = ['        <li><a href="/produkte/%s/">%s %s</a><span class="status-chip">%s</span></li>'
                      % (s, html.escape(nach_slug[s]["name"]), PFEIL, html.escape(STUFEN[nach_slug[s]["status"]]["badge"]))
                      for s in liste]
            if mit_ratgeber:
                zeilen += ['        <li><a href="/ratgeber/%s/">%s %s</a><span class="status-chip">Ratgeber</span></li>'
                           % (r["slug"], html.escape(r["name"]), PFEIL)
                           for r in ratgeber if set(r.get("produkte", [])) & set(liste) and r["slug"] not in VEREINS_RATGEBER]
            gruppen.append('    <div class="auto-gruppe r">\n      <h3><a href="/branchen/%s/%s">%s</a></h3>\n      <ul>\n%s\n      </ul>\n    </div>'
                           % (a["slug"], anker, html.escape(a["name"]), "\n".join(zeilen)))
        return "\n".join(gruppen)

    vereins_links = [(u, info[u]["name"] if u.startswith("/ratgeber/") else "Branchenseite " + info[u]["name"]) for u in sorted((VEREINS_SEITEN | {"/branchen/vereine/"}) - {"/produkte/%s/" % s for s in VEREINS_PRODUKTE},
                                                          key=lambda u: (not u.startswith("/ratgeber/"), info[u]["name"]))]
    # /unternehmen/ (B3, Vorgabe Lionel 30.12.2026): Kopf, «Im Konto», sechs Bausteine, So läuft es ab, Software, Gespräch.
    # Titel und Beschreibung: Endtext 01 (mail 30.12.2026, korrigiert)
    u_titel = "Büro-Paket: Mahnungen, Offerten, Service | Meyssens"
    u_beschr = ("Meyssens bereitet Erinnerungen, Nachfragen, Antworten und Rechnungen als Entwurf vor. Sie geben frei. "
                "Büro-Paket CHF 690 im Monat. Jetzt ansehen.")
    if len(u_titel) > 60 or len(u_beschr) > 155:
        raise SystemExit("/unternehmen/: Titel oder Beschreibung zu lang")
    kopf, seitenld = seitenkopf((START, UNTERNEHMEN), u_titel, datum=MASS_STAND)
    werte = dict(gemeinsam, **kopf, **{
        "titel": html.escape(u_titel), "beschreibung": html.escape(u_beschr),
        "url": DOMAIN + "/unternehmen/", "seo_kopf": seo_kopf(DOMAIN + "/unternehmen/"), "weiterleitung": U_WEITERLEITUNG,
        "ld": ld(*seitenld, u_bausteine_ld(DOMAIN + "/unternehmen/")), "a1_css": A1_CSS,
        "konto": u_konto(), "bausteine": u_bausteine(), "ablauf": u_ablauf(), "software": U_SOFTWARE, "mass": u_mass(),
        "gespraech": U_GESPRAECH,
    })
    schreibe("unternehmen/index.html", fuelle(lies("vorlage_unternehmen.html"), werte))

    # Abläufe nach Mass (B3, 30.12.2026): bisheriger Abschnitt von /unternehmen/ mit Karten, Abläufen im Detail, Branchen, Ratgebern,
    # Apps, Vereinen, Vorlagen und Anfrageformular; Aussagen unverändert. Rapport-Karte ausgeblendet (E-273), «Rückblick» (A30).
    m_url = DOMAIN + MASS_PFAD
    m_titel = "Abläufe nach Mass für Betriebe | Meyssens"
    m_beschr = ("Andere Abläufe richten wir nach Absprache ein; sie gehören nicht zum Monatsabo. Sieben Beispiele, Abläufe je Branche "
                "und Apps. Jetzt ansehen.")
    if len(m_titel) > 60 or len(m_beschr) > 155:
        raise SystemExit("%s: Titel oder Beschreibung zu lang" % MASS_PFAD)
    m_ablaeufe = a1_ablaeufe_unternehmen(ablaeufe)
    kopf, seitenld = seitenkopf((START, UNTERNEHMEN, STUFE_MASS), m_titel, datum=MASS_STAND)
    werte = dict(gemeinsam, **kopf, **{
        "titel": html.escape(m_titel), "beschreibung": html.escape(m_beschr),
        "auto_karten": a1_auto_karten(ablaeufe),
        "branchen_karten": startseite_karten(branchen_ablaeufe, {b["slug"]: b["name"] for b in branchen + artikel_branchen}),
        "arbeitsweise": arbeitsweise(3),
        "url": m_url,
        "seo_kopf": seo_kopf(m_url),
        "bausteine": bausteine_gruppen(),
        "vereine": start_vereine(allgemein, vereins_links),
        "ablauf_kopf": ABLAUF_KOPF,
        "ablaeufe": ablaeufe_abschnitt(m_ablaeufe, schnipsel_ablaeufe).replace(
            "<h2>Die acht Abläufe im Detail</h2>", "<h2>Die %s Abläufe im Detail</h2>" % U_ZAHLWORT[len(m_ablaeufe["unternehmen"])]),
        "auftrag_streifen": ae_streifen(),
        "anfrage": anfrage_formular("Unternehmen", "Unternehmen / Organisation", False,
                                    "Bitte geben Sie Ihr Unternehmen oder Ihre Organisation an."),
        "ld": ld(*seitenld, ablaeufe_ld(m_ablaeufe, m_url)),
        "a1_css": A1_CSS,
        "branchen": "\n".join('    <a href="/branchen/%s/">%s %s</a>' % (b["slug"], html.escape(b["name"]), PFEIL)
                               for b in sorted(branchen + artikel_branchen, key=lambda b: b["name"])
                               if "/branchen/%s/" % b["slug"] not in VEREINS_SEITEN),
        "ratgeber": "\n".join('    <a href="/ratgeber/%s/">%s %s</a>' % (a["slug"], html.escape(a["name"]), PFEIL)
                               for a in ratgeber if a["slug"] not in VEREINS_RATGEBER),
    })
    schreibe(MASS_PFAD.strip("/") + "/index.html", fuelle(lies("vorlage_ablaeufe_nach_mass.html"), werte))

    # Kaufseiten «Automatisierung» (Leitseite und Unterseiten) und Preisseite
    loesungen = json.loads(lies("loesungen.json"))
    vorlage_loesung = lies("vorlage_loesung.html")
    pfade_l = {x["pfad"] for x in loesungen}
    for x in loesungen:
        for s_ in x.get("bausteine", []):
            if "/produkte/%s/" % s_ not in info:
                raise SystemExit("loesungen.json %s: unbekannter Ablauf %s" % (x["pfad"], s_))
        for s_ in x["ratgeber"]:
            if "/ratgeber/%s/" % s_ not in info:
                raise SystemExit("loesungen.json %s: unbekannter Ratgeber %s" % (x["pfad"], s_))
        for s_ in x["branchen"]:
            if "/branchen/%s/" % s_ not in info:
                raise SystemExit("loesungen.json %s: unbekannte Branche %s" % (x["pfad"], s_))
        if len(x["titel"]) > 60 or len(x["beschreibung"]) > 155 or "ß" in json.dumps(x, ensure_ascii=False):
            raise SystemExit("loesungen.json %s: Titel/Beschreibung zu lang oder ß" % x["pfad"])
        stufen = (START, UNTERNEHMEN, STUFE_AUTO) if x["pfad"] == STUFE_AUTO[1] else (START, UNTERNEHMEN, STUFE_AUTO, (x["name"], x["pfad"]))
        kopf, seitenld = seitenkopf(stufen, x["titel"])
        url = DOMAIN + x["pfad"]
        leit = x["pfad"] == STUFE_AUTO[1]
        werte = dict(gemeinsam, **kopf, **{
            "titel": html.escape(x["titel"]), "beschreibung": html.escape(x["beschreibung"]), "url": url, "seo_kopf": seo_kopf(url),
            "chip": html.escape(x["chip"]), "h1": h1_html(x["h1"]), "lead": html.escape(x["lead"]), "thema": html.escape(x["thema"]),
            "haupt_knopf": x.get("haupt_knopf", "Gespräch vereinbaren"), "zweit_url": "#pakete" if leit else "#beispiel", "zweit_text": "Pakete ansehen" if leit else "Beispiel ansehen",
            "inhalt": (pakete_karten().replace("</section>\n", ae_streifen() + "</section>\n", 1) if leit else "") + loesung_inhalt(x, schnipsel_ablaeufe, info), "ablauf_kopf": PAKET_KOPF if leit else ABLAUF_KOPF,
            "kontakt_titel": "Unverbindliches Gespräch per Mail anfragen" if leit else x.get("kontakt_titel", "%s: Gespräch vereinbaren" % x["name"]),
            "anfrage": anfrage_formular("Unternehmen", "Unternehmen / Organisation", False, "Bitte geben Sie Ihr Unternehmen oder Ihre Organisation an."),
            "ld": ld(*seitenld, *([] if x.get("info_hinweis") else [loesung_dienst(x, url)]), faq_ld(x["faq"])),
        })
        seite_l = fuelle(vorlage_loesung, werte)
        if leit:
            seite_l = au_pferd(seite_l, kopf["krumen"], x, info)
        schreibe(x["pfad"].strip("/") + "/index.html", seite_l)
    # /preise/ (Vorgabe Lionel 30.12.2026, Agent B2): Titel und Beschreibung aus Endtext 02; Inhalt von <main> ganz aus preise_inhalt()
    a1_endtext_pruefen()
    kopf, seitenld = seitenkopf((START, ("Preise", "/preise/")), "Preise: Büro-Paket CHF 690, Basis CHF 279 | Meyssens")
    faq_p = preise_faq()
    sichtbar = [b for b in KT.bausteine() if not KT.bald(b["id"])]  # JSON-LD nur mit dem, was auf der Seite steht (ohne Gemeinden, ohne «bald»)
    werte = dict(gemeinsam, **kopf, **{
        "titel": "Preise: Büro-Paket CHF 690, Basis CHF 279 | Meyssens", "kurzantwort": "",
        "beschreibung": html.escape("Feste Monatspreise ohne MWST, monatlich kündbar. Büro-Paket CHF 690, Basis CHF 279. Einrichtung auf Wunsch. "
                                    "Jetzt Gespräch anfragen."),
        "url": DOMAIN + "/preise/", "seo_kopf": seo_kopf(DOMAIN + "/preise/"), "chip": "Preise",
        "h1": html.escape("Feste Preise, monatlich kündbar"), "lead": "", "thema": "", "haupt_knopf": "", "zweit_url": "", "zweit_text": "",
        "inhalt": "", "ablauf_kopf": "", "kontakt_titel": "", "anfrage": "",
        "ld": ld(*seitenld, {"@type": "OfferCatalog", "@id": DOMAIN + "/preise/#katalog", "name": "Pakete im Monatsabo",
                             "url": DOMAIN + "/preise/", "itemListElement": [
                                 dict(angebot_ld({"katalog": b["id"], "name": b["name"], "pfad": KATALOG_SEITE.get(b["id"], "/preise/")}),
                                      itemOffered={"@type": "Service", "name": b["name"], "provider": {"@id": DOMAIN + "/#org"}})
                                 for b in sichtbar]},
                 faq_ld(faq_p)),
    })
    seite_p = fuelle(vorlage_loesung, werte)
    a_ = seite_p.index('<main id="main" class="lz-seite">') + len('<main id="main" class="lz-seite">\n')
    seite_p = seite_p[:a_] + preise_inhalt(kopf["krumen"], faq_p) + seite_p[seite_p.index("</main>"):]
    for alt_, neu_ in (('<link rel="stylesheet" href="/assets/loesungen.css', PREISE_CSS + '<link rel="stylesheet" href="/assets/loesungen.css'),
                       ('<body class="stil">', '<body class="stil pr-seite">')):
        if seite_p.count(alt_) != 1:
            raise SystemExit("/preise/ B2: Stelle nicht eindeutig: %s" % alt_[:40])
        seite_p = seite_p.replace(alt_, neu_, 1)
    schreibe("preise/index.html", seite_p)
    paket_seiten(gemeinsam, vorlage_loesung)
    entwurf_auftragserfassung(gemeinsam, vorlage_loesung)
    # Rückverweise: Branchen- und Ratgeberseiten, die eine Kaufseite empfiehlt, verlinken diese zurück (vor «Das könnte Sie auch interessieren»)
    rueck = {}
    for x in loesungen:
        for s_ in x["branchen"]:
            rueck.setdefault("branchen/%s/index.html" % s_, []).append(x)
        for s_ in x["ratgeber"]:
            rueck.setdefault("ratgeber/%s/index.html" % s_, []).append(x)
    for datei, liste in sorted(rueck.items()):
        text = lies(datei)
        if 'id="automatisierung-links"' in text or '<section id="verwandt">' not in text:
            continue
        block = ('<section id="automatisierung-links" class="u-auto-links">\n  <p class="u-hinweis r">Automatisierung: %s</p>\n</section>\n\n'
                 % " · ".join('<a href="%s">%s</a>' % (x["pfad"], html.escape(x["name"] if x["pfad"] != STUFE_AUTO[1] else "Automatisierung für KMU"))
                              for x in liste))
        schreibe(datei, text.replace('<section id="verwandt">', block + '<section id="verwandt">', 1))

    # Übersichtsseiten (Brotkrumen-Stufen) und Über uns, alle aus vorlage_seite.html
    vorlage_seite = lies("vorlage_seite.html")
    def raster(eintraege):
        return '  <div class="feat-grid r">\n%s\n  </div>' % "\n".join(
            link_kachel(u, art, name, text, "Mehr zu " + html.escape(name)) for u, art, name, text in eintraege)
    def abschnitt_html(anker, label, titel, inhalt, klasse=""):
        return ('<section id="%s"%s>\n  <div class="r">\n    <span class="s-label">%s</span>\n    <h2>%s</h2>\n  </div>\n%s\n</section>\n'
                % (anker, ' class="%s"' % klasse if klasse else "", label, titel, inhalt))
    def eintrag(u):
        return (u, info[u]["art"], info[u]["name"], info[u]["text"])
    pilot = sum(p["status"] == "Demo verfügbar" for p in allgemein)
    pilot_b = sum(p["status"] == "Demo verfügbar" for p in produkte if ist_baustein(p))
    uebersichten = [
        ((START, STUFE_BRANCHEN), "Branchen: digitale Werkzeuge für Schweizer KMU | Meyssens",
         "Immobilienverwaltungen, Architekturbüros, Bau, Elektro, Treuhand und mehr: Werkzeuge "
         "für Ihre Branche. Branche wählen und ansehen.",
         "Branchen", "Werkzeuge für <span class=\"hl\">Ihre Branche.</span>",
         "Wählen Sie Ihre Branche: Paket mit Preis, Abläufe und Fragen auf einen Blick. Alle Angaben beziehen sich auf die Schweiz.",
         abschnitt_html("alle", "Branchen", "Alle Branchen", branchen_liste(branchen, artikel_branchen, nach_slug)) + "\n" +
         '<section id="bausteine" class="dunkel">\n  <div class="kopf-mitte r">\n    <span class="s-label">Abläufe und Ratgeber</span>\n'
         '    <h2>Abläufe und Ratgeber nach Branche</h2>\n    <p class="s-lead">Alle Ablaufseiten und die passenden Ratgeber auf '
         'einen Blick. Was Ihren Betrieb verlässt, geben Sie frei.</p>\n  </div>\n'
         '  <div class="auto-gruppen">\n%s\n  </div>\n</section>\n' % bausteine_gruppen(mit_ratgeber=True)),
        ((START, STUFE_RATGEBER), "Ratgeber für Schweizer KMU: nDSG, Offerten | Meyssens",
         "Ratgeber mit Quellen und Prüfdatum: nDSG, Aufbewahrungsfristen, Mängelrüge 2026, Mahnung, "
         "Sicherheitsnachweis, Betreibung und mehr. Jetzt lesen.",
         "Ratgeber", "Ratgeber mit <span class=\"hl\">Quellen.</span>",
         "Kurze Leitfäden zu Fragen aus dem Alltag Schweizer KMU und Verwaltungen. Jeder Ratgeber nennt "
         "seine Quellen und das Datum der letzten Prüfung. Allgemeine Information, keine Rechtsberatung.",
         abschnitt_html("alle", "Ratgeber", "Alle Ratgeber", raster(
             [eintrag("/ratgeber/%s/" % a["slug"]) for a in ratgeber if a["slug"] not in VEREINS_RATGEBER]))),
        ((START, STUFE_PRODUKTE), "Produkte und Abläufe für Schweizer KMU | Meyssens",
         "Umfragen, Newsletter, Website-Chatbot und Abläufe für Verwaltungen, Büros und das Handwerk. Status ehrlich "
         "angegeben. Jetzt ansehen und anfragen.",
         "Produkte", "Produkte und <span class=\"hl\">Abläufe.</span>",
         "Für %d Produkte und Abläufe gibt es eine Demo, alle weiteren richten wir individuell auf Anfrage ein. Preis nach "
         "Aufwand, Richtwert auf Anfrage; Mail-Assistent und Chatbot bald als Paket mit Monatspreis. Den Stand nennen wir auf jeder Seite." % (pilot + pilot_b),
         abschnitt_html("produkte", "Produkte", "Werkzeuge für Unternehmen",
                        raster([eintrag("/produkte/%s/" % p["slug"]) for p in allgemein
                                if "/produkte/%s/" % p["slug"] not in VEREINS_SEITEN])) + "\n" +
         abschnitt_html("bausteine", "Abläufe", "Abläufe nach Branche",
                        raster([eintrag("/produkte/%s/" % p["slug"]) for p in produkte if ist_baustein(p)]), "flaeche")),
    ]
    # Über uns nach Endtext 07 (mail 30.12.2026): Inhalt in seite_info.py (ohne Hosting-Satz, ohne Paketaufzählung)
    ueber_inhalt = SI.ueber_uns_inhalt()
    uebersichten.append(((START, STUFE_UEBER), "Über uns: wer hinter Meyssens steht | Meyssens",
        "Meyssens ist ein Schweizer Unternehmen mit Sitz in Gelterkinden, gegründet von Lionel Nickelsen. "
        "Persönlich erreichbar, ohne Ticketsystem. Mehr lesen.",
        "Über uns", "Über Meyssens",
        "Sie wissen, mit wem Sie arbeiten, und erreichen uns direkt.", ueber_inhalt))
    for stufen, titel, beschreibung, chip, h1, lead, inhalt in uebersichten:
        pfad = stufen[-1][1]
        kopf, seitenld = seitenkopf(stufen, titel)
        extra = [{"@type": "AboutPage", "@id": DOMAIN + pfad + "#ueber", "url": DOMAIN + pfad, "about": {"@id": DOMAIN + "/#org"},
                  "mainEntity": {"@id": DOMAIN + "/ueber-uns/#person"}}] if pfad == "/ueber-uns/" else []
        werte = dict(gemeinsam, **kopf, **{
            "titel": html.escape(titel), "beschreibung": html.escape(beschreibung), "url": DOMAIN + pfad,
            "seo_kopf": seo_kopf(DOMAIN + pfad), "chip": chip, "h1": h1, "lead": html.escape(lead), "inhalt": inhalt,
            "kurzantwort": kurz_deutsch("branchen", len(branchen) + len(artikel_branchen)) if pfad == "/branchen/" else "",
            "ld": ld(*seitenld, *extra)})
        seite = fuelle(vorlage_seite, werte)
        if pfad == "/branchen/":
            seite = knopf_oben(seite, '  <div class="held-knoepfe">\n'
                                      '    <a href="%s" class="btn-p btn-konfig">%s %s</a>\n'
                                      '    <a href="#alle" class="btn-s">Branche wählen</a>\n'
                                      '  </div>\n' % (PK.KONFIGURATOR, PK.KONFIG_KNOPF, PFEIL))
            seite = branchen_uebersicht_pferd(seite, len(branchen) + len(artikel_branchen))
        if pfad in ("/ueber-uns/", "/ratgeber/"):  # Info-Seiten im Pferd-Stil (a4, 30.12.2026): seite_info.py, assets/seite-info.css
            seite = SI.ueber_uns(seite) if pfad == "/ueber-uns/" else SI.ratgeber(seite)
        schreibe(pfad.strip("/") + "/index.html", seite)

    # SaaS-Entwurf (07.12.2026): Hilfeseiten, Rechts-Entwürfe und Konfigurator, alle noindex, nicht in Sitemap und llms.txt
    saas_seiten.erzeuge(gemeinsam, vorlage_seite, dict(seitenkopf=seitenkopf, schreibe=schreibe, fuelle=fuelle, ld=ld, seo_kopf=seo_kopf,
                                                       h1_html=h1_html, datum_ch=datum_ch, START=START, DOMAIN=DOMAIN, PFEIL=PFEIL))
    konfigurator_seite(gemeinsam, vorlage_seite, branchen + artikel_branchen)

    # Gratis-Werkzeuge: QR-Rechnung (Inhalt mit Beispiel-SVG) und die Werkzeuge aus werkzeuge.py, dazu die Übersicht
    qr_inhalt = lies("werkzeug_qr_rechnung.html").rstrip("\n").replace(
        "<!-- qr-beispiel -->", re.sub(r"^<\?xml[^>]*>\s*", "", lies("assets/qr-beispiel.svg").strip()).replace(
            ' width="210mm" height="111mm"', ' role="img" aria-label="Beispiel einer QR-Rechnung mit erfundenen Daten: '
            'Empfangsschein links, Zahlteil mit Swiss QR Code rechts"', 1))
    qr_skripte = ['/assets/qrcode.js', '/assets/qr-rechnung.js']
    werkzeug_seite(dict(QR_WERKZEUG, slug="qr-rechnung"), qr_inhalt, qr_skripte, gemeinsam, bekannte_seiten)
    for w in WERKZEUGE:
        inhalt = lies(w["inhalt"]).rstrip("\n")
        for platzhalter, erzeuge in w.get("ersetzen", {}).items():
            if platzhalter not in inhalt:
                raise SystemExit("Werkzeug %s: Platzhalter %s fehlt" % (w["name"], platzhalter))
            inhalt = inhalt.replace(platzhalter, erzeuge())
        werkzeug_seite(w, inhalt, w["skripte"], gemeinsam, bekannte_seiten)
    werkzeug_uebersicht(gemeinsam)
    brief_zielseiten(gemeinsam, vorlage_seite, ablaeufe, bekannte_seiten)
    gespraech_seite(gemeinsam, vorlage_seite)
    # buero_seite(gemeinsam, vorlage_seite)  # /buero/ nicht mehr bauen: Katalog 2026-12-26.2 ohne Büro Start/Plus/komplett (Lionel 26.12.2026)
    # Fristen-Vorschau 2027 (E-184 Punkt 5): fristen_vorschau.py aus fristen_2027.json (Daten von mail), indexiert, in der Sitemap
    import fristen_vorschau as FV
    global FRISTEN_SEITEN
    FRISTEN_SEITEN = FV.erzeuge(ROOT, gemeinsam, dict(seitenkopf=seitenkopf, schreibe=schreibe, fuelle=fuelle, ld=ld, seo_kopf=seo_kopf,
                                                    START=START, DOMAIN=DOMAIN, vorlage_seite=vorlage_seite))

    # 404-Seite (GitHub Pages liefert /404.html mit Status 404 aus): nicht indexieren, nicht in der Sitemap
    werte = dict(gemeinsam, **{
        "titel": "Seite nicht gefunden | Meyssens",
        "beschreibung": "Diese Seite gibt es nicht. Zu den Werkzeugen für Schweizer KMU, den Branchen oder zur Startseite.",
        "url": DOMAIN + "/404.html",
        "links": "\n".join('    <a class="feat tile" href="%s">\n      <h3>%s</h3>\n      <p>%s</p>\n      <span class="way-go">Öffnen %s</span>\n    </a>'
                           % (u, html.escape(t), html.escape(x), PFEIL) for u, t, x in (
                               ("/unternehmen/", "Für Unternehmen", "Werkzeuge und Pakete für Schweizer KMU und Verwaltungen."),
                               ("/unternehmen/#branchen", "Branchen", "Immobilienverwaltungen, Architekturbüros, Treuhand, Bau und weitere."),
                               ("/unternehmen/#ratgeber", "Ratgeber", "nDSG für KMU, Offertanfragen, Aufbewahrungsfristen, Website-Chatbot."),
                               ("/", "Startseite", "Überblick über Meyssens."))),
    })
    schreibe("404.html", fuelle(lies("vorlage_404.html"), werte))

    # Gemeinden-Seite: Bühne unter dem Hero und Ansichten im Sticky-Abschnitt "Ablauf"
    neu_g = setze_auto(gemeinden, "buehne", '<div class="buehne" data-buehne>\n%s\n</div>' % geraet(
        '<span data-i18n="g.demo.titel">Mitwirken in Beispielgemeinde</span>', teil(ansichten, "gemeinden-held"),
        '<span data-i18n="g.beispiel">Beispiel</span>'))
    for i in range(1, 4):
        if "<!-- auto:ablauf-%d:start -->" % i not in neu_g:  # Pferd-Stil (Endtext 08, 30.12.2026): Abschnitt «Ablauf» entfällt
            continue
        neu_g = setze_auto(neu_g, "ablauf-%d" % i, geraet(
            '<span data-i18n="g.ablauf%d.titel">%s</span>' % (i, teil(ansichten, "gemeinden-ablauf-%d-titel" % i)),
            teil(ansichten, "gemeinden-ablauf-%d" % i), '<span data-i18n="g.beispielansicht">Beispielansicht</span>'))
    neu_g = setze_auto(neu_g, "anfrage", anfrage_formular("Gemeinden", "Gemeinde / Organisation", True))
    # JSON-LD der Gemeinden-Seite (SEO-Prüfung 06.12.2026, Befund 8): dieselbe Organisation wie auf allen Seiten,
    # Angebot in CHF pro Monat nach Einwohnerstaffel aus dem Katalog; DE und AT nur beim Angebot der Plattform
    angebote = gemeinde_angebot_ld()
    neu_g = setze_auto(neu_g, "g-preise", gemeinde_preise_html())
    neu_g = setze_auto(neu_g, "ld", ld(
        brotkrumen(START, ("Gemeinden", "/gemeinden/")),
        {"@type": "WebPage", "@id": DOMAIN + "/gemeinden/", "url": DOMAIN + "/gemeinden/", "inLanguage": "de-CH",
         "isPartOf": {"@id": DOMAIN + "/#website"}, "dateModified": SEITEN_GEAENDERT["/gemeinden/"]},
        {"@type": "SoftwareApplication", "@id": DOMAIN + "/gemeinden/#software",
         "name": "Meyssens – Plattform für digitale Bürgerbeteiligung", "applicationCategory": "BusinessApplication",
         "operatingSystem": "Web", "url": DOMAIN + "/gemeinden/", "publisher": {"@id": DOMAIN + "/#org"},
         "description": "Beteiligungsplattform für Städte und Gemeinden auf Basis von Decidim: Beteiligungsprozesse, Karten-Umfragen, "
                        "Abstimmungen, Bürgerhaushalt, Veranstaltungen.",
         "areaServed": [{"@type": "Country", "name": "Schweiz"}],  # nur Schweiz, bis Deutschland rechtlich geklärt ist (E-84)
         "availableLanguage": ["de", "fr", "it", "en"], "offers": angebote}))
    kasten_g, js_g = kurz_mehrsprachig("gemeinden", gemeinde_preise_js())
    neu_g = setze_auto(neu_g, "kurz", kasten_g)
    neu_g = kopf_gemeinden(neu_g, abschnitt(start, "kopf"))
    alt_js = lies("assets/gemeinden-sprachen.js")
    if setze_auto_js(alt_js, js_g) != alt_js:
        (ROOT / "assets" / "gemeinden-sprachen.js").write_text(setze_auto_js(alt_js, js_g), encoding="utf-8")
    if neu_g != gemeinden:
        schreibe("gemeinden/index.html", neu_g)

    # Startseite: von Hand gepflegt, build.py setzt den Block "Für Unternehmen" und ergänzt beschreibende Linktexte
    branchen_namen = {b["slug"]: b["name"] for b in branchen + artikel_branchen}
    bx_html, bx_lead, bx_js = startseite_branchen(ROOT)
    neu = start
    if "<!-- branchen-liste" not in neu:   # Lionel 30.12.2026: einfache Liste statt Karussell (Übersetzungen bleiben in der Sprachdatei)
        neu = setze_auto(neu, "unternehmen", bx_html)
        neu = setze_auto(neu, "branchen-lead", '    <p class="s-lead" data-i18n="bx.lead">%s</p>' % html.escape(bx_lead))
    if "<!-- beispiel-entfernt" not in neu and "<!-- auto:beispiel:start -->" in neu:   # Lionel 30.12.2026: «Ein Ablauf im Detail» war doppelt (zus: Startseite Pferd hat den Bereich nicht mehr)
        neu = setze_auto(neu, "beispiel", start_beispiel(ablaeufe))
    held_s, preis_s, angebot_s, kasten_s, js_s = kurz_start()
    sx_html, sx_js = startseite_ablauf(ROOT)
    if "<!-- ablauf-einfach" not in neu:   # Lionel 30.12.2026: vier Schritte ohne Kreise, Linien und Mini-Fenster
        neu = setze_auto(neu, "ablauf", sx_html)
    bp_html, bp_js = startseite_buero()
    neu = setze_auto(neu, "buero-paket", bp_html)
    js_s = {l: js_s[l] + "\n" + bx_js[l] + "\n" + sx_js[l] + ("\n" + bp_js[l] if bp_js[l] else "") for l in js_s}
    if "<!-- auto:kurz-held:start -->" in neu:   # Startseite Pferd (30.12.2026): kein Unter-/Preissatz im Hero
        neu = setze_auto(neu, "kurz-held", held_s)
    if "<!-- auto:kurz-preis:start -->" in neu:
        neu = setze_auto(neu, "kurz-preis", preis_s)
    if "<!-- angebot-entfernt" not in neu:   # Lionel 30.12.2026: Satz und Karte unter dem Hero entfernt
        neu = setze_auto(neu, "kurz-angebot", angebot_s)
    neu = setze_auto(neu, "kurz", kasten_s)
    alt_js = lies("assets/start-sprachen.js")
    if setze_auto_js(alt_js, js_s) != alt_js:
        (ROOT / "assets" / "start-sprachen.js").write_text(setze_auto_js(alt_js, js_s), encoding="utf-8")
    if beschreibend(neu) != start:
        schreibe("index.html", neu)

    # Verwaiste Ordner nur melden, nicht löschen
    bslugs_alle = bslugs | {a["slug"] for a in artikel_branchen}
    for ordner, bekannt, quelle in (("produkte", slugs, "produkte.json"), ("branchen", bslugs_alle, "branchen.json/artikel.json"),
                                    ("ratgeber", {a["slug"] for a in ratgeber}, "artikel.json")):
        if not (ROOT / ordner).is_dir():
            continue
        for d in sorted((ROOT / ordner).iterdir()):
            if d.is_dir() and d.name not in bekannt:
                print("Hinweis: %s/%s steht nicht in %s" % (ordner, d.name, quelle))

    # lastmod: Prüfdatum der Seite, sonst SEITEN_STAND (Startseite, Übersichten, Über uns, Produkte ohne Prüfdatum)
    seiten = [("/", "1.0", SEITEN_GEAENDERT["/"]), ("/gemeinden/", "0.9", SEITEN_GEAENDERT["/gemeinden/"]), ("/unternehmen/", "0.8", SEITEN_GEAENDERT["/unternehmen/"]),
              ("/branchen/", "0.7", SEITEN_GEAENDERT["/branchen/"]), ("/produkte/", "0.7", SEITEN_STAND), ("/ratgeber/", "0.7", SEITEN_STAND),
              ("/ueber-uns/", "0.5", SEITEN_STAND)]
    seiten += [("/produkte/%s/" % p["slug"], "0.6", stand(p, p.get("geprueft", SEITEN_STAND))) for p in produkte]
    seiten += [("/branchen/%s/" % b["slug"], "0.6", stand(b, b.get("automatisierungen", {}).get("geprueft", SEITEN_STAND))) for b in branchen]
    seiten += [("/%s/%s/" % (ARTEN[a["art"]]["ordner"], a["slug"]), "0.6", stand(a, a["geprueft"])) for a in artikel]
    seiten.append((QR_WERKZEUG["pfad"], "0.7", QR_WERKZEUG["geprueft"]))
    seiten.append((WERKZEUGE_UEBERSICHT["pfad"], "0.7", max([QR_WERKZEUG["geprueft"]] + [w["geprueft"] for w in WERKZEUGE])))
    seiten += [(w["pfad"], "0.7", w["geprueft"]) for w in WERKZEUGE]
    seiten += [(x["pfad"], "0.8" if x["pfad"] == STUFE_AUTO[1] else "0.7", LOESUNGEN_STAND) for x in loesungen]
    seiten.append(("/preise/", "0.6", max(LOESUNGEN_STAND, SEITEN_GEAENDERT["/preise/"])))
    seiten.append((MASS_PFAD, "0.6", MASS_STAND))  # Abläufe nach Mass (B3, 30.12.2026)
    seiten.append((GESPRAECH_PFAD, "0.6", GESPRAECH_STAND))
    seiten += [(q["pfad"], "0.7", PK.PAKETE_STAND) for q in PK.PAKETE if q["sitemap"]]
    seiten += [(pfad, "0.6", datum) for pfad, datum in FRISTEN_SEITEN]
    if PK.AE_SCHALTER["index"]:
        seiten += [(PK.AUFTRAGSERFASSUNG["pfad"], "0.7", PK.AE_STAND)] + [(x["pfad"], "0.6", stand(x, x["geprueft"])) for x in PK.AE_ARTIKEL]
    # lastmod nie älter als das dateModified im JSON-LD derselben Seite (SEO-Prüfung 06.12.2026, Befund 6);
    # reine Neubauten (Asset-Versionen) ändern weder das eine noch das andere
    def mit_ld_datum(pfad, datum):
        datei = ROOT / pfad.lstrip("/") / "index.html"
        ld_daten = re.findall(r'"dateModified": "(\d{4}-\d{2}-\d{2})"', datei.read_text(encoding="utf-8")) if datei.is_file() else []
        return max([datum] + ld_daten)
    seiten = [(pfad, prio, mit_ld_datum(pfad, datum)) for pfad, prio, datum in seiten]
    zeilen = ["  <url><loc>%s%s</loc><lastmod>%s</lastmod><changefreq>monthly</changefreq><priority>%s</priority></url>"
              % (DOMAIN, pfad, stand, prio) for pfad, prio, stand in seiten]
    schreibe("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n'
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(zeilen) + "\n</urlset>\n")
    llms_txt(branchen, artikel, loesungen)


# Zwischenspeicher: CSS- und JS-Dateien aus /assets/ mit Inhaltsprüfsumme verlinken (?v=…),
# damit Browser nach einer Änderung nie alte Stile zu neuem HTML laden. Läuft zuletzt über alle Seiten.
ASSET_REF = re.compile(r"/assets/([A-Za-z0-9_./-]+\.(?:css|js))(?:\?v=[0-9a-f]+)?")


def versioniere_assets():
    pruefsummen = {}

    def ersetze(m):
        name = m.group(1)
        datei = ROOT / "assets" / name
        if not datei.is_file():
            return m.group(0)
        if name not in pruefsummen:
            pruefsummen[name] = hashlib.sha256(datei.read_bytes()).hexdigest()[:10]
        return "/assets/%s?v=%s" % (name, pruefsummen[name])

    for datei in sorted(ROOT.rglob("*.html")):
        rel = datei.relative_to(ROOT).as_posix()
        if rel.startswith((".git/", "node_modules/", "vorschau-")):  # interne Vorschau: eigener Stand, nicht anfassen
            continue
        alt = datei.read_text(encoding="utf-8")
        neu = ASSET_REF.sub(ersetze, alt)
        if neu != alt:
            datei.write_text(neu, encoding="utf-8")
            print("versioniert:", rel)


# Formularfeld «Wie haben Sie von uns erfahren?» (freiwillig) in allen Anfrageformularen der Unternehmen-Seiten.
# Läuft nach dem Bau über die fertigen Seiten: entfernt alte Felder (Marker) und setzt sie vor die Einwilligung.
# Nicht auf /gemeinden/ (viersprachig) und nicht in Quelldateien (Vorlagen, Artikel). Vorbelegung aus utm_source
# und das versteckte Feld «kampagne» setzt assets/demos.js (nur aus der aktuellen Adresse, ohne Speicherung).
QUELLEN = ["Google-Suche", "Werkzeug oder Vorlage", "Brief", "LinkedIn", "Empfehlung (z. B. Treuhandbüro)",
           "Anlass oder Verband", "Google-Anzeige", "Andere"]
QUELLE_MARKER = re.compile(r"<!-- quelle -->.*?<!-- /quelle -->\s*", re.S)
FORM_RE = re.compile(r'<form\b[^>]*action="https://app\.meyssens\.ch/api/v1/kontakt"[^>]*>.*?</form>', re.S)
EINW_RE = re.compile(r'<div class="fgrp(?: anfrage-einw)?">(?=<label style="display:flex|<input type="checkbox" id="anf-einwilligung")')


def quelle_feld(n, i18n=False):
    # i18n: Seiten mit Sprachwahl (Branchenseiten im neuen Aufbau); gesendet wird immer der deutsche Wert
    def k(key, attr="data-i18n"):
        return ' %s="%s"' % (attr, html.escape(key)) if i18n else ""
    optionen = "".join('<option%s%s>%s</option>' % (' value="%s"' % html.escape(q) if i18n else "", k("q." + q), html.escape(q))
                       for q in QUELLEN)
    return ('<!-- quelle --><div class="fgrp quelle-feld" data-quelle>'
            '<label class="flabel" for="quelle-%d"%s>Wie haben Sie von uns erfahren? (optional)</label>'
            '<select class="fselect" id="quelle-%d" name="quelle"><option value=""%s>Bitte wählen</option>%s</select>'
            '<label class="flabel quelle-detail-label" for="quelle-%d-detail"%s>Von wem oder wo? (optional)</label>'
            '<input class="finput quelle-detail" id="quelle-%d-detail" name="quelle_detail" type="text" autocomplete="off" '
            'placeholder="z. B. Name des Treuhandbüros oder des Anlasses"%s>'
            '<input type="hidden" name="kampagne" value=""></div><!-- /quelle -->\n'
            % (n, k("q.frage"), n, k("q.waehlen"), optionen, n, k("q.detail"), n, k("q.platz", "data-i18n-placeholder")))


def quelle_felder():
    for datei in sorted(ROOT.rglob("*.html")):
        rel = datei.relative_to(ROOT).as_posix()
        if (rel.startswith((".git/", "node_modules/", "artikel/", "vorlage_", "gemeinden/", "vorschau-")) or "/" not in rel
                and rel != "404.html" and not rel.startswith("index")):
            continue
        alt = datei.read_text(encoding="utf-8")
        text = QUELLE_MARKER.sub("", alt)
        zaehler = [0]

        def formular(m):
            f = m.group(0)
            treffer = EINW_RE.search(f)
            if not treffer:
                return f
            zaehler[0] += 1
            return f[:treffer.start()] + quelle_feld(zaehler[0], "data-branche-neu=" in text) + f[treffer.start():]

        neu = FORM_RE.sub(formular, text)
        if neu != alt:
            datei.write_text(neu, encoding="utf-8")


# Inhaltsprüfung Auftragserfassung (Auftrag Lionel, 28.11.2026): bricht den Build ab, wenn eine Regel verletzt ist.
# Geprüft werden die vier Seiten unter /auftragserfassung/ (sichtbarer Text und JSON-LD) und der Hinweisstreifen.
AE_VERBOTEN = [
    # Konkurrenz (aus den internen Berichten), nie auf Kundenseiten
    "Hoshii", "DeepO", "DeepBox", "DeepCloud", "Rossum", "Parashift", "Workist", "Esker", "Conexiom", "Hypatos", "Comena", "Algonaut",
    "Parseur", "Nanonets", "Mindee", "Textract", "Klippa", "ABBYY", "UiPath", "Docparser", "Sales Order Agent", "Pfeffersack", "Accounto",
    # Versprechen, die heute nicht stimmen
    "Schweizer", "EU-Hosting", "Hosting in der EU", "Server in der Schweiz", "Daten bleiben in der Schweiz",
    "getestet mit Abacus", "mit Abacus getestet", "Abacus-zertifiziert", "zertifiziert", "Referenzkunde", "zufriedene Kunden",
    "Lohnmutation",
    # alter Weg (bis 01.12.2026), nach Umstellung auf REST nicht mehr anbieten
    "Importdatei für Abacus", "Importdatei für Ihr ERP", "AbaConnect-XML", "Programm 625", "Lizenzoption",
]
AE_PFLICHT = ["Preis auf Anfrage", "Monatlich kündbar", "50 bis 100",  # Preise und Beispielrechnung entfernt (Lionel 30.12.2026)
              "noch kein fertiges Produkt", "erfundenen Daten",
              # Abacus-Anbindung (02.12.2026): Lizenz beim Kunden, Messung ohne Lizenz, kein AbaConnect/SOAP mehr als Weg
              "Abacus API", "Vertriebspartner", "die Lizenzkosten nennt Abacus, nicht wir", "laufende Kosten", "ohne Abacus-Lizenz", "Excel oder CSV"]


def ae_text(roh):
    roh = re.sub(r"(?is)<style.*?</style>|<script(?![^>]*application/ld\+json).*?</script>", " ", roh)
    return html.unescape(re.sub(r"<[^>]+>", " ", roh))


def ae_inhaltspruefung():
    pfade = [PK.AUFTRAGSERFASSUNG["pfad"]] + [x["pfad"] for x in PK.AE_ARTIKEL]
    fehler = []
    # Seiten mit Hinweisstreifen: Lizenzhinweis vollständig (05.12.2026)
    for pfad in ("/preise/", "/unternehmen/", "/automatisierung/"):
        text = ae_text((ROOT / pfad.strip("/") / "index.html").read_text(encoding="utf-8"))
        if "Abacus API" in text and not ("laufende" in text and "Lizenzkosten nennt Abacus" in text):
            fehler.append("%s: Lizenzhinweis ohne laufende Kosten" % pfad)
    texte = {}
    for pfad in pfade:
        roh = (ROOT / pfad.strip("/") / "index.html").read_text(encoding="utf-8")
        text = ae_text(roh)
        texte[pfad] = text
        for w in AE_VERBOTEN:
            if w.lower() in text.lower():
                fehler.append("%s: verbotenes Wort «%s»" % (pfad, w))
        if re.search(r"\d\s*(%|Prozent)", text):
            fehler.append("%s: Prozentzahl" % pfad)
        # Lizenzhinweis (05.12.2026): wo «Abacus API» steht, auch «laufende Kosten» und dass Abacus die Kosten nennt
        if "Abacus API" in text and not ("laufende" in text and "Lizenzkosten nennt Abacus" in text):
            fehler.append("%s: Lizenzhinweis ohne laufende Kosten" % pfad)
        for src in re.findall(r'<img[^>]+src="([^"]+)"', roh):
            if src not in ("/logo-nav.png",):
                fehler.append("%s: Bild/Logo %s" % (pfad, src))
        if PK.AE_SCHALTER["index"]:
            if 'name="robots"' in roh:
                fehler.append("%s: noch robots-Meta (noindex)" % pfad)
            if '<link rel="canonical" href="%s%s">' % (DOMAIN, pfad) not in roh:
                fehler.append("%s: canonical fehlt" % pfad)
            if "<loc>%s%s</loc>" % (DOMAIN, pfad) not in (ROOT / "sitemap.xml").read_text(encoding="utf-8"):
                fehler.append("%s: fehlt in der Sitemap" % pfad)
            if "Entwurf · Auftragserfassung" in text:
                fehler.append("%s: Entwurf-Chip" % pfad)
    haupt = texte[PK.AUFTRAGSERFASSUNG["pfad"]]
    for w in AE_PFLICHT:
        if w.lower() not in haupt.lower():
            fehler.append("%s: Pflichtangabe fehlt «%s»" % (PK.AUFTRAGSERFASSUNG["pfad"], w))
    if '"FAQPage"' not in (ROOT / "auftragserfassung" / "index.html").read_text(encoding="utf-8"):
        fehler.append("/auftragserfassung/: FAQPage fehlt")
    if PK.AUFTRAGSERFASSUNG["einrichtung"] != "CHF 7'500" or PK.AUFTRAGSERFASSUNG["stufen"] != [(20, 490), (40, 890), (60, 1290)]:
        fehler.append("pakete.py: Preise geändert (Einrichtung ab CHF 7'500; 490/890/1'290)")
    streifen = ae_text(ae_streifen())
    for w in AE_VERBOTEN:
        if w.lower() in streifen.lower():
            fehler.append("Hinweisstreifen: verbotenes Wort «%s»" % w)
    if fehler:
        raise SystemExit("Inhaltsprüfung Auftragserfassung:\n  " + "\n  ".join(fehler))
    print("Inhaltsprüfung Auftragserfassung: %d Seiten in Ordnung" % len(pfade))


# Besucherstatistik (Umami, selbst gehostet unter stats.meyssens.ch, ohne Cookies; Auftrag Lionel 05.12.2026).
# Läuft nach dem Bau über alle veröffentlichten Seiten und setzt den Block zwischen den Markern neu vor </head>.
# assets/statistik.js kommt zuerst (eigene Besuche ausschliessen über ?statistik=aus, Ereignisse), danach das Umami-Skript
# (defer, nur auf meyssens.ch, respektiert «Do Not Track»). Nicht auf Seiten mit eigener CSP (Gratis-Werkzeuge: dort gilt
# «keine Statistik, keine Verbindungen nach aussen»), nicht in Quelldateien, die _config.yml von der Veröffentlichung ausnimmt.
STATISTIK_URL = "https://stats.meyssens.ch/script.js"
STATISTIK_ID = "e69aec4e-b2ad-44fa-8d90-60411696ad18"
STATISTIK_MARKER = re.compile(r"<!-- statistik -->.*?<!-- /statistik -->\n?", re.S)
STATISTIK_BLOCK = ('<!-- statistik --><script src="/assets/statistik.js" defer></script>'
                   '<script defer src="%s" data-website-id="%s" data-domains="meyssens.ch" data-do-not-track="true"></script>'
                   '<!-- /statistik -->\n' % (STATISTIK_URL, STATISTIK_ID))


def statistik_ausnahmen():
    aus = set()
    for z in (ROOT / "_config.yml").read_text(encoding="utf-8").splitlines():
        m = re.match(r"\s+-\s+(\S+)\s*$", z)
        if m:
            aus.add(m.group(1).strip("/"))
    return aus


# Messkonzept (Auftrag Lionel 09.12.2026, MESSKONZEPT.md): feste Knöpfe bekommen data-umami-event-Attribute, die das
# Umami-Skript beim Klick selbst meldet. Nur Branche, Ort des Knopfs und Sprache als Eigenschaft, keine IDs.
STATISTIK_ATTR = re.compile(r'\s+data-umami-event(?:-[a-z]+)?="[^"]*"')
BRANCHE_KNOPF = re.compile(r'<a href="(/konfigurator/\?branche=[a-z0-9-]+|/preise/|#anfrage)"([^>]*)>')


def statistik_attribute(text, rel):
    text = STATISTIK_ATTR.sub("", text)
    text = re.sub(r'(<button class="lang-btn[^"]*" data-lang="(de|fr|it|en)")',
                  r'\1 data-umami-event="sprache-wechseln" data-umami-event-sprache="\2"', text)
    # «Bald verfügbar: vormerken» (Branchenseiten, /buero/): Ereignis «vormerken» mit Paket (Katalog-ID bzw. Modul), Auftrag Lionel 15.12.2026
    text = re.sub(r'<a ([^>]*?)data-vormerken="([a-z0-9_-]+)"([^>]*)>',
                  lambda v: '<a %sdata-vormerken="%s"%s data-umami-event="vormerken" data-umami-event-paket="%s" data-umami-event-bereich="%s">'
                  % (v.group(1), v.group(2), v.group(3), v.group(2), re.sub(r"[^a-z0-9-]", "", (rel.split("/")[1] if re.match(r"(fr|it|en)/", rel) else rel.split("/")[0]).replace("index.html", "start"))[:40] or "start"), text)
    m = re.match(r"(?:(?:fr|it|en)/)?branchen/([a-z0-9-]+)/index\.html$", rel)
    i = text.find("<main")
    if not m or i < 0:
        return text
    slug = m.group(1)

    def knopf(k):
        href, rest = k.group(1), k.group(2)
        if "data-vormerken=" in rest:
            return k.group(0)  # schon als «vormerken» erfasst
        name = "branche-einrichten" if href.startswith("/konfigurator/") else "branche-preise" if href == "/preise/" else "branche-anfrage"
        ort = "oben" if "bn-haupt" in rest else "leiste" if "bn-leiste-knopf" in rest else "seite"
        return ('<a href="%s"%s data-umami-event="%s" data-umami-event-branche="%s" data-umami-event-ort="%s">'
                % (href, rest, name, slug, ort))
    return text[:i] + BRANCHE_KNOPF.sub(knopf, text[i:])


def statistik_einbinden():
    aus = statistik_ausnahmen()
    n = 0
    for datei in sorted(ROOT.rglob("*.html")):
        rel = datei.relative_to(ROOT).as_posix()
        if rel.startswith((".git/", "node_modules/", "vorschau-")) or rel.split("/")[0] in aus or rel in aus:
            continue
        alt = datei.read_text(encoding="utf-8")
        if GE.ist_weiterleitung(alt):
            continue  # Weiterleitungen der entfernten Seiten (gesundheit_entfernt.py): ohne sonstigen Inhalt
        text = STATISTIK_MARKER.sub("", alt)
        if "Content-Security-Policy" not in text and "</head>" in text:
            text = text.replace("</head>", STATISTIK_BLOCK + "</head>", 1)
            text = statistik_attribute(text, rel)
            n += 1
        if text != alt:
            datei.write_text(text, encoding="utf-8")
    print("Statistik eingebunden: %d Seiten" % n)


# Geschäftsregel ab 05.12.2026, verschärft 07.12.2026 (Auftrag Lionel): nichts mit Pilot, gratis oder kostenlos, auch nicht
# auf Französisch, Italienisch oder Englisch. Der Wächter beanstandet diese Wörter im sichtbaren Text, in Titel und JSON-LD
# aller Seiten, ohne Ausnahmen (Datenschutzerklärung und Werkzeuge eingeschlossen). Rechtliche Sachaussagen in Ratgebern
# heissen «unentgeltlich» oder «ohne Kosten». Ausgenommen ist nur die interne Vorschau (vorschau-…, eigener Ablauf).
ANGEBOT_WORT = re.compile(r"\b(gratis|kostenlos\w*|pilot\w*|gratuit\w*|free of charge|for free)\b", re.I)
ANGEBOT_AUSGENOMMEN = ("/vorschau-",)


def angebot_woerter_pruefung():
    fehler = []
    nicht_veroeffentlicht = set(re.findall(r"^\s*-\s*(\S+)", (ROOT / "_config.yml").read_text(encoding="utf-8"), re.M))
    for datei in sorted(ROOT.rglob("*.html")):
        rel = "/" + str(datei.relative_to(ROOT)).replace("index.html", "")
        if rel.startswith(("/.git", "/assets/", "/__")) or rel.startswith(ANGEBOT_AUSGENOMMEN) or rel.split("/")[1] in nicht_veroeffentlicht:
            continue
        roh = datei.read_text(encoding="utf-8")
        if "<html" not in roh[:400].lower() and "<!doctype" not in roh[:200].lower():
            continue  # Schnipsel und Vorlagen, keine Seite
        text = re.sub(r"\s+", " ", ae_text(re.sub(r"(?s)<!--.*?-->", " ", roh)))
        for m in ANGEBOT_WORT.finditer(text):
            fehler.append("%s: «%s»" % (rel, text[max(0, m.start() - 60):m.end() + 60].strip()))
    if fehler:
        raise SystemExit("Angebotswörter (kostenlos/gratis/Pilot), %d Stellen:\n  " % len(fehler) + "\n  ".join(fehler))
    print("Angebotswörter: keine Beanstandung")


if __name__ == "__main__":
    main()
    quelle_felder()
    statistik_einbinden()
    versioniere_assets()
    sprach_seiten()
    ae_inhaltspruefung()
    angebot_woerter_pruefung()
