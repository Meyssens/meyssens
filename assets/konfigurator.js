/* Konfigurator (Gerüst von web). Daten: katalog.json, startbereitschaft.json; Rechnen: MeyssensPreis (preis.js, gleich wie der Server).
   Übergabe an die App ausgeschaltet bis AVV-Ok (Lionel 30.12.2026); früher <app>/start?k=… nach SCHNITTSTELLEN.md 3.1. Keine Preise im Code. */
(function () {
  const W = document.getElementById("konfigurator"), A = W.dataset.assets, APP = W.dataset.app;
  const $ = s => W.querySelector(s); let KAT, START, wahl = {};
  const esc = s => String(s).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
  const b64url = s => btoa(String.fromCharCode(...new TextEncoder().encode(s))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  const zg = () => W.querySelector('input[name="zielgruppe"]:checked').value;

  function startLabel(id) {
    const pk = (KAT.bausteine.find(b => b.id === id) || {}).paket_enthaelt;
    if (pk && pk.length) {   // E-201 Nachtrag 3: Paket richtet sich so ein wie seine Bausteine
      const alle = pk.map(x => (START.bausteine || {})[x.id] || {modus: "wir_richten_ein", werktage: 10});
      const m = alle.every(x => x.modus === "sofort") ? "sofort" : "wir_richten_ein";
      const w = Math.max(...alle.map(x => x.werktage || x.werktage_auftrag || 0));
      return `<span class="marke ${m}">${m === "sofort" ? "Selber einrichten" : "Wir richten ein"}</span>
            <span class="klein">${esc(START.texte[m].replace("{werktage}", w))}</span>`;
    }
    const e = (START.bausteine || {})[id] || {modus: "wir_richten_ein", werktage: 10};
    const w = e.werktage || e.werktage_auftrag;
    return `<span class="marke ${e.modus}">${e.modus === "sofort" ? "Selber einrichten" : "Wir richten ein"}</span>
            <span class="klein">${esc(START.texte[e.modus].replace("{werktage}", w))}</span>`;
  }
  function karten() {
    const nach = {}; KAT.bausteine.forEach(b => { nach[b.id] = b; });
    const paket = b => (b.paket_enthaelt || []).length > 0;
    $("#bausteine").innerHTML = KAT.bausteine.filter(b => b.zielgruppe === "unternehmen" && b.sichtbar !== "nur_branchenseite"   // E-156: nur auf der Branchenseite
      && !b.nur_im_paket                                         // E-201 Nachtrag 3: nie einzeln anbieten
      && !(paket(b) && b.status !== "verfuegbar")).map(b => {    // Pakete erst zeigen, wenn bestellbar
      const bald = b.status !== "verfuegbar";
      const opt = b.staffeln.map(s => `<option value="${s.id}">${paket(b) ? "" : `bis ${s.bis.toLocaleString("de-CH")} ${esc(s.bis === 1 && b.einheit_einzahl ? b.einheit_einzahl : b.einheit)}: `}${MeyssensPreis.chf(s.preis_monat_rappen)} pro Monat</option>`).join("");
      const inhalt = (b.paket_enthaelt || []).map(e => { const x = nach[e.id], st = x && x.staffeln.find(s => s.id === e.staffel);
        return x ? `${x.name} (bis ${st.bis.toLocaleString("de-CH")} ${x.einheit})` : e.id; });
      const extra = inhalt.concat(b.enthaelt || []).concat((b.enthaelt_bald || []).map(x => x + " (bald)"));
      return `<div class="karte" ${bald ? 'aria-disabled="true"' : ""}>
        <label class="zeile"><input type="checkbox" data-id="${b.id}" ${paket(b) ? 'data-paket="' + (b.paket_enthaelt || []).map(e => e.id).join(" ") + '"' : ""} ${bald ? "disabled" : ""}> <strong>${esc(b.name)}</strong>${bald ? " (bald verfügbar)" : ""}</label>
        <p class="klein">${esc(b.kurz)}</p>${extra.length ? `<p class="klein">Enthalten: ${extra.map(esc).join("; ")}</p>` : ""}
        ${paket(b) && b.staffeln.length === 1   // E-201 N4: Paket hat nur eine Grösse, darum keine Auswahl, nur der Preis (eigene Gesamtleistung, E-211)
          ? `<input type="hidden" data-staffel="${b.id}" value="${b.staffeln[0].id}"><p class="klein">Feste Zusammenstellung</p>`
          : `<label for="st-${b.id}">Grösse</label><select id="st-${b.id}" data-staffel="${b.id}" ${bald ? "disabled" : ""}>${opt}</select>`}
        <p>${startLabel(b.id)}</p></div>`;
    }).join("");
  }
  function paketSperre() {   // E-201 Nachtrag 3: Was ein gewähltes Paket enthält, lässt sich nicht zusätzlich einzeln wählen
    const drin = new Set(); W.querySelectorAll("input[data-paket]:checked").forEach(c => c.dataset.paket.split(" ").forEach(i => drin.add(i)));
    W.querySelectorAll("input[data-id]").forEach(c => {
      if (c.dataset.paket) return;
      const imPaket = drin.has(c.dataset.id), karte = c.closest(".karte");
      if (imPaket) c.checked = false;
      c.disabled = imPaket || !!(karte && karte.getAttribute("aria-disabled") === "true");
      if (karte) karte.classList.toggle("im-paket", imPaket);
    });
  }
  function konfiguration() {
    const k = {schema: 1, katalog_version: KAT.version, zielgruppe: zg(), bausteine: [], gemeinde: null, quelle: "website/konfigurator",
               zahlweise: zg() === "gemeinde" ? "jahr" : W.querySelector('input[name="zahlweise"]:checked').value, einrichtung: $("#einrichtung").checked};
    if (k.zielgruppe === "unternehmen") {
      k.branche = $("#branche").value || null;
      W.querySelectorAll("input[data-id]:checked").forEach(c => k.bausteine.push({id: c.dataset.id, staffel: W.querySelector(`[data-staffel="${c.dataset.id}"]`).value}));
    } else {
      k.gemeinde = {name: $("#g-name").value.trim(), einwohner: parseInt($("#g-einwohner").value, 10)};
      if (window.MeyssensGemeindeKonfigurator) { Object.assign(k.gemeinde, MeyssensGemeindeKonfigurator.gemeinde());   // SCHNITTSTELLEN 7.5 (mail)
                                                 k.vorschau = MeyssensGemeindeKonfigurator.vorschau(); }
    }
    return k;
  }
  function rechnen() {
    paketSperre();
    $("#teil-unternehmen").hidden = zg() !== "unternehmen"; $("#teil-gemeinde").hidden = zg() !== "gemeinde";
    $("#zahlweise-wahl").hidden = zg() === "gemeinde"; $("#zahlweise-gemeinde").hidden = zg() !== "gemeinde";   // E-75: Gemeinden nur Jahresrechnung
    const k = konfiguration(), weiter = $("#weiter"), m = $("#meldung");
    const e = KAT.einrichtung_durch_uns || {};
    $("#einrichtung-preis").textContent = zg() === "gemeinde" ? MeyssensPreis.chf(e.gemeinde.preis_rappen)
      : "ab " + MeyssensPreis.chf(e.unternehmen.staffeln[0].preis_rappen) + (e.unternehmen.paket_zaehlt_als_eins   // Katalog .6: ein Büro-Paket zählt als 1
        ? " (je nach Anzahl Bausteine; ein Büro-Paket zählt als 1)" : " (je nach Anzahl Bausteine)");
    try {
      const a = MeyssensPreis.angebot(KAT, k); m.textContent = "";
      let z;
      if (zg() === "gemeinde") {   // nur Jahrespreis
        z = a.positionen.map(p => `<tr><td>${esc(p.text)}</td><td class="zahl">${MeyssensPreis.chf(a.total_jahr_rappen)}</td></tr>`).join("");
        z += `<tr><td><strong>Pro Jahr</strong></td><td class="zahl"><strong>${MeyssensPreis.chf(a.total_jahr_rappen)}</strong></td></tr>`;
      } else {
        z = a.positionen.map(p => `<tr><td>${esc(p.text)}</td><td class="zahl">${MeyssensPreis.chf(p.preis_monat_rappen)}</td></tr>`).join("");
        if (a.rabatt_prozent) z += `<tr><td>Bündelrabatt ${a.rabatt_prozent} %</td><td class="zahl">− ${MeyssensPreis.chf(a.rabatt_rappen)}</td></tr>`;
        z += `<tr><td><strong>Pro Monat</strong></td><td class="zahl"><strong>${MeyssensPreis.chf(a.total_monat_rappen)}</strong></td></tr>`;
        if (a.total_jahr_rappen) z += `<tr><td>Jährlich bezahlt</td><td class="zahl">${MeyssensPreis.chf(a.total_jahr_rappen)}</td></tr>`;
      }
      if (a.einmalig_rappen) z += `<tr><td>Einrichtung durch uns, einmalig, Termin nach Absprache</td><td class="zahl">${MeyssensPreis.chf(a.einmalig_rappen)}</td></tr>`;
      const pv = a.paket_vorschlag;   // Katalog .6 (Lionel 28.12.2026): Paket günstiger als die gewählten Bausteine, ohne Prozentangabe
      const vorschlag = pv ? `<div class="paket-vorschlag" role="status"><p><strong>Günstiger im Paket:</strong> ${esc(pv.name)} für ${MeyssensPreis.chf(pv.preis_monat_rappen)} pro Monat enthält alles, was Sie gewählt haben${pv.zusaetzlich.length ? ", dazu " + pv.zusaetzlich.map(esc).join(", ") : ""}. Sie zahlen ${MeyssensPreis.chf(pv.ersparnis_rappen)} pro Monat weniger.</p><button type="button" class="btn-s" data-paket-waehlen="${esc(pv.id)}">Paket übernehmen</button></div>` : "";
      $("#positionen").innerHTML = `<table>${z}</table>${vorschlag}<p class="klein">${a.hinweise.map(esc).join(" ")}</p>`;
      weiter.href = "/gespraech/"; weiter.setAttribute("aria-disabled", "false");  // AVV (Lionel 30.12.2026): kein Bestellweg, keine Übergabe an die App
      if (zg() === "gemeinde") { const gi = START.gemeinde.instanz; $("#g-label").textContent = START.texte[gi.modus].replace("{werktage}", gi.werktage) + " " + gi.text; }
    } catch (err) {
      $("#positionen").innerHTML = ""; m.textContent = err.code === "leer" ? "" : (err.text || err.message);
      weiter.href = "#"; weiter.setAttribute("aria-disabled", "true");
    }
  }
  Promise.all([fetch(A + "katalog.json").then(r => r.json()), fetch(A + "startbereitschaft.json").then(r => r.json())]).then(([k, s]) => {
    KAT = k; START = s; karten();
    W.addEventListener("input", rechnen); W.addEventListener("change", rechnen);
    W.addEventListener("click", ev => {   // «Paket wählen»: Einzelwahl durch das vorgeschlagene Paket ersetzen
      const k = ev.target.closest("[data-paket-waehlen]"); if (!k) return;
      W.querySelectorAll("input[data-id]:checked").forEach(c => { c.checked = false; });
      const p = W.querySelector(`input[data-id="${k.dataset.paketWaehlen}"]`); if (p) { p.checked = true; p.closest(".karte")?.scrollIntoView({block: "nearest"}); }
      rechnen();
    });
    rechnen();
    fetch(APP + "/api/v1/status").then(r => r.json()).then(st => { if (st.hinweis) $("#betrieb-hinweis").textContent = st.hinweis; }).catch(() => {});
  }).catch(() => { $("#meldung").textContent = "Die Preise konnten nicht geladen werden. Bitte Seite neu laden."; });
})();
