/* Branchenseiten im neuen Aufbau (branche_neu.py): Ablauf-Animation, klebende Leiste auf dem Handy, Sprachwahl.
   Ohne JavaScript ist alles sichtbar (Endzustand). Keine fremden Bibliotheken. */
(function () {
  var still = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var IO = "IntersectionObserver" in window;

  // --- Abläufe unten: Stationen leuchten nacheinander auf, einmal, erst wenn der Ablauf im Bild ist ---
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
  function beiSicht(els, an, aus, schwelle) { // ruft an/aus beim Ein- und Austreten auf
    var io = new IntersectionObserver(function (e) {
      e.forEach(function (x) { (x.isIntersecting ? an : aus || function () {})(x.target, io); });
    }, {threshold: schwelle || 0});
    els.forEach(function (el) { io.observe(el); });
  }
  function el(tag, klasse, html) {
    var x = document.createElement(tag); x.className = klasse; x.setAttribute("aria-hidden", "true");
    if (html) x.innerHTML = html; return x;
  }
  var held = document.querySelector(".bn-held [data-fluss]");
  var fluesse = [].filter.call(document.querySelectorAll("[data-fluss]"), function (f) { return f !== held; });
  if (still || !IO) {
    document.querySelectorAll("[data-fluss]").forEach(function (f) { f.classList.add("fertig"); f.querySelectorAll(".bn-s").forEach(function (s) { s.classList.add("an"); }); });
  } else {
    beiSicht(fluesse, function (f, io) { io.unobserve(f); spiele(f); }, null, 0.3);
  }

  // --- Erster Bildschirm: Szene in Schleife. Eingang, Lichtimpuls von Station zu Station, aktive Station
  //     erklärt sich (vorher kurz Tippanzeige), am Ende grünes Häkchen «Sie geben frei». Pausiert ausserhalb des Bildes. ---
  if (held) {
    var st = held.querySelectorAll(".bn-s");
    var freigabe = held.querySelector(".bn-s-freigabe i") || {};
    var ok = el("span", "bn-ok", '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5"/></svg><span></span>');
    held.appendChild(ok);
    if (still || !IO) {
      ok.lastChild.textContent = freigabe.textContent || "";
      ok.classList.add("an");
    } else {
      held.classList.add("bn-szene");
      var impuls = el("span", "bn-impuls");
      held.appendChild(impuls);
      // Art der Erklärung je Station: Nachricht (Blase) mit Tippanzeige, Entwurf baut sich Zeile für Zeile auf, sonst Einblenden
      var art = function (s) { return s.querySelector(".bn-blase") ? "tippt" : s.classList.contains("bn-s-automatik") ? "entwirft" : ""; };
      st.forEach(function (s) {
        var a = art(s), ziel = s.querySelector(".bn-s-inhalt");
        if (a === "tippt") ziel.appendChild(el("span", "bn-tippt", "<b></b><b></b><b></b>"));
        if (a === "entwirft") ziel.appendChild(el("span", "bn-zeilen", "<i></i><i></i><i></i>"));
      });
      var schritt = 0, uhr = null, laeuft = false;
      var mitte = function (s) { // Mitte des Symbols relativ zur Figur
        var ic = s.querySelector(".bn-s-ic"), f = held.getBoundingClientRect(), r = ic.getBoundingClientRect();
        return [r.left - f.left + r.width / 2, r.top - f.top + r.height / 2];
      };
      var setze = function (p) { impuls.style.transform = "translate(" + p[0] + "px," + p[1] + "px)"; };
      var takt = function (fn, ms) { uhr = setTimeout(function () { uhr = null; if (laeuft) fn(); }, ms); };
      var zurueck = function () {
        held.classList.add("ruhe");
        ok.classList.remove("an"); impuls.classList.remove("an");
        st.forEach(function (s) { s.classList.remove("an", "jetzt", "satz", "tippt", "entwirft"); });
        takt(function () { held.classList.remove("ruhe"); schritt = 0; weiter(); }, 1400);
      };
      var weiter = function () {
        if (schritt >= st.length) { // Ende: Häkchen, ruhig stehen lassen, dann von vorn
          st[st.length - 1].classList.remove("jetzt");
          impuls.classList.remove("an");
          ok.lastChild.textContent = freigabe.textContent || "";
          ok.classList.add("an");
          takt(zurueck, 4200);
          return;
        }
        var s = st[schritt];
        if (schritt > 0) {
          st[schritt - 1].classList.remove("jetzt");
          setze(mitte(s)); // Impuls wandert entlang der Linie zur nächsten Station
        } else {
          impuls.style.transition = "none"; setze(mitte(s)); void impuls.offsetWidth; impuls.style.transition = "";
          impuls.classList.add("an");
        }
        takt(function () {
          var a = art(s);
          s.classList.add("an", "jetzt");
          if (a) s.classList.add(a);
          takt(function () {
            if (a) s.classList.remove(a);
            s.classList.add("satz");
            schritt++;
            takt(weiter, 1500);
          }, a === "entwirft" ? 1200 : a ? 800 : 300);
        }, schritt > 0 ? 1000 : 300);
      };
      var start = function () { if (laeuft) return; laeuft = true; if (!uhr) (schritt >= st.length ? zurueck : weiter)(); };
      var halt = function () { laeuft = false; if (uhr) { clearTimeout(uhr); uhr = null; } };
      var imBild = false;
      beiSicht([held], function () { imBild = true; if (!document.hidden) start(); }, function () { imBild = false; halt(); }, 0.35);
      document.addEventListener("visibilitychange", function () { if (document.hidden) halt(); else if (imBild) start(); });
    }
  }

  // --- Beim Scrollen: Nutzenkarten, Abläufe und Paket gleiten gestaffelt ein (nur was unterhalb des ersten Bildschirms liegt) ---
  var glanz = function (x) { x.classList.add("bn-glanz"); x.addEventListener("animationend", function (e) { if (e.target === x) x.classList.remove("bn-glanz"); }); };
  if (!still && IO) {
    var rein = [];
    document.querySelectorAll(".bn-angebote-raster, .bn-ablaeufe").forEach(function (g) {
      g.querySelectorAll(".bn-angebot, .bn-paket, .bn-ablauf").forEach(function (x, k) {
        if (x.getBoundingClientRect().top < innerHeight) return;
        x.classList.add("r"); x.style.transitionDelay = k * 120 + "ms"; rein.push(x);
      });
    });
    beiSicht(rein, function (x, io) {
      io.unobserve(x); x.classList.add("on");
      setTimeout(function () { x.style.transitionDelay = ""; if (x.classList.contains("bn-paket")) glanz(x); }, 1000 + rein.indexOf(x) % 3 * 120);
    }, null, 0.12);
    // Paket im ersten Bildschirm: einmal kurz hervorheben, sobald es zu sehen ist
    beiSicht([].slice.call(document.querySelectorAll(".bn-paket-kurz")), function (x, io) { io.unobserve(x); setTimeout(function () { glanz(x); }, 700); }, null, 0.6);
    // Hauptknopf: dezenter Puls, nur im Bild und nur bis zum ersten Antippen
    var schonGetippt = false;
    try { schonGetippt = sessionStorage.getItem("bn_getippt") === "1"; } catch (e) {}
    var knoepfe = [].slice.call(document.querySelectorAll(".bn-haupt, .bn-leiste-knopf"));
    if (!schonGetippt && knoepfe.length) {
      beiSicht(knoepfe, function (k) { if (!schonGetippt) k.classList.add("bn-puls"); }, function (k) { k.classList.remove("bn-puls"); });
      var getippt = function () {
        schonGetippt = true;
        knoepfe.forEach(function (k) { k.classList.remove("bn-puls"); });
        try { sessionStorage.setItem("bn_getippt", "1"); } catch (e) {}
        document.removeEventListener("pointerdown", getippt, true);
        document.removeEventListener("keydown", getippt, true);
      };
      document.addEventListener("pointerdown", getippt, true);
      document.addEventListener("keydown", getippt, true);
    }
  }

  // --- Klebende Leiste (Handy): sichtbar, ausser der Hauptknopf oben, der Abschnitt Gespräch (Formular) oder der Fuss ist
  //     im Bild (Lionel 31.12.2026, Punkt 6: die Leiste verdeckt am Seitenende keinen Knopf) ---
  var leiste = document.getElementById("bn-leiste");
  var ziele = [document.getElementById("bn-haupt"), document.getElementById("anfrage"), document.getElementById("anfrage-abschnitt"),
               document.querySelector("body > footer, footer")].filter(Boolean);
  if (leiste) {
    if (!IO) { leiste.classList.add("zeigen"); }
    else {
      var sichtbar = ziele.map(function () { return false; });
      var lio = new IntersectionObserver(function (e) {
        e.forEach(function (x) { sichtbar[ziele.indexOf(x.target)] = x.isIntersecting; });
        leiste.classList.toggle("zeigen", !sichtbar.some(Boolean));
      });
      ziele.forEach(function (z) { lio.observe(z); });
    }
  }

  // --- «Anfrage dazu» auf einer Angebotskarte: Thema im Formular vorausfüllen (Name der Karte in der gewählten Sprache).
  //     Ein selbst geschriebener Text bleibt stehen; nur ein früher vorausgefülltes Thema wird ersetzt.
  var themaFeld = document.getElementById("anf-thema");
  var vorgefuellt = "";
  document.addEventListener("click", function (e) {
    var a = e.target.closest ? e.target.closest("[data-anfrage-thema]") : null;
    if (!a || !themaFeld) return;
    var karte = a.closest(".bn-angebot");
    var name = karte && karte.querySelector(".bn-angebot-name");
    var zu = document.getElementById("bn-anfrage-zu");
    if (!name) return;
    var text = ((zu ? zu.textContent : "Anfrage zu:") + " " + name.textContent).replace(/\s+/g, " ").trim();
    if (!themaFeld.value.trim() || themaFeld.value === vorgefuellt) { themaFeld.value = text; vorgefuellt = text; }
  });

  // --- Rechner «Was kostet Sie das heute?»: Stunden × Stundensatz pro Monat neben dem Paketpreis (aus dem Katalog,
  //     data-preis-rappen). Felder leer, Ergebnis nur mit den Angaben des Besuchers, kein Vergleichssatz (E-222).
  var rechner = document.querySelector("[data-rechner]");
  if (rechner) {
    var feld = function (n) { return rechner.querySelector('[data-r="' + n + '"]'); };
    var chf = function (x) { return "CHF " + String(Math.round(x)).replace(/\B(?=(\d{3})+(?!\d))/g, "'"); };
    var zahl = function (el) { var v = parseFloat(String(el.value).replace(",", ".")); return isFinite(v) && v > 0 ? v : 0; };
    var neu = function () {
      var heute = zahl(feld("stunden")) * zahl(feld("satz"));
      var text = chf(heute);
      if (feld("heute").textContent !== text) feld("heute").textContent = text;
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
