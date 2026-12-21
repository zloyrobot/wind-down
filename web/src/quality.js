// Quality: the fps meter and the quality panel under it (tap on fps) — resolution, antialiasing, shadow map, shadow updates — and measure(): what a frame costs.
import * as THREE from 'three';
import { renderer, state } from './stage.js';
import { vcam } from './views.js';
import { Q, R_OPT, AA_OPT, SH_OPT, HZ_OPT, shadowSize, rt, fit } from './lens.js';

const meter = document.getElementById('meter'); document.addEventListener('visibilitychange', () => { state.fr = 0; state.t0 = performance.now(); });                       // the tab was hidden — that time doesn't count
state.fr = 0; state.t0 = state.tp = performance.now(); state.ts = 0;

// ── quality toggle: tap on fps. fps is capped by the screen refresh rate, so a frame's cost is measured: frames back to back for ~0.12 s after a warm-up, waiting for
// the GPU only at the start and end (reading a pixel of our own 1×1 target returns once everything is computed) — CPU and GPU together, with the GPU at full clock.
// Opening the panel or changing resolution, antialiasing or shadows measures the current setting (the picture freezes ~0.7 s); "Measure all options" — all resolutions ×
// antialiasing with the shadows as set, two passes, forward and back (the phone heats up), the best one in each cell. The view stays as it is; shadows are measured
// updated every frame (a) and not (b): 60/s — a, 30/s — (a + b) / 2, from afar — b (shadows there every 160 ms)
const qEl = document.getElementById('q'), qInfo = document.getElementById('qi'), qTable = document.getElementById('qt'), qBench = document.getElementById('qb');
const aaName = (v) => v === 'taa' ? 'TAA' : v === 'off' ? 'off' : v + '×', QROWS = { r: [R_OPT, (v) => +v.toFixed(2) + '×'], aa: [AA_OPT, aaName], sh: [SH_OPT, String], hz: [HZ_OPT, (v) => v + '/s'] };
for (const k in QROWS) document.getElementById('q' + k).append(...QROWS[k][0].map((v) => Object.assign(document.createElement('button'), { textContent: QROWS[k][1](v), onclick() { setQ(k, v); } })));
const probeRT = new THREE.WebGLRenderTarget(1, 1, { depthBuffer: false }), px1 = new Uint8Array(4);
const sync = () => { renderer.setRenderTarget(probeRT); renderer.clear(); renderer.readRenderTargetPixels(probeRT, 0, 0, 1, 1, px1); renderer.setRenderTarget(null); };      // the clear queues up behind everything already submitted
const meas = {}, BUDGET = 1000 / 60, ms1 = (v) => v.toFixed(1); let force = null, benching = false;          // force — whether to update shadows this frame (only while measuring)
const costOf = (c) => !c.near ? c.b : Q.hz === 60 ? c.a : (c.a + c.b) / 2;
function showQ() {
  for (const k in QROWS) [...document.getElementById('q' + k).children].forEach((b, i) => b.setAttribute('aria-pressed', QROWS[k][0][i] === Q[k]));
  if (benching) return;
  const key = (r, aa) => r + '/' + aa + '/' + Q.sh, c = meas[key(Q.r, Q.aa)], x = c && costOf(c);
  qInfo.textContent = `frame ${rt.width}×${rt.height}, antialiasing ${aaName(Q.aa)}, shadows ${Q.sh}², updated ${Q.hz} times a second up close` + (c ? ` · frame takes ${ms1(x)} ms — without the screen cap that would be ~${Math.round(1000 / x)} fps` : '');
  if (Object.keys(meas).filter((k) => k.endsWith('/' + Q.sh)).length < 2) return void qTable.replaceChildren();
  qTable.innerHTML = `<table><tr><th></th>${AA_OPT.map((aa) => `<th>${aaName(aa)}</th>`).join('')}</tr>` + R_OPT.map((r) => `<tr><th>${QROWS.r[1](r)}</th>` + AA_OPT.map((aa) => { const m = meas[key(r, aa)], v = m && costOf(m);
    return `<td class="${[v > BUDGET ? 'over' : '', r === Q.r && aa === Q.aa ? 'cur' : ''].join(' ').trim()}">${m ? ms1(v) : '·'}</td>`; }).join('') + '</tr>').join('') + '</table>'
    + `<p>ms per frame: rows — resolution, columns — antialiasing; shadows ${Q.sh}, updated up close ${Q.hz}/s; over ${ms1(BUDGET)} — under 60 fps</p>`;
}
async function measure(list, twice) {
  if (benching) return; benching = true; qBench.disabled = true; renderer.setAnimationLoop(null); const keep = { r: Q.r, aa: Q.aa }, near = vcam.position.length() < 400, best = {};
  const run = (sh) => { force = sh; for (let i = 0; i < 3; i++) state.frame(); sync(); const a = performance.now(); let n = 0; do { state.frame(); n++; } while (performance.now() - a < 120 || n < 8); sync(); force = null; return (performance.now() - a) / n; };
  const pause = () => new Promise((ok) => setTimeout(ok, 30)), order = twice ? [...list, ...list.slice().reverse()] : list; let k = 0;
  try {
    qInfo.textContent = 'measuring…'; await pause(); for (const t1 = performance.now() + (twice ? 1500 : 400); performance.now() < t1;) state.frame(); sync();
    for (const [r, aa] of order) {
      if (Q.r !== r || Q.aa !== aa) { Q.r = r; Q.aa = aa; fit(); }
      if (order.length > 1) { qInfo.textContent = `measuring ${++k} of ${order.length}…`; await pause(); }
      const c = { a: run(true), b: run(false), near }, id = r + '/' + aa + '/' + Q.sh, o = best[id]; best[id] = o ? { a: Math.min(o.a, c.a), b: Math.min(o.b, c.b), near } : c; }
    Object.assign(meas, best);
  } finally {
    if (Q.r !== keep.r || Q.aa !== keep.aa) { Q.r = keep.r; Q.aa = keep.aa; fit(); }
    force = null; state.ts = 0; benching = false; qBench.disabled = false; state.fr = 0; state.t0 = state.tp = performance.now(); renderer.setAnimationLoop(state.frame); showQ();
  }
}
const measureNow = () => measure([[Q.r, Q.aa]]);
function setQ(k, v) {
  if (benching) return; Q[k] = v; if (k === 'r' || k === 'aa') fit(); if (k === 'sh') shadowSize(); state.ts = 0;
  const p = new URLSearchParams(location.search); p.set(k, v); history.replaceState(history.state, '', '?' + p.toString().replace(/=(?=&|$)/g, ''));
  state.fr = 0; state.t0 = performance.now(); meter.textContent = '…'; showQ(); if (k !== 'hz') measureNow();
}
qBench.onclick = () => measure(R_OPT.flatMap((r) => AA_OPT.map((aa) => [r, aa])), true);
meter.onclick = () => { if (benching) return; qEl.hidden = !qEl.hidden; meter.setAttribute('aria-expanded', !qEl.hidden); showQ(); if (!qEl.hidden) measureNow(); };
showQ();

export { meter, qEl, QROWS, force, showQ };
