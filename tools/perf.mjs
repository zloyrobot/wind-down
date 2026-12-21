// What a frame costs: node tools/perf.mjs [page=web/index.html] [window width×height=1728x1117] — the server on 8044 must be running.
// Headless Chrome with no frame-rate cap, canvas twice as dense as the window (3456×2234). Frames are sent back to back and we wait for the GPU — hence ms, not the screen rate.
// If Blender or another Chrome is computing alongside, the numbers lie: run on an idle machine.
import { spawn } from 'node:child_process'; import { mkdtempSync, rmSync } from 'node:fs'; import { tmpdir } from 'node:os';
const page = process.argv[2] || 'web/index.html', [w, h] = (process.argv[3] || '1728x1117').split(/[x×]/).map(Number), dir = mkdtempSync(tmpdir() + '/perf-'), sleep = (n) => new Promise((r) => setTimeout(r, n));
const p = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless=new', '--mute-audio', '--remote-debugging-port=0', '--user-data-dir=' + dir, '--no-first-run', '--disable-frame-rate-limit', '--disable-gpu-vsync', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
const url = await new Promise((r) => { let b = ''; p.stderr.on('data', (d) => { const m = /listening on (ws:\S+)/.exec(b += d); if (m) r(m[1]); }); });
const ws = new WebSocket(url), wait = new Map(); await new Promise((r) => ws.onopen = r); let id = 0, sid;
const send = (method, params = {}) => new Promise((r) => { wait.set(++id, r); ws.send(JSON.stringify({ id, method, params, sessionId: sid })); });
ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id) { wait.get(m.id)(m.result ?? m); wait.delete(m.id); } else if (m.method === 'Runtime.exceptionThrown') console.log('ERROR',m.params.exceptionDetails.exception?.description); };
const { targetId } = await send('Target.createTarget', { url: 'about:blank' }); sid = (await send('Target.attachToTarget', { targetId, flatten: true })).sessionId;
await send('Runtime.enable'); await send('Page.enable'); await send('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 2, mobile: false });
await send('Page.addScriptToEvaluateOnNewDocument', { source: '{ const f=performance.now.bind(performance); window.__real=f; window.__t=null; performance.now=()=>window.__t??f(); }' });      // the page's clock is in our hands: the camera arrives instantly
const ev = async (f, ...a) => { const r = await send('Runtime.evaluate', { expression: `(${f})(${a.map((x) => JSON.stringify(x))})`, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description); return r.result.value; };
await send('Page.navigate', { url: 'http://127.0.0.1:8044/' + page }); while (!await ev(() => window.dbg?.rise.value >= 1)) await sleep(100);      // the workshop loads after the watch and fades in
const T = {};
for (const v of ['watch', 'bench', 'lamp', 'cup', 'close']) T[v] = await ev((v) => {
  const { renderer: r, THREE: X, B } = dbg, g = r.getContext(), b = new Uint8Array(4), b2 = new Uint16Array(4); r.setAnimationLoop(null); __t ??= 5000;
  dbg.go({ cup: 'bench', close: 'watch' }[v] || v); for (let i = 0; i < 60; i++) { __t += 50; dbg.frame(); } if (v === 'cup') dbg.vcam.position.copy(B(660, -260, 270)); if (v === 'close') dbg.vcam.position.copy(B(26, -50, 50)); for (let i = 0; i < 80; i++) { __t += 50; dbg.frame(); }
  const done = (t) => { if (t) r.readRenderTargetPixels(t, 0, 0, 1, 1, b2); else { r.setRenderTarget(null); g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, b); } };
  const ms = (f, t) => { const o = []; for (let i = 0; i < 4; i++) f(); done(t); for (let k = 0; k < 9; k++) { const a = __real(); for (let i = 0; i < 30; i++) f(); done(t); o.push((__real() - a) / 30); } return +o.sort((x, y) => x - y)[4].toFixed(2); };
  const o = {}, full = (m, t) => ms(() => dbg.full(m, t), t), js = []; o['frame'] = ms(() => { __t += 3.3; dbg.frame(); }); o.fps = Math.round(1000 / o['frame']);
  const a = new X.Vector3(5, 5, 5), c = new X.Vector3(6, 5, 5); if (v === 'watch' || v === 'close') o['with brush'] = ms(() => { __t += 3.3; dbg.scrub(a, c); dbg.frame(); });
  const s = dbg.sun.shadow; s.autoUpdate = s.needsUpdate = false; o['scene'] = ms(() => { r.setRenderTarget(dbg.rt); r.render(dbg.scene, dbg.camera); }, dbg.rt); s.needsUpdate = false;
  if (dbg.tiles) o['tiles'] = ms(() => { const t = dbg.tiles; dbg.full(t.tileA, t.A); dbg.full(t.tileB, t.B); dbg.full(t.tileC, t.C); }, dbg.tiles.C); o.blur = full(dbg.half, dbg.rh); o.dof = full(dbg.dof, dbg.rb); o.last = full(dbg.last, null);
  for (let i = 0; i < 60; i++) { const x = __real(); dbg.frame(); js.push(__real() - x); if (i % 8 === 7) done(); } o['main thread'] = +js.sort((x, y) => x - y)[30].toFixed(1); return o; }, v);
console.table(T); await send('Browser.close').catch(() => {}); p.kill(); await sleep(500); rmSync(dir, { recursive: true, force: true }); process.exit(0);
