// Hands: once the thing is clean you hold it. No tool then: a drag turns it, on the thing too (input.js lets it through), and what moves on it moves under a press.
// On the console: the d-pad tilts, the buttons go down (the keys press them too: pad in screen.js), the contrast wheel turns and the screen gets brighter or darker,
// the battery door goes from the mat onto its bay and back. The parts are meshes of their own in the model (blender/console.py), and where a press counts is
// a little larger than the part: a fingertip is. Back to the tools (input.js, pick) — the door goes back to the mat: the bay is there to clean.
// On the watches (wrist(), below): the crown pulls out with a tap — the watch stops, as a real one does — and turned then, it sets the hands; pushed in, it only winds.
// The diver's bezel turns one way, click by click. The chronograph's pushers start and stop its seconds hand and send it back to zero.
// Baked light, dirt and shading stay with the parts as they lie in the model: in dirt.js a part's dirt is drawn by its place there, not by where it is now.
import * as THREE from 'three';
import { B, CONSOLE, TARNISH, renderer, scene, camera, state } from './stage.js';
import { hit, part } from './models.js';
import { proxies } from './dirt.js';
import { act, pad, look } from './screen.js';

// what the hands show (main.js asks once a frame): beat — seconds the movement has run, in steps of a beat; set — seconds the crown has put on the hour and minute hands;
// live — how alive the balance is (0 with the crown out). Only a watch has a crown: for the rest it's the time since it got clean
const T0 = { beat: 0, set: 0, live: 1 }, plain = (run) => { T0.beat = Math.floor(Math.max(0, run - .3) * 6) / 6; return T0; };

const { hands, over, works } = !CONSOLE ? TARNISH ? { hands() {}, over: () => null, works: { time: plain } } : wrist() : (() => {
  const root = scene.getObjectByName('watch'), V = (x, y, z) => new THREE.Vector3(x, y, z), UP = V(0, 1, 0), ease = (x) => x * x * (3 - 2 * x), near = (x, to, dt, k) => x + (to - x) * Math.min(1, dt * k);
  const P = Object.fromEntries(['crown_dpad', 'crown_a', 'crown_b', 'crown_menu', 'crown_play', 'crown_wheel', 'case_door'].map((n) => [n.split('_')[1], root.getObjectByName(n)]));
  const pose = (o, c, q, to) => { o.quaternion.copy(q); o.position.copy(c).applyQuaternion(q).negate().add(to); };      // turned by q about the point c, which ends up at `to`; a part's own zero is the console's, not its middle

  // ── the places (console.py), in the page's axes, mm
  const DPAD = B(-15, -15, 9), WHEEL = B(-29.4, 20, 2.7), WHEEL_R = 5.6, TURN = [-.9, 1.9], TILT = .075, DOWN = { a: 1.1, b: 1.1, menu: .6, play: .6 };
  // the door's two poses, as matrices from its own flat drawing (x along, y across, z out): as it lies on the mat and on the bay, its outside at the console's side
  const basis = (x, y, z, o) => new THREE.Matrix4().makeBasis(B(...x), B(...y), B(...z)).setPosition(B(...o)), a = -11 * Math.PI / 180, s = Math.sin(a), c = Math.cos(a), MID = V(-8, 1, -.1);
  const LIES = basis([-s, c, 0], [-c, -s, 0], [0, 0, 1], [45 + c - 8 * s, -2 + s + 8 * c, -4.9]), SHUT = basis([0, 1, 0], [0, 0, 1], [1, 0, 0], [32, 0, 0]);
  const from = MID.clone().applyMatrix4(LIES), to = MID.clone().applyMatrix4(SHUT), by = to.clone().add(V(8, 0, 0)), q0 = new THREE.Quaternion(), q1 = new THREE.Quaternion().setFromRotationMatrix(SHUT.clone().multiply(LIES.clone().invert()));
  // its shadow on the mat: baked in, it would stay when the door is gone (bake.py). A soft dark patch under it, gone as it's lifted
  const shade = new THREE.Mesh(new THREE.PlaneGeometry(41, 17), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, toneMapped: false, uniforms: { k: { value: 1 } }, vertexShader: 'varying vec2 u; void main(){ u=(uv-.5)*vec2(41.,17.); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: 'uniform float k; varying vec2 u; void main(){ vec2 d=max(abs(u)-vec2(17.,5.2),0.); gl_FragColor=vec4(0.,0.,0.,k*.8*(1.-smoothstep(0.,2.4,length(d)))); }' }));
  shade.matrixAutoUpdate = false; shade.matrix.copy(LIES).multiply(new THREE.Matrix4().makeTranslation(MID.x, MID.y, -.55)); shade.matrix.elements[12] += .5; shade.matrix.elements[14] += .3; scene.add(shade);      // a little away from the lamp

  // ── what is under the pointer: a control, or null — then the drag turns the console
  const ray = new THREE.Raycaster(), v2 = new THREE.Vector2(), flat = new THREE.Plane(UP, -11), v = V(0, 0, 0); ray.firstHitOnly = true;
  const aim = (e) => { const r = renderer.domElement.getBoundingClientRect(); v2.set((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2); ray.setFromCamera(v2, camera); };
  const arm = (p) => { const x = p.x - DPAD.x, z = p.z - DPAD.z; return Math.abs(x) > Math.abs(z) ? x < 0 ? 'left' : 'right' : z < 0 ? 'up' : 'down'; };
  const isDoor = (o) => { for (; o; o = o.parent) if (o === P.door) return true; return false; };
  function over(e) {
    aim(e); const h = ray.intersectObjects(hit, false)[0]; if (!h) return null; const p = h.point, x = p.x, y = -p.z;
    if (isDoor(h.object) || p.y < 6.6 && x > 9 && x < 32.5 && y > -26 && y < 10) return 'door';                          // the open bay — its door too
    if (x < -26.6 && Math.abs(y - 20) < 8) return 'wheel';                                                              // and the CONTRAST next to it: the wheel itself hardly shows from above
    if (p.y < 7) return null;
    if (Math.hypot(x + 15, y + 15) < 12.5 && Math.min(Math.abs(x + 15), Math.abs(y + 15)) < 5.5) return arm(p);
    if (Math.hypot(x - 22, y + 11) < 6) return 'a'; if (Math.hypot(x - 12, y + 19) < 6) return 'b';
    for (const [k, cx] of [['menu', -11.5], ['play', -1.5]]) { const dx = x - cx, dy = y + 35, u = dx * .906 + dy * .423, w = dy * .906 - dx * .423; if (Math.abs(u) < 5.5 && Math.abs(w) < 2.8) return k; }
    if (Math.abs(x) < 20 && y > 12.5 && y < 42.5) return 'screen';
    return null;
  }

  // ── presses: several at once — a thumb on the d-pad, another on a button
  const held = new Map(), ARM = ['left', 'right', 'up', 'down'], axis = new THREE.Vector2(); let shut = false, turn = 0, tap = null;
  const along = (o, d) => { const r = renderer.domElement.getBoundingClientRect(), a = v.copy(o).project(camera).x, b = v.y, q = v.copy(o).add(d).project(camera); return axis.set((q.x - a) * r.width / 2, (b - q.y) * r.height / 2); };      // how a step d at o looks on the screen, px
  addEventListener('pointerdown', (e) => {
    if (!state.hands || e.button || e.target !== renderer.domElement) return; const k = over(e); if (!k) return;
    if (k === 'screen') return void (tap = { id: e.pointerId, x: e.clientX, y: e.clientY });                               // a tap on the screen starts the game, a drag from it turns the console
    e.stopPropagation(); held.set(e.pointerId, { k, x: e.clientX, y: e.clientY });                                       // a press on a control doesn't turn the console
    if (k === 'door') shut = !shut; else if (k !== 'wheel') act(k, true);
  }, { capture: true });
  addEventListener('pointermove', (e) => {
    const h = held.get(e.pointerId); if (!h) return;
    if (h.k === 'wheel') { const px = along(V(-35, 2.7, -20), V(0, 0, 1)); turn = THREE.MathUtils.clamp(turn + ((e.clientX - h.x) * px.x + (e.clientY - h.y) * px.y) / Math.max(px.lengthSq(), 1) / WHEEL_R, ...TURN); h.x = e.clientX; h.y = e.clientY; }
    else if (ARM.includes(h.k)) { aim(e); if (!ray.ray.intersectPlane(flat, v)) return; const k = arm(v); if (k !== h.k) { act(h.k, false); h.k = k; act(k, true); } }      // the thumb slides from arm to arm
  });
  for (const ev of ['pointerup', 'pointercancel']) addEventListener(ev, (e) => {
    if (tap?.id === e.pointerId) { if (ev === 'pointerup' && Math.hypot(e.clientX - tap.x, e.clientY - tap.y) < 8) act('screen', true); tap = null; }
    const h = held.get(e.pointerId); if (!h) return; held.delete(e.pointerId); if (h.k !== 'door' && h.k !== 'wheel') act(h.k, false);
  });

  // ── once a frame: every part a little closer to where it should be
  let tx = 0, tz = 0, sink = 0, at = 0, spin = 0; const down = { a: 0, b: 0, menu: 0, play: 0 }, q = new THREE.Quaternion(), e3 = new THREE.Euler(), p = V(0, 0, 0);
  function hands(dt) {
    if (!state.hands) { shut = false; turn = 0; for (const h of held.values()) if (h.k !== 'door' && h.k !== 'wheel') act(h.k, false); held.clear(); }
    tz = near(tz, (pad.left - pad.right) * TILT, dt, 30); tx = near(tx, (pad.down - pad.up) * TILT, dt, 30); sink = near(sink, pad.left || pad.right || pad.up || pad.down ? .3 : 0, dt, 30);
    pose(P.dpad, DPAD, q.setFromEuler(e3.set(tx, 0, tz)), p.copy(DPAD).setY(DPAD.y - sink));
    for (const k in down) { down[k] = near(down[k], pad[k] ? DOWN[k] : 0, dt, 35); P[k].position.y = -down[k]; }
    spin = near(spin, turn, dt, 25); pose(P.wheel, WHEEL, q.setFromAxisAngle(UP, spin), WHEEL); look.bright = Math.exp(-spin * .9);      // up — brighter
    at = THREE.MathUtils.clamp(at + (shut ? dt : -dt) / .95, 0, 1); const go = ease(Math.min(1, at / .78)), push = ease(Math.max(0, (at - .78) / .22));      // from the mat to beside the bay, turning; then onto it
    pose(P.door, from, q.slerpQuaternions(q0, q1, go), p.lerpVectors(from, by, go).addScaledVector(UP, 7 * Math.sin(Math.PI * go)).lerp(to, push)); shade.material.uniforms.k.value = Math.max(0, 1 - go * 5);
  }
  return { hands, over, works: { time: plain } };
})();

// ── a watch in your hands: the diver and the chronograph
function wrist() {
  const V = (x, y, z) => new THREE.Vector3(x, y, z), X = V(1, 0, 0), UP = V(0, 1, 0), TAU = Math.PI * 2, ease = (x) => x * x * (3 - 2 * x), near = (x, to, dt, k) => x + (to - x) * Math.min(1, dt * k), wrap = (a) => a - TAU * Math.round(a / TAU);
  const pose = (o, c, q, to) => { o.quaternion.copy(q); o.position.copy(c).applyQuaternion(q).negate().add(to); };      // turned by q about the point c, which ends up at `to`: a part's own zero is the watch's middle
  // the places (watch.py, chrono.py), in the page's axes, mm: the crown's axis runs along X from CROWN; a pusher — where its stem leaves the case and which way it points
  const CROWN = B(19.9, 0, -.35), HEAD = 2.3, PULL = 1.2, CROWN_R = 3.25, SET = 360, CLICK = TAU / 120, SINK = .7, RIM = 4.5;      // SET — seconds on the hands for a radian of the crown; the bezel has 120 clicks
  const PUSH = part.crown_start ? [['start', part.crown_start, B(18.343, 8.454, -.35), B(.959, .2833, 0)], ['reset', part.crown_reset, B(18.343, -8.454, -.35), B(.959, -.2833, 0)]] : [];
  const bezel = PUSH.length ? null : part.bezel, crown = part.crown;      // the chronograph's bezel is a tachymeter scale: it doesn't turn
  const under = (o, top) => { for (; o; o = o.parent) if (o === top) return true; return false; }, mine = (top) => proxies.metal.filter((p) => under(p.part, top));
  const follow = (ps) => { for (const p of ps) { p.part.updateMatrixWorld(true); p.matrix.copy(p.part.matrixWorld); p.ball.copy(p.local).applyMatrix4(p.part.matrixWorld); } };      // the pieces a stroke draws go where the part went (as door.js does)
  const moving = [crown, bezel, ...PUSH.map((p) => p[1])].filter(Boolean).flatMap(mine);

  // ── what is under the pointer: the part itself, or near enough for a fingertip (the pushers are 2.6 mm across); null — the drag turns the watch
  const ray = new THREE.Raycaster(), v2 = new THREE.Vector2(), v = V(0, 0, 0), w = V(0, 0, 0), rim = new THREE.Plane(UP, -RIM); ray.firstHitOnly = true;
  const aim = (e) => { const r = renderer.domElement.getBoundingClientRect(); v2.set((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2); ray.setFromCamera(v2, camera); };
  const head = (k) => k === 'crown' ? v.copy(CROWN).addScaledVector(X, HEAD + out * PULL) : v.copy(PUSH[+(k === 'reset')][2]).addScaledVector(PUSH[+(k === 'reset')][3], 2.7);
  function over(e) {
    aim(e); const h = ray.intersectObjects(hit, false)[0];
    if (h) { if (under(h.object, crown)) return 'crown'; for (const [k, o] of PUSH) if (under(h.object, o)) return k; if (bezel && under(h.object, bezel)) return 'bezel'; }
    let best = null, at = h ? h.distance + 3.5 : Infinity;                                                              // not through the case: a part behind it isn't under the finger
    for (const [k, r] of [['crown', 3.9], ...PUSH.map((p) => [p[0], 2.6])]) { const c = head(k), d = w.copy(c).sub(ray.ray.origin).dot(ray.ray.direction); if (ray.ray.distanceToPoint(c) < r && d < at) { best = k; at = d; } }
    return best;
  }
  const angle = (e) => { aim(e); return ray.ray.intersectPlane(rim, v) ? Math.atan2(-v.z, v.x) : null; };              // where on the bezel the pointer is, counterclockwise from 3 o'clock

  // ── presses
  const held = new Map(), W = { beat: 0, set: 0, live: 1 }, px = new THREE.Vector2(); let pulled = false, out = 0, spin = 0, turn = 0, going = false, ch = 0, fly = 0; const from = [0, 0, 0];
  const across = () => {      // how a millimetre of the crown's rim, where it faces the camera, looks on the screen, px: the finger rolls it
    const r = renderer.domElement.getBoundingClientRect(), c = head('crown').clone(), n = w.copy(camera.position).sub(c).setX(0).normalize(), o = c.addScaledVector(n, CROWN_R), t = V(0, n.z, -n.y);
    const a = v.copy(o).project(camera), ax = a.x, ay = a.y, b = v.copy(o).add(t).project(camera); return px.set((b.x - ax) * r.width / 2, (ay - b.y) * r.height / 2);
  };
  addEventListener('pointerdown', (e) => {
    if (!state.hands || e.button || e.target !== renderer.domElement) return; const k = over(e); if (!k) return;
    e.stopPropagation(); held.set(e.pointerId, { k, x: e.clientX, y: e.clientY, far: 0, a: k === 'bezel' ? angle(e) : 0 });      // a press on a part doesn't turn the watch
    if (k === 'start') going = !going;
    else if (k === 'reset') { from[0] = wrap(-Math.floor(ch * 6) / 6 / 60 * TAU); from[1] = wrap(-Math.floor(ch / 60) / 30 * TAU); from[2] = wrap(-ch / 43200 * TAU); ch = 0; fly = 1; }      // back to zero the short way; still running, it goes on from there
  }, { capture: true });
  addEventListener('pointermove', (e) => {
    const h = held.get(e.pointerId); if (!h) return; const dx = e.clientX - h.x, dy = e.clientY - h.y; h.far += Math.hypot(dx, dy); h.x = e.clientX; h.y = e.clientY;
    if (h.k === 'bezel') { const a = angle(e); if (a === null || h.a === null) return void (h.a = a); const d = wrap(a - h.a); h.a = a; if (d > 0 && d < 1) turn += d; }      // one way only, counterclockwise: the other way the click spring holds it
    else if (h.k === 'crown') { const p = across(), d = (dx * p.x + dy * p.y) / Math.max(p.lengthSq(), 1) / CROWN_R; spin += d; if (pulled) W.set += d * SET; }
  });
  for (const ev of ['pointerup', 'pointercancel']) addEventListener(ev, (e) => {
    const h = held.get(e.pointerId); if (!h) return; held.delete(e.pointerId); if (h.k === 'crown' && ev === 'pointerup' && h.far < 6) pulled = !pulled;      // a tap pulls the crown out or pushes it back; a drag turns it
  });

  // ── the movement: it runs from the moment the watch is clean, less the time the crown was out; dirty again, the hands stay where they were and go on from there
  let was = 0, lost = 0, base = 0;
  function time(run, dt) {
    if (run <= 0) { if (was > 0) { base = W.beat; was = lost = 0; going = false; } W.beat = base; W.live = 1; return W; }
    if (pulled) lost += run - was; else if (going) ch += run - was; was = run;
    W.beat = base + Math.floor(Math.max(0, run - .3 - lost) * 6) / 6; W.live = near(W.live, pulled ? 0 : 1, dt, 6); return W;
  }

  // ── once a frame: every part a little closer to where it should be
  const q = new THREE.Quaternion(), p = V(0, 0, 0), down = [0, 0]; let rolled = 0, clicked = 0;
  function hands(dt) {
    if (!state.hands) { pulled = false; held.clear(); }                                                                 // back to the tools: the crown goes in, the watch runs on; the bezel stays where you left it
    let moved = 0; const to = (x, y) => { moved += Math.abs(y - x); return y; };
    out = to(out, near(out, +pulled, dt, 18)); rolled = to(rolled, near(rolled, spin, dt, 30)); if (crown) pose(crown, CROWN, q.setFromAxisAngle(X, rolled), p.copy(CROWN).addScaledVector(X, out * PULL));
    if (bezel) { clicked = to(clicked, near(clicked, Math.floor(turn / CLICK + .3) * CLICK, dt, 45)); bezel.rotation.y = clicked; }
    PUSH.forEach(([k, o, , axis], i) => { let on = false; for (const h of held.values()) on ||= h.k === k; down[i] = to(down[i], near(down[i], +on, dt, 35)); o.position.copy(axis).multiplyScalar(-SINK * down[i]); });
    if (moved > 1e-5) follow(moving);
    if (part.chrono) {                                                                                                  // the chronograph: its seconds hand beats like the rest, the minute counter jumps, the hour counter creeps
      fly = Math.max(0, fly - dt / .3); const f = ease(fly), m = ch / 60;
      part.chrono.quaternion.setFromAxisAngle(UP, -Math.floor(ch * 6) / 6 / 60 * TAU + from[0] * f);
      part.sub_min?.quaternion.setFromAxisAngle(UP, -(Math.floor(m) + THREE.MathUtils.smoothstep(m % 1, .995, 1)) / 30 * TAU + from[1] * f);
      part.sub_hr?.quaternion.setFromAxisAngle(UP, -ch / 43200 * TAU + from[2] * f);
    }
  }
  return { hands, over, works: { time } };
}

export { hands, over, works };
