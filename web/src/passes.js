// Full-screen passes: a quad in its own scene, pass() — a shader material for it, full() — draw it into a render target; copy — three or four single-channel maps into one mask.
import * as THREE from 'three';
import { renderer } from './stage.js';

const FS = new THREE.Scene(), FC = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
const QUAD = 'varying vec2 u; void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}';
const pass = (uniforms, fragmentShader, o = {}) => new THREE.ShaderMaterial({ uniforms, vertexShader: QUAD, fragmentShader, depthTest: false, depthWrite: false, ...o });
const none = new THREE.DataTexture(new Uint8Array(4), 1, 1); none.needsUpdate = true;      // a black map: no fourth layer
const copy = pass({ a: { value: null }, b: { value: null }, c: { value: null }, d: { value: none }, k: { value: 1 } }, 'uniform sampler2D a,b,c,d; uniform float k; varying vec2 u; void main(){gl_FragColor=vec4(texture2D(a,u).r,texture2D(b,u).r,texture2D(c,u).r,texture2D(d,u).r)*k;}', { toneMapped: false });
const fsq = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), copy); fsq.frustumCulled = false; FS.add(fsq);
const full = (mat, rt) => { fsq.material = mat; renderer.setRenderTarget(rt); renderer.render(FS, FC); };

export { FC, pass, copy, full, none };
