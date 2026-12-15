// Besucherstatistik (Umami, selbst gehostet unter stats.meyssens.ch, ohne Cookies). Eingebunden von build.py
// (statistik_einbinden) vor dem Umami-Skript.
// - Eigene Besuche ausschliessen: einmal pro Browser https://meyssens.ch/?statistik=aus aufrufen (setzt umami.disabled im
//   lokalen Speicher dieses Browsers; Umami zählt dann nichts mehr). Wieder einschalten: ?statistik=an
// - Ereignisse: nur der Name der Aktion und ggf. Paket, Branche, Thema, Prozent oder Zieldomain. Keine Formularinhalte,
//   keine E-Mail-Adressen, keine IDs. Alle Ereignisnamen und ihr Zweck: MESSKONZEPT.md (Messkonzept 09.12.2026).
// - Feste Knöpfe (Branchenseiten, Sprachwahl) tragen data-umami-event-Attribute aus build.py (statistik_attribute);
//   dieses Skript meldet nur, was sich nicht als Attribut ausdrücken lässt (Konfigurator-Schritte, Scrolltiefe, Ratgeber,
//   Herkunft, Mini-Rechner, ausgehende Links). konfigurator.js bleibt unverändert: hier wird nur zugehört.
(function () {
  "use strict";
  try {
    var q = new URLSearchParams(location.search).get("statistik");
    if (q === "aus") localStorage.setItem("umami.disabled", "1");
    else if (q === "an") localStorage.removeItem("umami.disabled");
  } catch (e) { /* ohne lokalen Speicher kein Ausschluss */ }

  // Ereignisse vor dem Laden des Umami-Skripts (z. B. «herkunft» direkt beim Seitenaufruf) warten höchstens 10 s
  var warten = [], versuche = 0;
  function senden(name, daten) {
    try { window.umami.track(name, daten); } catch (e) { /* Statistik darf die Seite nie stören */ }
  }
  function melde(name, daten) {
    if (window.umami && typeof window.umami.track === "function") return senden(name, daten);
    warten.push([name, daten]);
    if (warten.length === 1) (function nochmals() {
      if (window.umami && typeof window.umami.track === "function") { while (warten.length) senden.apply(null, warten.shift()); return; }
      if (++versuche < 40) setTimeout(nochmals, 250); else warten = [];
    })();
  }
  // Beim Verlassen der Seite startet umami.track() die Anfrage zu spät (Seite schon weg). Darum dort direkt mit keepalive
  // senden, mit denselben Angaben wie Umami und denselben Sperren (umami.disabled, Do Not Track, data-domains).
  function sofort(name, daten) {
    try {
      var s = document.querySelector("script[data-website-id]");
      if (!s || localStorage.getItem("umami.disabled")) return;
      if (s.getAttribute("data-do-not-track") === "true" && (navigator.doNotTrack === "1" || window.doNotTrack === "1")) return;
      var dom = (s.getAttribute("data-domains") || "").split(",").map(function (d) { return d.trim(); }).filter(Boolean);
      if (dom.length && dom.indexOf(location.hostname) < 0) return;
      fetch(new URL("/api/send", s.src).href, { method: "POST", keepalive: true, credentials: "omit",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ type: "event", payload: { website: s.getAttribute("data-website-id"), hostname: location.hostname,
          language: navigator.language, screen: screen.width + "x" + screen.height, title: document.title,
          url: location.pathname + location.search, referrer: document.referrer, name: name, data: daten } }) });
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
    if (!f || !/app\.meyssens\.ch\/api\/v1\/kontakt/.test(f.getAttribute("action") || "")) return;
    if (typeof f.checkValidity === "function" && !f.checkValidity()) return;
    var knopf = f.querySelector('button[type="submit"], button:not([type]), input[type="submit"]');
    // Korrektur 15.12.2026: alle Anfrageformulare tragen data-anfrage; sie zählen als «anfrage-abgeschickt» (vorher fälschlich
    // als «pilotformular-abgeschickt»). Ein Pilotformular gibt es nicht mehr; der Name bleibt nur für einen Knopf mit «Pilot».
    var pilot = /Pilot/.test(knopf ? (knopf.value || text(knopf)) : "");
    melde(pilot ? "pilotformular-abgeschickt" : "anfrage-abgeschickt", { bereich: bereich() });
  }, true);

  // ---- Messkonzept 09.12.2026 ----
  // Eigenschaftswerte nur aus festen Listen oder bereinigt (Kleinbuchstaben, Ziffern, . _ -, höchstens 40 Zeichen)
  function wert(v) { return String(v || "").toLowerCase().replace(/[^a-z0-9._-]/g, "").slice(0, 40); }
  function bereich() { var t = location.pathname.split("/").filter(Boolean); if (/^(fr|it|en)$/.test(t[0])) t.shift(); return wert(t[0] || "start"); }
  function einmal(merker, schluessel) { if (merker[schluessel]) return false; merker[schluessel] = 1; return true; }

  // (4) Herkunft: einmal pro Besuch (sessionStorage), aus utm_* der Adresse oder der verweisenden Domain. Nur die Domain,
  // nie der Pfad der verweisenden Seite. Umami erfasst utm_* und Verweise zusätzlich selbst bei jedem Seitenaufruf.
  try {
    if (!sessionStorage.getItem("meyssens_herkunft")) {
      sessionStorage.setItem("meyssens_herkunft", "1");
      var q = new URLSearchParams(location.search), h = {};
      var ref = "";
      try { ref = document.referrer ? new URL(document.referrer).hostname.replace(/^www\./, "") : ""; } catch (e) { ref = ""; }
      if (ref && /(^|\.)meyssens\.ch$/.test(ref) && ref !== "app.meyssens.ch" && ref !== "demo.meyssens.ch") ref = "";
      if (q.get("utm_source") || q.get("utm_medium") || q.get("utm_campaign")) {
        h = { quelle: wert(q.get("utm_source")) || "unbekannt", medium: wert(q.get("utm_medium")) || "unbekannt", kampagne: wert(q.get("utm_campaign")) || "keine" };
      } else if (ref) {
        h = { quelle: wert(ref), medium: /(google|bing|duckduckgo|ecosia|yahoo|startpage|qwant)\./.test(ref) ? "suche" : "verweis", kampagne: "keine" };
      } else {
        h = { quelle: "direkt", medium: "keins", kampagne: "keine" };
      }
      h.einstieg = bereich();
      melde("herkunft", h);
    }
  } catch (e) { /* ohne sessionStorage keine Herkunftsmeldung */ }

  // (5) Ausgehende Links: nur die Zieldomain (http/https, andere Domain als diese Seite)
  document.addEventListener("click", function (ev) {
    var a = ev.target && ev.target.closest ? ev.target.closest("a[href]") : null;
    if (!a || !/^https?:$/.test(a.protocol) || a.hostname === location.hostname) return;
    melde("ausgehend", { ziel: wert(a.hostname.replace(/^www\./, "")), bereich: bereich() });
  }, true);

  // (3) Scrolltiefe 25/50/75/100 % je Seitenaufruf, Ratgeber gelesen (75 % und mindestens 30 s sichtbar)
  var tiefe = {}, sichtbarMs = 0, seit = document.visibilityState === "visible" ? Date.now() : 0;
  document.addEventListener("visibilitychange", function () {
    if (document.visibilityState === "visible") seit = Date.now();
    else if (seit) { sichtbarMs += Date.now() - seit; seit = 0; }
  });
  function gesehen() { return sichtbarMs + (seit ? Date.now() - seit : 0); }
  var artikel = (/^\/(?:(?:fr|it|en)\/)?(?:ratgeber\/([a-z0-9-]+)\/|artikel\/([a-z0-9-]+)\.html)$/.exec(location.pathname) || []);
  var artikelName = wert(artikel[1] || artikel[2] || "");
  var geplant = false, gelesen = false, groesste = 0;
  function messen() {
    geplant = false;
    var d = document.documentElement, hoehe = Math.max(d.scrollHeight, document.body ? document.body.scrollHeight : 0);
    if (hoehe <= 0) return;
    var p = Math.min(100, Math.round((window.scrollY + window.innerHeight) / hoehe * 100));
    if (p > groesste) groesste = p;
    [25, 50, 75, 100].forEach(function (s) {
      if (groesste >= (s === 100 ? 98 : s) && einmal(tiefe, s)) melde("scrolltiefe", { prozent: String(s), bereich: bereich() });
    });
    pruefeGelesen();
  }
  function pruefeGelesen() {
    if (!artikelName || gelesen || groesste < 75 || gesehen() < 30000) return;
    gelesen = true;
    melde("ratgeber-gelesen", { artikel: artikelName });
  }
  window.addEventListener("scroll", function () {
    if (!geplant) { geplant = true; (window.requestAnimationFrame || setTimeout)(messen); }
  }, { passive: true });
  if (artikelName) setInterval(pruefeGelesen, 5000);

  // (2) Mini-Rechner auf den Branchenseiten: erste Eingabe von Hand (Werte werden nicht gesendet)
  document.addEventListener("input", function (ev) {
    if (!ev.isTrusted || !ev.target || !ev.target.closest) return;
    var r = ev.target.closest("[data-rechner]"), m = document.querySelector("[data-branche-neu]");
    if (r && einmal(tiefe, "rechner")) melde("branche-rechner", { branche: wert(m ? m.getAttribute("data-branche-neu") : "") });
  }, true);

  // (1) Konfigurator-Trichter. Nur Auswahlwerte aus dem Katalog (Branche, Paket-Kennung des Katalogs), nie Name oder
  // Einwohnerzahl der Gemeinde. «vorwahl: ja», wenn die Auswahl von der Branchenseite übernommen wurde (kein Klick).
  var W = document.getElementById("konfigurator");
  if (W) {
    var schritte = {};
    var vw = function (ev) { return ev.isTrusted ? "nein" : "ja"; };
    W.addEventListener("change", function (ev) {
      var el = ev.target;
      if (!el) return;
      if (el.id === "branche" && el.value) {
        if (einmal(schritte, "branche:" + el.value)) melde("konfigurator-1-branche", { branche: wert(el.value), vorwahl: vw(ev) });
      } else if (el.name === "zielgruppe" && el.checked && el.value === "gemeinde") {
        if (einmal(schritte, "gemeinde")) melde("konfigurator-1-gemeinde", { vorwahl: vw(ev) });
      } else if (el.type === "checkbox" && el.getAttribute("data-id") && el.checked) {
        if (einmal(schritte, "paket:" + el.getAttribute("data-id"))) melde("konfigurator-2-paket", { paket: wert(el.getAttribute("data-id")), vorwahl: vw(ev) });
      } else if (el.id === "einrichtung" && el.checked) {
        if (einmal(schritte, "einrichtung")) melde("konfigurator-3-zusatz", { zusatz: "einrichtung" });
      } else if (el.name === "zahlweise" && el.checked && el.value === "jahr") {
        if (einmal(schritte, "jahr")) melde("konfigurator-3-zusatz", { zusatz: "jahreszahlung" });
      } else if (el.hasAttribute && el.hasAttribute("data-staffel") && ev.isTrusted) {
        if (einmal(schritte, "staffel")) melde("konfigurator-3-zusatz", { zusatz: "groesse" });
      }
    }, true);
    var weiter = document.getElementById("weiter");
    if (weiter && window.MutationObserver) {
      new MutationObserver(function () {
        if (weiter.getAttribute("aria-disabled") === "false" && einmal(schritte, "zusammenfassung")) melde("konfigurator-4-zusammenfassung");
      }).observe(weiter, { attributes: true, attributeFilter: ["aria-disabled"] });
    }
    document.addEventListener("click", function (ev) {
      var a = ev.target && ev.target.closest ? ev.target.closest("#weiter") : null;
      if (a && a.getAttribute("aria-disabled") === "false") { bestellt = true; melde("konfigurator-5-bestellen"); }
    }, true);
    // Ergänzung 15.12.2026 (Auftrag Lionel): Ansichten und Schritte des adaptiven Konfigurators (assets/konfigurator-schritte.js
    // meldet «ka-schritt»), Weiter, Zurück, Branchen-Chip und Abbruch. Nur feste Namen, keine Eingaben.
    var ANSICHTEN = { wer: 1, branche: 1, bausteine: 1, gemeinde: 1 }, jetzt = { schritt: "1", ansicht: "wer" }, bestellt = false, begonnen = false;
    W.addEventListener("ka-schritt", function (ev) {
      var d = ev.detail || {}, a = ANSICHTEN[d.ansicht] ? d.ansicht : "wer", n = d.schritt === 2 ? "2" : "1";
      jetzt = { schritt: n, ansicht: a };
      if (a !== "wer" || n !== "1") begonnen = true;
      if (einmal(schritte, "ansicht:" + n + a)) melde("konfigurator-ansicht", { schritt: n, ansicht: a });
    });
    W.addEventListener("click", function (ev) {
      var t = ev.target && ev.target.closest ? ev.target : null;
      if (!t) return;
      if (t.closest("#schritt-weiter")) melde("konfigurator-weiter", { schritt: jetzt.schritt, ansicht: jetzt.ansicht });
      else if (t.closest("#schritt-zurueck")) melde("konfigurator-zurueck", { schritt: jetzt.schritt, ansicht: jetzt.ansicht });
      var chip = t.closest(".ka-chip[data-b]");
      if (chip) {
        var b = wert(chip.getAttribute("data-b")) || "ohne";
        if (einmal(schritte, "branche:" + b)) melde("konfigurator-1-branche", { branche: b, vorwahl: "nein" });
      }
    }, true);
    window.addEventListener("pagehide", function () {
      if (begonnen && !bestellt && einmal(schritte, "abbruch")) sofort("konfigurator-abbruch", { schritt: jetzt.schritt, ansicht: jetzt.ansicht });
    });
  }

  // Ergänzung 15.12.2026: Klicks auf Preis-, Kontakt- und Telefonlinks (nur Ziel-Art und Bereich der Seite). Knöpfe mit eigenem
  // data-umami-event (Branchenseiten, «vormerken») meldet Umami selbst; sie zählen hier nicht doppelt.
  document.addEventListener("click", function (ev) {
    var a = ev.target && ev.target.closest ? ev.target.closest("a[href]") : null;
    if (!a || a.hasAttribute("data-umami-event")) return;
    var href = a.getAttribute("href") || "";
    if (/^tel:/i.test(href)) return melde("telefon-link", { bereich: bereich() });
    if (a.hostname !== location.hostname) return;
    var p = a.pathname.replace(/^\/(fr|it|en)\//, "/");
    if (p === "/preise/") return melde("preise-klick", { bereich: bereich() });
    if (p === "/kontakt/" || /^#(kontakt|anfrage|anfrage-bereich)$/.test(a.hash)) melde("kontakt-klick", { bereich: bereich() });
  }, true);
})();
