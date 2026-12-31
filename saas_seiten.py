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
APP_HINWEIS = ("Die App app.meyssens.ch ist noch nicht in Betrieb. Diese Seite beschreibt den geplanten Ablauf.")
# Vor dem Livegang (E-84): Fassung geprüft und gegengelesen, aber noch nicht in Kraft. Nie «anwaltlich geprüft».
ENTWURF_HINWEIS = "Noch nicht in Kraft. Diese Fassung gilt ab dem Start der Bestellungen auf app.meyssens.ch."

# --- Hilfe ---------------------------------------------------------------------------------------------------------
# Jede Unterseite: (slug, Name, Titel, Beschreibung, H1, Lead, Abschnitte [(H2, [Absätze] | {"liste": [...]})])
HILFE = [
    ("konto", "Konto und Anmeldung", "Hilfe: Konto und Anmeldung | Meyssens",
     "Anmeldung ohne Passwort per Link aus dem Mail, Sitzungsdauer und Rollen im Konto. Hilfe zum Meyssens-Konto lesen.",
     "Konto und Anmeldung",
     "Sie melden sich ohne Passwort an: Die App schickt Ihnen einen Link per Mail.",
     [("Anmelden per Mail-Link", [
         "Für ein neues Konto geben Sie Ihre Mailadresse und den Namen Ihres Betriebs oder Ihrer Gemeinde an. "
         "Sie erhalten einen Bestätigungslink per Mail; er gilt 30 Minuten.",
         "Auch später melden Sie sich mit Ihrer Mailadresse an und erhalten jedes Mal einen Link. Passwörter gibt es keine."]),
      ("Wie lange Sie angemeldet bleiben", [
         "Die Sitzung endet nach 14 Tagen, bei 7 Tagen ohne Nutzung schon früher. Danach melden Sie sich wieder per Link an. "
         "Abmelden können Sie sich jederzeit im Konto."]),
      ("Rollen im Konto", {"liste": [
         "Inhaberin oder Inhaber: darf bezahlen, kündigen und Daten exportieren.",
         "Mitarbeit: arbeitet mit den Paketen, darf aber nicht bezahlen, kündigen oder exportieren.",
         "Weitere Personen laden Sie per Einladung in Ihr Konto ein."]})]),
    ("zahlung", "Zahlung", "Hilfe: Zahlung auf Rechnung mit QR-Zahlteil | Meyssens",
     "Zahlung auf Rechnung mit QR-Zahlteil: erste Rechnung in 10 Tagen, weitere in 30 Tagen; Einrichtung, Erinnerung und Pause. Hilfe lesen.",
     "Zahlung",
     "Sie bezahlen auf Rechnung mit QR-Zahlteil im Voraus: Unternehmen monatlich oder jährlich, Gemeinden jährlich.",
     [("Rechnung mit QR-Zahlteil", {"liste": [
         "Unternehmen: Die erste Rechnung ist in 10 Tagen zahlbar. Die Einrichtung beginnt mit dem Zahlungseingang.",
         "Danach erhalten Unternehmen zu Beginn jeder Periode eine Rechnung per Mail, monatlich oder als Jahresrechnung, zahlbar in 30 Tagen.",
         "Gemeinden zahlen nur per Jahresrechnung, zahlbar in 30 Tagen; ein Monatsabo gibt es für Gemeinden nicht. Die Einrichtung beginnt mit der Bestellung.",
         "Bezahlen Sie mit dem QR-Zahlteil im E-Banking. Die Rechnungsnummer in der Mitteilung ordnet Ihre Zahlung automatisch zu."]}),
      ("Wenn die erste Rechnung offen bleibt (Unternehmen)", {"liste": [
         "5 Tage nach Fälligkeit: freundliche Erinnerung per Mail.",
         "Ohne Zahlung verfällt die Bestellung danach ohne Kosten. Sie erhalten eine Mitteilung per Mail."]}),
      ("Wenn eine spätere Rechnung offen bleibt", {"liste": [
         "7 Tage nach Fälligkeit: freundliche Erinnerung per Mail.",
         "Nach 14 Tagen: Mahnung mit dem Datum, ab dem Ihr Konto pausiert wird.",
         "Nach 23 Tagen: Vorankündigung der Pause.",
         "Nach 30 Tagen: Pause. Ihre Daten sind dann nur lesbar, der Datenexport bleibt möglich. Mit dem Zahlungseingang läuft alles sofort weiter."]}),
      ("Monat oder Jahr", [
         "Unternehmen wählen monatliche oder jährliche Zahlung. Bei jährlicher Zahlung bezahlen Sie 12 Monate zum Preis von 10. "
         "Ein Wechsel der Zahlweise gilt ab der nächsten Periode. Gemeinden zahlen immer jährlich. Die Preise stehen unter <a href=\"/preise/\">Preise</a>."]),
      ("Wann die Pakete starten", [
         "Unternehmen: Die Pakete starten, sobald die Zahlung der ersten Rechnung eingegangen ist. Gemeinden: Die Einrichtung beginnt mit der Bestellung. "
         "Danach führt Sie das Konto durch die Einrichtung."]),
      ("Mehr oder weniger bestellen", {"liste": [
         "Mehr: gilt sofort und wird für den Rest der laufenden Periode anteilig verrechnet.",
         "Weniger: gilt ab der nächsten Periode."]})]),
    ("kuendigung", "Kündigung", "Hilfe: Abo kündigen | Meyssens",
     "Kündigung im Konto auf Ende der laufenden Abrechnungsperiode, Rückgängig machen und was danach mit den Daten geschieht. Hilfe lesen.",
     "Kündigung",
     "Sie kündigen im Konto. Das Abo läuft bis zum Ende der laufenden Abrechnungsperiode (Monat oder Jahr).",
     [("So kündigen Sie", [
         "Die Inhaberin oder der Inhaber kündigt direkt im Konto; ein Grund ist freiwillig. Das Abo endet auf Ende der laufenden "
         "Abrechnungsperiode (Monat oder Jahr). Gemeinden haben immer ein Jahresabo; es ist auf Ende des laufenden Abrechnungsjahres kündbar."]),
      ("Kündigung rückgängig machen", [
         "Bis zum Ende der laufenden Abrechnungsperiode können Sie die Kündigung im Konto zurücknehmen; das Abo läuft dann weiter."]),
      ("Nach dem Ende", [
         "Nach dem Ende können Sie Ihre Daten noch 30 Tage exportieren (siehe <a href=\"/hilfe/export/\">Export</a>). "
         "Danach werden sie gelöscht. Belege der Buchhaltung bewahren wir nach Gesetz 10 Jahre auf."])]),
    ("export", "Export", "Hilfe: Daten exportieren | Meyssens",
     "Daten als ZIP mit JSON und CSV exportieren, Link 7 Tage gültig, bis 30 Tage nach Abo-Ende. Hilfe zum Export lesen.",
     "Daten exportieren",
     "Ihre Daten gehören Ihnen. Sie können sie jederzeit selbst exportieren.",
     [("Was der Export enthält", [
         "Sie erhalten eine ZIP-Datei mit je einer JSON- und einer CSV-Datei pro Tabelle und einer Datei LIESMICH.txt mit "
         "Erklärungen. Bei Gemeinden ist der Export der Beteiligungsplattform enthalten."]),
      ("So geht es", {"liste": [
         "Die Inhaberin oder der Inhaber fordert den Export im Konto an.",
         "Sobald er bereit ist, erscheint ein Download-Link. Er gilt 7 Tage und nur für angemeldete Inhaberinnen und Inhaber."]}),
      ("Nach einer Kündigung", [
         "Der Export bleibt bis 30 Tage nach dem Ende des Abos möglich. Danach werden die Daten gelöscht."])]),
    ("postfach", "Postfach verbinden", "Hilfe: Postfach verbinden | Meyssens",
     "Postfach per IMAP und SMTP mit App-Passwort verbinden, Verbindung jederzeit trennen. Anleitung lesen.",
     "Postfach verbinden",
     "Pakete wie Anfragen oder Offerten nachfassen brauchen Zugriff auf Ihr Postfach. Sie verbinden es im Konto.",
     [("IMAP mit App-Passwort", [
         "Für Infomaniak, Hostpoint, Bluewin, Gmail und andere verbinden Sie das Postfach per IMAP und SMTP mit einem "
         "App-Passwort, das Sie bei Ihrem Anbieter erstellen. Nachrichten werden als Entwurf vorbereitet; gesendet wird "
         "erst, wenn Sie freigeben."]),
      ("Kommt als Nächstes", [
         "Kommt als Nächstes (in Vorbereitung): Postfach über Microsoft 365."]),
      ("Verbindung trennen", [
         "Sie können eine Verbindung jederzeit im Konto trennen. Der Zugang wird sofort gelöscht und, wo der Anbieter es "
         "erlaubt, auch dort widerrufen. Zugangsdaten speichern wir nur verschlüsselt."])]),
    # Block 1 (web, 28.12.2026, geprüft von zus; Kern-Stand 0320 aktiv seit 29.12., SAAS_ABMELDUNG/SAAS_TEXTVORLAGEN an)
    ("pakete", "Pakete im Betrieb", "Hilfe: Pakete im Betrieb | Meyssens",
     "Rechnungen mit PDF, Offerten nachfassen, eigene Textvorlagen und die Abmeldung von Erinnerungen: so arbeiten die Pakete. Anleitung lesen.",
     "Pakete im Betrieb",
     "Rechnungen mit PDF, Nachfassen bei Offerten, eigene Textvorlagen und die Abmeldung von Erinnerungen.",
     [("Rechnungen, Erinnerungen und Mahnungen", [
         "Rechnungen, Erinnerungen und Mahnungen gehen mit PDF und, bei Rechnungen in CHF, QR-Zahlteil über Ihr Postfach hinaus. "
         "Bei Rechnungen aus «Rechnungen schreiben» hängt an Erinnerung und Mahnung zusätzlich die Originalrechnung. "
         "Fehlt ein PDF, geht die Mail nicht hinaus. Sie finden den Entwurf dann unter «Entwürfe» im Abschnitt «Nicht versendet» mit dem Grund."]),
      ("Offerten nachfassen", [
         "Nachgefasst wird höchstens zweimal, standardmässig nach 7 und 14 Tagen; die Tage ändern Sie in den Einstellungen. "
         "Antwortet die Person, hört das Nachfassen auf, auch wenn Sie einen Entwurf schon freigegeben haben."]),
      ("Textvorlagen für Anfragen", [
         "Im Konto unter «Textvorlagen» übernehmen Sie fünf Vorlagen Ihrer Branche und passen sie an. "
         "Platzhalter: {name}, {datum}, {anliegen}, {absender}, {telefon} und {terminlink} (Ihr eigener Link zur Terminbuchung, "
         "falls Sie einen hinterlegt haben). Stellen in eckigen Klammern, etwa [Preis ergänzen], müssen Sie vor der Freigabe ersetzen. "
         "Für jede Anfrage wählen wir eine Vorlage nach Stichworten vor; im Entwurf können Sie eine andere wählen."]),
      ("Abmeldung von Erinnerungen", [
         "Jede Erinnerung hat unten einen Abmeldelink. Wer sich abmeldet, erhält keine Erinnerungen mehr, auch nicht aus schon "
         "freigegebenen Entwürfen. Eine telefonische Abmeldung tragen Sie im Konto unter «Abmeldungen» selbst ein. Wieder aufnehmen dürfen Sie eine "
         "Person nur auf ihren ausdrücklichen Wunsch."])]),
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
    teile = []
    for i, (h2, rumpf) in enumerate(abschnitte):
        if isinstance(rumpf, dict):
            innen = "    <ul>\n%s\n    </ul>\n" % "\n".join("      <li>%s</li>" % x for x in rumpf["liste"])
        else:
            innen = "".join("    <p>%s</p>\n" % x for x in rumpf)
        teile.append('<section id="h%d"%s>\n  <div class="artikel-text r">\n    <h2>%s</h2>\n%s  </div>\n</section>\n'
                     % (i + 1, ' class="flaeche"' if i % 2 else "", html.escape(h2), innen))
    teile.append('<section id="support">\n  <div class="artikel-text r">\n    <h2>Support</h2>\n'
                 '    <p>Fragen beantworten wir per Mail: <a href="mailto:%s">%s</a>. '
                 'Zurück zur <a href="/hilfe/">Hilfe-Übersicht</a>.</p>\n%s  </div>\n</section>\n' % (KONTAKT, KONTAKT, support_liste()))
    return "".join(teile)


def erzeuge(gemeinsam, vorlage_seite, h):
    START, DOMAIN = h["START"], h["DOMAIN"]
    pfade = []

    def seite(stufen, titel, beschreibung, chip, h1, lead, inhalt):
        pfad = stufen[-1][1]
        url = DOMAIN + pfad
        kopf, seitenld = h["seitenkopf"](stufen, titel, datum=STAND)
        werte = dict(gemeinsam, **kopf, **{
            "titel": html.escape(titel), "beschreibung": html.escape(beschreibung), "url": url,
            "seo_kopf": NOINDEX + h["seo_kopf"](url), "chip": html.escape(chip), "h1": h["h1_html"](h1),
            "lead": html.escape(lead), "inhalt": inhalt, "kurzantwort": "", "ld": h["ld"](*seitenld)})
        h["schreibe"](pfad.strip("/") + "/index.html", h["fuelle"](vorlage_seite, werte))
        pfade.append(pfad)

    hilfe = ("Hilfe", "/hilfe/")
    kacheln = "\n".join(
        '    <a class="feat tile" href="/hilfe/%s/">\n      <h3>%s</h3>\n      <p>%s</p>\n      <span class="way-go">Zur Hilfe %s</span>\n    </a>'
        % (slug, html.escape(name), html.escape(lead), h["PFEIL"]) for slug, name, _, _, _, lead, _ in HILFE)
    seite((START, hilfe), "Hilfe zum Konto bei Meyssens | Meyssens",
          "Hilfe zu Konto, Zahlung, Kündigung, Export, Postfach und Paketen in der App von Meyssens. Kurz und sachlich. Jetzt lesen.",
          "Hilfe", "Hilfe zur App", "Antworten zu Konto, Zahlung, Kündigung, Export, Postfach und den Paketen im Betrieb. " + APP_HINWEIS,
          '<section id="themen">\n  <div class="r">\n    <h2>Themen</h2>\n  </div>\n  <div class="feat-grid r">\n%s\n  </div>\n</section>\n'
          '<section id="support" class="flaeche">\n  <div class="artikel-text r">\n    <h2>Support</h2>\n'
          '    <p>Fragen beantworten wir per Mail: <a href="mailto:%s">%s</a>.</p>\n%s  </div>\n</section>\n' % (kacheln, KONTAKT, KONTAKT, support_liste()))
    for slug, name, titel, beschreibung, h1, lead, abschnitte in HILFE:
        seite((START, hilfe, (name, "/hilfe/%s/" % slug)), titel, beschreibung, "Hilfe", h1, lead + " " + APP_HINWEIS,
              _hilfe_inhalt(abschnitte))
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
