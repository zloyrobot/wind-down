// Lens: quality options from the URL and the shadow map size, then the output — temporal antialiasing, depth of field by tiles, half-res blur, glow, the final tone pass; fit() rebuilds the render targets.
import * as THREE from 'three';
import { renderer, camera } from './stage.js';
import { pass, full } from './passes.js';
import { sun } from './models.js';
import { RIM, TOP, BEAM, beamU } from './air.js';

// ── output: lens-like depth of field, a light glow, tone
// quality: how many times denser than page pixels to render the frame (r), the shadow map (sh) and how many times a second
// to update it up close (hz). Default: r — the screen's, but at most 1.25; 512; 30. Toggle — tap on fps, the choice goes into the URL (?r=1.5&sh=1024&hz=30)
const QP = new URLSearchParams(location.search), DPR = Math.round(devicePixelRatio * 100) / 100, SH_R = sun.shadow.radius / sun.shadow.mapSize.x;      // shadow blur is in map texels: a smaller map — proportionally smaller
const R_OPT = [...new Set([1, 1.25, 1.5, 2, Math.min(DPR, 1.25), Math.min(DPR, 1.5), Math.min(DPR, 2), DPR])].filter((x) => x >= 1 && x <= Math.max(2, DPR)).sort((a, b) => a - b), SH_OPT = [512, 1024, 2048], HZ_OPT = [30, 60], AA_OPT = ['off', 'taa', '2', '4'];
const qArg = (k, ok, d) => { const v = parseFloat(QP.get(k)); return ok.includes(v) ? v : d; };
// aa — antialiasing: taa — temporal (below), 2 and 4 — samples per pixel for the edges (MSAA: on a phone it costs a third of the frame, and highlights on
// edges thinner than a pixel still ripple — it doesn't help inside a pixel), off; ?aa=0 — off too
const AA_ARG = QP.get('aa') === '0' ? 'off' : QP.get('aa');
const Q = { r: qArg('r', R_OPT, Math.min(DPR, 1.25)), aa: AA_OPT.includes(AA_ARG) ? AA_ARG : 'taa', sh: qArg('sh', SH_OPT, 512), hz: qArg('hz', HZ_OPT, 30) };
function shadowSize() { sun.shadow.mapSize.set(Q.sh, Q.sh); sun.shadow.radius = SH_R * Q.sh; sun.shadow.needsUpdate = true; }      // three.js itself recreates the map and its blur copy at the new size
shadowSize(); let rt, rb, rh, rg, tA, tB, tC;
const LENS = { z: { value: null }, f: { value: 180 }, k: { value: 0 }, nf: { value: new THREE.Vector2(camera.near, camera.far) }, mx: { value: 16 }, px: { value: new THREE.Vector2() } };
const LENS_GLSL = `uniform sampler2D t,z; uniform vec2 px,nf; uniform float f,k,mx; varying vec2 u;
  float dist(vec2 p){float d=texture2D(z,p).r*2.-1.; return 2.*nf.x*nf.y/(nf.y+nf.x-d*(nf.y-nf.x));}
  float coc(float d){return min(k*abs(d-f)/d,mx);}
  vec3 open(vec3 c){ c=min(c,vec3(1.85)); return c/(1.-c*.5); }
  float ign(){ return fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))); }`;
// how blurred it is around: 16×16 px tiles — the largest blur in front of the focus plane (r) and behind it (g), including neighbors. Pixels beyond this radius would add nothing — so we don't sample them
const TILE = 16, tileA = pass({ ...LENS }, LENS_GLSL + `
  void main(){ ivec2 o=ivec2(gl_FragCoord.xy)*4, m=textureSize(z,0)-1; vec2 r=vec2(0.); for(int i=0;i<16;i++){ float d=texelFetch(z,min(o+ivec2(i&3,i>>2),m),0).r*2.-1.; d=2.*nf.x*nf.y/(nf.y+nf.x-d*(nf.y-nf.x)); float w=coc(d); r=max(r,d<f?vec2(w,0.):vec2(0.,w)); } gl_FragColor=vec4(r,0.,1.); }`, { toneMapped: false });
const tileB = pass({ a: { value: null } }, `uniform sampler2D a; void main(){ ivec2 o=ivec2(gl_FragCoord.xy)*4, m=textureSize(a,0)-1; vec2 r=vec2(0.); for(int i=0;i<16;i++) r=max(r,texelFetch(a,min(o+ivec2(i&3,i>>2),m),0).rg); gl_FragColor=vec4(r,0.,1.); }`, { toneMapped: false });
const tileC = pass({ a: { value: null }, mx: LENS.mx }, `uniform sampler2D a; uniform float mx; void main(){ ivec2 o=ivec2(gl_FragCoord.xy), m=textureSize(a,0)-1; vec2 r=vec2(0.); int n=int(ceil(mx/${TILE}.))+1;
    for(int y=-n;y<=n;y++) for(int x=-n;x<=n;x++){ vec2 v=texelFetch(a,clamp(o+ivec2(x,y),ivec2(0),m),0).rg; float l=length(max(abs(vec2(x,y))-1.,0.))*${TILE}.-1.; r=max(r,v*step(vec2(l),v)); } gl_FragColor=vec4(r,0.,1.); }`, { toneMapped: false });
const TILES = `uniform sampler2D tl; vec2 around(){ return texelFetch(tl,ivec2(u*vec2(textureSize(z,0)))/${TILE},0).rg; }`, tl_ = { value: null };
// large blur — at half resolution: there's no fine detail there anyway, and four times fewer pixels; alpha — how blurred it is here, in full-frame px
const blur = pass({ t: { value: null }, tl: tl_, ...LENS }, LENS_GLSL + TILES + `
  void main(){ float q1=k*f*(nf.y-nf.x)/(nf.x*nf.y), q0=k*(1.-f/nf.x), cz=texture2D(z,u).r, cs=min(abs(q0+q1*cz),mx);            // blur is linear in the depth-buffer value — no divisions
    vec3 A0=min(texture2D(t,u).rgb,vec3(1.85)), A=open(A0); float wm=cs, n=1., r=1., st=mx*mx/160.; vec2 T=around(), v=vec2(1.,0.); float R=min(mx,max(T.r,min(T.g,cs*2.))+.6);
    for(int i=0;i<167;i++){ if(r>R) break; vec2 p=u+v*px*r; v=mat2(-.73736670,.67549268,-.67549268,-.73736670)*v; float d=texture2D(z,p).r, w=min(abs(q0+q1*d),mx); vec3 s0=min(textureLod(t,p,clamp(log2(w*.45),0.,2.)).rgb,vec3(1.85)); if(d>cz) w=min(w,cs*2.);
      float h=smoothstep(r-.5,r+.5,w); n+=1.; float e=h/n; A+=(open(s0)-A)*e; A0+=(s0-A0)*e; wm=max(wm,w*h); r+=min(st/r,.35+.12*r); }                // denser samples near the center: otherwise a small blur doubles thin lines
    A=mix(open(A0),A,smoothstep(2.,7.,wm));                                          // at sharp edges we average compressed brightness, in the blur — the real one: highlights stay round discs
    gl_FragColor=vec4(A/(1.+A*.5),wm); }`, { toneMapped: false });
const dof = pass({ t: { value: null }, b: { value: null }, tl: tl_, hs: { value: new THREE.Vector2() }, ...LENS, ...beamU, cam: { value: new THREE.Vector3() }, iv: { value: new THREE.Matrix4() }, air: { value: .00034 } }, LENS_GLSL + TILES + BEAM + `
  uniform sampler2D b; uniform vec2 hs; uniform float air; uniform vec3 cam; uniform mat4 iv;
  const vec2 RING[8]=vec2[8](vec2(1,0),vec2(.70710,.70711),vec2(0,1),vec2(-.70711,.70710),vec2(-1,0),vec2(-.70710,-.70711),vec2(0,-1),vec2(.70711,-.70710));
  vec2 cone(vec2 s,float k,float g,float D,float E,float G,float b0,float vv){ k*=k; float a=D*D-k, b=E*D+k*b0, c=E*E-k*vv; if(abs(a)<1e-6) a=1e-6; float q=b*b-a*c; if(q<=0.) return vec2(0.); q=-b-(b<0.?-sqrt(q):sqrt(q)); float t0=min(q/a,c/q), t1=max(q/a,c/q);
    if(a<0.){ s=vec2(max(s.x,t0),min(s.y,t1)); if(E+D*(s.x+s.y)*.5<0.) return vec2(0.); } else if(D>0.) s.x=max(s.x,t1); else s.y=min(s.y,t0);
    g=(g-G)/D; if(D>0.) s.x=max(s.x,g); else s.y=min(s.y,g); return s; }
  float edge(vec3 o,vec3 w,float a,float b){ float m=(a+b)*.5, h=(b-a)*.3872983; return (b-a)*(beam(o+w*m)*.4444444+(beam(o+w*(m-h))+beam(o+w*(m+h)))*.2777778); }
  void main(){ float q1=k*f*(nf.y-nf.x)/(nf.x*nf.y), q0=k*(1.-f/nf.x), cz=texture2D(z,u).r, cd=dist(u), cs=min(abs(q0+q1*cz),mx); vec3 c, m0=min(textureLod(t,u,0.).rgb,vec3(1.85)); float k0=1.; vec2 T=around(); vec4 s=vec4(0.);
    if(max(T.r,T.g)>1.35){ vec2 q0=floor(u*hs-.5), fr=u*hs-.5-q0; float sw=0.;                        // half-res frame — from pixels of the same depth, otherwise a sharp edge
      // outlines the blurred background. Only where this pixel or that one is sharp: between two blurred ones, picking by depth makes the edge sharp again, in steps of the half-res pixels
      for(int j=0;j<4;j++){ vec2 o=vec2(float(j&1),float(j>>1)), p=(q0+o+.5)/hs, g=mix(1.-fr,fr,o); vec4 v=texture2D(b,p); float d=dist(p), w=g.x*g.y*(exp(-abs(d-cd)/cd*60.*(1.-smoothstep(1.5,4.,min(cs,v.a))))+.002)+1e-5; s+=v*w; sw+=w; }
      s/=sw; }
    float m=smoothstep(1.4,3.6,s.a);
    if(m<1.&&max(T.r,min(T.g,cs*2.))>.35) for(int i=0;i<8;i++){ vec2 p=u+RING[i]*px; float d=texture2D(z,p).r, w=min(abs(q0+q1*d),mx); if(d>cz) w=min(w,cs*2.); float h=smoothstep(.4,2.2,w)*.8; m0+=min(textureLod(t,p,0.).rgb,vec3(1.85))*h; k0+=h; }     // slight defocus: an even ring of 8 samples, no random rotation — the edge stays smooth
    c=mix(open(m0/k0),open(s.rgb),m);
    vec4 e=iv*vec4(u*2.-1.,1.,1.); vec3 w=e.xyz/e.w-cam; float dz=length(w)/nf.y;                        // light scattered by the air along the view ray
    w=normalize(w); vec3 v0=cam-bB; float b0=-dot(v0,w), s0=max(0.,b0-520.), s1=min(cd*dz,b0+520.), D=-dot(w,bA), E=-dot(v0,bA), G=dot(bL-cam,bA), vv=dot(v0,v0); if(abs(D)<1e-6) D=-1e-6;
    vec2 S=cone(vec2(s0,s1),.655,${(RIM - 3).toFixed(1)},D,E,G,b0,vv); s0=S.x; s1=S.y;      // the ray segment inside the light cone: we integrate only that
    if(s1>s0){ float q=0.;
      if(min(cam.y+w.y*s0,cam.y+w.y*s1)<${(TOP - 1).toFixed(1)}){ float h=(s1-s0)/12., a0=ign(); for(int i=0;i<12;i++) q+=beam(cam+w*(s0+h*(float(i)+a0))); q*=h; }      // dips below the tabletop — its shadow is there: sample by points
      else { vec2 C=cone(S,.745,${(RIM + 3).toFixed(1)},D,E,G,b0,vv); float r=sqrt(max(vv-b0*b0,1.)); if(C.y>C.x) q=25000./r*(atan((C.y-b0)/r)-atan((C.x-b0)/r)); else C=vec2((s0+s1)*.5);      // cone middle — by the exact formula, soft edges — three samples each
        if(C.x-s0>.01) q+=edge(cam,w,s0,C.x); if(s1-C.y>.01) q+=edge(cam,w,C.y,s1); }
      c+=vec3(1.,.82,.58)*q*air; }
    gl_FragColor=vec4(c,1.); }`, { toneMapped: false });
// ── temporal antialiasing. Every frame the camera shifts by a fraction of a pixel (Halton 2, 3 — 8 positions), and the frame is
// blended with the history: the previous result, taken where this pixel was a frame ago (by depth and both frames' cameras; the closest depth around — so edges
// in front go along). What the history says must fit the neighborhood of this frame (YCoCg: mean ± 1.25 σ over 3×3) — otherwise it's clipped: so moving things
// (hands, balance, the brush revealing metal) don't leave trails. History read by Catmull-Rom — bilinear would soften the frame a little more every frame.
// The colors are in the compressed brightness of the intermediate frame (stage.js) — a highlight doesn't outweigh everything around. Depth of field reads the result;
// its depth is the shifted frame's (half a pixel at most). Dust motes are drawn after depth of field — not in the history
const taa = pass({ t: { value: null }, h: { value: null }, z: { value: null }, rp: { value: new THREE.Matrix4() }, a: { value: 1 } }, `uniform sampler2D t,h,z; uniform mat4 rp; uniform float a; varying vec2 u;
  vec3 yc(vec3 c){ return vec3(.25*c.r+.5*c.g+.25*c.b, .5*c.r-.5*c.b, -.25*c.r+.5*c.g-.25*c.b); }
  vec3 rgb(vec3 c){ return vec3(c.x+c.y-c.z, c.x+c.z, c.x-c.y-c.z); }
  vec3 cr(vec2 q, vec2 sz){ vec2 p=q*sz, c=floor(p-.5)+.5, f=p-c, w0=f*(-.5+f*(1.-.5*f)), w1=1.+f*f*(-2.5+1.5*f), w2=f*(.5+f*(2.-1.5*f)), w3=f*f*(-.5+.5*f), w12=w1+w2, o=c+w2/w12;
    vec2 a0=(c-1.)/sz, a3=(c+2.)/sz, a12=o/sz; float n=w12.x*w0.y+w0.x*w12.y+w12.x*w12.y+w3.x*w12.y+w12.x*w3.y;
    return max((textureLod(h,vec2(a12.x,a0.y),0.).rgb*w12.x*w0.y+textureLod(h,vec2(a0.x,a12.y),0.).rgb*w0.x*w12.y+textureLod(h,a12,0.).rgb*w12.x*w12.y
      +textureLod(h,vec2(a3.x,a12.y),0.).rgb*w3.x*w12.y+textureLod(h,vec2(a12.x,a3.y),0.).rgb*w12.x*w3.y)/n,0.); }
  void main(){ ivec2 o=ivec2(gl_FragCoord.xy), m=textureSize(t,0)-1; vec2 sz=vec2(textureSize(t,0)); vec3 c=texelFetch(t,o,0).rgb, m1=vec3(0.), m2=vec3(0.); float dz=1.; ivec2 dk=ivec2(0);
    for(int i=0;i<9;i++){ ivec2 k=ivec2(i%3-1,i/3-1), p=clamp(o+k,ivec2(0),m); vec3 s=yc(texelFetch(t,p,0).rgb); m1+=s; m2+=s*s; float d=texelFetch(z,p,0).r; if(d<dz){ dz=d; dk=k; } }
    m1/=9.; vec3 sd=sqrt(max(m2/9.-m1*m1,0.))*1.25+1e-4;
    vec2 q0=(vec2(o+dk)+.5)/sz; vec4 w=rp*vec4(q0*2.-1.,dz*2.-1.,1.); vec2 q=u+(w.xy/w.w*.5+.5-q0);          // where this pixel was a frame ago
    if(a>=1.||any(lessThan(q,vec2(0.)))||any(greaterThan(q,vec2(1.)))){ gl_FragColor=vec4(c,1.); return; }
    vec3 H=yc(cr(q,sz))-m1, e=abs(H/sd); H=m1+H/max(1.,max(e.x,max(e.y,e.z)));                                   // clipped to the neighborhood, toward its middle
    float v=length((q-u)*sz); gl_FragColor=vec4(mix(rgb(H),c,mix(a,.3,smoothstep(2.,12.,v))),1.); }`, { toneMapped: false });   // fast motion — more of this frame, less blur
const TA = { hist: [], i: 0, n: 0, fresh: true, vp: new THREE.Matrix4(), pvp: new THREE.Matrix4(), e8: 0, e9: 0 };
const halton = (i, b) => { let f = 1, r = 0; for (; i > 0; i = Math.floor(i / b)) { f /= b; r += f * (i % b); } return r; };
// before the scene: the shift of the camera; after: the projection back and the blend. Without taa — depth of field reads the frame itself
function taaStart(camera) {
  if (Q.aa !== 'taa') return; camera.updateMatrixWorld(); TA.vp.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
  taa.uniforms.rp.value.copy(TA.vp).invert().premultiply(TA.pvp); TA.pvp.copy(TA.vp);
  const k = TA.n++ % 8 + 1, e = camera.projectionMatrix.elements; TA.e8 = e[8]; TA.e9 = e[9]; e[8] += (halton(k, 2) - .5) * 2 / rt.width; e[9] += (halton(k, 3) - .5) * 2 / rt.height;
}
function taaEnd(camera) {
  if (Q.aa !== 'taa') { blur.uniforms.t.value = dof.uniforms.t.value = rt.texture; return; }
  const e = camera.projectionMatrix.elements; e[8] = TA.e8; e[9] = TA.e9;
  const out = TA.hist[TA.i], U = taa.uniforms; U.t.value = rt.texture; U.z.value = rt.depthTexture; U.h.value = TA.hist[1 - TA.i].texture; U.a.value = TA.fresh ? 1 : .1;
  full(taa, out); blur.uniforms.t.value = dof.uniforms.t.value = out.texture; TA.i = 1 - TA.i; TA.fresh = false;
}
const taaCut = () => { TA.fresh = true; };                                     // a cut (reel.js): the previous frame is another shot, no history
// glow: wide and faint — computed at 1/8 of the frame
const glow = pass({ t: { value: null } }, `uniform sampler2D t; varying vec2 u;
  vec3 g(float l){vec2 s=vec2(exp2(l))/vec2(textureSize(t,0)); vec3 c=vec3(0.); for(int i=0;i<8;i++){float a=float(i)*.7854+.39; c+=min(textureLod(t,u+vec2(cos(a),sin(a))*s*.9,l).rgb,vec3(6.));} return c/8.;}
  void main(){ gl_FragColor=vec4(g(3.)*.4+g(4.5)*.35+g(6.)*.25,1.); }`, { toneMapped: false });
// wake — how far the picture has brightened since the real watch replaced the dark preview (index.html, main.js): it starts dim, so the swap reads as the light coming up
const wake = { value: .08 };
const last_ = pass({ t: { value: null }, gw: { value: null }, ar: { value: 1 }, wake }, `uniform sampler2D t,gw; uniform float ar,wake; varying vec2 u;
  void main(){ vec3 c=texture2D(t,u).rgb, gc=texture2D(gw,u).rgb; c=mix(c,gc,.045); vec2 q=u-.5; c*=(1.-.38*dot(q,q))*wake; gl_FragColor=vec4(c,1.);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
    vec3 x=gl_FragColor.rgb; x=mix(x,x*x*(3.-2.*x),.42); float l=dot(x,vec3(.2126,.7152,.0722)); x=mix(vec3(l),x,.97); gl_FragColor.rgb=x+(fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)-.5)/255.; }`);
// lock — a fixed frame instead of the window: [width, height] in pixels (the reel renders 1080×1920 while the canvas keeps its place on the page)
const size = { lock: null };
function fit() {
  const [w, h, r] = size.lock ? [...size.lock, 1] : [innerWidth, innerHeight, Q.r], W = Math.floor(w * r), H = Math.floor(h * r); renderer.setPixelRatio(r); renderer.setSize(w, h, !size.lock); camera.aspect = w / h;
  for (const x of [rt, rb, rh, rg, tA, tB, tC, ...TA.hist]) x?.dispose();
  const T = Q.aa === 'taa', mip = { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter };      // depth of field reads mips — of the frame, or of the history with taa
  rt = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: +Q.aa || 0, ...(T ? { generateMipmaps: false, minFilter: THREE.LinearFilter } : mip), depthTexture: new THREE.DepthTexture(W, H, THREE.UnsignedIntType) });
  rb = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
  TA.hist = T ? [0, 1].map(() => new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, depthBuffer: false, ...mip })) : []; TA.fresh = true;
  rh = new THREE.WebGLRenderTarget(W >> 1, H >> 1, { type: THREE.HalfFloatType, depthBuffer: false });
  rg = new THREE.WebGLRenderTarget(W >> 3, H >> 3, { type: THREE.HalfFloatType, depthBuffer: false });
  const tile = (n) => new THREE.WebGLRenderTarget(Math.ceil(W / n), Math.ceil(H / n), { type: THREE.HalfFloatType, format: THREE.RGFormat, depthBuffer: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
  tA = tile(4); tB = tile(TILE); tC = tile(TILE); tileB.uniforms.a.value = tA.texture; tileC.uniforms.a.value = tB.texture; tl_.value = tC.texture; glow.uniforms.t.value = rb.texture; last_.uniforms.gw.value = rg.texture;
  blur.uniforms.t.value = dof.uniforms.t.value = rt.texture; dof.uniforms.b.value = rh.texture; dof.uniforms.hs.value.set(W >> 1, H >> 1); LENS.z.value = rt.depthTexture; LENS.px.value.set(1 / W, 1 / H); LENS.mx.value = H / 66; last_.uniforms.t.value = rb.texture;
}
addEventListener('resize', () => fit()); fit();

export { wake, size, Q, taaStart, taaEnd, taaCut, R_OPT, AA_OPT, SH_OPT, HZ_OPT, shadowSize, rt, rb, rh, rg, tA, tB, tC, tileA, tileB, tileC, blur, dof, glow, last_, fit };
