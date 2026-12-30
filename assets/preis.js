/* Meyssens Preisberechnung (Zwilling von kern/app/preis.py). Muss katalog/testfaelle.json bestehen.
   Nutzung im Browser: MeyssensPreis.angebot(katalog, konfiguration) -> Objekt oder wirft {code, text, feld}. */
(function (wurzel) {
  function fehler(code, text, feld) { var e = new Error(text); e.code = code; e.text = text; e.feld = feld || null; return e; }
  function runde5(r) { return Math.floor((r + 2.5) / 5) * 5; }
  function chf(rappen) {
    var f = (rappen / 100).toFixed(2).split("."); f[0] = f[0].replace(/\B(?=(\d{3})+(?!\d))/g, "'");
    return "CHF " + f.join(".");
  }
  function tausender(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, "'"); }
  function angebot(kat, konf) {
    if (!konf || konf.schema !== 1) throw fehler("schema", "Unbekanntes Konfigurationsschema.", "schema");
    if (konf.katalog_version && konf.katalog_version !== kat.version) throw fehler("katalog_veraltet", "Preise wurden aktualisiert. Bitte neu laden.", "katalog_version");
    var zahlweise = konf.zahlweise || "monat";
    if (zahlweise !== "monat" && zahlweise !== "jahr") throw fehler("zahlweise", "Zahlweise ist «monat» oder «jahr».", "zahlweise");
    var zg = konf.zielgruppe;
    if (zg !== "unternehmen" && zg !== "gemeinde") throw fehler("zielgruppe", "Zielgruppe fehlt.", "zielgruppe");
    if (zg === "gemeinde") {   // E-75: Gemeinden nur Jahresrechnung, kein Monatsabo
      if (konf.zahlweise === "monat") throw fehler("gemeinde_nur_jahr", "Gemeinden zahlen per Jahresrechnung; ein Monatsabo gibt es nicht.", "zahlweise");
      zahlweise = "jahr";
    }
    var nachId = {}; kat.bausteine.forEach(function (b) { nachId[b.id] = b; });
    var pos = [], ids = [], gesehen = {};
    if (zg === "gemeinde") {
      var g = konf.gemeinde || {}, ew = g.einwohner;
      if (typeof ew !== "number" || !Number.isInteger(ew) || ew < 1) throw fehler("einwohner", "Für Gemeinden ist die Einwohnerzahl Pflicht.", "einwohner");
      if (!(g.name || "").trim()) throw fehler("gemeinde_name", "Name der Gemeinde fehlt.", "gemeinde.name");
      var pakete = kat.gemeinde_pakete.slice().sort(function (a, b) { return a.bis_einwohner - b.bis_einwohner; });
      var p = pakete.find(function (p) { return ew <= p.bis_einwohner; });
      if (!p) throw fehler("menge_zu_gross", "Für Gemeinden dieser Grösse: Anfrage per Mail.", "einwohner");
      pos.push({id: p.id, staffel: null, text: p.name, preis_monat_rappen: p.preis_monat_rappen});
    }
    (konf.bausteine || []).forEach(function (w) {
      var b = nachId[w.id];
      if (!b || b.zielgruppe !== zg) throw fehler("baustein_unbekannt", "Baustein «" + w.id + "» gibt es nicht.", "bausteine");
      if (gesehen[b.id]) throw fehler("baustein_doppelt", "Baustein «" + b.name + "» ist doppelt.", "bausteine");
      gesehen[b.id] = true;
      if (b.status !== "verfuegbar") throw fehler("baustein_bald", "«" + b.name + "» ist noch nicht bestellbar.", "bausteine");
      if (b.nur_im_paket) {   // E-201 Nachtrag 3: nie einzeln, nur innerhalb eines Pakets
        var inP = kat.bausteine.filter(function (x) { return (x.paket_enthaelt || []).some(function (e) { return e.id === b.id; }); })
          .map(function (x) { return "«" + x.name + "»"; });
        throw fehler("nur_im_paket", "«" + b.name + "» gibt es nur im " + inP.join(" oder im ") + ".", "bausteine");
      }
      var s = b.staffeln.find(function (s) { return s.id === w.staffel; });
      if (!s) throw fehler("staffel_unbekannt", "Staffel für «" + b.name + "» fehlt oder ist ungültig.", "bausteine");
      var paket = (b.paket_enthaelt || []).length > 0;
      pos.push({id: b.id, staffel: s.id, text: paket ? b.name : b.name + " bis " + tausender(s.bis) + " " + b.einheit, preis_monat_rappen: s.preis_monat_rappen});
      ids.push(b.id);
    });
    var imPaket = {}, nImPaket = 0;   // E-201 Nachtrag 3: nichts doppelt (Paket + enthaltener Baustein, Pakete mit Überschneidung)
    ids.forEach(function (i) { (nachId[i].paket_enthaelt || []).forEach(function (e) {
      if (gesehen[e.id] || imPaket[e.id]) throw fehler("im_paket_enthalten", "«" + nachId[e.id].name + "» ist im «" + nachId[i].name + "» schon enthalten.", "bausteine");
      imPaket[e.id] = i; nImPaket++; }); });
    Object.keys(imPaket).forEach(function (k) { gesehen[k] = true; });
    var einzeln = ids.filter(function (i) { return !(nachId[i].paket_enthaelt || []).length; });   // Pakete ohne Bündelrabatt
    ids.forEach(function (i) { (nachId[i].braucht || []).forEach(function (n) {
      if (!gesehen[n]) throw fehler("braucht", "«" + nachId[i].name + "» braucht «" + nachId[n].name + "».", "bausteine"); }); });
    if (!pos.length) throw fehler("leer", "Bitte mindestens einen Baustein wählen.", "bausteine");
    var zw = pos.reduce(function (a, p) { return a + p.preis_monat_rappen; }, 0);
    var basis = pos.filter(function (p) { return einzeln.indexOf(p.id) >= 0; }).reduce(function (a, p) { return a + p.preis_monat_rappen; }, 0);
    var proz = 0;
    if (zg === "unternehmen") (kat.buendel_rabatt || []).slice().sort(function (a, b) { return a.ab_bausteine - b.ab_bausteine; })
      .forEach(function (r) { if (einzeln.length >= r.ab_bausteine) proz = r.prozent; });
    var total = runde5(zw - basis * proz / 100);
    var jahr = zahlweise === "jahr" ? total * (12 - ((kat.jahreszahlung || {}).rabatt_monate || 0)) : null;
    var einmalig = 0;
    if (konf.einrichtung) {
      var e = kat.einrichtung_durch_uns || {};
      if (zg === "gemeinde") einmalig = e.gemeinde.preis_rappen;
      else e.unternehmen.staffeln.slice().sort(function (a, b) { return a.ab_bausteine - b.ab_bausteine; })
        .forEach(function (st) { if ((e.unternehmen.paket_zaehlt_als_eins ? ids.length : einzeln.length + nImPaket) >= st.ab_bausteine) einmalig = st.preis_rappen; });   // ab .6: ein Paket zählt als EIN Paket
    }
    return {katalog_version: kat.version, positionen: pos, zwischensumme_rappen: zw, rabatt_prozent: proz,
            rabatt_rappen: zw - total, total_monat_rappen: total, zahlweise: zahlweise, total_jahr_rappen: jahr,
            einmalig_rappen: einmalig, erste_zahlung_rappen: (jahr || total) + einmalig,
            hinweise: [jahr ? "Jahresabo: 12 Monate zum Preis von 10, kündbar auf Ende des laufenden Abrechnungsjahres." : "Monatlich kündbar auf Ende des laufenden Abrechnungsmonats.", kat.mwst_hinweis],
            paket_vorschlag: zg === "unternehmen" ? paketVorschlag(kat, konf, total) : null};
  }
  // Lionel 28.12.: Wer einzeln so viel wählt, dass ein Paket günstiger ist, bekommt es vorgeschlagen (gleiche Regel wie preis.py)
  function paketVorschlag(kat, konf, total) {
    var wahl = {}, nachId = {}, rang = {s: 0, m: 1, l: 2}, beste = null;
    kat.bausteine.forEach(function (b) { nachId[b.id] = b; });
    (konf.bausteine || []).forEach(function (w) { wahl[w.id] = w.staffel; });
    var ids = Object.keys(wahl);
    if (!ids.length || ids.some(function (i) { return ((nachId[i] || {}).paket_enthaelt || []).length; })) return null;
    kat.bausteine.forEach(function (p) {
      var inhalt = {}; (p.paket_enthaelt || []).forEach(function (e) { inhalt[e.id] = e.staffel; });
      if (!Object.keys(inhalt).length || p.status !== "verfuegbar" || p.zielgruppe !== "unternehmen") return;
      if (!ids.every(function (i) { return i in inhalt && (rang[inhalt[i]] || 0) >= (rang[wahl[i] || "s"] || 0); })) return;
      var preis = p.staffeln[0].preis_monat_rappen;
      if (preis < total && (!beste || preis < beste.preis_monat_rappen))
        beste = {id: p.id, name: p.name, preis_monat_rappen: preis, ersparnis_rappen: total - preis,
                 zusaetzlich: Object.keys(inhalt).filter(function (i) { return !(i in wahl); }).map(function (i) { return nachId[i].name; })};
    });
    return beste;
  }
  var api = {angebot: angebot, chf: chf, runde5: runde5};
  if (typeof module !== "undefined" && module.exports) module.exports = api; else wurzel.MeyssensPreis = api;
})(typeof window !== "undefined" ? window : this);
