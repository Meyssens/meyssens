"""Konfigurator adaptiv (Lionel 11.12.2026). Aufruf: python3 pruefe_konfigurator_adaptiv.py [basis-url]  (1 Browser, Statistik und App blockiert)

Prüft: Start ohne Parameter bei «Gemeinde oder Unternehmen»; alle 27 Branchen über ?branche=<slug> mit Überschrift, Nutzen und
Ablauf der Branchenseite, Bausteinreihenfolge, Vorwahl des Pakets, Vorschau und Monatssumme aus dem Katalog; Bündelrabatt bei zwei
Bausteinen; Gemeinde über ?fuer=gemeinde und ?zielgruppe=gemeinde mit Stufe und Jahrespreis aus dem Katalog; Zurück-Knopf und
Browser-Zurück; Handy 390 px ohne seitliches Scrollen mit Summenleiste; reduzierte Bewegung; Konsole ohne Fehler."""
import json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
import katalog as KT
import branche_neu as BN

ROOT = Path(__file__).resolve().parent
B = (sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://127.0.0.1:8786") + "/konfigurator/"
fehl = 0


def pruef(name, ok, info=""):
    global fehl
    fehl += not ok
    if not ok or "-v" in sys.argv:
        print("ok  " if ok else "FEHL", name, info if not ok else "")


def runde5(r):
    return (r + 2.5) // 5 * 5


def chf(rp):  # wie MeyssensPreis.chf
    fr, r = divmod(int(rp), 100)
    return "CHF %s.%02d" % ("{:,}".format(fr).replace(",", "'"), r)


bn = BN.lade(ROOT)["branchen"]
# Branchenpakete «bald» mit Sichtbarkeit nur auf der Branchenseite (E-156) bzw. Tiefenausbau im Status «bald»
BALD_NUR_BRANCHE = {b["id"] for b in KT.KAT["bausteine"] if b["status"] != "verfuegbar"}
seite = (ROOT / "konfigurator" / "index.html").read_text(encoding="utf-8")
daten = json.loads(seite.split('id="konfigurator-daten">')[1].split("</script>")[0].replace("<\\/", "</"))
staffel_s = {b["id"]: b["staffeln"][0]["preis_monat_rappen"] for b in KT.bausteine("unternehmen")}
fehler = []
with sync_playwright() as pw:
    br = pw.chromium.launch()

    def kontext(**kw):
        c = br.new_context(locale="de-CH", **kw)
        c.route("**/*", lambda r: r.abort() if ("stats.meyssens.ch" in r.request.url or "app.meyssens.ch" in r.request.url) else r.continue_())
        s = c.new_page()
        s.on("console", lambda m: fehler.append("console: " + m.text) if m.type == "error" and "ERR_FAILED" not in m.text else None)
        s.on("pageerror", lambda e: fehler.append("pageerror: %s" % e))
        return c, s

    def lade(s, q=""):
        s.goto(B + q)
        s.wait_for_selector("#bausteine input[data-id]", state="attached")
        s.wait_for_function("history.state && history.state.ka")
        s.wait_for_timeout(150)

    ans = lambda s: s.get_attribute("#konfigurator", "data-ansicht")
    sichtbar = lambda s, sel: s.is_visible(sel)

    # --- Desktop: Start, Branchenwahl, Zurück ---
    c, s = kontext(viewport={"width": 1280, "height": 900})
    lade(s)
    s.evaluate("sessionStorage.clear()")
    lade(s)
    pruef("ohne Parameter: Ansicht «wer»", ans(s) == "wer" and s.locator(".ka-wer-karte:visible").count() == 2)
    pruef("ohne Parameter: kein Weiter, keine Zusammenfassung", not sichtbar(s, "#schritt-weiter") and not sichtbar(s, ".zusammenfassung"))
    s.click(".ka-wer-karte[data-fuer=unternehmen]"); s.wait_for_timeout(200)
    pruef("Unternehmen: Ansicht «branche», ?fuer=unternehmen", ans(s) == "branche" and "fuer=unternehmen" in s.url)
    pruef("27 Branchen als Chips plus «Andere Branche»", s.locator(".ka-chip[data-b]:visible").count() == len(bn) + 1 == 28, s.locator(".ka-chip:visible").count())
    s.click(".ka-chip[data-b=treuhaender]"); s.wait_for_timeout(200)
    pruef("Chip: Ansicht «bausteine», ?branche=treuhaender", ans(s) == "bausteine" and "branche=treuhaender" in s.url and s.is_checked("input[data-id=unterlagen]"))
    s.click("#schritt-zurueck"); s.wait_for_timeout(200)
    pruef("Zurück-Knopf: Branchenwahl", ans(s) == "branche" and "fuer=unternehmen" in s.url)
    s.go_forward(); s.wait_for_timeout(200)
    pruef("Browser-Vor: wieder Treuhand mit Auswahl", ans(s) == "bausteine" and "branche=treuhaender" in s.url and s.is_checked("input[data-id=unterlagen]"))
    s.go_back(); s.wait_for_timeout(200)
    pruef("Browser-Zurück: Branchenwahl", ans(s) == "branche")
    s.go_back(); s.wait_for_timeout(200)
    pruef("Browser-Zurück: Wahl Gemeinde/Unternehmen", ans(s) == "wer" and s.url.endswith("/konfigurator/"))
    s.go_forward(); s.wait_for_timeout(200)
    pruef("Browser-Vor: Branchenwahl", ans(s) == "branche")
    s.click(".ka-pfad-knopf"); s.wait_for_timeout(200)
    pruef("Pfad «ändern»: Wahl Gemeinde/Unternehmen", ans(s) == "wer")

    # --- alle 27 Branchen ---
    for slug, n in sorted(bn.items()):
        s.evaluate("sessionStorage.clear()")
        lade(s, "?branche=" + slug)
        kopf = s.locator('.ka-branche[data-b="%s"]' % slug)
        t = kopf.inner_text() if kopf.is_visible() else ""
        # Tiefenausbau: solange das Branchenpaket «bald» ist, zeigt der Konfigurator den bisherigen Kopf (tief.solange_bald)
        h1, nutzen = n["h1"]["de"], n["nutzen"]["de"]
        if n.get("tief") and n["tief"]["paket"] in BALD_NUR_BRANCHE:
            h1, nutzen = n["tief"]["solange_bald"]["h1"], n["tief"]["solange_bald"]["nutzen"]
        ok_text = h1 in t and nutzen in t and all(x["text"]["de"] in t for x in n["fluss"]["schritte"])
        pruef(slug + ": Überschrift, Nutzen, Ablauf der Branchenseite", ok_text and s.locator(".ka-branche:visible").count() == 1)
        reihe = s.eval_on_selector_all("#bausteine .karte", "ks => ks.map(k => k.dataset.ka)")
        pruef(slug + ": Reihenfolge", reihe == daten["reihe"][slug] and reihe[0] == n["paket"], reihe)
        gewaehlt = s.eval_on_selector_all("#bausteine input[data-id]:checked", "xs => xs.map(x => x.dataset.id)")
        pruef(slug + ": Paket vorgewählt", gewaehlt == [n["paket"]], gewaehlt)
        pruef(slug + ": Marke und Vorschau am Paket", s.is_visible('.karte[data-ka="%s"] .ka-marke' % n["paket"]) and s.is_visible('.karte[data-ka="%s"] .ka-dok' % n["paket"])
              and "Beispiel mit erfundenen Daten" in s.inner_text('.karte[data-ka="%s"] .ka-dok' % n["paket"]))
        soll = chf(staffel_s[n["paket"]])
        pruef(slug + ": Monatssumme aus dem Katalog", s.inner_text("#ka-summe .ka-summe-zahl") == soll and soll in s.inner_text("#positionen"), (s.inner_text("#ka-summe"), soll))
        pruef(slug + ": Preis auf der Karte", s.inner_text('.karte[data-ka="%s"] .ka-preis' % n["paket"]).startswith(soll))
    # zwei Bausteine: Bündelrabatt
    s.evaluate("sessionStorage.clear()")
    lade(s, "?branche=malerei-gipserei")
    s.check("input[data-id=wartung]"); s.wait_for_timeout(700)
    zw = staffel_s["mahnwesen"] + staffel_s["wartung"]
    proz = [r["prozent"] for r in KT.KAT["buendel_rabatt"] if r["ab_bausteine"] == 2][0]
    soll = chf(runde5(zw - zw * proz / 100))
    pruef("zwei Bausteine: Summe mit Bündelrabatt %d %%" % proz, s.inner_text("#ka-summe .ka-summe-zahl") == soll and ("Bündelrabatt %d %%" % proz) in s.inner_text("#ka-summe"), (s.inner_text("#ka-summe"), soll))
    pruef("zwei Bausteine: Vorschau Wartung erscheint", s.is_visible('.karte[data-ka="wartung"] .ka-dok'))
    s.click("#schritt-weiter"); s.wait_for_timeout(300)
    p = s.inner_text("#ka-paket")
    pruef("Schritt 2: «Ihr Paket» mit Auswahl und Summe", s.inner_text("#ka-paket-titel") == "Ihr Paket" and "Malerei und Gipserei" in p and soll in s.inner_text(".zusammenfassung"))
    s.go_back(); s.wait_for_timeout(300)
    pruef("Browser-Zurück aus Schritt 2: Auswahl erhalten", ans(s) == "bausteine" and s.is_checked("input[data-id=wartung]") and s.is_checked("input[data-id=mahnwesen]"))
    # Gemeinde
    for q in ("?fuer=gemeinde", "?zielgruppe=gemeinde"):
        s.evaluate("sessionStorage.clear()")
        lade(s, q)
        pruef(q + ": Ansicht «gemeinde»", ans(s) == "gemeinde" and s.is_visible("#g-einwohner") and not s.is_visible("#teil-unternehmen"))
    t = s.inner_text("#teil-gemeinde")
    pruef("Gemeinde: Texte der Gemeinden-Seite", "Digitale Beteiligung für Ihre Gemeinde." in t and "So sieht Mitwirkung aus." in t and s.locator(".ka-pf").count() == 4)
    s.fill("#g-name", "Gemeinde Musterwil"); s.fill("#g-einwohner", "2400"); s.wait_for_timeout(600)
    g = [p for p in sorted(KT.KAT["gemeinde_pakete"], key=lambda p: p["bis_einwohner"]) if 2400 <= p["bis_einwohner"]][0]
    pruef("Gemeinde: Stufe hervorgehoben", s.get_attribute(".ka-stufen-liste li.aktiv", "data-bis") == str(g["bis_einwohner"]))
    pruef("Gemeinde: Jahrespreis aus dem Katalog", s.inner_text("#ka-summe .ka-summe-zahl") == chf(KT.gemeinde_jahr(g)), s.inner_text("#ka-summe"))
    pruef("Gemeinde: Beispiel zu, bis angeklickt", not s.is_visible("#ka-pf-3"))
    s.click('.ka-pf-knopf[aria-controls="ka-pf-3"]'); s.wait_for_timeout(300)
    pruef("Gemeinde: Beispiel nach Klick sichtbar", s.is_visible("#ka-pf-3"))
    c.close()

    # --- Handy 390 px ---
    c, s = kontext(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=2)
    lade(s); s.evaluate("sessionStorage.clear()"); lade(s)
    for schritt in ("wer", "branche", "bausteine"):
        if schritt == "branche":
            s.click(".ka-wer-karte[data-fuer=unternehmen]"); s.wait_for_timeout(200)
        if schritt == "bausteine":
            s.click(".ka-chip[data-b=garagen]"); s.wait_for_timeout(300)
        pruef("390 px %s: kein seitliches Scrollen" % schritt, s.evaluate("document.documentElement.scrollWidth") <= 390)
    s.evaluate("window.scrollTo(0, 900)"); s.wait_for_timeout(300)
    pruef("390 px: Summenleiste sichtbar, solange die Zusammenfassung ausserhalb liegt", s.is_visible("#ka-leiste") and chf(staffel_s["wartung"]) in s.inner_text("#ka-leiste"))
    s.evaluate("document.getElementById('ka-summe').scrollIntoView({block: 'center', behavior: 'instant'})"); s.wait_for_timeout(800)
    pruef("390 px: Summenleiste weg bei sichtbarer Zusammenfassung", not s.is_visible("#ka-leiste"))
    s.goto(B + "?fuer=gemeinde"); s.wait_for_selector("#bausteine input[data-id]", state="attached"); s.wait_for_timeout(300)
    pruef("390 px gemeinde: kein seitliches Scrollen", s.evaluate("document.documentElement.scrollWidth") <= 390)
    c.close()

    # --- reduzierte Bewegung ---
    c, s = kontext(viewport={"width": 1280, "height": 900}, reduced_motion="reduce")
    lade(s, "?branche=umzug-reinigung")
    pruef("reduzierte Bewegung: Ablauf sofort fertig", s.evaluate("document.querySelector('.ka-branche[data-b=umzug-reinigung] [data-fluss]').classList.contains('fertig')"))
    s.check("input[data-id=mahnwesen]"); s.wait_for_timeout(100)
    pruef("reduzierte Bewegung: Vorschau ohne Animation", s.is_visible('.karte[data-ka="mahnwesen"] .ka-dok')
          and not s.evaluate("document.querySelector('.karte[data-ka=mahnwesen] .ka-dok').classList.contains('los')"))
    c.close()
    br.close()

pruef("Konsole ohne Fehler", not fehler, fehler[:5])
print("Konfigurator adaptiv: %s" % ("alles in Ordnung" if not fehl else "%d Fehler" % fehl))
sys.exit(1 if fehl else 0)
