/* Startseite: Pferd einmal abspielen (Vorlage zus/Lionel 30.12.2026). Lädt nur das Video des Geräts (Computer pferd.mp4, Handy pferd-handy.mp4).
   Bei «Bewegung reduzieren», Datensparen oder wenn etwas nicht klappt, bleibt das Schlussbild stehen. */
(function () {
  var s = document.querySelector('.held-pferd'); if (!s) return;
  var b = s.querySelector('.hp-bild'), uhr, mal = null, v;
  try {
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    if (navigator.connection && navigator.connection.saveData) return;
  } catch (e) { return; }
  var handy = matchMedia('(max-width: 760px)').matches;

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

  if (handy) {
    var cv = s.querySelector('.hp-canvas'); if (!cv) return;
    v = document.createElement('video');
    v.muted = true; v.playsInline = true; v.setAttribute('playsinline', ''); v.setAttribute('aria-hidden', 'true'); v.preload = 'auto';
    v.style.cssText = 'position:absolute;width:1px;height:1px;opacity:0;pointer-events:none';
    v.src = '/assets/start-pferd/pferd-handy.mp4?v=3s'; s.appendChild(v);
    try { mal = freigestellt(cv, v); } catch (e) { mal = null; }
    if (!mal) { v.removeAttribute('src'); v.load(); return; }
  } else {
    v = s.querySelector('.hp-video'); if (!v) return;
    v.preload = 'auto'; v.src = v.getAttribute('data-src');
  }

  function ende() { clearTimeout(uhr); b.classList.remove('laeuft'); }
  function bild() { if (v.readyState >= 2 && mal) { try { mal(); } catch (e) { ende(); return; } } if (!v.paused && !v.ended) requestAnimationFrame(bild); }
  v.addEventListener('ended', ende); v.addEventListener('error', ende);
  // Schlussbild erst ausblenden, wenn das Video wirklich läuft; startet es nicht innert 3 s, bleibt das Schlussbild.
  v.addEventListener('playing', function () { clearTimeout(uhr); b.classList.add('laeuft'); if (mal) bild(); });
  uhr = setTimeout(function () { try { v.pause(); } catch (e) {} ende(); }, 3000);
  try { v.currentTime = 0; } catch (e) {}
  var p = v.play(); if (p && p.catch) p.catch(ende);
})();
