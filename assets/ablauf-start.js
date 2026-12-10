/* Startseite, Abschnitt «So läuft es ab» (Lionel 10.12.2026): Die Zeitlinie füllt sich beim Scrollen blau, die Schritte
   leuchten nacheinander auf und spielen ihr Vorschaubild ab. Nur zunehmend, danach keine Arbeit mehr.
   Ohne JavaScript oder mit «prefers-reduced-motion» ist alles sofort im Endzustand sichtbar. */
(function () {
  var sx = document.querySelector('[data-sx]');
  if (!sx || !('requestAnimationFrame' in window)) return;
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  var zeit = sx.querySelector('.sx-zeit');
  var schritte = [].slice.call(sx.querySelectorAll('.sx-schritt'));
  if (!zeit || !schritte.length) return;
  sx.classList.add('js');
  var p = 0, geplant = false, fertig = [], reihe = [], laeuft = false;
  // Schritte leuchten nacheinander auf, auch wenn mehrere auf einmal erreicht werden (je 280 ms Abstand)
  function weiter() {
    if (laeuft || !reihe.length) return;
    laeuft = true;
    reihe.shift().classList.add('an');
    setTimeout(function () { laeuft = false; weiter(); }, 280);
  }
  function messen() {
    geplant = false;
    var h = window.innerHeight, r = zeit.getBoundingClientRect();
    var neu = Math.min(1, Math.max(0, (h * 0.8 - r.top) / (r.height * 0.75)));
    if (neu > p) {
      p = neu;
      zeit.style.setProperty('--sx-p', p.toFixed(3));
      var n = schritte.length;
      schritte.forEach(function (s, i) { if (p >= (n > 1 ? i / (n - 1) : 0) * 0.97 && fertig.indexOf(s) < 0) { fertig.push(s); reihe.push(s); } });
      weiter();
    }
    if (p >= 1) { window.removeEventListener('scroll', planen); window.removeEventListener('resize', planen); }
  }
  function planen() { if (!geplant) { geplant = true; requestAnimationFrame(messen); } }
  window.addEventListener('scroll', planen, {passive: true});
  window.addEventListener('resize', planen);
  planen();
})();
