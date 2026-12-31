"""Hilfeseiten (/hilfe/ und Unterseiten) und Rechts-Entwürfe (/agb/, /datenschutz/, /avv/) für das SaaS (Branch saas-website).

Alle Seiten: noindex, nicht in Sitemap und llms.txt, gebaut mit vorlage_seite.html wie die Übersichtsseiten.
Hilfe: nur, was ~/ms/saas/SCHNITTSTELLEN.md belegt (Stand 07.12.2026); kein Serverstandort, keine Beträge.
Recht (E-84): Texte aus ~/ms/saas/recht/<NAME>_entwurf.md bzw. <NAME>.md, jede Fassung abgelegt in recht_fassungen/
(Rückfall, wenn ~/ms fehlt; feste Adressen /agb/<Fassung>/ und /avv/<Fassung>/). Weggelassen: Spalte «Ort» und Notizen
in eckigen Klammern; Standort- und Zahlart-Wörter brechen den Build ab.
Aufruf in build.py main(): saas_seiten.erzeuge(gemeinsam, vorlage_seite, {...Helfer...}).
"""
import hashlib
import html
from pathlib import Path
import json
import os
import re

import katalog as KT

KONTAKT = "info@meyssens.ch"


def _mwst_klausel():
    # Klausel für den Fall der MWST-Pflicht wörtlich aus dem Katalog (E-60)
    import katalog as KT
    return KT.MWST_KLAUSEL
STAND = "2026-12-07"
# Livegang-Schalter (saas_status.json, Entscheid Lionel 07.12.2026)
STATUS_SAAS = json.loads((Path(__file__).resolve().parent / "saas_status.json").read_text(encoding="utf-8"))
# MEYSSENS_RECHT_ORDNER=<leerer Ordner>: nur die abgelegten Fassungen verwenden (wenn ein Entwurf unter gleichem Datum
# geändert wurde und web noch nicht geklärt hat, welche Fassung gilt).
RECHT_ORDNER = Path(os.environ["MEYSSENS_RECHT_ORDNER"]) if os.environ.get("MEYSSENS_RECHT_ORDNER") else Path.home() / "ms" / "saas" / "recht"
RECHT_DATEI = {"/agb/": "AGB", "/datenschutz/": "DATENSCHUTZ", "/avv/": "AVV"}
NOINDEX = '<meta name="robots" content="noindex, follow">\n'
APP_HINWEIS = ("Ihren Zugang zu app.meyssens.ch richten wir nach dem Gespräch ein. Angemeldet wird mit einem Link per Mail, ohne Passwort.")  # web 31.12.2026 (Lionel Punkt 4): App läuft, Bestellung nur im Gespräch
# Vor dem Livegang (E-84): Fassung geprüft und gegengelesen, aber noch nicht in Kraft. Nie «anwaltlich geprüft».
ENTWURF_HINWEIS = "Noch nicht in Kraft. Diese Fassung gilt ab dem Start der Bestellungen auf app.meyssens.ch."

# --- Hilfe ---------------------------------------------------------------------------------------------------------
# Endtext mail 30.12.2026 (ENDTEXTE_hauptseiten_20261230/06_hilfe.md, AGB 6.2-6.6, Katalog .6), 1:1 eingesetzt (a4).
# Bauanweisungen von zus umgesetzt: «noch nicht in Betrieb» bleibt (APP_HINWEIS, statt Abschnitt «Zugang»); Konto
# «Einrichten» bis zum Einschalten des Assistenten mit dem Ersatzsatz; Pfad «Einstellungen» erst ab 08.01.2027 (heute
# «im Konto» bzw. «im Konto unter «Textvorlagen»»); Verrechnung beim Dazunehmen weggelassen (Website sagte bisher
# «anteilig sofort», bis web bestätigt); Sicherungsfrist nicht genannt. Meta-Beschreibung mit «Jetzt lesen.» (SEO-Prüfung).
# Jede Unterseite: (slug, Name, Titel, Beschreibung, H1, Lead, Abschnitte [(H2 oder None, [Absätze] | {"liste": [...]})])
HILFE_UEBERSICHT = {
    "titel": "Hilfe zum Konto | Meyssens",
    "beschreibung": "Antworten zu Konto, Zahlung, Kündigung, Export, Postfach und den Paketen von Meyssens. Jetzt lesen.",
    "h1": "Hilfe",
    "lead": "Hier finden Sie die Antworten zu Ihrem Konto; sonst schreiben Sie uns an info@meyssens.ch.",
}
HILFE = [
    ("konto", "Ihr Konto", "Hilfe: Ihr Konto | Meyssens",
     "Anmelden, einrichten und die Entwürfe freigeben. Jetzt lesen.",
     "Ihr Konto",
     "Im Konto sehen Sie jeden Morgen, was Meyssens vorbereitet hat.",
     [("Anmelden", ["Sie melden sich mit Ihrer Mailadresse an und erhalten einen Anmeldelink."]),
      ("Einrichten", ["Sie richten das Konto selbst ein, oder wir übernehmen es. " + KT.einrichtung_satz()]),
      ("Freigeben", ["Jede Mail liegt als Entwurf bereit; Sie geben frei, ändern sie oder lassen sie liegen."])]),
    ("zahlung", "Zahlung", "Hilfe: Zahlung | Meyssens",
     "Rechnung mit QR-Zahlteil, monatlich oder jährlich, keine MWST. Jetzt lesen.",
     "Zahlung",
     "Sie zahlen auf Rechnung mit QR-Zahlteil, ohne Karte.",
     [(None, {"liste": [
         "Die erste Rechnung ist in 10 Tagen zahlbar; die Einrichtung beginnt mit dem Zahlungseingang. Weitere Rechnungen kommen zu Beginn jeder Periode, zahlbar in 30 Tagen.",
         "Jährlich zahlen Sie zwölf Monate zum Preis von zehn.",
         "Meyssens ist nicht MWST-pflichtig; es wird keine MWST verrechnet."]})]),
    ("kuendigung", "Kündigen", "Hilfe: Kündigung | Meyssens",
     "Monatsabo auf Ende des Monats kündbar, im Konto oder per Mail. Jetzt lesen.",
     "Kündigen",
     "Sie können jeden Monat aufhören.",
     [(None, {"liste": [
         "Das Monatsabo ist auf Ende des laufenden Abrechnungsmonats kündbar, das Jahresabo auf Ende des laufenden Abrechnungsjahres.",
         "Sie kündigen im Konto oder per Mail an info@meyssens.ch; bis zum Ende der Periode lässt sich die Kündigung zurücknehmen."]})]),
    ("export", "Ihre Daten exportieren", "Hilfe: Daten exportieren | Meyssens",
     "Ihre Daten jederzeit als Datei, auch 30 Tage nach Vertragsende. Jetzt lesen.",
     "Ihre Daten exportieren",
     "Ihre Daten gehören Ihnen und lassen sich jederzeit herunterladen.",
     [(None, {"liste": [
         "Im Konto fordern Sie den Export an; die Datei erscheint dort, sobald sie bereit ist.",
         "Nach Vertragsende können Sie Ihre Daten noch 30 Tage exportieren. Danach werden die Daten gelöscht."]})]),
    ("postfach", "Ihr Postfach", "Hilfe: Postfach verbinden | Meyssens",
     "Meyssens sendet über Ihr eigenes Postfach (Microsoft 365 folgt), erst nach Ihrer Freigabe. Jetzt lesen.",
     "Ihr Postfach",
     "Ihre Kundschaft bekommt die Mails von Ihrer eigenen Adresse.",
     [(None, {"liste": [
         "Meyssens erkennt den Anbieter an Ihrer Mailadresse, etwa Gmail, Bluewin, GMX oder Hostpoint; bei Gmail braucht es ein App-Passwort.",
         "Postfächer über Microsoft 365 sind in Vorbereitung.",
         "Gesendet wird nur, was Sie freigegeben haben; die Verbindung trennen Sie im Konto."]})]),
    ("pakete", "Pakete und Vorlagen", "Hilfe: Pakete und Vorlagen | Meyssens",
     "Bausteine dazunehmen, Textvorlagen anpassen, Abmeldungen. Jetzt lesen.",
     "Pakete und Vorlagen",
     "Sie passen Pakete und Texte selbst an.",
     [(None, {"liste": [
         "Bausteine nehmen Sie jederzeit dazu oder wechseln das Paket.",
         "Textvorlagen und Fristen ändern Sie im Konto unter «Textvorlagen».",
         "Wer sich abmeldet, erhält keine Erinnerungen mehr; Abmeldungen tragen Sie auch selbst ein."]})]),
]

# --- Recht (E-84, Fassung 2026-12-08) ------------------------------------------------------------------------------
# Quelle: ~/ms/saas/recht/<NAME>_entwurf.md (vor dem Livegang) bzw. <NAME>.md (nach «Bestellen möglich», legt web an).
# Jede Fassung wird unverändert in recht_fassungen/<NAME>_<Fassung>.md abgelegt (Teil des Repos). Daraus entstehen die
# festen Adressen /agb/<Fassung>/ und /avv/<Fassung>/, auf welche die Bestellbestätigung verweist; sie bleiben auch nach
# einer neuen Fassung bestehen. Ändert sich ein Text ohne neues Fassungsdatum, bricht der Build ab.
# Fehlt die Quelle in ~/ms, gilt die neueste abgelegte Fassung (keine veraltete Kopie im Code).
FASSUNGEN = Path(__file__).resolve().parent / "recht_fassungen"
FASSUNG_RE = re.compile(r"^Fassung (\d{4}-\d{2}-\d{2}(?:-\d+)?)(?![\d-])", re.M)  # E-106: Zusatz «-2» für eine zweite Fassung am selben Tag


def fassung_ordnung(pfad):
    # DATENSCHUTZ_2026-12-10.md vor DATENSCHUTZ_2026-12-10-2.md (reine Textsortierung stellt «-2» vor «.md»)
    teile = pfad.stem.split("_", 1)[1].split("-")
    return (teile[:3], int(teile[3]) if len(teile) > 3 else 0)


def fassung_ch(f, datum_ch):
    # 2026-12-10 -> 10.12.2026; 2026-12-10-2 -> 10.12.2026 (Ausgabe 2)
    teile = f.split("-")
    return datum_ch("-".join(teile[:3])) + (" (Ausgabe %s)" % teile[3] if len(teile) > 3 else "")
# Keine Standort- oder Zahlart-Angaben auf der Website (E-52/E-70). «Rechenzentrum» allein nennt keinen Ort (AVV 5, E-84).
ORT_INTERN = re.compile(r"Zürich|europe-west|Region EU|Hosting|cloudscale|Stripe|TWINT|Karte", re.I)
FESTE_FASSUNG = ("AGB", "AVV")


def _ohne_spalte(md, spalte):
    # Markdown-Tabellen: Spalte mit diesem Kopf entfernen (z. B. «Ort» der Unterauftragsbearbeiter)
    aus, idx = [], None
    for z in md.split("\n"):
        if z.startswith("|"):
            zellen = z.strip().strip("|").split("|")
            if idx is None and spalte in [c.strip() for c in zellen]:
                idx = [c.strip() for c in zellen].index(spalte)
            if idx is not None and len(zellen) > idx:
                del zellen[idx]
                z = "|" + "|".join(zellen) + "|"
        else:
            idx = None
        aus.append(z)
    return "\n".join(aus)


def fassung(roh, wo):
    m = FASSUNG_RE.search(roh)
    if not m:
        raise SystemExit("%s: Zeile «Fassung JJJJ-MM-TT» fehlt" % wo)
    return m.group(1)


def ablegen(name, roh, wo):
    # Fassung unverändert ablegen; gleiche Fassung mit anderem Text ist ein Fehler
    f = fassung(roh, wo)
    FASSUNGEN.mkdir(exist_ok=True)
    ziel = FASSUNGEN / ("%s_%s.md" % (name, f))
    if ziel.exists() and ziel.read_text(encoding="utf-8") != roh:
        raise SystemExit("%s: Text geändert, aber Fassung %s gleich (neues Fassungsdatum nötig, %s)" % (wo, f, ziel.name))
    if not ziel.exists():
        ziel.write_text(roh, encoding="utf-8")
        # Prüfsumme festhalten: archivierte Fassungen ändern sich nie mehr (test_seiten.py vergleicht, E-91)
        with open(FASSUNGEN / "PRUEFSUMMEN.sha256", "a", encoding="utf-8") as pf:
            pf.write("%s  %s\n" % (hashlib.sha256(roh.encode("utf-8")).hexdigest(), ziel.name))
    return f


def quelle(name, freigegeben):
    datei = RECHT_ORDNER / ("%s.md" % name if freigegeben else "%s_entwurf.md" % name)
    if datei.exists():
        roh = datei.read_text(encoding="utf-8")
        return roh, ablegen(name, roh, datei)
    if freigegeben:
        raise SystemExit("saas_status.json: recht_freigegeben, aber %s fehlt" % datei)
    alle = sorted(FASSUNGEN.glob("%s_*.md" % name), key=fassung_ordnung)
    if not alle:
        raise SystemExit("%s fehlt, und keine Fassung in %s" % (datei, FASSUNGEN))
    roh = alle[-1].read_text(encoding="utf-8")
    return roh, fassung(roh, alle[-1])


def fuer_website(roh, wo):
    # Titel und Hinweis-Kästen weg, interne Notizen in eckigen Klammern weg, Spalte «Ort» weg, Unterlisten zusammenziehen
    md = re.sub(r"^# .*\n", "", roh, count=1)
    md = re.sub(r"^Fassung \d{4}-\d{2}-\d{2}(?:-\d+)?\.?[ \t]*\n?", "", md.lstrip("\n"), count=1)
    md = re.sub(r"^>.*\n", "", md, flags=re.M)
    md = re.sub(r"[ \t]*\[[^\]\n]*\]", "", md)
    md = _ohne_spalte(md, "Ort")
    md = re.sub(r"(^- [^\n]*?)\n((?:  - [^\n]*\n?)+)",
                lambda m: m.group(1) + " " + ", ".join(z.strip()[2:] for z in m.group(2).strip("\n").split("\n")) + ("\n" if m.group(2).endswith("\n") else ""),
                md, flags=re.M)
    md = re.sub(r"\n{3,}", "\n\n", md).strip() + "\n"
    treffer = ORT_INTERN.search(md)
    if treffer:
        raise SystemExit("%s: «%s» darf nicht auf die Website (Standort/Zahlart, E-52/E-70)" % (wo, treffer.group(0)))
    return md

RECHT = [
    # (Pfad, Datei, Name, Titel, Beschreibung, H1)
    ("/agb/", "AGB", "AGB", "AGB von Meyssens",
     "Allgemeine Geschäftsbedingungen für die Abos von Meyssens: Vertragsschluss, Preise, Zahlung, Kündigung, Haftung. Jetzt lesen.",
     "Allgemeine Geschäftsbedingungen"),
    ("/datenschutz/", "DATENSCHUTZ", "Datenschutz", "Datenschutzerklärung",
     "Wie Meyssens Personendaten auf meyssens.ch und im Kundenkonto auf app.meyssens.ch bearbeitet. Jetzt lesen.",
     "Datenschutzerklärung"),
    ("/avv/", "AVV", "AVV", "AVV von Meyssens",
     "Vereinbarung über die Auftragsbearbeitung (AVV) für die Abos von Meyssens, Bestandteil der AGB. Jetzt lesen.",
     "Vereinbarung über die Auftragsbearbeitung"),
]


def _inline(text):
    t = html.escape(text, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", t)


def markdown(md):
    """Kleiner Wandler: ## Überschrift (H2), Absätze, Listen (- ), Tabellen (| … |), **fett**, `code`."""
    aus, block = [], []

    def absatz():
        if block:
            aus.append("    <p>%s</p>" % _inline(" ".join(block)))
            block.clear()
    zeilen = md.strip("\n").split("\n")
    i = 0
    while i < len(zeilen):
        z = zeilen[i].rstrip()
        if not z.strip():
            absatz()
        elif z.startswith("## "):
            absatz()
            aus.append("    <h2>%s</h2>" % _inline(z[3:]))
        elif z.startswith("- "):
            absatz()
            punkte = []
            while i < len(zeilen) and zeilen[i].startswith("- "):
                punkte.append("      <li>%s</li>" % _inline(zeilen[i][2:]))
                i += 1
            aus.append("    <ul>\n%s\n    </ul>" % "\n".join(punkte))
            continue
        elif z.startswith("|"):
            absatz()
            reihen = []
            while i < len(zeilen) and zeilen[i].startswith("|"):
                reihen.append([c.strip() for c in zeilen[i].strip().strip("|").split("|")])
                i += 1
            kopf, rumpf = reihen[0], [r for r in reihen[1:] if not set("".join(r)) <= set("-: ")]
            aus.append('    <div class="tabelle-wrap" style="overflow-x:auto;max-width:100%%"><table style="border-collapse:collapse;min-width:0">\n      <thead><tr>%s</tr></thead>\n      <tbody>\n%s\n      </tbody>\n    </table></div>'
                       % ("".join('<th scope="col">%s</th>' % _inline(c) for c in kopf),
                          "\n".join("        <tr>%s</tr>" % "".join("<td>%s</td>" % _inline(c) for c in r) for r in rumpf)))
            continue
        else:
            block.append(z.strip())
        i += 1
    absatz()
    return "\n".join(aus)


def support_liste():
    # Supportzusage wörtlich aus dem Katalog (E-59)
    import katalog as KT
    return '    <ul class="support-zusage">\n%s\n    </ul>\n' % "\n".join("      <li>%s</li>" % html.escape(x) for x in KT.SUPPORT)


def _hinweis(text):
    return '    <div class="note"><p><strong>%s</strong></p></div>\n' % html.escape(text)


def _hilfe_inhalt(abschnitte):
    # Gemeinsame Artikel-Vorlage (C4, 30.12.2026): eine Lesespalte wie die Ratgeber-Artikel (section#inhalt > .lese-raster
    # > .artikel-text), Support als letzter Zwischentitel; der Kasten «Gespräch anfragen» folgt aus seite_info.hilfe
    teile = []
    for i, (h2, rumpf) in enumerate(abschnitte):
        if isinstance(rumpf, dict):
            innen = "      <ul>\n%s\n      </ul>\n" % "\n".join("        <li>%s</li>" % x for x in rumpf["liste"])
        else:
            innen = "".join("      <p>%s</p>\n" % x for x in rumpf)
        teile.append("%s%s" % ('      <h2 id="h%d">%s</h2>\n' % (i + 1, html.escape(h2)) if h2 else "", innen))
    teile.append('      <h2 id="support">Support</h2>\n'
                 '      <p>Fragen beantworten wir per Mail: <a href="mailto:%s">%s</a>. '
                 'Zurück zur <a href="/hilfe/">Hilfe-Übersicht</a>.</p>\n%s' % (KONTAKT, KONTAKT, support_liste()))
    return ('<section id="inhalt">\n  <div class="lese-raster">\n    <div class="artikel-text">\n%s    </div>\n  </div>\n</section>\n'
            % "".join(teile))


def erzeuge(gemeinsam, vorlage_seite, h):
    START, DOMAIN = h["START"], h["DOMAIN"]
    pfade = []

    def seite(stufen, titel, beschreibung, chip, h1, lead, inhalt, hinweis=""):
        pfad = stufen[-1][1]
        url = DOMAIN + pfad
        kopf, seitenld = h["seitenkopf"](stufen, titel, datum=STAND)
        werte = dict(gemeinsam, **kopf, **{
            "titel": html.escape(titel), "beschreibung": html.escape(beschreibung), "url": url,
            "seo_kopf": NOINDEX + h["seo_kopf"](url), "chip": html.escape(chip), "h1": h["h1_html"](h1),
            "lead": html.escape(lead), "inhalt": inhalt, "kurzantwort": "", "ld": h["ld"](*seitenld)})
        fertig = h["fuelle"](vorlage_seite, werte)
        if pfad.startswith("/hilfe/"):  # Hilfe im Pferd-Stil (a4, 30.12.2026); Rechtsseiten unverändert
            import seite_info
            fertig = seite_info.hilfe(fertig, uebersicht=pfad == "/hilfe/", hinweis=html.escape(hinweis))
        h["schreibe"](pfad.strip("/") + "/index.html", fertig)
        pfade.append(pfad)

    hilfe = ("Hilfe", "/hilfe/")
    kacheln = "\n".join(
        '    <a class="feat tile" href="/hilfe/%s/">\n      <h3>%s</h3>\n      <p>%s</p>\n      <span class="way-go">Zur Hilfe %s</span>\n    </a>'
        % (slug, html.escape(name), html.escape(lead), h["PFEIL"]) for slug, name, _, _, _, lead, _ in HILFE)
    hu = HILFE_UEBERSICHT
    seite((START, hilfe), hu["titel"], hu["beschreibung"], "Hilfe", hu["h1"], hu["lead"],
          '<section id="themen">\n  <div class="r">\n    <h2>Themen</h2>\n  </div>\n  <div class="feat-grid r">\n%s\n  </div>\n</section>\n'
          '<section id="support">\n  <div class="artikel-text r">\n    <h2>Support</h2>\n'
          '    <p>Fragen beantworten wir per Mail: <a href="mailto:%s">%s</a>.</p>\n%s  </div>\n</section>\n' % (kacheln, KONTAKT, KONTAKT, support_liste()),
          hinweis=APP_HINWEIS)
    for slug, name, titel, beschreibung, h1, lead, abschnitte in HILFE:
        seite((START, hilfe, (name, "/hilfe/%s/" % slug)), titel, beschreibung, "Hilfe", h1, lead,
              _hilfe_inhalt(abschnitte), hinweis=APP_HINWEIS)
    freigegeben = STATUS_SAAS["recht_freigegeben"]

    def rechtsseite(stufen, titel, beschreibung, h1, md, f, fest):
        hinweis = "" if freigegeben else _hinweis(ENTWURF_HINWEIS)
        zeile = ('    <p class="klein">Feste Adresse dieser Fassung: <a href="%s">meyssens.ch%s</a></p>\n' % (fest, fest) if fest else "")
        inhalt = ('<section id="text">\n  <div class="artikel-text r">\n%s%s%s\n  </div>\n</section>\n'
                  % (hinweis, zeile, markdown(md.replace("{mwst_klausel}", _mwst_klausel()))))
        seite(stufen, titel, beschreibung, "Rechtliches" if freigegeben else "Noch nicht in Kraft", h1,
              "Fassung vom %s." % fassung_ch(f, h["datum_ch"]), inhalt)

    for pfad, datei, name, titel, beschreibung, h1 in RECHT:
        roh, f = quelle(datei, freigegeben)
        zusatz = "" if freigegeben else " (noch nicht in Kraft)"
        fest = "%s%s/" % (pfad, f) if datei in FESTE_FASSUNG else None
        rechtsseite((START, (name, pfad)), titel + zusatz + " | Meyssens", beschreibung, h1,
                    fuer_website(roh, datei), f, fest)
        if datei in FESTE_FASSUNG:
            # Jede abgelegte Fassung unter fester Adresse (Bestellbestätigung verweist darauf)
            for ablage in sorted(FASSUNGEN.glob("%s_*.md" % datei), key=fassung_ordnung):
                rf = fassung(ablage.read_text(encoding="utf-8"), ablage)
                rechtsseite((START, (name, pfad), ("Fassung %s" % rf, "%s%s/" % (pfad, rf))),
                            "%s, Fassung %s%s | Meyssens" % (name, rf, zusatz), beschreibung.replace(" Jetzt lesen.", ", Fassung %s. Jetzt lesen." % rf),
                            "%s, Fassung %s" % (h1, fassung_ch(rf, h["datum_ch"])), fuer_website(ablage.read_text(encoding="utf-8"), ablage.name), rf, None)
    return pfade
