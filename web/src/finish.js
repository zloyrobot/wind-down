// Finish: the watch is clean (clean.at) — it starts, the console's screen lights up, and that's all that happens: nothing covers it and nothing waits for a click.
// The camera sways a little, a line says it's going again, and you hold the thing: hands() in hands.js, the tools a button away.
// At the bottom, from then on: get it dirty again (the dirt comes back over a second), the next thing to clean, and the author's links.
// No progress bar: the only signal is the watch starting. No sound and no time on the page (README: no timer, nobody on the call hears it).
// The clip of the cleaning (reel.js): with ?story=… or ?hook=… in the address (CLIP) it plays on its card first, as it's recorded, then the card
// offers the file; closed — the same finish as without it.
import { WATCH, THINGS, CONSOLE, TARNISH, CLIP, state } from './stage.js';
import { orbit, vcam, go } from './views.js';
import { soil, TOOLS } from './dirt.js';
import { clean, forget, watch } from './clean.js';
import { reel, start } from './reel.js';
import { pick, hold } from './input.js';

// who made it and where the game lives: on the card, in the clip, in the share text. GAME.url — for links people tap (utm: where they came from),
// GAME.short — for the picture, to be read and typed
const AUTHOR = { handle: '@zloyrobot', linkedin: 'https://www.linkedin.com/in/zloyrobot/', youtube: 'https://www.youtube.com/@zloyrobot?sub_confirmation=1' };
const GAME = { name: 'Wind Down', short: 'clean.zloyrobot.dev', url: 'https://clean.zloyrobot.dev/?utm_source=share&utm_medium=clip' };
const ALIVE_MS = CLIP ? 2600 : 900;      // how long it runs on its own before the buttons (or the clip) come: the first moment is the watch's
const SOIL_MS = 1100, SOIL_STEPS = 14;                 // dirty again: how long the dirt takes to come back; in steps — each one redraws the whole mask
const SWAY = [.36, 20000], CALM = matchMedia('(prefers-reduced-motion: reduce)').matches;      // the camera's sway: how far, radians, and there and back, ms — the face stays in view

const $ = (id) => document.getElementById(id), card = $('fin'), share = $('finShare'), save = $('finSave'), close = $('finClose'), say = (t) => { $('finStatus').textContent = t; };
for (const e of document.querySelectorAll('.handle')) e.textContent = AUTHOR.handle; for (const e of document.querySelectorAll('.linkedin')) e.href = AUTHOR.linkedin; for (const e of document.querySelectorAll('.youtube')) e.href = AUTHOR.youtube;
const all = Object.keys(THINGS), other = all[(all.indexOf(WATCH) + 1) % all.length]; $('next').href = '?watch=' + other; $('next').textContent = 'Next: ' + THINGS[other];
let phase = 'play', since = 0, step = 0, swayAt = 0, file = null, url = null;
const THING = CONSOLE ? 'game console' : TARNISH ? 'compass' : 'watch';      // what was cleaned, for the share text
const LINE = CONSOLE ? "It's on again." : TARNISH ? 'It points north again.' : "It's ticking again."; $('finTitle').textContent = LINE;      // only the watches tick
for (const ev of ['pointerdown', 'keydown', 'wheel']) addEventListener(ev, () => { orbit.autoRotate = false; }, { capture: true, passive: true });

function finish(t) {                                   // once a frame (main.js)
  if (phase === 'play' && clean.at !== null) {
    phase = 'alive'; since = t; if (vcam.position.length() > 400) go('watch');
  } else if (phase === 'alive' && t - since > ALIVE_MS && !state.on) { if (CLIP) { phase = 'reel'; orbit.autoRotate = false; open(); } else done(t); }      // not under the pointer: a stroke ends first
  else if (phase === 'soil') {
    const n = Math.min(SOIL_STEPS, Math.ceil((t - since) / SOIL_MS * SOIL_STEPS)); if (n > step) { step = n; soil(n / SOIL_STEPS); } if (n === SOIL_STEPS) { watch(); phase = 'play'; }
  }
  if (orbit.autoRotate) { const s = t - swayAt; orbit.autoRotateSpeed = SWAY[0] * Math.PI / SWAY[1] * Math.sin(s / SWAY[1] * Math.PI * 2) * 6e4 / (2 * Math.PI); }      // three.js: 1 — a turn a minute
}
// in your hands, with what comes next
function done(t) {
  phase = 'done'; if (!orbit.autoRotate) { swayAt = t; orbit.autoRotate = !CALM; } document.body.classList.add('done'); $('doneLine').textContent = LINE; hold();
}
$('redo').onclick = () => {
  if (phase !== 'done') return;
  phase = 'soil'; since = performance.now(); step = 0; forget(); reel.tape.length = 0; orbit.autoRotate = false; document.body.classList.remove('done'); $('doneLine').textContent = ''; pick(Object.keys(TOOLS)[0]);
};
async function open() {
  document.body.classList.add('fin'); card.hidden = false;
  $('finClip').replaceChildren(reel.canvas); say('Making your clip…');
  // the opening line — what the first two seconds are about, for a feed people scroll past; ?hook=… in the address — another (empty — none)
  // ?story=one line|another|… — a story told in captions over the cleaning, no labels, no address
  const ask = new URLSearchParams(location.search), hook = ask.get('hook') ?? (CONSOLE ? "It wouldn't switch on." : TARNISH ? 'It lost its north.' : 'It stopped ticking.'), story = ask.get('story')?.split('|').map((s) => s.trim()).filter(Boolean);
  const { blob } = await start({ story: story?.length ? story : null, hook, before: 'BEFORE', after: 'AFTER', bottom: GAME.short, note: 'Free · plays in your browser', name: GAME.name, end: 'Clean one yourself' });
  phase = 'card'; close.hidden = false;
  if (!blob) return say("This browser can't save the clip.");
  url = URL.createObjectURL(blob); file = new File([blob], 'wind-down.mp4', { type: 'video/mp4' });
  const v = Object.assign(document.createElement('video'), { src: url, muted: true, loop: true, playsInline: true, autoplay: true, controls: true });
  $('finClip').replaceChildren(v); v.play().catch(() => {});
  save.href = url; save.download = file.name; save.hidden = false; share.hidden = !navigator.canShare?.({ files: [file] }); say('');
  save.classList.toggle('main', share.hidden);
}
share.onclick = () => navigator.share({ files: [file], text: `I brought a dirty ${THING} back to life in ${GAME.name}. Your turn: ${GAME.url}` }).catch(() => {});
close.onclick = () => { card.hidden = true; document.body.classList.remove('fin'); done(performance.now()); for (const v of $('finClip').querySelectorAll('video')) v.pause(); };
addEventListener('keydown', (e) => { if (e.key === 'Escape' && phase === 'card' && !card.hidden) close.onclick(); });

export { finish, AUTHOR, GAME };
