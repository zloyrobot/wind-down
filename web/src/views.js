// Views: the camera rig — named views, orbit, flights between views (go) and placeCamera() every frame.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { B, CONSOLE, renderer, camera, state } from './stage.js';

// ── camera: up close — around the watch with a long lens, from afar — the whole workshop with a wide one
const vcam = new THREE.PerspectiveCamera(), NEAR_T = B(3, -1.5, 0), FAR_T = B(-170, 420, 140), tgt = new THREE.Vector3();
const VIEWS = { watch: B(60, -117, 118), bench: B(290, -540, 430), lamp: B(-323, -532, 78) }, LAMP_T = B(-62, 62, 150); let aim = 0, aimTo = 0, aimNow = 0;      // aim — looking at the lamp beam
// the camera goes no farther from the watch than the lamp view, 63 cm: the workshop beyond is only ever a blurred background. The bench view is the farthest one
const FAR = VIEWS.lamp.length(); VIEWS.bench.setLength(FAR);
if (CONSOLE) VIEWS.watch.setLength(300);      // the console is 104 mm long, the watch's head 40: from farther away it fits the view
vcam.position.copy(VIEWS.watch);
const orbit = new OrbitControls(vcam, renderer.domElement);
Object.assign(orbit, { enableDamping: true, dampingFactor: .07, enablePan: false, minDistance: 62, maxDistance: FAR, maxPolarAngle: 1.47, zoomSpeed: 1.3 });
const lerpTab = (x, t) => { if (x <= t[0][0]) return t[0][1]; for (let i = 1; i < t.length; i++) if (x < t[i][0]) { const [a, p] = t[i - 1], [b, q] = t[i]; return p + (q - p) * (x - a) / (b - a); } return t.at(-1)[1]; };
function go(name) { const s = new THREE.Spherical().setFromVector3(vcam.position), e = new THREE.Spherical().setFromVector3(VIEWS[name]); e.theta = s.theta + ((e.theta - s.theta + 3 * Math.PI) % (2 * Math.PI)) - Math.PI; state.fly = { s, e, t: 0 }; state.zoomTo = null; aimTo = name === 'lamp' ? 1 : 0; }
function placeCamera(dt) {
  if (state.zoomTo) { const r = vcam.position.length(), n = Math.exp(Math.log(r) + Math.log(state.zoomTo / r) * Math.min(1, dt * 10)); vcam.position.setLength(n); if (Math.abs(Math.log(n / state.zoomTo)) < 1e-3) state.zoomTo = null; }
  if (state.fly) {
    state.fly.t = Math.min(1, state.fly.t + dt / 1.5); const k = state.fly.t * state.fly.t * (3 - 2 * state.fly.t), { s, e } = state.fly;
    vcam.position.setFromSphericalCoords(Math.exp(Math.log(s.radius) * (1 - k) + Math.log(e.radius) * k), s.phi + (e.phi - s.phi) * k, s.theta + (e.theta - s.theta) * k); if (state.fly.t === 1) state.fly = null;
  }
  orbit.update(dt); const d = vcam.position.length(), l = Math.log(d);
  tgt.lerpVectors(NEAR_T, FAR_T, THREE.MathUtils.smoothstep(l, Math.log(620), Math.log(1600)));
  aim += (aimTo - aim) * Math.min(1, dt * 3.2); aimNow = aim * THREE.MathUtils.smoothstep(l, Math.log(260), Math.log(540)); tgt.lerp(LAMP_T, aimNow);
  camera.position.copy(vcam.position).add(tgt); camera.position.y = Math.min(camera.position.y, 1450); camera.lookAt(tgt);
  const lens = THREE.MathUtils.lerp(lerpTab(l, [[Math.log(180), 80], [Math.log(760), 42], [Math.log(1660), 22]]), 31, aimNow), w = Math.max(camera.aspect, .62);
  camera.fov = 2 * Math.atan(36 / Math.min(w, 1.78) / 2 / lens) * 180 / Math.PI * (camera.aspect < .8 ? .86 : 1); camera.updateProjectionMatrix();
}

export { vcam, tgt, VIEWS, aimNow, orbit, go, placeCamera };
