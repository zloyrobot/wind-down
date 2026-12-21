// Air: the lamp beam (light scattered by the air — the lens pass integrates it), dust motes floating in it, steam over the cup.
import * as THREE from 'three';
import { B, LAMP, scene, camera } from './stage.js';
import { NOISE } from './dirt.js';
import './models.js';      // runs after the models have loaded

// ── lamp beam: the air scatters light slightly, dust motes float in it
const AXIS = LAMP.clone().normalize(), RIM = 46, BULB = LAMP.clone().addScaledVector(AXIS, 36);       // the shade rim sticks out 46 mm, the bulb sits deep inside
const TOP = -8;                                                                                        // top of the tabletop: no beam below it
const BEAM = `uniform vec3 bA,bB,bL; float beam(vec3 p){ if(p.y<${TOP.toFixed(1)}){ vec3 h=mix(bB,p,(bB.y-(${TOP.toFixed(1)}))/(bB.y-p.y)); if(abs(h.x+60.)<915.&&abs(h.z+50.)<380.) return 0.; } vec3 v=p-bB; float r=length(v), c=-dot(v,bA)/r; return smoothstep(.655,.745,c)*smoothstep(${(RIM - 3).toFixed(1)},${(RIM + 3).toFixed(1)},dot(bL-p,bA))*25000./(r*r); }`;
const beamU = { bA: { value: AXIS }, bB: { value: BULB }, bL: { value: LAMP } };
const dust = (() => {
  const n = 1400, p = new Float32Array(n * 3), s = new Float32Array(n * 4), g = new THREE.BufferGeometry(); let k = 0; const u = new THREE.Vector3(0, 0, 1).cross(AXIS).normalize(), w = AXIS.clone().cross(u), v = new THREE.Vector3();
  while (k < n) {
    const d = 620 * Math.random() ** .6, a = Math.random() * 6.283, q = (70 + d) * Math.sqrt(Math.random());
    v.copy(LAMP).addScaledVector(AXIS, -RIM - d).addScaledVector(u, Math.cos(a) * q).addScaledVector(w, Math.sin(a) * q); if (v.y < TOP + 6) continue;
    p.set([v.x, v.y, v.z], k * 3); s.set([Math.random() * 6.283, Math.random() * 6.283, .6 + Math.random() * .8, Math.min(.17 * Math.exp((Math.random() + Math.random() + Math.random() - 1.5) * .9), .4)], k * 4); k++;
  }
  g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('s', new THREE.BufferAttribute(s, 4));
  const m = new THREE.ShaderMaterial({ transparent: true, depthTest: false, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, toneMapped: false,
    uniforms: { ...beamU, t: { value: 0 }, z: { value: null }, f: { value: 180 }, k: { value: 0 }, mx: { value: 16 }, px: { value: 1 }, gain: { value: 2 }, nf: { value: new THREE.Vector2(camera.near, camera.far) } },
    vertexShader: `attribute vec4 s; uniform float t,f,k,mx,px,gain; uniform vec2 nf; uniform sampler2D z; varying float vI,vR;${BEAM}
      void main(){ float a=t*.11*s.z; vec3 p=position+vec3(sin(a+s.x)+.5*sin(a*2.3+s.y),.8*sin(a*.8+s.y)+.4*sin(a*1.9+s.x),cos(a*.9+s.x)+.5*cos(a*2.1+s.y))*14.;
        vec4 q=viewMatrix*vec4(p,1.); gl_Position=projectionMatrix*q; float d=-q.z, r=s.w*px/d, R=max(r+min(k*abs(d-f)/d,mx),.75);
        float b=textureLod(z,gl_Position.xy/gl_Position.w*.5+.5,0.).r*2.-1.; b=2.*nf.x*nf.y/(nf.y+nf.x-b*(nf.y-nf.x));
        vI=d<b&&d>nf.x*1.5?gain*beam(p)*(.65+.35*sin(t*s.z*1.7+s.x*9.))*min(r*r/(R*R),1.):0.; vR=R; gl_PointSize=2.*R+2.; if(vI<.002) gl_Position=vec4(2.,2.,2.,1.); }`,
    fragmentShader: 'varying float vI,vR; void main(){ float l=length(gl_PointCoord-.5)*(2.*vR+2.); gl_FragColor=vec4(vec3(1.,.83,.60)*vI*(1.-smoothstep(vR-.75,vR+.75,l)),0.); }' });
  const o = new THREE.Points(g, m); o.frustumCulled = false; const sc = new THREE.Scene(); sc.add(o); return { m, sc };
})();

// ── steam over the cup: a sheet always turned to the camera (around the vertical), wisps drift upward
const steam = (() => {
  const g = new THREE.PlaneGeometry(110, 190).translate(0, 95, 0), m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { t: { value: 0 } },
    vertexShader: 'varying vec2 u; void main(){ u=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: 'varying vec2 u; uniform float t;' + NOISE + `
      void main(){ float y=clamp(u.y,0.,1.), r=y*2.4-t*.22; float w=(vn(vec3(.3,r,t*.07))-.5)*(.07+.42*y)+(vn(vec3(5.3,r*2.3,t*.11))-.5)*.12*y; float dx=abs(u.x-.5+w), q=max(0.,1.-dx/(.11+.24*y));
        float n=vn(vec3((u.x+w)*6.5,y*2.2-t*.26,t*.09))*.7+vn(vec3((u.x+w)*13.+9.,y*4.6-t*.42,t*.15))*.3, strand=max(0.,1.-abs(n-.5)*5.);
        float a=pow(q,1.3)*min(1.,y*9.)*pow(1.-y,1.25)*(strand*.36+.07); vec3 c=vec3(.95,.80,.62)*.42; gl_FragColor=vec4(c/(1.+c*.5),a); }` });
  const o = new THREE.Mesh(g, m); o.position.copy(B(612, -62, 44)); o.renderOrder = 4; scene.add(o); return o;
})();

export { RIM, TOP, BEAM, beamU, dust, steam };
