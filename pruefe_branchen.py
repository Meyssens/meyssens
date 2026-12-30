#!/usr/bin/env python3
"""Prüft alle Branchenseiten nach dem Build (Verkaufsweg, Auftrag Lionel 07.12.2026). Leicht, ohne Browser, ohne Netz.

Aufruf im Projektordner nach «python3 build.py»:  python3 pruefe_branchen.py
Schreibt nichts. Je aktive Branche (branchen_neu/<slug>.json):
  - Pflichtfelder und Texte der Datei (pruefe_branche_neu.pruefe)
  - Paket: Katalog-ID existiert in assets/katalog.json und hat eine Paketseite
  - Preis auf der Seite (erster Bildschirm, Paket, Rechner) = kleinster Monatspreis im Katalog; JSON-LD lässt sich lesen,
    Service mit AggregateOffer zum Katalogpreis
  - MWST-Hinweis aus dem Katalog bei den Preisen (DE) und übersetzt auf FR/IT/EN
  - Rechner: Werte vorhanden und plausibel, Eingaben vorbelegt, Ergebnis ohne JavaScript richtig gerechnet, Labels, aria-live
  - Knopf: /konfigurator/?branche=<slug> (bestellbar) bzw. «Bald verfügbar: vormerken» (Status «bald»), Vorwahl auf /konfigurator/
  - interne Links lösen auf (DE und Sprachseiten), alle 4 Sprachseiten mit hreflang, Sitemap und llms.txt
Am Ende: Liste der Seiten für die Kontrastprüfung (kontrast_buttons.py, mit Browser, separat laufen lassen).
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import branche_neu as BN  # noqa: E402
import katalog as KT  # noqa: E402
import pakete as PK  # noqa: E402
import pruefe_branche_neu as PBN  # noqa: E402

DOMAIN = "https://meyssens.ch"
SPR = ("de", "fr", "it", "en")
HREFLANG = {"de": "de-CH", "fr": "fr-CH", "it": "it-CH", "en": "en"}


def lies(pfad):
    p = ROOT / pfad
    return p.read_text(encoding="utf-8") if p.is_file() else None


def url_von(pfad, s):
    return pfad if s == "de" else "/%s%s" % (s, pfad)


def link_ok(href):
    # interne Adresse -> Datei vorhanden (Ordner mit index.html oder Datei)
    pfad = re.split(r"[?#]", href)[0]
    if not pfad or not pfad.startswith("/") or pfad.startswith("//"):
        return True
    ziel = ROOT / pfad.lstrip("/")
    return (ziel / "index.html").is_file() if pfad.endswith("/") else (ziel.is_file() or (ziel / "index.html").is_file())


def sichtbar(t):
    t = re.sub(r"<script.*?</script>|<style.*?</style>|<!--.*?-->", " ", t, flags=re.S)
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)))


def block(text, start, ende="</section>"):
    i = text.find(start)
    return text[i:text.find(ende, i)] if i >= 0 else ""


def pruefe(slug, n, sitemap, llms, konfig):
    f = ["Datei: " + x for x in PBN.pruefe(slug)]
    pfad = "/branchen/%s/" % slug
    seite = lies(pfad.lstrip("/") + "index.html")
    if seite is None:
        return f + ["Seite %s fehlt (build.py gelaufen?)" % pfad]
    bid = n.get("paket")
    mwst = {s: KT.uebersetze(KT.MWST)[s] + " " + KT.uebersetze(KT.MWST_KLAUSEL)[s] for s in SPR}
    if re.search(r"\binkl\.? ?MWST|inklusive MWST|inkl\.? Mehrwertsteuer", sichtbar(seite), re.I):
        f.append("«inkl. MWST» auf der Seite (Meyssens verrechnet keine MWST)")
    if bid:
        try:
            KT.baustein(bid)
        except SystemExit as e:
            return f + [str(e)]
        q = {x.get("katalog"): x for x in PK.PAKETE}.get(bid)
        if not q:
            f.append("Paket %s ohne Paketseite in pakete.py" % bid)
        # Tiefenausbau (Block «tief»): Branchenpaket mit Stufen aus dem Katalog bzw. bis dahin aus branchen_neu/_pakete_entwurf.json
        try:
            tief = BN.tief_paket(n, KT, ROOT) if n.get("tief") else None
        except SystemExit as e:
            return f + ["Tiefenausbau: %s" % e]
        # Endtext 05b (C2, 30.12.2026): Büro-Paket bzw. Basis aus dem Katalog mit festem Monatspreis statt des Einzelpakets
        e5 = BN.e05b(slug)
        p5 = e5["paket"] if e5 and e5.get("paket") and not tief else None
        bid_preis = p5 or bid
        ab_rp = tief["stufen"][0]["preis_monat_rappen"] if tief else KT.ab_monat(bid_preis)
        preis = BN.chf_rappen(ab_rp) if tief else KT.chf(ab_rp)
        bald = tief["bald"] if tief else KT.bald(bid_preis)
        held = block(seite, '<section class="bn-held')
        # Pferd-Stil (30.12.2026): Preiszeile in «Was kostet es?» (pf-drei); Garagen behält bn-paket-kurz
        kurz = (block(held, '<div class="bn-paket-kurz">', "</div>") if '<div class="bn-paket-kurz">' in held
                else block(held, '<p class="pf-antwort" data-i18n-html="b.preiszeile">', "</p>"))
        if "<strong>%s</strong>" % preis not in kurz:
            f.append("erster Bildschirm: Preis %s (Katalog) fehlt" % preis)
        for b_ in re.findall(r"CHF\s?[\d'’]+(?:\.\d\d)?", sichtbar(kurz)):
            if b_ != preis:
                f.append("erster Bildschirm: Betrag %s weicht vom Katalog ab (%s)" % (b_, preis))
        if bald and "Bald verfügbar" not in sichtbar(kurz):
            f.append("Katalogstatus «bald», aber nicht gekennzeichnet")
        # Auftrag Lionel 12.12.2026: MWST-Hinweis mit Klausel genau einmal, am Ende von «Ihre Angebote»
        angebote = block(seite, '<section id="angebote"')
        main = block(seite, "<main", "</main>")
        if sichtbar(main).count(KT.MWST + " " + KT.MWST_KLAUSEL) != 1 or KT.MWST + " " + KT.MWST_KLAUSEL not in sichtbar(angebote):
            f.append("MWST-Hinweis mit Klausel (Katalog) nicht genau einmal am Ende von «Ihre Angebote»")
        paket = block(seite, '<article class="bn-paket', "</ul>")
        if "<strong>%s</strong>" % preis not in paket:
            f.append("Angebote: Paketkarte ohne Preis %s (Katalog)" % preis)
        # Jede Preisangabe in «Ihre Angebote» stammt aus dem Katalog (Paket der Branche oder Paket des Ablaufs) oder ist «nach Aufwand»
        katalog_monate = {KT.chf(KT.ab_monat(x["katalog"])) for x in PK.PAKETE} | {KT.chf(KT.ab_monat(b)) for b in ("mailassistent", "chatbot")}
        if tief:
            katalog_monate |= {BN.chf_rappen(x["preis_monat_rappen"]) for x in tief["stufen"]}
        if p5:
            katalog_monate.add(preis)
        # Einrichtung durch uns (Satz KT.einrichtung_satz, Lionel 30.12.2026): Betrag aus dem Katalog
        katalog_monate |= {KT.chf(x["preis_rappen"]) for x in KT.einrichtung_preise()[1][:1]}
        for b_ in re.findall(r"CHF\s?[\d'’]+(?:\.\d\d)?", sichtbar(angebote)):
            if b_ not in katalog_monate:
                f.append("Angebote: Betrag %s nicht im Katalog" % b_)
        for art in re.findall(r'<article class="bn-angebot">.*?</article>', angebote, flags=re.S):
            if "Preis nach Aufwand" not in sichtbar(art) and not re.search(r"ab <strong>CHF [\d']+</strong> pro Monat", art):
                f.append("Angebote: Karte ohne Preisangabe")
        # JSON-LD lesbar, Service des Pakets mit AggregateOffer zum Katalogpreis
        angebote = []
        for roh in re.findall(r'<script type="application/ld\+json">(.*?)</script>', seite, flags=re.S):
            try:
                graph = json.loads(roh).get("@graph", [])
            except ValueError as e:
                f.append("JSON-LD nicht lesbar: %s" % e)
                continue
            angebote += [g.get("offers") for g in graph if g.get("@type") == "Service" and g.get("@id", "").endswith("#paket")]
        if tief:
            if angebote:
                f.append("JSON-LD: Tiefenausbau ohne Katalogeintrag darf kein Angebot #paket enthalten")
        elif not angebote or not all(o and round(float(o.get("lowPrice", o.get("price", -1))) * 100) == KT.ab_monat(bid_preis)
                                   and o.get("priceCurrency") == "CHF" for o in angebote):
            f.append("JSON-LD: Service #paket ohne Angebot zum Katalogpreis %s" % preis)
        # Rechner und Knopf
        r = n.get("rechner")
        rechner = block(seite, '<section id="rechner"')
        if r:
            f += ["rechner: " + x for x in BN.pruefe_rechner(slug, r)]
            if not rechner:
                f.append("Rechner fehlt auf der Seite")
            elif "data-rechner2" in rechner:
                # Endtext 05 / E-272 (30.12.2026): Felder leer, kein Vergleich mit dem Paketpreis
                if re.search(r"<input[^>]*value=", rechner) or "CHF %s" % preis.split()[-1] in rechner.replace("<strong>", "") \
                        or rechner.count("<label for=") != 3 or 'aria-live="polite"' not in rechner:
                    f.append("Rechner (Endtext 05): Felder vorbelegt, Paketpreis genannt oder Labels/aria-live fehlen")
            else:
                if 'data-preis-rappen="%d"' % ab_rp not in rechner:
                    f.append("Rechner: Paketpreis nicht aus dem Katalog")
                if 'id="bn-r-stunden"' not in rechner or 'value="%g"' % r["stunden_monat"] not in rechner \
                        or 'value="%g"' % r["stundensatz"] not in rechner:
                    f.append("Rechner: Eingaben nicht mit den Werten der Datei vorbelegt")
                if 'for="bn-r-stunden"' not in rechner or 'for="bn-r-satz"' not in rechner or 'aria-live="polite"' not in rechner:
                    f.append("Rechner: Labels oder aria-live fehlen")
                soll = BN.chf_ganz(r["stunden_monat"] * r["stundensatz"])
                if '<strong data-r="heute">%s</strong>' % soll not in rechner:
                    f.append("Rechner: Ergebnis ohne JavaScript nicht %s" % soll)
                if "<strong>%s</strong>" % preis not in rechner:
                    f.append("Rechner: Paketpreis %s fehlt" % preis)
                mehr = r["stunden_monat"] * r["stundensatz"] * 100 > ab_rp
                if ('data-r="mehr" hidden' in rechner) == mehr or ('data-r="weniger" hidden' in rechner) != mehr:
                    f.append("Rechner: falsches Fazit sichtbar")
            link = 'href="%s?branche=%s"' % (PK.KONFIGURATOR, slug)
            if bald:
                if link in seite or 'data-i18n="b.vormerken"' not in held:
                    f.append("Status «bald»: Knopf darf nicht bestellen, «Bald verfügbar: vormerken» fehlt")
            else:
                # Lionel 30.12.2026 (über zus): kein Bestell-/Konfigurator-Knopf mehr, sondern «Gespräch anfragen» -> /gespraech/
                gespraech = re.compile(r'href="/gespraech/" class="btn-p[^"]*"[^>]*data-i18n="b.gespraech">Gespräch anfragen<')
                if link in seite or not gespraech.search(held) or not gespraech.search(block(seite, 'id="bn-leiste"', "</div>")):
                    f.append("Hauptknopf «Gespräch anfragen» (/gespraech/) fehlt im ersten Bildschirm oder in der Leiste, oder Bestellknopf noch da")
                if '<option value="%s">' % slug not in konfig:
                    f.append("/konfigurator/: Branche fehlt in der Auswahl")
                vorwahl = re.search(r'<script type="application/json" id="konfigurator-vorwahl">(.*?)</script>', konfig, flags=re.S)
                if not vorwahl or json.loads(vorwahl.group(1).replace("<\\/", "</")).get(slug) != bid:
                    f.append("/konfigurator/: Vorwahl %s -> %s fehlt" % (slug, bid))
        elif "rechner" in n and n["rechner"] is None:
            if rechner:
                f.append("Rechner ausgeschaltet (null), steht aber auf der Seite")
        else:
            f.append("rechner fehlt in der Datei")
    else:
        if "Preis nach Aufwand" not in sichtbar(block(seite, '<section class="bn-held')):
            f.append("ohne Paket: «Preis nach Aufwand» fehlt")
    # Sprachseiten, hreflang, interne Links
    for s in SPR:
        u = url_von(pfad, s)
        t = seite if s == "de" else lies(u.lstrip("/") + "index.html")
        if t is None:
            f.append("Sprachseite %s fehlt" % u)
            continue
        for s2 in SPR:
            if '<link rel="alternate" hreflang="%s" href="%s%s">' % (HREFLANG[s2], DOMAIN, url_von(pfad, s2)) not in t:
                f.append("%s: hreflang %s fehlt" % (u, s2))
        if '<link rel="alternate" hreflang="x-default" href="%s%s">' % (DOMAIN, pfad) not in t:
            f.append("%s: hreflang x-default fehlt" % u)
        if "<loc>%s%s</loc>" % (DOMAIN, u) not in sitemap:
            f.append("%s fehlt in der Sitemap" % u)
        if bid and s != "de" and mwst[s] not in html.unescape(t):
            f.append("%s: MWST-Hinweis auf %s fehlt" % (u, s.upper()))
        tote = sorted({h for h in re.findall(r'href="(/[^"]*)"', t) if not link_ok(html.unescape(h))})
        if tote:
            f.append("%s: interne Links ohne Ziel: %s" % (u, ", ".join(tote[:6])))
    if "%s%s" % (DOMAIN, pfad) not in llms:
        f.append("fehlt in llms.txt")
    return f


def main():
    d = BN.lade(ROOT)
    sitemap = lies("sitemap.xml") or ""
    llms = lies("llms.txt") or ""
    konfig = lies("konfigurator/index.html") or ""
    if not konfig:
        print("/konfigurator/ fehlt")
    fehler = {}
    for slug, n in sorted(d["branchen"].items()):
        f = pruefe(slug, n, sitemap, llms, konfig)
        if f:
            fehler[slug] = f
        print("%-24s %s" % (slug, "in Ordnung" if not f else "%d Fehler" % len(f)))
    for slug, f in fehler.items():
        print("\n%s:\n  %s" % (slug, "\n  ".join(f)))
    seiten = ["/branchen/%s/" % s for s in sorted(d["branchen"])]
    print("\nKontrastprüfung (separat, mit Browser): python3 kontrast_buttons.py --sprachen de,fr,it,en --seiten %s /konfigurator/"
          % " ".join(seiten))
    print("Geprüft: %d Branchen, %s" % (len(d["branchen"]), "alles in Ordnung" if not fehler else "%d mit Fehlern" % len(fehler)))
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
