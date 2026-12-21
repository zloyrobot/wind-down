// Reel: the player's own cleaning, 9:16 for Shorts, Reels and TikTok: short pieces of real cleaning joined
// by cuts, not sped up. While you play, every stroke goes on a tape (tape(), called from input.js): the tool, where it went, how hard, and the camera you
// were looking through. That's a few numbers a frame: nothing is rendered or encoded while you play.
// At the finish the watch is made as dirty as it was at the start and the tape is played back through the same scrub() (dirt.js). The best pieces play at
// their real speed; whatever happened between them is applied off screen over a few frames, so after each cut the watch is exactly as far along as it was then.
// Then the watch starts and ticks, and the camera circles it. When the reel ends, the whole tape has been applied: the watch is as you left it.
// Rendered by the page's own pipeline at 1080×1920 (size.lock in lens.js) with its own camera and clock: main.js asks next() at the top of every frame,
// and a frame is due once real time reaches it, so the reel plays at its real speed on the card. Each frame goes with the captions and the touch mark onto
// a 2D canvas (the preview on the finish card), then into VideoEncoder (H.264) and mp4.js. The ticks are synthesized offline (sound.js) into AudioEncoder (AAC).
// No H.264 encoder: the reel still plays, there's just no file. No AAC: a silent file.
import * as THREE from 'three';
import { CONSOLE, CLIP, camera, TARNISH } from './stage.js';
import { door } from './door.js';
import { tgt as viewTgt } from './views.js';
import { TOOLS, scrub, soil, puff, MIST } from './dirt.js';
import { size, fit, taaCut } from './lens.js';
import { tick, chime } from './sound.js';
import { mp4, aacConfig, stripAdts } from './mp4.js';

const W = 1080, H = 1920, FPS = 30, BITRATE = 6e6, RATE = 48000;
// speed — how fast the pieces play (1 — as you cleaned); piece — the longest piece, s; total — how much cleaning the clip shows, s; hold — the dirty watch
// before the first stroke; end — the watch ticking. Change them in the console (dbg.reel.opt) before the finish to compare
const opt = { speed: 1, piece: 2.4, total: 15, hold: .7, end: 3.8, hookFor: 2.6, into: .5 };      // hookFor: s, the opening line on screen; into: a story opens this many s into the first stroke
const LEAD = .2, GAP = .35, TAIL = .15, MIN = .8;          // a piece starts this much before its first stroke, ends at a pause in the strokes longer than GAP (TAIL after the last one); shorter than MIN — not taken
const CELL = 2, FRESH = { brush: .25, cloth: .6, pick: .35, pen: .6, spray: .3, swab: .5, vinegar: .5, gel: .3, polish: .5 };   // what a stroke is worth: the share of its path over places this tool hasn't been yet (cells of CELL mm); FRESH — what a second pass is worth
const FOAM = 4, WIPE = 1.5;                                // foam for plan(): cells of FOAM mm the spray went over; WIPE — what the cloth's path over foam is worth: everything comes off at once there
const AIM = CONSOLE ? new THREE.Vector3(0, 6, -2) : new THREE.Vector3(2, 1, 14), FOV = CONSOLE ? 30 : 24, BACK = 250;      // the ending: the camera looks just below the dial (the head sits in the upper half, the captions go under it) with a long lens, circles 37° and moves in a little; the console — at the middle of its face, its screen in the upper half
const CODECS = ['avc1.640028', 'avc1.4d0028', 'avc1.42e028'];                 // H.264 High / Main / Baseline, level 4.0 (1080p)

const cv = Object.assign(document.createElement('canvas'), { width: W, height: H }), g = cv.getContext('2d');
const log = [];                                        // the tape: { t (s), tool, a, b, k, p, g (the camera and what it looked at), fov, asp }
let left = false;                                          // the compass's glass as you left it when the reel began: so it is at the ending
const reel = { on: false, run: -1, canvas: cv, opt, stats: {}, tape: log };   // run — seconds since the watch started in the reel (negative — not yet)
let ms = 0, cur = null, n = 0, warm = 0, t0 = 0, p0 = 0, enc = null, chunks = [], desc = null, words = null, done = null;
let shots = [], LEN = 0, si = -1, ai = 0, resync = false, catchMs = 0, label = '', labelAt = 0, keyAt = -1;
const pos = new THREE.Vector3(), aim = new THREE.Vector3(), dir = new THREE.Vector3(), right = new THREE.Vector3(), up = new THREE.Vector3(), off = new THREE.Vector3(), v = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0);
const ease = (x) => x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x);

// a stroke while you play (input.js, next to scrub): t — performance.now(), a → b — the stroke, k — its strength (time since the last frame)
function tape(t, tool, a, b, k) {
  if (reel.on || !CLIP) return;
  log.push({ t: t / 1000, tool, a: a.clone(), b: b.clone(), k, p: camera.position.clone(), g: viewTgt.clone(), fov: camera.fov, asp: camera.aspect, open: door.open });      // open — the compass's glass: strokes under it were made with it open
}

// which pieces to show. Every stroke is scored by how much of its path is new for its tool (a second pass of the cloth still counts, of the brush hardly):
// that is where dirt really comes off. A candidate piece starts at a stroke and runs to a pause or to opt.piece. The first piece is always the first stroke
// (the dirtiest watch), the rest are the best scored that don't overlap, a tool not shown yet counting more, until opt.total seconds; then in time order.
// Foam goes in pairs: a piece where it's laid brings the piece where that very foam is wiped off, and the other way round — one without the other makes no sense
const cell = (p, x, y, z) => Math.floor(p.x / FOAM + x) + ',' + Math.floor(p.y / FOAM + y) + ',' + Math.floor(p.z / FOAM + z);
function plan() {
  const N = log.length; if (!N) return [];
  const seen = new Map(), score = new Float32Array(N), lain = new Map(), from = new Map();      // lain — foam on the watch: cell → the strokes that laid it; from — a stroke of the cloth → the strokes whose foam it wiped
  for (let i = 0; i < N; i++) {
    const e = log[i], f = FRESH[e.tool] ?? .4, m = Math.max(1, Math.ceil(e.a.distanceTo(e.b)));
    if (e.tool === 'spray') { const k = cell(e.b, 0, 0, 0); if (lain.has(k)) lain.get(k).push(i); else lain.set(k, [i]); }
    else if ((e.tool === 'cloth' || e.tool === 'brush') && lain.size) { for (let x = -1; x <= 1; x++) for (let y = -1; y <= 1; y++) for (let z = -1; z <= 1; z++) { const k = cell(e.b, x, y, z), s = lain.get(k); if (s) { if (e.tool === 'cloth') from.set(i, [...from.get(i) ?? [], ...s]); lain.delete(k); } } if (from.has(i)) score[i] += WIPE * e.k; }
    for (let j = 0; j < m; j++) { v.lerpVectors(e.a, e.b, (j + .5) / m); const key = e.tool + Math.floor(v.x / CELL) + ',' + Math.floor(v.y / CELL) + ',' + Math.floor(v.z / CELL), c = seen.get(key) || 0; score[i] += f ** c * e.k / m; seen.set(key, c + 1); }
  }
  const cands = []; let last = -1e9;
  for (let i = 0; i < N; i++) {
    if (log[i].t - last < .25) continue; last = log[i].t;
    let j = i, s = 0; const count = {};
    while (j + 1 < N && log[j + 1].t - log[j].t <= GAP && log[j + 1].t - log[i].t <= opt.piece - LEAD - TAIL) j++;
    for (let k = i; k <= j; k++) { s += score[k]; count[log[k].tool] = (count[log[k].tool] || 0) + 1; }
    const s0 = log[i].t - LEAD, s1 = log[j].t + TAIL;
    if (s1 - s0 >= MIN || !i) cands.push({ i0: i, s0, s1, score: s, tool: Object.keys(count).sort((x, y) => count[y] - count[x])[0] });
  }
  const pick = [], shown = {}; let sum = 0;
  const free = (c) => !pick.some((p) => c.s0 < p.s1 + .5 && c.s1 > p.s0 - .5), add = (c) => { pick.push(c); shown[c.tool] = (shown[c.tool] || 0) + 1; sum += c.s1 - c.s0; };
  // the other half of a foam piece: for the cloth — the spraying most of the foam it wiped came from, for the spray — the wiping that took most of its foam; none if a piece already picked is that half
  const foamy = log.some((e) => e.tool === 'spray'), lastOf = (c) => { let j = c.i0; while (j + 1 < N && log[j + 1].t <= c.s1) j++; return j; };
  const common = (c, d) => { let n = 0; for (const [w, s] of [[c, d], [d, c]]) for (let j = w.i0, e = lastOf(w), l = lastOf(s); j <= e; j++) if (from.get(j)?.some((x) => x >= s.i0 && x <= l)) n++; return n; };
  const pair = (c) => { if (!foamy || pick.some((p) => common(c, p))) return null; let best = null, bn = 0; for (const d of cands) { if (c.s0 < d.s1 + .5 && c.s1 > d.s0 - .5 || !free(d)) continue; const n = common(c, d); if (n > bn) { best = d; bn = n; } } return best; };
  const take = (c) => { const d = pair(c); add(c); if (d) add(d); };
  take(cands[0]);
  while (sum < opt.total) {
    let best = null, bk = 0;
    for (const c of cands) { if (!free(c)) continue; const k = c.score * (shown[c.tool] ? 1 : 1.6); if (k > bk) { best = c; bk = k; } }
    if (!best) break; take(best);
  }
  pick.sort((x, y) => x.s0 - y.s0);
  for (let k = 0; k < pick.length; k++) pick[k].group = k && same(log[pick[k - 1].i0], log[pick[k].i0]) ? pick[k - 1].group : { pieces: [] };
  for (const p of pick) p.group.pieces.push(p);
  return pick;
}
// the camera you had at two strokes is the same: then pieces cut between them share one frame, and the cut doesn't move the picture
function same(a, b) {
  const d = a.p.distanceTo(a.g);
  return a.p.distanceTo(b.p) < d * 1e-3 && a.g.distanceTo(b.g) < d * 1e-3 && Math.abs(a.fov - b.fov) < .01 && Math.abs(a.asp - b.asp) < 1e-3;
}

let codec;                                                                     // the first H.264 profile the browser can encode at 1080×1920; null — none
const support = async () => {
  if (codec !== undefined) return codec; codec = null;
  if (globalThis.VideoEncoder && globalThis.VideoFrame) for (const c of CODECS) {
    try { if ((await VideoEncoder.isConfigSupported({ codec: c, width: W, height: H, bitrate: BITRATE, framerate: FPS, avc: { format: 'avc' } })).supported) { codec = c; break; } } catch {}
  }
  return codec;
};
const aac = async () => { try { return !!globalThis.AudioEncoder && !!globalThis.OfflineAudioContext && (await AudioEncoder.isConfigSupported({ codec: 'mp4a.40.2', sampleRate: RATE, numberOfChannels: 1, bitrate: 96000 })).supported; } catch { return false; } };

// start: text — { hook, before, after, bottom, note, name, end }: the captions; with { story: [lines] } only those lines, nothing else on the picture, and the reel
// opens mid-stroke, without the still of the dirty watch. Resolves when the reel is over: { blob } — the MP4, or { blob: null } — no encoder or it failed
async function start(text) {
  words = text; const c = await support();
  const picks = plan(); shots = [];
  if (words.story && picks.length) { const p = picks[0]; p.s0 += Math.min(LEAD + opt.into, (p.s1 - p.s0) / 3); }
  if (picks.length) shots.push(...words.story ? [] : [{ kind: 'hold', len: opt.hold, piece: picks[0] }], ...picks.map((p) => ({ kind: 'piece', len: (p.s1 - p.s0) / opt.speed, piece: p })));
  shots.push({ kind: 'end', len: opt.end }); LEN = 0; for (const s of shots) { s.at0 = LEN; LEN += s.len; }
  if (words.story) tell();
  chunks = []; desc = null; enc = null; n = ms = catchMs = 0; si = keyAt = -1; ai = 0; label = ''; t0 = performance.now(); cur = null;
  if (c) {
    enc = new VideoEncoder({ output: (chunk, meta) => { const d = meta?.decoderConfig?.description; if (d && !desc) desc = new Uint8Array(ArrayBuffer.isView(d) ? d.buffer.slice(d.byteOffset, d.byteOffset + d.byteLength) : d.slice(0));
      const data = new Uint8Array(chunk.byteLength); chunk.copyTo(data); chunks.push({ t: chunk.timestamp, key: chunk.type === 'key', data }); },
      error: (e) => { console.warn('reel: video encoder —', e); enc = null; } });
    try { enc.configure({ codec: c, width: W, height: H, bitrate: BITRATE, framerate: FPS, avc: { format: 'avc' } }); } catch (e) { console.warn('reel:', e); enc = null; }
  }
  left = door.open; if (log.length) { soil(1); door.to(false, true); }       // the watch as dirty as at the start, the compass's glass shut: the tape cleans it again
  size.lock = [W, H]; fit(); reel.on = true;
  reel.stats = { pieces: shots.filter((s) => s.kind === 'piece').map((s) => [+s.piece.s0.toFixed(1), +s.len.toFixed(1), s.piece.tool]), len: +LEN.toFixed(1) };
  return new Promise((ok) => { done = ok; });
}

// one stroke from the tape: live — on screen (dust puffs), or off screen between pieces
function apply(e, live) {
  const T = TOOLS[e.tool]?.m || TOOLS[e.tool]?.foam || TOOLS[e.tool]?.gel ? TOOLS[e.tool] : TOOLS.brush; door.to(!!e.open, !live); scrub(e.a, e.b, T, e.k, e.t, e.p);
  if (live && e.tool === 'spray' && Math.random() < .6) puff(e.b, 1, T.r * .6, MIST);
  if (live && e.tool === 'brush' && e.a.distanceTo(e.b) > .4 && Math.random() < .35) puff(e.b, 1, T.r * .5);
}
// the tape up to time s, off screen, about 10 ms of the main thread a frame. true — done
function catchUp(s) {
  const c = performance.now();
  while (ai < log.length && log[ai].t < s) { apply(log[ai++], false); if (performance.now() - c > 10) break; }
  catchMs += performance.now() - c; return !(ai < log.length && log[ai].t < s);
}

// the frame to render now, or null: not due yet, or the tape is being applied between pieces. After a cut a few frames aren't recorded, so focus and
// antialiasing settle (eight at the very start: shadows too)
function next() {
  if (!reel.on) return null;
  const at = n / FPS; let k = Math.max(0, si); while (k + 1 < shots.length && shots[k + 1].at0 <= at + 1e-6) k++;
  const sh = shots[k];
  if (k !== si) {
    if (!catchUp(sh.kind === 'end' ? Infinity : sh.piece.s0)) return null;
    if (sh.kind === 'end') door.to(left);                 // the ending: the compass's glass as you left it
    const cut = si < 0 || shots[si].kind !== 'hold'; si = k;
    if (cut) { warm = si ? 3 : 8; taaCut(); }
  }
  const st = sh.kind === 'piece' ? sh.piece.s0 + (at - sh.at0) * opt.speed : sh.piece ? sh.piece.s0 : log.length ? log.at(-1).t + at - sh.at0 : 0;      // the tape's time: the foam's age goes by it; the ending goes on from the last stroke
  if (warm > 0) { const first = warm === (si ? 3 : 8); warm--; resync = true; return (cur = { t: t0 + at * 1000, at, run: -1, rec: false, cut: first, shot: sh, st }); }
  if (resync) { p0 = performance.now() - at * 1000; resync = false; }
  if (performance.now() - p0 < at * 1000) return null;
  if (sh.kind === 'piece') while (ai < log.length && log[ai].t <= st) apply(log[ai++], true);
  const run = sh.kind === 'end' ? at - sh.at0 : -1; reel.run = run;
  return (cur = { t: t0 + at * 1000, at, run, rec: true, cut: false, shot: sh, st, t1: performance.now() });
}

// the stroke the camera follows: the last one played in this piece, before it starts — its first
const now = (p) => ai - 1 >= p.i0 ? log[ai - 1] : log[p.i0];
// the camera: in a piece — the one you were looking through, its framing turned 9:16 (the same area of the scene where it looked, so a wide window
// doesn't make the watch smaller), shifted to where the strokes are once for pieces in a row seen through the same camera, then still: it moves only
// if you moved it. In the ending — a slow circle around the watch
function place(camera, tgt) {
  const sh = cur.shot; cur.touch = null; cur.focus = null;
  if (sh.kind === 'end') {
    const k = ease((cur.at - sh.at0) / sh.len);
    camera.position.setFromSphericalCoords(BACK * (1 - .12 * k), .8 - .1 * k, -.32 + .64 * k).add(AIM); camera.up.set(0, 1, 0); camera.lookAt(AIM);
    camera.fov = FOV; camera.updateProjectionMatrix(); tgt.copy(AIM); return;
  }
  const p = sh.piece, e = now(p), d = dir.subVectors(e.g, e.p).length(); dir.divideScalar(d);
  const hv = d * Math.tan(e.fov * Math.PI / 360), hh = hv * e.asp, w = Math.sqrt(hh * hv * W / H), h = w * H / W;
  right.crossVectors(dir, UP).normalize(); up.crossVectors(right, dir);
  const shift = p.group.shift ??= framing(p.group, w, h, hh, hv);
  pos.copy(e.p).add(shift); aim.copy(e.g).add(shift); camera.position.copy(pos); camera.up.set(0, 1, 0); camera.lookAt(aim); tgt.copy(aim);
  camera.fov = 2 * Math.atan(h / d) * 180 / Math.PI; camera.updateProjectionMatrix();
  if (ai - 1 >= p.i0) { const a = 1 - (cur.st - e.t - .05) / .15; if (a > 0) { cur.touch = { e, a: Math.min(1, a) }; cur.focus = e.b; } }
}

// where the 9:16 frame sits in the view you had, for a group of pieces in a row seen through the same camera (same() in plan()): over the middle of
// their strokes (10th to 90th percentile across and up), never past the edges of what you saw. Phones held upright saw about 9:16 already: the frame
// hardly moves
function framing(group, w, h, hh, hv) {
  const e = log[group.pieces[0].i0], xs = [], ys = [];
  for (const p of group.pieces) for (let k = p.i0; k < log.length && log[k].t <= p.s1; k++) { off.subVectors(log[k].b, e.g); xs.push(off.dot(right)); ys.push(off.dot(up)); }
  const mid = (a) => { a.sort((x, y) => x - y); return (a[Math.floor(a.length * .1)] + a[Math.ceil(a.length * .9) - 1]) / 2; }, cl = (x, m) => Math.max(-m, Math.min(m, x));
  return new THREE.Vector3().copy(right).multiplyScalar(cl(mid(xs), Math.max(0, hh - w))).addScaledVector(up, cl(mid(ys), Math.max(0, hv - h)));
}

// the touch mark: where the tool is and how far it reaches, like the circle under a finger in a screen recording
const P = new THREE.Vector3();
function mark(t) {
  P.copy(t.e.b).project(camera); const x = (P.x + 1) / 2 * W, y = (1 - P.y) / 2 * H, dist = camera.position.distanceTo(t.e.b);
  const r = Math.max(16, (TOOLS[t.e.tool]?.r ?? 3) * H / (2 * Math.tan(camera.fov * Math.PI / 360) * dist));
  g.globalAlpha = t.a; g.beginPath(); g.arc(x, y, r, 0, Math.PI * 2); g.fillStyle = 'rgba(255,255,255,.10)'; g.fill(); g.lineWidth = 3; g.strokeStyle = 'rgba(255,255,255,.75)'; g.stroke(); g.globalAlpha = 1;
}

// captions: on top — the opening line for the first seconds (opt.hookFor), the label: Before, then the tool in hand, then After; the address and a short note under it (free, in the browser) at the bottom, at the end — the game's name and the call to try it. Kept clear of
// the bottom third where the apps put their own buttons and captions
// the opening line in at most two lines, as big as fits; two lines split where they are most even (no word left alone on the second)
function hookLines(text, sizes = [88, 78, 68, 60, 52]) {
  const words = text.trim().split(/\s+/), max = W * .86, at = (size) => { g.font = `800 ${size}px system-ui,-apple-system,"Segoe UI",sans-serif`; return (t) => g.measureText(t).width; };
  for (const size of sizes) { const wd = at(size);
    if (wd(words.join(' ')) <= max) return [size, [words.join(' ')]];
    let best = null; for (let k = 1; k < words.length; k++) { const a = words.slice(0, k).join(' '), b = words.slice(k).join(' '), m = Math.max(wd(a), wd(b)); if (m <= max && (!best || m < best[0])) best = [m, a, b]; }
    if (best) return [size, [best[1], best[2]]]; }
  return [sizes.at(-1), [text]];
}
// the story: when each line comes on. A single line is there all the way; of several the last one — with the watch starting, the rest share the cleaning by their length, moved to a cut if one is near
let story = [];
function tell() {
  const T = words.story, S = shots.at(-1).at0, cuts = shots.map((s) => s.at0), need = T.slice(0, -1).map((l) => 14 + l.length), all = need.reduce((a, b) => a + b, 0); let t = 0;
  const size = Math.min(...T.map((l) => hookLines(l)[0]));
  story = T.map((text, k) => { const free = k && k === T.length - 1 ? S : t, cut = cuts.reduce((a, b) => Math.abs(b - free) < Math.abs(a - free) ? b : a, 0); t += (need[k] || 0) / all * S; return { lines: hookLines(text, [size])[1], size, at: Math.abs(cut - free) < .6 ? cut : free }; });
}
// big white lines over a soft shade, their middle at y; h — how much they are there
function big(lines, size, y, h) {
  const y0 = y - (lines.length - 1) * size * .55, y1 = y0 + lines.length * size * 1.1;
  g.shadowBlur = 0; const gr = g.createLinearGradient(0, 120, 0, y1 + 120);
  gr.addColorStop(0, 'rgba(8,6,5,0)'); gr.addColorStop(.45, `rgba(8,6,5,${.5 * h})`); gr.addColorStop(1, 'rgba(8,6,5,0)'); g.fillStyle = gr; g.fillRect(0, 120, W, y1);
  g.shadowBlur = 16; g.fillStyle = '#f2ece2'; g.globalAlpha = h; g.font = `800 ${size}px system-ui,-apple-system,"Segoe UI",sans-serif`;
  lines.forEach((l, k) => g.fillText(l, W / 2, y0 + k * size * 1.1)); g.globalAlpha = 1;
}
function caption(at) {
  g.textAlign = 'center'; g.textBaseline = 'middle'; g.shadowColor = 'rgba(0,0,0,.6)';
  if (words.story) { const l = story.findLast((s) => s.at <= at + 1e-6); if (l) big(l.lines, l.size, 350, 1); g.shadowBlur = 0; return; }
  const sh = cur.shot, lab = sh.kind === 'hold' ? words.before : sh.kind === 'end' ? words.after : (TOOLS[now(sh.piece).tool]?.name || '').toUpperCase();
  if (lab !== label) { label = lab; labelAt = at; }
  const sd = (y0, y1, a) => { const gr = g.createLinearGradient(0, y0, 0, y1); gr.addColorStop(0, 'rgba(8,6,5,0)'); gr.addColorStop(1, `rgba(8,6,5,${a})`); g.fillStyle = gr; g.fillRect(0, Math.min(y0, y1), W, Math.abs(y1 - y0)); };
  sd(420, 0, .55); sd(1180, 1920, .7);
  g.shadowBlur = 12;
  const pill = (txt, y) => { g.font = '700 54px system-ui,-apple-system,"Segoe UI",sans-serif'; g.letterSpacing = '10px';
    const w = g.measureText(txt).width + 80; g.shadowBlur = 0; g.fillStyle = 'rgba(16,13,11,.62)'; g.beginPath(); g.roundRect(W / 2 - w / 2, y - 48, w, 96, 48); g.fill();
    g.strokeStyle = 'rgba(242,236,226,.35)'; g.lineWidth = 2; g.stroke(); g.fillStyle = '#f2ece2'; g.fillText(txt, W / 2 + 5, y + 2); g.letterSpacing = '0px'; };
  const pop = 1 + .18 * Math.max(0, 1 - (at - labelAt) / .3);                  // the label changes with a little pop
  g.save(); g.translate(W / 2, 250); g.scale(pop, pop); g.translate(-W / 2, -250); pill(label, 250); g.restore();
  const h = words.hook ? 1 - ease((at - opt.hookFor + .35) / .35) : 0;      // the opening line: there from the first frame (the feed's thumbnail), out before the first cut or so
  if (h > 0) { const [size, lines] = hookLines(words.hook); big(lines, size, 430, h); }
  const e = ease((at - (LEN - 2.4)) / .6); g.shadowBlur = 12; g.fillStyle = '#f2ece2';
  if (e > 0) { g.shadowBlur = 0; const gr = g.createLinearGradient(0, 960, 0, 1520);   // the shade deepens with the name: the bracelet behind it is light
    gr.addColorStop(0, 'rgba(8,6,5,0)'); gr.addColorStop(.45, `rgba(8,6,5,${.5 * e})`); gr.addColorStop(1, 'rgba(8,6,5,0)'); g.fillStyle = gr; g.fillRect(0, 960, W, 560);
    g.shadowBlur = 16; g.fillStyle = '#f2ece2'; g.globalAlpha = e; g.font = '800 92px system-ui,-apple-system,"Segoe UI",sans-serif'; g.fillText(words.name, W / 2, 1160 - 20 * e);   // the game's name, the call under it
    g.globalAlpha = .9 * e; g.font = '600 50px system-ui,-apple-system,"Segoe UI",sans-serif'; g.fillText(words.end, W / 2, 1262 - 20 * e); g.globalAlpha = 1; }
  g.font = `700 ${56 + 10 * e}px system-ui,-apple-system,"Segoe UI",sans-serif`; g.fillText(words.bottom, W / 2, 1370);
  g.font = '500 40px system-ui,-apple-system,"Segoe UI",sans-serif'; g.globalAlpha = .8; g.fillText(words.note, W / 2, 1440); g.globalAlpha = 1; g.shadowBlur = 0;
}

// after the page's last pass: the frame onto the 2D canvas, the touch mark, captions, into the encoder (a key frame at every cut); the last one — finish
function grab(src) {
  if (!cur?.rec) return;
  g.drawImage(src, 0, 0, W, H); if (cur.touch) mark(cur.touch); caption(cur.at);
  if (enc) { const key = n % (FPS * 2) === 0 || si !== keyAt, f = new VideoFrame(cv, { timestamp: Math.round(cur.at * 1e6), duration: Math.round(1e6 / FPS) }); keyAt = si;
    try { enc.encode(f, { keyFrame: key }); } catch (e) { console.warn('reel:', e); enc = null; } f.close(); }
  ms += performance.now() - cur.t1; if (++n / FPS >= LEN) end();
}
async function end() {
  reel.on = false; size.lock = null; fit(); const e = enc; enc = null; let blob = null;
  // ms — the main thread per recorded frame: render, captions, into the encoder; catchUp — applying the tape between pieces, ms in all
  Object.assign(reel.stats, { frames: n, real: +((performance.now() - t0) / 1000).toFixed(1), ms: +(ms / n).toFixed(1), tape: log.length, catchUp: Math.round(catchMs), codec });
  try {
    if (e) { await e.flush(); e.close(); if (chunks.length && desc) blob = mp4({ width: W, height: H, avcC: desc, samples: chunks, end: LEN * 1e6 }, await sound().catch((x) => { console.warn('reel: sound —', x); return null; })); }
  } catch (x) { console.warn('reel:', x); blob = null; }
  reel.stats.mb = blob && +(blob.size / 1e6).toFixed(2); done({ blob });
}
// the soundtrack: silence while cleaning (the page is silent too), then the ticking, getting louder as the balance swings up; the console's jingle
async function sound() {
  if (TARNISH || !await aac()) return null;      // the compass doesn't tick: its clip stays silent
  const S = shots.at(-1).at0, oc = new OfflineAudioContext(1, Math.ceil(LEN * RATE), RATE), out = oc.createGain(); out.gain.value = .9; out.connect(oc.destination);
  if (CONSOLE) chime(oc, out, S + 1.45);                    // the console: no ticking — a little start-up jingle as its logo lands (screen.js)
  else for (let k = 0, at; (at = S + .3 + k / 6) < LEN - .02; k++) tick(oc, out, at, 1.1 * (.35 + .65 * ease((at - S) / 1.5)), k & 1);
  const pcm = (await oc.startRendering()).getChannelData(0), samples = []; let err = null;
  const ae = new AudioEncoder({ output: (c) => { const b = new Uint8Array(c.byteLength); c.copyTo(b); samples.push({ data: stripAdts(b) }); }, error: (x) => { err = x; } });
  ae.configure({ codec: 'mp4a.40.2', sampleRate: RATE, numberOfChannels: 1, bitrate: 96000 });
  for (let i = 0; i < pcm.length; i += RATE / 10) { const data = pcm.slice(i, i + RATE / 10), ad = new AudioData({ format: 'f32-planar', sampleRate: RATE, numberOfFrames: data.length, numberOfChannels: 1, timestamp: Math.round(i / RATE * 1e6), data }); ae.encode(ad); ad.close(); }
  await ae.flush(); ae.close(); if (err) throw err;
  return { sampleRate: RATE, channels: 1, asc: aacConfig(RATE, 1), samples, frame: 1024, bitrate: 96000 };
}

export { reel, tape, start, next, place, grab, support };
