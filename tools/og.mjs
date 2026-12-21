// node tools/og.mjs [back=1.3] [out] — the link preview picture: web/assets/og.jpg, 1200×630 (og:image in index.html; LinkedIn, messengers, search).
// The page's own picture of the watch from where it starts, twice: as dirty as it starts and washed clean; the left half dirty, the right clean, a soft
// line between, BEFORE and AFTER as in the clip. The server on 8044 must be running. Rerun after anything that changes how the watch looks.
import { spawn } from 'node:child_process'; import { mkdtempSync, rmSync, writeFileSync } from 'node:fs'; import { tmpdir } from 'node:os';
const W = 1200, H = 630, Q = .86, OUT = process.argv[3] ?? 'web/assets/og.jpg', BACK = +(process.argv[2] ?? 1.3);      // BACK: the camera that much farther than at the start — a wide picture shows less of the watch
const dir = mkdtempSync(tmpdir() + '/og-'), sleep = (n) => new Promise((r) => setTimeout(r, n));
const p = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless=new', '--mute-audio', '--remote-debugging-port=0', '--user-data-dir=' + dir, '--no-first-run', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
const url = await new Promise((r) => { let b = ''; p.stderr.on('data', (d) => { const m = /listening on (ws:\S+)/.exec(b += d); if (m) r(m[1]); }); });
const ws = new WebSocket(url), wait = new Map(); await new Promise((r) => ws.onopen = r); let id = 0, sid;
const send = (method, params = {}) => new Promise((r) => { wait.set(++id, r); ws.send(JSON.stringify({ id, method, params, sessionId: sid })); });
ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id) { wait.get(m.id)(m.result ?? m); wait.delete(m.id); }
  else if (m.method === 'Runtime.exceptionThrown') console.log('ERROR', m.params.exceptionDetails.exception?.description ?? m.params.exceptionDetails.text); };
const ev = async (f, ...a) => { const r = await send('Runtime.evaluate', { expression: `(${f})(${a.map((x) => JSON.stringify(x))})`, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description); return r.result?.value; };
const { targetId } = await send('Target.createTarget', { url: 'about:blank' }); sid = (await send('Target.attachToTarget', { targetId, flatten: true })).sessionId;
await send('Runtime.enable'); await send('Page.enable'); await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
await send('Page.addScriptToEvaluateOnNewDocument', { source: '{ const f=performance.now.bind(performance); window.__real=f; window.__t=null; performance.now=()=>window.__t??f(); }' });      // the page's clock is ours
await send('Page.navigate', { url: 'http://127.0.0.1:8044/web/index.html' }); while (!await ev(() => window.dbg?.rise.value >= 1)) await sleep(200);
const b64 = await ev(async (W, H, Q, BACK) => {
  const { renderer: R } = dbg; R.setAnimationLoop(null); __t = __real(); dbg.vcam.position.multiplyScalar(BACK);
  const step = async (n) => { for (let i = 0; i < n; i++) { __t += 1000 / 60; dbg.frame(); if (i % 5 === 4) await new Promise((r) => setTimeout(r, 0)); } };
  const grab = async () => { __t += 1000 / 60; dbg.frame(); const i = new Image(); i.src = R.domElement.toDataURL('image/png'); await i.decode(); return i; };      // right after the frame: the canvas keeps no buffer
  for (const id of ['top', 'bar', 'zoom', 'ring', 'shot']) document.getElementById(id)?.style.setProperty('display', 'none');
  await step(240);                                                       // 4 s: the light, the focus and the dust settle
  const dirty = await grab(); dbg.wash(); await step(90); const clean = await grab();      // the same camera; the antialiasing history settles again
  const c = new OffscreenCanvas(W, H), g = c.getContext('2d'); g.drawImage(dirty, 0, 0, W, H);
  const x0 = W * .5, tilt = H * .12;                                     // the line between: a little slanted, soft
  g.save(); g.beginPath(); g.moveTo(x0 + tilt, 0); g.lineTo(W, 0); g.lineTo(W, H); g.lineTo(x0 - tilt, H); g.closePath(); g.clip(); g.drawImage(clean, 0, 0, W, H); g.restore();
  g.strokeStyle = 'rgba(242,236,226,.85)'; g.lineWidth = 3; g.shadowColor = 'rgba(0,0,0,.5)'; g.shadowBlur = 10; g.beginPath(); g.moveTo(x0 + tilt, 0); g.lineTo(x0 - tilt, H); g.stroke(); g.shadowBlur = 0;
  const pill = (txt, x, y) => { g.font = '700 26px system-ui,-apple-system,"Segoe UI",sans-serif'; g.letterSpacing = '5px'; const w = g.measureText(txt).width + 40;
    g.fillStyle = 'rgba(16,13,11,.62)'; g.beginPath(); g.roundRect(x - w / 2, y - 24, w, 48, 24); g.fill(); g.strokeStyle = 'rgba(242,236,226,.35)'; g.lineWidth = 1.5; g.stroke();
    g.fillStyle = '#f2ece2'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(txt, x + 2.5, y + 1); g.letterSpacing = '0px'; };
  pill('BEFORE', W * .2, 56); pill('AFTER', W * .8, 56);
  const b = await c.convertToBlob({ type: 'image/jpeg', quality: Q }), u8 = new Uint8Array(await b.arrayBuffer());
  let s = ''; for (let k = 0; k < u8.length; k += 32768) s += String.fromCharCode(...u8.subarray(k, k + 32768)); return btoa(s);
}, W, H, Q, BACK);
writeFileSync(OUT, Buffer.from(b64, 'base64')); console.log(`${OUT}: ${W}×${H}, ${(b64.length * .75 / 1024).toFixed(0)} KB`);
await send('Browser.close').catch(() => {}); p.kill(); await sleep(500); rmSync(dir, { recursive: true, force: true }); process.exit(0);
