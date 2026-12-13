/* Branchenseiten im Tiefenausbau: Zeilen der Beispiel-Dokumente erscheinen nacheinander, einmal, wenn das Dokument im Bild ist.
   Ohne JavaScript, ohne IntersectionObserver und bei reduzierter Bewegung steht sofort der Endzustand. */
(function () {
  var doks = [].slice.call(document.querySelectorAll("[data-tb-dok]"));
  var still = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  function alle(d) { d.querySelectorAll(".tb-z").forEach(function (z) { z.classList.add("an"); }); }
  if (still || !("IntersectionObserver" in window)) { doks.forEach(alle); return; }
  var io = new IntersectionObserver(function (e) {
    e.forEach(function (x) {
      if (!x.isIntersecting) return;
      io.unobserve(x.target);
      x.target.querySelectorAll(".tb-z").forEach(function (z, i) { setTimeout(function () { z.classList.add("an"); }, 350 + i * 450); });
    });
  }, {threshold: 0.35});
  doks.forEach(function (d) { io.observe(d); });
})();
