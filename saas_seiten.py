"""Hilfeseiten (/hilfe/ und Unterseiten) und Rechts-Entwürfe (/agb/, /datenschutz/, /avv/) für das SaaS (Branch saas-website).

Alle Seiten: noindex, nicht in Sitemap und llms.txt, gebaut mit vorlage_seite.html wie die Übersichtsseiten.
Hilfe: nur, was ~/ms/saas/SCHNITTSTELLEN.md belegt (Stand 07.12.2026); kein Serverstandort, keine Beträge.
Recht: Texte aus ~/ms/saas/recht/*_entwurf.md (Stand 07.12.2026), hier als Daten übernommen, damit der Build nicht von
~/ms abhängt. Weggelassen: Sätze und Angaben zum Serverstandort (AGB 7.2 erster Satz, AVV-Spalte «Ort» und «Region EU»,
Datenschutz «Schweiz»/«Region EU» bei den Dienstleistern) sowie interne Prüfnotizen für die Fachperson ([Fachperson: …]).
Aufruf in build.py main(): saas_seiten.erzeuge(gemeinsam, vorlage_seite, {...Helfer...}).
"""
import html
from pathlib import Path
import json
import re

KONTAKT = "support@meyssens.ch"


def _mwst_klausel():
    # Klausel für den Fall der MWST-Pflicht wörtlich aus dem Katalog (E-60)
    import katalog as KT
    return KT.MWST_KLAUSEL
STAND = "2026-12-07"
# Livegang-Schalter (saas_status.json, Entscheid Lionel 07.12.2026)
STATUS_SAAS = json.loads((Path(__file__).resolve().parent / "saas_status.json").read_text(encoding="utf-8"))
RECHT_ORDNER = Path.home() / "ms" / "saas" / "recht"
RECHT_DATEI = {"/agb/": "AGB", "/datenschutz/": "DATENSCHUTZ", "/avv/": "AVV"}
NOINDEX = '<meta name="robots" content="noindex, follow">\n'
APP_HINWEIS = ("Die App app.meyssens.ch ist noch nicht in Betrieb. Diese Seite beschreibt den geplanten Ablauf.")
ENTWURF_HINWEIS = ("Entwurf, nicht in Kraft. Dieser Text wird noch von einer Fachperson geprüft und gilt erst, "
                   "wenn er hier ohne diesen Hinweis steht. Stand 07.12.2026.")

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
         "Mitarbeit: arbeitet mit den Bausteinen, darf aber nicht bezahlen, kündigen oder exportieren.",
         "Weitere Personen laden Sie per Einladung in Ihr Konto ein."]})]),
    ("zahlung", "Zahlung", "Hilfe: Zahlung auf Rechnung mit QR-Zahlteil | Meyssens",
     "Zahlung auf Rechnung mit QR-Zahlteil: erste Rechnung in 10 Tagen, weitere in 30 Tagen; Einrichtung, Erinnerung und Pause. Hilfe lesen.",
     "Zahlung",
     "Sie bezahlen auf Rechnung mit QR-Zahlteil im Voraus: Unternehmen monatlich oder jährlich, Gemeinden jährlich.",
     [("Rechnung mit QR-Zahlteil", {"liste": [
         "Unternehmen: Die erste Rechnung ist in 10 Tagen zahlbar. Die Einrichtung beginnt mit dem Zahlungseingang.",
         "Danach erhalten Unternehmen zu Beginn jeder Periode eine Rechnung per Mail, monatlich oder als Jahresrechnung, zahlbar in 30 Tagen.",
         "Gemeinden zahlen nur per Jahresrechnung, zahlbar in 30 Tagen; ein Monatsabo gibt es für Gemeinden nicht. Die Einrichtung beginnt mit der Bestellung.",
         "Einrichtung innert 5 Werktagen ab Zahlungseingang bzw. Bestellung (Gemeinden).",
         "Bezahlen Sie mit dem QR-Zahlteil im E-Banking. Die Rechnungsnummer in der Mitteilung ordnet Ihre Zahlung automatisch zu."]}),
      ("Wenn die erste Rechnung offen bleibt (Unternehmen)", {"liste": [
         "5 Tage nach Fälligkeit: freundliche Erinnerung per Mail.",
         "21 Tage nach Fälligkeit verfällt die Bestellung ohne Kosten. Sie erhalten eine Mitteilung per Mail."]}),
      ("Wenn eine spätere Rechnung offen bleibt", {"liste": [
         "7 Tage nach Fälligkeit: freundliche Erinnerung per Mail.",
         "Nach 14 Tagen: Mahnung mit dem Datum, ab dem Ihr Konto pausiert wird.",
         "Nach 23 Tagen: Vorankündigung der Pause.",
         "Nach 30 Tagen: Pause. Ihre Daten sind dann nur lesbar, der Datenexport bleibt möglich. Mit dem Zahlungseingang läuft alles sofort weiter."]}),
      ("Monat oder Jahr", [
         "Unternehmen wählen monatliche oder jährliche Zahlung. Bei jährlicher Zahlung bezahlen Sie 12 Monate zum Preis von 10. "
         "Ein Wechsel der Zahlweise gilt ab der nächsten Periode. Gemeinden zahlen immer jährlich. Die Preise stehen unter <a href=\"/preise/\">Preise</a>."]),
      ("Wann die Bausteine starten", [
         "Unternehmen: Die Bausteine starten, sobald die Zahlung der ersten Rechnung eingegangen ist. Gemeinden: Die Einrichtung beginnt mit der Bestellung. "
         "Danach führt Sie das Konto durch die Einrichtung."]),
      ("Mehr oder weniger bestellen", {"liste": [
         "Mehr: gilt sofort und wird für den Rest der laufenden Periode anteilig verrechnet.",
         "Weniger: gilt ab der nächsten Periode."]})]),
    ("kuendigung", "Kündigung", "Hilfe: Abo kündigen | Meyssens",
     "Kündigung im Konto auf Ende der bezahlten Periode, Rückgängig machen und was danach mit den Daten geschieht. Hilfe lesen.",
     "Kündigung",
     "Sie kündigen im Konto. Das Abo läuft bis zum Ende der bezahlten Periode.",
     [("So kündigen Sie", [
         "Die Inhaberin oder der Inhaber kündigt direkt im Konto; ein Grund ist freiwillig. Das Monatsabo endet am Ende des "
         "bezahlten Monats, das Jahresabo am Ende des bezahlten Jahres. Gemeinden haben immer ein Jahresabo; es ist auf Ende des bezahlten Jahres kündbar."]),
      ("Kündigung rückgängig machen", [
         "Bis zum Ende der bezahlten Periode können Sie die Kündigung im Konto zurücknehmen; das Abo läuft dann weiter."]),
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
     "Postfach über Microsoft 365 oder per IMAP mit App-Passwort verbinden, Verbindung jederzeit trennen. Anleitung lesen.",
     "Postfach verbinden",
     "Bausteine wie Anfragen oder der Mail-Assistent brauchen Zugriff auf Ihr Postfach. Sie verbinden es im Konto.",
     [("Microsoft 365", [
         "Sie melden sich bei Microsoft an und erlauben den Zugriff. Standard sind Entwürfe: Nachrichten werden als Entwurf "
         "vorbereitet und nicht gesendet. Senden ohne Freigabe gibt es nur, wenn Sie es ausdrücklich einschalten."]),
      ("Andere Anbieter: IMAP mit App-Passwort", [
         "Für Infomaniak, Hostpoint, Bluewin und andere verbinden Sie das Postfach per IMAP und SMTP mit einem App-Passwort, "
         "das Sie bei Ihrem Anbieter erstellen. Gmail verbinden Sie in der ersten Version ebenfalls so, mit einem App-Passwort."]),
      ("Verbindung trennen", [
         "Sie können eine Verbindung jederzeit im Konto trennen. Der Zugang wird sofort gelöscht und, wo der Anbieter es "
         "erlaubt, auch dort widerrufen. Zugangsdaten speichern wir nur verschlüsselt."])]),
]

# --- Rechts-Entwürfe (Markdown, bereinigt) -------------------------------------------------------------------------
AGB_MD = """## 1. Anbieter und Geltung

1.1 **Anbieter** ist Meyssens, Lionel Nickelsen, Turnhallenstrasse 13, 4460 Gelterkinden, Schweiz, lionel@meyssens.ch («Meyssens»).

1.2 Diese AGB gelten für alle Abos von Meyssens: Bausteine für Unternehmen und Beteiligungsplattformen für Gemeinden. Kundinnen und Kunden sind Unternehmen, Organisationen und Gemeinwesen, nicht Konsumentinnen und Konsumenten.

1.3 Abweichende Bedingungen der Kundschaft gelten nur, wenn Meyssens sie schriftlich annimmt.

## 2. Vertragsschluss

2.1 Der Vertrag entsteht mit der Bestellung im Konto unter app.meyssens.ch («Kostenpflichtig bestellen») und der Bestätigung der ersten Zahlung.

2.2 Leistungsumfang, Staffeln und Preise ergeben sich aus der Bestellung und dem bei Bestellung gültigen Preiskatalog.

## 3. Leistungen

3.1 **Unternehmen:** Meyssens stellt die gewählten Bausteine als Software über das Internet bereit. Erinnerungen, Mahnungen, Antworten und Newsletter entstehen als Entwurf und werden erst nach Freigabe durch die Kundschaft versandt, ausser die Kundschaft schaltet den automatischen Versand ausdrücklich ein.

3.2 **Gemeinden:** Meyssens betreibt eine Beteiligungsplattform auf Basis der Open-Source-Software Decidim. Inhalt, Moderation und Verfahren verantwortet die Gemeinde.

3.3 **Verfügbarkeit:** Meyssens bemüht sich um eine Verfügbarkeit von 99 % im Monatsmittel, ohne angekündigte Wartungsfenster.

3.4 **Support:** Antwort per Mail an support@meyssens.ch innert 1 Werktag, persönlicher Ansprechpartner, Einrichtung innert 5 Werktagen. Gespräche per Video oder Telefon ab 5. Januar 2027 nach Vereinbarung.

## 4. Pflichten der Kundschaft

4.1 Die Kundschaft hält ihre Zugangsdaten geheim und verbindet nur Postfächer und Datenbestände, über die sie verfügen darf.

4.2 Die Kundschaft prüft Entwürfe vor der Freigabe und ist für den Inhalt versandter Nachrichten verantwortlich. Das gilt auch für die Rechtmässigkeit von Mahnungen und Newslettern, etwa die Einwilligung nach Art. 3 Abs. 1 lit. o UWG.

4.3 Rechtswidrige Inhalte sowie Massenwerbung ohne Einwilligung sind verboten.

## 5. Preise und Zahlung

5.1 Die Preise sind Endpreise in CHF pro Monat (bei Jahreszahlung pro Jahr). Meyssens ist nicht MWST-pflichtig; es wird keine MWST verrechnet. Eine Einrichtungsgebühr fällt nur an, wenn «Einrichtung durch uns» bestellt wird.

5.1a {mwst_klausel} Meyssens kündigt dies mindestens 30 Tage im Voraus per Mail an; die Kundschaft kann bis zum Inkrafttreten auf Ende der bezahlten Periode kündigen.

5.2 Die Zahlung erfolgt im Voraus per Karte oder auf Rechnung mit QR-Code, zahlbar innert 30 Tagen.

5.3 **Erweiterungen** gelten sofort und werden anteilig verrechnet. **Reduktionen** gelten ab der nächsten Periode.

5.4 **Zahlungsverzug:** Ist eine Zahlung 14 Tage nach Fälligkeit offen, darf Meyssens den Dienst auf «nur lesen» setzen; der Datenexport bleibt möglich.

## 6. Laufzeit und Kündigung

6.1 Das Abo läuft unbefristet. Beide Seiten können es jederzeit auf das Ende der laufenden, bezahlten Monatsperiode kündigen, die Kundschaft direkt im Konto.

6.2 Nach Vertragsende kann die Kundschaft ihre Daten noch 30 Tage exportieren. Danach löscht Meyssens die Daten. Ausgenommen sind Buchungsbelege, die nach Gesetz aufzubewahren sind (Art. 958f OR). Gesicherte Kopien werden spätestens mit Ablauf der Backup-Aufbewahrung von höchstens 12 Monaten gelöscht.

6.3 Das Recht zur fristlosen Kündigung aus wichtigem Grund bleibt vorbehalten.

## 7. Daten und Datenschutz

7.1 Die Daten gehören der Kundschaft. Meyssens bearbeitet Personendaten der Kundschaft nur als Auftragsbearbeiterin nach der Vereinbarung über die Auftragsbearbeitung (AVV), die Bestandteil dieser AGB ist.

7.2 Die Unterauftragsbearbeiter sind in der AVV aufgeführt.

## 8. Rechte an der Software

8.1 Die Kundschaft erhält für die Dauer des Abos ein nicht übertragbares Nutzungsrecht.

8.2 Decidim untersteht der AGPL-3.0. Der Quellcode und eigene Änderungen daran sind öffentlich verfügbar; die Adresse folgt.

## 9. Haftung

9.1 Meyssens haftet für Schäden aus Vorsatz und grober Fahrlässigkeit. Die Haftung für leichte Fahrlässigkeit wird im gesetzlich zulässigen Rahmen auf die in den letzten 12 Monaten bezahlten Abobeträge begrenzt. Ausgeschlossen ist die Haftung für indirekte Schäden und entgangenen Gewinn.

9.2 Für Inhalte und Versand freigegebener Entwürfe haftet die Kundschaft.

## 10. Höhere Gewalt

Bei Ereignissen ausserhalb des Einflussbereichs von Meyssens ruhen die Leistungspflichten für die Dauer des Ereignisses.

## 11. Vertraulichkeit

Beide Seiten behandeln nicht öffentliche Informationen der anderen Seite vertraulich, auch nach Vertragsende.

## 12. Änderungen der AGB und Preise

12.1 Meyssens kündigt Änderungen mindestens 60 Tage im Voraus per Mail an. Die Kundschaft kann bis zum Inkrafttreten ohne Kosten kündigen.

12.2 Für Gemeinden gelten Änderungen nur mit ihrer Zustimmung; ohne Zustimmung gelten die bisherigen Bedingungen bis zum Ende des Abos.

## 13. Recht und Gerichtsstand

Es gilt Schweizer Recht unter Ausschluss des UN-Kaufrechts. Gerichtsstand ist Liestal, für Gemeinden deren Sitz, wenn zwingend.
"""

DATENSCHUTZ_MD = """Diese Erklärung gilt für das Kundenkonto und die Bestellung unter app.meyssens.ch (Grundlage: Art. 19 DSG). Für die Bearbeitung von Daten der Kundinnen und Kunden unserer Kundschaft gilt die Vereinbarung über die Auftragsbearbeitung (AVV). Die Plattformen der Gemeinden brauchen je eine eigene Erklärung der Gemeinde.

## Verantwortlich

Meyssens, Lionel Nickelsen, Turnhallenstrasse 13, 4460 Gelterkinden, Schweiz, lionel@meyssens.ch

## Welche Daten wir bearbeiten

- **Konto:** Mailadresse, Name des Betriebs oder der Gemeinde, Rolle. Wir speichern kein Passwort; die Anmeldung läuft über einen Link.
- **Bestellung und Abo:** gewählte Bausteine, Beträge, Zahlungsstatus. Kartendaten erhält nur Stripe, nicht wir.
- **Technisch:** IP-Adresse für die Missbrauchsabwehr (Anfragelimits). Sitzungscookie `ms_sitzung`, technisch nötig; keine Werbe- und keine Tracking-Cookies.
- **Support:** Inhalt Ihrer Mails an support@meyssens.ch.

## Zwecke

Vertrag erfüllen, Zahlungen abwickeln, Sicherheit, gesetzliche Aufbewahrung (Art. 958f OR).

## Empfänger

- **Dienstleister:** Stripe (Zahlung), cloudscale (Server), Hostpoint (Mailversand), Google Cloud (Testbetrieb und KI).
- **Ausland:** Bekanntgabe nur in Länder mit angemessenem Schutz nach Anhang 1 DSV oder mit Garantien nach Art. 16 Abs. 2 DSG.

## Aufbewahrung

- **Konto:** bis 30 Tage nach Abo-Ende.
- **Buchungsbelege:** 10 Jahre.
- **Logs:** höchstens 90 Tage.
- **Backups:** höchstens 12 Monate.

## Ihre Rechte

Auskunft, Berichtigung, Löschung, Herausgabe (Export im Konto), Widerspruch. Anfrage an lionel@meyssens.ch. Beschwerde beim EDÖB.

## Änderungen

Aktuelle Fassung unter meyssens.ch/datenschutz/.
"""

AVV_MD = """Grundlage: Art. 9 DSG.

## 1. Gegenstand

Meyssens (Auftragsbearbeiterin) bearbeitet Personendaten im Auftrag der Kundschaft (Verantwortliche), und zwar nur für den Betrieb der bestellten Bausteine oder der Beteiligungsplattform.

## 2. Art der Daten und betroffene Personen

| Baustein | Daten | Betroffene |
|---|---|---|
| Mahnwesen, Wartung, Newsletter | Name, Adresse, Mail, Telefon, Rechnungs- und Fahrzeug- oder Anlagedaten, Zahlungseingänge | Kundinnen und Kunden der Kundschaft |
| Anfragen, Mail-Assistent | Inhalte von Mails im verbundenen Postfach, Absender | Personen, die der Kundschaft schreiben |
| Chatbot | Chatverläufe | Besucherinnen und Besucher der Website |
| Beteiligungsplattform | Konto, Beiträge, Kommentare, Abstimmungen | Teilnehmende |

## 3. Weisungen

- **Weisungen:** Meyssens bearbeitet die Daten nur nach dokumentierter Weisung der Kundschaft. Als Weisung gelten die Einstellungen im Konto.
- **Kein eigener Zweck:** Meyssens nutzt die Daten nicht für eigene Zwecke und nicht zum Training von KI-Modellen.

## 4. Unterauftragsbearbeiter

| Anbieter | Zweck |
|---|---|
| cloudscale AG | Server, Sicherungen |
| Google Cloud (bis Januar 2027 Server; Vertex AI) | Testbetrieb; KI-Entwürfe |
| Stripe Payments Europe Ltd. | Zahlungen (nur Daten der Kundschaft selbst, nicht ihrer Kundinnen und Kunden) |
| Hostpoint AG | Versand von Systemmails |

Neue Unterauftragsbearbeiter kündigt Meyssens 30 Tage im Voraus an. Die Kundschaft kann widersprechen und kündigen.

## 5. Datensicherheit (Art. 8 DSG)

- **Trennung:** Mandantentrennung in der Datenbank (Row-Level-Security).
- **Verschlüsselung:** Zugangsdaten mit eigenem Schlüssel pro Mandant (AES-256), Transport per TLS, Backups mit gpg.
- **Zugriffe:** Anmeldung per Einmallink, Verwaltung mit zweitem Faktor, Protokollierung jedes Verwaltungszugriffs.
- **Sparsamkeit:** Mailinhalte werden höchstens 90 Tage aufbewahrt, Logs ohne Personendaten.
- **Backups:** Täglich, verschlüsselt, an einem zweiten Standort; Wiederherstellung wird wöchentlich geprüft.

## 6. Unterstützungspflichten

Meyssens unterstützt die Kundschaft bei Auskunftsbegehren, Berichtigung, Löschung und Herausgabe. Den Export kann die Kundschaft selbst im Konto auslösen.

## 7. Verletzungen der Datensicherheit

Meyssens meldet Verletzungen der Datensicherheit der Kundschaft so rasch wie möglich, spätestens innert 48 Stunden nach Kenntnis (Art. 24 Abs. 3 DSG).

## 8. Ende des Auftrags

Daten werden nach Vertragsende 30 Tage zum Export bereitgehalten und dann gelöscht. Backups werden spätestens nach 12 Monaten überschrieben.

## 9. Kontrolle

Die Kundschaft kann Auskunft über die Massnahmen verlangen. Prüfungen vor Ort nach Absprache und auf eigene Kosten.
"""

# Entwürfe von web (~/ms/saas/recht/<NAME>_entwurf.md) sind die Quelle der Rechtsseiten (E-70: Fassung «nur Rechnung»).
# Bereinigt um Titel, Hinweis-Kasten, Notizen in eckigen Klammern und Standortangaben; fehlt eine Datei, gilt die Kopie oben.
RECHT_EINLEITUNG = {"DATENSCHUTZ": DATENSCHUTZ_MD.split("\n\n", 1)[0], "AVV": "Grundlage: Art. 9 DSG."}
ORT_INTERN = re.compile(r"Rechenzentrum|Zürich|europe-west|Region EU|Hosting|cloudscale|Stripe|TWINT|Karte", re.I)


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


def aus_entwurf(name, ersatz):
    quelle = RECHT_ORDNER / ("%s_entwurf.md" % name)
    if not quelle.exists():
        # Ersatzkopie nur, wenn sie keine Standort- oder Zahlart-Wörter enthält (sonst Abbruch statt veralteter Text)
        treffer = ORT_INTERN.search(ersatz)
        if treffer:
            raise SystemExit("%s fehlt, und die Ersatzkopie enthält «%s»" % (quelle, treffer.group(0)))
        return ersatz
    md = quelle.read_text(encoding="utf-8")
    md = re.sub(r"^# .*\n", "", md, count=1)
    md = re.sub(r"^>.*\n", "", md, flags=re.M)
    md = md.replace("öffentlich verfügbar unter [URL – festlegen]", "öffentlich verfügbar; die Adresse folgt")
    md = re.sub(r"[ \t]*\[[^\]\n]*\]", "", md)
    md = _ohne_spalte(md, "Ort")
    md = re.sub(r"(^- [^\n]*?)\n((?:  - [^\n]*\n?)+)",
                lambda m: m.group(1) + " " + ", ".join(z.strip()[2:] for z in m.group(2).strip("\n").split("\n")) + ("\n" if m.group(2).endswith("\n") else ""),
                md, flags=re.M)
    md = re.sub(r"\n{3,}", "\n\n", md).strip() + "\n"
    if name in RECHT_EINLEITUNG:
        md = RECHT_EINLEITUNG[name] + "\n\n" + md
    treffer = ORT_INTERN.search(md)
    if treffer:
        raise SystemExit("%s: «%s» darf nicht auf die Website (Standort/Zahlart, E-52/E-70)" % (quelle, treffer.group(0)))
    return md


AGB_MD = aus_entwurf("AGB", AGB_MD)
DATENSCHUTZ_MD = aus_entwurf("DATENSCHUTZ", DATENSCHUTZ_MD)
AVV_MD = aus_entwurf("AVV", AVV_MD)

RECHT = [
    ("/agb/", "AGB (Entwurf)", "AGB (Entwurf, nicht in Kraft) | Meyssens",
     "Entwurf der Allgemeinen Geschäftsbedingungen für die Abos von Meyssens, noch nicht in Kraft. Entwurf lesen.",
     "Allgemeine Geschäftsbedingungen (Entwurf)", AGB_MD),
    ("/datenschutz/", "Datenschutz App (Entwurf)", "Datenschutz App (Entwurf, nicht in Kraft) | Meyssens",
     "Entwurf der Datenschutzerklärung für Konto und Bestellung unter app.meyssens.ch, noch nicht in Kraft. Entwurf lesen.",
     "Datenschutzerklärung für app.meyssens.ch (Entwurf)", DATENSCHUTZ_MD),
    ("/avv/", "AVV (Entwurf)", "AVV (Entwurf, nicht in Kraft) | Meyssens",
     "Entwurf der Vereinbarung über die Auftragsbearbeitung (AVV) für die Abos von Meyssens, noch nicht in Kraft. Entwurf lesen.",
     "Vereinbarung über die Auftragsbearbeitung (Entwurf)", AVV_MD),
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
          "Hilfe zu Konto, Zahlung, Kündigung, Export und Postfach in der App von Meyssens. Kurz und sachlich. Jetzt lesen.",
          "Hilfe", "Hilfe zur App", "Antworten zu Konto, Zahlung, Kündigung, Export und Postfach. " + APP_HINWEIS,
          '<section id="themen">\n  <div class="r">\n    <h2>Themen</h2>\n  </div>\n  <div class="feat-grid r">\n%s\n  </div>\n</section>\n'
          '<section id="support" class="flaeche">\n  <div class="artikel-text r">\n    <h2>Support</h2>\n'
          '    <p>Fragen beantworten wir per Mail: <a href="mailto:%s">%s</a>.</p>\n%s  </div>\n</section>\n' % (kacheln, KONTAKT, KONTAKT, support_liste()))
    for slug, name, titel, beschreibung, h1, lead, abschnitte in HILFE:
        seite((START, hilfe, (name, "/hilfe/%s/" % slug)), titel, beschreibung, "Hilfe", h1, lead + " " + APP_HINWEIS,
              _hilfe_inhalt(abschnitte))
    freigegeben = STATUS_SAAS["recht_freigegeben"]
    for pfad, name, titel, beschreibung, h1, md in RECHT:
        if freigegeben:
            # Freigegebene Fassung aus ~/ms/saas/recht/<NAME>.md (ohne «_entwurf»), sonst Abbruch
            quelle = RECHT_ORDNER / (RECHT_DATEI[pfad] + ".md")
            if not quelle.exists():
                raise SystemExit("saas_status.json: recht_freigegeben, aber %s fehlt" % quelle)
            md = quelle.read_text(encoding="utf-8")
            name, titel, h1 = (x.replace(" (Entwurf, nicht in Kraft)", "").replace(" (Entwurf)", "") for x in (name, titel, h1))
            beschreibung = beschreibung.replace("Entwurf der ", "").replace(", noch nicht in Kraft. Entwurf lesen.", ". Jetzt lesen.")
        inhalt = ('<section id="text">\n  <div class="artikel-text r">\n%s%s\n  </div>\n</section>\n'
                  % ("" if freigegeben else _hinweis(ENTWURF_HINWEIS), markdown(md.replace("{mwst_klausel}", _mwst_klausel()))))
        seite((START, (name, pfad)), titel, beschreibung, "Rechtliches" if freigegeben else "Entwurf, nicht in Kraft", h1,
              "Gültig ab Bestellung." if freigegeben else
              "Entwurf, nicht in Kraft. Gültig wird der Text erst nach Prüfung durch eine Fachperson und Freigabe.", inhalt)
    return pfade
