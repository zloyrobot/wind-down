// Door: the compass's glass opens (?watch=compass). The bezel with the glass turns on the lid's hinge pin at the back (compass.py, HINGE); a tap on the catch at the front
// opens it or shuts it. Shut, what lies under the glass — the card, the needle, the well — can't be cleaned: scrub() (dirt.js) wipes by distance in mm, so a stroke on the glass
// would wipe the card through it. So their pieces are off while the glass is shut. Open or shut, the compass comes back to life once it's clean enough (clean.js).
// The other watches have no door: nothing here does anything for them.
import * as THREE from 'three';
import { TARNISH, B, state } from './stage.js';
import { part } from './models.js';
import { proxies } from './dirt.js';

const OPEN = -177 * Math.PI / 180, SWING = .7, CATCH = B(0, -25.1, 2.9), REACH = 2.6;      // open: about the hinge, all the way back — the bezel lies on the open lid, the glass's inside up; the swing in s; the catch, and how near it a tap counts, mm
const ease = (x) => x * x * (3 - 2 * x);
const door = { open: false, k: 0, near: () => false, shut: () => true, to() {}, tick() {}, pose() {} };      // open — where it goes, k — where it is (0 shut … 1 open)
if (TARNISH && part.bezel && part.crystal) {
  const root = part.bezel.parent, pivot = new THREE.Group(); root.add(pivot); root.updateMatrixWorld(true);
  pivot.position.copy(root.worldToLocal(B(0, 24.3, 4.6))); pivot.updateMatrixWorld(true); pivot.attach(part.bezel); pivot.attach(part.crystal);
  const under = (o, names) => { for (; o; o = o.parent) if (names.includes(o.name)) return true; return false; }, all = [...proxies.metal, ...proxies.glass];
  const moving = all.filter((p) => under(p.part, ['bezel', 'crystal'])), inner = all.filter((p) => under(p.part, ['well', 'dial', 'needle'])), needle = all.filter((p) => under(p.part, ['needle'])), nq = new THREE.Quaternion();
  const follow = (ps) => { for (const p of ps) { p.part.updateMatrixWorld(true); p.matrix.copy(p.part.matrixWorld); p.ball.copy(p.local).applyMatrix4(p.part.matrixWorld); } };      // the pieces a stroke draws go where the part went
  Object.assign(door, {
    near: (p) => p.distanceTo(CATCH) < REACH,
    shut: () => !door.open && door.k === 0,
    pose(k) { pivot.rotation.x = OPEN * ease(k); pivot.updateMatrixWorld(true); },                         // clean.js measures with the glass half open, upright: what's under it counts, and it hides neither the card nor the lid
    to(open, snap = false) {                                                                               // snap — at once (the reel between its pieces)
      if (open === door.open && !snap) return; door.open = open; for (const p of inner) p.off = !open;
      if (snap) { door.k = +open; door.pose(door.k); follow(moving); } state.wiped++;
    },
    tick(dt) {                                                                                            // once a frame (main.js)
      if (part.needle && !nq.equals(part.needle.quaternion)) { nq.copy(part.needle.quaternion); part.needle.updateMatrixWorld(true); follow(needle); }      // the needle swings once the compass is clean: its pieces with it
      const k = THREE.MathUtils.clamp(door.k + (door.open ? 1 : -1) * dt / SWING, 0, 1); if (k === door.k) return;
      door.k = k; door.pose(k); follow(moving); if (!k) state.wiped++;                                    // shut: clean.js looks again — it may be clean now
    },
  });
  for (const p of inner) p.off = true;
}

export { door };
