"""Preise und Kennzeichnung aus dem Katalog (SaaS-Website, Auftrag web/Lionel 07.12.2026).

Einzige Quelle für Monatspreise, Staffeln, Bündelrabatt, Jahreszahlung und «Einrichtung durch uns»:
assets/katalog.json (Kopie mit ~/ms/saas/katalog/fuer_website.sh). Kennzeichnung «Selbst einrichten» /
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
KAT = json.loads((ROOT / "assets" / "katalog.json").read_text(encoding="utf-8"))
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
SUPPORT = [KAT["support"][x] for x in ("einrichtung", "antwort", "gespraech")]   # E-216 (9): «persönlicher Ansprechpartner» gestrichen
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
    raise SystemExit("katalog.json: Paket %s fehlt" % bid)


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
    # «bis 1 Postfach»: Einzahl aus dem Katalogfeld einheit_einzahl (E-97), wie im Konfigurator-Gerüst
    return [(s["id"], "bis %s %s" % (tausender(s["bis"]), b.get("einheit_einzahl") or b["einheit"] if s["bis"] == 1 else b["einheit"]),
             s["preis_monat_rappen"]) for s in b["staffeln"]]


def kleinster_monat():
    # kleinster Monatspreis aller bestellbaren Pakete für Unternehmen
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
    # «Bündelrabatt: 10 % ab 2 Paketen, 15 % ab 3 Paketen.»
    # Büro-Pakete (Feld paket_enthaelt) zählen nicht mit und erhalten keinen Rabatt (preis.js, E-201); Hinweis nur, solange eines angeboten wird
    if not buendel():  # Katalog .6: kein Bündelrabatt, kein Satz (Lionel 28.12.2026)
        return ""
    return "Bündelrabatt: %s.%s" % (", ".join("%d %% ab %d Paketen" % (r["prozent"], r["ab_bausteine"]) for r in buendel()), PAKET_HINWEIS if pakete_sichtbar() else "")


PAKET_HINWEIS = ""   # Lionel 26.12.2026 (Katalog .5): Hinweis «ohne Bündelrabatt» gestrichen


def pakete_sichtbar():
    return any(b.get("paket_enthaelt") and b["status"] == "verfuegbar" for b in KAT["bausteine"])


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
    # «CHF 490 (1 Paket), CHF 990 (2 Pakete), CHF 1'500 (ab 3 Paketen)»
    _, st = einrichtung_preise()
    teile = []
    for i, s in enumerate(st):
        n = s["ab_bausteine"]
        if i == len(st) - 1:
            was = "ab %d Paketen" % n
        else:
            was = "%d Paket%s" % (n, "" if n == 1 else "e")
        teile.append("%s (%s)" % (chf(s["preis_rappen"]), was))
    satz = ", ".join(teile)
    if KAT["einrichtung_durch_uns"]["unternehmen"].get("paket_zaehlt_als_eins") and pakete_sichtbar():
        # Katalog .6 (Lionel 28.12.2026): ein Büro-Paket zählt als EIN Paket
        satz += "; ein Büro-Paket zählt als 1 Paket, also %s" % chf(st[0]["preis_rappen"])
    return satz


def start(bid):
    """Kennzeichnung eines Pakets: {modus, werktage, marke, text} aus startbereitschaft.json."""
    pk = None if bid in START["bausteine"] else next((b.get("paket_enthaelt") for b in KAT["bausteine"] if b["id"] == bid), None)
    if pk:  # Büro-Paket: richtet sich so ein wie seine Pakete (gleiche Regel wie konfigurator.js, E-201 N3)
        alle = [START["bausteine"].get(x["id"]) or {"modus": "wir_richten_ein", "werktage": 10} for x in pk]
        return _start({"modus": "sofort" if all(x["modus"] == "sofort" for x in alle) else "wir_richten_ein",
                       "werktage": max(x.get("werktage") or x.get("werktage_auftrag") or 0 for x in alle)})
    e = START["bausteine"].get(bid) or {"modus": "wir_richten_ein", "werktage": 10}
    return _start(e)


def gemeinde_start():
    return _start(START["gemeinde"]["instanz"])


def _start(e):
    modus = e["modus"]
    werktage = e.get("werktage") or e.get("werktage_auftrag")
    text = START["texte"][modus].replace("{werktage}", str(werktage))
    marke = text.split(":")[0]
    # Keine Zeitangabe in der Kennzeichnung (Lionel 12.12.2026, E-138)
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
    "Jahreszahlung: 12 Monate zum Preis von 10, kündbar auf Ende des laufenden Abrechnungsjahres.": {
        "fr": "Paiement annuel\u00a0: 12 mois au prix de 10, résiliable pour la fin de l'année de facturation en cours.",
        "it": "Pagamento annuale: 12 mesi al prezzo di 10, disdicibile alla fine dell'anno di fatturazione in corso.",
        "en": "Annual payment: 12 months for the price of 10, cancellable at the end of the current billing year."},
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
    "Selbst einrichten: Der Assistent führt Schritt für Schritt, der Start erfolgt nach Ihrer Freigabe.": {
        "fr": "Configuration par vos soins : l'assistant vous guide pas à pas, le démarrage a lieu après votre validation.",
        "it": "Configurazione in autonomia: l'assistente La guida passo dopo passo, l'avvio avviene dopo la Sua approvazione.",
        "en": "Set it up yourself: the assistant guides you step by step, and it starts after your approval."},
    "Wir richten ein: Die Einrichtung beginnt mit dem Zahlungseingang, bei Gemeinden mit der Bestellung, und richtet sich nach Ihren Angaben.": {
        "fr": "Nous mettons en place : la mise en place commence à réception du paiement, pour les communes dès la commande, et se fait selon vos indications.",
        "it": "Configuriamo noi: la configurazione inizia al ricevimento del pagamento, per i Comuni con l'ordinazione, e segue le Sue indicazioni.",
        "en": "We set it up: setup starts when we receive payment, for municipalities with the order, and follows your details."},
    "Die Einrichtung beginnt mit dem Zahlungseingang bzw. der Bestellung (Gemeinden)": {
        "fr": "La mise en place commence à réception du paiement ou dès la commande (communes)",
        "it": "La configurazione inizia al ricevimento del pagamento o con l'ordinazione (Comuni)",
        "en": "Setup starts when we receive payment or with the order (municipalities)"},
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
    "Support per Mail": {"fr": "support par e-mail", "it": "supporto per e-mail", "en": "support by e-mail"},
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
    """Kennzeichnung {de, fr, it, en} für einen Eintrag aus startbereitschaft.json (Paket oder Gemeinde-Teil)."""
    werktage = e.get("werktage") or e.get("werktage_auftrag")
    return uebersetze(START["texte"][e["modus"]], werktage)

# Lionel 30.12.2026 (via web): ersetzt überall «ohne Einrichtungsgebühr». Fassung 30.12. 17:05: «Selber einrichten: CHF 0. Durch uns: einmalig CHF 490.» Betrag = kleinste Staffel «Einrichtung durch uns» aus dem Katalog.
EINRICHTUNG_SATZ = {
    "de": "Selber einrichten: %s. Durch uns: einmalig %s.",
    "fr": "Mise en place par vous-même\u00a0: %s. Par nos soins\u00a0: %s une fois.",
    "it": "Configurazione da sé: %s. Da parte nostra: %s una tantum.",
    "en": "Set-up by yourself: %s. By us: one-off %s.",
}


def einrichtung_satz(sprache="de"):
    _, st = einrichtung_preise()
    return EINRICHTUNG_SATZ[sprache] % (chf(0), chf(st[0]["preis_rappen"]))
