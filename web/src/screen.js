// Screen: the console's finish (?watch=console). A watch starts ticking when it's clean; the console has nothing to tick, so its screen boots instead: the backlight
// comes on, "zloyrobot" drops in and the power LED lights, then a title screen with a little robot walking along the bottom and PRESS START blinking — for as long as
// you look. Silent, like the page. Drawn into a small canvas, pixel by pixel (160 × 120, 4:3 — the window in console.py); while it's on, the LCD shows it as it is,
// unlit by the room (the window's reflections still lie over it), switched off it's the model's dark LCD again.
// Once the title is up the console can be played: a robot catching bolts that fall, three misses and it's over. The console's own controls on the model play it (hands.js),
// and the keys press them: the arrows — the d-pad, Space — a button, Enter — PLAY, Escape — MENU (back to the title). Not in the reel: it shows the title.
// act(k, down) — a control pressed or let go; pad — which are down now; look.bright — the contrast wheel: how bright the screen is, 1 — normal.
// boot(run, reel) once a frame (main.js): run — seconds since it got clean (in the reel — since its ending began), negative — not yet. No console — nothing to do.
import * as THREE from 'three';
import { CONSOLE, scene, state } from './stage.js';
import './models.js';

const W = 160, H = 120, STEP = 1 / 24;                     // pixels; the picture changes at most this often, s (a pixel screen doesn't need more)
const INK = '#ffa22e', MID = '#b4561a', BG = '#160a03';      // amber on black: our own, not a known console's green
const WIN = 40, MARGIN = .6;                               // the window's width and how far the LCD reaches under the bezel past it, mm (console.py)

const pad = { left: false, right: false, up: false, down: false, a: false, b: false, menu: false, play: false }, look = { bright: 1 };
const { boot, act } = !CONSOLE ? { boot() {}, act() {} } : (() => {
  const root = scene.getObjectByName('watch'), lcd = root.getObjectByName('lcd'), leds = [];
  root.traverse((o) => { if (o.isMesh && o.material.name === 'led' && !leds.includes(o.material)) leds.push(o.material); });
  const cv = Object.assign(document.createElement('canvas'), { width: W, height: H }), g = cv.getContext('2d');
  const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.magFilter = THREE.NearestFilter; tex.minFilter = THREE.LinearFilter; tex.generateMipmaps = false;
  // the LCD's UV map: across its top, the canvas covering exactly the window (the edges under the bezel repeat the border)
  const geo = lcd.geometry, p = geo.attributes.position; geo.computeBoundingBox(); const b = geo.boundingBox, mx = (b.max.x - b.min.x) * MARGIN / (WIN + 2 * MARGIN), mz = (b.max.z - b.min.z) * MARGIN / (WIN * .75 + 2 * MARGIN);
  const uv = new Float32Array(p.count * 2); for (let i = 0; i < p.count; i++) uv.set([(p.getX(i) - b.min.x - mx) / (b.max.x - b.min.x - 2 * mx), (b.max.z - mz - p.getZ(i)) / (b.max.z - b.min.z - 2 * mz)], i * 2);
  geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  const off = lcd.material, lit = new THREE.MeshBasicMaterial({ map: tex });

  // text as 1-bit pixels: drawn once with the browser's font, then thresholded, so it reads as a pixel font
  const bits = (text, font) => {
    const c = Object.assign(document.createElement('canvas'), { width: 200, height: 40 }), x = c.getContext('2d'); x.font = font; x.textBaseline = 'middle'; x.fillStyle = '#fff'; x.fillText(text, 2, 20);
    const d = x.getImageData(0, 0, 200, 40).data, on = []; let x0 = 1e9, x1 = -1, y0 = 1e9, y1 = -1;
    for (let y = 0; y < 40; y++) for (let i = 0; i < 200; i++) if (d[(y * 200 + i) * 4 + 3] > 110) { on.push([i, y]); x0 = Math.min(x0, i); x1 = Math.max(x1, i); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
    return { on: on.map(([i, y]) => [i - x0, y - y0]), w: x1 - x0 + 1, h: y1 - y0 + 1 };
  };
  const LOGO = bits('zloyrobot', '800 22px system-ui,sans-serif'), NAME = bits('WIND DOWN', '700 10px system-ui,sans-serif'), START = bits('PRESS START', '700 9px system-ui,sans-serif');
  const put = (t, x, y, c, n = Infinity) => { g.fillStyle = c; for (const [i, j] of t.on) if (i < n) g.fillRect(x + i, y + j, 1, 1); };
  // a little robot, 11 × 13, two steps
  const ROBOT = ['....#.#....', '...#####...', '..#.....#..', '..#.#.#.#..', '..#.....#..', '...#####...', '.#########.', '#.#######.#', '#.#######.#', '..#######..', '..##...##..'];
  const LEGS = [['..#.....#..', '.##.....##.'], ['...#...#...', '...##..##..']];
  const sprite = (x, y, k, flip) => { g.fillStyle = INK; [...ROBOT, ...LEGS[k]].forEach((row, j) => { for (let i = 0; i < 11; i++) if (row[flip ? 10 - i : i] === '#') g.fillRect(x + i, y + j, 1, 1); }); };
  const ease = (x) => x <= 0 ? 0 : x >= 1 ? 1 : 1 - (1 - x) ** 3;
  let shown = null;

  // ── the game: fixed steps of STEP, in pixels per second
  const NUT = ['.###.', '##.##', '#...#', '##.##', '.###.'], OVER = bits('GAME OVER', '700 11px system-ui,sans-serif'), num = new Map();
  const digits = (n) => { if (!num.has(n)) num.set(n, bits(String(n), '700 9px system-ui,sans-serif')); return num.get(n); };
  const G = { mode: 'title', x: 74, face: false, walk: 0, jy: 0, vy: 0, bolts: [], score: 0, lives: 3, spawn: 0, t: 0, flash: 0, best: 0 };
  let ready = false;                                                                                          // the title is up: the console takes input
  const start = () => Object.assign(G, { mode: 'play', x: 74, jy: 0, vy: 0, bolts: [], score: 0, lives: 3, spawn: .5, t: 0, flash: 0 });
  function act(k, down) {                                                                                     // k — a name in pad, or 'screen': a tap on the screen starts the game too
    if (k in pad) pad[k] = down; if (!down || !ready) return;
    if (k === 'menu') G.mode = 'title'; else if (k === 'down') return;
    else if (G.mode === 'title' || G.mode === 'over' && G.t > 1.2) start();
    else if (G.mode === 'play' && (k === 'up' || k === 'a' || k === 'b') && G.jy === 0) G.vy = 150;
  }
  function step(dt) {
    G.t += dt; G.flash = Math.max(0, G.flash - dt);
    if (G.mode === 'over') { if (G.t > 12) G.mode = 'title'; return; }
    const dir = pad.right - pad.left; G.x = Math.min(W - 19, Math.max(8, G.x + dir * 72 * dt)); if (dir) G.face = dir < 0; G.walk = dir ? G.walk + dt : 0;
    G.vy -= 520 * dt; G.jy = Math.max(0, G.jy + G.vy * dt); if (G.jy === 0) G.vy = Math.max(0, G.vy);
    if ((G.spawn -= dt) <= 0) { G.bolts.push({ x: 10 + Math.random() * (W - 25), y: 12, v: 24 + G.score * 1.5 }); G.spawn = Math.max(.6, 1.6 - G.score * .05); }
    const ry = 91 - G.jy;
    G.bolts = G.bolts.filter((b) => {
      b.y += b.v * dt;
      if (b.x + 4 > G.x + 1 && b.x < G.x + 10 && b.y + 5 > ry && b.y < ry + 7) { G.score++; G.best = Math.max(G.best, G.score); return false; }
      if (b.y > 99) { G.flash = .35; if (--G.lives <= 0) { G.mode = 'over'; G.t = 0; } return false; }
      return true;
    });
  }
  function play() {
    g.fillStyle = BG; g.fillRect(0, 0, W, H);
    g.fillStyle = G.flash > 0 ? INK : MID; g.fillRect(8, 104, W - 16, 1);
    sprite(Math.round(G.x), Math.round(91 - G.jy), G.walk ? Math.floor(G.walk * 8) & 1 : 0, G.face);
    g.fillStyle = INK; for (const b of G.bolts) NUT.forEach((row, j) => { for (let i = 0; i < 5; i++) if (row[i] === '#') g.fillRect(Math.round(b.x) + i, Math.round(b.y) + j, 1, 1); });
    const d = digits(G.score); put(d, W - 9 - d.w, 6, INK);
    for (let i = 0; i < 3; i++) { g.fillStyle = i < G.lives ? INK : MID; g.fillRect(9 + i * 6, 7, 4, 4); }
    if (G.mode === 'over') { put(OVER, Math.round((W - OVER.w) / 2), 40, INK); const b = digits(G.best); put(b, Math.round((W - b.w) / 2), 58, MID); if (G.t > 1.2 && G.t % 1.1 < .7) put(START, Math.round((W - START.w) / 2), 74, INK); }
  }
  // the keys: they press the controls on the model too
  const KEY = { ArrowLeft: 'left', ArrowRight: 'right', ArrowUp: 'up', ArrowDown: 'down', a: 'left', d: 'right', w: 'up', s: 'down', ' ': 'a', Enter: 'play', Escape: 'menu' };
  for (const [ev, down] of [['keydown', true], ['keyup', false]]) addEventListener(ev, (e) => {
    const k = KEY[e.key]; if (!k || down && (!state.hands || e.metaKey || e.ctrlKey || e.altKey || e.target.closest?.('input,textarea,[role=slider]' + (k === 'a' || k === 'play' ? ',button,a' : '')))) return; if (down) e.preventDefault(); if (!e.repeat) act(k, down);
  });
  addEventListener('blur', () => { for (const k in pad) pad[k] = false; });
  function draw(t) {
    g.fillStyle = BG; g.fillRect(0, 0, W, H);
    const lx = Math.round((W - LOGO.w) / 2), title = ease((t - 3.2) / .6);                                 // after the boot the logo moves up for the title screen
    const ly = Math.round(-LOGO.h + (52 - LOGO.h / 2 + LOGO.h) * ease((t - .35) / 1.1) - 26 * title);
    if (t > .35) put(LOGO, lx, ly, INK);
    if (t > 1.45 && t < 1.95) {                                                                              // a glint at the end of the logo as it lands
      const k = 1 - Math.abs((t - 1.7) / .25), sx = lx + LOGO.w + 3, sy = ly + 3; g.fillStyle = INK;
      for (let i = -Math.round(4 * k); i <= Math.round(4 * k); i++) { g.fillRect(sx + i, sy, 1, 1); g.fillRect(sx, sy + i, 1, 1); }
    }
    if (t > 1.9) put(NAME, Math.round((W - NAME.w) / 2), ly + LOGO.h + 6, MID, (t - 1.9) * 70);           // typed in under the logo
    if (title > 0) {
      g.fillStyle = MID; g.fillRect(8, 104, W - 16, 1);                                                      // the ground, and a robot pacing along it
      const s = (t - 3.8) * 22, span = W - 16 - 11, ph = ((s % (2 * span)) + 2 * span) % (2 * span), back = ph > span;
      if (t > 3.8) sprite(8 + Math.round(back ? 2 * span - ph : ph), 91, Math.floor(s / 4) & 1, back);
      if (t > 4.4 && (t - 4.4) % 1.1 < .7) put(START, Math.round((W - START.w) / 2), 74, INK);
    }
  }
  function boot(run, reel) {
    const on = run >= 0, k = on ? Math.min(1, run / .35) : 0; ready = on && !reel && run > 4.4; if (!ready && !reel) G.mode = 'title';
    lcd.material = on ? lit : off; lit.color.setScalar((.15 + .85 * k * (run < .35 ? .6 + .4 * Math.sin(run * 90) ** 2 : 1)) * (reel ? 1 : look.bright));      // the backlight flickers on
    for (const l of leds) { l.emissive.setRGB(1, .06, .02); l.emissiveIntensity = on ? 6 * Math.min(1, run / .1) : 0; }
    const f = on ? Math.floor(run / STEP) : -1; if (f === shown) return;
    const game = !reel && G.mode !== 'title'; if (game) for (let i = Math.max(shown ?? f, f - 6); i < f; i++) step(STEP); shown = f;
    if (on) { if (game) play(); else draw(f * STEP); tex.needsUpdate = true; }
  }
  return { boot, act };
})();

export { boot, act, pad, look };
