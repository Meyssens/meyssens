"""Preise und Kennzeichnung aus dem Katalog (SaaS-Website, Auftrag web/Lionel 07.12.2026).

Einzige Quelle für Monatspreise, Staffeln, Bündelrabatt, Jahreszahlung und «Einrichtung durch uns»:
assets/katalog.json (Kopie mit ~/ms/saas/katalog/fuer_website.sh). Kennzeichnung «Sofort startbereit» /
«Wir richten ein» nur aus assets/startbereitschaft.json. Hier stehen keine Beträge, nur Lesefunktionen.

Anzeige-Regeln:
- Beträge als «CHF 49» bzw. «CHF 1'500» (ganze Franken ohne Rappen), sonst «CHF 12.50».
- gemeinde_enthalten(): Punkte mit Aussagen zum Speicherort werden nicht angezeigt (Serverstandort nirgends
  nennen, Entscheid nach dem Umzug); die Katalogdatei bleibt unverändert.
- einrichtung_text("unternehmen"): ohne den Teil «Testlauf» (kein Testlauf-Angebot auf der Website).
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# E-91 Punkt 8: Kündigung «auf Ende der laufenden Abrechnungsperiode» statt «der bezahlten». Die Katalogdatei von web
# bleibt unverändert; die Website zeigt die neue Formulierung (Meldung an web: Katalog und preis.js nachziehen).
KUENDIGUNG_ALT_NEU = (("Jahresabo auf Ende des bezahlten Jahres", "Jahresabo auf Ende der laufenden Abrechnungsperiode (Jahr)"),
                      ("kündbar auf Ende des bezahlten Jahres", "kündbar auf Ende der laufenden Abrechnungsperiode (Jahr)"))


def _kuendigung(roh):
    for alt, neu in KUENDIGUNG_ALT_NEU:
        roh = roh.replace(alt, neu)
    return roh


KAT = json.loads(_kuendigung((ROOT / "assets" / "katalog.json").read_text(encoding="utf-8")))
START = json.loads((ROOT / "assets" / "startbereitschaft.json").read_text(encoding="utf-8"))
VERSION = KAT["version"]
MWST = KAT["mwst_hinweis"]
# Klausel für den Fall der MWST-Pflicht (E-60), direkt nach MWST anzeigen; nie «inkl. MWST» schreiben
MWST_KLAUSEL = KAT["mwst_klausel"]
# Zahlart (E-70): zum Start nur Rechnung mit QR-Zahlteil, Text aus dem Katalog
ZAHLUNG = KAT["zahlarten"]["hinweis"]
# Fristen je Zielgruppe (E-72), wörtlich aus dem Katalog
ZAHLUNG_U = KAT["zahlarten"]["unternehmen"][0]["text"]
ZAHLUNG_G = KAT["zahlarten"]["gemeinde"][0]["text"]
# Supportzusage (E-59), wörtlich aus dem Katalog
SUPPORT = [KAT["support"][x] for x in ("einrichtung", "antwort", "ansprechpartner", "gespraech")]
ABRECHNUNG = KAT["abrechnung"]
# Punkte in gemeinde_enthalten, die einen Speicherort nennen (nicht anzeigen)
ORT_WORTE = re.compile(r"Schweiz|\bEU\b|EWR|Rechenzentrum|Datenhaltung|Hosting|Server", re.I)


def chf(rappen):
    franken, rp = divmod(int(rappen), 100)
    zahl = "{:,}".format(franken).replace(",", "'")
    return "CHF %s" % zahl if not rp else "CHF %s.%02d" % (zahl, rp)


def tausender(n):
    return "{:,}".format(n).replace(",", "'")


def baustein(bid):
    for b in KAT["bausteine"]:
        if b["id"] == bid:
            return b
    raise SystemExit("katalog.json: Baustein %s fehlt" % bid)


def bausteine(zielgruppe="unternehmen"):
    return [b for b in KAT["bausteine"] if b["zielgruppe"] == zielgruppe]


def bald(bid):
    return baustein(bid)["status"] != "verfuegbar"


def ab_monat(bid):
    return min(s["preis_monat_rappen"] for s in baustein(bid)["staffeln"])


def bis_monat(bid):
    return max(s["preis_monat_rappen"] for s in baustein(bid)["staffeln"])


def staffeln(bid):
    """[(Staffel-ID, Text «bis 50 Rechnungen pro Monat», Rappen)]"""
    b = baustein(bid)
    # E-91 Punkt 10: «bis 1 Postfach» statt «bis 1 Postfächer» (Einzahl für 1; die Katalogdatei bleibt unverändert)
    einzahl = {"Postfächer": "Postfach"}
    return [(s["id"], "bis %s %s" % (tausender(s["bis"]), einzahl.get(b["einheit"], b["einheit"]) if s["bis"] == 1 else b["einheit"]),
             s["preis_monat_rappen"]) for s in b["staffeln"]]


def kleinster_monat():
    # kleinster Monatspreis aller bestellbaren Bausteine für Unternehmen
    return min(ab_monat(b["id"]) for b in bausteine() if b["status"] == "verfuegbar")


def gemeinde_pakete():
    return sorted(KAT["gemeinde_pakete"], key=lambda p: p["bis_einwohner"])


def gemeinde_jahr(g):
    # Gemeinden zahlen nur jährlich (Entscheid Lionel 08.12.2026): Jahrespreis aus dem Katalog, sonst 12 Monate zum Preis von 10
    return g.get("preis_jahr_rappen") or g["preis_monat_rappen"] * (12 - KAT["jahreszahlung"]["rabatt_monate"])


def gemeinde_ab():
    return min(gemeinde_jahr(p) for p in KAT["gemeinde_pakete"])


def gemeinde_enthalten():
    return [x for x in KAT.get("gemeinde_enthalten", []) if not ORT_WORTE.search(x)]


def buendel():
    return sorted(KAT.get("buendel_rabatt", []), key=lambda r: r["ab_bausteine"])


def buendel_text():
    # «Bündelrabatt: 10 % ab 2 Bausteinen, 15 % ab 3 Bausteinen.»
    return "Bündelrabatt: %s." % ", ".join("%d %% ab %d Bausteinen" % (r["prozent"], r["ab_bausteine"]) for r in buendel())


def jahres_text():
    return KAT["jahreszahlung"]["text"]


def einrichtung_preise():
    e = KAT["einrichtung_durch_uns"]
    return e["gemeinde"]["preis_rappen"], sorted(e["unternehmen"]["staffeln"], key=lambda s: s["ab_bausteine"])


def einrichtung_text(zielgruppe):
    """Text aus dem Katalog; bei Unternehmen ohne den Punkt «Testlauf» (z. B. «…: Postfach, Kundenliste und Vorlagen (einmalig).»)."""
    t = KAT["einrichtung_durch_uns"][zielgruppe]["text"]
    m = re.match(r"(.*?:\s*)(.*?)(\s*\(einmalig\)\.?)$", t)
    if not m or "Testlauf" not in t:
        return t
    teile = [x.strip() for x in re.split(r",\s*|\s+und\s+", m.group(2)) if x.strip() and "Testlauf" not in x]
    liste = ", ".join(teile[:-1]) + " und " + teile[-1] if len(teile) > 1 else teile[0]
    return m.group(1) + liste + m.group(3)


def einrichtung_unternehmen_satz():
    # «CHF 490 (1 Baustein), CHF 990 (2 Bausteine), CHF 1'500 (ab 3 Bausteinen)»
    _, st = einrichtung_preise()
    teile = []
    for i, s in enumerate(st):
        n = s["ab_bausteine"]
        if i == len(st) - 1:
            was = "ab %d Bausteinen" % n
        else:
            was = "%d Baustein%s" % (n, "" if n == 1 else "e")
        teile.append("%s (%s)" % (chf(s["preis_rappen"]), was))
    return ", ".join(teile)


def start(bid):
    """Kennzeichnung eines Bausteins: {modus, werktage, marke, text} aus startbereitschaft.json."""
    e = START["bausteine"].get(bid) or {"modus": "wir_richten_ein", "werktage": 10}
    return _start(e)


def gemeinde_start():
    return _start(START["gemeinde"]["instanz"])


def _start(e):
    modus = e["modus"]
    werktage = e.get("werktage") or e.get("werktage_auftrag")
    text = START["texte"][modus].replace("{werktage}", str(werktage))
    marke = text.split(":")[0]
    if modus != "sofort":
        marke += " (innerhalb %s Werktagen)" % werktage
    return {"modus": modus, "werktage": werktage, "marke": marke, "text": text}


def betraege():
    """Alle Beträge des Katalogs in Rappen (für die Prüfung: jeder CHF-Betrag auf der Website kommt hier vor)."""
    r = set()
    for b in KAT["bausteine"]:
        r |= {s["preis_monat_rappen"] for s in b["staffeln"]}
    r |= {gemeinde_jahr(p) for p in KAT["gemeinde_pakete"]}
    g, st = einrichtung_preise()
    r |= {g} | {s["preis_rappen"] for s in st}
    return r


# Übersetzungen der Katalog- und Kennzeichnungstexte für Seiten mit Sprachwahl (Branchenseiten, /gemeinden/). Schlüssel ist der
# deutsche Text aus katalog.json/startbereitschaft.json ({werktage} bleibt Platzhalter). Ändert web/Lionel einen Text, bricht der
# Build ab, bis die Übersetzung hier nachgezogen ist (nie veraltete Übersetzungen anzeigen).
UEBERSETZT = {
    "Jahreszahlung: 12 Monate zum Preis von 10, kündbar auf Ende der laufenden Abrechnungsperiode (Jahr).": {
        "fr": "Paiement annuel\u00a0: 12 mois au prix de 10, résiliable pour la fin de la période de facturation en cours (année).",
        "it": "Pagamento annuale: 12 mesi al prezzo di 10, disdicibile alla fine del periodo di fatturazione in corso (anno).",
        "en": "Annual payment: 12 months for the price of 10, cancellable at the end of the current billing period (year)."},
    "Wir richten die Plattform nach Ihren Angaben ein (einmalig).": {
        "fr": "Nous mettons en place la plateforme selon vos indications (une seule fois).",
        "it": "Configuriamo la piattaforma secondo le Sue indicazioni (una tantum).",
        "en": "We set up the platform according to your details (one-off)."},
    "Alle Preise in CHF. Endpreise: Meyssens ist nicht MWST-pflichtig, es wird keine MWST verrechnet.": {
        "fr": "Tous les prix en CHF. Prix finaux : Meyssens n'est pas assujetti à la TVA, aucune TVA n'est facturée.",
        "it": "Tutti i prezzi in CHF. Prezzi finali: Meyssens non è soggetto all'IVA, non viene fatturata alcuna IVA.",
        "en": "All prices in CHF. Final prices: Meyssens is not registered for VAT, no VAT is charged."},
    "Wird Meyssens MWST-pflichtig, werden die Preise zuzüglich der gesetzlichen MWST in Rechnung gestellt.": {
        "fr": "Si Meyssens devient assujetti à la TVA, les prix seront facturés TVA légale en sus.",
        "it": "Se Meyssens diventa soggetto all'IVA, i prezzi saranno fatturati con l'aggiunta dell'IVA legale.",
        "en": "Should Meyssens become liable for VAT, prices will be invoiced plus statutory VAT."},
    "Endpreise in CHF, nicht MWST-pflichtig.": {
        "fr": "Prix finaux en CHF, non assujettis à la TVA.",
        "it": "Prezzi finali in CHF, non soggetti all'IVA.",
        "en": "Final prices in CHF, not subject to VAT."},
    "Sofort startbereit: Sie richten selbst ein, der Assistent führt Schritt für Schritt, Start nach Ihrer Freigabe.": {
        "fr": "Prêt à démarrer immédiatement : vous configurez vous-même, l'assistant vous guide pas à pas, démarrage après votre validation.",
        "it": "Subito pronto: configura Lei stesso, l'assistente La guida passo dopo passo, avvio dopo la Sua approvazione.",
        "en": "Ready to start straight away: you set it up yourself, the assistant guides you step by step, start after your approval."},
    "Wir richten ein: innerhalb von {werktage} Werktagen ab Zahlungseingang bzw. Bestellung (Gemeinden) und nach Ihren Angaben.": {
        "fr": "Nous mettons en place : dans un délai de {werktage} jours ouvrables dès réception du paiement ou dès la commande (communes), selon vos indications.",
        "it": "Configuriamo noi: entro {werktage} giorni lavorativi dal ricevimento del pagamento o dall'ordinazione (Comuni), secondo le Sue indicazioni.",
        "en": "We set it up: within {werktage} working days of receiving payment or of the order (municipalities), based on your details."},
    # E-72: Zusage wörtlich, Zahlungshinweis
    "Einrichtung innert 5 Werktagen ab Zahlungseingang bzw. Bestellung (Gemeinden)": {
        "fr": "Mise en place dans un délai de 5 jours ouvrables dès réception du paiement ou dès la commande (communes)",
        "it": "Configurazione entro 5 giorni lavorativi dal ricevimento del pagamento o dall'ordinazione (Comuni)",
        "en": "Setup within 5 working days of receiving payment or of the order (municipalities)"},
    "Zahlung auf Rechnung mit QR-Zahlteil.": {
        "fr": "Paiement sur facture avec section paiement QR.",
        "it": "Pagamento su fattura con sezione di pagamento QR.",
        "en": "Payment by invoice with QR payment part."},
    "Name, Farben, Logo, Texte, Phasen, Kategorien wählen Sie selbst im Assistenten.": {
        "fr": "Nom, couleurs, logo, textes, phases et catégories : vous les choisissez vous-même dans l'assistant.",
        "it": "Nome, colori, logo, testi, fasi e categorie li sceglie Lei stesso nell'assistente.",
        "en": "You choose the name, colours, logo, texts, phases and categories yourself in the assistant."},
    "Aus Ihren Angaben erzeugen wir die Plattform.": {
        "fr": "À partir de vos indications, nous créons la plateforme.",
        "it": "Dalle Sue indicazioni creiamo la piattaforma.",
        "en": "We create the platform from your details."},
    "eigene Adresse (name.mitwirken.meyssens.ch oder eigene Domain)": {
        "fr": "adresse propre (nom.mitwirken.meyssens.ch ou votre propre domaine)",
        "it": "indirizzo proprio (nome.mitwirken.meyssens.ch o dominio proprio)",
        "en": "your own address (name.mitwirken.meyssens.ch or your own domain)"},
    "Name, Farben, Logo, Texte": {"fr": "nom, couleurs, logo, textes", "it": "nome, colori, logo, testi", "en": "name, colours, logo, texts"},
    "Phasen, Kategorien, Karte": {"fr": "phases, catégories, carte", "it": "fasi, categorie, mappa", "en": "phases, categories, map"},
    "Deutsch, Französisch, Italienisch, Englisch": {"fr": "allemand, français, italien, anglais", "it": "tedesco, francese, italiano, inglese",
                                                   "en": "German, French, Italian, English"},
    "unbeschränkt Teilnehmende und Verfahren": {"fr": "participants et procédures en nombre illimité", "it": "partecipanti e procedure illimitati",
                                                "en": "unlimited participants and processes"},
    "Export Ihrer Daten jederzeit": {"fr": "export de vos données à tout moment", "it": "esportazione dei suoi dati in qualsiasi momento",
                                     "en": "export of your data at any time"},
    "Support per Mail innert eines Werktags": {"fr": "support par e-mail dans un délai d'un jour ouvrable", "it": "supporto per e-mail entro un giorno lavorativo",
                                               "en": "support by e-mail within one working day"},
}


def uebersetze(de, werktage=None):
    """{de, fr, it, en} zu einem deutschen Katalogtext; Abbruch, wenn die Übersetzung fehlt."""
    quelle = de if werktage is None else de
    if quelle not in UEBERSETZT:
        raise SystemExit("katalog.py: Übersetzung fehlt für «%s» (Katalogtext geändert? UEBERSETZT nachziehen)" % de)
    aus = dict(UEBERSETZT[quelle], de=de)
    if werktage is not None:
        aus = {s: v.replace("{werktage}", str(werktage)) for s, v in aus.items()}
    return aus


def start_uebersetzt(e):
    """Kennzeichnung {de, fr, it, en} für einen Eintrag aus startbereitschaft.json (Baustein oder Gemeinde-Teil)."""
    werktage = e.get("werktage") or e.get("werktage_auftrag")
    return uebersetze(START["texte"][e["modus"]], werktage)
