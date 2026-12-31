"""E-123 (Aufruf: python3 pruefe_konfigurator_schritte.py [basis-url]): Browserprüfung der Schritte 1–2 auf /konfigurator/ (1 Browser) und Screenshots nach ~/ms/saas/berichte/schritte/."""
import base64, json, pathlib, sys
from playwright.sync_api import sync_playwright
B = (sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://127.0.0.1:8787") + "/konfigurator/"; Z = pathlib.Path.home() / "ms/saas/berichte/schritte"; fehl = 0
def pruef(name, ok):
    global fehl; fehl += not ok; print("ok  " if ok else "FEHL", name)
def bild(s, pfad):
    # Ganzseitige Aufnahme: mitlaufende Zusammenfassung und feste Kopfzeile nur für das Bild an ihrer Ruheposition zeigen
    s.evaluate("window.scrollTo(0,0)")
    h = s.add_style_tag(content=".zusammenfassung{position:static!important}nav#nav{position:absolute!important}")
    s.screenshot(path=pfad, full_page=True)
    h.evaluate("e => e.remove()")
def k_aus(href):
    s = href.split("k=")[1].split("&")[0]; return json.loads(base64.urlsafe_b64decode(s + "=" * (-len(s) % 4)))
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for breite in (1280, 375):
        vp = {"width": breite, "height": 900 if breite > 400 else 812}
        for ziel in ("unternehmen", "gemeinde"):
            c = b.new_context(viewport=vp, is_mobile=breite < 400, has_touch=breite < 400, device_scale_factor=1 if breite > 400 else 2)
            # Konfigurator adaptiv (11.12.2026): ?zielgruppe=gemeinde führt zur Ansicht «gemeinde», ?branche=andere zu den Bausteinen ohne Vorwahl
            s = c.new_page(); s.goto(B + ("?zielgruppe=gemeinde" if ziel == "gemeinde" else "?branche=andere")); s.wait_for_selector("input[data-id=mahnwesen]", state="attached")
            s.wait_for_function("document.getElementById('konfigurator').dataset.ansicht === '%s' && history.state && history.state.ka" % ("gemeinde" if ziel == "gemeinde" else "bausteine"))
            pruef(f"{breite} {ziel}: Schritt 1 von 2, Adresse ?fuer=gemeinde bzw. ?branche=andere",
                  "Schritt 1 von 2" in s.inner_text("#schritte-text") and ("fuer=gemeinde" if ziel == "gemeinde" else "branche=andere") in s.url)
            pruef(f"{breite} {ziel}: kein seitliches Scrollen", s.evaluate("document.documentElement.scrollWidth") <= breite)
            s.click("#schritt-weiter")
            if ziel == "unternehmen":
                pruef(f"{breite}: Meldung ohne Baustein", "Bitte mindestens einen Baustein wählen." in s.inner_text("#schritt-meldung") and "Bitte mindestens einen Baustein wählen." in s.inner_text("#fehler-bausteine"))
                pruef(f"{breite}: Fokus auf erstem Baustein", s.evaluate("document.activeElement.dataset.id") == "mahnwesen")
                s.check("input[data-id=mahnwesen]"); s.check("input[data-id=wartung]"); s.select_option("[data-staffel=wartung]", "m")
            else:
                pruef(f"{breite}: Meldungen Name und Einwohner", "Bitte Name der Gemeinde angeben." in s.inner_text("#schritt-meldung") and "Bitte Einwohnerzahl angeben." in s.inner_text("#fehler-g-einwohner"))
                pruef(f"{breite}: Fokus auf Name", s.evaluate("document.activeElement.id") == "g-name")
                s.fill("#g-name", "Gemeinde Musterwil"); s.fill("#g-einwohner", "2400")
            s.wait_for_timeout(300)
            bild(s, str(Z / f"web_s1_{ziel}_{breite}.png"))
            s.click("#schritt-weiter"); s.wait_for_timeout(300)
            pruef(f"{breite} {ziel}: Schritt 2, ?schritt=2", "schritt=2" in s.url and "Schritt 2 von 2" in s.inner_text("#schritte-text") and s.locator(".wahlkarte", has_text="Selbst einrichten").is_visible())   # nicht die verborgenen Marken der Bausteinkarten (Hinweis web 27.12.)
            pruef(f"{breite} {ziel}: Preis Einrichtung durch uns aus Katalog", "Einmalig CHF" in s.inner_text("#einrichtung-karte-preis"))
            s.click("text=Einrichtung durch uns"); s.wait_for_timeout(200)
            k = k_aus(s.get_attribute("#weiter", "href"))
            pruef(f"{breite} {ziel}: k.einrichtung true nach Karte", k["einrichtung"] is True and "Einrichtung durch uns, einmalig" in s.inner_text("#positionen"))
            pruef(f"{breite} {ziel}: Schritt 2 ohne seitliches Scrollen", s.evaluate("document.documentElement.scrollWidth") <= breite)
            bild(s, str(Z / f"web_s2_{ziel}_{breite}.png"))
            if breite == 1280 and ziel == "unternehmen":
                s.go_back(); s.wait_for_timeout(300)
                pruef("Browser-Zurück: Schritt 1, Auswahl erhalten", "Schritt 1 von 2" in s.inner_text("#schritte-text") and s.is_checked("input[data-id=wartung]"))
                s.go_forward(); s.wait_for_timeout(300)
                pruef("Browser-Vor: Schritt 2", "Schritt 2 von 2" in s.inner_text("#schritte-text"))
                s.click(".schritte-knopf"); s.wait_for_timeout(200)
                pruef("Fortschritt: Schritt 1 anklickbar", "Schritt 1 von 2" in s.inner_text("#schritte-text"))
                s.reload(); s.wait_for_selector("input[data-id=mahnwesen]", state="attached"); s.wait_for_timeout(500)
                pruef("Neu laden: Auswahl aus sessionStorage", s.is_checked("input[data-id=wartung]") and s.input_value("[data-staffel=wartung]") == "m" and s.is_checked("input[name=einrichtung-art][value=uns]"))
                s.click("#schritt-weiter"); s.wait_for_timeout(200)
                # AVV (Lionel 30.12.2026): Schritt 2 endet mit «Gespräch anfragen» -> /gespraech/, keine Bestellung in der App
                u = s.get_attribute("#weiter", "href") or ""; kk = k_aus(u) if "k=" in u else {}
                pruef("Schritt 2: Knopf «Gespräch anfragen», #weiter verborgen", s.inner_text("#schritt-weiter").strip() == "Gespräch anfragen" and not s.locator("#weiter").is_visible())
                app_url = []; s.route("https://app.meyssens.ch/start**", lambda r: (app_url.append(r.request.url), r.abort()))
                s.click("#schritt-weiter"); s.wait_for_url("**/gespraech/", timeout=5000)
                pruef("Schritt 2 Gespräch anfragen: /gespraech/, nichts an app/start", s.url.rstrip("/").endswith("/gespraech") and not app_url)
                # Adresse mit ?k= (früher Zurück aus der App) stellt Schritt 2 weiter her
                c2 = b.new_context(viewport=vp); s2 = c2.new_page()
                s2.goto(B + "?k=" + u.split("k=")[1].split("&")[0]); s2.wait_for_selector("input[data-id=mahnwesen]", state="attached"); s2.wait_for_timeout(500)
                pruef("?k=: Schritt 2 und Auswahl wiederhergestellt", "Schritt 2 von 2" in s2.inner_text("#schritte-text") and s2.is_checked("input[data-id=wartung]")
                      and s2.is_checked("input[name=einrichtung-art][value=uns]") and k_aus(s2.get_attribute("#weiter", "href")) == kk)
                c2.close()
            c.close()
    b.close()
sys.exit(1 if fehl else 0)
