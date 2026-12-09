/* Bestellung in 4 Schritten (E-123, Auftrag Lionel über web, 09.12.2026): Schritte 1 «Auswahl» und 2 «Einrichtung» auf /konfigurator/,
   Schritte 3 «Ihre Angaben» und 4 «Prüfen und bestellen» auf app.meyssens.ch/start.
   konfigurator.js bleibt unverändert (Regel web): Dieses Skript blendet nur Schritte ein und aus, prüft die Eingaben,
   setzt die Checkbox #einrichtung über die zwei Auswahlkarten und liest die fertige Übergabe-Adresse aus #weiter.
   Adressen ?schritt=1 und ?schritt=2 (history.pushState, popstate); Eingaben in sessionStorage «ms_konfig»;
   ?k=<base64url> (Zurück aus der App) stellt die Auswahl wieder her und zeigt Schritt 2. Keine Preise im Code. */
(function () {
  var W = document.getElementById("konfigurator");
  if (!W || !window.history || !window.URLSearchParams) return;
  var $ = function (s) { return W.querySelector(s); };
  var $$ = function (s) { return Array.prototype.slice.call(W.querySelectorAll(s)); };
  var SPEICHER = "ms_konfig", KAT = null, aktuell = 1, bereit = false;
  var such = new URLSearchParams(location.search);
  var melde = function (el, art) { el.dispatchEvent(new Event(art, {bubbles: true})); };
  var zg = function () { var r = W.querySelector('input[name="zielgruppe"]:checked'); return r ? r.value : "unternehmen"; };

  // ---- Zustand lesen, speichern, wiederherstellen (gleiche Form wie k der Übergabe) ----
  function zustand() {
    var z = {zielgruppe: zg(), branche: $("#branche").value || null, bausteine: [],
             zahlweise: (W.querySelector('input[name="zahlweise"]:checked') || {}).value || "monat",
             einrichtung: $("#einrichtung").checked,
             gemeinde: {name: $("#g-name").value, einwohner: $("#g-einwohner").value}};
    $$("input[data-id]:checked").forEach(function (c) {
      var s = W.querySelector('[data-staffel="' + c.dataset.id + '"]');
      z.bausteine.push({id: c.dataset.id, staffel: s ? s.value : null});
    });
    return z;
  }
  function speichern() {
    if (!bereit) return;
    try { sessionStorage.setItem(SPEICHER, JSON.stringify(zustand())); } catch (e) { /* privat oder gesperrt: ohne Speicher weiter */ }
  }
  function setzeRadio(name, wert) {
    var r = wert && W.querySelector('input[name="' + name + '"][value="' + wert + '"]');
    if (r) r.checked = true;
  }
  function anwenden(z) {
    if (!z || typeof z !== "object") return;
    setzeRadio("zielgruppe", z.zielgruppe === "gemeinde" ? "gemeinde" : "unternehmen");
    if (z.branche && $("#branche").querySelector('option[value="' + z.branche + '"]')) $("#branche").value = z.branche;
    var gewaehlt = {};
    (z.bausteine || []).forEach(function (b) { if (b && b.id) gewaehlt[b.id] = b.staffel; });
    $$("input[data-id]").forEach(function (c) {
      c.checked = !c.disabled && Object.prototype.hasOwnProperty.call(gewaehlt, c.dataset.id);
      var s = W.querySelector('[data-staffel="' + c.dataset.id + '"]');
      if (c.checked && s && gewaehlt[c.dataset.id] && s.querySelector('option[value="' + gewaehlt[c.dataset.id] + '"]')) s.value = gewaehlt[c.dataset.id];
    });
    if (z.zahlweise) setzeRadio("zahlweise", z.zahlweise);
    if (z.gemeinde) {
      if (z.gemeinde.name != null) $("#g-name").value = z.gemeinde.name;
      if (z.gemeinde.einwohner != null && !isNaN(parseInt(z.gemeinde.einwohner, 10))) $("#g-einwohner").value = parseInt(z.gemeinde.einwohner, 10);
    }
    $("#einrichtung").checked = !!z.einrichtung;
    setzeRadio("einrichtung-art", z.einrichtung ? "uns" : "selbst");
    melde($("#branche"), "change");   // konfigurator.js rechnet bei input/change am #konfigurator neu
  }
  function ausK(text) {
    try {
      var s = text.replace(/-/g, "+").replace(/_/g, "/");
      while (s.length % 4) s += "=";
      var bin = atob(s), bytes = new Uint8Array(bin.length);
      for (var i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
      return JSON.parse(new TextDecoder().decode(bytes));
    } catch (e) { return null; }
  }

  // ---- Einrichtung: zwei Auswahlkarten steuern die Checkbox des Gerüsts; Preis aus dem Katalog über MeyssensPreis ----
  function einrichtungKarte() {
    var weiter = $("#weiter"), preis = $("#einrichtung-karte-preis"), text = $("#einrichtung-karte-text");
    if (!KAT) return;
    var e = KAT.einrichtung_durch_uns || {};
    text.textContent = (zg() === "gemeinde" ? (e.gemeinde || {}).text : (e.unternehmen || {}).text) || "";
    var k = weiter.getAttribute("aria-disabled") === "false" ? ausK(weiter.href.split("k=")[1] || "") : null;
    if (k && window.MeyssensPreis) {
      try {
        k.einrichtung = true;
        preis.textContent = "Einmalig " + MeyssensPreis.chf(MeyssensPreis.angebot(KAT, k).einmalig_rappen);
        return;
      } catch (err) { /* unten: Preis aus dem Gerüst */ }
    }
    preis.textContent = $("#einrichtung-preis").textContent ? "Einmalig " + $("#einrichtung-preis").textContent : "";
  }
  W.addEventListener("change", function (ev) {
    if (ev.target && ev.target.name === "einrichtung-art") {
      var cb = $("#einrichtung"), soll = ev.target.value === "uns";
      if (cb.checked !== soll) { cb.checked = soll; melde(cb, "change"); }
    }
  });

  // ---- Prüfen ----
  function fehlerLeeren() {
    $("#schritt-meldung").textContent = "";
    $$(".feld-fehler").forEach(function (p) { p.textContent = ""; });
    $$("[aria-invalid]").forEach(function (el) { el.removeAttribute("aria-invalid"); });
  }
  function pruefeSchritt1() {
    fehlerLeeren();
    var fehler = [];
    if (zg() === "unternehmen") {
      if (!$$("input[data-id]:checked").length) {
        $("#fehler-bausteine").textContent = "Bitte mindestens einen Baustein wählen.";
        fehler.push({text: "Bitte mindestens einen Baustein wählen.", feld: W.querySelector("input[data-id]:not([disabled])")});
      }
    } else {
      if (!$("#g-name").value.trim()) {
        $("#fehler-g-name").textContent = "Bitte Name der Gemeinde angeben.";
        $("#g-name").setAttribute("aria-invalid", "true");
        fehler.push({text: "Bitte Name der Gemeinde angeben.", feld: $("#g-name")});
      }
      if (!(parseInt($("#g-einwohner").value, 10) > 0)) {
        $("#fehler-g-einwohner").textContent = "Bitte Einwohnerzahl angeben.";
        $("#g-einwohner").setAttribute("aria-invalid", "true");
        fehler.push({text: "Bitte Einwohnerzahl angeben.", feld: $("#g-einwohner")});
      }
    }
    // Weitere Hinweise des Gerüsts (z. B. Gemeinde über der grössten Staffel: Anfrage per Mail) sperren ebenfalls
    if (!fehler.length && $("#weiter").getAttribute("aria-disabled") !== "false") {
      fehler.push({text: $("#meldung").textContent || "Bitte die Auswahl prüfen.", feld: null});
    }
    if (fehler.length) {
      $("#schritt-meldung").textContent = fehler.map(function (f) { return f.text; }).join(" ");
      var erstes = fehler.filter(function (f) { return f.feld; })[0];
      if (erstes) erstes.feld.focus();
      return false;
    }
    return true;
  }

  // ---- Schritte anzeigen ----
  function zeige(n, fokus) {
    aktuell = n;
    $$(".schritt").forEach(function (s) { s.hidden = Number(s.dataset.schritt) !== n; });
    $("#schritte-text").textContent = "Schritt " + n + " von 4";
    $$(".schritte li").forEach(function (li) {
      var i = Number(li.dataset.schritt), knopf = li.querySelector("button");
      li.classList.toggle("aktiv", i === n);
      li.classList.toggle("fertig", i < n);
      if (i === n) li.setAttribute("aria-current", "step"); else li.removeAttribute("aria-current");
      // erledigte Schritte anklickbar (nur 1 und 2 liegen auf dieser Seite)
      if (i < n && i <= 2 && !knopf) {
        knopf = document.createElement("button");
        knopf.type = "button"; knopf.className = "schritte-knopf"; knopf.dataset.ziel = String(i);
        while (li.firstChild) knopf.appendChild(li.firstChild);
        li.appendChild(knopf);
      } else if (!(i < n) && knopf) {
        while (knopf.firstChild) li.insertBefore(knopf.firstChild, knopf);
        li.removeChild(knopf);
      }
    });
    $("#schritt-zurueck").hidden = n === 1;
    $("#schritt-weiter").textContent = n === 1 ? "Weiter" : "Weiter zu Ihren Angaben";
    if (n === 2) einrichtungKarte();
    if (fokus) { var h = W.querySelector('.schritt[data-schritt="' + n + '"] .schritt-titel'); if (h) h.focus(); }
  }
  function gehe(n) {
    fehlerLeeren();
    history.pushState({schritt: n}, "", location.pathname + "?schritt=" + n);
    zeige(n, true);
  }
  $("#schritt-weiter").addEventListener("click", function () {
    if (aktuell === 1) { if (pruefeSchritt1()) gehe(2); return; }
    if (!pruefeSchritt1()) { zeige(1, false); history.replaceState({schritt: 1}, "", location.pathname + "?schritt=1"); return; }
    speichern();
    location.href = $("#weiter").href + "&schritt=3";
  });
  $("#schritt-zurueck").addEventListener("click", function () {
    if (history.state && history.state.schritt === 2) history.back(); else gehe(1);
  });
  W.querySelector(".schritte").addEventListener("click", function (ev) {
    var k = ev.target.closest && ev.target.closest(".schritte-knopf");
    if (k) gehe(Number(k.dataset.ziel));
  });
  window.addEventListener("popstate", function (ev) {
    var n = ev.state && ev.state.schritt ? ev.state.schritt : (new URLSearchParams(location.search).get("schritt") === "2" ? 2 : 1);
    if (n === 2 && !pruefeSchritt1()) n = 1;
    fehlerLeeren();
    zeige(n, true);
  });
  // Meldungen verschwinden beim nächsten Ändern, sobald die Bedingung erfüllt ist (beim Feld und oben)
  function meldungenNachfuehren() {
    if (!$("#schritt-meldung").textContent && !$$(".feld-fehler").some(function (p) { return p.textContent; })) return;
    if (zg() !== "unternehmen" || $$("input[data-id]:checked").length) $("#fehler-bausteine").textContent = "";
    ["g-name", "g-einwohner"].forEach(function (id) {
      var el = $("#" + id), ok = id === "g-name" ? el.value.trim() : parseInt(el.value, 10) > 0;
      if (ok || zg() !== "gemeinde") { $("#fehler-" + id).textContent = ""; el.removeAttribute("aria-invalid"); }
    });
    var offen = $$(".feld-fehler").map(function (p) { return p.textContent; }).filter(Boolean);
    $("#schritt-meldung").textContent = offen.join(" ");
  }
  W.addEventListener("input", function () { speichern(); meldungenNachfuehren(); });
  W.addEventListener("change", function () {
    speichern();
    meldungenNachfuehren();
    if (aktuell === 2) einrichtungKarte();
  });

  // ---- Start: warten, bis konfigurator.js die Bausteine gezeichnet hat ----
  var versuche = 0;
  function start() {
    if (!$("#bausteine input[data-id]") && versuche++ < 100) { setTimeout(start, 100); return; }
    var k = such.get("k") ? ausK(such.get("k")) : null, ziel = such.get("schritt") === "2" ? 2 : 1;
    if (k) { anwenden(k); ziel = 2; }
    else if (!such.get("branche") && !such.get("zielgruppe")) {
      try { anwenden(JSON.parse(sessionStorage.getItem(SPEICHER) || "null")); } catch (e) { /* ohne Speicher */ }
    }
    bereit = true;
    setTimeout(function () {   // nach dem Neuberechnen durch konfigurator.js
      if (ziel === 2 && !pruefeSchritt1()) { ziel = 1; fehlerLeeren(); }
      // Vorwahl-Parameter (?branche, ?zielgruppe) sind übernommen; die Adresse zeigt nur noch den Schritt
      history.replaceState({schritt: ziel}, "", location.pathname + "?schritt=" + ziel + location.hash);
      zeige(ziel, false);
      speichern();
    }, 0);
  }
  fetch(W.dataset.assets + "katalog.json").then(function (r) { return r.json(); }).then(function (k) { KAT = k; if (aktuell === 2) einrichtungKarte(); }).catch(function () {});
  start();
})();
