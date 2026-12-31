/* Startseite: Pferd einmal abspielen (Vorlage zus/Lionel 30.12.2026, Ablauf neu nach Lionel 31.12.2026).
   Das Inline-Skript im <head> setzt html.hp-anim, bevor gezeichnet wird: Schlussbild von Anfang an versteckt, Startbild = Bild 0
   des Videos (leer). Das Video lädt ein Inline-Skript direkt im Einstieg (nur das passende für das Gerät).
   Umgeschaltet wird erst, wenn wirklich ein Videobild gezeichnet ist. Kommt bis 1,5 s nach Seitenbeginn kein Bild, wird das
   fertige Pferd in 400 ms eingeblendet und nicht mehr abgespielt. Ohne html.hp-anim (Bewegung reduzieren, Datensparen,
   zweiter Aufruf in der Sitzung, kein JavaScript) steht sofort das fertige Pferd da. */
(function () {
  var d = document.documentElement, s = document.querySelector('.held-pferd');
  if (!s || !d.classList.contains('hp-anim')) return;
  var b = s.querySelector('.hp-bild'), v = s.querySelector('.hp-video'), cv = s.querySelector('.hp-canvas');
  var handy = matchMedia('(max-width: 760px)').matches, mal = null, gezeigt = false, aus = false, uhr;

  function merken() { try { sessionStorage.setItem('pferd_gesehen', '1'); } catch (e) {} }   // zweiter Aufruf: fertiges Pferd
  function fertig(weich) {                      // fertiges Pferd zeigen, Animation für diesen Besuch beenden
    if (aus) return; aus = true; clearTimeout(uhr); merken();
    if (!gezeigt) { try { v.pause(); v.removeAttribute('src'); v.load(); } catch (e) {} }
    // Schlussbild erst zeigen, wenn es ganz geladen und dekodiert ist (sonst baut es sich bei langsamem Netz stückweise auf)
    var img = b.querySelector('.hp-still'), los = function () {
      b.classList.add(weich ? 'hp-weich' : 'hp-ende');
      b.classList.add('hp-fertig');
      // Video/Leinwand erst wegnehmen, wenn das Schlussbild ganz eingeblendet ist: kein Blitzen
      setTimeout(function () { b.classList.remove('laeuft'); }, weich ? 450 : 300);
    };
    if (!img || (img.complete && img.naturalWidth)) { los(); return; }
    var p = img.decode ? img.decode() : null;
    if (p && p.then) p.then(los, function () { img.addEventListener('load', los); }); else img.addEventListener('load', los);
  }
  if (!v || !b) { fertig(true); return; }

  // Handy: Video mit Farbe oben und Deckkraft unten, per WebGL freigestellt.
  function freigestellt(cv, vid) {
    var g = cv.getContext('webgl', { premultipliedAlpha: true, alpha: true }); if (!g) return null;
    function sh(t, q) { var x = g.createShader(t); g.shaderSource(x, q); g.compileShader(x); return x; }
    var p = g.createProgram();
    g.attachShader(p, sh(g.VERTEX_SHADER, 'attribute vec2 a;varying vec2 u;void main(){u=vec2(a.x*.5+.5,.5-a.y*.5);gl_Position=vec4(a,0.,1.);}'));
    g.attachShader(p, sh(g.FRAGMENT_SHADER, 'precision mediump float;varying vec2 u;uniform sampler2D t;void main(){float y=clamp(u.y,.002,.998)*.5;float m=clamp((texture2D(t,vec2(u.x,y+.5)).r-.03)/.94,0.,1.);vec3 c=texture2D(t,vec2(u.x,y)).rgb-(1.-m)*.8;gl_FragColor=vec4(clamp(c,0.,m),m);}'));
    g.linkProgram(p); if (!g.getProgramParameter(p, g.LINK_STATUS)) return null; g.useProgram(p);
    g.bindBuffer(g.ARRAY_BUFFER, g.createBuffer()); g.bufferData(g.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), g.STATIC_DRAW);
    var l = g.getAttribLocation(p, 'a'); g.enableVertexAttribArray(l); g.vertexAttribPointer(l, 2, g.FLOAT, false, 0, 0);
    g.bindTexture(g.TEXTURE_2D, g.createTexture());
    [[g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE], [g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE], [g.TEXTURE_MIN_FILTER, g.LINEAR], [g.TEXTURE_MAG_FILTER, g.LINEAR]]
      .forEach(function (e) { g.texParameteri(g.TEXTURE_2D, e[0], e[1]); });
    return function () { g.texImage2D(g.TEXTURE_2D, 0, g.RGB, g.RGB, g.UNSIGNED_BYTE, vid); g.drawArrays(g.TRIANGLE_STRIP, 0, 4); };
  }
  if (handy) { try { mal = cv && freigestellt(cv, v); } catch (e) { mal = null; } if (!mal) { fertig(true); return; } }

  // Startet bis 1,5 s nach Seitenbeginn kein Videobild: fertiges Pferd weich einblenden, nie mehr abspielen.
  var rest = 1500 - (window.performance && performance.now ? performance.now() : 0);
  uhr = setTimeout(function () { if (!gezeigt) fertig(true); }, Math.max(0, rest));

  function erstesBild() {                       // erst jetzt umschalten: ein Videobild ist wirklich gezeichnet
    if (aus || gezeigt) return; gezeigt = true; clearTimeout(uhr); merken();
    if (mal) { try { mal(); } catch (e) { fertig(true); return; } }
    b.classList.add('laeuft');
  }
  function weiter() { if (aus) return; if (mal && v.readyState >= 2) { try { mal(); } catch (e) { fertig(false); return; } } if (!v.paused && !v.ended) requestAnimationFrame(weiter); }
  if (!mal && v.requestVideoFrameCallback) {    // Computer: sichtbares Video, Bild wirklich dargestellt
    v.requestVideoFrameCallback(function () { erstesBild(); });
  } else if (mal) {                             // Handy: unsichtbares Video, gezeichnet wird auf der Leinwand
    (function warte() { if (aus || gezeigt) return; if (v.currentTime > 0 && v.readyState >= 2) { erstesBild(); weiter(); } else requestAnimationFrame(warte); })();
  } else {
    v.addEventListener('timeupdate', function t() { if (v.currentTime > 0 && v.readyState >= 2) { v.removeEventListener('timeupdate', t); erstesBild(); if (mal) weiter(); } });
  }
  v.addEventListener('ended', function () { if (gezeigt) fertig(false); });
  v.addEventListener('error', function () { fertig(true); });
  var p = v.play(); if (p && p.catch) p.catch(function () { fertig(true); });
})();
