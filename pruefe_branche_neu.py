"""Prüft eine Datei branchen_neu/<slug>.json vor dem Build (Aufbau 2, Auftrag Lionel 06.12.2026).

Aufruf: python3 pruefe_branche_neu.py <slug> [<slug> ...]
Schreibt nichts. Prüft Aufbau, Vollständigkeit DE/FR/IT/EN, Bezug auf die deutschen Quelltexte (de_quelle),
Paket laut Zuordnung, Preismodell des Katalogs (nur Monatspreis %(monat)s, keine Einrichtung/Mindestlaufzeit/Testlauf),
Angebotswörter und ß. Der Build (build.py) prüft danach die fertige Seite.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import branche_neu as BN  # noqa: E402

SPR = ("de", "fr", "it", "en")
# Paket je Branche: Feld «paket» der Branchendatei (Katalog-ID), Name und Preistext aus build.py/pakete.py (nie von Hand)
import build as B  # noqa: E402
PAKET = B.BRANCHEN_PAKET
PAKETNAME = {q["slug"]: q["name"] for q in B.PK.PAKETE}
# Altes Preismodell (bis 07.12.2026), darf in keiner Sprache mehr vorkommen
ALTES_MODELL = re.compile(r"%\(einr\)s|Mindestlaufzeit|Testlauf|Einrichtung ab|durée minimale|durata minima|minimum term|\bessai\b|"
                          r"\bprova di\b|\btrial\b|Hosting in der Schweiz|hébergement en Suisse|hosting in Svizzera|hosted in Switzerland|"
                          r"verbindlichen Preis|prix ferme|prezzo vincolante|binding price", re.I)


def pruefe(slug):
    f = []
    n = json.loads((ROOT / "branchen_neu" / ("%s.json" % slug)).read_text(encoding="utf-8"))
    quelle = {x["slug"]: x for x in json.loads((ROOT / "branchen.json").read_text(encoding="utf-8"))}
    quelle.update({x["slug"]: x for x in json.loads((ROOT / "artikel.json").read_text(encoding="utf-8")) if x["art"] == "branche"})
    # neue Branche ohne branchen.json/artikel.json: deutscher Eintrag aus der Datei selbst (wie build.py)
    b = quelle[slug] if slug in quelle else BN.eintrag_aus_json(slug, n)
    ba = json.loads((ROOT / "branchen_ablaeufe.json").read_text(encoding="utf-8")).get(slug, {"ablaeufe": []})
    produkte = {p["slug"]: p for p in json.loads((ROOT / "produkte.json").read_text(encoding="utf-8"))}
    # deutscher Preistext wie auf der Seite (build.py geo_preis), Monatspreis als Platzhalter
    preistexte = {slug: B.geo_preis("branche", slug).replace(B.branchen_preis(slug)[1], "%(monat)s")} if slug in PAKET else {}

    def voll(pfad, w, sprachen=SPR):
        if not isinstance(w, dict):
            f.append("%s: kein Objekt mit Sprachen" % pfad)
            return
        for s in sprachen:
            if not isinstance(w.get(s), str) or not w[s].strip():
                f.append("%s: %s fehlt" % (pfad, s))

    if n.get("aufbau") != 2:
        f.append("aufbau muss 2 sein")
    for k in ("name", "chip", "h1", "nutzen", "paket_titel", "paket_name", "paket_link"):
        voll(k, n.get(k))
    for s in ("fr", "it", "en"):
        m = n.get("meta", {}).get(s, {})
        if not m.get("title") or not m.get("desc"):
            f.append("meta.%s: title/desc fehlt" % s)
        elif not m["title"].endswith("| Meyssens"):
            f.append("meta.%s.title: soll mit «| Meyssens» enden" % s)
        elif len(m["title"]) > 60 or len(m["desc"]) > 155:
            f.append("meta.%s: Titel höchstens 60, Beschreibung höchstens 155 Zeichen (%d/%d)" % (s, len(m["title"]), len(m["desc"])))
    for k, w in n.get("allgemein", {}).items():
        voll("allgemein.%s" % k, w)
    fl = n.get("fluss", {})
    voll("fluss.aria", fl.get("aria"))
    if len(fl.get("schritte", [])) != 4:
        f.append("fluss: genau 4 Schritte")
    for i, x in enumerate(fl.get("schritte", []), 1):
        voll("fluss.%d.titel" % i, x.get("titel"))
        voll("fluss.%d.text" % i, x.get("text"))
    if len(n.get("karten", [])) != 3:
        f.append("karten: genau 3")
    for i, k in enumerate(n.get("karten", []), 1):
        voll("karte %d titel" % i, k.get("titel"))
        voll("karte %d text" % i, k.get("text"))
        if "fachwort" in k:
            voll("karte %d fachwort" % i, k["fachwort"])
    ab = n.get("ablaeufe", [])
    if len(ab) != 3:
        f.append("ablaeufe: genau 3")
    titel_quelle = {a["titel"] for a in ba.get("ablaeufe", [])}
    ids = set()
    for i, a in enumerate(ab, 1):
        if not re.fullmatch(r"[a-z][a-z0-9-]*", a.get("id", "")) or a["id"] in ids:
            f.append("ablauf %d: id fehlt/ungültig/doppelt" % i)
        ids.add(a.get("id"))
        voll("ablauf %d titel" % i, a.get("titel"))
        voll("ablauf %d beispiel" % i, a.get("beispiel"))
        if len(a.get("schritte", [])) != 4:
            f.append("ablauf %d: genau 4 Schritte" % i)
        for j, x in enumerate(a.get("schritte", []), 1):
            voll("ablauf %d schritt %d" % (i, j), x)
        if a.get("de_quelle") and a["de_quelle"] not in titel_quelle:
            f.append("ablauf %d: de_quelle «%s» nicht in branchen_ablaeufe.json" % (i, a["de_quelle"]))
        if bool(a.get("paket")) != (i == 1 and slug in PAKET):
            f.append("ablauf %d: «paket»: true genau beim ersten Ablauf (nur mit Paket)" % i)
    if len(n.get("paket_leistungen", [])) != 4:
        f.append("paket_leistungen: genau 4")
    for i, l in enumerate(n.get("paket_leistungen", []), 1):
        voll("leistung %d titel" % i, l.get("titel"))
        voll("leistung %d text" % i, l.get("text"))
    if "paket" not in n:
        f.append("paket fehlt (Katalog-ID oder null)")
    if slug in PAKET:
        # «rechner»: null schaltet Rechner und Konfigurator-Knopf bewusst aus (Garagen: pflegt Lionel selbst)
        if "rechner" not in n:
            f.append("rechner fehlt (Werte oder bewusst null)")
        elif n["rechner"] is not None:
            f += BN.pruefe_rechner(slug, n["rechner"])
        if n.get("paket_name", {}).get("de") != PAKETNAME[PAKET[slug]]:
            f.append("paket_name.de muss «%s» sein" % PAKETNAME[PAKET[slug]])
        for s in ("fr", "it", "en"):
            if "%(monat)s" not in n.get("preis_text", {}).get(s, ""):
                f.append("preis_text.%s: %%(monat)s fehlt" % s)
    else:
        if not n.get("paket_pfad", "").startswith("/"):
            f.append("paket_pfad fehlt (ohne Paket)")
        voll("allgemein.b.ablaeufe.preis", n.get("allgemein", {}).get("b.ablaeufe.preis"))
    if preistexte and n.get("preis_text", {}).get("de_quelle", preistexte[slug]) != preistexte.get(slug):
        f.append("preis_text.de_quelle weicht vom deutschen Preistext ab")
    voll("preis_text", n.get("preis_text"), ("fr", "it", "en"))
    if n.get("kurzantwort", {}).get("de_quelle") != b["kurzantwort"]:
        f.append("kurzantwort.de_quelle weicht ab")
    voll("kurzantwort", n.get("kurzantwort"), ("fr", "it", "en"))
    if b.get("schweiz"):
        if n.get("schweiz", {}).get("de_quelle") != b["schweiz"]:
            f.append("schweiz.de_quelle weicht ab")
        voll("schweiz", n.get("schweiz"), ("fr", "it", "en"))
    elif "schweiz" in n:
        f.append("schweiz: Quelle hat keinen Schweiz-Text, Feld weglassen")
    if [x.get("de_quelle") for x in n.get("faq", [])] != [x["frage"] for x in b["faq"]]:
        f.append("faq: de_quelle muss genau die Fragen der Quelle in gleicher Reihenfolge sein")
    for i, x in enumerate(n.get("faq", []), 1):
        voll("faq %d frage" % i, x.get("frage"), ("fr", "it", "en"))
        voll("faq %d antwort" % i, x.get("antwort"), ("fr", "it", "en"))
    w = n.get("weitere", [])
    if not 1 <= len(w) <= 4:
        f.append("weitere: 1 bis 4 Bausteine")
    import pakete as _PK
    pakete = {q["pfad"] for q in _PK.PAKETE}
    for s in w:
        if s.startswith("/"):   # bestellbares Paket (E-91 Punkt 9)
            if s not in pakete:
                f.append("weitere: unbekanntes Paket %s" % s)
        elif s not in produkte:
            f.append("weitere: unbekannter Baustein %s" % s)
        voll("weitere_namen.%s" % s, n.get("weitere_namen", {}).get(s), ("fr", "it", "en"))
    roh = json.dumps(n, ensure_ascii=False)
    texte = re.findall(r'"(?:de|fr|it|en|title|desc)": "((?:[^"\\]|\\.)*)"', roh)
    for t in texte:
        m = BN.VERBOTEN.search(t)
        if m:
            f.append("Angebotswort «%s»: %s" % (m.group(0), t[:80]))
        m = ALTES_MODELL.search(t)
        if m:
            f.append("altes Preismodell oder Serverstandort «%s»: %s" % (m.group(0), t[:80]))
    if "ß" in roh:
        f.append("ß im Text (Schweizer Schreibweise: ss)")
    if re.search(r"<[a-z]", "".join(texte)):
        f.append("HTML im Text (nur reiner Text erlaubt)")
    return f


if __name__ == "__main__":
    alle_ok = True
    for slug in sys.argv[1:]:
        if slug in B.GE.BRANCHEN:
            print("%s: von der Website genommen (Gesundheitsberufe, gesundheit_entfernt.py), nicht geprüft" % slug)
            continue
        fehler = pruefe(slug)
        alle_ok &= not fehler
        print("%s: %s" % (slug, "in Ordnung" if not fehler else "\n  " + "\n  ".join(fehler)))
    sys.exit(0 if alle_ok else 1)
