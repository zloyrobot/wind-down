// node tools/shot.mjs [chrono|compass|console] — the pictures the page shows while the watch loads: web/assets/shot_wide.webp and shot_tall.webp (index.html); the chronograph's — web/assets/chrono/, the compass's — web/assets/compass/, the console's — web/assets/console/. The server on 8044 (or $PORT) must be running.
// Each is the page's own first frame of the watch, as dark as the real picture starts (wake in lens.js), so the swap to 3D doesn't show; the workshop is held back, as it is then.
// Two shapes because the camera keeps the watch's width on screen (placeCamera in views.js): windows from 4:5 to 16:9 crop shot_wide (4:5) top and bottom,
// portrait ones (narrower than 4:5) crop shot_tall (0.62) — see #shot in index.html. Rerun after anything that changes how the watch looks at the start.
import { spawn } from 'node:child_process'; import { mkdtempSync, rmSync, writeFileSync } from 'node:fs'; import { tmpdir } from 'node:os';
const W8 = ['chrono', 'compass', 'console'].includes(process.argv[2]) ? process.argv[2] : '', SHOTS = { wide: [1200, 1500], tall: [744, 1200] }, Q = .8;      // pixels (the picture is dark and soft — scaled up on big screens it doesn't show) and WebP quality
const dir = mkdtempSync(tmpdir() + '/shot-'), sleep = (n) => new Promise((r) => setTimeout(r, n));
const p = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless=new', '--mute-audio', '--remote-debugging-port=0', '--user-data-dir=' + dir, '--no-first-run', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
const url = await new Promise((r) => { let b = ''; p.stderr.on('data', (d) => { const m = /listening on (ws:\S+)/.exec(b += d); if (m) r(m[1]); }); });
const ws = new WebSocket(url), wait = new Map(); await new Promise((r) => ws.onopen = r); let id = 0, sid;
const send = (method, params = {}) => new Promise((r) => { wait.set(++id, r); ws.send(JSON.stringify({ id, method, params, sessionId: sid })); });
ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id) { wait.get(m.id)(m.result ?? m); wait.delete(m.id); }
  else if (m.method === 'Fetch.requestPaused') send('Fetch.failRequest', { requestId: m.params.requestId, errorReason: 'BlockedByClient' });       // the workshop never arrives
  else if (m.method === 'Runtime.exceptionThrown' && !/Failed to fetch/.test(m.params.exceptionDetails.exception?.description)) console.log('ERROR', m.params.exceptionDetails.exception?.description ?? m.params.exceptionDetails.text); };
const ev = async (f, ...a) => { const r = await send('Runtime.evaluate', { expression: `(${f})(${a.map((x) => JSON.stringify(x))})`, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description); return r.result?.value; };      // no result: the page is between documents
const { targetId } = await send('Target.createTarget', { url: 'about:blank' }); sid = (await send('Target.attachToTarget', { targetId, flatten: true })).sessionId;
await send('Runtime.enable'); await send('Page.enable');
await send('Fetch.enable', { patterns: ['shop.glb', 'near_light.webp', 'far.webp'].map((f) => ({ urlPattern: '*/' + f })) });
await send('Page.addScriptToEvaluateOnNewDocument', { source: '{ const f=performance.now.bind(performance); window.__t=null; performance.now=()=>window.__t??f(); }' });      // the page's clock is ours
for (const [name, [w, h]] of Object.entries(SHOTS)) {
  await send('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile: false });
  await send('Page.navigate', { url: 'about:blank' }); await send('Page.navigate', { url: 'http://127.0.0.1:' + (process.env.PORT ?? 8044) + '/web/index.html' + (W8 ? '?watch=' + W8 : '') }); await sleep(300); while (!await ev(() => !!window.dbg)) await sleep(100);
  const png = await ev(() => {
    const { renderer: r } = dbg, w0 = dbg.wake.value; r.setAnimationLoop(null); __t = performance.now();
    for (let i = 0; i < 90; i++) { __t += 33; dbg.wake.value = w0; dbg.frame(); }      // 3 s: focus and the fade-in of the dust settle; the light stays where the real picture starts
    dbg.wake.value = w0; dbg.frame(); return r.domElement.toDataURL('image/png');        // the last frame with no time passing: wake doesn't move
  });
  const webp = await ev(async (png, q) => {                                                // PNG → WebP in the page: it has the encoder
    const i = new Image(); i.src = png; await i.decode(); const c = new OffscreenCanvas(i.width, i.height), x = c.getContext('2d'); x.drawImage(i, 0, 0);
    const d = x.getImageData(0, 0, 1, 1).data, b = await c.convertToBlob({ type: 'image/webp', quality: q }), u8 = new Uint8Array(await b.arrayBuffer());
    let s = ''; for (let k = 0; k < u8.length; k += 32768) s += String.fromCharCode(...u8.subarray(k, k + 32768)); return { b64: btoa(s), corner: '#' + [...d.slice(0, 3)].map((v) => v.toString(16).padStart(2, '0')).join('') };
  }, png, Q);
  const f = `web/assets/${W8 ? W8 + '/' : ''}shot_${name}.webp`; writeFileSync(f, Buffer.from(webp.b64, 'base64')); console.log(`${f}: ${w}×${h}, ${(webp.b64.length * .75 / 1024).toFixed(0)} KB, corner ${webp.corner}`);
}
await send('Browser.close').catch(() => {}); p.kill(); await sleep(500); rmSync(dir, { recursive: true, force: true }); process.exit(0);
