// Models: loads the watch, its dirt maps and the panorama (top-level await), then the workshop in the background; the lamp light, materials of the watch and the room, proxies for the tools.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { EXRLoader } from 'three/addons/loaders/EXRLoader.js';
import { FOAM, RUST, TARNISH, CONSOLE, ASSET, MM, LIGHT, LAMP, renderer, scene, camera } from './stage.js';
import { masks, src, ao, rust0, soil, dirty, brush, proxies } from './dirt.js';
import { baked, rise, RISE_AT } from './lighting.js';
import { under } from './cast.js';

// ── loading: until the watch is here the page shows a dark picture of it (index.html, tools/shot.mjs). First what the player works on — the watch, its dirt, the panorama for its reflections (~7.7 MB); the workshop (~15 MB) only after that,
// so the two don't split the connection, and the watch can be cleaned while the room is still on its way
const tl = new THREE.TextureLoader();
const load = (f, srgb, at = './assets/') => tl.loadAsync(at + f).then((t) => { t.flipY = false; t.anisotropy = 8; if (srgb) t.colorSpace = THREE.SRGBColorSpace; return t; });
const draco = new DRACOLoader().setDecoderPath('../node_modules/three/examples/jsm/libs/draco/').preload(), gl = new GLTFLoader().setDRACOLoader(draco);      // the decoder downloads alongside the watch, not after it
const first = Promise.all([gl.loadAsync(ASSET + 'watch.glb'), Promise.all(['gunk_metal', 'grease_metal', 'dust_metal', 'gunk_glass', 'grease_glass', 'dust_glass', 'ao_metal', ...RUST ? ['rust_metal'] : [], ...TARNISH ? ['tarnish_metal'] : [], ...CONSOLE ? ['sticky_metal'] : []].map((f) => load(f + '.webp', false, ASSET))), new EXRLoader().loadAsync('./assets/env.exr')]);      // the watch from its own folder (stage.js), the panorama is shared
const later = first.then(() => Promise.all([gl.loadAsync('./assets/shop.glb'), load('near_light.webp', false, TARNISH || CONSOLE ? ASSET : undefined), load('far.webp')]));      // the compass and the console have their own light on the bench: the compass's open lid throws a shadow, the console's shadow isn't the watch's (bake.py near --watch compass|console)
const [gltf, dirt, exr] = await first;
exr.mapping = THREE.EquirectangularReflectionMapping;
const env = new THREE.PMREMGenerator(renderer).fromEquirectangular(exr).texture; scene.environment = env;
const sun = new THREE.DirectionalLight(0xfff0dc, .9); sun.position.copy(LAMP); sun.castShadow = true;                    // shadows of the hands and markers: the lamp itself is in the panorama
Object.assign(sun.shadow.camera, CONSOLE ? { left: -60, right: 60, top: 60, bottom: -60, near: 250, far: 560 } : { left: -30, right: 30, top: 30, bottom: -30, near: 250, far: 560 });      // the console is longer than the watch's head
sun.shadow.mapSize.set(2048, 2048); sun.shadow.radius = 7; sun.shadow.blurSamples = 16; sun.shadow.normalBias = .04; sun.shadow.bias = -.0005; sun.shadow.autoUpdate = false; sun.shadow.needsUpdate = true; scene.add(sun);      // when to update shadows — frame() decides
src.metal = dirt.slice(0, 3); src.glass = dirt.slice(3, 6); ao.value = dirt[6]; if (RUST) { src.metal.push(dirt[7]); rust0.value = dirt[7]; } if (TARNISH || CONSOLE) src.metal.push(dirt[7]); soil();      // the compass: tarnish in the alpha, the console: sticky residue

const hit = [], seen = new Map(), layers = [], part = {};
const mirror = (k) => new THREE.MeshPhysicalMaterial({ color: 0, roughness: .02, ior: 1.45, envMap: env, envMapIntensity: k, blending: THREE.AdditiveBlending, transparent: true, depthWrite: false });
const glassy = (m) => { m.onBeforeCompile = (s) => {                                        // glass doesn't shine under dirt
  s.uniforms.gM = { value: masks.glass.texture }; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 uv1; varying vec2 vG;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvG=uv1;');
  s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D gM; varying vec2 vG;').replace('#include <opaque_fragment>', 'vec4 gm=texture2D(gM,vG); outgoingLight*=(1.-smoothstep(.2,.5,gm.r))*(1.-.45*gm.g)*(1.-min(1.,gm.b*1.1));\n#include <opaque_fragment>'); }; return m; };
const watch = gltf.scene; watch.scale.setScalar(MM); scene.add(watch); watch.updateMatrixWorld(true);
watch.traverse((o) => {
  if (['balance', 'hour', 'minute', 'seconds', 'needle', 'bezel', 'crystal', 'crown', 'crown_start', 'crown_reset', 'chrono', 'sub_min', 'sub_hr'].includes(o.name)) part[o.name] = o;      // the compass's bezel and glass open (door.js); the watches' crown, bezel and pushers move, the chronograph's hands run (hands.js)
  if (!o.isMesh) return;
  const name = o.parent.name + '/' + o.name, m = o.material;
  for (const t of [m.normalMap, m.roughnessMap]) if (t) t.anisotropy = 16;
  if (m.name === 'crystal_glass') {                    // clean glass — only reflections on top, no blurred copy of the scene
    o.material = glassy(mirror(.55)); const d = new THREE.Mesh(o.geometry, dirty(new THREE.MeshStandardMaterial({ roughness: .9, transparent: true, depthWrite: false }), masks.glass.texture, true));
    layers.push([o, d]); hit.push(o); proxies.glass.push(...proxy(o)); return;
  }
  if (m.name === 'dial_sunburst') {                    // sunburst finish: tangent exactly along the radius, otherwise triangles show
    const p = o.geometry.attributes.position, t = new Float32Array(p.count * 4);
    for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i), l = Math.hypot(x, z) || 1; t.set([x / l, 0, z / l, 1], i * 4); }
    o.geometry.setAttribute('tangent', new THREE.BufferAttribute(t, 4));
  }
  o.castShadow = o.receiveShadow = true; m.side = THREE.FrontSide;
  if ((TARNISH ? /case|bezel|lid|bail|well|dial|needle/ : /case|bezel|crown|bracelet|band/).test(name)) {      // the compass: what's under its glass is dirty too
    if (!seen.has(m)) seen.set(m, dirty(m.clone(), masks.metal.texture, false));
    o.material = seen.get(m); hit.push(o); proxies.metal.push(...proxy(o));
  }
});
for (const [o, d] of layers) { d.renderOrder = 1; o.renderOrder = 2; o.add(d); }
if (FOAM) watch.traverse((o) => o.isMesh && under(o.material));      // the foam throws a shadow on everything here and on the bench
// a tool draws a part into its mask by the part's UV map, and every pixel of it runs the brush shader, near the stroke or not: a whole case or strap covers millions of mask pixels (4096²).
// So a part is cut into pieces of CELL mm (by where each triangle's middle is; they share the part's vertices, only the index is their own), and a stroke draws only the pieces near it.
// CELL is set inside: proxy() runs above, before the module's constants are
function proxy(o) {
  const CELL = 8, v3 = new THREE.Vector3(), g = o.geometry, pos = g.attributes.position, idx = g.index, n = idx ? idx.count : pos.count, at = (i) => idx ? idx.getX(i) : i, cells = new Map(), mid = new THREE.Vector3();
  for (let i = 0; i < n; i += 3) {
    mid.set(0, 0, 0); for (let j = 0; j < 3; j++) mid.add(v3.fromBufferAttribute(pos, at(i + j)).applyMatrix4(o.matrixWorld)); mid.divideScalar(3);
    const key = Math.floor(mid.x / CELL) + ',' + Math.floor(mid.y / CELL) + ',' + Math.floor(mid.z / CELL); let c = cells.get(key); if (!c) cells.set(key, c = []); c.push(at(i), at(i + 1), at(i + 2));
  }
  return [...cells.values()].map((list) => {
    const c = new THREE.BufferGeometry(); for (const k in g.attributes) c.setAttribute(k, g.attributes[k]); c.setIndex(new THREE.BufferAttribute(pos.count > 65535 ? new Uint32Array(list) : new Uint16Array(list), 1));
    const box = new THREE.Box3(); for (const i of list) box.expandByPoint(v3.fromBufferAttribute(pos, i)); const local = box.getBoundingSphere(new THREE.Sphere());
    const p = new THREE.Mesh(c, brush); p.matrixAutoUpdate = false; p.matrix.copy(o.matrixWorld); p.frustumCulled = false; p.local = local; p.ball = local.clone().applyMatrix4(o.matrixWorld); p.part = o; return p;      // part — whose piece it is, local — to follow a part that moves (door.js, hands.js)
  });
}
for (const o of hit) o.geometry.computeBoundsTree();

// ── workshop: arrives in the background, until then the watch hangs in the dark. Shaders are compiled and textures uploaded one per frame before it shows —
// otherwise the first frame with it stalls for a good fraction of a second; then its light comes up (rise, main.js)
const workshop = { in: false, done: later.then(async ([shop, nl, far]) => {
  nl.channel = 1; shop.scene.scale.setScalar(MM);
  const room = new THREE.MeshBasicMaterial({ map: far }); room.color.setScalar(LIGHT);
  room.onBeforeCompile = (s) => { s.uniforms.rise = rise; s.fragmentShader = RISE_AT(s.fragmentShader).replace('#include <map_fragment>', 'vec3 fm=texture2D(map,vMapUv).rgb; fm*=fm; diffuseColor.rgb*=fm*fm;'); };
  const dim = (m) => { m.onBeforeCompile = (s) => { s.uniforms.rise = rise; s.fragmentShader = RISE_AT(s.fragmentShader); }; return m; };
  const done = new Map();      // the bench and the room come in pieces that share materials: each one is set up once (a tint applied per piece would stack up)
  shop.scene.traverse((o) => {
    if (!o.isMesh) return; const m = o.material; o.castShadow = o.receiveShadow = false;
    if (done.has(m)) return void (o.material = done.get(m), m.name === 'lens_glass' && (o.renderOrder = 3));
    if (m.name === 'far') o.material = room;
    else if (m.name === 'bulb') o.material = dim(new THREE.MeshBasicMaterial({ color: new THREE.Color(40, 31, 20) }));
    else if (m.name === 'lens_glass') { o.material = dim(mirror(.7)); o.renderOrder = 3; }
    else { for (const t of [m.map, m.normalMap, m.roughnessMap]) if (t) t.anisotropy = 16; m.side = THREE.FrontSide; if (m.name === 'bench_wood') m.color.multiply(new THREE.Color(.86, .68, .54)); baked(m, nl); if (FOAM) under(m); }
    done.set(m, o.material);
  });
  await renderer.compileAsync(shop.scene, camera, scene);
  const tex = new Set(); shop.scene.traverse((o) => { if (o.isMesh) for (const v of Object.values(o.material)) if (v?.isTexture) tex.add(v); });
  for (const t of tex) { renderer.initTexture(t); await new Promise(requestAnimationFrame); }
  scene.add(shop.scene); workshop.in = true;
}) };

export { sun, hit, part, workshop };
