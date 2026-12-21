// The shadow the foam (foam3d.js) throws on the watch and the bench: a small map seen from above, a texel — a mm: r — how much of the lamp gets there past the foam, g — how open it is to the room.
// The lamp is mostly in the panorama, and the shadow map of the scene's light knows nothing of it: without this map foam looks pasted on. under(material) makes a material see it
import * as THREE from 'three';

const AREA = [-46, -122, 96, 240];      // x, z of the corner, size; the foam's nodes (mm on the watch)
const cast = new THREE.DataTexture(new Uint8Array(AREA[2] * AREA[3] * 2).fill(255), AREA[2], AREA[3], THREE.RGFormat); cast.minFilter = cast.magFilter = THREE.LinearFilter; cast.unpackAlignment = 1; cast.needsUpdate = true;
const done = new Set();
function under(mat) {
  if (done.has(mat)) return mat; done.add(mat); const was = mat.onBeforeCompile, key = mat.customProgramCacheKey();
  mat.onBeforeCompile = (s, r) => { was.call(mat, s, r); s.uniforms.fCast = { value: cast };
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vCast;').replace('#include <project_vertex>', `#include <project_vertex>\nvCast=((modelMatrix*vec4(transformed,1.)).xz-vec2(${AREA[0]}.,${AREA[1]}.)+.5)/vec2(${AREA[2]}.,${AREA[3]}.);`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D fCast; varying vec2 vCast;').replace('#include <opaque_fragment>', '{ vec2 fc=texture2D(fCast,vCast).rg; outgoingLight*=(1.-.62*(1.-fc.r))*mix(vec3(.42,.40,.38),vec3(1.),fc.g); }\n#include <opaque_fragment>'); };
  mat.customProgramCacheKey = () => key + '|cast'; return mat;
}

export { cast, under };
