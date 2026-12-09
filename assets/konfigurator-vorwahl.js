/* Vorwahl für /konfigurator/?branche=<slug> (Branchenseiten, Knopf «Bestellen und selbst einrichten») und ?zielgruppe=gemeinde.
   konfigurator.js bleibt unverändert (Regel web): Dieses Skript setzt nur die Branche und hakt das Paket der Branche an,
   dann löst es die Ereignisse aus, auf die konfigurator.js hört (input/change am #konfigurator).
   Zuordnung Branche → Katalog-ID aus <script type="application/json" id="konfigurator-vorwahl"> (von build.py aus den
   Branchendateien erzeugt). Bausteine mit Status «bald» sind im Konfigurator gesperrt und werden nicht angehakt. */
(function () {
  var W = document.getElementById("konfigurator"), daten = document.getElementById("konfigurator-vorwahl");
  if (!W || !window.URLSearchParams) return;
  var such = new URLSearchParams(location.search);
  var melde = function (el, art) { el.dispatchEvent(new Event(art, {bubbles: true})); };
  // ?zielgruppe=gemeinde (Links aus Mails an Gemeinden): Gemeinde wählen, konfigurator.js zeigt dann #teil-gemeinde
  var zg = such.get("zielgruppe");
  var radio = zg && W.querySelector('input[name="zielgruppe"][value="' + (zg === "gemeinde" ? "gemeinde" : "unternehmen") + '"]');
  if (radio && !radio.checked) {
    radio.checked = true;
    melde(radio, "input");
    melde(radio, "change");
  }
  if (!daten) return;
  var slug = such.get("branche");
  var karte = {};
  try { karte = JSON.parse(daten.textContent); } catch (e) { return; }
  if (!slug || !Object.prototype.hasOwnProperty.call(karte, slug)) return;
  var select = document.getElementById("branche");
  if (select && select.querySelector('option[value="' + slug + '"]')) {
    select.value = slug;
    melde(select, "change");
  }
  var paket = karte[slug];
  if (!paket) return;
  var erledigt = false;
  function anhaken() {
    if (erledigt) return true;
    var box = W.querySelector('input[type="checkbox"][data-id="' + paket + '"]');
    if (!box) return false;
    erledigt = true;
    if (!box.disabled && !box.checked) {
      box.checked = true;
      melde(box, "input");
      melde(box, "change");
    }
    return true;
  }
  // Die Bausteinkarten entstehen erst, wenn konfigurator.js den Katalog geladen hat
  if (anhaken()) return;
  var ziel = document.getElementById("bausteine") || W;
  var mo = new MutationObserver(function () { if (anhaken()) mo.disconnect(); });
  mo.observe(ziel, {childList: true, subtree: true});
})();
