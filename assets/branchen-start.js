/* Startseite, Abschnitt «Abläufe für Ihre Branche» (Lionel 10.12.2026): Chips wählen die Beispielkarte ohne Seitenwechsel,
   auf dem Handy wischen Sie durch die Karten und der passende Chip folgt. Ohne JavaScript führen die Chips auf die Branchenseite. */
(function () {
  var bx = document.querySelector('[data-bx]');
  if (!bx) return;
  bx.classList.add('js');
  var chips = [].slice.call(bx.querySelectorAll('.bx-chip[data-b]'));
  var karten = [].slice.call(bx.querySelectorAll('.bx-karte'));
  var spur = bx.querySelector('.bx-spur');
  var leiste = bx.querySelector('.bx-chips');
  var mehr = bx.querySelector('.bx-mehr');
  var schmal = window.matchMedia('(max-width: 899px)');
  var ruhig = window.matchMedia('(prefers-reduced-motion: reduce)');
  var aktiv = (karten.filter(function (k) { return k.classList.contains('ist-aktiv'); })[0] || karten[0]).getAttribute('data-b');

  function weich() { return ruhig.matches ? 'auto' : 'smooth'; }
  function los(k) { k.classList.remove('bx-los'); void k.offsetWidth; k.classList.add('bx-los'); }
  function oeffne(an) {
    leiste.classList.toggle('offen', an);
    mehr.setAttribute('aria-expanded', an ? 'true' : 'false');
  }
  function zeige(b, quelle) {
    aktiv = b;
    var chip = null, karte = null;
    chips.forEach(function (c) {
      var an = c.getAttribute('data-b') === b;
      c.classList.toggle('ist-aktiv', an);
      if (an) { c.setAttribute('aria-current', 'true'); chip = c; } else c.removeAttribute('aria-current');
    });
    karten.forEach(function (k) {
      var an = k.getAttribute('data-b') === b;
      k.classList.toggle('ist-aktiv', an);
      if (an) karte = k;
    });
    if (chip && chip.classList.contains('bx-chip-weitere') && !leiste.classList.contains('offen')) oeffne(true);
    if (chip && leiste.scrollWidth > leiste.clientWidth + 1) {
      leiste.scrollTo({left: Math.max(0, chip.offsetLeft - 16), behavior: weich()});
    }
    if (karte) {
      if (schmal.matches && quelle === 'chip') {
        spur.scrollTo({left: karte.offsetLeft - parseFloat(getComputedStyle(spur).paddingLeft || 0), behavior: weich()});
      }
      los(karte);
    }
  }

  chips.forEach(function (c) {
    c.addEventListener('click', function (e) {
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.button === 1) return;
      e.preventDefault();
      zeige(c.getAttribute('data-b'), 'chip');
    });
  });
  mehr.addEventListener('click', function () { oeffne(!leiste.classList.contains('offen')); });

  // Handy: nach dem Wischen die Karte am linken Rand als aktiv übernehmen
  var warte = null;
  spur.addEventListener('scroll', function () {
    if (!schmal.matches) return;
    clearTimeout(warte);
    warte = setTimeout(function () {
      var rand = spur.scrollLeft + parseFloat(getComputedStyle(spur).paddingLeft || 0), beste = null, abstand = Infinity;
      karten.forEach(function (k) {
        var a = Math.abs(k.offsetLeft - rand);
        if (a < abstand) { abstand = a; beste = k; }
      });
      if (beste && beste.getAttribute('data-b') !== aktiv) zeige(beste.getAttribute('data-b'), 'wisch');
    }, 140);
  }, {passive: true});

  // Erste Animation, sobald der Abschnitt sichtbar wird
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (eintraege) {
      eintraege.forEach(function (e) {
        if (e.isIntersecting) {
          var k = bx.querySelector('#bx-' + aktiv);
          if (k) los(k);
          io.disconnect();
        }
      });
    }, {threshold: 0.35});
    io.observe(spur);
  }
})();
