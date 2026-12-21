// node tools/icons.mjs — the tab icons from web/favicon.svg: web/favicon.ico (16, 32, 48 px, PNG inside; the browser asks /favicon.ico on its own,
// search shows only a file icon, not SVG) and web/apple-touch-icon.png (180 px on the page's dark background: iPhone fills transparency black).
// Headless Chrome draws the SVG. Rerun after editing favicon.svg.
import { spawn } from 'node:child_process'; import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'; import { tmpdir } from 'node:os';
const svg = readFileSync('web/favicon.svg', 'utf8'), BG = '#14110f';
const dir = mkdtempSync(tmpdir() + '/icons-'), sleep = (n) => new Promise((r) => setTimeout(r, n));
const p = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless=new', '--remote-debugging-port=0', '--user-data-dir=' + dir, '--no-first-run', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
const url = await new Promise((r) => { let b = ''; p.stderr.on('data', (d) => { const m = /listening on (ws:\S+)/.exec(b += d); if (m) r(m[1]); }); });
const ws = new WebSocket(url), wait = new Map(); await new Promise((r) => ws.onopen = r); let id = 0, sid;
const send = (method, params = {}) => new Promise((r) => { wait.set(++id, r); ws.send(JSON.stringify({ id, method, params, sessionId: sid })); });
ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id) { wait.get(m.id)(m.result ?? m); wait.delete(m.id); } };
const { targetId } = await send('Target.createTarget', { url: 'about:blank' }); sid = (await send('Target.attachToTarget', { targetId, flatten: true })).sessionId;
const draw = async (size, bg) => {
  const r = await send('Runtime.evaluate', { awaitPromise: true, returnByValue: true, expression: `(async (svg, size, bg) => {
    const img = new Image(); img.src = 'data:image/svg+xml;base64,' + btoa(svg); await img.decode();
    const c = new OffscreenCanvas(size, size), g = c.getContext('2d');
    if (bg) { g.fillStyle = bg; g.fillRect(0, 0, size, size); }
    const pad = bg ? size * .1 : 0; g.drawImage(img, pad, pad, size - 2 * pad, size - 2 * pad);
    const u8 = new Uint8Array(await (await c.convertToBlob({ type: 'image/png' })).arrayBuffer()); let s = ''; for (const b of u8) s += String.fromCharCode(b); return btoa(s);
  })(${JSON.stringify(svg)}, ${size}, ${JSON.stringify(bg)})` });
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description); return Buffer.from(r.result.value, 'base64');
};
const pngs = []; for (const s of [16, 32, 48]) pngs.push([s, await draw(s, null)]);
const head = Buffer.alloc(6 + 16 * pngs.length); head.writeUInt16LE(1, 2); head.writeUInt16LE(pngs.length, 4);      // ICO: header, a 16-byte entry per image, then the PNGs
let off = head.length; pngs.forEach(([s, b], i) => { const e = 6 + 16 * i; head[e] = s; head[e + 1] = s; head.writeUInt16LE(1, e + 4); head.writeUInt16LE(32, e + 6); head.writeUInt32LE(b.length, e + 8); head.writeUInt32LE(off, e + 12); off += b.length; });
writeFileSync('web/favicon.ico', Buffer.concat([head, ...pngs.map(([, b]) => b)]));
writeFileSync('web/apple-touch-icon.png', await draw(180, BG));
console.log('web/favicon.ico (16, 32, 48), web/apple-touch-icon.png (180)');
await send('Browser.close').catch(() => {}); p.kill(); await sleep(500); rmSync(dir, { recursive: true, force: true }); process.exit(0);
