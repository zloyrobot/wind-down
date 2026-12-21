// Dirt: the mask layers in video memory, noise and shader chunks, dirty() materials, the tools and how a stroke wipes the masks (scrub), the foam of the chronograph's spray, the dust and mist a stroke leaves in the air.
import * as THREE from 'three';
import { FOAM, RUST, TARNISH, CONSOLE, LAMP, renderer, scene, camera, state } from './stage.js';
import { FC, pass, copy, full, none } from './passes.js';

// ── dirt layers: working copy in video memory (R — crevice gunk, G — grease, B — dust, A — rust on the chronograph's metal, tarnish on the compass's brass, sticky residue on the console's plastic), each tool subtracts from its own layer
const target = (n) => new THREE.WebGLRenderTarget(n, n, { depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, anisotropy: 8 });
// rust (the chronograph): orange-brown, darker and crusty where thick, matte, bumpy. Where it was and is gone the steel stays a little dull and dark — an etched mark (dPit, from the starting map rust0)
const rust0 = { value: none };
const RUSTY = `float rr=dm.a+(n1.g-.5)*.26*smoothstep(.02,.2,dm.a), rf=texture(nz,vO/1.1).g; dR=smoothstep(.10,.30,rr); float dRt=smoothstep(.32,.9,rr), dRh=.03+.07*rf*dRt+.02*n1.r;
        vec3 cR=mix(vec3(.15,.042,.012),vec3(.36,.13,.03),smoothstep(.25,.75,n1.r*.55+rf*.45)); cR=mix(cR,vec3(.055,.024,.012),dRt*.7*smoothstep(.3,.7,n1.g)); cR=mix(cR,vec3(.45,.21,.06),(1.-dRt)*dR*.3*smoothstep(.55,.8,rf));
        float dPit=smoothstep(.25,.8,texture2D(dRo,vD).r)*(1.-dR); dU*=1.-.45*dR; dG*=1.-.3*dR;`;      // crusty rust stands out of the dust: it shows from the start
// tarnish (the compass): the brass goes brown and dull in mottled clouds, near black and a little purple where thick — then part of it is a dark film (dR) rather than metal. dT — how much, cT — the metal's tint
const TARNISHED = `float tn=dm.a+(n1.g-.5)*.18*smoothstep(.02,.2,dm.a), dT=smoothstep(.04,.42,tn), dTt=smoothstep(.45,.95,tn); vec3 cR=vec3(.070,.042,.020), cT=mix(vec3(.60,.50,.36),vec3(.30,.23,.14),smoothstep(.3,.75,n1.r*.6+n2*.4));
        cT=mix(cT,vec3(.36,.24,.33),.30*smoothstep(.55,.78,n1.g)*dTt); float dRh=0., dPit=0.; dR=.5*dTt;`;
// sticky residue (the console): sticker glue and dried soda — a glossy amber film the plastic shows through, darker where thick, a little raised. It takes the place of rust (dR, cR)
// In the battery bay (BAY — the same box as in dirt.py) the alpha is the crust where the cells leaked: white-green, crumbly, matte, raised; it shows from the start (dB)
const BAY = (w) => `(${w}.x>9.5&&${w}.x<32.5&&${w}.z>-9.5&&${w}.z<25.5&&${w}.y<6.6)`;
const STICKY = `float sr=dm.a+(n1.g-.5)*.16*smoothstep(.02,.2,dm.a); dR=smoothstep(.10,.30,sr); float dRt=smoothstep(.30,.90,sr); dB=${BAY('vO')}?1.:0.;
        vec3 cR=diffuseColor.rgb*mix(vec3(.80,.60,.30),vec3(.40,.21,.07),dRt)*(.88+.24*n1.r); float dRh=.012+.022*dRt*n1.g, dPit=0.;
        if(dB>0.){ float cn=texture(nz,vO/.9).g; cR=mix(mix(vec3(.50,.55,.47),vec3(.20,.33,.27),smoothstep(.3,.7,n1.r)),vec3(.66,.67,.60),smoothstep(.45,.75,cn)*dRt); dRh=.03+.07*cn*dRt; dU*=1.-.5*dR; }`;
// the lamp is overhead and the bay has a roof: what faces up in there doesn't see it, only what comes in from the side, less the deeper it is (the baked occlusion is for small gaps, it knows nothing of the lamp)
const ROOFED = ` if(${BAY('vO')}&&vO.x<32.02) dSky=mix(mix(.75,.35,smoothstep(32.,22.,vO.x)),mix(.17,.06,smoothstep(31.,20.,vO.x)),clamp((vec4(normalize(vNormal),0.)*viewMatrix).y*1.6,0.,1.));`;
// the console's wear: it stays when the dirt is gone, for good but for the yellowing — the peroxide gel takes that off (ge.r, below). By the material's name and where on the console a point is (bp — the point in the model's own axes, mm: dirt.py's,
// console.py's): the cream plastic yellowed by the light, unevenly, in broad soft patches, but not where the sticker was nor inside the battery bay; polished where thumbs rest; the plastic whitened where a screwdriver slipped;
// chips on the buttons' rims and their tops rubbed pale; the d-pad's arms worn shiny; the print rubbed off by the pills. wR — to the roughness
const WEAR = {
  shell_plastic: `vec2 q=bp-vec2(-19.5,-42.5); q=mat2(.980,-.199,.199,.980)*q; float gh=1.-smoothstep(.80,1.05,max(abs(q.x)/6.5,abs(q.y)/4.2));
    float yl=.50+.50*smoothstep(.30,.70,texture(nz,vO/95.+.37).r*.75+texture(nz,vO/30.).r*.25); yl*=1.-.85*gh*step(9.,vO.y); if(${BAY('vO')}&&vO.x<31.7) yl=.35; yl*=1.-ge.r; diffuseColor.rgb*=mix(vec3(1.),vec3(.93,.70,.32),yl);
    float tw=(1.-smoothstep(4.,10.,length(bp-vec2(-17.,-19.))))+(1.-smoothstep(3.,8.,length(bp-vec2(17.,-21.)))); wR=-.22*min(tw,1.)*smoothstep(.3,.6,texture(nz,vO/3.).r); diffuseColor.rgb*=1.+.05*min(tw,1.);
    if(vO.y>9.3){ vec2 sc[4]=vec2[4](vec2(-25.,-1.5),vec2(25.,-1.5),vec2(-25.,-30.),vec2(25.,-30.)); for(int i=0;i<4;i++){ vec2 d=bp-sc[i]; float r=length(d), a=atan(d.y,d.x);
      float g=(1.-smoothstep(2.9,i==2?4.6:3.4,r))*smoothstep(2.2,2.4,r)*smoothstep(.52,.62,texture(nz,vec3(a*.16+float(i)*.21,r*.02,.3)).g)*(i==2?1.:.6);
      diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.74,.70,.60),g*.75); wR+=.25*g; } }`,
  button_red: `vec2 c=bp.x>17.?vec2(22.,-11.):vec2(12.,-19.), d=bp-c; float r=length(d), ch=smoothstep(3.0,4.2,r)*smoothstep(.70,.75,texture(nz,vO/13.).g), tp=(1.-smoothstep(0.,2.8,length(d-vec2(-.6,-.4))))*(1.-step(r,0.));
    diffuseColor.rgb=mix(diffuseColor.rgb*(1.+.35*tp*smoothstep(.3,.7,texture(nz,vO/1.7).r)),vec3(.60,.42,.36),ch); wR=-.12*tp+.3*ch;`,
  dpad_plastic: `vec2 q=abs(bp-vec2(-15.,-15.)); float t=smoothstep(6.,10.5,max(q.x,q.y))*step(max(q.x,q.y),11.6)*step(10.,vO.y)*smoothstep(.35,.65,texture(nz,vO/2.2).r); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.10,.10,.105),t*.7); wR=-.18*t;`,
  rubber_grey: `float t=smoothstep(.35,.65,texture(nz,vO/2.6).r); diffuseColor.rgb*=1.+.25*t; wR=-.3*t;`,
  print_ink: `float t=smoothstep(.42,.62,texture(nz,vO/7.).g)*(.35+.65*(1.-smoothstep(4.,9.,length(bp-vec2(-6.5,-39.))))); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.55,.49,.37),t*.85);`,
  print_light: `float t=smoothstep(.52,.70,texture(nz,vO/7.).g); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.03),t*.7);`,
};
const wear = (n) => CONSOLE && WEAR[n] ? `{ vec2 bp=vec2(vO.x,-vO.z); ${WEAR[n]} }` : '';
const masks = { metal: target(Math.min(4096, renderer.capabilities.maxTextureSize)), glass: target(2048) }, src = {}, ao = { value: null };
function soil(k = 1) { state.wiped++; copy.uniforms.k.value = k; for (const m in masks) { ['a', 'b', 'c', 'd'].forEach((n, i) => { copy.uniforms[n].value = src[m][i] ?? none; }); masks[m].texture.generateMipmaps = true; full(copy, masks[m]); masks[m].texture.generateMipmaps = false; stale.delete(m); } noFoam(); if (k >= 1) noGel(); else if (k > 0) gel.k.value = 1 - k; renderer.setRenderTarget(null); }

// ── foam (the chronograph's spray): masks of its own, the metal's four channels are taken. A — how thick (0…1), R — when it was sprayed × A, so R / A is the mean time of what lies there:
// the foam swells and turns rusty by its age in the shader, with nothing to redraw while it waits. Times are in seconds of the caller's clock — the page's or the reel's tape — from t0,
// moved along every SPAN seconds: a half float keeps only 11 bits. Made at the first spray, so a watch nobody sprayed costs nothing; no mip levels: foam has no fine detail, and they'd cost time on every stroke.
// The masks say where there is foam for the cloth (rag, below); what the foam looks like is its volume (foam3d.js)
const froth = (n) => new THREE.WebGLRenderTarget(n, n, { type: THREE.HalfFloatType, depthBuffer: false }), SPAN = 120;
const foam = { on: false, t0: 0, rt: RUST ? { metal: froth(2048), glass: froth(1024) } : {}, map: { metal: { value: none }, glass: { value: none } }, now: { value: 0 } };
const blank = FOAM && pass({}, 'void main(){ gl_FragColor=vec4(0.); }', { toneMapped: false });
const shift = FOAM && pass({ d: { value: 0 } }, 'uniform float d; void main(){ gl_FragColor=vec4(d,0.,0.,0.); }', { toneMapped: false, transparent: true, blending: THREE.CustomBlending, blendEquation: THREE.ReverseSubtractEquation, blendSrc: THREE.DstAlphaFactor, blendDst: THREE.OneFactor, blendEquationAlpha: THREE.AddEquation, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });      // R -= d·A
function noFoam() { foam.clear?.(); foam.on = false; for (const n in foam.map) foam.map[n].value = none; }
function foamClock(t) { foam.now.value = t - foam.t0; }                                                  // once a frame: how old the foam is now
function lather(t) {                                                                                      // before a spray: the masks are there, t0 is near
  if (!foam.on) { foam.on = true; foam.t0 = t; for (const n in foam.rt) { full(blank, foam.rt[n]); foam.map[n].value = foam.rt[n].texture; } foam.now.value = 0; }
  else if (t - foam.t0 > SPAN) { const ac = renderer.autoClear; renderer.autoClear = false; shift.uniforms.d.value = t - foam.t0; for (const n in foam.rt) full(shift, foam.rt[n]); renderer.autoClear = ac; foam.shift?.(t - foam.t0); foam.t0 = t; foam.now.value = 0; }      // now — at once: the stroke that follows reads it
}

// ── peroxide gel (the console): spread on yellowed plastic, it bleaches it in BLEACH seconds, where the dirt is off; the cloth wipes it away, the plastic stays light. A mask of its own over the metal's UV map:
// A — how thick the gel is, RGB — how far the plastic under it is bleached, for good. cure() adds to it while the gel lies there, STEP s at a time, by the caller's clock (the page's or the reel's tape):
// the blending multiplies by the A that's already there, so the mask isn't read while it's written. Made at the first stroke. k — fades it all out as the dirt comes back (soil)
const BLEACH = 4.5, STEP = .1, gel = { on: false, at: 0, rt: CONSOLE ? new THREE.WebGLRenderTarget(2048, 2048, { depthBuffer: false }) : null, map: { value: none }, k: { value: 1 }, now: { value: 0 } };
const cured = CONSOLE && pass({ d: { value: 0 }, m: { value: null } }, 'uniform float d; uniform sampler2D m; varying vec2 u; void main(){ vec4 c=texture2D(m,u); gl_FragColor=vec4(vec3(d*(1.-smoothstep(.25,.60,max(max(c.r,c.g*.8),max(c.b,c.a))))),0.); }', { toneMapped: false, transparent: true, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.DstAlphaFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });
function noGel() { gel.on = false; gel.map.value = none; gel.k.value = 1; }
function cure(t) {                                                                                       // once a frame, and before a stroke changes the gel
  gel.now.value = t % 1000; if (!gel.on) return; const d = t - gel.at; if (d >= 0 && d < STEP) return; gel.at = t; if (d < 0) return;
  const ac = renderer.autoClear; renderer.autoClear = false; cured.uniforms.d.value = Math.min(1, d / BLEACH); cured.uniforms.m.value = masks.metal.texture; full(cured, gel.rt); renderer.setRenderTarget(null); renderer.autoClear = ac;
}
// how it looks: clear, wet and thick, a little milky, the plastic shows through and gets lighter; fine bubbles rise in it while it works and are gone when it's done — or when there's dirt under it, so it can't
const GELLY = (fizz) => `float gW=0.; if(ge.a>.02){ float px=length(gPx), l=textureLod(nz,vO/26.,max(1.,log2(px*64./26.))).r, h=smoothstep(.12,1.,ge.a); gW=smoothstep(.26,.52,ge.a+(n2-.5)*.10);
          float w=gW*(.13+.10*(1.-h))${fizz ? '' : '*.35'}; ${fizz ? `float b=textureLod(nz,vO/9.+vec3(0.,gNow*.012,gNow*.004),max(0.,log2(px*64./9.))).g; w+=smoothstep(.66,.76,b)*gW*dK*(1.-smoothstep(.75,1.,ge.r))*.34;` : ''}
          dC=mix(dC,vec3(.50,.74,.82),w); dK*=1.-w; dH=mix(dH,0.,gW*.9)+gW*(.10+.45*h+1.2*l); }`;

// noise — as a precomputed 64³ texture: r — coarse, g — fine; it tiles, mip levels kill the ripple from afar
const nz = { value: (() => {
  const n = 64, d = new Uint8Array(n ** 3 * 2); let a = 7; const rnd = () => { a = a + 0x6d2b79f5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const oct = (m, k, out) => {                        // m³ lattice stretched over 64³
    const g = Float32Array.from({ length: m ** 3 }, rnd), i0 = [], i1 = [], f = []; for (let i = 0; i < n; i++) { const x = i * m / n, q = x - Math.floor(x); i0.push(Math.floor(x)); i1.push((Math.floor(x) + 1) % m); f.push(q * q * (3 - 2 * q)); }
    for (let z = 0, o = 0; z < n; z++) for (let y = 0; y < n; y++) { const A = (i0[z] * m + i0[y]) * m, B = (i0[z] * m + i1[y]) * m, C = (i1[z] * m + i0[y]) * m, D = (i1[z] * m + i1[y]) * m, v = f[y], w = f[z];
      for (let x = 0; x < n; x++, o++) { const p = i0[x], q = i1[x], u = f[x], l = (j) => g[j + p] + (g[j + q] - g[j + p]) * u, e = l(A) * (1 - v) + l(B) * v, h = l(C) * (1 - v) + l(D) * v; out[o] += k * (e + (h - e) * w); } } };
  [[[4, .52], [8, .27], [16, .14], [32, .07]], [[16, .5], [32, .32], [64, .18]]].forEach((o, c) => { const b = new Float32Array(n ** 3); for (const [m, k] of o) oct(m, k, b); for (let i = 0; i < b.length; i++) d[i * 2 + c] = 255 * Math.min(1, Math.max(0, (b[i] - .5) * 1.55 + .5)); });
  const t = new THREE.Data3DTexture(d, n, n, n); t.format = THREE.RGFormat; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.wrapS = t.wrapT = t.wrapR = THREE.RepeatWrapping; t.unpackAlignment = 1; t.needsUpdate = true; return t; })() };
const NZ = 'uniform highp sampler3D nz;';
const NOISE = `
float h3(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float vn(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);
 return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}`;
const BUMP = (h, k = '1.') => `{ vec3 px=dFdx(-vViewPosition),py=dFdy(-vViewPosition); vec3 r1=cross(py,normal),r2=cross(normal,px); float det=dot(px,r1);
  vec3 gr=sign(det)*(dFdx(${h})*r1+dFdy(${h})*r2); normal=normalize(mix(normal,normalize(abs(det)*normal-gr),${k})); }`;

// foam over everything else: white, thick, wet, with bubbles; it swells in the first second, and within 2–3 s the rust under it comes through in spots (soak).
// The colors of the foam's surface (foam3d.js) — TINT: from age, rl (rust under it), pxO (a pixel, mm), B1, B2, b1, b2 (bubbles, noise) to cW, lean and glint.
// bub — bubbles of different sizes packed together: spheres that meet in flat walls. xyz — how the bubble here leans (from its middle to its wall), w — 0 at the wall, 1 inside. big — a few large
// bubbles among them: the same, w — 1 at the rim. Two sizes of the small ones, B1 and B2; all fade where a pixel is as big as a bubble. Inside a bubble the foam is a little darker, its wall is white.
// Light wanders in foam, so its shading hardly sees the bubbles (lean, small); what shows them is a hard glint of the lamp on each (wet, from glint — the full lean). World axes
const FROTH = `vec3 h33(vec3 p){ p=fract(p*vec3(.1031,.1030,.0973)); p+=dot(p,p.yxz+33.33); return fract((p.xxy+p.yxx)*p.zyx); }
  vec4 bub(vec3 p){ vec3 i=floor(p-.5), f=p-i, n=vec3(0.); float a=-9., b=-9.; for(int k=0;k<8;k++){ vec3 o=vec3(k&1,(k>>1)&1,k>>2), h=h33(i+o+50.), q=f-o-.5-(h-.5)*.7; float r=.30+.80*h.x*h.x*h.x, v=r*r-dot(q,q); if(v>a){ b=a; a=v; n=q/r; } else b=max(b,v); } return vec4(n,smoothstep(0.,.34,a-b)); }
  vec4 big(vec3 p){ vec3 i=floor(p-.5), f=p-i; vec4 z=vec4(0.); for(int k=0;k<8;k++){ vec3 o=vec3(k&1,(k>>1)&1,k>>2), h=h33(i+o+90.); if(h.z>.60) continue; vec3 q=f-o-.5-(h.yxz-.5)*.5; float r=.12+.34*h.x, d=length(q)/r; if(d<1.) z=vec4(q/r,smoothstep(.70,.95,d)); } return z; }
  const vec3 LAMP_DIR=vec3(${LAMP.clone().normalize().toArray().map((x) => x.toFixed(4))});
  float wet(vec3 N,vec3 V,vec3 L,vec3 l){ N=normalize(N+l); float s=max(0.,dot(N,normalize(L+V))); return pow(s,220.)*9.+pow(s,36.)*.14+pow(1.-max(0.,dot(N,V)),4.)*.10; }`;
// a bubble layer whose bubbles are smaller than a pixel here (s1, s2, s3 — 0) isn't worked out at all: each one is eight spheres
const TINT = `float pxB=pxO, s1=smoothstep(.24,.07,pxB), s2=smoothstep(.11,.03,pxB), s3=smoothstep(.40,.12,pxB); vec3 bp=vO+vec3(0.,age*.03,0.); vec4 B1=s1>0.?bub(bp/.62):vec4(0.), B2=s2>0.?bub(bp/.23+7.):vec4(0.), B3=s3>0.?big(bp/1.5+3.)*s3:vec4(0.); float in3=step(1e-4,dot(B3.xyz,B3.xyz));
          vec3 glint=mix(B1.xyz*.9*s1+B2.xyz*.5*s2,B3.xyz*1.1,in3), lean=glint*mix(.09,.20,in3); float hole=mix(B1.w*s1*(1.-.25*s2)+B2.w*s2*.25,1.15-1.15*B3.w,in3);
          float spot=rl+(b1.r-.5)*.30+(b2.r-.5)*.14, soak=smoothstep(.09,.30,spot)*smoothstep(.02,.10,rl)*smoothstep(.1,2.2,age+(b2.r-.5)*1.6);
          vec3 cW=mix(vec3(.80,.80,.795),vec3(.40,.41,.42),hole*.78); cW=mix(cW,mix(vec3(.58,.24,.06),vec3(.34,.105,.018),hole),soak*.90);`;
const MATTE = (s) => { s.fragmentShader = s.fragmentShader.replace('#include <lights_fragment_maps>', THREE.ShaderChunk.lights_fragment_maps.replace(/vec3 iblRadiance = getIBLRadiance\([^;]*;/, 'vec3 iblRadiance = vec3(0.);')); };      // dust doesn't reflect the room — skip it

// metal or a layer on the glass: grease — a dull highlight, in crevices — a pale soapy rim and black packed gunk, dust on top
function dirty(mat, mask, glass) {
  mat.onBeforeCompile = (s) => {
    if (glass) MATTE(s); Object.assign(s.uniforms, { dMask: { value: mask }, dAOt: ao, nz, dRo: rust0, ...CONSOLE && !glass && { dGe: gel.map, gK: gel.k, gNow: gel.now } });
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n#ifndef USE_UV1\nattribute vec2 uv1;\n#endif\nvarying vec2 vD; varying vec3 vO;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvD=uv1; vO=' + (CONSOLE || !TARNISH ? 'position' : '(modelMatrix*vec4(position,1.)).xyz') + ';');      // the console's parts move (hands.js): the dirt and the wear stay where they are in the model, which is in mm and lies at zero
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n' + NZ + 'uniform sampler2D dMask,dAOt; varying vec2 vD; varying vec3 vO; float dH,dAO,dSky,dK,dG,dS,dP,dU,dR,dB,wR; vec3 dC;' + (RUST && !glass ? ' uniform sampler2D dRo;' : '') + (CONSOLE && !glass ? ' uniform sampler2D dGe; uniform float gK,gNow;' : ''))
      .replace('#include <map_fragment>', `#include <map_fragment>
        wR=0.; ${CONSOLE && !glass ? 'vec4 ge=texture2D(dGe,vD)*gK; vec3 gPx=fwidth(vO); ' : ''}${wear(mat.name)}
        vec4 dm=texture2D(dMask,vD); vec2 n1=texture(nz,vO/5.3).rg; float n2=texture(nz,vO/29.).r;
        float R=dm.r+(n1.g-.5)*.22*smoothstep(.02,.15,dm.r); dS=smoothstep(.22,.50,R)*smoothstep(.28,.52,n1.r*.6+n2*.4)*${glass ? '.6' : '.88'}; dP=smoothstep(.46,.64,R); dU=${glass ? 'clamp(dm.b*1.08,0.,1.)' : '.95*smoothstep(.07,1.,dm.b+(n1.g-.5)*.12*smoothstep(0.,.2,dm.b))'}; dG=dm.g; dR=0.;${RUST && !glass ? RUSTY : CONSOLE && !glass ? STICKY : TARNISH && !glass ? TARNISHED : ' vec3 cR=vec3(0.); float dRh=0., dPit=0.;'}
        vec3 cS=mix(vec3(.24,.20,.15),vec3(.46,.42,.35),smoothstep(.3,.7,n1.g)), cP=mix(vec3(.010,.008,.006),vec3(.048,.034,.023),smoothstep(.3,.7,n1.r)), cU=mix(vec3(.265,.243,.210),vec3(.315,.292,.256),n2)${glass ? '' : CONSOLE ? '*vec3(.86,.80,.72)' : '*vec3(.60,.585,.56)'};
        ${TARNISH ? 'cS=mix(vec3(.15,.30,.22),vec3(.34,.53,.41),smoothstep(.3,.7,n1.g)); cP=mix(vec3(.022,.030,.020),vec3(.060,.068,.040),smoothstep(.3,.7,n1.r));' : ''}      // the compass: verdigris round its crevices, green-black grime packed in them
        dH=dP*(.03+.05*n1.g)+dS*.02*n1.g+dU*.035*n1.g+dR*dRh;
        ${glass ? `float aG=dG*${TARNISH ? '.42' : '.20'}, a=1.-(1.-aG)*(1.-dS)*(1.-dP)*(1.-dU); vec3 c=vec3(.60,.58,.54)*aG; c=mix(c,cS,dS); c=mix(c,cP,dP); c=mix(c,cU,dU); diffuseColor=vec4(c/max(a,1e-4),a);`
          : `float gd=smoothstep(.5,1.,dG)*.60; dAO=texture2D(dAOt,vD).r; dSky=1.;${CONSOLE ? ROOFED : ''} dC=mix(mix(mix(mix(vec3(.105,.082,.058)*gd,cR,dR*(1.-gd*.4)),cS,dS),cP,dP),cU,dU); dK=(1.-gd)*(1.-dR)*(1.-dS)*(1.-dP)*(1.-dU); diffuseColor.rgb*=mix(vec3(1.),${CONSOLE ? 'vec3(.76,.70,.58)' : 'vec3(.56,.53,.475)'},smoothstep(0.,.70,dG))*(1.-.07*dPit);${TARNISH ? ' diffuseColor.rgb*=mix(vec3(1.),cT,dT);' : ''}`}${CONSOLE && !glass ? GELLY(mat.name === 'shell_plastic') : ''}`)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n' + (glass ? 'roughnessFactor=1.;' : `${CONSOLE ? 'roughnessFactor=clamp(roughnessFactor+wR,.06,1.); ' : ''}roughnessFactor=mix(mix(mix(mix(mix(min(1.,roughnessFactor+.08*dPit),${CONSOLE ? 'min(roughnessFactor,.2)' : 'max(roughnessFactor,.34)'},smoothstep(0.,.6,dG)),${CONSOLE ? 'mix(.16,.92,dB)' : '.88'},dR),.9,dS),.5,dP),1.,dU*dU);` + (CONSOLE ? 'roughnessFactor=mix(roughnessFactor,.09,gW);' : '') + (TARNISH ? 'roughnessFactor=mix(roughnessFactor,.46,dT*.8);' : '')))
      .replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\n' + (glass ? '' : (CONSOLE ? 'material.diffuseContribution=dC+material.diffuseContribution*dK; material.metalness*=dK;' : 'material.diffuseContribution=dC; material.metalness=dK;') + ' material.specularColor*=.5; material.specularColorBlended=mix(vec3(.02)*(1.-dU),material.specularColorBlended,dK); material.specularF90=mix(.3*(1.-dU),1.,dK);' + (CONSOLE ? ' material.specularColorBlended=mix(material.specularColorBlended,vec3(.05),gW); material.specularF90=mix(material.specularF90,1.,gW);' : '')))
      .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + BUMP('dH', CONSOLE && !glass ? 'max(gW,smoothstep(.1,.6,max(max(dP,dR),max(dS,dU))))' : 'smoothstep(.1,.6,max(max(dP,dR),max(dS,dU)))') + (CONSOLE && !glass ? ` if(gW>0.) totalEmissiveRadiance+=gW*pow(max(0.,dot(normal,normalize(normalize(vViewPosition)+mat3(viewMatrix)*vec3(${LAMP.clone().normalize().toArray().map((x) => x.toFixed(4))})))),160.)*.55;` : ''))
      .replace('#include <aomap_fragment>', glass ? '' : `{ float ao=mix(1.,dAO,.9)*dSky; reflectedLight.indirectDiffuse*=ao;
          float sa=clamp(pow(max(dot(normal,normalize(vViewPosition)),0.)+ao,exp2(-16.*material.roughness-1.))-1.+ao,0.,1.); reflectedLight.indirectSpecular*=mix(ao,sa,.5); }`);
  };
  if (CONSOLE && WEAR[mat.name]) mat.customProgramCacheKey = () => 'worn ' + mat.name;      // three.js shares a program between materials whose onBeforeCompile reads the same: without a key of its own each would get the first one's wear, or none
  return mat;
}

// tools: r — radius, mm; m — how much it removes per 1/60 s (crevice gunk, grease, dust, the fourth layer: rust, tarnish or sticky residue); lines — streaks along the stroke
const TOOLS = {
  brush: { name: 'Brush', r: 4.6, m: [0, 0, .13, .016], lines: 5, text: 'Sweeps away dust.' },
  cloth: { name: 'Cloth', r: 5.5, m: [0, .085, .012, .06], lines: 1.3, text: 'Wipes off grease and fingerprints. Takes a few passes.' },
  pick: { name: 'Toothpick', r: 1.7, m: [.17, .03, .10, .07], lines: 0, text: 'Cleans out the gaps between the links and around the crystal.' },
  pen: { name: 'Fiberglass pen', r: 1.9, m: [.03, .02, .05, .055], lines: 9, text: 'Scratches off rust. Thick rust takes a few passes.' },
  polish: { name: 'Polish', r: 4.2, m: [0, .03, .02, .06], lines: 2, text: 'Rubs the tarnish off the brass. Dark spots take a few passes.' },      // the compass's brass polish on a soft cloth
  spray: { name: 'Foam spray', r: 6, foam: .2, text: 'Lays foam on the rust. Then wipe it off with the cloth: the rust comes off with it.' },      // foam — how much it lays per 1/60 s; it cleans nothing itself
  swab: { name: 'Alcohol swab', r: 2.6, m: [.03, .05, .03, .075], lines: 3, sel: [1, 0], text: 'Dissolves sticky residue: old sticker glue and dried soda. Takes a few passes.' },
  vinegar: { name: 'Vinegar swab', r: 2.2, m: [.03, .03, .03, .07], lines: 3, sel: [0, 1], text: 'Dissolves the crust where the cells leaked in the battery bay. Takes a few passes.' },
  gel: { name: 'Peroxide gel', r: 6.5, gel: .2, text: 'Takes the yellow off clean plastic: spread it, wait till it stops fizzing, wipe it off with the cloth.' },      // gel — how much it lays per 1/60 s
};      // sel — how much of the fourth layer it takes outside the console's battery bay and in it: the sticky residue is the alcohol's, the crust the vinegar's
if (!TARNISH) delete TOOLS.polish;
if (TARNISH) { TOOLS.brush.m[3] = 0; TOOLS.cloth.m[3] = .004; TOOLS.pick.m[3] = .01; TOOLS.cloth.text = 'Wipes off grease, fingerprints and the fog on the glass. Takes a few passes.'; TOOLS.pick.text = 'Digs verdigris and grime out of the engraving, the hinge and the knurling, and from under the glass.'; }      // on the compass the fourth layer is tarnish: the polish takes it
if (!CONSOLE) { delete TOOLS.swab; delete TOOLS.vinegar; delete TOOLS.gel; }
else Object.assign(TOOLS, { brush: { ...TOOLS.brush, m: [0, 0, .13, 0], text: 'Sweeps away dust, out of the speaker grille too.' }, cloth: { ...TOOLS.cloth, m: [0, .085, .012, .006], text: 'Wipes fingerprints and smudges off the screen and the plastic. Takes a few passes.' },
  pick: { ...TOOLS.pick, m: [.17, .03, .10, .02], text: 'Digs the grime out of the gaps around the d-pad, the buttons and the screen.' } });      // the console's fourth layer is sticky residue: the swab's, the toothpick scrapes at it a little, the cloth hardly
if (RUST) { TOOLS.brush.m[3] = TOOLS.cloth.m[3] = 0; TOOLS.pick.m[3] = .008; TOOLS.cloth.text = 'Wipes off grease and fingerprints in a few passes, foam and the rust under it in one.'; } else delete TOOLS.pen;
if (!FOAM) delete TOOLS.spray;      // on the chronograph the fourth layer is rust: the pen takes it, the toothpick a little, the cloth only from under foam
state.tool = Object.keys(TOOLS)[0];
document.getElementById('tools').append(...Object.keys(TOOLS).map((k, i) => Object.assign(document.createElement('button'), { textContent: TOOLS[k].name, title: i + 1 })).map((b, i) => { b.dataset.tool = Object.keys(TOOLS)[i]; return b; }));      // a click picks the tool — input.js
// draw the part by its UV map straight into the mask, strength — by distance to the stroke in mm
const brush = new THREE.ShaderMaterial({ side: THREE.DoubleSide, depthTest: false, depthWrite: false, transparent: true,
  blending: THREE.CustomBlending, blendEquation: THREE.ReverseSubtractEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor,
  uniforms: { nz, p: { value: new THREE.Vector3() }, q: { value: new THREE.Vector3() }, r: { value: 3.4 }, o: { value: new THREE.Vector2() }, m: { value: new THREE.Vector4() }, side: { value: new THREE.Vector4() }, sel: { value: new THREE.Vector2(1, 1) } },
  vertexShader: 'attribute vec2 uv1; uniform vec2 o; varying vec3 w; void main(){w=(modelMatrix*vec4(position,1.)).xyz;gl_Position=vec4(uv1*2.-1.+o,0.,1.);}',
  fragmentShader: `${NZ} uniform vec3 p,q; uniform vec4 side,m; uniform vec2 sel; uniform float r; varying vec3 w;
    void main(){vec3 d=q-p; float t=clamp(dot(w-p,d)/max(dot(d,d),1e-6),0.,1.), l=distance(w,p+d*t); if(l>=r) discard;
    float s=1.-smoothstep(r*.45,r,l), n=texture(nz,w/4.1).g; if(side.w>0.) n=mix(n,texture(nz,vec3(dot(w,side.xyz)*side.w/13.,.37,.61)).g,.75); gl_FragColor=m*s*(.35+1.3*n)${CONSOLE ? `*vec4(1.,1.,1.,${BAY('w')}?sel.y:sel.x)` : ''}; }` });
// the cloth where there is foam takes all the grease, dust and rust under it at once, over a swath nearly as wide as the tool. Rust stays in the crevices (the baked occlusion) and around the crown: that's the pen's work.
// CROWN — its axis and how far around it, mm
const SWATH = 'float sw=1.-smoothstep(r*.84,r,l);', CROWN = 'vec3(clamp(w.x,17.5,25.),-.6,0.)', CROWN_R = [3.6, 4.8];
const rag = FOAM && (() => { const m = brush.clone(); m.uniforms.nz = nz; for (const k of ['p', 'q', 'r', 'o', 'm', 'side', 'sel']) m.uniforms[k] = brush.uniforms[k]; Object.assign(m.uniforms, { fo: { value: none }, ao: { value: none }, rusts: { value: 0 } });
  m.vertexShader = m.vertexShader.replace('varying vec3 w;', 'varying vec3 w; varying vec2 u;').replace('void main(){', 'void main(){u=uv1;');
  m.fragmentShader = m.fragmentShader.replace('varying vec3 w;', 'varying vec3 w; varying vec2 u; uniform sampler2D fo,ao; uniform float rusts;').replace(/\}$/, `${SWATH}
    float f=smoothstep(.03,.14,texture2D(fo,u).a)*min(1.,sw*2.5), open=rusts*smoothstep(.30,.62,texture2D(ao,u).r)*smoothstep(${CROWN_R.map((x) => x.toFixed(1))},distance(w,${CROWN})); gl_FragColor=max(gl_FragColor,f*vec4(0.,1.,1.,open)); }`); return m; })();
// the foam itself: laid where the surface faces the player (eye); taken off by any other tool — only the cloth cleans with it, the rest just plow through. Both blend as "over": A — how much, R — the time × A
const lay = (FOAM || CONSOLE) && new THREE.ShaderMaterial({ side: THREE.DoubleSide, depthTest: false, depthWrite: false, transparent: true, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendEquationAlpha: THREE.AddEquation, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor,
  uniforms: { nz, p: brush.uniforms.p, q: brush.uniforms.q, r: brush.uniforms.r, o: brush.uniforms.o, eye: { value: new THREE.Vector3() }, k: { value: 0 }, t: { value: 0 } },      // k — how much to lay; 0 — take off
  vertexShader: 'attribute vec2 uv1; uniform vec2 o; varying vec3 w,N; void main(){w=(modelMatrix*vec4(position,1.)).xyz;N=mat3(modelMatrix)*normal;gl_Position=vec4(uv1*2.-1.+o,0.,1.);}',
  fragmentShader: `${NZ} uniform vec3 p,q,eye; uniform float r,k,t; varying vec3 w,N;
    void main(){vec3 d=q-p; float g=clamp(dot(w-p,d)/max(dot(d,d),1e-6),0.,1.), l=distance(w,p+d*g); if(l>=r) discard; if(k<=0.){ ${SWATH} gl_FragColor=vec4(0.,0.,0.,sw); return; }
    vec2 n=texture(nz,w/3.7+t*.31).rg; float a=min(1.,k*(1.-smoothstep(r*.45,r*.95,l))*smoothstep(-.05,.35,dot(normalize(N),normalize(eye-w)))*(.55+.9*n.r)); gl_FragColor=vec4(t*a,0.,0.,a); }` });
if (CONSOLE) { lay.blendSrc = THREE.ZeroFactor; lay.blendDst = THREE.OneFactor; }      // the gel goes through the same shader: only its A changes, the bleached plastic in RGB stays
const BS = new THREE.Scene(); let jit = 0;
const proxies = { metal: [], glass: [] }, along = new THREE.Vector3(1, 0, 0), UP = new THREE.Vector3(0, 1, 0), tmp = new THREE.Vector3();
// a stroke a → b with the tool T; k — its strength, in 1/60 s; t — when, s, and eye — from where (the spray needs both: the page's clock and camera, or the tape's)
function scrub(a, b, T = TOOLS[state.tool].m || TOOLS[state.tool].foam || TOOLS[state.tool].gel ? TOOLS[state.tool] : TOOLS.brush, k = 1, t = performance.now() / 1000, eye = camera.position) {
  if (T.foam) return foamStroke(a, b, T, k, t, eye); if (T.gel) return gelStroke(a, b, T, k, t, eye);
  const wet = foam.on && T === TOOLS.cloth, mat = wet ? rag : brush, U = brush.uniforms, len = a.distanceTo(b); state.wiped++; U.p.value.copy(a); U.q.value.copy(b); U.r.value = T.r; U.m.value.fromArray(T.m).multiplyScalar(k); U.sel.value.fromArray(T.sel ?? [1, 1]);
  if (len > .05) along.copy(b).sub(a).setY(0).normalize(); tmp.copy(along).cross(UP); U.side.value.set(tmp.x, tmp.y, tmp.z, T.lines);
  const ac = renderer.autoClear; renderer.autoClear = false;
  for (const n in masks) {
    BS.clear(); for (const o of proxies[n]) if (!o.off && Math.min(o.ball.center.distanceTo(a), o.ball.center.distanceTo(b)) < o.ball.radius + T.r + len) BS.add(o); if (!BS.children.length) continue; BS.overrideMaterial = mat;      // off — under the compass's shut glass (door.js)
    if (wet) { rag.uniforms.fo.value = foam.map[n].value; rag.uniforms.ao.value = ao.value; rag.uniforms.rusts.value = +(n === 'metal'); }
    for (let i = 0; i < 2; i++, jit++) {               // shift by a pixel or two — so the edges of UV islands get wiped too; mip levels — once
      const f = jit * 2.399, e = (jit % 4) * .9 * 2 / masks[n].width; U.o.value.set(Math.cos(f) * e, Math.sin(f) * e); masks[n].texture.generateMipmaps = false;
      renderer.setRenderTarget(masks[n]); renderer.render(BS, FC);
    }
    stale.add(n);                                       // the mip levels — later, mips()
  }
  renderer.setRenderTarget(null); renderer.autoClear = ac; if (foam.on) foamStroke(a, b, T, 0, t, eye); if (gel.on) gelStroke(a, b, T, 0, t, eye);
}
// mip levels of the masks after strokes: remaking them reads the whole mask (4096² — 64 MB) — on a phone that costs more than the stroke itself, every frame of it.
// So while the pointer is down they're remade at most every MIP_MS (from afar the cleaned spot shows up that much later; up close the frame reads level 0), and at once when it's up.
// Once a frame, before the scene is drawn; every — remake now if stale (the reel: once per recorded frame, not once per stroke of the tape)
const stale = new Set(), MIP_MS = 150, EMPTY = new THREE.Scene(); let mipAt = -1e9;
function mips(t, every) {
  if (!stale.size || !every && t - mipAt < MIP_MS && t >= mipAt) return; mipAt = t; const ac = renderer.autoClear; renderer.autoClear = false;
  for (const n of stale) { masks[n].texture.generateMipmaps = true; renderer.setRenderTarget(masks[n]); renderer.render(EMPTY, FC); masks[n].texture.generateMipmaps = false; }      // an empty render: three.js remakes a target's mip levels after every render into it
  stale.clear(); renderer.setRenderTarget(null); renderer.autoClear = ac;
}
function foamStroke(a, b, T, k, t, eye) {                                                                // foam laid (the spray, k > 0) or taken off (k = 0, any other tool)
  if (k) lather(t); if (k) foam.spray?.(a, b, T.r, k, eye); else foam.wipe?.(a, b, T.r, eye); const U = lay.uniforms, len = a.distanceTo(b); state.wiped++; U.p.value.copy(a); U.q.value.copy(b); U.r.value = T.r; U.k.value = k && 1 - (1 - T.foam) ** k; U.t.value = t - foam.t0; U.eye.value.copy(eye); lay.blendSrcAlpha = k ? THREE.OneFactor : THREE.ZeroFactor;
  const ac = renderer.autoClear; renderer.autoClear = false;
  for (const n in foam.rt) {
    BS.clear(); for (const o of proxies[n]) if (Math.min(o.ball.center.distanceTo(a), o.ball.center.distanceTo(b)) < o.ball.radius + T.r + len) BS.add(o); if (!BS.children.length) continue; BS.overrideMaterial = lay;
    for (let i = 0; i < 2; i++, jit++) { const f = jit * 2.399, e = (jit % 4) * .45 * 2 / foam.rt[n].width; U.o.value.set(Math.cos(f) * e, Math.sin(f) * e); renderer.setRenderTarget(foam.rt[n]); renderer.render(BS, FC); }      // the shift — as in scrub, half of it: these masks are coarser, the islands' margins are narrower in their pixels
  }
  renderer.setRenderTarget(null); renderer.autoClear = ac;
}
function gelStroke(a, b, T, k, t, eye) {                                                                 // gel laid (k > 0) or taken off (k = 0, any other tool)
  const ac = renderer.autoClear;
  if (!gel.on) { gel.on = true; gel.at = t; renderer.autoClear = false; const c = renderer.getClearColor(new THREE.Color()), ca = renderer.getClearAlpha(); renderer.setClearColor(0, 0); renderer.setRenderTarget(gel.rt); renderer.clear(); renderer.setClearColor(c, ca); gel.map.value = gel.rt.texture; }
  else cure(t);
  const U = lay.uniforms, len = a.distanceTo(b); U.p.value.copy(a); U.q.value.copy(b); U.r.value = T.r; U.k.value = k && 1 - (1 - T.gel) ** k; U.t.value = 0; U.eye.value.copy(eye); lay.blendSrcAlpha = k ? THREE.OneFactor : THREE.ZeroFactor;
  BS.clear(); for (const o of proxies.metal) if (Math.min(o.ball.center.distanceTo(a), o.ball.center.distanceTo(b)) < o.ball.radius + T.r + len) BS.add(o); BS.overrideMaterial = lay; renderer.autoClear = false;
  if (BS.children.length) for (let i = 0; i < 2; i++, jit++) { const f = jit * 2.399, e = (jit % 4) * .45 * 2 / gel.rt.width; U.o.value.set(Math.cos(f) * e, Math.sin(f) * e); renderer.setRenderTarget(gel.rt); renderer.render(BS, FC); }
  renderer.setRenderTarget(null); renderer.autoClear = ac;
}

// a puff of dust under the tool (input.js, reel.js), drifting away (drift, once a frame — main.js)
const rnd = (a, b) => a + Math.random() * (b - a), DUST = new THREE.Vector3(.30, .2625, .21), MIST = new THREE.Vector3(.80, .79, .77);                       // what hangs in the air after a stroke: dust under the brush, mist at the spray
const smoke = (() => {
  const n = 140, p = new Float32Array(n * 3), a = new Float32Array(n * 2), g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('a', new THREE.BufferAttribute(a, 2));
  const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, toneMapped: false, uniforms: { px: { value: 1 }, c: { value: DUST } }, vertexShader: 'attribute vec2 a; uniform float px; varying float k; void main(){ vec4 q=viewMatrix*vec4(position,1.); gl_Position=a.y>0.?projectionMatrix*q:vec4(2.,2.,2.,1.); gl_PointSize=a.x*px/-q.z; k=a.y; }',
    fragmentShader: 'varying float k; uniform vec3 c; void main(){ float l=length(gl_PointCoord-.5)*2.; gl_FragColor=vec4(c/(1.+c*.5),k*pow(max(0.,1.-l),1.6)); }' });
  const o = new THREE.Points(g, m); o.frustumCulled = false; o.visible = false; o.renderOrder = 5; scene.add(o); return { o, m, p, a, n, v: Array.from({ length: n }, () => ({ t: 0 })), i: 0 };
})();
function puff(p, n, r, c = DUST) { smoke.m.uniforms.c.value = c; for (let k = 0; k < n; k++) { const i = smoke.i = (smoke.i + 1) % smoke.n, v = smoke.v[i]; v.t = v.T = rnd(.5, 1.3); v.x = rnd(-7, 7); v.y = rnd(2, 10); v.z = rnd(-7, 7); v.r = rnd(1.5, 4); smoke.p.set([p.x + rnd(-r, r), p.y + .3, p.z + rnd(-r, r)], i * 3); } smoke.o.visible = true; }
function drift(dt) {
  if (!smoke.o.visible) return; let live = false;
  smoke.v.forEach((v, i) => { if (v.t <= 0) { smoke.a[i * 2 + 1] = 0; return; } live = true; v.t -= dt; const e = Math.exp(-dt * 2.2); v.x *= e; v.y *= e; v.z *= e; smoke.p[i * 3] += v.x * dt; smoke.p[i * 3 + 1] += v.y * dt; smoke.p[i * 3 + 2] += v.z * dt; const k = Math.max(0, v.t / v.T); smoke.a[i * 2] = v.r * (1.8 - k); smoke.a[i * 2 + 1] = .13 * k * Math.min(1, (1 - k) * 8); });
  smoke.o.geometry.attributes.position.needsUpdate = smoke.o.geometry.attributes.a.needsUpdate = true; smoke.o.visible = live;
}


export { gel, cure, masks, foam, foamClock, noFoam, src, ao, rust0, soil, nz, NZ, NOISE, BUMP, FROTH, TINT, dirty, TOOLS, brush, proxies, along, scrub, mips, smoke, puff, MIST, drift };
