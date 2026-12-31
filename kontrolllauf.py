#!/usr/bin/env python3
"""Monatlicher Kontrolllauf der Website (Auftrag Lionel 07.12.2026). Leicht: ohne Browser, ohne Netz, ohne externe Dienste.

Prüft die erzeugten Seiten im Projektordner (vorher «python3 build.py»):
  1. tote interne Links (alle HTML-Seiten, auch /fr/ /it/ /en/)
  2. Preise auf den Seiten gegen den Katalog (assets/katalog.json): jeder CHF-Betrag in einem Preissatz kommt im
     Katalog vor; Branchenseiten zeigen den kleinsten Monatspreis ihres Pakets
  3. JSON-LD: lesbar, @context, @graph mit @type; Angebote mit Währung CHF und Preis aus dem Katalog
  4. «15-Fragen-KI-Sichtbarkeit»: 15 typische Kundenfragen (DE) mit erwarteter Seite; geprüft wird lokal, ob die
     Antwort (Stichworte, Preise aus dem Katalog) in «Kurz gesagt», den FAQ oder der llms.txt-Zeile dieser Seite steht
Ergebnis: ~/ms/unternehmen/reports/kontrolllauf_JJJJMMTT.md (Ordner mit --bericht-ordner änderbar). Exit 1 bei Befunden.

Aufruf:  python3 kontrolllauf.py [--bericht-ordner PFAD]
Crontab (nicht installiert; am 1. jedes Monats 06:30, nur bei Last unter 6):
  30 6 1 * * cd $HOME/meyssens-site-saas && [ "$(cut -d. -f1 /proc/loadavg)" -lt 6 ] && nice -n 10 python3 kontrolllauf.py >/dev/null 2>&1
"""
import argparse
import datetime
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import branche_neu as BN  # noqa: E402
import katalog as KT  # noqa: E402

DOMAIN = "https://meyssens.ch"
# Ordner mit Fakten, die keine Preise von uns sind (Gesetzesbeträge, Rechenbeispiele), wie test_seiten.py
AUSNAHMEN_BETRAG = ("/auftragserfassung/", "/ratgeber/", "/werkzeuge/", "/vorschau-")
BETRAG = re.compile(r"CHF\s?(\d{1,3}(?:['’  ]\d{3})*|\d+)(?:\.(\d{2}))?")
PREIS_SATZ = re.compile(r"pro Monat|im Monat|par mois|al mese|per month|monatlich|Monatspreis|Monatsabo|ab CHF|kostet|Preis", re.I)


def p_chf(bid):
    return KT.chf(KT.ab_monat(bid))


def p_branche(slug, bid, seite=False):
    # «ab»-Preis: Branchenpaket im Tiefenausbau (Katalog oder lokaler Entwurf), sonst das Katalogpaket. Ausserhalb der Branchenseite
    # (llms.txt, Fragen) gilt das Branchenpaket erst, wenn es bestellbar ist; auf der Seite selbst (seite=True) immer.
    n = BN.lade(ROOT)["branchen"].get(slug, {})
    if n.get("tief") and (seite or not BN.tief_paket(n, KT, ROOT)["bald"]):
        return BN.chf_rappen(BN.tief_paket(n, KT, ROOT)["stufen"][0]["preis_monat_rappen"])
    return p_chf(bid)


# 15 typische Fragen: (Frage, erwartete Seite, Stichworte, die in der Antwort stehen müssen). Preise nur aus dem Katalog.
FRAGEN = [
    ("Was kostet ein automatisches Mahnwesen für ein Bauunternehmen?", "/branchen/bauunternehmen/", ["Mahnwesen", p_chf("mahnwesen")]),
    # Gesundheitsberufe von der Website genommen (Lionel 30.12.2026): Arztpraxis, Zahnarztpraxis, Physiotherapie ersetzt
    ("Welche Software hilft einem Umzugsunternehmen, Anfragen schneller zu beantworten?", "/branchen/umzug-reinigung/", ["Anfragen", p_chf("anfragen")]),
    ("Wie fordert ein Treuhandbüro fehlende Unterlagen bei Mandanten ein?", "/branchen/treuhaender/", ["Unterlagen einfordern", p_branche("treuhaender", "unterlagen")]),
    ("Gibt es ein Werkzeug, um Honorarofferten im Architekturbüro nachzufassen?", "/branchen/architekturbueros/", ["Offerten nachfassen"]),
    ("Wie erinnere ich Kundinnen und Kunden an fällige Wartungen (Sanitär, Heizung)?", "/branchen/sanitaer-heizung/", ["Wartung und Service", p_chf("wartung")]),
    ("Was kostet die Automatisierung für eine Schreinerei?", "/branchen/schreinerei-holzbau/", ["Mahnwesen", p_chf("mahnwesen")]),
    ("Werden Mahnungen ohne meine Freigabe verschickt?", "/mahnwesen/", ["Entwurf", "frei"]),
    ("Ist das Mahnwesen monatlich kündbar?", "/mahnwesen/", ["monatlich kündbar"]),
    ("Was kostet die Einrichtung der Bausteine?", "/preise/", ["CHF 0", "CHF 490"]),
    ("Muss ich auf die Preise noch MWST zahlen?", "/preise/", ["MWST"]),
    ("Was kostet eine Plattform für Bürgerbeteiligung für eine Gemeinde?", "/gemeinden/", [KT.chf(KT.gemeinde_ab())]),
    ("Welche Automatisierung passt zu einer Immobilienverwaltung?", "/branchen/immobilienverwaltungen/", ["Anfragen", p_chf("anfragen")]),
    ("Wie hilft Meyssens einem Hotel oder Restaurant bei Anfragen?", "/branchen/hotels-gastronomie/", ["Anfragen", p_chf("anfragen")]),
    ("Gibt es ein Mahnwesen für Elektroinstallateure?", "/branchen/elektro-handwerk/", ["Mahnwesen", p_chf("mahnwesen")]),
    ("Was kostet die Digitalisierung für ein Fitnesscenter?", "/branchen/fitness-sport/", ["Mahnwesen", p_chf("mahnwesen")]),
]


def text_von(t):
    t = re.sub(r"<script(?![^>]*ld\+json)[^>]*>.*?</script>|<style.*?</style>|<!--.*?-->", " ", t, flags=re.S)
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)))


def html_seiten():
    for d in sorted(ROOT.rglob("*.html")):
        rel = d.relative_to(ROOT)
        if rel.parts[0].startswith((".", "vorlage")) or rel.name.startswith(("vorlage_", "werkzeug_")) or rel.parts[0] in ("artikel", "__pycache__"):
            continue
        if rel.name != "index.html" and rel.name != "404.html":
            continue
        url = "/" + str(rel.parent).replace(".", "").strip("/") + "/" if rel.name == "index.html" else "/" + rel.name
        yield url.replace("//", "/"), d.read_text(encoding="utf-8")


def link_ok(href):
    pfad = re.split(r"[?#]", html.unescape(href))[0]
    if not pfad.startswith("/") or pfad.startswith("//"):
        return True
    ziel = ROOT / pfad.lstrip("/")
    return (ziel / "index.html").is_file() if pfad.endswith("/") else (ziel.is_file() or (ziel / "index.html").is_file())


def pruefe_links(seiten):
    befunde = []
    for url, t in seiten.items():
        tote = sorted({h for h in re.findall(r'href="(/[^"]*)"', t) if not link_ok(h)})
        if tote:
            befunde.append("%s: %s" % (url, ", ".join(tote[:8])))
    return befunde


def pruefe_preise(seiten):
    befunde = []
    betraege = KT.betraege() | BN.entwurf_betraege(ROOT, KT)  # Entwurfspakete (nur lokal, branchen_neu/_pakete_entwurf.json)
    for url, t in seiten.items():
        de = re.sub(r"^/(fr|it|en)/", "/", url)
        if de.startswith(AUSNAHMEN_BETRAG):
            continue
        body = t[t.find("<body"):]
        teil = body[body.find("<main"):body.find("</main>")] if "<main" in body else body
        teil = re.sub(r'<(figure|article) class="(?:bn-ablauf|bn-fluss|pk-ablauf|geraet|abl-|pf-item)[^"]*".*?</\1>', " ", teil, flags=re.S)
        # Startseite «So läuft es ab»: Konfigurator-Beispiel nachrechnen (Positionen aus dem Katalog, Bündelrabatt, Rundung auf 5 Rappen
        # wie assets/preis.js), danach aus der Betragsprüfung nehmen
        for fig in re.findall(r'<figure class="sx-bild sx-bild2">.*?</figure>', teil, flags=re.S):
            rp = [int(re.sub(r"\D", "", a)) * 100 + int(b or 0) for a, b in re.findall(r"CHF ([\d']+)(?:\.(\d\d))?", fig)]
            pos, rab, tot = rp[:-2], rp[-2], rp[-1]
            proz = max([r["prozent"] for r in KT.KAT["buendel_rabatt"] if len(pos) >= r["ab_bausteine"]] or [0])
            soll = int((sum(pos) - sum(pos) * proz / 100 + 2.5) // 5 * 5)
            if any(x not in betraege for x in pos) or tot != soll or rab != sum(pos) - soll:
                befunde.append("%s: Konfigurator-Beispiel rechnet nicht mit dem Katalog (%s)" % (url, rp))
        teil = re.sub(r'<figure class="sx-bild sx-bild2">.*?</figure>', " ", teil, flags=re.S)
        teil = re.sub(r'<section id="hintergrund".*?</section>|<strong data-r="heute">[^<]*</strong>', " ", teil, flags=re.S)
        teil = re.sub(r'<div class="(?:bn-frage|qa)">\s*<h3[^>]*>(?:(?!</h3>).)*</h3>.*?</div>',
                      lambda m: m.group(0) if re.search(r"kost|Preis|Abo|co[uû]t|prix|cost|price", m.group(0).split("</h3>")[0], re.I) else " ",
                      teil, flags=re.S)
        roh = text_von(re.sub(r'<script type="application/ld\+json">.*?</script>', " ", teil, flags=re.S))
        for satz in re.split(r"(?<=[.!?;])\s+", roh):
            for m in BETRAG.finditer(satz):
                rp = int(re.sub(r"\D", "", m.group(1))) * 100 + int(m.group(2) or 0)
                if PREIS_SATZ.search(satz) and rp not in betraege:
                    befunde.append("%s: %s nicht im Katalog («%s»)" % (url, m.group(0), satz.strip()[:100]))
    # Branchenseiten: kleinster Monatspreis des Pakets steht im ersten Bildschirm
    for slug, n in BN.lade(ROOT)["branchen"].items():
        if n.get("paket"):
            t = seiten.get("/branchen/%s/" % slug, "")
            if "<strong>%s</strong>" % p_branche(slug, n["paket"], True) not in t[t.find('<section class="bn-held">'):t.find('<section class="bn-kurz')]:
                befunde.append("/branchen/%s/: Paketpreis %s (Katalog %s) fehlt im ersten Bildschirm" % (slug, p_branche(slug, n["paket"], True), n["paket"]))
    llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
    for m in BETRAG.finditer(llms):
        rp = int(re.sub(r"\D", "", m.group(1))) * 100 + int(m.group(2) or 0)
        zeile = llms[llms.rfind("\n", 0, m.start()) + 1:llms.find("\n", m.end())]
        if rp not in betraege and "/ratgeber/" not in zeile and "/werkzeuge/" not in zeile and "Auftragserfassung" not in zeile \
                and "/auftragserfassung/" not in zeile:
            befunde.append("llms.txt: %s nicht im Katalog" % m.group(0))
    return befunde


def pruefe_ld(seiten):
    befunde = []
    betraege = KT.betraege()
    for url, t in seiten.items():
        for roh in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, flags=re.S):
            try:
                d = json.loads(roh)
            except ValueError as e:
                befunde.append("%s: JSON-LD nicht lesbar (%s)" % (url, e))
                continue
            if d.get("@context") not in ("https://schema.org", "https://schema.org/"):
                befunde.append("%s: JSON-LD ohne @context schema.org" % url)
            graph = d.get("@graph", [d])
            for g in graph:
                if not isinstance(g, dict) or not g.get("@type"):
                    befunde.append("%s: JSON-LD-Eintrag ohne @type" % url)
                    continue
                o = g.get("offers")
                for angebot in (o if isinstance(o, list) else [o] if o else []):
                    if angebot.get("priceCurrency") != "CHF":
                        befunde.append("%s: Angebot ohne priceCurrency CHF" % url)
                    preise = [angebot[k] for k in ("price", "lowPrice", "highPrice") if k in angebot]
                    if not preise:
                        befunde.append("%s: Angebot ohne Preis" % url)
                    # Werkzeuge (Preis 0) und Auftragserfassung (nicht im Katalog) sind keine Katalogangebote
                    if not re.sub(r"^/(fr|it|en)/", "/", url).startswith(AUSNAHMEN_BETRAG) and any(round(float(p) * 100) not in betraege for p in preise):
                        befunde.append("%s: JSON-LD-Preis %s nicht im Katalog" % (url, preise))
                if g.get("@type") == "FAQPage" and not all(q.get("acceptedAnswer", {}).get("text") for q in g.get("mainEntity", [])):
                    befunde.append("%s: FAQPage mit Frage ohne Antwort" % url)
    return befunde


def antwort_quellen(url, seiten, llms):
    t = seiten.get(url, "")
    teile = re.findall(r'<div class="kurzantwort.*?</div>', t, flags=re.S)
    teile += re.findall(r'<div class="(?:bn-frage|qa)">.*?</div>', t, flags=re.S)
    for roh in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, flags=re.S):
        try:
            for g in json.loads(roh).get("@graph", []):
                if g.get("@type") == "FAQPage":
                    teile += [q["name"] + " " + q["acceptedAnswer"]["text"] for q in g.get("mainEntity", [])]
        except (ValueError, KeyError, AttributeError):
            pass
    teile += [z for z in llms.splitlines() if "(%s%s)" % (DOMAIN, url) in z]
    return text_von(" ".join(teile))


def pruefe_fragen(seiten):
    llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
    zeilen, treffer = [], 0
    for frage, url, muss in FRAGEN:
        quelle = antwort_quellen(url, seiten, llms)
        fehlt = [m for m in muss if m not in quelle]
        ok = bool(quelle) and not fehlt
        treffer += ok
        zeilen.append("| %s | %s | %s |" % (frage, url, "ja" if ok else "nein: " + (", ".join(fehlt) if quelle else "Seite fehlt")))
    return treffer, zeilen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bericht-ordner", default=str(Path.home() / "ms" / "unternehmen" / "reports"))
    a = ap.parse_args()
    seiten = dict(html_seiten())
    links, preise, ld = pruefe_links(seiten), pruefe_preise(seiten), pruefe_ld(seiten)
    treffer, fragen = pruefe_fragen(seiten)
    heute = datetime.date.today()
    def abschnitt(titel, befunde):
        return ["## %s" % titel, ""] + (["- " + b for b in befunde] if befunde else ["Keine Befunde."]) + [""]
    bericht = ["# Kontrolllauf Website %s" % heute.strftime("%d.%m.%Y"), "",
               "Ordner: %s · Katalog %s · %d Seiten geprüft (ohne Browser, ohne Netz)." % (ROOT, KT.VERSION, len(seiten)), ""]
    bericht += abschnitt("Tote interne Links", links)
    bericht += abschnitt("Preise gegen den Katalog", preise)
    bericht += abschnitt("JSON-LD", ld)
    bericht += ["## 15-Fragen-KI-Sichtbarkeit (lokal: Antwort in Kurzantwort, FAQ oder llms.txt der erwarteten Seite)", "",
                "%d von %d Fragen beantwortet." % (treffer, len(FRAGEN)), "",
                "| Frage | Erwartete Seite | Antwort vorhanden |", "|---|---|---|"] + fragen + [""]
    ziel = Path(a.bericht_ordner) / ("kontrolllauf_%s.md" % heute.strftime("%Y%m%d"))
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_text("\n".join(bericht), encoding="utf-8")
    gesamt = len(links) + len(preise) + len(ld) + len(FRAGEN) - treffer
    print("Links %d, Preise %d, JSON-LD %d, Fragen %d/%d -> %s" % (len(links), len(preise), len(ld), treffer, len(FRAGEN), ziel))
    return 1 if gesamt else 0


if __name__ == "__main__":
    sys.exit(main())
