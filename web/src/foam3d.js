// Foam as a volume (the chronograph's spray): a grid of cells CELL mm wide over the watch holds how much foam there is, and a surface is built around it. One skin everywhere —
// over gaps, round edges, on top of itself.
// On bare metal the spray first lays a thin even coat, a thickness over the watch's own surface (shell.js). Held on, or on foam that was there before, it throws puffs on top:
// balls that stick where the jet meets the coat or the foam already there, and swell over the first second; on a steep slope of foam they roll down, so a pile grows wide.
// A tool takes off everything it covers on the screen. What's dirty under the foam, and what the cloth takes with it, is still the masks' business (dirt.js): the volume is only the shape.
import * as THREE from 'three';
import { FOAM, LAMP, renderer, scene, state } from './stage.js';
import { foam, nz, NZ, FROTH, TINT, BUMP, src } from './dirt.js';
import { hit } from './models.js';
import { cast } from './cast.js';
import { shell } from './shell.js';

const volume = !FOAM ? null : (() => {
  const CELL = 1, N = 16, LO = [-46, -12, -122], SIZE = [6, 5, 15].map((n) => n * N);      // N — a block: its own mesh, rebuilt only when foam in it changes; LO — the grid's corner, mm; SIZE — nodes
  const [NX, NY, NZ_] = SIZE, SY = NX, SZ = NX * NY, BX = NX / N, BY = NY / N, BZ = NZ_ / N;
  // E — a sum over puffs of exp((r − distance)/K): K·ln E is how deep inside the foam a node is, mm, near the surface (0 — on it). Summed this way puffs melt together, in any order, and a growing one just adds the difference
  const K = .65, REACH = 3 * K, RATE = 2.4, GROW = 1.1;      // REACH — how far past its surface a puff is felt; RATE — puffs per 1/60 s of spraying; GROW — how long it swells, s
  let E = null, born, rust, far, deepIn, live = [], owed = 0, seed = 7; const rnd = () => { seed = seed + 0x6d2b79f5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const blocks = Array.from({ length: BX * BY * BZ }, () => ({ any: false, dirty: false, dim: false, n: 0, mesh: null, area: 0, rest: 0, v: 0 }));
  const clampI = (v, n) => v < 0 ? 0 : v > n ? n : v;
  const touch = (x0, y0, z0, x1, y1, z1) => {           // nodes changed from — to: the blocks whose surface or normals see them (2 nodes past a block's edge)
    for (let z = Math.max(0, z0 - 2 >> 4); z <= Math.min(BZ - 1, z1 + 2 >> 4); z++) for (let y = Math.max(0, y0 - 2 >> 4); y <= Math.min(BY - 1, y1 + 2 >> 4); y++) for (let x = Math.max(0, x0 - 2 >> 4); x <= Math.min(BX - 1, x1 + 2 >> 4); x++) blocks[(z * BY + y) * BX + x].dirty = true; };
  // how deep inside the foam a point is, mm (outside — negative, −REACH and less: no foam near)
  const at = (x, y, z) => { x = (x - LO[0]) / CELL; y = (y - LO[1]) / CELL; z = (z - LO[2]) / CELL; const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z); if (i < 0 || j < 0 || k < 0 || i >= NX - 1 || j >= NY - 1 || k >= NZ_ - 1) return -REACH;
    const u = x - i, v = y - j, w = z - k, o = i + j * SY + k * SZ, l = (a) => { const g = deep(a), h = deep(a + 1); return g + (h - g) * u; }, p = l(o), q = l(o + SY), r = l(o + SZ), s = l(o + SZ + SY), a = p + (q - p) * v, b = r + (s - r) * v; return a + (b - a) * w; };
  const deep = (o) => { const e = E[o]; return e < .05 ? -REACH : K * Math.log(e); };
  const slope = (p, out, h = 1.2) => { return out.set(at(p.x - h, p.y, p.z) - at(p.x + h, p.y, p.z), at(p.x, p.y - h, p.z) - at(p.x, p.y + h, p.z), at(p.x, p.y, p.z - h) - at(p.x, p.y, p.z + h)).normalize(); };      // the foam's normal
  // where a ray meets the foam: distance or Infinity
  const march = (o, d, far) => { if (!E) return Infinity; let t0 = 0, t1 = far; for (let i = 0; i < 3; i++) { const oi = o.getComponent(i), di = d.getComponent(i), a = LO[i], b = LO[i] + (SIZE[i] - 1) * CELL; if (Math.abs(di) < 1e-9) { if (oi < a || oi > b) return Infinity; continue; } const x = (a - oi) / di, y = (b - oi) / di; t0 = Math.max(t0, Math.min(x, y)); t1 = Math.min(t1, Math.max(x, y)); }
    for (let t = t0, was = -1; t < t1;) { const v = at(o.x + d.x * t, o.y + d.y * t, o.z + d.z * t); if (v >= 0) return was < 0 && t > t0 ? t - .5 * v / (v - was) : t; was = v; t += v <= -REACH ? 1 : .5; } return Infinity; };

  // ── laying
  const soot = { w: 256, d: null }; const rustAt = (u, v) => { if (!soot.d) { const c = new OffscreenCanvas(soot.w, soot.w), x = c.getContext('2d'); x.drawImage(src.metal[3].image, 0, 0, soot.w, soot.w); soot.d = x.getImageData(0, 0, soot.w, soot.w).data; } return soot.d[(Math.min(soot.w - 1, v * soot.w | 0) * soot.w + Math.min(soot.w - 1, u * soot.w | 0)) * 4] / 255; };
  const ray = new THREE.Raycaster(); ray.firstHitOnly = true; const D = new THREE.Vector3(), S1 = new THREE.Vector3(), S2 = new THREE.Vector3(), P = new THREE.Vector3(), n = new THREE.Vector3(), T = new THREE.Vector3(), V1 = new THREE.Vector3();
  const open = () => { if (E) return; E = new Float32Array(NX * NY * NZ_); born = new Float32Array(E.length); rust = new Float32Array(E.length); far = new Uint8Array(E.length); deepIn = new Uint8Array(E.length); own = new Uint8Array(E.length); look(); coats(); };
  // the first coat: not puffs but a thickness over the watch's own surface (shell.js), so it's even, thin and without holes at once. For every node near the surface: a — how much is laid there, 0…1,
  // c — how far it is from the edge of what's sprayed (1 — well inside), w — how long the jet has been there, s; s — when the jet was there last; old — it came back to foam that was there before; lump — the layer isn't quite even
  const THICK = 1.7, COAT = .2, FULL = .5, MORE = 1.1, AWAY = .4; let skin = null, sd = null, own = null; const wet = new Set(), sdT = { value: (() => { const t = new THREE.Data3DTexture(new Uint8Array([255]), 1, 1, 1); t.format = THREE.RedFormat; t.needsUpdate = true; return t; })() };      // sdT — sd for the shader: what's inside the watch isn't drawn, to the pixel
       // sd — how far a node is from the watch, 1/20 mm (inside — negative; 127 — far or unknown)
       // THICK — mm; COAT — how much is laid per 1/60 s; FULL — after this long on a place, s, the coat starts to thicken, MORE — and then puffs go on top, but on old foam at once; AWAY — the jet was off a place this long, s: what foam it finds there now is old; wet — blocks still swelling
  const noise = (x, y, z, c) => { const d = nz.value.image.data, f = (v) => (v - Math.floor(v)) * 64 | 0; return d[((f(z) * 64 + f(y)) * 64 + f(x)) * 2 + c] / 255; }, smooth = (a, b, v) => { v = Math.min(1, Math.max(0, (v - a) / (b - a))); return v * v * (3 - 2 * v); };
  const coats = () => { if (skin) return; skin = shell(hit, LO, SIZE, N, rustAt);
    sd = new Int8Array(E.length).fill(127); for (const q of skin.values()) { const n = q.o.length; for (let i = 0; i < n; i++) sd[q.o[i]] = Math.max(-127, Math.min(127, Math.round(q.d[i] * 20))); }
    { const a = new Uint8Array(sd.length).fill(255); for (const q of skin.values()) for (let i = 0; i < q.o.length; i++) if (q.g[i]) a[q.o[i]] = sd[q.o[i]] + 128; const t = new THREE.Data3DTexture(a, NX, NY, NZ_);      // only by the crystal: the metal hides what's under its surface itself
      t.format = THREE.RedFormat; t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true; sdT.value = t; }
    for (const q of skin.values()) { const n = q.o.length; q.a = new Float32Array(n); q.c = new Float32Array(n); q.w = new Float32Array(n); q.t = new Float32Array(n).fill(-1e9); q.s = new Float32Array(n).fill(-1e9); q.old = new Uint8Array(n); q.lump = new Float32Array(n); q.act = []; q.on = new Uint8Array(n); q.ins = Int32Array.from({ length: n }, (_, j) => j).filter((j) => q.d[j] < 0 && !q.g[j]); for (let i = 0; i < n; i++) { const o = q.o[i], X = LO[0] + o % NX, Y = LO[1] + (o / NX | 0) % NY, Z = LO[2] + (o / SZ | 0), d = q.d[i], x = X - q.n[i * 3] * d, y = Y - q.n[i * 3 + 1] * d, z = Z - q.n[i * 3 + 2] * d; q.lump[i] = (.62 + .60 * noise(x / 19, y / 19, z / 19, 0) + .12 * noise(x / 9 + .4, y / 9 + .4, z / 9 + .4, 0)) * (.6 + .4 * smooth(.2, .5, q.n[i * 3 + 1])); } } };
  // g — how much is laid now: the masks (dirt.js) get two passes a stroke
  function coat(a, b, r, k, eye) {
    const t = now(), kk = 1 - (1 - COAT) ** k, dx = b.x - a.x, dy = b.y - a.y, dz = b.z - a.z, L2 = dx * dx + dy * dy + dz * dz, M = r + 4;
    for (const [i, q] of skin) { const x0 = LO[0] + i % BX * N, y0 = LO[1] + (i / BX | 0) % BY * N, z0 = LO[2] + (i / BX / BY | 0) * N; if (Math.max(a.x, b.x) + M < x0 || Math.min(a.x, b.x) - M > x0 + N || Math.max(a.y, b.y) + M < y0 || Math.min(a.y, b.y) - M > y0 + N || Math.max(a.z, b.z) + M < z0 || Math.min(a.z, b.z) - M > z0 + N) continue; let any = false;
      for (let j = 0; j < q.o.length; j++) { const o = q.o[j], d = q.d[j], nx = q.n[j * 3], ny = q.n[j * 3 + 1], nz_ = q.n[j * 3 + 2], x = LO[0] + o % NX - nx * d, y = LO[1] + (o / NX | 0) % NY - ny * d, z = LO[2] + (o / SZ | 0) - nz_ * d;      // the point of the watch under the node
        const u = L2 > 1e-6 ? Math.min(1, Math.max(0, ((x - a.x) * dx + (y - a.y) * dy + (z - a.z) * dz) / L2)) : 0, l2 = (x - a.x - dx * u) ** 2 + (y - a.y - dy * u) ** 2 + (z - a.z - dz * u) ** 2; if (l2 >= r * r) continue; const l = Math.sqrt(l2), ex = eye.x - x, ey = eye.y - y, ez = eye.z - z, f = smooth(-.05, .35, (nx * ex + ny * ey + nz_ * ez) / Math.hypot(ex, ey, ez)); if (f <= 0) continue;
        const e = l + (noise(x / 7, y / 7, z / 7, 0) - .5) * 1.6, c = (1 - smooth(r * .52, r * .97, e)) * f, g0 = Math.min(1, kk * (1 - smooth(r * .45, r * .95, l)) * f * (.55 + .9 * noise(x / 3.7 + t * .31, y / 3.7, z / 3.7, 0))), g = 1 - (1 - g0) ** 2; if (c <= 0) continue; any = true;
        if (!q.on[j]) { q.on[j] = 1; q.act.push(j); } if (q.a[j] < .02 && E[o] < 1) q.old[j] = 0; else if (t - q.s[j] > AWAY) q.old[j] = 1; q.s[j] = t; if (c > q.c[j]) q.c[j] = c; q.a[j] += (1 - q.a[j]) * g; q.w[j] += k / 60 * (1 - smooth(r * .3, r * .9, l)); if (t - q.t[j] > 1.3) q.t[j] = t; else q.t[j] += (t - q.t[j]) * g; if (E[o] < .05) { born[o] = t; rust[o] = q.r[j]; } }
      if (any) wet.add(i); }
  }
  // once a frame: the coat swells for about a second after the jet has gone. Inside the watch it goes 1 mm down and stops: enough to keep a layer thinner than a cell whole, not so deep it shows through the crystal
  const mine = (p, m) => own[p] === 1 && E[p] > m ? E[p] : m;      // own: 1 — a coat of its own, 2 — taken from a neighbour
  function swell(t) { for (const i of wet) { const q = skin.get(i), act = q.act; let on = false, did = false, k = 0; for (let x = 0; x < act.length; x++) { const j = act[x], A = q.a[j], age = t - q.t[j]; if (A < .02 || age > 1.3) { q.on[j] = 0; continue; } act[k++] = j; on = true; if (age < 0) continue; const c = 1 - smooth(0, .9, q.c[j]), more = 1 + 1.1 * smooth(FULL, MORE, q.w[j]);
      const T = THICK * more * (.40 + .60 * A) * smooth(.05, .40, A) * q.lump[j] * Math.sqrt(1 - c * c) * (.50 + .50 * smooth(0, 1.1, age)) - .12, d = q.d[j]; const v = d > -1 ? T - d : Math.min(T, 1) + 1 - 4 * (-1 - d); if (v < -REACH) continue; const e = Math.exp(v / K), o = q.o[j]; own[o] = 1; if (e > E[o] * 1.02) { E[o] = e; did = true; } } act.length = k;
    // a node inside the watch whose nearest wall faces away (a crevice: the crystal's side and the bezel's inner wall) gets no coat of its own, and the layer over it would have a pit. It takes its neighbours' instead,
    // but no more than keeps the foam under its own wall — E·(1 − depth) ≤ 1, so where the next node out is empty the surface stays in the metal — and only from a neighbour with a coat of its own: from one that
    // had taken it too it would go on a cell a frame, under the glass and along the bezel. Not by the glass: it's seen through
    if (did) for (const j of q.ins) { const d = q.d[j], o = q.o[j], cap = .9 / (1 - Math.min(.9, -d)); if (E[o] >= cap) continue; const m = Math.min(cap, mine(o + 1, mine(o - 1, mine(o + NX, mine(o - NX, mine(o + SZ, mine(o - SZ, 0))))))); if (m > E[o] * 1.02 && m > 1) { E[o] = m; if (own[o] !== 1) own[o] = 2; did = true; } }
    if (did) { const x = i % BX * N, y = (i / BX | 0) % BY * N, z = (i / BX / BY | 0) * N; touch(x, y, z, x + N - 1, y + N - 1, z + N - 1); } if (!on) wet.delete(i); } }
  const place = (o) => { const q = skin?.get(((o / SZ / N | 0) * BY + ((o / NX | 0) % NY / N | 0)) * BX + (o % NX / N | 0)); if (!q) return null; let a = 0, b = q.o.length - 1; while (a < b) { const m = a + b >> 1; if (q.o[m] < o) a = m + 1; else b = m; } return q.o[a] === o ? [q, a] : null; };      // a node's place in the coat
  const strip = (o) => { own[o] = 0; const p = place(o); if (p) p[0].a[p[1]] = p[0].c[p[1]] = p[0].w[p[1]] = 0; };      // its foam is gone: there's nothing laid there any more
  function spray(a, b, r, k, eye) {
    open(); if (pile.scale.y < 1) clear(); coat(a, b, r, k, eye);
    D.copy(a).add(b).multiplyScalar(.5).sub(eye).normalize(); S1.set(0, 1, 0).cross(D); if (S1.lengthSq() < 1e-4) S1.set(1, 0, 0); S1.normalize(); S2.copy(D).cross(S1);
    for (owed += RATE * k; owed >= 1; owed--) {
      let m, tf, q, thin = Infinity;                      // of two spots under the jet, the one with less foam: the layer evens out
      for (let c = 0; c < 2; c++) {
        const f = rnd() * Math.PI * 2, q1 = r * .72 * Math.sqrt(rnd()) * (.6 + .4 * rnd()); P.copy(a).lerp(b, rnd()).addScaledVector(S1, Math.cos(f) * q1).addScaledVector(S2, Math.sin(f) * q1);
        ray.ray.origin.copy(eye); ray.ray.direction.copy(P).sub(eye); const far = ray.ray.direction.length() + 12; ray.ray.direction.normalize(); ray.far = far;
        const t1 = march(eye, ray.ray.direction, far); if (t1 === Infinity) continue; const m1 = ray.intersectObjects(hit, false)[0];
        const d = (m1 ? m1.distance : far) - t1; if (d < thin) { thin = d; m = m1; tf = t1; q = q1; V1.copy(ray.ray.direction); } }
      if (thin === Infinity) continue; ray.ray.direction.copy(V1); let R = (1.1 + .8 * rnd() ** 1.5) * (1.1 - .4 * q / r) + .5 * rnd(), sink = .15; P.copy(V1).multiplyScalar(tf).add(eye); slope(P, n);
      const back = m ? m.distance : (MAT - eye.y) / Math.min(-.05, V1.y), deepAt = back - tf; if (deepAt > CLING) { if (rnd() < SLOW) continue; O.copy(V1).multiplyScalar(tf + Math.min(24, deepAt * (.3 + .4 * rnd()))).add(eye); O.y = LO[1] + (NY - 4) * CELL; const f = march(O, DOWN, O.y - MAT); if (f < Infinity) { P.set(O.x, O.y - f, O.z); slope(P, n); } if (!creep(P, n, .8 + .5 * rnd())) continue; sink = -.2; }
      const rs = (rust[nodeOf(P)] || 0) * .5; P.addScaledVector(n, R * sink); if ([P.x, P.y, P.z].some((v, i) => v < LO[i] + R + 3 || v > LO[i] + (SIZE[i] - 1) * CELL - R - 3)) continue;
      const p = { x: P.x, y: P.y, z: P.z, r: R, was: 0, t: now() }; stamp(p, rs); live.push(p);
    }
  }
  // past CLING mm of foam the jet swells the pile from within: a puff comes up at the top over the middle of the jet's way through the foam, and where the pile is steeper than it can stand (steep — mm down per mm aside)
  // it creeps down its skin, a step at a time, to where there's room. Never through the air: a pile grows as one body, its edge moving out evenly — over the watch's edge it hangs as a curtain along the side. No higher than TALL, and slower than the first layer by SLOW
  const CLING = 4, TALL = 26, SLOW = .5, MAT = -5.5, UP = new THREE.Vector3(0, 1, 0), DOWN = new THREE.Vector3(0, -1, 0), O = new THREE.Vector3();
  // the watch (or the mat) seen from above, column by column: tops — its height, wall — the highest within a cell (foam lower than that touches metal), by — within two cells: is it foam on the watch or only on the mat
  const tops = new Float32Array(NX * NZ_), wall = new Float32Array(NX * NZ_), by = new Uint8Array(NX * NZ_); let seen = false;
  function look() {                                       // drawn once from above, 1 pixel — 1 column, the height in two channels
    if (seen) return; seen = true; const H = 72, m = new THREE.ShaderMaterial({ side: THREE.DoubleSide, vertexShader: `varying float h; void main(){ vec3 w=(modelMatrix*vec4(position,1.)).xyz; h=(w.y-(${LO[1]}.))/${H}.; gl_Position=vec4((w.xz-vec2(${LO[0]},${LO[2]})+${CELL / 2})/vec2(${NX * CELL}.,${NZ_ * CELL}.)*2.-1.,1.-2.*h,1.); }`, fragmentShader: 'varying float h; void main(){ float v=clamp(h,0.,1.)*255.; gl_FragColor=vec4(floor(v)/255.,fract(v),0.,1.); }' });
    const sc = new THREE.Scene(), cam = new THREE.Camera(), rt = new THREE.WebGLRenderTarget(NX, NZ_, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }), px = new Uint8Array(NX * NZ_ * 4), was = renderer.getRenderTarget(), cc = renderer.getClearColor(new THREE.Color()), ca = renderer.getClearAlpha();
    for (const o of hit) { const q = new THREE.Mesh(o.geometry, m); q.matrixAutoUpdate = q.frustumCulled = false; q.matrix.copy(o.matrixWorld); sc.add(q); }
    renderer.setClearColor(0, 0); renderer.setRenderTarget(rt); renderer.render(sc, cam); renderer.readRenderTargetPixels(rt, 0, 0, NX, NZ_, px); renderer.setRenderTarget(was); renderer.setClearColor(cc, ca); rt.dispose(); m.dispose();
    for (let o = 0; o < tops.length; o++) tops[o] = px[o * 4 + 3] ? Math.max(MAT, LO[1] + (px[o * 4] + px[o * 4 + 1] / 255) / 255 * H) : MAT;
    for (let k = 0, o = 0; k < NZ_; k++) for (let i = 0; i < NX; i++, o++) { let a = MAT, b = MAT; for (let w = Math.max(0, k - 2); w <= Math.min(NZ_ - 1, k + 2); w++) for (let u = Math.max(0, i - 2); u <= Math.min(NX - 1, i + 2); u++) { const h = tops[u + w * NX]; if (h > b) b = h; if (h > a && Math.abs(u - i) < 2 && Math.abs(w - k) < 2) a = h; } wall[o] = a; by[o] = b > MAT + .5 ? 1 : 0; }
  }
  const topAt = (x, z) => tops[clampI(Math.round((x - LO[0]) / CELL), NX - 1) + clampI(Math.round((z - LO[2]) / CELL), NZ_ - 1) * NX];
  const byAt = (x, z) => by[clampI(Math.round((x - LO[0]) / CELL), NX - 1) + clampI(Math.round((z - LO[2]) / CELL), NZ_ - 1) * NX];
  function creep(P, n, steep) {                           // P — on the foam; to where the puff stays, n — its normal there. false — no room left
    for (let i = 0; i < 40; i++) {
      const f = rnd() * 6.283, d = 1.3 + .8 * rnd(), far = 3.2; let best = 0, x = 0, y = 0, z = 0, bare = false, sum = 0, tip = 0, tx = 0, ty = 0, tz = 0;
      for (let j = 0; j < 6; j++) { const l = j & 1 ? far : d; O.set(P.x + Math.cos(f + j * 1.0472) * l, P.y, P.z + Math.sin(f + j * 1.0472) * l); const over = at(O.x, O.y, O.z); if (over > 0) { if (l === far) sum -= over; continue; } const h = topAt(O.x, O.z), g = march(O, DOWN, O.y - h); let Y = g < Infinity ? O.y - g : h, skin = g === Infinity;
        if (l === far) { const q = Math.min(4, P.y - Y); sum += q; if (q > tip && !skin) { tip = q; tx = O.x; ty = Y; tz = O.z; } continue; }
        if (P.y - Y > 2.5 * d) { if (!byAt(O.x, O.z)) continue; Y = P.y - 1.4 * d; skin = true; }      // a cliff: down the watch's side, close to it, or not at all
        if (skin && at(O.x, Y, O.z) < -1.7) continue;      // next to the foam only
        const drop = P.y - Y - d * steep; if (drop > best) { best = drop; x = O.x; y = Y; z = O.z; bare = skin; } }
      if (!best && sum > 3 * 1.1 && tip) { best = 1; x = tx; y = ty; z = tz; bare = false; }      // not steep, but it's a sharp top: a pile is round
      if (!best) { slope(P, n); return P.y - topAt(P.x, P.z) < TALL; } P.set(x, y, z); if (bare) { n.copy(UP); return true; } }      // off the foam it sticks at once: the edge moves out a step
    slope(P, n); return true;
  }
  const now = () => foam.now.value;
  function around(p, f) { const S = p.r + REACH, x0 = Math.ceil((p.x - S - LO[0]) / CELL), x1 = Math.floor((p.x + S - LO[0]) / CELL), y0 = Math.ceil((p.y - S - LO[1]) / CELL), y1 = Math.floor((p.y + S - LO[1]) / CELL), z0 = Math.ceil((p.z - S - LO[2]) / CELL), z1 = Math.floor((p.z + S - LO[2]) / CELL);
    for (let z = z0; z <= z1; z++) for (let y = y0; y <= y1; y++) for (let x = x0, o = x0 + y * SY + z * SZ; x <= x1; x++, o++) { const dx = LO[0] + x * CELL - p.x, dy = LO[1] + y * CELL - p.y, dz = LO[2] + z * CELL - p.z, l = dx * dx + dy * dy + dz * dz; if (l < S * S) f(o, Math.sqrt(l)); }
    touch(x0, y0, z0, x1, y1, z1); }
  function stamp(p, rs) { const t = now(); around(p, (o) => { if (E[o] < .05) { born[o] = t; rust[o] = rs; } else { born[o] += (t - born[o]) * .5; rust[o] += (rs - rust[o]) * .5; } }); }
  function grow(p, t) { const k = Math.min(1, Math.max(0, (t - p.t) / GROW)), R = p.r * (.45 + .55 * k * (2 - k)), was = p.was, is = Math.exp(R / K), d = is - was; if (d <= 0) return k < 1; p.was = is; const e0 = Math.exp(-(p.r + REACH) / K); around(p, (o, l) => { E[o] += d * (Math.exp(-l / K) - e0); }); return k < 1; }

  // ── taking off: what the tool covers as the player sees it — every node is moved along its line of sight to the depth of the stroke and measured there; nothing deeper than the tool's own radius behind it
  function wipe(a, b, r, eye) {
    if (!E) return; const gone = new Set();
    // the coat goes as the foam masks go (dirt.js), by the distance along the watch: where the jet laid it, unseen too — under the lugs, past the case's edge. From the eye the tool doesn't reach there, and it would stay
    if (skin) { const dx = b.x - a.x, dy = b.y - a.y, dz = b.z - a.z, L2 = dx * dx + dy * dy + dz * dz, M = r + 4;
      for (const [i, q] of skin) { if (!blocks[i].any && !blocks[i].dirty && !wet.has(i)) continue; const x0 = LO[0] + i % BX * N, y0 = LO[1] + (i / BX | 0) % BY * N, z0 = LO[2] + (i / BX / BY | 0) * N; if (Math.max(a.x, b.x) + M < x0 || Math.min(a.x, b.x) - M > x0 + N || Math.max(a.y, b.y) + M < y0 || Math.min(a.y, b.y) - M > y0 + N || Math.max(a.z, b.z) + M < z0 || Math.min(a.z, b.z) - M > z0 + N) continue;
        for (let j = 0; j < q.o.length; j++) { const o = q.o[j], d = q.d[j]; if (d > 4 || E[o] === 0) continue; const x = LO[0] + o % NX - q.n[j * 3] * d, y = LO[1] + (o / NX | 0) % NY - q.n[j * 3 + 1] * d, z = LO[2] + (o / SZ | 0) - q.n[j * 3 + 2] * d;
          const u = L2 > 1e-6 ? Math.min(1, Math.max(0, ((x - a.x) * dx + (y - a.y) * dy + (z - a.z) * dz) / L2)) : 0, l = Math.sqrt((x - a.x - dx * u) ** 2 + (y - a.y - dy * u) ** 2 + (z - a.z - dz * u) ** 2) - r; if (l > REACH) continue;
          const e = l < -REACH ? 0 : Math.exp(l / K); if (l < .5) strip(o); if (E[o] > e) { E[o] = e < .05 ? 0 : e; gone.add(i); } } }
      for (const i of gone) bare(i); }
    D.copy(a).add(b).multiplyScalar(.5).sub(eye); const z0 = D.length(); D.divideScalar(z0); S1.copy(b).sub(a); S1.addScaledVector(D, -S1.dot(D)); const L2 = S1.lengthSq(), R = r + REACH, za = (a.x - eye.x) * D.x + (a.y - eye.y) * D.y + (a.z - eye.z) * D.z, zb = (b.x - eye.x) * D.x + (b.y - eye.y) * D.y + (b.z - eye.z) * D.z; let did = gone.size > 0; const back = r;
    const near = (x, y, z) => { const dx = x - eye.x, dy = y - eye.y, dz = z - eye.z, d = dx * D.x + dy * D.y + dz * D.z, s = z0 / d, px = eye.x + dx * s - a.x, py = eye.y + dy * s - a.y, pz = eye.z + dz * s - a.z, u = L2 > 1e-6 ? Math.min(1, Math.max(0, (px * S1.x + py * S1.y + pz * S1.z) / L2)) : 0;
      const qx = px - S1.x * u, qy = py - S1.y * u, qz = pz - S1.z * u, q = qx * D.x + qy * D.y + qz * D.z; return Math.max(Math.sqrt(Math.max(0, qx * qx + qy * qy + qz * qz - q * q)) - r, d - za - (zb - za) * u - back); };      // how far outside the tool, mm; inside — negative. How deep it goes — from the stroke's point there, so a long stroke from the case to the strap reaches as deep at both ends
    for (let bz = 0, i = 0; bz < BZ; bz++) for (let by = 0; by < BY; by++) for (let bx = 0; bx < BX; bx++, i++) {
      if (!blocks[i].any && !blocks[i].dirty) continue; const h = N * CELL / 2, cx = LO[0] + (bx * N) * CELL + h, cy = LO[1] + by * N * CELL + h, cz = LO[2] + bz * N * CELL + h; if (near(cx, cy, cz) > h * 1.9 + REACH) continue;
      let c = false; for (let z = bz * N; z < bz * N + N; z++) for (let y = by * N; y < by * N + N; y++) for (let x = bx * N, o = x + y * SY + z * SZ; x < bx * N + N; x++, o++) { if (E[o] === 0) continue; const l = near(LO[0] + x * CELL, LO[1] + y * CELL, LO[2] + z * CELL); if (l > REACH) continue; const e = l < -REACH ? 0 : Math.exp(l / K); if (l < .5) strip(o); if (E[o] > e) { E[o] = e < .05 ? 0 : e; c = true; } }
      if (c) { did = true; bare(i); } }
    if (did || live.length) live = live.filter((p) => near(p.x, p.y, p.z) > p.r); if (did) { shaky = true; rounds = 0; }
  }
  // a block lost foam: what its nodes took from their neighbours goes with them, or it stays a film under the metal no one can wipe
  function bare(i) { const bx = i % BX, by = (i / BX | 0) % BY, bz = i / BX / BY | 0;
    for (let z = bz * N; z < bz * N + N; z++) for (let y = by * N; y < by * N + N; y++) for (let x = bx * N, o = x + y * SY + z * SZ; x < bx * N + N; x++, o++) if (own[o] === 2 && E[o] > 0) { const m = mine(o + 1, mine(o - 1, mine(o + SY, mine(o - SY, mine(o + SZ, mine(o - SZ, 0)))))); if (m < E[o]) E[o] = m < 1 ? 0 : m; }
    touch(bx * N, by * N, bz * N, bx * N + N - 1, by * N + N - 1, bz * N + N - 1); }
  function clear() { if (!E) return; wet.clear(); own.fill(0); for (const q of skin.values()) { q.a.fill(0); q.c.fill(0); q.w.fill(0); q.t.fill(-1e9); q.s.fill(-1e9); q.old.fill(0); q.act.length = 0; q.on.fill(0); } E.fill(0); live = []; owed = 0; seed = 7; for (const b of blocks) { b.any = b.dirty = b.dim = false; b.area = b.rest = b.n = 0; if (b.mesh) b.mesh.visible = false; } cast.image.data.fill(255); cast.needsUpdate = true; tiles.fill(0); for (const c of falling) drop(c); falling = []; cuts = []; shaky = false; dry = null; pile.scale.y = 1; pile.position.y = 0; area = foam.left = foam.rest = 0; }

  // ── what hangs in the air falls. A tool cuts a pile in two, undermines it, leaves threads, flakes and thin walls: after a stroke the foam is followed up from the metal and the mat, node by node, at a price —
  // sideways and down 4 a mm, straight up — by how thick the foam is there: free inside a pile, dear along a thin wall, dearer through a thread. What can't be reached for ARM breaks off and falls.
  // It's soft: a tall thin piece sags to the sides of it, and every column goes its own way down, so it lies over the watch like a blanket — and melts into what it lands on
  const ARM = 28, CRUMB = 50, SCRAP = 500, feet = [], G_ = 900, SAG = .35, MELT = .4, HALF = Math.exp(.5 / K), lists = Array.from({ length: ARM + 1 }, () => []);      // CRUMB — pieces of fewer nodes are gone before they land; SCRAP — cut-offs on the mat of fewer nodes melt; feet — the nodes the foam stands on; G_ — mm/s², a tenth of the real one: it's seen falling, not just gone; SAG, MELT — how long a piece sags, melts, s
  const THREAD = Math.exp(.4 / K), UPS = [0, 6, 3, 2, 1, 0];      // THREAD — thinner than that (E) is a thread: 16 any way; UPS — a mm up where the surface is 1, 2, … nodes away: a wall 4 mm thick stands about 9 mm tall, a 6 mm one — 14, an 8 mm one — 28
  let shaky = false, rounds = 0, checked = 0, falling = [], cuts = [], dry = null;      // cuts — pieces found, waiting to be broken off: a few ms a frame
  let ins = new Int32Array(1 << 15), rim = null, count = 0;           // ins — the nodes inside the foam, count of them
  const inside = () => { count = 0; deepIn.fill(0); for (let bz = 0, i = 0; bz < BZ; bz++) for (let by_ = 0; by_ < BY; by_++) for (let bx = 0; bx < BX; bx++, i++) { if (!blocks[i].any && !blocks[i].dirty) continue; if (count + N ** 3 > ins.length) { const a = new Int32Array(ins.length * 2); a.set(ins); ins = a; }
    for (let z = bz * N; z < bz * N + N; z++) for (let y = by_ * N; y < by_ * N + N; y++) for (let o = bx * N + y * SY + z * SZ, end = o + N; o < end; o++) if (E[o] > 1) { ins[count++] = o; deepIn[o] = 5; } } };
  const AROUND = []; for (let z = -2; z < 3; z++) for (let y = -2; y < 3; y++) for (let x = -2; x < 3; x++) if (x || y || z) AROUND.push([x + y * SY + z * SZ, Math.max(Math.abs(x), Math.abs(y), Math.abs(z))]); const NEXT = AROUND.filter((a) => a[1] === 1).map((a) => a[0]), SIDE = [1, -1, SZ, -SZ, -SY], SIX = [...SIDE, SY];
  function hold() {                                       // far — the price of the way from the support; 255 — no way
    inside(); if (!rim || rim.length < ins.length) rim = new Int32Array(ins.length); let n = 0;      // deepIn — nodes to the surface, 1…5 (E can't tell: inside a pile it's about the same everywhere)
    for (let i = 0; i < count; i++) { const o = ins[i]; if (!deepIn[o + 1] || !deepIn[o - 1] || !deepIn[o + SY] || !deepIn[o - SY] || !deepIn[o + SZ] || !deepIn[o - SZ]) { deepIn[o] = 1; rim[n++] = o; } }
    for (let i = 0; i < n; i++) { const o = rim[i], c = deepIn[o] + 1; if (c > 4) break; for (let j = 0; j < 6; j++) { const p = o + SIX[j]; if (deepIn[p] === 5) { deepIn[p] = c; rim[n++] = p; } } }
    far.fill(255); feet.length = 0; for (let i = 0; i < count; i++) { const o = ins[i]; if (LO[1] + (o / NX | 0) % NY * CELL - wall[o % NX + (o / SZ | 0) * NX] <= 1) { far[o] = 0; feet.push(o); lists[0].push(o); } }
    for (let c = 0; c <= ARM; c++) { const L = lists[c]; for (let i = 0; i < L.length; i++) { const o = L[i]; if (far[o] !== c) continue; const thread = E[o] < THREAD, u = c + (thread ? 16 : UPS[deepIn[o]]), d = c + (thread ? 16 : 4);
      if (u <= ARM) { const p = o + SY; if (deepIn[p] && far[p] > u) { far[p] = u; lists[u].push(p); } } if (d <= ARM) for (let j = 0; j < 5; j++) { const p = o + SIX[j]; if (deepIn[p] && far[p] > d) { far[p] = d; lists[d].push(p); } } } L.length = 0; }
  }
  const nodeOf = (p) => Math.round((p.x - LO[0]) / CELL) + Math.round((p.y - LO[1]) / CELL) * SY + Math.round((p.z - LO[2]) / CELL) * SZ;
  function check() {
    hold(); const own = live.filter((p) => far[nodeOf(p)] === 255 && E[nodeOf(p)] > 1); if (own.length) { for (const p of own) grow(p, Infinity); live = live.filter((p) => !own.includes(p)); hold(); }      // a puff still swelling falls as it will be: in the air there's nothing left to swell
    for (let k = 0; k < count; k++) { const s = ins[k]; if (far[s] !== 255) continue; const L = [s]; far[s] = 254; for (let i = 0; i < L.length; i++) for (const d of NEXT) { const p = L[i] + d; if (deepIn[p] && far[p] === 255) { far[p] = 254; L.push(p); } } cuts.push([L, L.length < CRUMB]); }
    // small parts left standing melt away: cut-offs on the mat (nobody should have to clean it, and flat white flakes there look as if they hung in the air) and crumbs by the watch, which would keep it from being done from behind a lug. deepIn serves as the marks: 8 — looked at, 9 — a part of something bigger
    if (!live.length) for (const s of feet) { if (far[s] === 254 || deepIn[s] > 7) continue; const L = [s]; deepIn[s] = 8; let most = SCRAP, big = false; for (let i = 0; i < L.length && !big; i++) { const o = L[i]; if (by[o % NX + (o / SZ | 0) * NX]) most = CRUMB; big = L.length > most; for (const d of NEXT) { const p = o + d; if (!(E[p] > 1) || deepIn[p] === 8) continue; if (deepIn[p] === 9) { big = true; break; } deepIn[p] = 8; L.push(p); } }
      for (const o of L) if (big) deepIn[o] = 9; else far[o] = 254; if (!big) cuts.push([L, true]); }
  }
  // a piece: a box of nodes x0, y0, z0, size M × H × W; g, b, r — the foam in it: depth, age, rust
  const box = (x0, y0, z0, M, H, W) => ({ x0, y0, z0, M, H, W, M2: M * H, g: new Float32Array(M * H * W).fill(-REACH), b: new Float32Array(M * H * W), r: new Float32Array(M * H * W) }), stays = (o) => E[o] > 1 && far[o] < 254, OUT = 1 / HALF;
  function breakOff(L, melts) {                           // L — its nodes (far — 254): out of the grid, into a piece of its own
    let x0 = 1e9, y0 = 1e9, z0 = 1e9, x1 = 0, y1 = 0, z1 = 0, mx = 0, my = 0, mz = 0, xx = 0, yy = 0, zz = 0, xz = 0; for (const o of L) { const x = o % NX, y = (o / NX | 0) % NY, z = o / SZ | 0; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; if (z < z0) z0 = z; if (z > z1) z1 = z; mx += x; my += y; mz += z; xx += x * x; yy += y * y; zz += z * z; xz += x * z; }
    const n = L.length, low = y0, sx = x1 - x0 + 4, sy = y1 - y0 + 4, sz = z1 - z0 + 4; let q = box(x0 - 4, y0 - 4, z0 - 4, sx + 5, sy + 5, sz + 5);
    // the break is made halfway between its nodes and the ones that stay, on both sides; the thin outer part of the foam that belongs to it goes with it
    const at0 = q.x0 + q.y0 * NX + q.z0 * SZ, to_ = (o) => { const k = o - at0, z = k / SZ | 0, y = (k - z * SZ) / NX | 0; return k - z * SZ - y * NX + y * q.M + z * q.M2; }, put = (o, g) => { const i = to_(o); q.g[i] = g; q.b[i] = born[o]; q.r[i] = rust[o]; return i; }, edge = [], stay = [], seen = new Uint8Array(q.g.length);
    for (const o of L) { const i = put(o, deep(o)); let skin = false, cut = false; for (const d of NEXT) if (far[o + d] !== 254) { skin = true; if (E[o + d] > 1) { cut = true; break; } } if (!skin) continue; if (cut && q.g[i] > .5) q.g[i] = .5;
      for (const [d, r] of AROUND) { const p = o + d, e = E[p]; if (e === 0 || far[p] === 254) continue; const j = to_(p); if (seen[j]) continue; if (e > 1) { if (r === 1) { put(p, -.5); stay.push(p); seen[j] = 1; } } else { put(p, deep(p)); edge.push(p); seen[j] = 1; } } }
    const m = { melts, foot: [(x0 + x1) / 2, low, (z0 + z1) / 2].map((v, i) => LO[i] + v * CELL), t: null, at: null, way: 0, sag: 1, mesh: null, v: null, wait: null, q, plan: null }; if (G.length < q.g.length) G = new Float32Array(q.g.length); G.set(q.g); net(x0 - 2, y0 - 2, z0 - 2, sx, sy, sz); m.points = V.length / W; if (I.length) mesh(m, x0 - 2, y0 - 2, z0 - 2, sx, sy, sz);      // while it's still in the grid: lit as it was
    for (const o of L) E[o] = -1; for (const o of stay) { if (E[o] > HALF) E[o] = HALF; for (const d of NEXT) if (E[o + d] === -1) E[o + d] = OUT; } for (const o of edge) if (!NEXT.some((d) => stays(o + d))) { E[o] = 0; strip(o); } for (const o of L) { if (E[o] === -1) E[o] = 0; strip(o); }
    touch(x0 - 2, y0 - 2, z0 - 2, x1 + 2, y1 + 2, z1 + 2); m.wait = redo(); falling.push(m); if (!melts) m.plan = () => plan(m, { n, low, x0, x1, y1, z0, z1, mx, my, mz, xx, yy, zz, xz });      // the rest — in a frame of its own
  }
  function plan(m, { n, low, x0, x1, y1, z0, z1, mx, my, mz, xx, yy, zz, xz }) {
    let q = m.q;
    // it sags: lower by k, as much wider across its thin side (ax, az), till it's not taller than about half its width
    mx /= n; my /= n; mz /= n; xx = xx / n - mx * mx + .08; zz = zz / n - mz * mz + .08; xz = xz / n - mx * mz; yy = yy / n - my * my; const f = Math.atan2(2 * xz, xx - zz) / 2 + Math.PI / 2, ax = Math.cos(f), az = Math.sin(f), thin = Math.sqrt(Math.max(.08, xx * ax * ax + zz * az * az + 2 * xz * ax * az)), k = Math.max(.3, Math.min(1, Math.sqrt(.5 * thin / Math.sqrt(yy + .01)))), wide = 1 / k - 1; m.sag = k;
    const to = (x, z) => { const a = ((x - mx) * ax + (z - mz) * az) * wide; S1.set(x + ax * a, 0, z + az * a); return S1; };
    if (k < .95) {
      let u0 = 1e9, u1 = 0, w0 = 1e9, w1 = 0; for (const x of [x0, x1]) for (const z of [z0, z1]) { to(x, z); u0 = Math.min(u0, S1.x); u1 = Math.max(u1, S1.x); w0 = Math.min(w0, S1.z); w1 = Math.max(w1, S1.z); } u0 = Math.max(3, Math.floor(u0) - 3); u1 = Math.min(NX - 4, Math.ceil(u1) + 3); w0 = Math.max(3, Math.floor(w0) - 3); w1 = Math.min(NZ_ - 4, Math.ceil(w1) + 3);
      const s = box(u0, low - 3, w0, u1 - u0 + 1, Math.ceil((y1 - low) * k) + 7, w1 - w0 + 1), { g, M, M2 } = q;
      for (let z = 0; z < s.W; z++) for (let x = 0; x < s.M; x++) { const X = s.x0 + x, Z = s.z0 + z, a = ((X - mx) * ax + (Z - mz) * az) * (k - 1), X2 = X + ax * a - q.x0, Z2 = Z + az * a - q.z0, i0 = Math.floor(X2), k0 = Math.floor(Z2), u = X2 - i0, w = Z2 - k0; if (i0 < 0 || k0 < 0 || i0 > M - 2 || k0 > q.W - 2) continue;
        for (let y = 0; y < s.H; y++) { const Y2 = low + (s.y0 + y - low) / k - q.y0, j0 = Math.floor(Y2), v = Y2 - j0; if (j0 < 0 || j0 > q.H - 2) continue; const c = i0 + j0 * M + k0 * M2, d = c + M2, e = ((g[c] * (1 - u) + g[c + 1] * u) * (1 - v) + (g[c + M] * (1 - u) + g[c + M + 1] * u) * v) * (1 - w) + ((g[d] * (1 - u) + g[d + 1] * u) * (1 - v) + (g[d + M] * (1 - u) + g[d + M + 1] * u) * v) * w; if (e < -REACH + .01) continue;
          const i = x + y * s.M + z * s.M2, j = c + (u > .5 ? 1 : 0) + (v > .5 ? M : 0) + (w > .5 ? M2 : 0); s.g[i] = e; s.b[i] = q.b[j]; s.r[i] = q.r[j]; } }
      q = s; }
    m.q = q;
    // how far every column of it falls, cells: to the watch, the mat or the foam under it. Evened out, and passed on to the columns around (its outer part)
    let d = new Float32Array(q.M * q.W).fill(-1); for (let z = 0, c = 0; z < q.W; z++) for (let x = 0; x < q.M; x++, c++) { let y = 0; while (y < q.H && !(q.g[x + y * q.M + z * q.M2] > 0)) y++; if (y === q.H) continue; y += q.y0; const C = q.x0 + x + (q.z0 + z) * NX, top = (tops[C] - LO[1]) / CELL; let j = y - 1; while (j > top && !(E[C % NX + j * SY + (C / NX | 0) * SZ] > 1)) j--; d[c] = y - Math.max(j, Math.min(y, top)); }
    for (let i = 0; i < 5; i++) { const f = d.slice(); for (let z = 0, o = 0; z < q.W; z++) for (let x = 0; x < q.M; x++, o++) { let a = 0, n = 0; for (let w = z ? z - 1 : 0; w < q.W && w < z + 2; w++) for (let u = x ? x - 1 : 0; u < q.M && u < x + 2; u++) { const v = d[u + w * q.M]; if (v >= 0) { a += v; n++; } } if (n) f[o] = a / n; } d = f; }
    q.d = d; for (const v of d) m.way = Math.max(m.way, v);
    // every point of its surface: from where to where, and how far down then
    if (m.mesh) { const A = m.vb.array, v = m.v = new Float32Array(m.points * 7); for (let i = 0, j = 0; j < v.length; i += W, j += 7) { const x = v[j] = A[i], y = v[j + 1] = A[i + 1], z = v[j + 2] = A[i + 2]; to((x - LO[0]) / CELL, (z - LO[2]) / CELL); v[j + 3] = S1.x * CELL + LO[0]; v[j + 4] = (low + ((y - LO[1]) / CELL - low) * k) * CELL + LO[1]; v[j + 5] = S1.z * CELL + LO[2]; v[j + 6] = way(q, S1.x, S1.z); } }
  }
  function cutNext() { let [L, melts] = cuts.shift(); L = L.filter((o) => E[o] > 1); info.broke += L.length; if (L.length) breakOff(L, melts); }      // a tool may have been there since
  const way = (q, x, z) => { x = Math.min(q.M - 1.001, Math.max(0, x - q.x0)); z = Math.min(q.W - 1.001, Math.max(0, z - q.z0)); const i = x | 0, k = z | 0, u = x - i, w = z - k, o = i + k * q.M, v = (c) => Math.max(0, q.d[c]); return ((v(o) * (1 - u) + v(o + 1) * u) * (1 - w) + (v(o + q.M) * (1 - u) + v(o + q.M + 1) * u) * w) * CELL; };
  const redo = () => blocks.filter((b) => b.dirty).map((b) => [b, b.v]), ready = (c) => c.wait.every(([b, v]) => b.v !== v), drop = (c) => { if (c.mesh) { pile.remove(c.mesh); c.mesh.geometry.dispose(); } };      // redo — the blocks to be rebuilt; a piece starts falling when the hole it leaves is there, and is gone when it's in the surface below
  function land({ q }) {
    let y0 = NY, y1 = 0; for (let z = 0; z < q.W; z++) for (let x = 0; x < q.M; x++) { const d = Math.max(0, q.d[x + z * q.M]), X = q.x0 + x, Z = q.z0 + z, f = Math.floor(d), w = d - f, i0 = x + z * q.M2, top = (tops[X + Z * NX] - LO[1]) / CELL - 2;
      for (let y = 0; y < q.H; y++) { const Y = q.y0 + y - f; if (Y < 1 || Y < top) continue; const i = i0 + y * q.M, a = q.g[i], v = a + ((y + 1 < q.H ? q.g[i + q.M] : -REACH) - a) * w; if (v < -REACH + .1) continue; const e = Math.exp(v / K), p = X + Y * SY + Z * SZ, j = a > -REACH ? i : i + q.M; if (E[p] < e) { born[p] = q.b[j]; rust[p] = q.r[j]; } E[p] += e; y0 = Math.min(y0, Y); y1 = Math.max(y1, Y); } }
    if (y1 >= y0) touch(q.x0, y0, q.z0, q.x0 + q.M, y1, q.z0 + q.W);
  }
  function tumble(t) {                                    // once a frame
    let planned = false; falling = falling.filter((m) => {
      if (m.at !== null) { if (!ready(m)) return true; drop(m); return false; }
      if (m.t === null) { if (m.plan) { if (planned) return true; planned = true; m.plan(); m.plan = null; return true; } if (!ready(m)) return true; m.t = t; }
      const s = t - m.t, y = G_ / 2 * s * s;
      if (m.melts) { const k = 1 - (s / MELT) ** 2, [x0, y0, z0] = m.foot; if (k <= 0) { drop(m); return false; } if (m.mesh) { m.mesh.scale.setScalar(k); m.mesh.position.set(x0 * (1 - k), y0 * (1 - k) - Math.min(y, Math.max(0, y0 - topAt(x0, z0) - .5)), z0 * (1 - k)); } return true; }
      const w = m.sag < .95 ? Math.min(1, s / SAG) : 1, k = w * w * (3 - 2 * w); if (m.mesh) { const A = m.vb.array, v = m.v; for (let i = 0, j = 0; j < v.length; i += W, j += 7) { A[i] = v[j] + (v[j + 3] - v[j]) * k; A[i + 1] = v[j + 1] + (v[j + 4] - v[j + 1]) * k - Math.min(y, v[j + 6]); A[i + 2] = v[j + 2] + (v[j + 5] - v[j + 2]) * k; } m.vb.needsUpdate = true; }
      if (w === 1 && y >= m.way * CELL) { m.at = t; land(m); m.wait = redo(); if (rounds++ < 8) shaky = true; } return true; });      // landed, it may not hold there either: looked at again, up to 8 times after a stroke
  }

  // ── the surface: a point in every cell the surface crosses, at the mean of its crossings of the cell's edges, and a quad for every edge crossed ("surface nets"): smooth, no tables, a point is shared by its quads.
  // A block computes one layer of cells past its low sides, the same points its neighbors get: no seams
  const EDGE = [[0, 1], [0, 2], [0, 4], [1, 3], [1, 5], [2, 3], [2, 6], [3, 7], [4, 5], [4, 6], [5, 7], [6, 7]], V = [], I = [], W = 10, pile = new THREE.Group(); scene.add(pile);      // W — numbers per point: where, normal, born, rust, open, lit; pile — all the foam there is to see
  let G = new Float32Array((N + 5) ** 3), ids = new Int32Array((N + 1) ** 3), hide = new Uint8Array(0), onWatch = 0, hid = 0;      // hide — a point of the surface is deep inside the watch, not drawn; hid — how many points are under its surface at all: not seen, not foam left to clean
  // a box of sx × sy × sz cells from node x0, y0, z0; G — depths at its nodes from −2 to size + 2, filled by the caller. Into V and I; onWatch — how many of the points are on the watch, not on the mat or under the case
  function net(x0, y0, z0, sx, sy, sz, cut) {      // cut — the box is the grid itself (not a falling piece): faces deep inside the watch aren't drawn (what's just under its surface goes pixel by pixel, in the shader): a layer too thin to show sinks 0.12 mm under it and is gone, so its edge is round, not cut by the grid
    const M = sx + 5, M2 = M * (sy + 5), OFF = [0, 1, M, M + 1, M2, M2 + 1, M2 + M, M2 + M + 1], C = sx + 1, C2 = C * (sy + 1); V.length = I.length = onWatch = 0; if (ids.length < C2 * (sz + 1)) ids = new Int32Array(C2 * (sz + 1)); let nv = 0; hid = 0; if (cut && sd && hide.length < C2 * (sz + 1)) hide = new Uint8Array(C2 * (sz + 1));
    for (let z = -1, c = 0; z < sz; z++) for (let y = -1; y < sy; y++) for (let x = -1; x < sx; x++, c++) {
      const o = (x + 2) + (y + 2) * M + (z + 2) * M2; let s = 0; for (let q = 0; q < 8; q++) if (G[o + OFF[q]] > 0) s |= 1 << q; if (s === 0 || s === 255) { ids[c] = -1; continue; }
      let vx = 0, vy = 0, vz = 0, e = 0; for (const [u, w] of EDGE) { if ((s >> u & 1) === (s >> w & 1)) continue; const g0 = G[o + OFF[u]], g1 = G[o + OFF[w]], t = g0 / (g0 - g1); e++; vx += (u & 1) + ((w & 1) - (u & 1)) * t; vy += (u >> 1 & 1) + ((w >> 1 & 1) - (u >> 1 & 1)) * t; vz += (u >> 2) + ((w >> 2) - (u >> 2)) * t; }
      vx /= e; vy /= e; vz /= e; let nx = 0, ny = 0, nz_ = 0;
      for (let q = 0; q < 8; q++) { const h = o + OFF[q], k = (q & 1 ? vx : 1 - vx) * (q & 2 ? vy : 1 - vy) * (q & 4 ? vz : 1 - vz); nx += k * (G[h - 1] - G[h + 1]); ny += k * (G[h - M] - G[h + M]); nz_ += k * (G[h - M2] - G[h + M2]); }
      const l = Math.hypot(nx, ny, nz_) || 1; nx /= l; ny /= l; nz_ /= l; const wx = LO[0] + (x0 + x + vx) * CELL, wy = LO[1] + (y0 + y + vy) * CELL, wz = LO[2] + (z0 + z + vz) * CELL;
      const ix = clampI(Math.round(x0 + x + vx), NX - 1), iz = clampI(Math.round(z0 + z + vz), NZ_ - 1), near = ix + clampI(Math.round(y0 + y + vy), NY - 1) * SY + iz * SZ;
      let deepIn_ = false, under = false; if (cut && sd) { const X = x0 + x, Y = y0 + y, Z = z0 + z; if (X >= 0 && Y >= 0 && Z >= 0 && X < NX - 1 && Y < NY - 1 && Z < NZ_ - 1) { const g = X + Y * SY + Z * SZ; let h = 0; for (let q = 0; q < 8; q++) h += sd[g + (q & 1) + (q >> 1 & 1) * SY + (q >> 2) * SZ] * (q & 1 ? vx : 1 - vx) * (q & 2 ? vy : 1 - vy) * (q & 4 ? vz : 1 - vz); deepIn_ = h < -12; under = h < -1; } hide[c] = deepIn_ ? 1 : 0; }
      if (under) hid++; else if (by[ix + iz * NX] && wy > tops[ix + iz * NX] - 2) onWatch++;
      V.push(wx, wy, wz, nx, ny, nz_, born[near], rust[near], shade(wx, wy, wz, nx, ny, nz_), lit(wx, wy, wz, nx, ny, nz_)); ids[c] = nv++;
    }
    const at3 = (x, y, z) => { const c = (x + 1) + (y + 1) * C + (z + 1) * C2; return cut && sd && hide[c] ? -1 : ids[c]; };
    const quad = (a, b2, c, d, flip) => { if (a < 0 || b2 < 0 || c < 0 || d < 0) return; if (flip) I.push(a, c, b2, b2, c, d); else I.push(a, b2, c, c, b2, d); };
    for (let z = 0; z < sz; z++) for (let y = 0; y < sy; y++) for (let x = 0; x < sx; x++) { const o = (x + 2) + (y + 2) * M + (z + 2) * M2, s = G[o] > 0;
      if (s !== G[o + 1] > 0) quad(at3(x, y - 1, z - 1), at3(x, y, z - 1), at3(x, y - 1, z), at3(x, y, z), !s);
      if (s !== G[o + M] > 0) quad(at3(x - 1, y, z - 1), at3(x - 1, y, z), at3(x, y, z - 1), at3(x, y, z), !s);
      if (s !== G[o + M2] > 0) quad(at3(x - 1, y - 1, z), at3(x, y - 1, z), at3(x - 1, y, z), at3(x, y, z), !s); }
  }
  function mesh(b, x0, y0, z0, sx, sy, sz) {              // V and I — into b's mesh; made when first needed
    if (!b.mesh) { b.mesh = new THREE.Mesh(new THREE.BufferGeometry(), mat); b.mesh.castShadow = true; b.mesh.raycast = () => {}; b.mesh.geometry.boundingSphere = new THREE.Sphere(new THREE.Vector3(LO[0] + (x0 + sx / 2) * CELL, LO[1] + (y0 + sy / 2) * CELL, LO[2] + (z0 + sz / 2) * CELL), (Math.hypot(sx, sy, sz) / 2 + 1) * CELL); pile.add(b.mesh); }
    const g = b.mesh.geometry, wide = V.length / W > 65535; if (!b.vb || b.vb.array.length < V.length || b.ib.array.length < I.length) {      // room to grow: the buffers are remade only when the surface outgrows them
      g.dispose(); b.vb = new THREE.InterleavedBuffer(new Float32Array(Math.ceil(V.length * 1.5 / W) * W), W).setUsage(THREE.DynamicDrawUsage); b.ib = new THREE.BufferAttribute(new (wide ? Uint32Array : Uint16Array)(Math.ceil(I.length * 1.5)), 1).setUsage(THREE.DynamicDrawUsage);
      g.setAttribute('position', new THREE.InterleavedBufferAttribute(b.vb, 3, 0)); g.setAttribute('normal', new THREE.InterleavedBufferAttribute(b.vb, 3, 3)); g.setAttribute('kin', new THREE.InterleavedBufferAttribute(b.vb, 4, 6)); g.setIndex(b.ib); }
    b.vb.array.set(V); b.vb.clearUpdateRanges(); b.vb.addUpdateRange(0, V.length); b.vb.needsUpdate = true; b.ib.array.set(I); b.ib.clearUpdateRanges(); b.ib.addUpdateRange(0, I.length); b.ib.needsUpdate = true; g.setDrawRange(0, I.length); b.mesh.visible = true;
  }
  function build(i) {
    const b = blocks[i], x0 = (i % BX) * N, y0 = ((i / BX | 0) % BY) * N, z0 = (i / BX / BY | 0) * N; b.dirty = false; b.v++; let any = false, p = 0, pos = false, neg = false;
    for (let z = -2; z < N + 3; z++) for (let y = -2; y < N + 3; y++) for (let x = -2; x < N + 3; x++, p++) { const X = x0 + x, Y = y0 + y, Z = z0 + z, v = X < 0 || Y < 0 || Z < 0 || X >= NX || Y >= NY || Z >= NZ_ ? -REACH : deep(X + Y * SY + Z * SZ); G[p] = v; if (v > 0) pos = true; else neg = true; if (v > -REACH) any = true; }
    b.any = any; b.area = b.rest = V.length = I.length = 0; if (pos && neg) { net(x0, y0, z0, N, N, N, true); b.area = onWatch; b.rest = V.length / W - onWatch - hid; }
    b.dim = false; b.n = I.length ? V.length : 0; if (I.length) mesh(b, x0, y0, z0, N, N, N); else if (b.mesh) b.mesh.visible = false;
    for (const [x, y, z] of CASTS) { const X = i % BX + x, Y = (i / BX | 0) % BY + y, Z = (i / BX / BY | 0) + z; if (X >= 0 && Z >= 0 && X < BX && Z < BZ) { tiles[Z * BX + X] = 1; if (Y >= 0 && Y < BY) blocks[(Z * BY + Y) * BX + X].dim = true; } } tiles[(i / BX / BY | 0) * BX + i % BX] = 1;
  }
  // the shadow on what's under the foam (cast.js), a tile of N × N columns at a time
  const tiles = new Uint8Array(BX * BZ); function shadow(i) { tiles[i] = 0; const A = cast.image.data; for (let z = (i / BX | 0) * N, k = 0; k < N; k++, z++) for (let x = i % BX * N, j = 0; j < N; j++, x++) { const o = x + z * NX, X = LO[0] + x * CELL, Y = tops[o] + .6, Z = LO[2] + z * CELL; A[o * 2] = 255 * lit(X, Y, Z, 0, 1, 0); A[o * 2 + 1] = 255 * Math.min(1, shade(X, Y, Z, 0, 1, 0) * 1.02); } cast.needsUpdate = true; }
  function relight(b) { b.dim = false; if (!b.n) return; const A = b.vb.array; for (let o = 0; o < b.n; o += W) { A[o + 8] = shade(A[o], A[o + 1], A[o + 2], A[o + 3], A[o + 4], A[o + 5]); A[o + 9] = lit(A[o], A[o + 1], A[o + 2], A[o + 3], A[o + 4], A[o + 5]); } b.vb.clearUpdateRanges(); b.vb.addUpdateRange(0, b.n); b.vb.needsUpdate = true; }
  // light. full — how full of foam a place is, 0…1, soft at the surface (½ on it); the watch and the mat are full too, if a little less: they give some light back
  const full = (x, y, z) => { const i = Math.round((x - LO[0]) / CELL), j = Math.round((y - LO[1]) / CELL), k = Math.round((z - LO[2]) / CELL); if (i < 0 || j < 0 || k < 0 || i >= NX || j >= NY || k >= NZ_) return 0; const e = E[i + j * SY + k * SZ], f = e / (1 + e); return f < .7 && y < tops[i + k * NX] - .5 ? .7 : f; };
  // how open a point is to the room, 0…1: what's a few mm off, straight out and to the sides, shuts the light out — the folds between the lumps and the foot of a pile are darker
  const shade = (x, y, z, a, b, c) => { let s = 0, ux = b, uy = -a, uz = 0; if (a * a + b * b < .01) { ux = 1; uy = 0; } const l = Math.hypot(ux, uy, uz); ux /= l; uy /= l; const vx = b * uz - c * uy, vy = c * ux - a * uz, vz = a * uy - b * ux;
    for (const [d, w] of [[2.2, .45], [5, .33], [11, .22]]) { s += w * full(x + a * d, y + b * d, z + c * d); for (let i = 0; i < 4; i++) { const p = i & 1 ? (i & 2 ? .85 : -.85) : 0, q = i & 1 ? 0 : i & 2 ? .85 : -.85; s += w * full(x + (a * .6 + ux * p + vx * q) * d, y + (b * .6 + uy * p + vy * q) * d, z + (c * .6 + uz * p + vz * q) * d); } } return 1 - s / 5; };
  // how much of the lamp gets here through the foam on the way, 0…1: it isn't a wall, light soaks THRU mm into it, so a shadow's edge is soft and thin lumps glow
  const L0 = LAMP.clone().normalize(), THRU = 2.2, WAY = [1.2, 2.2, 3.5, 5.2, 7.5, 10.5, 14.5, 20].map((t, i, a) => [t, ((a[i + 1] ?? 25) - (a[i - 1] ?? .4)) / 2]);
  const thick = (x, y, z) => { x = (x - LO[0]) / CELL; y = (y - LO[1]) / CELL; z = (z - LO[2]) / CELL; const i = x | 0, j = y | 0, k = z | 0; if (x < 0 || y < 0 || z < 0 || i >= NX - 1 || j >= NY - 1 || k >= NZ_ - 1) return 0; const u = x - i, v = y - j, w = z - k, o = i + j * SY + k * SZ, l = (a) => { const g = E[a], h = E[a + 1]; return g + (h - g) * u; }, p = l(o), q = l(o + SY), r = l(o + SZ), s = l(o + SZ + SY), a = p + (q - p) * v, e = a + (r + (s - r) * v - a) * w; return e / (1 + e); };
  const lit = (x, y, z, a, b, c) => { x += a * .7; y += b * .7; z += c * .7; let s = 0; for (const [t, d] of WAY) { s += d * thick(x + L0.x * t, y + L0.y * t, z + L0.z * t); if (s > 9) break; } return Math.exp(-s / THRU); };

  // CASTS — the blocks around one whose light depends on it: the ones it throws a shadow on, and the nearest; when it's rebuilt, theirs is worked out again
  const CASTS = (() => { const m = new Map(); for (let x = 1; x < N; x += 7) for (let y = 1; y < N; y += 7) for (let z = 1; z < N; z += 7) for (const t of [0, 5, 10, 15, 20]) { const c = [x - L0.x * t, y - L0.y * t, z - L0.z * t].map((v) => Math.floor(v / N)); if (c.some((v) => v)) m.set(c.join(), c); } for (const c of [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]]) m.set(c.join(), c); return [...m.values()]; })();

  // ── the look: the colors, bubbles and glints of TINT (dirt.js), on the volume's own normals
  const mat = new THREE.MeshStandardMaterial({ roughness: .55, metalness: 0 });
  mat.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, { fNow: foam.now, nz, fSd: sdT });
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 kin; varying vec3 vO; varying vec4 vK;').replace('#include <begin_vertex>', `vec3 transformed=position; vO=position; vK=kin;`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\n${NZ} uniform float fNow; uniform highp sampler3D fSd; varying vec3 vO; varying vec4 vK; ${FROTH}`)
      .replace('#include <map_fragment>', `if(texture(fSd,((vO-vec3(${LO.map((v) => v.toFixed(1)).join(',')}))/${CELL.toFixed(3)}+.5)/vec3(${NX}.,${NY}.,${NZ_}.)).r*255.-128.<-1.2) discard; float pxO=length(fwidth(vO)), age=max(0.,fNow-vK.x), rl=vK.y; vec2 b1=texture(nz,vO/6.+.2).rg, b2=texture(nz,vO/1.9+.6).rg; ${TINT} cW=mix(cW,vec3(.88,.88,.875),.55*(1.-soak*.8)); diffuseColor=vec4(cW,1.);`)
      .replace('#include <normal_fragment_maps>', `${BUMP('(.16*b1.r+.08*b2.r)')} normal=normalize(normal+mat3(viewMatrix)*lean);`)
      // the lamp is mostly in the panorama: the part of the room's light that comes from its side (side) is dimmed by the foam in between (vK.w), the rest — by how closed in the point is (vK.z, lighter the whiter the foam is: light bounces about in a fold)
      .replace('#include <emissivemap_fragment>', `vec3 nW=normalize((vec4(normal,0.)*viewMatrix).xyz); float side=smoothstep(-.5,.9,dot(nW,LAMP_DIR)), op=vK.z, sun=vK.w; vec3 inn=op/(1.-cW*.55*(1.-op)), dim=inn*mix(vec3(1.),mix(vec3(.34,.37,.42),vec3(1.),sun),side);
        totalEmissiveRadiance+=cW*cW*inn*mix(vec3(.13,.145,.165),vec3(.46,.44,.41),sun)+wet(normal,normalize(vViewPosition),mat3(viewMatrix)*LAMP_DIR,mat3(viewMatrix)*glint)*sun*op;`)
      .replace('#include <aomap_fragment>', 'reflectedLight.directDiffuse*=sun; reflectedLight.directSpecular*=sun; reflectedLight.indirectDiffuse*=dim; reflectedLight.indirectSpecular*=dim*op;');
  };
  const MS = 5;                                           // how long a frame may spend on breaking off and rebuilding, ms: the rest waits for the next one
  let turn = 0, area = 0; function settle() {                       // once a frame, before the scene is drawn
    if (!foam.on) return void (E && (foam.left || foam.rest || live.length || falling.length) && clear());
    const t = now(); if (wet.size) swell(t); if (live.length) live = live.filter((p) => grow(p, t)); const clock = () => window.__real?.() ?? performance.now(), t0 = clock();
    if (shaky && !cuts.length && !(t - checked < .15 && t >= checked)) { shaky = false; checked = t; check(); info.check = clock() - t0; } while (cuts.length && clock() - t0 < MS) cutNext(); if (falling.length) { tumble(t); if (!falling.length) state.wiped++; }      // all of it down or gone: clean.js looks again, there may be no stroke after this
    const t1 = clock(); let n = 0; for (let j = 0; j < blocks.length; j++) { const i = (turn + j) % blocks.length; if (!blocks[i].dirty) continue; build(i); n++; if (clock() - t0 > MS) { turn = i + 1; break; } }
    if (clock() - t0 < MS) for (const b of blocks) if (b.dim) { relight(b); if (clock() - t0 > MS) break; }
    if (clock() - t0 < MS) for (let i = 0; i < tiles.length; i++) if (tiles[i]) { shadow(i); if (clock() - t0 > MS) break; }
    if (n) { area = foam.rest = 0; for (const b of blocks) { area += b.area * CELL * CELL; foam.rest += b.rest * CELL * CELL; } info.ms = clock() - t1; info.n = n; } foam.left = falling.length || cuts.length ? Math.max(area, 100) : area;      // a piece in the air may still land on the watch
    // the watch is free of foam: what fell on the mat goes down by itself, nobody has to clean the mat
    if (foam.left || !foam.rest || live.length || shaky) { dry = null; return; } dry ??= t; const k = 1 - Math.max(0, t - dry - .8) / 1.4; if (k <= 0 || t < dry) { clear(); state.wiped++; } else { pile.scale.y = k; pile.position.y = MAT * (1 - k); }
  }
  const info = { ms: 0, n: 0, check: 0, blocks, at, get live() { return live.length; }, get falling() { return falling.length; }, broke: 0, get E() { return E; } };
  // a collapse nobody sees, while the page is still loading: a blob in the air breaks off, sags and lands. Run for the first time in the middle of a stroke, this code — not compiled yet — would stop a phone for a few frames
  function rehearse() { open(); for (let i = 0; i < 4; i++) { for (let j = 0; j < 60; j++) grow({ x: LO[0] + 26 + rnd() * 9, y: LO[1] + 42 + rnd() * 16, z: rnd() * 7, r: 2, was: 0, t: 0 }, Infinity); for (const b of blocks) if (b.dirty) b.any = true; check(); while (cuts.length) cutNext(); blocks.forEach((b, i) => b.dirty && build(i)); for (const m of falling) m.plan?.(); for (const m of falling) m.plan = null; tumble(0); tumble(.01); tumble(9); clear(); } }
  const warm = (target, camera) => { rehearse(); const was = renderer.getRenderTarget(), g = new THREE.BufferGeometry(); for (const [k, n] of [['position', 3], ['normal', 3], ['kin', 4]]) g.setAttribute(k, new THREE.BufferAttribute(new Float32Array(n * 3), n)); const m = new THREE.Mesh(g, mat); renderer.setRenderTarget(target); const p = renderer.compileAsync(m, camera, scene); renderer.setRenderTarget(was); return p; };
  // the foam's clock moved on by d s (dirt.js: every couple of minutes it starts again from 0): every time kept here moves with it
  function shift(d) { if (!E) return; for (let o = 0; o < E.length; o++) if (E[o] > 0) born[o] -= d; if (skin) for (const q of skin.values()) for (let j = 0; j < q.t.length; j++) { q.t[j] -= d; q.s[j] -= d; } for (const p of live) p.t -= d; for (const m of falling) if (m.t !== null) m.t -= d; checked -= d; for (const b of blocks) if (b.any) b.dirty = true; }
  Object.assign(foam, { clear, shift, left: 0, rest: 0, solid: info, spray, wipe, march });
  return { settle, warm };
})();

export { volume };
