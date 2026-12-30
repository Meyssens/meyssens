"""Gesundheitsberufe von der Website genommen (Entscheid Lionel 30.12.2026 17:05, Liste
~/ms/saas/koordination/GESUNDHEIT_seiten_entfernen_liste_20261230.md, freigegeben inkl. drei weiterer Seiten).

Eine zentrale Liste: Adresse -> Ziel der Weiterleitung (gleiche Sprache). build.py, sprachseiten.py, branche_neu.py und
die Sitemap-Erzeugung überspringen diese Seiten und schreiben an ihrer Stelle nur eine kurze Weiterleitung
(meta refresh 0, rel=canonical aufs Ziel, noindex). GitHub Pages kennt keine Server-Weiterleitung (301).
Die Quelltexte bleiben in den JSON-Dateien stehen (nichts gelöscht); eine Kopie der zuletzt erzeugten Seiten und
der Quell-Einträge liegt unter archiv/gesundheit_20261230/ (in _config.yml ausgeschlossen).
Zurück: Eintrag hier streichen und python3 build.py.
"""
import html

DOMAIN = "https://meyssens.ch"

PRODUKTE = ("online-terminanfrage-zahnarztpraxis", "laborauftrag-zahnarztpraxis", "praxis-textbausteine", "arbeitszeit-pflege",
            "besichtigung-pflegeheim", "terminerinnerung-recall-zahnarztpraxis", "online-terminanfrage-arztpraxis",
            "mahnentwurf-arztpraxis", "dienstplan-material-arztpraxis", "abrechnung-vorpruefung")
BRANCHEN = ("arztpraxen", "physiotherapie", "zahnarztpraxen", "pflegeheime-spitex")
RATGEBER = ("spitex-abrechnung-2026", "arbeitszeiterfassung-pflege", "datenschutz-pflege", "pflegeheim-eintritt",
            "praxistelefon-entlasten", "arztrechnung-mahnen", "laborauftrag-zahnarzt", "recall-zahnarztpraxis",
            "kostenvoranschlag-zahnarzt", "patientenformular-datenschutz", "terminerinnerung-sms-datenschutz")
SPRACHEN = ("fr", "it", "en")

# Adresse -> Ziel. Branchenseiten -> Branchenübersicht derselben Sprache, Produktseiten -> /automatisierung/, Ratgeber -> /ratgeber/.
# /fr/ /it/ /en/ haben (Stand 30.12.2026) keine eigene Branchenübersicht /xx/branchen/: Ziel ist der Abschnitt «Branchen» der
# Startseite derselben Sprache (/xx/#branchen). Entsteht /xx/branchen/, hier das Ziel ändern (eine Zeile).
ENTFERNT = {}
ENTFERNT.update({"/produkte/%s/" % s: "/automatisierung/" for s in PRODUKTE})
ENTFERNT.update({"/branchen/%s/" % s: "/branchen/" for s in BRANCHEN})
ENTFERNT.update({"/ratgeber/%s/" % s: "/ratgeber/" for s in RATGEBER})
ENTFERNT.update({"/%s/branchen/%s/" % (l, s): "/%s/#branchen" % l for l in SPRACHEN for s in BRANCHEN})
assert len(ENTFERNT) == 37

TEXT = {"de": ("Diese Seite gibt es nicht mehr", "Weiter"), "fr": ("Cette page n'existe plus", "Continuer"),
        "it": ("Questa pagina non esiste più", "Continua"), "en": ("This page no longer exists", "Continue")}
LANG = {"de": "de-CH", "fr": "fr-CH", "it": "it-CH", "en": "en"}


def entfernt(pfad):
    """True für eine entfernte Adresse (mit oder ohne Domain, Anker oder Parameter)."""
    p = pfad.split("#")[0].split("?")[0]
    if p.startswith(DOMAIN):
        p = p[len(DOMAIN):]
    return p in ENTFERNT


def sprache(pfad):
    teil = pfad.strip("/").split("/")[0]
    return teil if teil in SPRACHEN else "de"


def weiterleitung(pfad):
    """Ganze Weiterleitungsseite: nur meta refresh, canonical aufs Ziel, noindex und ein Link für Geräte ohne refresh."""
    ziel = ENTFERNT[pfad]
    l = sprache(pfad)
    kanonisch = ziel.split("#")[0]
    titel, weiter = TEXT[l]
    z = html.escape(ziel)
    return ('<!DOCTYPE html>\n<html lang="%s">\n<head>\n<meta charset="utf-8">\n<title>%s</title>\n'
            '<meta name="robots" content="noindex, follow">\n<link rel="canonical" href="%s%s">\n'
            '<meta http-equiv="refresh" content="0; url=%s">\n</head>\n<body>\n<p><a href="%s">%s</a></p>\n</body>\n</html>\n'
            % (LANG[l], html.escape(titel, quote=False), DOMAIN, html.escape(kanonisch), z, z, html.escape(weiter, quote=False)))


def ist_weiterleitung(text):
    return 'http-equiv="refresh" content="0; url=' in text and 'name="robots" content="noindex' in text


def schreibe_weiterleitungen(root, sprachen=None):
    """Weiterleitungen schreiben (sprachen=None: alle 37; sonst nur Adressen dieser Sprachen). Gibt die Pfade zurück."""
    geschrieben = []
    for pfad in sorted(ENTFERNT):
        if sprachen is not None and sprache(pfad) not in sprachen:
            continue
        datei = root / pfad.strip("/") / "index.html"
        datei.parent.mkdir(parents=True, exist_ok=True)
        inhalt = weiterleitung(pfad)
        if not datei.is_file() or datei.read_text(encoding="utf-8") != inhalt:
            datei.write_text(inhalt, encoding="utf-8")
        geschrieben.append(pfad)
    return geschrieben
