// Besucherstatistik (Umami, selbst gehostet unter stats.meyssens.ch, ohne Cookies). Eingebunden von build.py
// (statistik_einbinden) vor dem Umami-Skript.
// - Eigene Besuche ausschliessen: einmal pro Browser https://meyssens.ch/?statistik=aus aufrufen (setzt umami.disabled im
//   lokalen Speicher dieses Browsers; Umami zählt dann nichts mehr). Wieder einschalten: ?statistik=an
// - Ereignisse: nur der Name der Aktion und ggf. Paket, Branche oder Thema. Keine Formularinhalte, keine E-Mail-Adressen.
(function () {
  "use strict";
  try {
    var q = new URLSearchParams(location.search).get("statistik");
    if (q === "aus") localStorage.setItem("umami.disabled", "1");
    else if (q === "an") localStorage.removeItem("umami.disabled");
  } catch (e) { /* ohne lokalen Speicher kein Ausschluss */ }

  function melde(name, daten) {
    try {
      if (window.umami && typeof window.umami.track === "function") window.umami.track(name, daten);
    } catch (e) { /* Statistik darf die Seite nie stören */ }
  }
  function text(el) { return (el.textContent || "").replace(/\s+/g, " ").trim(); }

  var PAKETE = { "/mahnwesen/": "mahnwesen", "/anfragen/": "anfragen", "/garage/": "wartung", "/wartung-service/": "wartung", "/unterlagen-einfordern/": "unterlagen", "/offerten-nachfassen/": "offerten" };
  var ABACUS = "/auftragserfassung/abacus-auftraege-importieren/";

  document.addEventListener("click", function (ev) {
    var el = ev.target && ev.target.closest ? ev.target.closest("a, button") : null;
    if (!el) return;
    var href = el.getAttribute("href") || "", t = text(el), thema = el.getAttribute("data-thema") || "";
    if (/^mailto:/i.test(href)) melde("mailto-link");
    else if (/^tel:/i.test(href)) melde("telefon-link");
    if (t.indexOf("Gespräch vereinbaren") !== -1) melde("gespraech-vereinbaren", thema ? { thema: thema } : undefined);
    if (t.indexOf("Demo ansehen") !== -1) melde("demo-ansehen");
    if (t.indexOf("Beispiele ansehen") !== -1) melde("beispiele-ansehen");
    if (thema.indexOf("Abacus") !== -1) melde("abacus-anfrage", { thema: thema });
    // nur Links auf eine andere Seite (Sprunglinks wie #kontakt auf derselben Seite zählen nicht)
    if (el.tagName === "A" && el.hostname === location.hostname && el.pathname !== location.pathname) {
      var p = el.pathname;
      if (PAKETE[p]) melde("paket-klick", { paket: PAKETE[p] });
      var b = /^\/branchen\/([a-z0-9-]+)\/$/.exec(p);
      if (b) melde("branche-klick", { branche: b[1] });
      if (p === ABACUS) melde("abacus-seite-klick");
    }
  }, true);

  document.addEventListener("submit", function (ev) {
    var f = ev.target;
    if (!f || !/formspree\.io/.test(f.getAttribute("action") || "")) return;
    if (typeof f.checkValidity === "function" && !f.checkValidity()) return;
    var knopf = f.querySelector('button[type="submit"], button:not([type]), input[type="submit"]');
    var pilot = f.hasAttribute("data-anfrage") || /Pilot/.test(knopf ? (knopf.value || text(knopf)) : "");
    melde(pilot ? "pilotformular-abgeschickt" : "anfrage-abgeschickt");
  }, true);
})();
