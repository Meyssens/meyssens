"""Info-Seiten im Pferd-Stil (a4, 30.12.2026): /hilfe/ (mit Unterseiten), /ueber-uns/, /ratgeber/ (Übersicht), Ratgeber-Vorlage.
Gemeinsame Artikel-Vorlage Hilfe/Ratgeber: C4, 30.12.2026 (unten, «Gemeinsame Artikel-Vorlage»).

Wandelt den Kopf aus vorlage_seite.html (<section class="page-hero"> mit Chip, h1, Kurz gesagt, Lead) in den gemeinsamen
Baustein .pf-kopf (assets/seiten-pferd.css) um und bindet die eigene Stildatei assets/seite-info.css ein (body.seite-info).
Texte bleiben unverändert; der Chip wird zur Ortszeile .pf-ort, die Hervorhebung <span class="hl"> im Titel entfällt.
vorlage_seite.html selbst bleibt unverändert (gehört allen Seiten).
"""
import re

CSS = '<link rel="stylesheet" href="/assets/seite-info.css">\n'
HERO = re.compile(r'<section class="page-hero">\n(.*?)\n</section>\n', re.S)


def stil(seite):
    # eigene Stildatei nach stil.css (letzte Stildatei im Kopf) und Klasse am body
    if "/assets/seite-info.css" not in seite:
        seite = seite.replace("</head>", CSS + "</head>", 1)
    return seite.replace('<body class="stil">', '<body class="stil seite-info">', 1)


def knoepfe(*paare, haupt=0):
    # paare: (href, text); genau ein Hauptknopf (blau) oder keiner (haupt=None)
    return '  <div class="pf-knoepfe">\n%s\n  </div>\n' % "\n".join(
        '    <a class="pf-k%s" href="%s">%s</a>' % (" pf-k-haupt" if i == haupt else "", h, t) for i, (h, t) in enumerate(paare))


def kopf(seite, zusatz="", lead_klasse="pf-lead"):
    # page-hero -> header.pf-kopf; zusatz (Knöpfe) direkt unter dem Lead
    m = HERO.search(seite)
    if not m:
        raise SystemExit("seite_info: Kopf <section class=\"page-hero\"> nicht gefunden")
    held = m.group(1)
    krumen = re.search(r'  <nav class="brotkrumen".*?</nav>\n?', held, re.S)
    chip = re.search(r'<div class="chip"><span class="chip-dot"></span><span>(.*?)</span></div>', held)
    h1 = re.search(r"<h1>(.*?)</h1>", held, re.S)
    kurz = re.search(r'  <div class="kurzantwort".*?\n  </div>\n', held, re.S)
    lead = re.search(r'<p class="lead">(.*?)</p>', held, re.S)
    if not (chip and h1 and lead):
        raise SystemExit("seite_info: Kopf ohne Chip, h1 oder Lead")
    titel = re.sub(r'<span class="hl">(.*?)</span>', r"\1", h1.group(1))
    neu = ('<header class="pf-kopf">\n%s  <p class="pf-ort">%s</p>\n  <h1>%s</h1>\n  <p class="%s">%s</p>\n%s%s</header>\n'
           % (krumen.group(0).rstrip("\n") + "\n" if krumen else "", chip.group(1), titel, lead_klasse, lead.group(1), zusatz,
              kurz.group(0) if kurz else ""))
    return seite[:m.start()] + neu + seite[m.end():]


def drei(bekomme, kostet, schritt):
    # Baustein .pf-drei: je (Antwort, Satz oder "", Knopf-HTML oder "")
    def spalte(frage, x):
        antwort, satz, knopf = x
        return ('    <div>\n      <p class="pf-frage">%s</p>\n      <p class="pf-antwort">%s</p>\n%s%s    </div>\n'
                % (frage, antwort, "      <p>%s</p>\n" % satz if satz else "", "      %s\n" % knopf if knopf else ""))
    return ('<section class="pf-abschnitt pf-drei-abschnitt" aria-label="Kurz gesagt">\n  <div class="pf-drei">\n%s%s%s  </div>\n</section>\n'
            % (spalte("Was bekomme ich?", bekomme), spalte("Was kostet es?", kostet), spalte("Nächster Schritt", schritt)))


def nach_kopf(seite, block):
    i = seite.index("</header>\n", seite.index('<header class="pf-kopf">')) + len("</header>\n")
    return seite[:i] + "\n" + block + seite[i:]


# Über uns nach Endtext 07 (mail, 30.12.2026): Fakten wie bisher gekürzt, ohne Hosting-Satz, ohne Rechtsform-Wort, ohne Paketaufzählung
UEBER_ABSCHNITTE = (
    ("wer", "Wer",
     "<p>Meyssens ist ein Schweizer Unternehmen mit Sitz in Gelterkinden, gegründet von Lionel Nickelsen. Meyssens ist seine "
     "Geschäftsbezeichnung; ein Eintrag im Handelsregister besteht nicht. Wir haben noch keine Kunden und keine Referenzen und "
     "sagen das offen.</p>"),
    ("arbeitsweise", "Wie wir arbeiten",
     "<p>Meyssens bereitet vor, Sie geben frei: Was Ihren Betrieb verlässt, entscheiden Sie. Sie erreichen uns persönlich, ohne "
     "Ticketsystem. Jede <a href=\"/produkte/\">Produktseite</a> nennt, was heute läuft und was in Vorbereitung ist.</p>"),
    ("datenschutz-prinzipien", "Datenschutz",
     "<p>Bevor echte Daten verarbeitet werden, schliessen wir einen Vertrag zur Auftragsbearbeitung ab. Wir bearbeiten nur die "
     'Angaben, die der Ablauf braucht. Die Einzelheiten stehen in der <a href="/datenschutz/">Datenschutzerklärung</a>.</p>'),
    ("kontakt", "Kontakt und Impressum",
     "<p>Lionel Nickelsen, Geschäftsbezeichnung «Meyssens», Turnhallenstrasse 13, 4460 Gelterkinden, Schweiz. "
     '<a href="mailto:info@meyssens.ch">info@meyssens.ch</a>. Handelsregister: nicht eingetragen. Meyssens ist nicht '
     "MWST-pflichtig.</p>"),
)


def ueber_uns_inhalt():
    # Abschnitte .pf-abschnitt ohne Zeile über dem Titel; unten der nächste Schritt (Gespräch anfragen, Mail als Nebenknopf)
    teile = []
    for i, (anker, titel, text) in enumerate(UEBER_ABSCHNITTE):
        schritt = knoepfe(("/gespraech/", "Gespräch anfragen"), ("mailto:info@meyssens.ch", "E-Mail schreiben")) \
            if anker == "kontakt" else ""
        teile.append('<section class="pf-abschnitt ue-abschnitt" id="%s" aria-labelledby="ue-%s-titel">\n'
                     '  <h2 id="ue-%s-titel">%s</h2>\n  <div class="artikel-text">\n    %s\n  </div>\n%s</section>'
                     % (anker, anker, anker, titel, text, schritt))
    return "\n".join(teile)


def ueber_uns(seite):
    # Über uns: Kopf mit einem Hauptknopf (Gespräch anfragen), ohne Zeile über dem Titel; Preise nur im Fuss (Endtext 07)
    seite = kopf(stil(seite), knoepfe(("/gespraech/", "Gespräch anfragen")))
    return seite.replace('  <p class="pf-ort">Über uns</p>\n', "", 1)


# ---------- Gemeinsame Artikel-Vorlage (C4, 30.12.2026, Vorgabe Lionel) ----------
# EINE Vorlage für alle Artikel: Hilfe-Unterseiten und Ratgeber-Artikel. Kopf (h1, kurzer Satz, Zeile darunter),
# Lesespalte (assets/seite-info.css, body.rg-artikel), Inhaltsverzeichnis schlicht, Quellen schwarz unterstrichen,
# am Schluss Kasten «Gespräch anfragen» mit genau einem Hauptknopf. Übersichten /hilfe/ und /ratgeber/: schlichte Liste
# (body.rg-uebersicht) und derselbe Schlusskasten. Texte der Artikel bleiben unverändert.
SCHLUSS_RATGEBER = "Fragen zum Thema? Sie erhalten eine Antwort per E-Mail. Gespräche per Video oder Telefon nach Vereinbarung."
SCHLUSS_HILFE = "Sie sehen am Beispiel Ihres Betriebs, was Meyssens vorbereitet."
ANFRAGE = re.compile(r'<section id="anfrage" class="flaeche">\n  <div class="contact-grid">.*?\n</section>\n', re.S)


def schluss(satz):
    # Schlusskasten: id="anfrage" bleibt (Sprungmarken von anderen Seiten und aus dem Inhaltsverzeichnis)
    return ('<section id="anfrage" class="rg-schluss" aria-labelledby="rg-schluss-titel">\n  <div class="rg-kasten">\n'
            '    <h2 id="rg-schluss-titel">Gespräch anfragen</h2>\n    <p class="pf-sub">%s</p>\n%s  </div>\n</section>\n'
            % (satz, knoepfe(("/gespraech/", "Gespräch anfragen")).replace("\n  ", "\n    ").replace("  <div", "    <div", 1)))


def klasse(seite, name):
    return seite.replace('<body class="stil', '<body class="%s stil' % name, 1) if name not in seite[:seite.index("<main")] else seite


def vor_main_ende(seite, block):
    i = seite.rindex("</main>")
    return seite[:i] + block + seite[i:]


def artikel(seite):
    # Ratgeber-Artikel (vorlage_artikel.html): Anfrage-Formular am Schluss -> Kasten «Gespräch anfragen»
    seite, n = ANFRAGE.subn(lambda m: schluss(SCHLUSS_RATGEBER), seite, count=1)
    if n != 1:
        raise SystemExit("seite_info: Ratgeber ohne Abschnitt #anfrage")
    seite = seite.replace('<li><a href="#anfrage">Anfrage</a></li>', '<li><a href="#anfrage">Gespräch anfragen</a></li>', 1)
    return klasse(seite, "rg-artikel")


def ratgeber(seite):
    # Übersicht /ratgeber/: schlichte Liste, am Schluss der gemeinsame Kasten
    seite = kopf(stil(seite), lead_klasse="pf-sub pf-sub-gross")
    return klasse(vor_main_ende(seite, schluss(SCHLUSS_RATGEBER.split("? ", 1)[1]) + "\n"), "rg-uebersicht")


def hilfe(seite, uebersicht=False, hinweis=""):
    # Hilfe: Kopf wie die Ratgeber-Artikel (h1, Nutzen-Satz, darunter der Hinweis «noch nicht in Betrieb» als Zeile),
    # Übersicht als schlichte Liste der sechs Themen; Schluss «Gespräch anfragen» (Endtext 06, nächster Schritt)
    zusatz = '  <p class="artikel-meta">%s</p>\n' % hinweis if hinweis else ""
    seite = kopf(stil(seite), zusatz, lead_klasse="pf-sub pf-sub-gross")
    seite = vor_main_ende(seite, schluss(SCHLUSS_HILFE) + "\n")
    return klasse(seite, "rg-uebersicht" if uebersicht else "rg-artikel")
