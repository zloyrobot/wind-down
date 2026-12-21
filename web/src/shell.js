// How far every node of the foam's grid (foam3d.js) is from the watch: a thin even layer of foam is all the nodes nearer than its thickness, round edges and gaps included.
// The watch's triangles give points on its surface, every node near one takes it, and passes it on to its neighbors; worked out once, while the page loads
import * as THREE from 'three';

const STEP = .8, BAND = 5.6, DEEP_IN = 2.6;                 // STEP — between the points, mm; BAND, DEEP_IN — how far from the surface nodes are kept, outside and inside, mm
// meshes; lo — the grid's corner, mm, nodes 1 mm apart; size — nodes; n — nodes in a block; rustAt(u, v) — the rust there. A map: block → { o: nodes' places in the grid, d: mm to the surface (inside — negative),
// n: its normal there (3 a node), r: rust under it, g: 1 — the surface there is see-through (the crystal) }
export function shell(meshes, lo, size, n, rustAt) {
  const [NX, NY, NZ] = size, SY = NX, SZ = NX * NY, P = [], seen = new Set(), q = new THREE.Matrix3();
  for (const o of meshes) {
    const g = o.geometry, see = o.material.transparent ? 1 : 0, p = g.attributes.position, m = g.attributes.normal, u = o.material.blending === THREE.AdditiveBlending ? null : g.attributes.uv1, I = g.index, e = o.matrixWorld.elements, c = p.count, w = new Float32Array(c * 3); q.getNormalMatrix(o.matrixWorld); const f = q.elements;
    for (let i = 0; i < c; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i); w[i * 3] = e[0] * x + e[4] * y + e[8] * z + e[12] - lo[0]; w[i * 3 + 1] = e[1] * x + e[5] * y + e[9] * z + e[13] - lo[1]; w[i * 3 + 2] = e[2] * x + e[6] * y + e[10] * z + e[14] - lo[2]; }
    for (let t = 0, T = I ? I.count : c; t < T; t += 3) {
      const a = I ? I.getX(t) : t, b = I ? I.getX(t + 1) : t + 1, d = I ? I.getX(t + 2) : t + 2, A = a * 3, B = b * 3, D = d * 3;
      const l = Math.sqrt(Math.max((w[A] - w[B]) ** 2 + (w[A + 1] - w[B + 1]) ** 2 + (w[A + 2] - w[B + 2]) ** 2, (w[D] - w[B]) ** 2 + (w[D + 1] - w[B + 1]) ** 2 + (w[D + 2] - w[B + 2]) ** 2, (w[A] - w[D]) ** 2 + (w[A + 1] - w[D + 1]) ** 2 + (w[A + 2] - w[D + 2]) ** 2)), k = Math.max(1, Math.ceil(l / STEP));
      for (let i = 0; i < k; i++) for (let j = 0; j < 2 * (k - i) - 1; j++) {      // the middles of k² smaller triangles
        const h = j >> 1, s = (i + (j & 1 ? 2 : 1) / 3) / k, r = (h + (j & 1 ? 2 : 1) / 3) / k, v = 1 - s - r, x = w[A] * v + w[B] * s + w[D] * r, y = w[A + 1] * v + w[B + 1] * s + w[D + 1] * r, z = w[A + 2] * v + w[B + 2] * s + w[D + 2] * r; if (x < 3 || y < 3 || z < 3 || x > NX - 4 || y > NY - 4 || z > NZ - 4) continue;
        const X = m.getX(a) * v + m.getX(b) * s + m.getX(d) * r, Y = m.getY(a) * v + m.getY(b) * s + m.getY(d) * r, Z = m.getZ(a) * v + m.getZ(b) * s + m.getZ(d) * r; let nx = f[0] * X + f[3] * Y + f[6] * Z, ny = f[1] * X + f[4] * Y + f[7] * Z, nz = f[2] * X + f[5] * Y + f[8] * Z; const L = Math.hypot(nx, ny, nz) || 1; nx /= L; ny /= L; nz /= L;
        const key = ((Math.floor(x / STEP) * 512 + Math.floor(y / STEP)) * 1024 + Math.floor(z / STEP)) * 8 + (nx > .5 ? 1 : nx < -.5 ? 2 : ny > .5 ? 3 : ny < -.5 ? 4 : nz > 0 ? 5 : 6); if (seen.has(key)) continue; seen.add(key);      // one a cell for every way it can face
        P.push(x, y, z, nx, ny, nz, see, u ? rustAt(u.getX(a) * v + u.getX(b) * s + u.getX(d) * r, u.getY(a) * v + u.getY(b) * s + u.getY(d) * r) : 0);
      } } }
  // dist — to the point's plane when it's nearly under the node, else to the point itself
  const S = new Float32Array(P), dist = new Float32Array(NX * NY * NZ).fill(99), id = new Int32Array(NX * NY * NZ), Q = [];
  const offer = (o, s) => { const x = o % NX - S[s], y = (o / NX | 0) % NY - S[s + 1], z = (o / SZ | 0) - S[s + 2], h = x * S[s + 3] + y * S[s + 4] + z * S[s + 5], side = Math.max(0, Math.sqrt(Math.max(0, x * x + y * y + z * z - h * h)) - STEP * .7), d = Math.sqrt(h * h + side * side); if (d >= dist[o] - 1e-4) return false; dist[o] = d; id[o] = s; return true; };
  for (let s = 0; s < S.length; s += 8) { const i = Math.floor(S[s]), j = Math.floor(S[s + 1]), k = Math.floor(S[s + 2]); for (let c = 0; c < 8; c++) { const o = i + (c & 1) + (j + (c >> 1 & 1)) * SY + (k + (c >> 2)) * SZ; if (offer(o, s)) Q.push(o); } }
  const face = (o, s) => (o % NX - S[s]) * S[s + 3] + ((o / NX | 0) % NY - S[s + 1]) * S[s + 4] + ((o / SZ | 0) - S[s + 2]) * S[s + 5] >= 0;      // which side of its point's plane a node is
  for (let a = 0; a < Q.length; a++) { const o = Q[a], s = id[o], x = o % NX, y = (o / NX | 0) % NY, z = o / SZ | 0; if (dist[o] > (face(o, s) ? BAND : DEEP_IN + 1) || x < 2 || y < 2 || z < 2 || x > NX - 3 || y > NY - 3 || z > NZ - 3) continue; for (const d of [1, -1, SY, -SY, SZ, -SZ]) if (offer(o + d, s)) Q.push(o + d); }
  // which side: the air is what can be reached from the grid's edge without coming nearer to the watch than NEAR (a surface between two nodes 1 mm apart is within ½ mm of one of them);
  // only right at the surface the point's normal tells: by the normal alone, nodes in the open air by the walls of the strap's holes and the bezel's steps would be "inside"
  const NEAR = .6, air = new Uint8Array(dist.length), F = new Int32Array(dist.length); let fn = 0;
  for (let z = 0; z < NZ; z++) for (let y = 0; y < NY; y++) for (let x = 0; x < NX; x++) if (x === 0 || y === 0 || z === 0 || x === NX - 1 || y === NY - 1 || z === NZ - 1) { const o = x + y * SY + z * SZ; if (dist[o] > NEAR) { air[o] = 1; F[fn++] = o; } }
  const go = (p) => { if (!air[p] && dist[p] > NEAR) { air[p] = 1; F[fn++] = p; } };
  for (let a = 0; a < fn; a++) { const o = F[a], x = o % NX, y = (o / NX | 0) % NY, z = o / SZ | 0; if (x < NX - 1) go(o + 1); if (x > 0) go(o - 1); if (y < NY - 1) go(o + SY); if (y > 0) go(o - SY); if (z < NZ - 1) go(o + SZ); if (z > 0) go(o - SZ); }
  // what the flood can't reach is either the inside of a part or a closed pocket: the one under the crystal, between it and the dial (which isn't a part here), is air, and it shows through the glass. So next to the glass
  // — a closed part, its sides all there — the side of its nearest face is believed however far it is
  const out = (o, s) => dist[o] <= NEAR || S[s + 6] ? face(o, s) : air[o] === 1;
  const lists = new Map(), BX = NX / n, BY = NY / n; for (let o = 0; o < dist.length; o++) { if (dist[o] > BAND) continue; const s = id[o], side = out(o, s); if (!side && dist[o] > DEEP_IN) continue; const b = ((o / SZ / n | 0) * BY + ((o / NX | 0) % NY / n | 0)) * BX + (o % NX / n | 0); let l = lists.get(b); if (!l) lists.set(b, l = []); l.push(o); }
  return new Map([...lists].map(([b, l]) => [b, { o: Int32Array.from(l), d: Float32Array.from(l, (o) => out(o, id[o]) ? dist[o] : -dist[o]), n: Float32Array.from({ length: l.length * 3 }, (_, i) => S[id[l[i / 3 | 0]] + 3 + i % 3]), r: Float32Array.from(l, (o) => S[id[o] + 7]), g: Uint8Array.from(l, (o) => S[id[o] + 6]) }]));
}
