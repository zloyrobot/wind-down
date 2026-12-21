// Lighting of the workbench and tools: baked() — diffuse light from the baked map, reflections from the panorama, relief lit from the lamp; rise — how far the workshop has faded in.
import * as THREE from 'three';
import { LIGHT, LAMP } from './stage.js';

// ── workbench and tools: diffuse light — from the baked map, reflections — from the panorama, relief lit from the lamp
const LV = new THREE.Vector3().copy(LAMP).normalize().add(new THREE.Vector3(-.5, .35, .1)).normalize();
// the workshop loads after the watch (models.js) and comes up out of the dark: 0 — black, 1 — as baked. Every workshop material multiplies its light by it
const rise = { value: 0 }, RISE_AT = (s) => s.replace('#include <common>', '#include <common>\nuniform float rise;').replace('#include <opaque_fragment>', 'outgoingLight*=rise;\n#include <opaque_fragment>');
function baked(mat, light) {
  mat.lightMap = light; mat.lightMapIntensity = LIGHT * Math.PI;
  mat.onBeforeCompile = (s) => {
    s.uniforms.bL = { value: LV }; s.uniforms.rise = rise;
    s.fragmentShader = RISE_AT(s.fragmentShader).replace('#include <common>', '#include <common>\nuniform vec3 bL;')
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n' + (mat.map ? 'roughnessFactor=mix(.6,roughnessFactor,.45);' : ''))      // wood: no pore blotches on the highlight
      .replace('#include <lights_fragment_maps>', THREE.ShaderChunk.lights_fragment_maps
        .replace('iblIrradiance += getIBLIrradiance( geometryNormal );', '')
        .replace('irradiance += lightMapIrradiance;', `vec3 bV=normalize((viewMatrix*vec4(bL,0.)).xyz);
          lightMapIrradiance*=lightMapTexel.rgb*lightMapTexel.rgb*lightMapTexel.rgb; lightMapIrradiance*=clamp(1.+.85*(dot(normal,bV)-dot(nonPerturbedNormal,bV)),.2,1.9); irradiance+=lightMapIrradiance;`)
        .replace('radiance += iblRadiance;', 'iblRadiance*=mix(.38,1.,metalnessFactor)*mix(mix(.006,.06,metalnessFactor),1.,smoothstep(0.,.42,dot(pow(lightMapTexel.rgb,vec3(4.)),vec3(.333))*' + LIGHT.toFixed(1) + ')); radiance+=iblRadiance;'))
      .replace('#include <lights_fragment_begin>', '#include <lights_fragment_begin>\nreflectedLight.directDiffuse=vec3(0.); reflectedLight.directSpecular=vec3(0.);');   // direct light is already in the map
  };
  return mat;
}

export { baked, rise, RISE_AT };
