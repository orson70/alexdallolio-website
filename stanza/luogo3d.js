// La stanza come luogo: pavimento, pareti, soffitto, i film del taccuino appesi e proiettati.
// Usa lo stesso renderer del foglio: si disegna prima la stanza, poi la carta sopra.

export function creaLuogo(THREE, reduce) {
  const css = getComputedStyle(document.documentElement);
  const col = (n, d) => css.getPropertyValue(n).trim() || d;
  const A = col('--L-a', '#ff3b2b'), B = col('--L-b', '#a8140c'), C = col('--L-c', '#3d0806'),
        DARK = col('--L-scuro', '#170303'), CHIARO = col('--L-chiaro', '#ff9a8f');

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(DARK);
  const camera = new THREE.PerspectiveCamera(55, 1, .1, 60);
  const D = 10, H = 3.6, FRONT = 13;                 // distanza dalla parete di fondo, mezza altezza, lunghezza
  let half = 5, room = null;

  // ── texture dipinte (luce già "cotta" nelle superfici: costa pochissimo)
  const canvasTex = (w, h, paint) => {
    const c = document.createElement('canvas'); c.width = w; c.height = h;
    paint(c.getContext('2d'), w, h);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
    return t;
  };
  const rad = (g, x, y, r, stops, w, h) => {
    const gr = g.createRadialGradient(x, y, 0, x, y, r);
    stops.forEach(([o, c]) => gr.addColorStop(o, c));
    g.fillStyle = gr; g.fillRect(0, 0, w, h);
  };
  const grain = (g, w, h, amount) => {
    const im = g.getImageData(0, 0, w, h);
    for (let i = 0; i < im.data.length; i += 4) { const n = (Math.random() - .5) * amount; im.data[i] += n; im.data[i + 1] += n; im.data[i + 2] += n; }
    g.putImageData(im, 0, 0);
  };
  const wallTex = (cx, cy) => canvasTex(512, 384, (g, w, h) => {
    g.fillStyle = DARK; g.fillRect(0, 0, w, h);
    rad(g, w * cx, h * cy, w * .85, [[0, A], [.35, B], [.72, C], [1, DARK]], w, h);
    const sh = g.createLinearGradient(0, 0, 0, h);                       // ombra negli angoli alti e bassi
    sh.addColorStop(0, 'rgba(0,0,0,.55)'); sh.addColorStop(.22, 'rgba(0,0,0,0)');
    sh.addColorStop(.78, 'rgba(0,0,0,0)'); sh.addColorStop(1, 'rgba(0,0,0,.5)');
    g.fillStyle = sh; g.fillRect(0, 0, w, h);
    grain(g, w, h, 12);
  });
  const floorTex = canvasTex(512, 640, (g, w, h) => {
    g.fillStyle = DARK; g.fillRect(0, 0, w, h);
    rad(g, w * .5, h * .45, w * .75, [[0, B], [.55, C], [1, DARK]], w, h);
    for (let x = 0; x <= w; x += 32) {                                   // assi di legno lucido
      g.fillStyle = 'rgba(0,0,0,.55)'; g.fillRect(x, 0, 2, h);
      g.fillStyle = 'rgba(255,255,255,.06)'; g.fillRect(x + 2, 0, 1, h);
      for (let y = (x * 7) % 190; y < h; y += 190) { g.fillStyle = 'rgba(0,0,0,.45)'; g.fillRect(x, y, 32, 2); }
    }
    grain(g, w, h, 14);
  });
  const ceilTex = canvasTex(256, 320, (g, w, h) => {
    g.fillStyle = DARK; g.fillRect(0, 0, w, h);
    rad(g, w * .5, h * .4, w * .6, [[0, C], [1, DARK]], w, h);
    grain(g, w, h, 10);
  });
  const glow = canvasTex(256, 256, (g, w, h) => rad(g, 128, 128, 128, [[0, 'rgba(255,255,255,.9)'], [.4, 'rgba(255,255,255,.28)'], [1, 'rgba(255,255,255,0)']], w, h));
  const cone = canvasTex(256, 512, (g, w, h) => {
    for (let y = 0; y < h; y++) {
      const k = y / h, wd = 14 + k * 112, a = .5 * (1 - k) * Math.min(1, k * 6);
      const gr = g.createLinearGradient(128 - wd, 0, 128 + wd, 0);
      gr.addColorStop(0, 'rgba(255,255,255,0)'); gr.addColorStop(.5, `rgba(255,255,255,${a})`); gr.addColorStop(1, 'rgba(255,255,255,0)');
      g.fillStyle = gr; g.fillRect(128 - wd, y, wd * 2, 1);
    }
  });

  // ── i film: poster del taccuino sulle pareti
  const loader = new THREE.TextureLoader();
  let reels = [];
  const posters = new Map();
  const poster = code => {
    if (!posters.has(code)) { const t = loader.load(`/aifilms/${code}.jpg`); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; posters.set(code, t); }
    return posters.get(code);
  };
  const proj = document.getElementById('proj');
  const videoTex = new THREE.VideoTexture(proj); videoTex.colorSpace = THREE.SRGBColorSpace;

  // maschera sfumata: la proiezione si scioglie nel muro, senza bordi netti
  const sfuma = (() => {
    const c = document.createElement('canvas'); c.width = c.height = 128;
    const g = c.getContext('2d'); g.fillStyle = '#000'; g.fillRect(0, 0, 128, 128);
    g.filter = 'blur(14px)'; g.fillStyle = '#fff'; g.fillRect(24, 24, 80, 80);
    return new THREE.CanvasTexture(c);
  })();

  const add = (parent, geo, mat, x, y, z, rx = 0, ry = 0) => {
    const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.rotation.set(rx, ry, 0); parent.add(m); return m;
  };
  const light = (tex, color, opacity) => new THREE.MeshBasicMaterial({ map: tex, color, transparent: true, opacity, blending: THREE.AdditiveBlending, depthWrite: false });

  let screens = [], projection, lamp = [];
  function build() {
    if (room) { scene.remove(room); room.traverse(o => { o.geometry?.dispose(); o.material?.dispose?.(); }); }
    room = new THREE.Group(); scene.add(room); screens = []; lamp = [];
    const w = half * 2, P = (a, b) => new THREE.PlaneGeometry(a, b), M = (map, o = {}) => new THREE.MeshBasicMaterial({ map, ...o });

    add(room, P(w, H * 2), M(wallTex(.5, .42)), 0, 0, 0);                                   // fondo
    add(room, P(FRONT, H * 2), M(wallTex(.2, .45)), -half, 0, FRONT / 2, 0, Math.PI / 2);   // sinistra
    add(room, P(FRONT, H * 2), M(wallTex(.8, .45)), half, 0, FRONT / 2, 0, -Math.PI / 2);   // destra
    add(room, P(w, FRONT), M(ceilTex), 0, H, FRONT / 2, Math.PI / 2);                       // soffitto
    const floor = add(room, P(w, FRONT), M(floorTex, { transparent: true, opacity: .8, depthWrite: false }), 0, -H, FRONT / 2, -Math.PI / 2);
    floor.renderOrder = 2;

    // proiezione sulla parete di fondo (il film in movimento)
    const pm = new THREE.MeshBasicMaterial({ map: videoTex, alphaMap: sfuma, color: new THREE.Color(CHIARO), transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false });
    const pw = Math.min(w * .86, 9), ph = H * 1.6;
    projection = add(room, P(pw, ph), pm, 0, 0, .02);
    const va = 540 / 960, qa = pw / ph;                                   // ritaglio "cover"
    videoTex.repeat.set(1, Math.min(1, va / qa)); videoTex.offset.set(0, (1 - videoTex.repeat.y) / 2);

    // schermi appesi sulle due pareti, con alone e riflesso sul pavimento
    const sh = 2.9, sw = sh * 9 / 16;
    let n = 0;
    for (const side of [-1, 1]) for (let i = 0; i < 4; i++) {
      const r = reels[n++ % Math.max(1, reels.length)];
      const z = 1.25 + i * 2.15, x = side * (half - .04), y = (i % 2 ? .25 : -.15), ry = -side * Math.PI / 2;
      const mat = new THREE.MeshBasicMaterial({ color: r ? 0xd8d8d8 : 0x000000, map: r ? poster(r.poster || r.code) : null });
      add(room, P(sw + .14, sh + .14), new THREE.MeshBasicMaterial({ color: new THREE.Color(DARK) }), x + side * .015, y, z, 0, ry);
      const m = add(room, P(sw, sh), mat, x, y, z, 0, ry);
      add(room, P(sw * 2.6, sh * 1.7), light(glow, new THREE.Color(CHIARO), .22), x + side * .008, y, z, 0, ry);
      const refl = add(room, P(sw, sh), new THREE.MeshBasicMaterial({ map: mat.map, color: r ? 0x9a9a9a : 0x000000, side: THREE.DoubleSide }), x, -2 * H - y, z, 0, ry);
      refl.scale.y = -1; refl.renderOrder = 1;
      screens.push({ m, refl, phase: n * 1.7 });
    }

    // la luce dall'alto: cono, alone sul soffitto e pozza sul pavimento
    lamp.push(add(room, P(Math.min(w * .9, 7), H * 2), light(cone, new THREE.Color(CHIARO), .34), 0, 0, 3.2));
    lamp.push(add(room, P(3.4, 3.4), light(glow, new THREE.Color(CHIARO), .6), 0, H - .02, 3.2, Math.PI / 2));
    const pool = add(room, P(Math.min(w, 7.5), 5.5), light(glow, new THREE.Color(A), .75), 0, -H + .02, 3.2, -Math.PI / 2);
    pool.renderOrder = 3; lamp.push(pool);
    lamp.forEach(l => l.userData.o = l.material.opacity);

    // gli spigoli: restano, come ricordo del cubo
    const edges = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(w - .01, H * 2 - .01, FRONT)),
      new THREE.LineBasicMaterial({ color: new THREE.Color(CHIARO), transparent: true, opacity: .32 }));
    edges.position.z = FRONT / 2; room.add(edges);
  }

  // pulviscolo nella luce
  const N = 220, pos = new Float32Array(N * 3);
  for (let i = 0; i < N; i++) { pos[i * 3] = (Math.random() - .5) * 6; pos[i * 3 + 1] = (Math.random() - .5) * H * 2; pos[i * 3 + 2] = .5 + Math.random() * 7; }
  const dustGeo = new THREE.BufferGeometry(); dustGeo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  const dust = new THREE.Points(dustGeo, new THREE.PointsMaterial({ map: glow, color: new THREE.Color(CHIARO), size: .07, transparent: true, opacity: .75, depthWrite: false, blending: THREE.AdditiveBlending }));
  scene.add(dust);

  fetch('/aifilms/reels.json').then(r => r.json()).then(d => { reels = d.slice().sort(() => Math.random() - .5); build(); }).catch(() => {});

  function resize(W, Hh) {
    camera.aspect = W / Hh; camera.updateProjectionMatrix();
    const visHalf = D * Math.tan(THREE.MathUtils.degToRad(55 / 2)) * camera.aspect;     // metà larghezza visibile al fondo
    const next = camera.aspect < 1 ? Math.max(1.9, visHalf * .8) : Math.min(7, visHalf * .62);
    if (!room || Math.abs(next - half) > .15) { half = next; build(); }
  }

  // ── guardarsi intorno: trascinando nel vuoto si gira la testa, rotella o pizzico fanno un passo avanti
  let yaw = 0, pitch = 0, tyaw = 0, tpitch = 0, mx = 0, my = 0, drag = null, dim = 0, step = 0;
  const free = t => !t.closest?.('.sheet,.panel,.acts,.doors,.top,.offer-line,.film,.back,button,a,textarea,input');
  const clamp = (v, a) => Math.max(-a, Math.min(a, v));
  addEventListener('pointerdown', e => { if (free(e.target) && !document.body.classList.contains('answering')) drag = [e.clientX, e.clientY]; });
  addEventListener('pointermove', e => {
    mx = e.clientX / innerWidth - .5; my = e.clientY / innerHeight - .5;
    if (!drag) return;
    tyaw = clamp(tyaw + (e.clientX - drag[0]) * .0042, .95); tpitch = clamp(tpitch + (e.clientY - drag[1]) * .0025, .32);
    drag = [e.clientX, e.clientY];
  });
  const end = () => { drag = null; };
  addEventListener('pointerup', end); addEventListener('pointercancel', end);

  function update(t, dt, answering, zoom, kick) {
    const k = 1 - Math.pow(.9, dt * 60);
    yaw += (tyaw - yaw) * k; pitch += (tpitch - pitch) * k;
    dim += ((answering ? 1 : 0) - dim) * (reduce ? 1 : k * .5);
    step += ((zoom - 1) * 2.6 - step) * k;
    const breathe = reduce ? 0 : Math.sin(t * .45) * .05;
    camera.position.set(mx * .7 + (reduce ? 0 : Math.sin(t * .23) * .08), -my * .45 + breathe, D - step);
    camera.rotation.set(pitch - my * .03, yaw - mx * .06, 0, 'YXZ');
    screens.forEach(s => {
      const v = (1 - dim * .75) * (reduce ? .82 : .8 + Math.sin(t * .8 + s.phase) * .08 + Math.sin(t * 13 + s.phase) * .012);
      if (s.m.material.map) { s.m.material.color.setScalar(v); s.refl.material.color.setScalar(v * .6); }
    });
    lamp.forEach(l => { l.material.opacity = l.userData.o * (1 - dim * .7) * (1 + kick * .18); });
    if (projection) projection.material.opacity = proj.readyState >= 2 ? .5 * (1 - dim * .8) : 0;
    if (!reduce) {
      const p = dustGeo.attributes.position;
      for (let i = 0; i < N; i++) {
        let y = p.getY(i) - dt * (.05 + (i % 7) * .012); if (y < -H) y = H;
        p.setY(i, y); p.setX(i, p.getX(i) + Math.sin(t * .5 + i) * dt * .03);
      }
      p.needsUpdate = true;
    }
  }
  return { scene, camera, resize, update };
}
