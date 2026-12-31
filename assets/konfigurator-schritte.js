/* Konfigurator in 2 Schritten: 1 «Auswahl», 2 «Einrichtung». AVV (Lionel 30.12.2026): bis zu seinem Ok endet Schritt 2 mit
   «Gespräch anfragen» (/gespraech/), keine Bestellung in der App (früher E-123: Schritte 3 und 4 in der App).
   Konfigurator adaptiv (Lionel 11.12.2026): Schritt 1 hat die Ansichten «wer» (Gemeinde oder Unternehmen), «branche» (Chips),
   «bausteine» (Kopf der Branche, Bausteine in Branchenreihenfolge, Paket vorgewählt, Vorschau je Baustein) und «gemeinde».
   konfigurator.js bleibt unverändert (Regel web): Dieses Skript setzt nur die Felder des Gerüsts (Radios «zielgruppe», Auswahl
   «branche», Checkboxen, #einrichtung), löst input/change aus und liest die fertige Übergabe-Adresse aus #weiter. Preise nur über
   MeyssensPreis (preis.js) aus katalog.json.
   Adressen: ohne Parameter «wer», ?fuer=unternehmen «branche», ?branche=<slug>|andere «bausteine», ?fuer=gemeinde (auch
   ?zielgruppe=gemeinde) «gemeinde», ?schritt=2 Schritt 2, ?k=<base64url> (Zurück aus der App) Schritt 2 mit Auswahl.
   history.pushState/popstate; Eingaben in sessionStorage «ms_konfig» (kein Cookie). Bewegung nur ohne «reduzierte Bewegung». */
(function () {
  var W = document.getElementById("konfigurator");
  if (!W || !window.history || !window.URLSearchParams) return;
  var $ = function (s) { return W.querySelector(s); };
  var $$ = function (s) { return Array.prototype.slice.call(W.querySelectorAll(s)); };
  var json = function (id) { try { return JSON.parse(document.getElementById(id).textContent); } catch (e) { return {}; } };
  var D = json("konfigurator-daten"), VORWAHL = json("konfigurator-vorwahl");
  var SPEICHER = "ms_konfig", KAT = null, aktuell = 1, ansicht = "wer", bereit = false, tiefe = 0, ohneBranche = false;
  var still = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var such = new URLSearchParams(location.search);
  var ELTERN = {wer: "wer", branche: "wer", bausteine: "branche", gemeinde: "wer"};
  var melde = function (el, art) { el.dispatchEvent(new Event(art, {bubbles: true})); };
  var zg = function () { var r = W.querySelector('input[name="zielgruppe"]:checked'); return r ? r.value : "unternehmen"; };
  var brancheWert = function () { return $("#branche").value || ""; };

  // ---- Zustand lesen, speichern, wiederherstellen (gleiche Form wie k der Übergabe, dazu die Ansicht) ----
  function zustand() {
    var z = {zielgruppe: zg(), branche: brancheWert() || null, bausteine: [], ansicht: ansicht,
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
  function gespeichert() {
    try { return JSON.parse(sessionStorage.getItem(SPEICHER) || "null"); } catch (e) { return null; }
  }
  function setzeRadio(name, wert) {
    var r = wert && W.querySelector('input[name="' + name + '"][value="' + wert + '"]');
    if (r) r.checked = true;
  }
  function anwenden(z) {
    if (!z || typeof z !== "object") return;
    setzeRadio("zielgruppe", z.zielgruppe === "gemeinde" ? "gemeinde" : "unternehmen");
    $("#branche").value = z.branche && $("#branche").querySelector('option[value="' + z.branche + '"]') ? z.branche : "";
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
  function aktuellesK() {
    var w = $("#weiter");
    return w.getAttribute("aria-disabled") === "false" ? ausK(w.href.split("k=")[1] || "") : null;
  }

  // ---- Zielgruppe und Branche (Felder des Gerüsts) ----
  function setzeZielgruppe(f) {
    var r = W.querySelector('input[name="zielgruppe"][value="' + f + '"]');
    if (r && !r.checked) { r.checked = true; melde(r, "change"); }
  }
  function karte(id) { var i = W.querySelector('input[data-id="' + id + '"]'); return i ? i.closest(".karte") : null; }
  function ordne(slug) {
    var box = $("#bausteine");
    var reihe = (D.reihe || {})[slug] || (D.reihe || {})[""] || [];
    // Korrektur A20 (Lionel 30.12.2026): Bausteine, die nicht in der Reihe der Branche stehen, ausblenden und abwählen;
    // leere Reihe (Gesundheitsberufe): kein Paket, nur «Gespräch anfragen»
    $$(".karte").forEach(function (k) {
      var i = k.querySelector("input[data-id]");
      if (!i) return;
      var weg = !!slug && reihe.indexOf(i.dataset.id) < 0;
      k.hidden = weg;
      if (weg) i.checked = false;
    });
    var g = $("#ka-gespraech");
    if (g) g.hidden = !(slug && !reihe.length);
    reihe.forEach(function (id) { var k = karte(id); if (k) box.appendChild(k); });
    // Branchenpakete «bald» nur auf der Branchenseite zeigen, nicht im Konfigurator (Lionel 13.12.2026)
    (D.verborgen || []).forEach(function (id) { var k = karte(id); if (k) k.hidden = true; });
    $$(".karte").forEach(function (k) { k.classList.toggle("ka-vorschlag", !!slug && VORWAHL[slug] === k.dataset.ka); });
  }
  function setzeBranche(slug, vorwaehlen) {
    var sel = $("#branche");
    sel.value = slug && sel.querySelector('option[value="' + slug + '"]') ? slug : "";
    ordne(sel.value);
    if (vorwaehlen) {   // neue Branche: nur das Paket der Branchenseite vorwählen
      $$("input[data-id]").forEach(function (c) { c.checked = false; });
      var p = VORWAHL[sel.value] && W.querySelector('input[data-id="' + VORWAHL[sel.value] + '"]');
      if (p && !p.disabled && !p.closest(".karte").hidden) p.checked = true;
    }
    melde(sel, "change");
    zustandKarten(vorwaehlen);
  }

  // ---- Bausteinkarten: Marke, Monatspreis der gewählten Grösse, Vorschau mit erfundenen Daten ----
  function karten() {
    $$("#bausteine input[data-id]").forEach(function (i) {
      var k = i.closest(".karte");
      if (!k || k.dataset.ka) return;
      k.dataset.ka = i.dataset.id;
      var m = document.createElement("p"); m.className = "ka-marke"; m.textContent = D.vorschlag || "";
      k.insertBefore(m, k.firstChild);
      var p = document.createElement("span"); p.className = "ka-preis";
      i.closest("label").appendChild(p);
      var v = document.querySelector('#ka-vorschauen [data-vorschau="' + i.dataset.id + '"]');
      if (v && !i.disabled) { var f = v.cloneNode(true); f.hidden = true; k.appendChild(f); }
    });
  }
  function preise() {
    if (!KAT || !window.MeyssensPreis) return;
    $$(".karte[data-ka]").forEach(function (k) {
      var b = KAT.bausteine.filter(function (x) { return x.id === k.dataset.ka; })[0], sel = k.querySelector("[data-staffel]");
      var s = b && b.staffeln.filter(function (x) { return x.id === (sel ? sel.value : ""); })[0];
      var p = k.querySelector(".ka-preis");
      if (p) p.textContent = s && b.status === "verfuegbar" ? MeyssensPreis.chf(s.preis_monat_rappen) + " " + (D.pro_monat || "") : "";
    });
  }
  function los(el) { el.classList.remove("los"); void el.offsetWidth; el.classList.add("los"); }
  function zustandKarten(bewegt, nur) {
    $$(".karte[data-ka]").forEach(function (k) {
      var i = k.querySelector("input[data-id]"), f = k.querySelector(".ka-dok"), an = i.checked;
      k.classList.toggle("gewaehlt", an);
      if (!f) return;
      var war = !f.hidden;
      f.hidden = !an;
      if (an && bewegt && !still && (!nur || nur === k) && !war) los(f);
    });
  }

  // ---- Live-Summe (Monatssumme bzw. Jahrespreis), zählt vom alten zum neuen Wert ----
  var gezeigt = 0, lauf = null;
  function setzeZahl(rp) { $("#ka-summe .ka-summe-zahl").textContent = MeyssensPreis.chf(rp); $("#ka-leiste b").textContent = MeyssensPreis.chf(rp); }
  var leisteSichtbar = true;   // Handy: Leiste nur, solange die Summe in der Zusammenfassung nicht im Bild ist
  function leiste() {
    var l = $("#ka-leiste"), s = $("#ka-summe");
    l.hidden = !(aktuell === 1 && !s.hidden && !s.classList.contains("ka-leer") && (ansicht === "bausteine" || ansicht === "gemeinde") && leisteSichtbar);
    l.firstChild.textContent = s.querySelector(".ka-summe-text").textContent;
  }
  if ("IntersectionObserver" in window) new IntersectionObserver(function (e) { leisteSichtbar = !e[0].isIntersecting; leiste(); }).observe($("#ka-summe"));
  function zaehle(bis) {
    if (lauf) cancelAnimationFrame(lauf);
    lauf = null;
    var von = gezeigt;
    gezeigt = bis;
    if (still || von === bis || !von) { setzeZahl(bis); return; }
    var t0 = performance.now();
    function bild(t) {
      var x = Math.max(0, Math.min(1, (t - t0) / 450)), e = 1 - Math.pow(1 - x, 3);
      setzeZahl(x < 1 ? Math.round((von + (bis - von) * e) / 5) * 5 : bis);
      lauf = x < 1 ? requestAnimationFrame(bild) : null;
    }
    lauf = requestAnimationFrame(bild);
  }
  function summe() {
    var el = $("#ka-summe");
    if (!KAT || !window.MeyssensPreis) return;
    var k = aktuellesK(), a = null;
    try { a = k ? MeyssensPreis.angebot(KAT, k) : null; } catch (e) { a = null; }
    var leer = !a && zg() === "unternehmen" && aktuell === 1 && ansicht === "bausteine";
    el.hidden = !a && !leer;
    el.classList.toggle("ka-leer", leer);
    if (!a) {
      el.querySelector(".ka-summe-text").textContent = leer ? D.summe.leer : "";
      el.querySelector(".ka-summe-zahl").textContent = "";
      el.querySelector(".ka-summe-rabatt").textContent = "";
      gezeigt = 0;
      leiste();
      return;
    }
    var gem = k.zielgruppe === "gemeinde";
    el.querySelector(".ka-summe-text").textContent = gem ? D.summe.jahr : D.summe.monat;
    el.querySelector(".ka-summe-rabatt").textContent = a.rabatt_prozent
      ? D.summe.rabatt.replace("%(p)s", a.rabatt_prozent).replace("%%", "%") + ": − " + MeyssensPreis.chf(a.rabatt_rappen) : "";
    zaehle(gem ? a.total_jahr_rappen : a.total_monat_rappen);
    leiste();
  }
  function stufe() {   // Gemeinde: Stufe der eingegebenen Einwohnerzahl hervorheben
    var ew = parseInt($("#g-einwohner").value, 10), gefunden = false;
    $$(".ka-stufen-liste li").forEach(function (li) {
      var an = !gefunden && ew > 0 && ew <= Number(li.dataset.bis);
      if (an) gefunden = true;
      li.classList.toggle("aktiv", an);
    });
  }

  // ---- «Ihr Paket» (Schritt 2) ----
  function paket() {
    var box = $("#ka-paket"), P = D.paket || {}, z = zustand(), werte = [];
    werte.push([P.fuer, z.zielgruppe === "gemeinde" ? D.pfad.gemeinde : D.pfad.unternehmen]);
    if (z.zielgruppe === "gemeinde") {
      werte.push([P.gemeinde, z.gemeinde.name.trim()]);
      werte.push([P.einwohner, z.gemeinde.einwohner ? Number(z.gemeinde.einwohner).toLocaleString("de-CH") : ""]);
      werte.push([P.zahlweise, P.jahr_gemeinde]);
    } else {
      werte.push([P.branche, z.branche ? D.namen[z.branche] : D.pfad.andere]);
      werte.push([P.zahlweise, z.zahlweise === "jahr" ? P.jahr : P.monat]);
    }
    werte.push([P.einrichtung, z.einrichtung ? P.uns : P.selbst]);
    box.innerHTML = "<dl>" + werte.map(function () { return "<div><dt></dt><dd></dd></div>"; }).join("") + '</dl><button type="button" class="ka-aendern"></button>';
    box.querySelectorAll("dl > div").forEach(function (d, i) { d.firstChild.textContent = werte[i][0]; d.lastChild.textContent = werte[i][1]; });
    box.querySelector(".ka-aendern").textContent = P.aendern;
  }

  // ---- Ansichten in Schritt 1 ----
  function pfad(a) {
    var p = $("#ka-pfad"), teile = [];
    if (a === "branche") teile = [[D.pfad.unternehmen, "wer"]];
    else if (a === "bausteine") teile = [[D.pfad.unternehmen, "wer"], [brancheWert() ? D.namen[brancheWert()] : D.pfad.andere, "branche"]];
    else if (a === "gemeinde") teile = [[D.pfad.gemeinde, "wer"]];
    p.hidden = !teile.length || aktuell !== 1;
    p.innerHTML = teile.map(function () { return '<span class="ka-pfad-teil"><span></span> <button type="button" class="ka-pfad-knopf"></button></span>'; })
      .join('<span class="ka-pfad-trenner" aria-hidden="true">›</span>');
    p.querySelectorAll(".ka-pfad-teil").forEach(function (s, i) {
      s.firstChild.textContent = teile[i][0];
      var b = s.querySelector("button"); b.textContent = D.pfad.aendern; b.dataset.ziel = teile[i][1];
      b.setAttribute("aria-label", teile[i][0] + ": " + D.pfad.aendern);
    });
  }
  function spiele(fig) {   // Ablauf der Branchenseite: Stationen leuchten nacheinander auf
    if (!fig) return;
    var s = fig.querySelectorAll(".bn-s"), i = 0;
    clearTimeout(fig._uhr);
    fig.classList.remove("fertig");
    Array.prototype.forEach.call(s, function (x) { x.classList.remove("an", "jetzt"); });
    if (still) { fig.classList.add("fertig"); Array.prototype.forEach.call(s, function (x) { x.classList.add("an"); }); return; }
    (function weiter() {
      if (i > 0) s[i - 1].classList.remove("jetzt");
      if (i >= s.length) { fig.classList.add("fertig"); return; }
      s[i].classList.add("an", "jetzt"); i++;
      fig._uhr = setTimeout(weiter, 700);
    })();
  }
  function zeigeAnsicht(a) {
    var neu = a !== ansicht || W.getAttribute("data-ansicht") !== a;
    ansicht = D.ansichten && D.ansichten[a] ? a : "wer";
    W.setAttribute("data-ansicht", ansicht);
    var A = D.ansichten[ansicht] || {};
    $("#ka-titel").textContent = A.titel || "";
    var lead = document.querySelector(".page-hero .lead");
    if (lead && A.lead) lead.textContent = A.lead;
    var slug = brancheWert();
    if (ansicht === "bausteine") {
      var vorher = W.querySelector(".ka-branche:not([hidden])");
      $$(".ka-branche").forEach(function (x) { x.hidden = x.dataset.b !== slug; });
      var jetzt = W.querySelector(".ka-branche:not([hidden])");
      if (neu || vorher !== jetzt) spiele(jetzt && jetzt.querySelector("[data-fluss]"));
    }
    $$(".ka-chip[data-b]").forEach(function (c) {
      var an = zg() === "unternehmen" && c.dataset.b === slug && (slug !== "" || ohneBranche);
      c.classList.toggle("ist-aktiv", an);
      if (an) c.setAttribute("aria-current", "true"); else c.removeAttribute("aria-current");
    });
    pfad(ansicht);
  }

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
        fehler.push({text: "Bitte mindestens einen Baustein wählen.", feld: W.querySelector("#bausteine input[data-id]:not([disabled])")});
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
    // Weitere Hinweise des Gerüsts (z. B. Gemeinde über der grössten Stufe: Anfrage per Mail) sperren ebenfalls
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

  // ---- Einrichtung: zwei Auswahlkarten steuern die Checkbox des Gerüsts; Preis aus dem Katalog über MeyssensPreis ----
  function einrichtungKarte() {
    var preis = $("#einrichtung-karte-preis"), text = $("#einrichtung-karte-text");
    if (!KAT) return;
    var e = KAT.einrichtung_durch_uns || {};
    text.textContent = (zg() === "gemeinde" ? (e.gemeinde || {}).text : (e.unternehmen || {}).text) || "";
    var k = aktuellesK();
    if (k && window.MeyssensPreis) {
      try {
        k.einrichtung = true;
        preis.textContent = "Einmalig " + MeyssensPreis.chf(MeyssensPreis.angebot(KAT, k).einmalig_rappen);
        return;
      } catch (err) { /* unten: Preis aus dem Gerüst */ }
    }
    preis.textContent = $("#einrichtung-preis").textContent ? "Einmalig " + $("#einrichtung-preis").textContent : "";
  }

  // ---- Schritte und Ansichten anzeigen ----
  function zeige(n, a, fokus) {
    aktuell = n;
    $$(".schritt").forEach(function (s) { s.hidden = Number(s.dataset.schritt) !== n; });
    $("#schritte-text").textContent = "Schritt " + n + " von 2";
    $$(".schritte li").forEach(function (li) {
      var i = Number(li.dataset.schritt), knopf = li.querySelector("button");
      li.classList.toggle("aktiv", i === n);
      li.classList.toggle("fertig", i < n);
      if (i === n) li.setAttribute("aria-current", "step"); else li.removeAttribute("aria-current");
      if (i < n && i <= 2 && !knopf) {   // erledigte Schritte anklickbar (nur 1 und 2 liegen auf dieser Seite)
        knopf = document.createElement("button");
        knopf.type = "button"; knopf.className = "schritte-knopf"; knopf.dataset.ziel = String(i);
        while (li.firstChild) knopf.appendChild(li.firstChild);
        li.appendChild(knopf);
      } else if (!(i < n) && knopf) {
        while (knopf.firstChild) li.insertBefore(knopf.firstChild, knopf);
        li.removeChild(knopf);
      }
    });
    if (a === "gemeinde") setzeZielgruppe("gemeinde");
    else if (a === "branche" || a === "bausteine") setzeZielgruppe("unternehmen");
    zeigeAnsicht(a);
    W.setAttribute("data-schritt", String(n));
    $("#schritt-zurueck").hidden = n === 1 && ansicht === "wer";
    $("#schritt-weiter").hidden = n === 1 && (ansicht === "wer" || ansicht === "branche");
    $("#schritt-weiter").textContent = n === 1 ? "Weiter" : "Gespräch anfragen";
    $("#ka-paket-titel").textContent = n === 2 ? D.paket.titel_2 : D.paket.titel_1;
    $("#ka-paket").hidden = n !== 2;
    if (n === 2) { einrichtungKarte(); paket(); }
    summe();
    if (fokus) {
      var h = W.querySelector('.schritt[data-schritt="' + n + '"] .schritt-titel');
      if (h) {
        h.focus({preventScroll: true});
        var r = W.getBoundingClientRect();
        if (r.top < 0 || r.top > innerHeight * 0.5) W.scrollIntoView({behavior: still ? "auto" : "smooth", block: "start"});
      }
    }
    // Statistik (assets/statistik.js hört zu): nur Schritt und Name der Ansicht, keine Eingaben
    try { W.dispatchEvent(new CustomEvent("ka-schritt", {detail: {schritt: n, ansicht: ansicht}})); } catch (e) { /* alte Browser */ }
  }
  function adresse(n, a) {
    if (n === 2) return location.pathname + "?schritt=2";
    if (a === "branche") return location.pathname + "?fuer=unternehmen";
    if (a === "bausteine") return location.pathname + "?branche=" + (brancheWert() || "andere");
    if (a === "gemeinde") return location.pathname + "?fuer=gemeinde";
    return location.pathname;
  }
  function staat(n, a) { return {ka: 1, schritt: n, ansicht: a, branche: brancheWert(), ohne: ohneBranche, tiefe: tiefe}; }
  function gehe(n, a) {
    fehlerLeeren();
    tiefe++;
    history.pushState(staat(n, a), "", adresse(n, a));
    zeige(n, a, true);
    speichern();
  }
  function ersetze(n, a) { history.replaceState(staat(n, a), "", adresse(n, a) + location.hash); }

  // ---- Bedienung ----
  W.addEventListener("click", function (ev) {
    var t = ev.target;
    if (!t || !t.closest) return;
    var wer = t.closest(".ka-wer-karte");
    if (wer) { setzeZielgruppe(wer.dataset.fuer); gehe(1, wer.dataset.fuer === "gemeinde" ? "gemeinde" : "branche"); return; }
    var chip = t.closest(".ka-chip[data-b]");
    if (chip) {
      if (ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.button === 1) return;
      ev.preventDefault();
      var slug = chip.dataset.b;
      setzeZielgruppe("unternehmen");
      setzeBranche(slug, slug !== brancheWert() || ohneBranche !== (slug === "") || !$$("input[data-id]:checked").length);
      ohneBranche = slug === "";
      gehe(1, "bausteine");
      return;
    }
    var pk = t.closest(".ka-pfad-knopf");
    if (pk) { gehe(1, pk.dataset.ziel); return; }
    if (t.closest(".ka-aendern")) { gehe(1, ansicht); return; }
    var pf = t.closest(".ka-pf-knopf");
    if (pf) {
      var art = pf.closest(".ka-pf"), auf = pf.getAttribute("aria-expanded") !== "true";
      pf.setAttribute("aria-expanded", auf ? "true" : "false");
      art.classList.toggle("offen", auf);
      art.classList.remove("on");
      if (auf) { void art.offsetWidth; art.classList.add("on"); }
      return;
    }
    var sk = t.closest(".schritte-knopf");
    if (sk) gehe(Number(sk.dataset.ziel), ansicht);
  });
  W.addEventListener("change", function (ev) {
    var t = ev.target;
    if (t && t.name === "einrichtung-art") {
      var cb = $("#einrichtung"), soll = t.value === "uns";
      if (cb.checked !== soll) { cb.checked = soll; melde(cb, "change"); }
    }
    if (t && t.matches && t.matches("input[data-id]")) zustandKarten(true, t.closest(".karte"));
    if (t && t.matches && t.matches("[data-staffel]")) preise();
  });
  $("#schritt-weiter").addEventListener("click", function () {
    if (aktuell === 1) { if (pruefeSchritt1()) gehe(2, ansicht); return; }
    if (!pruefeSchritt1()) { zeige(1, ansicht, false); ersetze(1, ansicht); return; }
    speichern();
    location.href = "/gespraech/";   // AVV: bis Lionels Ok keine Bestellung, nur Gespräch anfragen (30.12.2026)
  });
  $("#schritt-zurueck").addEventListener("click", function () {
    if (history.state && history.state.ka && history.state.tiefe > 0) { history.back(); return; }
    gehe(1, aktuell === 2 ? ansicht : ELTERN[ansicht]);
  });
  window.addEventListener("popstate", function (ev) {
    var st = ev.state && ev.state.ka ? ev.state : null, n, a;
    if (st) {
      n = st.schritt; a = st.ansicht; tiefe = st.tiefe || 0; ohneBranche = !!st.ohne;
      if (a === "bausteine" && (st.branche || "") !== brancheWert()) setzeBranche(st.branche || "", false);
    } else {
      var q = new URLSearchParams(location.search);
      n = q.get("schritt") === "2" ? 2 : 1;
      a = q.get("branche") !== null ? "bausteine" : (q.get("fuer") || q.get("zielgruppe")) === "gemeinde" ? "gemeinde" : q.get("fuer") === "unternehmen" ? "branche" : "wer";
    }
    if (n === 2 && !pruefeSchritt1()) n = 1;
    fehlerLeeren();
    zeige(n, a, true);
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
  W.addEventListener("input", function (ev) {
    speichern(); meldungenNachfuehren();
    if (ev.target && ev.target.id === "g-einwohner") stufe();
  });
  W.addEventListener("change", function () {
    speichern();
    meldungenNachfuehren();
    if (aktuell === 2) { einrichtungKarte(); paket(); }
  });
  // konfigurator.js schreibt #positionen nach jeder Änderung neu: dann die Live-Summe nachführen
  if (window.MutationObserver) new MutationObserver(function () { summe(); }).observe($("#positionen"), {childList: true, subtree: true, characterData: true});

  // Hinweis für Besucher der französischen, italienischen und englischen Seiten: Konfigurator nur auf Deutsch
  (function () {
    var ref = (document.referrer.match(/^https?:\/\/[^/]+\/(fr|it|en)\//) || [])[1];
    var l = ref || (navigator.language || "").slice(0, 2).toLowerCase();
    var h = $("#ka-sprache");
    if (D.sprache && D.sprache[l] && h) { h.textContent = D.sprache[l]; h.lang = l; h.hidden = false; }
  })();

  // ---- Start: Ansicht sofort aus der Adresse, Auswahl erst, wenn konfigurator.js die Bausteine gezeichnet hat ----
  var fuer = such.get("fuer") || such.get("zielgruppe"), br = such.get("branche"), st0 = history.state && history.state.ka ? history.state : null;
  var vorlaeufig = such.get("k") || such.get("schritt") ? null : st0 ? st0.ansicht : br !== null ? "bausteine" : fuer === "gemeinde" ? "gemeinde" : fuer === "unternehmen" ? "branche" : "wer";
  if (vorlaeufig) {
    W.setAttribute("data-ansicht", vorlaeufig);
    $("#ka-titel").textContent = (D.ansichten[vorlaeufig] || {}).titel || "";
    $("#schritt-weiter").hidden = vorlaeufig === "wer" || vorlaeufig === "branche";
  }
  var versuche = 0;
  function start() {
    if (!$("#bausteine input[data-id]") && versuche++ < 100) { setTimeout(start, 100); return; }
    karten();
    var k = such.get("k") ? ausK(such.get("k")) : null, n = 1, a = "wer", z = gespeichert();
    if (k) {
      anwenden(k); n = 2; a = k.zielgruppe === "gemeinde" ? "gemeinde" : "bausteine"; ohneBranche = !k.branche;
    } else if (st0) {   // neu geladen oder mit Zurück auf die Seite gekommen
      anwenden(z); n = st0.schritt; a = st0.ansicht; tiefe = st0.tiefe || 0; ohneBranche = !!st0.ohne;
    } else if (br !== null) {
      var slug = br === "andere" ? "" : br, bekannt = slug === "" || Object.prototype.hasOwnProperty.call(D.namen || {}, slug);
      setzeZielgruppe("unternehmen");
      if (bekannt) { ohneBranche = slug === ""; setzeBranche(slug, true); a = "bausteine"; } else a = "branche";
    } else if (fuer === "gemeinde") {
      setzeZielgruppe("gemeinde"); a = "gemeinde";
    } else if (fuer === "unternehmen") {
      setzeZielgruppe("unternehmen"); a = "branche";
    } else if (such.get("schritt")) {   // ältere Adressen ?schritt=1|2: Auswahl aus dem Speicher
      anwenden(z); n = such.get("schritt") === "2" ? 2 : 1;
      a = z && z.ansicht && z.ansicht !== "wer" ? z.ansicht : z && z.zielgruppe === "gemeinde" ? "gemeinde" : z ? "bausteine" : "wer";
      ohneBranche = !!(z && !z.branche);
    } else if (z) {
      anwenden(z);   // ohne Parameter: frühere Auswahl bleibt erhalten, der Besucher beginnt bei der Wahl Gemeinde/Unternehmen
      ohneBranche = !z.branche;
    }
    ordne(brancheWert());
    zustandKarten(false);
    preise();
    stufe();
    bereit = true;
    setTimeout(function () {   // nach dem Neuberechnen durch konfigurator.js
      if (n === 2 && !pruefeSchritt1()) { n = 1; fehlerLeeren(); }
      if (n === 1 && a === "bausteine" && zg() !== "unternehmen") a = "gemeinde";
      ersetze(n, a);
      zeige(n, a, false);
      speichern();
    }, 0);
  }
  fetch(W.dataset.assets + "katalog.json").then(function (r) { return r.json(); }).then(function (k) {
    KAT = k; preise(); summe(); if (aktuell === 2) einrichtungKarte();
  }).catch(function () {});
  start();
})();
