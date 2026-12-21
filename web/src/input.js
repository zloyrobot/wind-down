// Input: on the watch the pointer works with the current tool (work() every frame while held), off the watch it orbits the camera; picking a tool, pinch over the watch.
import * as THREE from 'three';
import { RUST, TARNISH, CONSOLE, renderer, camera, hint, state } from './stage.js';
import { vcam, orbit } from './views.js';
import { TOOLS, scrub, along, foam, puff, MIST } from './dirt.js';
import { hit } from './models.js';
import { tape } from './reel.js';
import { door } from './door.js';
import { over } from './hands.js';

// ── controls: on the watch — the tool, off the watch — orbit
const ray = new THREE.Raycaster(); ray.firstHitOnly = true; const v2 = new THREE.Vector2(), ring = document.getElementById('ring'), LEAD = (TARNISH ? 'Press the catch at the front to open the glass. ' : '') + `Drag off the ${CONSOLE ? 'console' : TARNISH ? 'compass' : 'watch'} to rotate, ` + (matchMedia('(pointer: coarse)').matches ? 'pinch' : 'scroll') + ' to zoom.';
const at = (e) => {                                                                                       // what was hit: a point on the watch
  const r = renderer.domElement.getBoundingClientRect(); v2.set((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2); ray.setFromCamera(v2, camera); const w = ray.intersectObjects(hit, false)[0];
  const f = foam.march && foam.on && !(w && state.tool !== 'spray') ? foam.march(ray.ray.origin, ray.ray.direction, w ? w.distance : 2000) : Infinity; if (f < Infinity) return { p: ray.ray.at(f, new THREE.Vector3()) };      // foam as a volume: the spray works on the foam in front, the other tools on the watch under it; off the watch — on the foam
  return w && { p: w.point }; };
const say = (t) => { if (hint.textContent !== t) hint.textContent = t; };
const bare = document.getElementById('mHands'), kit = document.getElementById('mTools');
function grip(on) { state.hands = on; ring.hidden = true; document.body.classList.toggle('hands', on); bare.setAttribute('aria-pressed', on); kit.setAttribute('aria-pressed', !on); }
// no tool, the thing in your hands (hands.js): after the finish, or by the button that is there from then on
const HELD = (CONSOLE ? 'Press the buttons, turn the contrast wheel, put the battery door back. ' : TARNISH ? 'Press the catch at the front to open or shut the glass. ' : RUST ? 'Press the pushers: start, stop, back to zero. Pull the crown out to set the time. ' : 'Turn the bezel. Pull the crown out to set the time. ') + 'Drag to turn it, ' + (matchMedia('(pointer: coarse)').matches ? 'pinch' : 'scroll') + ' to zoom.';
function hold() { grip(true); say(HELD); }
bare.onclick = hold; kit.onclick = () => pick(state.tool);
function pick(t) { grip(false); state.tool = t; for (const b of document.querySelectorAll('[data-tool]')) b.setAttribute('aria-pressed', b.dataset.tool === t); say(TOOLS[t].text + ' ' + LEAD); }
for (const b of document.querySelectorAll('[data-tool]')) b.onclick = () => pick(b.dataset.tool);      // the buttons themselves — dirt.js, next to TOOLS
function show(e, h) {                                                                                     // circle under the mouse — how much the tool covers
  if (e.pointerType !== 'mouse') return; const knob = h && door.near(h.p); renderer.domElement.style.cursor = knob ? 'pointer' : h ? 'none' : 'grab'; ring.hidden = !h || knob; if (!h || knob) return;
  const d = TOOLS[state.tool].r * innerHeight / Math.tan(camera.fov * Math.PI / 360) / h.p.distanceTo(camera.position); ring.style.cssText = `width:${d}px;height:${d}px;transform:translate(${e.clientX - d / 2}px,${e.clientY - d / 2}px)`; }
function work(t, dt) {                                                                                    // once per frame while held down
  const h = state.next, T = TOOLS[state.tool], a = state.last && state.last.p.distanceTo(h.p) < 25 ? state.last.p : h.p, len = a.distanceTo(h.p); if (len > .05) along.copy(h.p).sub(a).setY(0).normalize();
  tape(t, state.tool, a, h.p, Math.min(2.5, dt * 60)); scrub(a, h.p, T, Math.min(2.5, dt * 60), t / 1000); if (state.tool === 'spray' && Math.random() < .6) puff(h.p, 1, T.r * .6, MIST); if (state.tool === 'brush' && len > .4 && Math.random() < .35) puff(h.p, 1, T.r * .5);
  state.last = h;
}
// a tap on the compass's catch opens or shuts its glass (door.js), in your hands too
renderer.domElement.addEventListener('pointerdown', (e) => { state.fly = state.zoomTo = null; if (e.button) return; const h = at(e); if (h && door.near(h.p)) return void door.to(!door.open); if (state.hands) return; if (h && tch.size < 2) { state.on = true; orbit.enabled = false; state.last = state.next = h; show(e, h); } }, true);
addEventListener('pointermove', (e) => { if (state.on) { state.next = at(e) || null; show(e, state.next); } else if (e.pointerType === 'mouse' && !e.buttons) { const h = e.target === renderer.domElement ? at(e) : null; if (state.hands) renderer.domElement.style.cursor = (h && door.near(h.p)) || (e.target === renderer.domElement && over(e)) ? 'pointer' : 'grab'; else show(e, h); } });
for (const t of ['pointerup', 'pointercancel']) addEventListener(t, () => { state.on = false; state.last = state.next = null; orbit.enabled = true; });
renderer.domElement.addEventListener('wheel', () => { state.fly = state.zoomTo = null; }, { capture: true, passive: true });
addEventListener('keydown', (e) => { const t = Object.keys(TOOLS)[e.key - 1]; if (t && !e.metaKey && !e.ctrlKey && !e.altKey) pick(t); });
// pinch over the watch: the brush took the first finger and OrbitControls doesn't know about it — we zoom ourselves
const tch = new Map(); let gap = 0; const span = () => { const [a, b] = [...tch.values()]; return Math.hypot(a[0] - b[0], a[1] - b[1]); };
renderer.domElement.addEventListener('pointerdown', (e) => { if (e.pointerType !== 'touch') return; tch.set(e.pointerId, [e.clientX, e.clientY]); if (tch.size === 2 && !orbit.enabled) { state.on = false; state.last = state.next = null; gap = span(); } }, true);
addEventListener('pointermove', (e) => { if (!tch.has(e.pointerId)) return; tch.set(e.pointerId, [e.clientX, e.clientY]); if (gap && tch.size === 2) { const s = span(); vcam.position.setLength(THREE.MathUtils.clamp(vcam.position.length() * gap / s, orbit.minDistance, orbit.maxDistance)); gap = s; } });
for (const t of ['pointerup', 'pointercancel']) addEventListener(t, (e) => { tch.delete(e.pointerId); gap = 0; });

// a phone goes full screen at the first touch: the browser allows it only from a tap. Left full screen yourself (back gesture, swipe) — the page doesn't ask again.
// Android Chrome, Firefox; Safari on iPhone has no full screen for pages (only on iPad), there nothing happens
const FULL = document.documentElement;
if (matchMedia('(pointer: coarse)').matches && FULL.requestFullscreen) {
  const ask = (e) => { if (e.pointerType === 'mouse' || document.fullscreenElement) return; FULL.requestFullscreen({ navigationUI: 'hide' }).then(() => removeEventListener('pointerup', ask, true), () => {}); };
  addEventListener('pointerup', ask, true);
  document.addEventListener('fullscreenchange', () => { if (!document.fullscreenElement) removeEventListener('pointerup', ask, true); });
}

export { pick, hold, work };
