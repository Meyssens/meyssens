/* Handy kürzer (assets/handy-kurz.css): nur Browser ohne ::details-content brauchen dieses Skript. Es öffnet die Abschnitte
   <details class="hz"> und <details class="hz-frage"> am Computer (ab 761 px) und schliesst sie am Handy. */
(function () {
  if (window.CSS && CSS.supports && CSS.supports("selector(::details-content)")) return;
  if (!window.matchMedia) return;
  var m = window.matchMedia("(min-width:761px)");
  document.documentElement.classList.add("hz-alt");
  function setze() {
    [].forEach.call(document.querySelectorAll("details.hz,details.hz-frage"), function (d) { d.open = m.matches; });
  }
  setze();
  if (m.addEventListener) m.addEventListener("change", setze); else if (m.addListener) m.addListener(setze);
})();
