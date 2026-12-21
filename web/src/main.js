// The watch in the workshop, in real time. Room light is baked in Blender (bake.py); dirt in layers (dirt.py): crevice gunk, grease and dust are wiped along the second UV map (uv1).
// Entry point. The order of the imports is the order the modules run in. Every module after models.js imports it (directly or through another module): that is what makes it wait for the top-level await there.
import * as THREE from 'three';
import { B, renderer, scene, camera, state } from './stage.js';
import { vcam, tgt, aimNow, orbit, go, placeCamera } from './views.js';
import { full } from './passes.js';
import { masks, foam, foamClock, gel, cure, src, soil, TOOLS, scrub, mips, smoke, drift } from './dirt.js';
import { rise } from './lighting.js';
import { sun, part, workshop } from './models.js';
import { dust, steam } from './air.js';
import { volume } from './foam3d.js';
import { Q, rt, rb, rh, rg, tA, tB, tC, tileA, tileB, tileC, blur, dof, glow, last_, wake, taaStart, taaEnd } from './lens.js';
import { pick, work } from './input.js';
import { clean, measure, views } from './clean.js';
import { reel, next, place, grab } from './reel.js';
import { finish } from './finish.js';
import { showZoom } from './zoom.js';
import { boot } from './screen.js';
import { hands, works } from './hands.js';
import { meter, qEl, QROWS, force, showQ } from './quality.js';
import { door } from './door.js';

const { settle, warm } = volume ?? { settle() {}, warm() {} };      // the chronograph's foam (foam3d.js); nothing to do on the others
const ahead = new THREE.Vector3(), front = (p) => { if (!volume || !foam.left) return p; const l = ahead.copy(p).sub(camera.position).length(), f = foam.march(camera.position, ahead.divideScalar(l), l); return f < l ? p.copy(camera.position).addScaledVector(ahead, f + 2) : p; };      // a pile of foam on the way to p: the focus is on it, not on what's behind
const NEEDLE = part.needle ? 2 * Math.atan2(part.needle.quaternion.y, part.needle.quaternion.w) : 0;      // where the compass's needle stuck, radians from north (compass.py STUCK)
let shot = document.getElementById('shot'), focus = 180, needle = NEEDLE; const fp = new THREE.Vector3(0, 4, 2), WATCH = B(-6, -4, 6), dir = new THREE.Vector3(), q = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0), HANDS = [['hour', 43200], ['minute', 3600], ['seconds', 60]].filter(([k]) => part[k]).map(([k, T]) => [part[k], part[k].quaternion.clone(), T]);      // hand, its start turn, seconds per revolution. Turned on top of the start quaternion: as Euler angles three.js stores the seconds hand's as (π, y, π), and turning its .y would go counterclockwise

function frame() {
  const R = reel.on ? next() : null; if (reel.on && !R) return;                  // the before/after reel (reel.js) renders a frame only when its next one is due, on its own clock
  const t = R ? R.t : performance.now(); foamClock(R ? R.st : t / 1000); cure(R ? R.st : t / 1000); const dt = R ? 1 / 30 : Math.min(.1, Math.max(0, (t - state.tp) / 1000)); state.tp = t;
  if (state.on && state.next && !R) work(t, dt); else if (state.on) state.last = null; drift(dt);
  if (wake.value < 1) wake.value = Math.min(1, wake.value + Math.max(dt, 0) / .9);                                              // the real watch is here: the picture brightens out of the preview's dark over 0.9 s
  if (workshop.in && rise.value < 1) rise.value = Math.min(1, rise.value + Math.max(dt, 0) / .8);                                 // the workshop has arrived: its light comes up over 0.8 s
  // the watch stands until it's clean (clean.js), then starts: the balance swings up to its full amplitude over 1.5 s, the hands move on from where they stood, at real speed, a step with every beat
  const run = R ? R.run : clean.at === null ? 0 : Math.max(0, t - clean.at) / 1000;
  const W = R ? null : works.time(run, dt), beat = W ? W.beat : Math.floor(Math.max(0, run - .3) * 6) / 6, set = W ? W.set : 0;      // in your hands the crown stops the watch and sets it (hands.js); the clip shows it as it started
  if (part.balance) part.balance.rotation.y = 2.3 * THREE.MathUtils.smoothstep(run, 0, 1.5) * (W ? W.live : 1) * Math.sin(t / 1000 * Math.PI * 2 * 3); for (const [h, q0, T] of HANDS) h.quaternion.setFromAxisAngle(UP, -(beat + (T > 60 ? set : 0)) / T * Math.PI * 2).multiply(q0);      // 21,600 vibrations per hour; the crown sets the hour and minute hands, not the seconds
  if (part.needle) { const k = Math.max(0, run - .25); needle = clean.at === null && !R ? needle + (NEEDLE - needle) * Math.min(1, dt * 5) : NEEDLE * Math.exp(-k / 1.15) * Math.cos(k * Math.PI * 2 / 1.7) + .005 * Math.sin(t / 1000 * 5.3) * Math.min(1, run); part.needle.quaternion.setFromAxisAngle(UP, needle); }      // the compass: the needle stuck where it was, freed it swings through north and settles on it, a little alive; dirty again (finish.js) — it creeps back to where it stuck
  boot(R ? R.run : clean.at === null ? -1 : run, !!R);                                                                    // the console has no hands: its screen lights up instead (screen.js)
  hands(dt);
  door.tick(dt); if (R) place(camera, tgt); else { placeCamera(dt); showZoom(); }
  if (force !== null) sun.shadow.needsUpdate = force;
  else if (t - state.ts > (vcam.position.length() < 400 ? 960 / Q.hz : 160) || t < state.ts) { state.ts = t; sun.shadow.needsUpdate = true; }                                          // only the balance and the hands move in the shadows: 60 times a second is enough, from afar even six
  // focus on the watch (or under the brush; in the reel — under its stroke, at a cut at once), in the wide shot — on the bench
  camera.getWorldDirection(dir); fp.lerp(R?.focus ?? (state.on && state.next ? state.next.p : front(q.copy(tgt).setY(tgt.y + 3)).lerp(WATCH, aimNow)), R?.cut ? 1 : Math.min(1, dt * 6)); focus = q.copy(fp).sub(camera.position).dot(dir);
  dof.uniforms.f.value = focus; dof.uniforms.k.value = rt.height * 3.6 / (2 * Math.tan(camera.fov * Math.PI / 360) * focus) / 2;
  const D = dust.m.uniforms, F = dof.uniforms; F.cam.value.copy(camera.position); F.iv.value.copy(camera.projectionMatrixInverse).premultiply(camera.matrixWorld);
  steam.material.uniforms.t.value = t / 1000; steam.rotation.y = Math.atan2(camera.position.x - steam.position.x, camera.position.z - steam.position.z);
  D.t.value = t / 1000; D.z.value = rt.depthTexture; D.f.value = focus; D.k.value = F.k.value; D.mx.value = F.mx.value; D.px.value = smoke.m.uniforms.px.value = rt.height / (2 * Math.tan(camera.fov * Math.PI / 360));
  mips(t, R || !state.on); settle(); if (!R) measure(t); taaStart(camera); renderer.setRenderTarget(rt); renderer.render(scene, camera); taaEnd(camera); full(tileA, tA); full(tileB, tB); full(tileC, tC); full(blur, rh);
  rb.texture.generateMipmaps = false; full(dof, rb); rb.texture.generateMipmaps = true; renderer.autoClear = false; renderer.render(dust.sc, camera); renderer.autoClear = true; full(glow, rg); full(last_, null); if (R) grab(renderer.domElement); else finish(t);
  if (shot) { const s = shot; shot = null; requestAnimationFrame(() => { s.classList.add('gone'); setTimeout(() => s.remove(), 700); }); }      // the first real frame is up: the picture of the watch (index.html) fades out over it
  state.fr++; if (t - state.t0 > 1000) { window.fps = state.fr * 1000 / (t - state.t0); state.fr = 0; state.t0 = t; meter.textContent = Math.round(window.fps) + ' fps · ' + QROWS.r[1](Q.r) + (qEl.hidden ? ' ▾' : ' ▴'); if (!qEl.hidden) showQ(); }
}
state.frame = frame;
renderer.setAnimationLoop(frame);
pick(state.tool);
workshop.done.then(() => warm(rt, camera));
window.dbg = { state, wake, reel, clean, door, views, workshop, rise, wash() { soil(0); }, src, TOOLS, pick, masks, foam, gel, THREE, B, camera, vcam, orbit, scrub, scene, renderer, soil, sun, go, frame, dof, last: last_, dust, get rt() { return rt; }, get rb() { return rb; }, half: blur, get rh() { return rh; }, full, glow, tiles: { tileA, tileB, tileC, get A() { return tA; }, get B() { return tB; }, get C() { return tC; } }, get rg() { return rg; } };
