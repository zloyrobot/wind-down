// Clean: how much of the dirt you can see is gone — the watch drawn from a few fixed views with the dirt as its color, read back while the player works.
// Once it's clean enough the watch starts (main.js): until then the balance and the hands stand still.
import * as THREE from 'three';
import { FOAM, RUST, TARNISH, CONSOLE, renderer, state } from './stage.js';
import { masks, foam, noFoam } from './dirt.js';
import { hit } from './models.js';
import { door } from './door.js';

// what is measured: the head and the first link on each side (ZONE: |z| ≤ 35 mm — what fills the view at the start; the rest of the bracelet
// isn't needed for the watch to start), and only what the camera can ever see — it stays above the mat
// (views.js, maxPolarAngle), so the case back and the inner side of the bracelet don't count.
// Views: straight down and four around at 55° from the vertical, all at the same scale — MMPX mm per pixel, so every square millimeter weighs the same.
// A pixel samples the mask at one point (mip 0: averaging would wash thin crevice gunk out)
const ZONE = CONSOLE ? 1e4 : TARNISH ? 80 : 35, MMPX = .5, DIRS = [[0, 1, 0], ...[0, 1, 2, 3].map((i) => [Math.sin(.96) * Math.cos(i * Math.PI / 2 + .6), Math.cos(.96), Math.sin(.96) * Math.sin(i * Math.PI / 2 + .6)])];
const DONE = .9;                                      // this share of the dirt gone — the watch is clean
const FOAM_LEFT = 15;                                  // … and no foam left anywhere on the watch, the strap too: at most this many mm² (foam3d.js) — specks nobody would find
const MS = new THREE.Scene();
// how visible the dirt is at a point — the same thresholds as dirty() in dirt.js: crevice gunk (soapy rim and packed), grease (dimmer), dust, rust, tarnish or sticky residue. r — dirt, g — the watch is here
const ZONE_V = `varying float vZ; void main(){ vec4 w=modelMatrix*vec4(position,1.); vZ=w.z; gl_Position=projectionMatrix*viewMatrix*w;`, ZONE_F = `varying float vZ; void main(){ ${FOAM ? `float zn=step(abs(vZ),${ZONE}.);` : `if(abs(vZ)>${ZONE}.) discard;`}`;      // the chronograph is drawn whole: outside the zone nothing counts
const look = (glass) => new THREE.ShaderMaterial({ uniforms: { m: { value: glass ? masks.glass.texture : masks.metal.texture } },
  vertexShader: 'attribute vec2 uv1; varying vec2 vD; ' + ZONE_V + ' vD=uv1; }',
  fragmentShader: `uniform sampler2D m; varying vec2 vD; ${ZONE_F} vec4 d=textureLod(m,vD,0.);
    float r=smoothstep(.22,.64,d.r), g=smoothstep(.05,.7,d.g)*${glass ? '.6' : '.8'}, b=${glass ? 'clamp(d.b*1.08,0.,1.)' : 'smoothstep(.07,1.,d.b)'}, a=${(RUST || CONSOLE) && !glass ? 'smoothstep(.10,.30,d.a)' : TARNISH && !glass ? 'smoothstep(.04,.42,d.a)' : '0.'};
    gl_FragColor=${FOAM ? 'vec4(max(max(r,b),max(g,a))*zn,zn,0.,1.)' : 'vec4(max(max(r,b),max(g,a)),1.,0.,1.)'}; }`, side: THREE.DoubleSide });
const box = new THREE.Box3(); door.pose(.5);      // the compass is measured with its glass upright: the card and the needle under it count, the lid shows
for (const o of hit) { const glass = o.material.blending === THREE.AdditiveBlending; const p = new THREE.Mesh(o.geometry, look(glass)); p.matrixAutoUpdate = false; p.matrix.copy(o.matrixWorld); MS.add(p); box.expandByObject(o); }      // glass — the crystal: only reflections, added on top (mirror in models.js)
if (!RUST) { box.min.z = Math.max(box.min.z, -ZONE); box.max.z = Math.min(box.max.z, ZONE); }
const mid = box.getCenter(new THREE.Vector3()), far = box.getSize(new THREE.Vector3()).length(), corner = new THREE.Vector3();
let x0 = 0; const cams = DIRS.map(([x, y, z]) => {                                                      // each view: the box's corners in its camera space → the frustum and the viewport
  const c = new THREE.OrthographicCamera(); c.position.set(x, y, z).multiplyScalar(far).add(mid); if (y > .99) c.up.set(0, 0, -1); c.lookAt(mid); c.updateMatrixWorld();
  const b = new THREE.Box3(); for (let i = 0; i < 8; i++) b.expandByPoint(corner.set(i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, i & 4 ? box.max.z : box.min.z).applyMatrix4(c.matrixWorldInverse));
  Object.assign(c, { left: b.min.x, right: b.max.x, bottom: b.min.y, top: b.max.y, near: -b.max.z - 1, far: -b.min.z + 1 }); c.updateProjectionMatrix();
  c.vp = [x0, 0, Math.ceil((b.max.x - b.min.x) / MMPX), Math.ceil((b.max.y - b.min.y) / MMPX)]; x0 += c.vp[2]; return c; }); door.pose(0);
const rt = new THREE.WebGLRenderTarget(x0, Math.max(...cams.map((c) => c.vp[3])), { depthBuffer: true }), buf = new Uint8Array(rt.width * rt.height * 4);

// share of the dirt seen at the start that is gone: 0 — as dirty as at the start, 1 — spotless. foam — how much foam is left on the watch, mm² (foam3d.js); at — when it got clean (performance.now), null — not yet
const clean = { dirt: null, start: null, share: 0, foam: 0, at: null };
// one view a frame (the whole watch each time: all five in one frame would be a jolt on a phone), read back after the last
let seen = -1, busy = false, last = 0, view = -1, gen = 0, off = false;
// dirty again (finish.js): forget() — not clean any more, nothing measured until watch(); gen — a readback still on its way then belongs to the old dirt
function forget() { off = true; gen++; clean.at = null; clean.share = 0; if (view >= 0) { view = -1; busy = false; } }
function watch() { off = false; seen = -1; }
function measure(t) {                                 // once a frame: draws and reads back only if the dirt changed and not more than twice a second
  if (off) return;
  if (view < 0) {
    if (busy || state.wiped === seen || t - last < 500) return; seen = state.wiped; last = t; busy = true; view = 0;
  }
  const ac = renderer.autoClear, cc = renderer.getClearColor(new THREE.Color()), ca = renderer.getClearAlpha(), c = cams[view]; renderer.autoClear = true; renderer.setClearColor(0, 0);
  if (!view) { rt.scissorTest = false; renderer.setRenderTarget(rt); renderer.clear(); }
  rt.scissorTest = true; rt.viewport.set(...c.vp); rt.scissor.set(...c.vp); renderer.setRenderTarget(rt); renderer.render(MS, c); rt.scissorTest = false;
  renderer.setRenderTarget(null); renderer.setClearColor(cc, ca); renderer.autoClear = ac;
  if (++view < cams.length) return; view = -1; const g = gen;
  renderer.readRenderTargetPixelsAsync(rt, 0, 0, rt.width, rt.height, buf).then(() => {
    if (g !== gen) return;
    let d = 0, n = 0; for (let i = 0; i < buf.length; i += 4) if (buf[i + 1] > 127) { d += buf[i]; n++; } clean.foam = foam.left || 0; if (!foam.left && !foam.rest && foam.on && state.wiped === seen) noFoam();      // all wiped off (and no stroke since): the foam masks rest until the next spray, and strokes cost what they cost without foam
    clean.dirt = n ? d / n / 255 : 0; clean.start ??= clean.dirt; clean.share = clean.start > 0 ? Math.max(0, 1 - clean.dirt / clean.start) : 1;
    if (clean.share >= DONE && clean.foam <= FOAM_LEFT && clean.at === null) clean.at = performance.now();      // the compass: its glass open or shut, all the same
  }).finally(() => { busy = false; });
}

export { clean, measure, forget, watch, DONE, rt as views };
