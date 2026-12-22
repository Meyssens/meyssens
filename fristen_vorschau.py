"""Fristen-Vorschau 2027 (Entscheid Lionel E-184 Punkt 5, Auftrag AN_zus_ansprache_e184.md).

Seiten /fristen/ und /fristen/<branche>/ aus fristen_2027.json (Kopie von zusatzangebote/fristen_vorschau/daten_2027.json, von mail,
jeder Wortlaut auf Fedlex gelesen). Nur Bundesrecht; kantonale Steuerfristen fehlen, bis mail sie an der kantonalen Quelle gelesen hat.
Je Frist: Gesetzesstelle mit Fedlex-Link, Wortlaut, Fassung, Stand-Datum; Kalenderdatei (.ics) je Frist mit festen Daten und je Seite.
Gesperrte Einträge (Wochenprüfung von mail) erscheinen nicht. Keine persönlichen Daten, kein Firmenname, keine Preise.
"""
import datetime as dt
import hashlib
import html
import json
from pathlib import Path

PFAD = "/fristen/"
DATEI = "fristen_2027.json"
HINWEIS_KURZ = "Orientierung, keine Rechtsberatung."
# Branchen der Vorschau; Garagen vorerst nicht (keine branchenspezifische Bundesfrist gefunden, mail 17.12.2026)
BRANCHEN = [
    ("bau", "bau", "Bau", "Bauunternehmen"),
    ("maler_gipser", "maler-gipser", "Maler/Gipser", "Malerei und Gipserei"),
    ("elektro", "elektro", "Elektro", "Elektro-Handwerk"),
    ("sanitaer_heizung", "sanitaer-heizung", "Sanitär/Heizung", "Sanitär und Heizung"),
    ("garten", "gartenbau", "Gartenbau", "Gartenbau"),
    ("treuhand", "treuhand", "Treuhand", "Treuhandbüros"),
    ("immobilien", "immobilien", "Immobilien", "Immobilienverwaltungen"),
    ("reinigung", "reinigung", "Reinigung/Hauswartung", "Reinigung und Hauswartung"),
]
RECHTSFORM = {"or_958_3": "Alle zur Rechnungslegung verpflichteten Unternehmen", "or_699_2": "Aktiengesellschaft (AG)",
              "or_805_2": "Gesellschaft mit beschränkter Haftung (GmbH)"}
KANTONE = ("BL", "BS", "SO", "AG")


# Prüfung vor dem Live-Gang (Lionel 22.12.2026, jede Frist gegen die Gesetzesstelle in der 2027 geltenden Fassung):
# - psmv_151_1: Stichtag 31.12.2026, keine Frist im Jahr 2027 -> nicht auf den Seiten (Übergang steht im Hinweis der Gartenbau-Seite)
# - ahvv_36_2: Abrechnungsperiode am Wortlaut belegt (Art. 36 Abs. 3 AHVV, Fassung 1.1.2027: «Die Abrechnungsperiode umfasst
#   das Kalenderjahr.») -> Datum 30.1.2027 für das Kalenderjahr 2026; mail informiert, damit daten_2027.json nachzieht
NICHT_2027 = {"psmv_151_1"}
ERGAENZT = {"ahvv_36_2": {"termine": ["2027-01-30"], "stand": "2026-12-22",
                          "voraussetzung": "Arbeitgeber; Abrechnungsperiode ist das Kalenderjahr (Art. 36 Abs. 3), Datum für das Jahr 2026; "
                                           "werden die Beiträge nach Art. 35 Abs. 3 entrichtet, gilt die Zahlungsperiode"}}


def lade(root):
    d = json.loads((Path(root) / DATEI).read_text(encoding="utf-8"))
    d["fristen"] = [dict(f, **ERGAENZT.get(f["id"], {})) for f in d["fristen"] if not f.get("gesperrt") and f["id"] not in NICHT_2027]
    return d


def datum_de(iso):
    y, m, t = iso.split("-")
    return "%d.%d.%s" % (int(t), int(m), y)


def e(s):
    return html.escape(s, quote=True)


def stand_max(d):
    return max(f["stand"] for f in d["fristen"])


def fristen_fuer(d, key):
    alle = [f for f in d["fristen"] if key in f["branchen"]]
    allgemein = [f for f in alle if f["id"] not in RECHTSFORM]
    rechtsform = [f for f in alle if f["id"] in RECHTSFORM]
    return allgemein, rechtsform


# ---------- Kalenderdateien ----------

def _ics_text(s):
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _ics_falten(zeile):
    b = zeile.encode("utf-8")
    if len(b) <= 75:
        return zeile
    teile, aktuell = [], b""
    for ch in zeile:
        cb = ch.encode("utf-8")
        if len(aktuell) + len(cb) > (75 if not teile else 74):
            teile.append(aktuell.decode("utf-8"))
            aktuell = b""
        aktuell += cb
    teile.append(aktuell.decode("utf-8"))
    return "\r\n ".join(teile)


def ics(fristen, name, stempel):
    z = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Meyssens//Fristen-Vorschau 2027//DE", "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
         "X-WR-CALNAME:" + _ics_text(name)]
    for f in fristen:
        for iso in f.get("termine") or []:
            tag = dt.date.fromisoformat(iso)
            beschr = "%s\n%s\nGesetzestext: %s\nFassung vom %s, Stand %s.\nDatum rechnerisch, ohne Verschiebung auf Werktage. %s" % (
                f["anzeige"], f.get("voraussetzung") or "", f["fedlex_link"], datum_de(f["fassung_vom"]), datum_de(f["stand"]), f["hinweis"])
            uid = hashlib.sha1(("%s-%s" % (f["id"], iso)).encode()).hexdigest()[:16]
            z += ["BEGIN:VEVENT", "UID:%s-%s@meyssens.ch" % (f["id"].replace("_", "-"), uid), "DTSTAMP:" + stempel,
                  "DTSTART;VALUE=DATE:" + tag.strftime("%Y%m%d"),
                  "DTEND;VALUE=DATE:" + (tag + dt.timedelta(days=1)).strftime("%Y%m%d"),
                  "SUMMARY:" + _ics_text("%s (%s)" % (f["titel"], f["anzeige"])),
                  "DESCRIPTION:" + _ics_text(beschr), "URL:" + f["fedlex_link"], "TRANSP:TRANSPARENT", "END:VEVENT"]
    z.append("END:VCALENDAR")
    return "\r\n".join(_ics_falten(x) for x in z) + "\r\n"


# ---------- HTML ----------

def frist_karte(f, slug):
    termine = f.get("termine") or []
    zeilen = []
    if termine:
        tage = ", ".join(datum_de(t) for t in termine)
        zeilen.append('<p class="fr-termine"><span class="fr-l">Daten (rechnerisch)</span> %s</p>' % e(tage))
        zeilen.append('<p class="fr-ics"><a href="/fristen/%s/%s.ics" download>Kalenderdatei für diese Frist (.ics)</a></p>'
                      % (slug, f["id"].replace("_", "-")))
    elif f.get("beispiel"):
        b = f["beispiel"]
        txt = b["text"].replace("Beispiel mit erfundenen Daten: ", "")
        zeilen.append('<p class="fr-beispiel"><span class="beispiel">Beispiel</span> %s%s</p>' % (
            e(txt), (" → " + e(datum_de(b["datum"]))) if b.get("datum") else ""))
        zeilen.append('<p class="fr-klein">Auftragsbezogen: Das Datum hängt vom einzelnen Auftrag ab, darum keine Kalenderdatei.</p>')
    else:
        zeilen.append('<p class="fr-klein">Ohne Datum: Die Periode ist am Wortlaut nicht belegt.</p>')
    return """    <article class="fr-karte" id="%(id)s">
      <h3>%(titel)s</h3>
      <blockquote class="fr-zitat">«%(zitat)s»</blockquote>
      <p class="fr-stelle"><a href="%(link)s" rel="noopener">%(anzeige)s</a> · Fassung vom %(fassung)s · Stand %(stand)s</p>
      <p class="fr-voraus"><span class="fr-l">Gilt bei</span> %(voraus)s</p>
%(zeilen)s
    </article>""" % {"id": e(f["id"].replace("_", "-")), "titel": e(f["titel"]), "zitat": e(f["zitat"].strip()), "link": e(f["fedlex_link"]),
                     "anzeige": e(f["anzeige"]), "fassung": datum_de(f["fassung_vom"]), "stand": datum_de(f["stand"]),
                     "voraus": e(f.get("voraussetzung") or "–"), "zeilen": "\n".join("      " + z for z in zeilen)}


def hinweis_block(d):
    # Interne Notizen aus «offen» (Daten von mail) erscheinen nicht auf der Seite (Lionel 22.12.2026)
    return """<section class="fr-hinweis-ab">
  <div class="fr-hinweis" role="note">
    <p><strong>%s</strong> %s</p>
    <p>Nur Bundesrecht; die Fristen gelten gleich in den Kantonen %s. Kantonale Steuerfristen sind noch nicht enthalten. Daten sind rechnerisch, ohne Verschiebung auf Werktage; massgebend ist der jeweilige Erlass.</p>
  </div>
</section>""" % (e(HINWEIS_KURZ), e(d["hinweis"].replace(HINWEIS_KURZ, "").strip()), ", ".join(KANTONE))


def branche_inhalt(d, key, slug, name, seite_url):
    allgemein, rechtsform = fristen_fuer(d, key)
    teile = [hinweis_block(d), '<section class="fr-liste-ab">\n  <div class="fr-kopf">\n    <h2>Fristen für %s</h2>\n'
             '    <p><a class="btn-s" href="/fristen/%s/fristen-2027-%s.ics" download>Alle Daten als Kalenderdatei (.ics)</a></p>\n  </div>\n'
             '  <div class="fr-liste">\n%s\n  </div>\n</section>' % (e(name), slug, slug, "\n".join(frist_karte(f, slug) for f in allgemein))]
    if rechtsform:
        teile.append('<section class="fr-liste-ab flaeche">\n  <div class="fr-kopf">\n    <h2>Je nach Rechtsform</h2>\n'
                     '    <p>Daten für ein Geschäftsjahr gleich Kalenderjahr 2026.</p>\n  </div>\n  <div class="fr-liste">\n%s\n  </div>\n</section>'
                     % "\n".join(frist_karte(f, slug).replace("<h3>", '<p class="fr-rf">%s</p>\n      <h3>' % e(RECHTSFORM[f["id"]]), 1)
                                 for f in rechtsform))
    if seite_url:
        teile.append('<section class="fr-weiter-ab">\n  <p class="fr-weiter">Abläufe für %s: <a href="%s">Branchenseite %s</a></p>\n</section>'
                     % (e(name), e(seite_url.replace("https://meyssens.ch", "")), e(name)))
    return "\n\n".join(teile)


def uebersicht_inhalt(d):
    kacheln = []
    for key, slug, name, lang in BRANCHEN:
        allgemein, rechtsform = fristen_fuer(d, key)
        kacheln.append('    <a class="fr-kachel" href="/fristen/%s/"><h2>%s</h2><p>%d Fristen mit Gesetzesstelle</p><span>Öffnen →</span></a>'
                       % (slug, e(lang), len(allgemein) + len(rechtsform)))
    return hinweis_block(d) + '\n\n<section class="fr-liste-ab">\n  <div class="fr-raster">\n%s\n  </div>\n</section>' % "\n".join(kacheln)


def erzeuge(root, gemeinsam, h):
    """h: Hilfsfunktionen aus build.py (seitenkopf, schreibe, fuelle, ld, seo_kopf, START, DOMAIN, vorlage_seite)."""
    d = lade(root)
    stempel = d["erstellt"].replace("-", "") + "T000000Z"
    st = stand_max(d)
    css = '\n<link rel="stylesheet" href="/assets/fristen.css?v=%s">' % hashlib.sha1((Path(root) / "assets/fristen.css").read_bytes()).hexdigest()[:10]
    seiten = []
    titel_u = "Fristen-Vorschau 2027 für KMU | Meyssens"
    kopf, seitenld = h["seitenkopf"]((h["START"], ("Fristen-Vorschau 2027", PFAD)), titel_u, datum=st)
    werte = dict(gemeinsam, **kopf, **{
        "head": gemeinsam["head"] + css,
        "titel": e(titel_u), "url": h["DOMAIN"] + PFAD,
        "beschreibung": e("Fristen 2027 aus dem Bundesrecht je Branche, mit Gesetzesstelle, Stand-Datum und Kalenderdatei. Orientierung, keine Rechtsberatung. Jetzt ansehen."),
        "seo_kopf": h["seo_kopf"](h["DOMAIN"] + PFAD), "chip": "Fristen-Vorschau 2027", "h1": "Fristen 2027 je Branche",
        "kurzantwort": "", "lead": e("Fristen aus dem Bundesrecht, die für Betriebe einer Branche gelten. Je Frist der Wortlaut, die Gesetzesstelle mit Link auf Fedlex und das Stand-Datum."),
        "inhalt": uebersicht_inhalt(d), "ld": h["ld"](*seitenld)})
    h["schreibe"](PFAD.strip("/") + "/index.html", h["fuelle"](h["vorlage_seite"], werte))
    seiten.append((PFAD, st))
    for key, slug, name, lang in BRANCHEN:
        pfad = "%s%s/" % (PFAD, slug)
        allgemein, rechtsform = fristen_fuer(d, key)
        titel = "Fristen 2027 %s | Meyssens" % lang
        kopf, seitenld = h["seitenkopf"]((h["START"], ("Fristen-Vorschau 2027", PFAD), (name, pfad)), titel, datum=st)
        werte = dict(gemeinsam, **kopf, **{
            "head": gemeinsam["head"] + css,
            "titel": e(titel), "url": h["DOMAIN"] + pfad,
            "beschreibung": e("Fristen 2027 für %s aus dem Bundesrecht, mit Gesetzesstelle und Kalenderdatei. Orientierung, keine Rechtsberatung. Jetzt ansehen." % lang),
            "seo_kopf": h["seo_kopf"](h["DOMAIN"] + pfad), "chip": "Fristen-Vorschau 2027", "h1": e("Fristen 2027: %s" % lang),
            "kurzantwort": "", "lead": e("%d Fristen aus dem Bundesrecht mit Wortlaut, Gesetzesstelle und Stand-Datum, für die Kantone %s." % (len(allgemein) + len(rechtsform), ", ".join(KANTONE))),
            "inhalt": branche_inhalt(d, key, slug, name, d["branchen"].get(key)), "ld": h["ld"](*seitenld)})
        h["schreibe"](pfad.strip("/") + "/index.html", h["fuelle"](h["vorlage_seite"], werte))
        h["schreibe"](pfad.strip("/") + "/fristen-2027-%s.ics" % slug, ics(allgemein + rechtsform, "Fristen 2027 %s (Meyssens)" % name, stempel))
        for f in allgemein + rechtsform:
            if f.get("termine"):
                h["schreibe"](pfad.strip("/") + "/%s.ics" % f["id"].replace("_", "-"), ics([f], f["titel"], stempel))
        seiten.append((pfad, st))
    return seiten
