// Foglio 3D: carta morbida in WebGL (Three.js), dentro la stanza (luogo3d.js). La scrittura è dipinta sulla carta,
// quindi si curva con lei. API: window.PAPER = { setText, kick, fold, unfold }.
import * as THREE from 'https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js';
import { creaLuogo } from './luogo3d.js';

const holder = document.getElementById('sheet');           // il foglio DOM resta come "sagoma" invisibile
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
let renderer;
try {
  renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' });
} catch (e) { renderer = null; }
if (!renderer || !renderer.getContext()) throw new Error('niente WebGL: resta il foglio classico');

let S = 2;                       // risoluzione della texture, ricalcolata in build()
let K = 1, CW = 0, CH = 0;       // K: ingrandimento del foglio sugli schermi grandi; CW x CH: misura a video
const gl = renderer.domElement;
gl.id = 'paper3d';
Object.assign(gl.style, { position: 'fixed', inset: 0, width: '100%', height: '100%', pointerEvents: 'none', zIndex: 0 });
document.querySelector('.stage').before(gl);
document.body.classList.add('gl');
renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
renderer.autoClear = false;
gl.addEventListener('webglcontextlost', e => { e.preventDefault(); document.body.classList.remove('gl'); });
gl.addEventListener('webglcontextrestored', () => { document.body.classList.add('gl'); mesh = null; fit(); });

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(35, 1, 1, 8000);
const luogo = creaLuogo(THREE, reduce);

// ── texture: carta (in cache) + scrittura (ridisegnata quando cambia)
const tex = document.createElement('canvas'), tg = tex.getContext('2d');
const bg = document.createElement('canvas'), bgg = bg.getContext('2d', { willReadFrequently: true });
let texture = new THREE.CanvasTexture(tex);
texture.colorSpace = THREE.SRGBColorSpace; texture.anisotropy = 8;
let PW = 560, PH = 440;

let seed = 7;
const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
function paintPaper() {
  bg.width = tex.width = PW * S; bg.height = tex.height = PH * S;
  const g = bgg; g.setTransform(S, 0, 0, S, 0, 0); seed = 7;
  g.globalCompositeOperation = 'source-over'; g.clearRect(0, 0, PW, PH);
  g.fillStyle = '#f6ead3'; g.fillRect(0, 0, PW, PH);
  let gr = g.createRadialGradient(PW * .3, PH * .2, 10, PW * .3, PH * .2, PW * .9);
  gr.addColorStop(0, 'rgba(255,253,246,.7)'); gr.addColorStop(1, 'rgba(255,253,246,0)'); g.fillStyle = gr; g.fillRect(0, 0, PW, PH);
  gr = g.createRadialGradient(PW * .85, PH * .95, 10, PW * .85, PH * .95, PW * .7);
  gr.addColorStop(0, 'rgba(176,118,52,.26)'); gr.addColorStop(1, 'rgba(176,118,52,0)'); g.fillStyle = gr; g.fillRect(0, 0, PW, PH);
  const im = g.getImageData(0, 0, PW * S, PH * S);               // grana
  for (let i = 0; i < im.data.length; i += 4) { const n = (Math.random() - .5) * 18; im.data[i] += n; im.data[i + 1] += n; im.data[i + 2] += n * .9; }
  g.putImageData(im, 0, 0);
  for (let i = 0; i < 90; i++) {                                 // fibre
    const x = rnd() * PW, y = rnd() * PH, l = 6 + rnd() * 18, a = rnd() * Math.PI;
    g.strokeStyle = `rgba(120,100,70,${(.05 + rnd() * .08).toFixed(3)})`; g.lineWidth = .5;
    g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + Math.cos(a) * l * .5 + rnd() * 3, y + Math.sin(a) * l * .5 + rnd() * 3, x + Math.cos(a) * l, y + Math.sin(a) * l); g.stroke();
  }
  for (let y = 34 + 44; y < PH - 24; y += 44) {                  // righe a china
    g.lineWidth = .9;
    for (let x = 6; x < PW - 6; x += 16) {
      g.strokeStyle = `rgba(70,92,160,${(.18 + rnd() * .12).toFixed(3)})`;
      g.beginPath(); g.moveTo(x, y + (rnd() - .5) * 1.1); g.lineTo(Math.min(x + 17, PW - 6), y + (rnd() - .5) * 1.1); g.stroke();
    }
  }
  [28, 32].forEach((mx0, k) => {                                  // margine rosso
    g.strokeStyle = `rgba(196,62,58,${k ? .28 : .42})`; g.lineWidth = k ? .7 : 1;
    g.beginPath(); for (let y = 0; y <= PH; y += 14) { const x = mx0 + (rnd() - .5) * 1.2; y ? g.lineTo(x, y) : g.moveTo(x, y); } g.stroke();
  });
  const d = new Date(), dd = `${String(d.getDate()).padStart(2, '0')} · ${String(d.getMonth() + 1).padStart(2, '0')} · ${d.getFullYear()}`;
  g.save(); g.translate(PW - 28, 30); g.rotate(-.035); g.font = '500 20px Caveat, cursive'; g.textAlign = 'right';
  g.fillStyle = 'rgba(80,78,74,.55)'; g.fillText(dd, 0, 0); g.restore();
  // una macchia di tazza, in alto a destra, appena accennata
  g.save(); g.translate(PW * .83, PH * .27); g.scale(1, .94);
  [[46, 3.2, .13, .3, 5.4], [43, 1.2, .1, 2.2, 6.9], [48, .8, .08, 4.1, 5.9]].forEach(([r, lw, a, from, to]) => {
    g.strokeStyle = `rgba(139,86,36,${a})`; g.lineWidth = lw; g.beginPath(); g.arc(0, 0, r, from, to); g.stroke();
  });
  g.restore();
  deckle(g);
}
// bordo irregolare, come carta strappata a mano
function deckle(g) {
  const pts = [];
  const side = (x0, y0, x1, y1, nx, ny, rough) => {
    const len = Math.hypot(x1 - x0, y1 - y0), n = Math.ceil(len / 7);
    for (let i = 0; i < n; i++) {
      const k = i / n, d = 1 + Math.abs(Math.sin(k * 9.3 + x0 + y1)) * 2.2 + rnd() * rough;
      pts.push([x0 + (x1 - x0) * k + nx * d, y0 + (y1 - y0) * k + ny * d]);
    }
  };
  side(0, 0, PW, 0, 0, 1, 5.5);                 // il lato strappato è quello in alto
  side(PW, 0, PW, PH, -1, 0, 1.6);
  side(PW, PH, 0, PH, 0, -1, 2.2);
  side(0, PH, 0, 0, 1, 0, 1.6);
  g.globalCompositeOperation = 'destination-in';
  g.beginPath(); pts.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y)); g.closePath(); g.fillStyle = '#000'; g.fill();
  g.globalCompositeOperation = 'source-over';
}

// scrittura: ogni lettera ha la sua piccola inclinazione e il suo istante di nascita (inchiostro che scorre)
let chars = [], caretOn = true, dirty = true;
const jit = i => { let x = Math.sin(i * 12.9898) * 43758.5453; return x - Math.floor(x); };
function setText(t) {
  const now = performance.now();
  const next = [...t];
  if (next.length < chars.length || next.slice(0, chars.length).join('') !== chars.map(c => c.c).join('')) {
    chars = next.map((c, i) => ({ c, born: now - 1000, i }));    // cancellazione: niente animazione
  } else {
    for (let i = chars.length; i < next.length; i++) chars.push({ c: next[i], born: now + (i - chars.length) * 25, i });
  }
  dirty = true;
}
function paintText(now) {
  tg.setTransform(1, 0, 0, 1, 0, 0);
  tg.clearRect(0, 0, tex.width, tex.height);
  tg.drawImage(bg, 0, 0);
  tg.setTransform(S, 0, 0, S, 0, 0);
  let size = 34;
  const left = 44, right = PW - 30, top = 34 + 44 - 10, lh = 44, maxLines = Math.floor((PH - 60 - top) / lh) + 1;
  const layout = sz => {                                          // a capo per parole
    tg.font = `500 ${sz}px Caveat, cursive`;
    const pos = []; let x = left, line = 0; const text = chars.map(c => c.c).join('');
    const words = text.split(/(\s+)/); let k = 0;
    for (const w of words) {
      if (w === '\n' || w.includes('\n')) { for (const ch of w) { pos[k++] = null; if (ch === '\n') { line++; x = left; } } continue; }
      const ww = tg.measureText(w).width;
      if (!/^\s+$/.test(w) && x + ww > right && x > left) { line++; x = left; }
      for (const ch of w) {
        const cw = tg.measureText(ch).width;
        if (x + cw > right && x > left && !/\s/.test(ch)) { line++; x = left; }
        pos[k++] = [x, top + line * lh * (sz / 34)]; x += cw;
      }
    }
    return { pos, lines: line + 1, end: [x, top + line * lh * (sz / 34)] };
  };
  let L = layout(size);
  while (L.lines > maxLines && size > 18) { size -= 2; L = layout(size); }
  tg.textBaseline = 'alphabetic';
  chars.forEach((ch, i) => {
    const p = L.pos[i]; if (!p || /\s/.test(ch.c)) return;
    const age = now - ch.born; if (age < 0) return;
    const k = Math.min(1, age / 220);
    const w = tg.measureText(ch.c).width;
    tg.save(); tg.translate(p[0], p[1] + (jit(i) - .5) * 2); tg.rotate((jit(i + 7) - .5) * .05);
    tg.beginPath(); tg.rect(-2, -size, (w + 4) * k, size * 1.5); tg.clip();
    tg.fillStyle = `rgba(29,35,68,${(.82 + jit(i + 3) * .18).toFixed(2)})`;
    tg.shadowColor = 'rgba(29,35,68,.35)'; tg.shadowBlur = 1.2;
    tg.fillText(ch.c, 0, 0); tg.restore();
    if (k < 1) dirty = true;
  });
  if (caretOn && !folding) { tg.fillStyle = 'rgba(29,35,68,.8)'; tg.fillRect(L.end[0] + 2, L.end[1] - size * .78, 2, size * .9); }
  texture.needsUpdate = true;
}
setInterval(() => { caretOn = !caretOn; dirty = true; }, 530);

// ── la carta: piano suddiviso, deformato nello shader (curva, onda, angolo sollevato, piega a metà)
const uniforms = {
  map: { value: texture }, uTime: { value: 0 }, uKick: { value: 0 }, uFold: { value: 0 }, uFade: { value: 1 },
  uW: { value: PW }, uH: { value: PH }, uMouse: { value: new THREE.Vector2() }, uCurl: { value: 80 }, uSway: { value: 0 },
  uTint: { value: new THREE.Color(getComputedStyle(document.documentElement).getPropertyValue('--L-chiaro').trim() || '#ff9a8f') },
};
const material = new THREE.ShaderMaterial({
  uniforms, transparent: true, side: THREE.DoubleSide,
  vertexShader: `
    uniform float uTime, uKick, uFold, uW, uH, uCurl, uSway; uniform vec2 uMouse;
    varying vec2 vUv; varying vec3 vN; varying float vLift;
    vec3 disp(vec2 p) {
      float nx = p.x / (uW * .5), ny = p.y / (uH * .5);
      float z = nx * nx * 20.0 - ny * ny * 5.0;                          // curva morbida
      z += sin(nx * 2.2 + uTime * 1.25 + ny * .9) * 11.0 + sin(ny * 2.4 - uTime * .9) * 6.0 + sin((nx - ny) * 4.2 + uTime * 1.9) * 2.6;
      z += uKick * sin(nx * 6.0 + ny * 3.0 - uTime * 15.0) * 11.0;       // fremito al tasto
      z += uSway * (nx * nx - .3) * 60.0 * (.6 - ny * .4);               // si piega quando si muove di fretta
      float d = distance(vec2(nx, ny), uMouse); z += exp(-d * d * 2.2) * 20.0;
      vec2 q = p;
      q.x += sin(ny * 2.6 + uTime * 1.05) * 3.4;                         // anche i bordi ondeggiano
      q.y += sin(nx * 2.1 - uTime * .85) * 4.0;
      // angolo in basso a destra arrotolato (cilindro)
      vec2 n = vec2(.64, -.768), corner = vec2(uW * .5, -uH * .5);
      float s = dot(p - corner, n) + uCurl, R = max(10.0, uCurl * .3);
      if (s > 0.0) {
        float a = s / R;
        if (a < 3.14159) { q += n * (R * sin(a) - s); z += R * (1.0 - cos(a)); }
        else { q += n * (-(s - 3.14159 * R) - s); z += 2.0 * R + (s - 3.14159 * R) * .12; }
      }
      return vec3(q, z);
    }
    vec3 fold(vec3 P) {                                                  // piega a metà sul lato verticale centrale
      if (P.x <= 0.0) return P;
      float a = uFold * 3.05;
      return vec3(P.x * cos(a) - P.z * sin(a), P.y, P.x * sin(a) + P.z * cos(a));
    }
    void main() {
      vUv = uv;
      vec3 P = disp(position.xy);
      vLift = P.z;
      vec3 dx = disp(position.xy + vec2(1.5, 0.0)) - P, dy = disp(position.xy + vec2(0.0, 1.5)) - P;
      vec3 N = normalize(cross(dx, dy));
      P = fold(P);
      if (position.x > 0.0) { float a = uFold * 3.05; N = vec3(N.x * cos(a) - N.z * sin(a), N.y, N.x * sin(a) + N.z * cos(a)); }
      vN = normalize(normalMatrix * N);
      gl_Position = projectionMatrix * modelViewMatrix * vec4(P, 1.0);
    }`,
  fragmentShader: `
    uniform sampler2D map; uniform float uFade; uniform vec3 uTint;
    varying vec2 vUv; varying vec3 vN; varying float vLift;
    void main() {
      vec4 t = texture2D(map, vUv);
      if (t.a < .02) discard;
      vec3 L = normalize(vec3(-.3, .7, .75));                            // la lampada, dall'alto
      vec3 N = gl_FrontFacing ? vN : -vN;
      float dif = clamp(dot(N, L), 0.0, 1.0);
      vec3 base = gl_FrontFacing ? t.rgb : mix(vec3(.80, .70, .55), t.rgb, .12);
      vec3 col = base * (.34 + .86 * dif);
      col += base * uTint * pow(1.0 - clamp(N.z, 0.0, 1.0), 1.4) * .45;  // la luce della stanza sui bordi che girano
      col *= 1.05 - .16 * smoothstep(.35, .95, distance(vUv, vec2(.45, .66)));
      gl_FragColor = vec4(col, t.a * uFade);
      #include <colorspace_fragment>
    }`,
});

// ombra morbida: stacca il foglio dalla stanza
const shadowTex = (() => {
  const c = document.createElement('canvas'); c.width = c.height = 256;
  const g = c.getContext('2d'); g.shadowColor = '#000'; g.shadowBlur = 34; g.shadowOffsetX = 512;
  g.fillStyle = '#000'; g.fillRect(-512 + 46, 46, 164, 164);
  return new THREE.CanvasTexture(c);
})();
const shadow = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: shadowTex, transparent: true, opacity: .62, depthWrite: false }));
shadow.renderOrder = -1; scene.add(shadow);
let mesh;
function build() {
  CW = holder.offsetWidth; CH = holder.offsetHeight;
  // il foglio si disegna come un 470x320 e si ingrandisce tutto insieme: carta, righe e scrittura
  K = Math.max(1, Math.min(CW / 470, CH / 320));
  PW = Math.round(CW / K); PH = Math.round(CH / K);
  S = Math.min(4, Math.max(2, Math.ceil(K * Math.min(devicePixelRatio || 1, K > 1 ? 2 : 3))));
  uniforms.uW.value = PW; uniforms.uH.value = PH;
  if (mesh) { mesh.geometry.dispose(); scene.remove(mesh); }
  mesh = new THREE.Mesh(new THREE.PlaneGeometry(PW, PH, 120, 96), material);
  mesh.scale.setScalar(K);
  scene.add(mesh);
  paintPaper();
  texture.dispose();
  texture = new THREE.CanvasTexture(tex); texture.colorSpace = THREE.SRGBColorSpace; texture.anisotropy = 8;
  uniforms.map.value = texture;
  dirty = true;
}
function fit() {
  const W = innerWidth, H = innerHeight;
  renderer.setSize(W, H, false);
  luogo.resize(W, H);
  camera.aspect = W / H; camera.position.z = (H / 2) / Math.tan(THREE.MathUtils.degToRad(35 / 2)); camera.updateProjectionMatrix();
  if (!mesh || holder.offsetWidth !== CW || holder.offsetHeight !== CH) build();
}

// ── movimento: mouse, respiro, onda, piega e volo
let pz = 1, mx = 0, my = 0, kick = 0, folding = 0, foldT = 0, flyT = 0;
let rx = 0, ry = 0, vx = 0, vy = 0, drop = reduce ? 0 : 1, dropV = 0, curl = 80;
addEventListener('pointermove', e => {
  mx = e.clientX / innerWidth - .5; my = e.clientY / innerHeight - .5;
  const r = holder.getBoundingClientRect();
  uniforms.uMouse.value.set(((e.clientX - r.left) / r.width - .5) * 2, -((e.clientY - r.top) / r.height - .5) * 2);
});
const corner = new THREE.Vector2(1, -1);
const t0 = performance.now();
let last = t0;
const ease = (rate, dt) => 1 - Math.pow(1 - rate, dt * 60);
function loop(now) {
  const t = (now - t0) / 1000, dt = Math.min(.1, (now - last) / 1000); last = now;
  const r = holder.getBoundingClientRect();
  uniforms.uTime.value = reduce ? 0 : t;
  kick *= Math.pow(.94, dt * 60); uniforms.uKick.value = reduce ? 0 : kick;
  foldT += ((folding ? 1 : 0) - foldT) * (reduce ? 1 : ease(.06, dt)); uniforms.uFold.value = foldT;
  flyT += ((folding ? 1 : 0) - flyT) * (reduce ? 1 : ease(folding ? .025 : .12, dt));
  const fly = Math.max(0, flyT - .35) / .65;
  uniforms.uFade.value = 1 - fly;
  mesh.visible = fly < .995;
  // molle: il foglio insegue il mouse, lo supera un poco e torna; all'arrivo cade dall'alto e si assesta
  const passi = Math.max(1, Math.ceil(dt / .02)), h = dt / passi;       // piccoli passi: si assesta anche se il telefono è lento
  for (let i = 0; i < passi; i++) {
    vx += ((my * .42 - rx) * 38 - vx * 5.5) * h; rx += vx * h;
    vy += ((mx * .55 - ry) * 38 - vy * 5.5) * h; ry += vy * h;
    dropV += (-drop * 34 - dropV * 6) * h; drop += dropV * h;
  }
  uniforms.uSway.value = reduce ? 0 : Math.max(-.6, Math.min(.6, vy * .55 + dropV * .12));
  const nearCorner = Math.max(0, 1 - uniforms.uMouse.value.distanceTo(corner) / 1.1);
  curl += ((PW * (.16 + nearCorner * .13) + (reduce ? 0 : Math.sin(t * .8) * 7) + kick * 10) - curl) * ease(.08, dt);
  uniforms.uCurl.value = curl * (1 - foldT);
  const px = r.left + r.width / 2 - innerWidth / 2;
  const py = -(r.top + r.height / 2 - innerHeight / 2) + (reduce ? 0 : Math.sin(t * 1.1) * 7);
  pz += ((window.paperZoom || 1) - pz) * (reduce ? 1 : ease(.16, dt));
  mesh.scale.setScalar(K * pz);
  // ingrandito va al centro; se esce dallo schermo si esplora muovendo il mouse (o il dito)
  const q = Math.min(1, (pz - 1) / .3);
  const zx = px * (1 - q) - mx * Math.max(0, CW * pz - innerWidth + 40) * 1.2;
  const zy = py * (1 - q) + my * Math.max(0, CH * pz - innerHeight + 80) * 1.2;
  mesh.position.set(zx, zy + drop * innerHeight * .55 + fly * 260, fly * 180 + kick * 8);
  mesh.rotation.set(rx + (reduce ? 0 : Math.sin(t * .9) * .045) - fly * .6 - drop * .7, ry + (reduce ? 0 : Math.cos(t * .7) * .06),
    -.028 + (reduce ? 0 : Math.sin(t * .55) * .012) + fly * .3 + drop * .2);
  shadow.visible = mesh.visible;
  shadow.scale.set(CW * 1.5 * pz, CH * 1.55 * pz, 1);
  shadow.position.set(zx - ry * 90, zy - 44 + rx * 60, -110);
  shadow.material.opacity = .6 * (1 - fly) * (1 - foldT * .5) * (1 - Math.min(1, Math.abs(drop)));
  luogo.update(reduce ? 0 : t, dt, !!folding, typeof cube !== 'undefined' ? cube.zoom : 1, kick);
  if (dirty) { dirty = false; paintText(performance.now()); }
  renderer.clear();
  renderer.render(luogo.scene, luogo.camera);
  renderer.clearDepth();
  renderer.render(scene, camera);
  requestAnimationFrame(loop);
}
(document.fonts ? document.fonts.load('500 34px Caveat') : Promise.resolve()).finally(() => {
  fit(); addEventListener('resize', fit); new ResizeObserver(fit).observe(holder);
  requestAnimationFrame(loop);
});

window.PAPER = {
  setText,
  kick: () => { kick = Math.min(kick + .55, 1.4); },
  fold: () => { folding = 1; },
  unfold: () => { folding = 0; },
};
