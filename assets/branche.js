/* Branchenseiten im neuen Aufbau (branche_neu.py): Ablauf-Animation, klebende Leiste auf dem Handy, Sprachwahl.
   Ohne JavaScript ist alles sichtbar (Endzustand). Keine fremden Bibliotheken. */
(function () {
  var still = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var IO = "IntersectionObserver" in window;

  // --- Ablauf: Stationen leuchten nacheinander auf, einmal, erst wenn der Ablauf im Bild ist ---
  var TAKT = 900;
  function spiele(fig) {
    var s = fig.querySelectorAll(".bn-s"), i = 0;
    (function weiter() {
      if (i > 0) s[i - 1].classList.remove("jetzt");
      if (i >= s.length) { fig.classList.add("fertig"); return; }
      s[i].classList.add("an", "jetzt");
      i++;
      setTimeout(weiter, TAKT);
    })();
  }
  var fluesse = document.querySelectorAll("[data-fluss]");
  if (still || !IO) {
    fluesse.forEach(function (f) { f.classList.add("fertig"); f.querySelectorAll(".bn-s").forEach(function (s) { s.classList.add("an"); }); });
  } else {
    var fio = new IntersectionObserver(function (e) {
      e.forEach(function (x) { if (x.isIntersecting) { fio.unobserve(x.target); spiele(x.target); } });
    }, {threshold: 0.3});
    fluesse.forEach(function (f) { fio.observe(f); });
  }

  // --- Klebende Leiste (Handy): sichtbar, ausser der Hauptknopf oben oder das Formular ist im Bild ---
  var leiste = document.getElementById("bn-leiste");
  var ziele = [document.getElementById("bn-haupt"), document.getElementById("anfrage")].filter(Boolean);
  if (leiste) {
    if (!IO) { leiste.classList.add("zeigen"); }
    else {
      var sichtbar = {};
      var lio = new IntersectionObserver(function (e) {
        e.forEach(function (x) { sichtbar[x.target.id] = x.isIntersecting; });
        leiste.classList.toggle("zeigen", !ziele.some(function (z) { return sichtbar[z.id]; }));
      });
      ziele.forEach(function (z) { lio.observe(z); });
    }
  }

  // --- Rechner «Was kostet Sie das heute?»: Stunden × Stundensatz pro Monat neben dem Paketpreis (aus dem Katalog,
  //     data-preis-rappen). Ohne JavaScript steht das Beispiel fertig gerechnet da; hier werden nur Zahlen ersetzt.
  var rechner = document.querySelector("[data-rechner]");
  if (rechner) {
    var feld = function (n) { return rechner.querySelector('[data-r="' + n + '"]'); };
    var preis = parseInt(rechner.getAttribute("data-preis-rappen"), 10) / 100;
    var chf = function (x) { return "CHF " + String(Math.round(x)).replace(/\B(?=(\d{3})+(?!\d))/g, "'"); };
    var zahl = function (el) { var v = parseFloat(String(el.value).replace(",", ".")); return isFinite(v) && v > 0 ? v : 0; };
    var neu = function () {
      var heute = zahl(feld("stunden")) * zahl(feld("satz"));
      var text = chf(heute);
      if (feld("heute").textContent !== text) feld("heute").textContent = text;
      feld("mehr").hidden = !(heute > preis);
      feld("weniger").hidden = heute > preis;
    };
    rechner.addEventListener("input", neu);
    rechner.addEventListener("change", neu);
  }

  // --- Sprachwahl: Übersetzungen (FR/IT/EN) erst laden, wenn eine andere Sprache gewählt ist oder war ---
  var datei = document.body.getAttribute("data-sprachen");
  var warten = null;
  function fertigGeladen() { document.documentElement.classList.remove("sprache-laedt"); }
  function lade(fertig) {
    if (window.BN_SPRACHEN) { fertig(); return; }
    if (!warten) {
      warten = [];
      var s = document.createElement("script");
      s.src = datei;
      s.onload = function () { warten.forEach(function (f) { f(); }); };
      s.onerror = fertigGeladen;
      document.head.appendChild(s);
    }
    warten.push(fertig);
  }
  function merke(el, attr, wert) {
    if (!el.hasAttribute("data-orig-" + attr)) el.setAttribute("data-orig-" + attr, wert);
    return el.getAttribute("data-orig-" + attr);
  }
  function anwenden(lang) {
    var D = window.BN_SPRACHEN || {};
    var dict = lang === "de" ? {} : (D[lang] || {});
    document.documentElement.lang = lang === "de" ? "de-CH" : lang;
    document.querySelectorAll(".lang-btn").forEach(function (b) {
      var an = b.getAttribute("data-lang") === lang;
      b.classList.toggle("active", an);
      b.setAttribute("aria-pressed", an ? "true" : "false");
    });
    document.querySelectorAll("[data-i18n]").forEach(function (el) {
      var o = merke(el, "text", el.textContent);
      el.textContent = dict[el.getAttribute("data-i18n")] || o;
    });
    document.querySelectorAll("[data-i18n-html]").forEach(function (el) {
      var o = merke(el, "html", el.innerHTML);
      el.innerHTML = dict[el.getAttribute("data-i18n-html")] || o;
    });
    document.querySelectorAll("[data-i18n-aria]").forEach(function (el) {
      var o = merke(el, "aria", el.getAttribute("aria-label") || "");
      el.setAttribute("aria-label", dict[el.getAttribute("data-i18n-aria")] || o);
    });
    document.querySelectorAll("[data-i18n-placeholder]").forEach(function (el) {
      var o = merke(el, "ph", el.getAttribute("placeholder") || "");
      el.setAttribute("placeholder", dict[el.getAttribute("data-i18n-placeholder")] || o);
    });
    var root = document.documentElement, meta = document.querySelector('meta[name="description"]');
    var t = merke(root, "titel", document.title), d = meta ? merke(meta, "desc", meta.content) : "";
    var m = D.meta && D.meta[lang];
    document.title = m ? m.title : t;
    if (meta) meta.content = m ? m.desc : d;
    try { localStorage.setItem("meyssens_lang", lang); } catch (e) {}
  }
  document.querySelectorAll(".lang-btn").forEach(function (b) {
    b.setAttribute("type", "button");
    b.addEventListener("click", function () {
      var l = b.getAttribute("data-lang");
      if (l === "de") anwenden("de"); else lade(function () { anwenden(l); });
    });
  });
  var gespeichert = null;
  try { gespeichert = localStorage.getItem("meyssens_lang"); } catch (e) {}
  if (gespeichert === "fr" || gespeichert === "it" || gespeichert === "en") lade(function () { anwenden(gespeichert); fertigGeladen(); });
  else fertigGeladen();
})();
