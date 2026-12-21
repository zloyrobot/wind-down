// Zoom scale on the right: drag, tap, wheel or keys set the distance; long ticks are views — a tap flies there; showZoom() moves the knob every frame.
import * as THREE from 'three';
import { state } from './stage.js';
import { vcam, VIEWS, orbit, go } from './views.js';
import './input.js';      // module order: this runs after input.js, so after the models have loaded — the scale gets its ticks and comes alive only then

// ── zoom: the scale on the right, top is closer (like the wheel, but you see where you are); long ticks — views of the watch and the bench: tap one — the camera flies there and to the same angle
const zoomEl = document.getElementById('zoom'), zoomBox = zoomEl.firstElementChild, knob = zoomBox.firstElementChild;
const lnMin = Math.log(orbit.minDistance), lnMax = Math.log(orbit.maxDistance);
const posOf = (d) => THREE.MathUtils.clamp((Math.log(d) - lnMin) / (lnMax - lnMin), 0, 1), distOf = (p) => Math.exp(lnMin + (lnMax - lnMin) * THREE.MathUtils.clamp(p, 0, 1));
const MARKS = ['watch', 'bench'].map((n) => ({ n, p: posOf(VIEWS[n].length()) })), TICKS = 16;
const tick = (p, big) => Object.assign(document.createElement('b'), { className: big ? 'big' : '', style: `top:${p * 100}%` });
for (let i = 0; i <= TICKS; i++) if (!MARKS.some((m) => Math.abs(m.p - i / TICKS) < .03)) zoomBox.append(tick(i / TICKS));
zoomBox.append(...MARKS.map((m) => tick(m.p, true)), knob);
const zoomNow = () => posOf(state.zoomTo ?? vcam.position.length()), pAt = (e) => { const r = zoomBox.getBoundingClientRect(); return (e.clientY - r.top) / r.height; };
let zDrag = null, zShown = -1;
zoomEl.addEventListener('pointerdown', (e) => { if (e.button) return; e.preventDefault(); zoomEl.focus({ preventScroll: true }); zoomEl.setPointerCapture(e.pointerId); zDrag = { y: e.clientY, moved: false }; state.fly = null; state.zoomTo = distOf(pAt(e)); });
zoomEl.addEventListener('pointermove', (e) => { if (!zDrag) return; if (Math.abs(e.clientY - zDrag.y) > 4) zDrag.moved = true; state.zoomTo = distOf(pAt(e)); });
zoomEl.addEventListener('pointerup', (e) => {
  if (zDrag && !zDrag.moved) { const r = zoomBox.getBoundingClientRect(), m = MARKS.find((m) => Math.abs(r.top + m.p * r.height - e.clientY) < 10); if (m) go(m.n); }
  zDrag = null; });
zoomEl.addEventListener('pointercancel', () => { zDrag = null; });
zoomEl.addEventListener('wheel', (e) => { e.preventDefault(); state.fly = null; state.zoomTo = distOf(zoomNow() + Math.sign(e.deltaY) * Math.min(.08, Math.abs(e.deltaY) * .0015)); }, { passive: false });
zoomEl.addEventListener('keydown', (e) => {
  const step = { ArrowUp: -1 / TICKS, ArrowDown: 1 / TICKS, PageUp: -.25, PageDown: .25, Home: -1, End: 1 }[e.key]; if (!step) return;
  e.preventDefault(); state.fly = null; state.zoomTo = distOf(zoomNow() + step); });
function showZoom() { const p = posOf(vcam.position.length()); if (Math.abs(p - zShown) < 1e-4) return; zShown = p; knob.style.top = p * 100 + '%'; zoomEl.setAttribute('aria-valuenow', Math.round(p * 100)); }

export { showZoom };
