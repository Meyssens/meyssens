/* Konfigurator (Gerüst von web). Daten: katalog.json, startbereitschaft.json; Rechnen: MeyssensPreis (preis.js, gleich wie der Server).
   Übergabe: <app>/start?k=<base64url(JSON)> nach SCHNITTSTELLEN.md 3.1. Keine Preise im Code. */
(function () {
  const W = document.getElementById("konfigurator"), A = W.dataset.assets, APP = W.dataset.app;
  const $ = s => W.querySelector(s); let KAT, START, wahl = {};
  const esc = s => String(s).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
  const b64url = s => btoa(String.fromCharCode(...new TextEncoder().encode(s))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  const zg = () => W.querySelector('input[name="zielgruppe"]:checked').value;

  function startLabel(id) {
    const e = (START.bausteine || {})[id] || {modus: "wir_richten_ein", werktage: 10};
    const w = e.werktage || e.werktage_auftrag;
    return `<span class="marke ${e.modus}">${e.modus === "sofort" ? "Selbst einrichten" : "Wir richten ein"}</span>
            <span class="klein">${esc(START.texte[e.modus].replace("{werktage}", w))}</span>`;
  }
  function karten() {
    $("#bausteine").innerHTML = KAT.bausteine.filter(b => b.zielgruppe === "unternehmen" && b.sichtbar !== "nur_branchenseite").map(b => {   // E-156: nur auf der Branchenseite
      const bald = b.status !== "verfuegbar";
      const opt = b.staffeln.map(s => `<option value="${s.id}">bis ${s.bis.toLocaleString("de-CH")} ${esc(s.bis === 1 && b.einheit_einzahl ? b.einheit_einzahl : b.einheit)}: ${MeyssensPreis.chf(s.preis_monat_rappen)} pro Monat</option>`).join("");
      const extra = (b.enthaelt || []).concat((b.enthaelt_bald || []).map(x => x + " (bald)"));
      return `<div class="karte" ${bald ? 'aria-disabled="true"' : ""}>
        <label class="zeile"><input type="checkbox" data-id="${b.id}" ${bald ? "disabled" : ""}> <strong>${esc(b.name)}</strong>${bald ? " (bald verfügbar)" : ""}</label>
        <p class="klein">${esc(b.kurz)}</p>${extra.length ? `<p class="klein">Enthalten: ${extra.map(esc).join("; ")}</p>` : ""}
        <label for="st-${b.id}">Grösse</label><select id="st-${b.id}" data-staffel="${b.id}" ${bald ? "disabled" : ""}>${opt}</select>
        <p>${startLabel(b.id)}</p></div>`;
    }).join("");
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
    $("#teil-unternehmen").hidden = zg() !== "unternehmen"; $("#teil-gemeinde").hidden = zg() !== "gemeinde";
    $("#zahlweise-wahl").hidden = zg() === "gemeinde"; $("#zahlweise-gemeinde").hidden = zg() !== "gemeinde";   // E-75: Gemeinden nur Jahresrechnung
    const k = konfiguration(), weiter = $("#weiter"), m = $("#meldung");
    const e = KAT.einrichtung_durch_uns || {};
    $("#einrichtung-preis").textContent = zg() === "gemeinde" ? MeyssensPreis.chf(e.gemeinde.preis_rappen)
      : "ab " + MeyssensPreis.chf(e.unternehmen.staffeln[0].preis_rappen) + " (je nach Anzahl Bausteine)";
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
      if (a.einmalig_rappen) z += `<tr><td>Einrichtung durch uns, einmalig</td><td class="zahl">${MeyssensPreis.chf(a.einmalig_rappen)}</td></tr>`;
      $("#positionen").innerHTML = `<table>${z}</table><p class="klein">${a.hinweise.map(esc).join(" ")}</p>`;
      weiter.href = `${APP}/start?k=${b64url(JSON.stringify(k))}`; weiter.setAttribute("aria-disabled", "false");
      if (zg() === "gemeinde") { const gi = START.gemeinde.instanz; $("#g-label").textContent = START.texte[gi.modus].replace("{werktage}", gi.werktage) + " " + gi.text; }
    } catch (err) {
      $("#positionen").innerHTML = ""; m.textContent = err.code === "leer" ? "" : (err.text || err.message);
      weiter.href = "#"; weiter.setAttribute("aria-disabled", "true");
    }
  }
  Promise.all([fetch(A + "katalog.json").then(r => r.json()), fetch(A + "startbereitschaft.json").then(r => r.json())]).then(([k, s]) => {
    KAT = k; START = s; karten();
    W.addEventListener("input", rechnen); W.addEventListener("change", rechnen); rechnen();
    fetch(APP + "/api/v1/status").then(r => r.json()).then(st => { if (st.hinweis) $("#betrieb-hinweis").textContent = st.hinweis; }).catch(() => {});
  }).catch(() => { $("#meldung").textContent = "Die Preise konnten nicht geladen werden. Bitte Seite neu laden."; });
})();
