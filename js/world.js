/* Insel, Hoehle, Wasser, Himmel, Pflanzen */
import { T, U, Q, scene, sun, hemi, cam, mat, loadTex, inst, models, InstSet, sets } from './engine.js';
import { clamp, lerp, smooth, rng, vnoise, fbm, segDist } from './util.js';
import { PLACES } from './config.js';
export const POND = { x: -16, z: 16, r: 7, y: 3.1 };
export const CAVE_X = 1000; const N = 360, SIZE = 270, CELL = SIZE / N, HALF = SIZE / 2, NV = N + 1;
const H = new Float32Array(NV * NV);
const islandR = a => 97 + 7 * Math.sin(a * 2 + 0.6) + 5 * Math.sin(a * 3 - 1.1) + 3 * Math.sin(a * 5 + 2) - 9 * Math.exp(-Math.pow((a - 1.01) / 0.2, 2)) - 7 * Math.exp(-Math.pow((a + 0.66) / 0.17, 2));
export function placePos(p) { if (p.x !== undefined) return { x: p.x, z: p.z }; const a = p.a * Math.PI / 180, r = islandR(a) - p.s; return { x: Math.cos(a) * r, z: Math.sin(a) * r }; }
export const PP = {}; for (const k in PLACES) PP[k] = Object.assign({ id: k }, PLACES[k], placePos(PLACES[k]));
/* Wege: [x,z,Hoehe] – planieren den Hang, damit Berg und Orte erreichbar sind */
const PATHS = [
  [[6, 2, null], [9, -10, 4.6], [10, -17.5, 5.6]], // zur Hoehle
  [[-6, -8, null], [-16, -22, 6.5], [-27, -32, 9.5], [-33, -42, 13], [-27, -49, 15.5]], // zur Wetterstation
  [[-27, -49, 15.5], [-17, -56, 18.5], [-9, -64, 21.5], [2, -62, 24], [3, -53, 26.5]], // zum Gipfel
  [[4, 60, null], [2, 38, null], [-6, 22, null], [-6, -8, null]], [[-12, 24, null], [-34, 10, null], [-55, -6, null]], [[2, 38, null], [24, 30, null], [44, 16, null]], [[6, 2, null], [30, -16, null], [52, -38, null]],
];
const FLAT = [[-27, -50, 6.5, 15.5], [3, -52, 3.2, 26.5], [10, -19, 4, 5.6], [-62, -14, 5, null], [-44, 14, 4, null], [30, 34, 5, null]];
function rawH(x, z) {
  const d = Math.hypot(x, z), a = Math.atan2(z, x), s = islandR(a) - d; let h;
  if (s < 0) h = Math.max(-9, s * 0.13 - 0.02 * s * s * 0.12); else h = 1.35 * smooth(0, 15, s) + 0.035 * Math.min(s, 15) + 2.7 * smooth(12, 46, s);
  const inl = smooth(10, 32, s); h += inl * ((fbm(x * 0.035 + 3, z * 0.035, 4) - 0.5) * 5 + (fbm(x * 0.12, z * 0.12, 2) - 0.5) * 0.9); h += (vnoise(x * 0.4, z * 0.4) - 0.5) * 0.16 * smooth(-4, 6, s);
  // Sumpf im Osten
  const sw = 1 - smooth(13, 25, Math.hypot(x - 60, z - 12)); h = lerp(h, 0.12 + (fbm(x * 0.11 + 40, z * 0.11, 3) - 0.5) * 1.7, sw);
  // Gebirge
  const m = Math.hypot(x - 2, (z + 52) * 1.12), rid = 1 - Math.abs(fbm(x * 0.055 + 9, z * 0.055, 4) * 2 - 1), k = smooth(43, 5, m) * inl; h += 21 * Math.pow(k, 1.45) + k * (rid - 0.55) * 11 * smooth(0, 0.4, k) + 6 * Math.exp(-Math.pow(Math.hypot(x + 28, z + 52) / 13, 2)) * inl;
  return h;
}
function shapeH(x, z) {
  let h = rawH(x, z);
  for (const [fx, fz, r, y] of FLAT) { const d = Math.hypot(x - fx, z - fz); if (d < r + 5) h = lerp(h, y === null ? 3.6 : y, 1 - smooth(r, r + 5, d)); }
  for (const P of PATHS) for (let i = 0; i < P.length - 1; i++) { if (P[i + 1][2] === null) continue; const a = P[i], b = P[i + 1], q = segDist(x, z, a[0], a[1], b[0], b[1]); if (q[0] < 6) { const y0 = a[2] === null ? rawH(a[0], a[1]) : a[2]; h = lerp(h, lerp(y0, b[2], q[1]), 1 - smooth(1.6, 6, q[0])); } }
  const dp = Math.hypot(x - POND.x, z - POND.z) + (vnoise(x * 0.3, z * 0.3) - 0.5) * 2; if (dp < POND.r + 6) h = lerp(h, dp < POND.r ? POND.y - 1.5 * (1 - (dp / POND.r) * (dp / POND.r)) - 0.02 : POND.y + 0.22 + (dp - POND.r) * 0.05, 1 - smooth(POND.r + 1, POND.r + 6, dp));
  return h;
}
export function pathW(x, z) { let w = 0; for (const P of PATHS) for (let i = 0; i < P.length - 1; i++) { const q = segDist(x, z, P[i][0], P[i][1], P[i + 1][0], P[i + 1][1])[0] + (vnoise(x * 0.35, z * 0.35) - 0.5) * 1.6; w = Math.max(w, 1 - smooth(0.7, 2, q)); } return w; }
export const inland = (x, z) => islandR(Math.atan2(z, x)) - Math.hypot(x, z);
export const jungleW = (x, z) => 1 - smooth(17, 29, Math.hypot(x + 55, z + 2) + (vnoise(x * 0.12, z * 0.12) - 0.5) * 9);
export const swampW = (x, z) => 1 - smooth(14, 24, Math.hypot(x - 60, z - 12) + (vnoise(x * 0.2, z * 0.2) - 0.5) * 6);
/* ---------- Hoehle: Gaenge als Linienzug mit Radien ---------- */
export const CR = { // Raeume (lokal): x, z, Radius
  start: [0, 0, 3], hall: [0, -19, 7], pilz: [-20, -26, 5.5], see: [-33, -46, 9], ost: [19, -30, 5], versteck: [31, -50, 5.5], tief: [2, -58, 8], nische: [-10, -72, 3.5],
};
const CC = [['start', 'hall', 2.1], ['hall', 'pilz', 1.9], ['pilz', 'see', 2.0], ['hall', 'ost', 1.7], ['ost', 'versteck', 1.6], ['see', 'tief', 1.9], ['ost', 'tief', 1.5], ['tief', 'nische', 1.4]];
const CN = 200, CS_ = 0.62, CZ0 = -38; const CH = new Float32Array((CN + 1) * (CN + 1)), CD = new Float32Array((CN + 1) * (CN + 1));
function caveD(x, z) { let d = 99; const wx = x + (vnoise(x * 0.3 + 50, z * 0.3) - 0.5) * 3.2, wz = z + (vnoise(x * 0.3, z * 0.3 + 80) - 0.5) * 3.2; for (const k in CR) { const r = CR[k]; d = Math.min(d, Math.hypot(wx - r[0], wz - r[1]) - r[2]); } for (const [a, b, r] of CC) d = Math.min(d, segDist(wx, wz, CR[a][0], CR[a][1], CR[b][0], CR[b][1])[0] - r); return d; }
export const CAVE_LAKE = { x: CAVE_X - 34, z: -47, r: 6.2, y: -0.12 };
/* ---------- Hoehenabfrage ---------- */
function bil(A, nv, fx, fz) { const ix = clamp(Math.floor(fx), 0, nv - 2), iz = clamp(Math.floor(fz), 0, nv - 2), u = clamp(fx - ix, 0, 1), v = clamp(fz - iz, 0, 1), i = iz * nv + ix; return lerp(lerp(A[i], A[i + 1], u), lerp(A[i + nv], A[i + nv + 1], u), v); }
export function groundH(x, z) { return x > 500 ? bil(CH, CN + 1, (x - CAVE_X) / CS_ + CN / 2, (z - CZ0) / CS_ + CN / 2) : bil(H, NV, (x + HALF) / CELL, (z + HALF) / CELL); }
export const caveWall = (x, z) => bil(CD, CN + 1, (x - CAVE_X) / CS_ + CN / 2, (z - CZ0) / CS_ + CN / 2);
export function slopeAt(x, z) { return Math.hypot(groundH(x + 0.6, z) - groundH(x - 0.6, z), groundH(x, z + 0.6) - groundH(x, z - 0.6)) / 1.2; }
export function pondDist(x, z) { return Math.hypot(x - POND.x, z - POND.z) - POND.r; }
/* ---------- Boden-Material: 6 Schichten aus einem Textur-Array ---------- */
async function stackTex(name, srgb) {
  const img = await new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = rej; i.src = 'assets/tex/' + name + '.jpg'; }); const c = document.createElement('canvas'); c.width = 512; c.height = 512; const g = c.getContext('2d', { willReadFrequently: true }), out = new Uint8Array(512 * 512 * 4 * 6);
  for (let i = 0; i < 6; i++) { g.drawImage(img, 0, i * 512, 512, 512, 0, 0, 512, 512); out.set(g.getImageData(0, 0, 512, 512).data, i * 512 * 512 * 4); }
  const t = new T.DataArrayTexture(out, 512, 512, 6); t.format = T.RGBAFormat; t.wrapS = t.wrapT = T.RepeatWrapping; t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.generateMipmaps = true; t.anisotropy = 4; if (srgb) t.colorSpace = T.SRGBColorSpace; t.needsUpdate = true; return t;
}
let gMat; const world = new T.Group(), caveG = new T.Group(); export { world, caveG };
function groundMat(col, nrm) {
  const m = new T.MeshStandardMaterial({ roughness: 0.95, vertexColors: true }); m.onBeforeCompile = s => {
    Object.assign(s.uniforms, { uG: { value: col }, uGN: { value: nrm }, uTime: U.time, uCloud: U.cloud, uWet: U.wet, uOcc: U.occ, uRes: U.res, uCave: U.cave });
    s.vertexShader = 'attribute vec3 aA; attribute vec3 aB; varying vec3 vA,vB,vW,vN;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vA=aA; vB=aB; vW=(modelMatrix*vec4(position,1.)).xyz; vN=normal;');
    s.fragmentShader = `uniform mediump sampler2DArray uG, uGN; uniform float uTime,uCloud,uWet,uCave; uniform vec4 uOcc; uniform vec2 uRes; varying vec3 vA,vB,vW,vN; vec3 gNrm; float gRough;
      float n2(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); vec4 h=fract(sin(vec4(dot(i,vec2(127.1,311.7)),dot(i+vec2(1,0),vec2(127.1,311.7)),dot(i+vec2(0,1),vec2(127.1,311.7)),dot(i+vec2(1,1),vec2(127.1,311.7))))*43758.5); return mix(mix(h.x,h.y,f.x),mix(h.z,h.w,f.x),f.y); }
      void lay(float w, float l, vec2 uv, inout vec3 c, inout vec3 n, inout float t){ if(w<.02) return; vec3 k=texture(uG,vec3(uv,l)).rgb; float q=w*(.12+dot(k,vec3(.8))); q*=q; c+=k*q; n+=(texture(uGN,vec3(uv,l)).xyz*2.-1.)*q; t+=q; }
      ` + s.fragmentShader.replace('#include <clipping_planes_fragment>', `if(uCave>.5){ vec2 q=gl_FragCoord.xy/uRes*2.-1.-uOcc.xy; q.x*=uRes.x/uRes.y; float dz=uOcc.z-vViewPosition.z; if(dz>1.2 && vW.y>.7){ float k=1.-smoothstep(.16,.42,length(q)); float n=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))); if(n<k*.94) discard; } }`).replace('#include <color_fragment>', `
        vec3 c=vec3(0.),n=vec3(0.); float t=1e-4; vec2 p=vW.xz; vec3 gn=normalize(vN);
        lay(vA.x,0.,p*.22,c,n,t); lay(vA.y,1.,p*.30,c,n,t); lay(vA.z,2.,p*.27,c,n,t); lay(vB.y,4.,p*.25,c,n,t); lay(vB.z,5.,p*.42,c,n,t);
        if(vB.x>.02){ vec3 b=pow(abs(gn),vec3(5.)); b/=b.x+b.y+b.z; vec3 k=texture(uG,vec3(p*.13,3.)).rgb*b.y+texture(uG,vec3(vW.zy*.13,3.)).rgb*b.x+texture(uG,vec3(vW.xy*.13,3.)).rgb*b.z; vec3 k2=texture(uG,vec3(p*.043+.3,3.)).rgb; k*=.55+k2*1.25; float q=vB.x*(.12+dot(k,vec3(.8))); q*=q; c+=k*q; vec3 a=texture(uGN,vec3(p*.13,3.)).xyz*2.-1.; n+=mix(vec3(0,0,1),a,b.y)*q; t+=q; }
        c/=t; n=n/t; float big=n2(p*.055)*.6+n2(p*.21)*.4; c*=.72+.56*big; float wetB=smoothstep(.62,.05,vW.y)*step(vW.x,500.)*(1.-uCave); float wet=max(wetB*.85,uWet*(.55+.45*n2(p*.8)));
        c*=1.-.48*wet; float cl=smoothstep(.34,.66,n2(p*.017+uTime*vec2(.012,.007))*.65+n2(p*.043+uTime*vec2(.02,.012))*.35); c*=1.-uCloud*.42*(1.-cl)*(1.-uCave);
        diffuseColor.rgb*=c; gNrm=n; gRough=mix(.96,.34,wet*.8);`).replace('#include <roughnessmap_fragment>', 'float roughnessFactor = gRough;')
        .replace('#include <normal_fragment_maps>', '{ vec3 wn=normalize(vN); wn=normalize(wn+vec3(gNrm.x,0.,-gNrm.y)*' + (Q.normal ? '.95' : '.5') + '); normal=normalize((viewMatrix*vec4(wn,0.)).xyz); }');
  }; return m;
}
function gridMesh(nx, x0, z0, cell, hAt, wAt, chunk, grp, shadow) { // in Kacheln, damit Unsichtbares wegfaellt
  for (let cz = 0; cz < nx; cz += chunk) for (let cx = 0; cx < nx; cx += chunk) {
    const w = Math.min(chunk, nx - cx), h = Math.min(chunk, nx - cz), nv = (w + 1) * (h + 1), P = new Float32Array(nv * 3), Nn = new Float32Array(nv * 3), A = new Float32Array(nv * 3), B = new Float32Array(nv * 3), C = new Float32Array(nv * 3); let i = 0, mx = -99;
    for (let z = 0; z <= h; z++) for (let x = 0; x <= w; x++, i++) {
      const gx = cx + x, gz = cz + z, X = x0 + gx * cell, Z = z0 + gz * cell, y = hAt(gx, gz); mx = Math.max(mx, y); P[i * 3] = X; P[i * 3 + 1] = y; P[i * 3 + 2] = Z; const dx = hAt(Math.min(nx, gx + 1), gz) - hAt(Math.max(0, gx - 1), gz), dz = hAt(gx, Math.min(nx, gz + 1)) - hAt(gx, Math.max(0, gz - 1)), l = 1 / Math.hypot(dx, dz, 2 * cell); Nn[i * 3] = -dx * l; Nn[i * 3 + 1] = 2 * cell * l; Nn[i * 3 + 2] = -dz * l;
      const r = wAt(X, Z, y, Math.hypot(dx, dz) / (2 * cell), gx, gz); for (let k = 0; k < 3; k++) { A[i * 3 + k] = r[k]; B[i * 3 + k] = r[3 + k]; C[i * 3 + k] = r[6 + k]; }
    }
    if (mx < -7) continue; const I = new Uint16Array(w * h * 6); let q = 0; for (let z = 0; z < h; z++) for (let x = 0; x < w; x++) { const a = z * (w + 1) + x, b = a + 1, c = a + w + 1, d = c + 1; I[q++] = a; I[q++] = c; I[q++] = b; I[q++] = b; I[q++] = c; I[q++] = d; }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(P, 3)); g.setAttribute('normal', new T.BufferAttribute(Nn, 3)); g.setAttribute('aA', new T.BufferAttribute(A, 3)); g.setAttribute('aB', new T.BufferAttribute(B, 3)); g.setAttribute('color', new T.BufferAttribute(C, 3)); g.setIndex(new T.BufferAttribute(I, 1)); const m = new T.Mesh(g, gMat); m.receiveShadow = shadow; m.castShadow = false; m.matrixAutoUpdate = false; grp.add(m);
  }
}
/* ---------- Wasser ---------- */
export const waterU = { uN: { value: null }, uHt: { value: null }, uTime: U.time, uSun: { value: new T.Vector3(0, 1, 0) }, uSunC: { value: new T.Color() }, uSky: { value: new T.Color() }, uDeep: { value: new T.Color(0x0c2f38) }, uFogC: { value: new T.Color() }, uFog: { value: new T.Vector2(30, 150) }, uStorm: { value: 0 }, uLit: { value: 1 }, uRain: { value: 0 } };
function waterMat(level, pond) {
  return new T.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: Object.assign({}, waterU, { uLvl: { value: level }, uPond: { value: pond } }), vertexShader: `uniform float uTime,uStorm,uPond; varying vec3 vW; varying float vD; void main(){ vec4 w=modelMatrix*vec4(position,1.); float a=(1.-uPond)*(.05+.10*uStorm); w.y+=a*(sin(w.x*.21+uTime*1.1)+sin(w.z*.17-uTime*.9)); vW=w.xyz; vec4 m=viewMatrix*w; vD=-m.z; gl_Position=projectionMatrix*m; }`,
    fragmentShader: `uniform sampler2D uN,uHt; uniform float uTime,uLvl,uStorm,uPond,uLit,uRain; uniform vec3 uSun,uSunC,uSky,uDeep,uFogC; uniform vec2 uFog; varying vec3 vW; varying float vD;
      void main(){ vec2 p=vW.xz; vec2 uv=(p+${HALF.toFixed(1)})/${SIZE.toFixed(1)}; float g=uPond>1.5?uLvl-1.: (uv.x<0.||uv.y<0.||uv.x>1.||uv.y>1.)? -9. : texture2D(uHt,uv).r; float d=uLvl-g; if(uPond<.5) d+=.06*sin(uTime*.55+p.x*.05); if(d<=0.) discard;
      vec3 n1=texture2D(uN,p*.045+uTime*vec2(.012,.008)).xyz*2.-1., n2=texture2D(uN,p*.11-uTime*vec2(.015,-.011)).xyz*2.-1.; float amp=mix(.35,.12,min(1.,uPond))+uStorm*.4+uRain*.2; vec3 n=normalize(vec3((n1.x+n2.x)*amp,1.,(n1.y+n2.y)*amp));
      vec3 V=normalize(cameraPosition-vW); float F=.03+.75*pow(1.-max(0.,dot(n,V)),4.); vec3 sh=mix(vec3(.10,.27,.26),vec3(.12,.17,.12),min(1.,uPond)); float dep=1.-exp(-d*mix(.55,1.1,min(1.,uPond))); vec3 c=mix(sh,uDeep,dep)*uLit; c=mix(c,uSky,F);
      vec3 H=normalize(V+uSun); c+=uSunC*pow(max(0.,dot(n,H)),240.)*1.6;
      float foam=0.; if(uPond<.5){ float ns=texture2D(uN,p*.16+uTime*.01).x*.6+texture2D(uN,p*.43-uTime*.016).y*.4; float w1=fract(d*1.05-uTime*.10+ns*.5); foam=smoothstep(.80,.98,w1)*(1.-smoothstep(.10,.95,d))*smoothstep(.40,.62,ns)*.8; foam+=(1.-smoothstep(.0,.07+ns*.07,d))*.5; foam+=uStorm*smoothstep(.60,.74,ns)*.35; foam*=mix(1.,.0,1.-smoothstep(18.,34.,length(p-vec2(60.,12.)))); }
      c=mix(c,vec3(.80,.84,.82)*uLit,clamp(foam,0.,.85)); float al=clamp(.30+dep*.72+F*.4+foam,0.,1.); al=mix(al,1.,smoothstep(2.5,5.5,d)); float f=smoothstep(uFog.x,uFog.y,vD); gl_FragColor=vec4(mix(c,uFogC,f),mix(al,1.,f));
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
      }` });
}
/* ---------- Himmel ---------- */
export const skyU = { uTop: { value: new T.Color() }, uHor: { value: new T.Color() }, uSun: waterU.uSun, uSunC: { value: new T.Color() }, uNight: { value: 0 }, uTime: U.time, uCov: { value: 0.4 }, uMoon: { value: new T.Vector3(0.3, 0.5, -0.6).normalize() } };
let sky;
function mkSky() {
  sky = new T.Mesh(new T.SphereGeometry(300, 32, 20), new T.ShaderMaterial({ side: T.BackSide, depthWrite: false, fog: false, uniforms: skyU, vertexShader: 'varying vec3 vD; void main(){ vD=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `uniform vec3 uTop,uHor,uSun,uSunC,uMoon; uniform float uNight,uTime,uCov; varying vec3 vD; float h(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); } float n(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y); } float fb(vec2 p){ float s=0.,a=.5; for(int i=0;i<5;i++){ s+=a*n(p); p=p*2.03+7.; a*=.5; } return s; }
      void main(){ vec3 d=normalize(vD); float y=max(0.,d.y); vec3 c=mix(uHor,uTop,pow(y,.48)); float s=max(0.,dot(d,uSun)); c+=uSunC*(pow(s,900.)*6.+pow(s,24.)*.35+pow(s,5.)*.12)*(1.-uNight);
      vec2 q=d.xz/(y+.09); vec2 sp=floor(q*70.); float st=step(.9965,h(sp))*smoothstep(.5,.0,length(fract(q*70.)-.5))*(.6+.4*sin(uTime*2.+h(sp+3.)*30.)); c+=vec3(.8,.88,1.)*st*uNight*smoothstep(.02,.3,y);
      float m=dot(d,uMoon); vec3 e=normalize(uMoon+vec3(.022,.008,0.)); c+=vec3(.9,.92,.85)*uNight*(smoothstep(.99955,.9997,m)*(1.-smoothstep(.9994,.99965,dot(d,e))*.93)+pow(max(0.,m),90.)*.10);
      float cl=fb(q*.55+uTime*.006); cl=smoothstep(1.-uCov*.95,1.35-uCov*.6,cl+.28)*smoothstep(.0,.16,y); vec3 cc=mix(uHor*1.05+uSunC*.12*pow(s,3.),uTop*.75,cl*.55); c=mix(c,cc,cl*.9); gl_FragColor=vec4(c,1.);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
      }` })); sky.frustumCulled = false; sky.renderOrder = -10; scene.add(sky);
}
/* ---------- Tageslicht ---------- */
const K = [ // Stunde, Zenit, Horizont, Sonnenfarbe, Sonne, Himmelslicht, Nacht
  [0, 0x04070d, 0x0a121b, 0x86a4d0, 1.05, 0.62, 1], [4.6, 0x050a12, 0x111b26, 0x86a4d0, 0.95, 0.62, 1], [6, 0x2c3d52, 0xa5785c, 0xff9a5c, 0.9, 0.62, 0.35], [7.5, 0x4d7189, 0xb9b09c, 0xffd0a0, 2.3, 0.95, 0], [12, 0x47738f, 0xa9bcc0, 0xffeed6, 3.1, 1.15, 0],
  [16.5, 0x48708a, 0xbab39e, 0xffdfae, 2.7, 1.05, 0], [18.6, 0x3f4c66, 0xb98a62, 0xffb07a, 2.2, 0.95, 0.05], [19.8, 0x161f33, 0x5c4048, 0xff7a4a, 0.6, 0.6, 0.55], [21, 0x04070d, 0x0a121b, 0x86a4d0, 1.05, 0.62, 1], [24, 0x04070d, 0x0a121b, 0x86a4d0, 1.05, 0.62, 1]];
const cA = new T.Color(), cB = new T.Color(), cTop = new T.Color(), cHor = new T.Color(), cSun = new T.Color(), GREY = new T.Color(0x5d666c), GREYN = new T.Color(0x0a0e12); let shX = 0, shZ = 0;
export const light = { night: 0, shadeH: -1 };
export function updateLight(hour, storm, focus, inCave, viewD) {
  if (inCave) { sun.intensity = 0; hemi.intensity = 0.42; hemi.color.setHex(0x8ea6b8); hemi.groundColor.setHex(0x1a1612); scene.fog.color.setHex(0x030405); scene.fog.near = 12; scene.fog.far = 42; sky.visible = false; scene.background = scene.fog.color; U.cave.value = 1; waterU.uFogC.value.copy(scene.fog.color); waterU.uFog.value.set(12, 42); waterU.uSky.value.setHex(0x05080a); waterU.uSunC.value.setHex(0); waterU.uLit.value = 0.16; return; }
  U.cave.value = 0; sky.visible = true; scene.background = null; let i = 0; while (i < K.length - 2 && hour >= K[i + 1][0]) i++; const a = K[i], b = K[i + 1], t = smooth(0, 1, (hour - a[0]) / (b[0] - a[0])); const mx = (o, k) => o.setHex(a[k]).lerp(cB.setHex(b[k]), t); mx(cTop, 1); mx(cHor, 2); mx(cSun, 3); let si = lerp(a[4], b[4], t), hi = lerp(a[5], b[5], t); const nt = lerp(a[6], b[6], t); light.night = nt;
  cA.copy(GREY).lerp(GREYN, nt); cTop.lerp(cA, storm * 0.85); cHor.lerp(cA, storm * 0.8); si *= 1 - storm * 0.82; hi *= 1 - storm * 0.28;
  const day = hour > 5.4 && hour < 20.2, ang = day ? (hour - 5.4) / 14.8 * Math.PI : ((hour + 24 - 20.2) % 24) / 9.2 * Math.PI, dx = Math.cos(ang), dy = Math.max(0.16, Math.sin(ang) * 0.92), dir = waterU.uSun.value.set(-dx * 0.85, dy, 0.42).normalize(); si *= smooth(0, 0.16, Math.sin(ang)); skyU.uMoon.value.set(-dx * 0.6, 0.45 + 0.3 * Math.sin(ang), -0.62).normalize();
  const R = 24, step = R * 2 / Q.shadow * 6; const fx = focus.x, fz = focus.z; if (Math.hypot(fx - shX, fz - shZ) > 0.6) { shX = Math.round(fx / step) * step; shZ = Math.round(fz / step) * step; } const fy = groundH(shX, shZ); sun.target.position.set(shX, fy, shZ); sun.target.updateMatrixWorld(); sun.position.set(shX + dir.x * 60, fy + dir.y * 60, shZ + dir.z * 60);
  sun.color.copy(cSun); sun.intensity = si; hemi.intensity = hi * (1.7 + nt * 0.55); hemi.color.copy(cTop).lerp(cHor, 0.55).lerp(cA.setHex(0xaebccc), 0.55 * (1 - nt)).lerp(cA.setHex(0x5b7394), nt * 0.85); hemi.groundColor.setHex(0x4d4634).multiplyScalar(1 - nt * 0.6); skyU.uTop.value.copy(cTop); skyU.uHor.value.copy(cHor); skyU.uSunC.value.copy(cSun).multiplyScalar(1 - storm); skyU.uNight.value = nt; skyU.uCov.value = 0.42 + storm * 0.55;
  const fg = cA.copy(cHor).lerp(cTop, 0.25).multiplyScalar(0.92); scene.fog.color.copy(fg); const sw = clamp(1 - Math.hypot(fx - 60, fz - 12) / 26, 0, 1), jw = jungleW(fx, fz); scene.fog.near = lerp(24, 10, Math.max(storm * 0.6, sw * 0.8, jw * 0.35)) + viewD * 0.7; scene.fog.far = lerp(lerp(150, 78, storm), 62, Math.max(sw * 0.85, jw * 0.4)) * (1 - nt * 0.25) + viewD;
  waterU.uFogC.value.copy(fg); waterU.uFog.value.set(scene.fog.near, scene.fog.far); waterU.uSky.value.copy(cHor).lerp(cTop, 0.45).multiplyScalar(0.85); waterU.uSunC.value.copy(cSun).multiplyScalar(si * 0.6); waterU.uDeep.value.setHex(0x0e3640).lerp(cB.setHex(0x101b20), storm * 0.7); waterU.uLit.value = clamp(0.10 + hi * 0.45 + si * 0.16, 0, 1.1); waterU.uStorm.value = storm; U.cloud.value = 0.8 * (1 - storm) * (1 - nt); U.wind.value = 0.35 + storm * 1.7;
}
export function moveSky(p) { sky.position.copy(p); }
/* ---------- Aufbau ---------- */
export const obstacles = []; // {x,z,r}  feste Hindernisse (ohne Pflanzen)
export const pois = {}; export const ents = []; // Sammelbares
let shipM; export const ship = () => shipM;
function put(name, x, z, ry, y, s, grp) { const o = inst(name); o.position.set(x, (y === undefined || y === null ? groundH(x, z) : y), z); o.rotation.y = ry || 0; if (s) o.scale.setScalar(s); (grp || world).add(o); o.traverse(q => { if (q.isMesh) q.frustumCulled = true; }); return o; }
export { put };
function wall(cx, cz, ry, pts) { for (const [x, z, r] of pts) { const c = Math.cos(ry), s = Math.sin(ry); obstacles.push({ x: cx + x * c + z * s, z: cz - x * s + z * c, r }); } }
export { wall };
export async function buildWorld(onProg) {
  for (let j = 0; j < NV; j++) { for (let i = 0; i < NV; i++) H[j * NV + i] = shapeH(-HALF + i * CELL, -HALF + j * CELL); if (j % 60 === 0) { onProg(j / NV * 0.4); await new Promise(r => setTimeout(r)); } }
  for (let j = 0; j <= CN; j++) for (let i = 0; i <= CN; i++) { const x = (i - CN / 2) * CS_, z = (j - CN / 2) * CS_ + CZ0, d = caveD(x, z), k = j * (CN + 1) + i; CD[k] = d; let h = (fbm(x * 0.3, z * 0.3, 3) - 0.5) * 0.45; const dl = Math.hypot(x + 34, z + 47); if (dl < 8) h = lerp(h, -1.1, 1 - smooth(4.5, 7.5, dl)); CH[k] = h + smooth(-0.35, 1.9, d) * (4.6 + fbm(x * 0.4, z * 0.4 + 9, 3) * 2.2); }
  const [c, n] = await Promise.all([stackTex('ground', true), stackTex('ground_n')]); gMat = groundMat(c, n); onProg(0.5); scene.add(world, caveG); caveG.visible = false;
  gridMesh(N, -HALF, -HALF, CELL, (i, j) => H[j * NV + i], (x, z, y, sl) => {
    const s = inland(x, z), nz = (fbm(x * 0.09, z * 0.09, 3) - 0.5), jw = jungleW(x, z), sw = swampW(x, z), pw = pathW(x, z); let sand = 1 - smooth(1.15, 1.75, y + nz * 1.3), rock = smooth(0.72, 1.05, sl + nz * 0.35) + smooth(15, 23, y + nz * 7) * 0.9, mud = sw * smooth(-0.6, 0.3, y + 0.5) + (1 - smooth(1.2, 3.4, pondDist(x, z))) + pw * 0.75 * (1 - sand), grav = smooth(9, 16, y + nz * 6) * 0.7 * (1 - Math.min(1, rock)) + pw * 0.25 + (y < 0 ? 0.25 : 0); rock = clamp(rock, 0, 1); mud = clamp(mud, 0, 1) * (1 - rock); if (sw > 0.3) sand *= 1 - sw; const veg = Math.max(0, 1 - sand - rock - mud); const br = 1 - 0.28 * smooth(0, -4, y); return [sand, veg * (1 - jw), veg * jw * 1.2, rock, mud, grav * (1 - sand * 0.6), br, br, br];
  }, 45, world, true); await new Promise(r => setTimeout(r)); onProg(0.62);
  gridMesh(CN, CAVE_X - CN / 2 * CS_, CZ0 - CN / 2 * CS_, CS_, (i, j) => CH[j * (CN + 1) + i], (x, z, y, sl, i, j) => { const b = 1 - smooth(1.6, 4.4, y), m = fbm(x * 0.2, z * 0.2, 2); return [0, 0, 0, 0.62 + sl, y < 0.6 ? 0.75 * m : 0, y < 0.6 ? smooth(0.62, 0.8, 1 - m) * 0.7 : 0, b * 0.95, b * 0.93, b]; }, 50, caveG, false);
  // Hoehentextur fuer Wassertiefe
  const hf = new Uint16Array(NV * NV); for (let i = 0; i < hf.length; i++) hf[i] = T.DataUtils.toHalfFloat(H[i]); const ht = new T.DataTexture(hf, NV, NV, T.RedFormat, T.HalfFloatType); ht.magFilter = ht.minFilter = T.LinearFilter; ht.needsUpdate = true; waterU.uHt.value = ht; waterU.uN.value = loadTex('water_n.jpg');
  const og = new T.PlaneGeometry(900, 900, 90, 90); og.rotateX(-Math.PI / 2); const oc = new T.Mesh(og, waterMat(0, 0)); oc.renderOrder = 1; oc.frustumCulled = false; world.add(oc);
  const pg = new T.CircleGeometry(POND.r + 3, 32); pg.rotateX(-Math.PI / 2); const pm = new T.Mesh(pg, waterMat(POND.y, 1)); pm.position.set(POND.x, POND.y, POND.z); pm.renderOrder = 1; world.add(pm);
  const cg = new T.CircleGeometry(CAVE_LAKE.r + 1.6, 28); cg.rotateX(-Math.PI / 2); const cm = new T.Mesh(cg, waterMat(CAVE_LAKE.y, 2)); cm.position.set(CAVE_LAKE.x, CAVE_LAKE.y, CAVE_LAKE.z); cm.renderOrder = 1; caveG.add(cm); mkSky(); onProg(0.7);
  buildPlaces(); shipM = inst('schiff'); shipM.visible = false; scene.add(shipM); shipM.traverse(o => { o.castShadow = false; }); onProg(0.8);
}
function buildPlaces() {
  const F = PP.flugzeug, a = Math.atan2(-F.z, -F.x); let o;
  o = put('flugzeug', F.x + 4, F.z - 2, 1.05, groundH(F.x + 4, F.z - 2) - 0.35); o.rotation.z = 0.07; wall(F.x + 4, F.z - 2, 1.05, [[0, -4, 1.5], [0, -2, 1.5], [0, 0, 1.5], [0, 2, 1.5], [0, 4, 1.4]]); pois.flugzeug = o;
  put('fluegel', F.x - 9, F.z - 5, -0.5); wall(F.x - 9, F.z - 5, -0.5, [[-2, 0, 0.9], [0, 0, 1], [2, 0, 0.9]]); const K_ = PP.heck; put('heck', K_.x, K_.z, 2.3); wall(K_.x, K_.z, 2.3, [[0, -1.2, 1.1], [0, 0.4, 1.1], [0, 1.8, 0.9]]);
  put('steg', PP.bucht.x + 9, PP.bucht.z + 4, 0.65, 0.05); put('rumpfrest', PP.bucht.x - 8, PP.bucht.z - 1, 0.7);
  const W = PP.frachter; o = put('schiffswrack', W.x + 4, W.z - 6, 0.75, -0.9); o.rotation.z = -0.10; wall(W.x + 4, W.z - 6, 0.75, [[0, -8, 2.6], [0, -5, 3.2], [0, -2, 3.4], [0, 1, 3.4], [0, 4, 3.4], [0, 7, 3.2]]); pois.frachter = o;
  put('hoehle', PP.hoehle.x, PP.hoehle.z - 0.6, 0, groundH(PP.hoehle.x, PP.hoehle.z + 2) - 0.25); wall(PP.hoehle.x, PP.hoehle.z - 0.6, 0, [[-2.6, 0, 1.2], [2.6, 0, 1.2], [0, -1.2, 1.4]]);
  const S = PP.station; put('station', S.x, S.z - 1.5, 0.25); wall(S.x, S.z - 1.5, 0.25, [[-1.7, -1, 1.2], [1.7, -1, 1.2], [0, -1, 1.4], [-1.7, 0.9, 1], [1.7, 0.9, 1], [0, 0.8, 1]]); put('funkmast', S.x + 6, S.z - 3, 0.2); obstacles.push({ x: S.x + 6, z: S.z - 3, r: 0.7 });
  const L = PP.lager; put('lager', L.x, L.z, 0.6); obstacles.push({ x: L.x - 0.3, z: L.z - 0.4, r: 1.1 }); put('ruine', PP.ruine.x, PP.ruine.z, 0.4);
  // Hoehle innen
  const cx = CAVE_X, q = (n, x, z, s, ry) => put(n, cx + x, z, ry === undefined ? x * 1.7 : ry, null, s, caveG); q('bett', CR.versteck[0] + 1.6, CR.versteck[1] - 2, 1, 0.5); q('kiste', CR.versteck[0] - 2.4, CR.versteck[1] - 1.8, 1, 0.8); q('fackelstaender', CR.versteck[0] + 3, CR.versteck[1] + 0.6, 1);
  for (const [x, z, s] of [[-17, -23, 1.2], [-23, -28, 1.4], [-21, -23, 1], [-24, -24, 1.1], [-28, -39, 1.3], [-39, -42, 1.2], [-38, -53, 1.3], [-28, -53, 1], [-6, -56, 1], [-11, -74, 1.2]]) q('mushroom', x, z, s); for (const [x, z, s] of [[7, -62, 1.6], [-3, -63, 1.3], [8, -55, 1.2], [21, -33, 1], [4, -64, 1.1], [-12, -71, 1.5]]) q('crystal', x, z, s);
  const r = rng(5); for (let i = 0; i < 60; i++) { const x = (r() - 0.5) * 96, z = -80 + r() * 84, d = caveD(x, z); if (d > -1.5 && d < -0.5) q('stalag', x, z, 0.7 + r() * 1.1); }
}
/* ---------- Bewuchs: Zierpflanzen fest, Sammelbares haengt am Startwert der Runde ---------- */
let plantsReady = false;
export function buildPlants(seed) {
  const r = rng(seed); if (!plantsReady) deco(); plantsReady = true; ents.length = 0; for (const k of ['palm1', 'palm2', 'tree1', 'tree2', 'banana', 'rock1', 'rock2', 'rock3', 'busch', 'heilkraut', 'reedF', 'kokos', 'driftlog', 'rock6', 'frondpile', 'ton', 'schrott']) if (sets[k]) { sets[k].items.length = 0; sets[k].cells.clear(); sets[k].dirty = true; }
  const free = (x, z, d) => { for (const o of obstacles) if (Math.hypot(o.x - x, o.z - z) < o.r + d) return false; for (const k in PP) if (k !== 'dschungel' && k !== 'sumpf' && k !== 'teich' && k !== 'ruine' && Math.hypot(PP[k].x - x, PP[k].z - z) < Math.min(8, PP[k].r * 0.75)) return false; return Math.hypot(x - 1, z - 74) > 3; };
  const grid = new Map(), near = (x, z, d) => { const cx = Math.floor(x / 4), cz = Math.floor(z / 4); for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) { const c = grid.get((cx + i) * 999 + cz + j); if (c) for (const e of c) if (Math.hypot(e[0] - x, e[1] - z) < d) return true; } return false; };
  let id = 0; const add = (type, set, n, gap, test, sc, rad, y) => { let k = 0; for (let t = 0; t < n * 220 && k < n; t++) { const a = r() * 6.2832, d = Math.sqrt(r()) * 110, x = Math.cos(a) * d, z = Math.sin(a) * d, h = groundH(x, z); if (h < -0.4 || !test(x, z, h) || near(x, z, gap) || !free(x, z, rad + 0.8)) continue; const nm = typeof set === 'string' ? set : set[Math.floor(r() * set.length)], s = sc[0] + r() * (sc[1] - sc[0]); const it = sets[nm].add(x, h + (y || 0), z, r() * 6.28, s); ents.push({ id: type + (id++), type, x, z, y: h, r: rad * s, it, set: sets[nm], s }); const c = Math.floor(x / 4) * 999 + Math.floor(z / 4); if (!grid.has(c)) grid.set(c, []); grid.get(c).push([x, z]); k++; } id = Math.ceil(id / 1000) * 1000; };
  const np = (x, z) => pathW(x, z) < 0.25 && pondDist(x, z) > 1.6, sl = slopeAt;
  add('palm', ['palm1', 'palm2'], 88, 3.4, (x, z, h) => h > 0.9 && h < 4.5 && inland(x, z) < 42 && jungleW(x, z) < 0.5 && swampW(x, z) < 0.2 && np(x, z), [0.8, 1.15], 0.3);
  add('baum', ['tree1', 'tree1', 'tree2'], 92, 3.6, (x, z, h) => jungleW(x, z) > 0.35 && h > 1.2 && np(x, z) && sl(x, z) < 0.7, [0.75, 1.15], 0.5);
  add('baum', ['tree2'], 46, 5, (x, z, h) => jungleW(x, z) < 0.35 && h > 2.4 && h < 12 && swampW(x, z) < 0.1 && sl(x, z) < 0.7 && np(x, z) && vnoise(x * 0.06, z * 0.06) > 0.45, [0.65, 0.95], 0.45);
  add('banane', 'banana', 14, 4, (x, z, h) => jungleW(x, z) > 0.2 && h > 1.4 && np(x, z), [0.85, 1.15], 0.25);
  add('fels', ['rock1', 'rock2', 'rock3'], 58, 4, (x, z, h) => h > 1.2 && np(x, z) && (h > 6 || vnoise(x * 0.09, z * 0.09) > 0.5), [0.9, 1.5], 0.75, -0.1);
  add('busch', 'busch', 40, 3, (x, z, h) => h > 1.8 && h < 9 && np(x, z) && swampW(x, z) < 0.1, [0.8, 1.15], 0.35);
  add('faser', 'reedF', 34, 1.8, (x, z, h) => (swampW(x, z) > 0.45 && h > 0) || (pondDist(x, z) > 0.3 && pondDist(x, z) < 2.4), [0.8, 1.15], 0.1);
  add('faser', 'reedF', 34, 2.5, (x, z, h) => h > 1.3 && h < 7 && np(x, z) && jungleW(x, z) < 0.6, [0.55, 0.75], 0.1);
  add('heilkraut', 'heilkraut', 16, 5, (x, z, h) => h > 6.5 && sl(x, z) < 0.85, [1, 1.3], 0.1);
  add('ast', 'driftlog', 58, 3, (x, z, h) => h > 0.45 && h < 8 && sl(x, z) < 0.6 && pondDist(x, z) > 1, [0.5, 0.8], 0.1);
  add('stein', 'rock6', 66, 2.5, (x, z, h) => h > 0.4 && sl(x, z) < 0.8 && pondDist(x, z) > 0.5, [0.7, 1.1], 0.1);
  add('kokos', 'kokos', 22, 4, (x, z, h) => h > 0.7 && h < 3 && inland(x, z) < 34, [1, 1.2], 0.1);
  add('palmzweig', 'frondpile', 34, 4, (x, z, h) => h > 0.8 && h < 4.5 && inland(x, z) < 44 && swampW(x, z) < 0.2, [0.9, 1.2], 0.1);
  add('ton', 'ton', 12, 3, (x, z, h) => (swampW(x, z) > 0.3 && h > 0.12) || (pondDist(x, z) > 0.4 && pondDist(x, z) < 3), [0.7, 0.95], 0.4);
  const tonFix = (x, z) => { const h = groundH(x, z), it = sets.ton.add(x, h, z, r() * 6, 0.85); ents.push({ id: 'ton' + (id++), type: 'ton', x, z, y: h, r: 0.35, it, set: sets.ton, s: 0.85 }); }; for (const a of [0.6, 1.9, 3.9]) tonFix(POND.x + Math.cos(a) * (POND.r + 1.8), POND.z + Math.sin(a) * (POND.r + 1.8)); // Lehm gibt es immer
  const sch = (x, z) => { const h = groundH(x, z); const it = sets.schrott.add(x, h, z, r() * 6, 0.9); ents.push({ id: 'schrott' + (id++), type: 'schrott', x, z, y: h, r: 0.5, it, set: sets.schrott, s: 0.9 }); }; const F = PP.flugzeug, W = PP.frachter, K_ = PP.heck; [[F.x - 3, F.z - 8], [F.x - 13, F.z - 1], [K_.x + 3.5, K_.z - 1], [K_.x - 3, K_.z + 3], [W.x - 5, W.z + 1], [W.x - 3, W.z + 6], [W.x - 6, W.z - 8], [W.x + 1, W.z + 9]].forEach(p => sch(p[0], p[1]));
}
function deco() {
  const g = Q.grass; new InstSet('palm1', 70, { max: 120 }); new InstSet('palm2', 70, { max: 120 }); new InstSet('tree1', 62, { max: 110 }); new InstSet('tree2', 62, { max: 130 }); new InstSet('banana', 48, { max: 40 }); ['rock1', 'rock2', 'rock3'].forEach(k => new InstSet(k, 60, { max: 60 })); new InstSet('rock4', 90, { max: 60 }); new InstSet('rock5', 90, { max: 60 }); new InstSet('busch', 46, { max: 50 }); new InstSet('bush2', 40, { max: 240 }); new InstSet('deadtree', 60, { max: 40 });
  new InstSet('fern', 28, { max: Math.round(420 * g), shadow: false }); new InstSet('grass1', 25, { max: Math.round(1100 * g), shadow: false }); new InstSet('grass2', 22, { max: Math.round(900 * g), shadow: false }); new InstSet('reed', 38, { max: 420, shadow: false }); new InstSet('reed', 36, { max: 80, tag: 'F' }); new InstSet('heilkraut', 34, { max: 30 }); new InstSet('kokos', 34, { max: 30 }); new InstSet('driftlog', 42, { max: 60 }); new InstSet('rock6', 34, { max: 60 }); new InstSet('rock6', 30, { max: 120, tag: 'D', shadow: false }); new InstSet('frondpile', 36, { max: 50, shadow: false }); new InstSet('ton', 40, { max: 20 }); new InstSet('schrott', 50, { max: 20 });
  const r = rng(99), okP = (x, z) => { for (const o of obstacles) if (Math.hypot(o.x - x, o.z - z) < o.r + 0.2) return false; return pathW(x, z) < 0.35 && pondDist(x, z) > 0.4; };
  const sc = (n, f) => { for (let i = 0; i < n; i++) { const a = r() * 6.2832, d = Math.sqrt(r()) * 106, x = Math.cos(a) * d, z = Math.sin(a) * d, h = groundH(x, z); if (h > 0.05) f(x, z, h); } }; const put_ = (k, x, z, h, a, b) => sets[k].add(x, h - 0.03, z, r() * 6.28, a + r() * (b - a));
  sc(46000, (x, z, h) => { const j = jungleW(x, z), s = swampW(x, z); if (h < 1.45 || h > 15 || s > 0.4 || slopeAt(x, z) > 0.75 || !okP(x, z)) return; const n = fbm(x * 0.08 + 5, z * 0.08, 3); if (r() > 0.25 + n * 1.1 - j * 0.45 - smooth(8, 15, h) * 0.5) return; put_(n > 0.52 ? 'grass1' : 'grass2', x, z, h, 0.7, 1.35); });
  sc(9000, (x, z, h) => { const j = jungleW(x, z); if (h > 1.5 && h < 11 && okP(x, z) && slopeAt(x, z) < 0.7 && r() < 0.05 + j * 0.75) put_('fern', x, z, h, 0.7, 1.4); }); sc(3800, (x, z, h) => { const j = jungleW(x, z); if (h > 1.7 && h < 11 && okP(x, z) && slopeAt(x, z) < 0.7 && r() < 0.10 + j * 0.42 && vnoise(x * 0.13, z * 0.13) > 0.42) put_('bush2', x, z, h, 0.7, 1.5); });
  sc(5000, (x, z, h) => { if (swampW(x, z) > 0.4 && h < 0.7 && h > 0 && vnoise(x * 0.2, z * 0.2) > 0.42) put_('reed', x, z, h, 0.8, 1.25); }); sc(9000, (x, z, h) => { const p = pondDist(x, z); if (p > -0.6 && p < 1.4 && Math.atan2(z - POND.z, x - POND.x) > -2.6 && r() < 0.6) put_('reed', x, z, h, 0.6, 1.1); }); sc(520, (x, z, h) => { if (swampW(x, z) > 0.4 || (h > 9 && h < 17 && r() < 0.35)) { if (okP(x, z)) { put_('deadtree', x, z, h - 0.1, 0.6, 1.1); obstacles.push({ x, z, r: 0.35 }); } } });
  sc(1300, (x, z, h) => { const s = slopeAt(x, z); if (((s > 0.8 && h > 4) || (inland(x, z) < 4 && r() < 0.12)) && r() < 0.5) { for (const k in PP) if (Math.hypot(PP[k].x - x, PP[k].z - z) < 8) return; if (pathW(x, z) > 0) return; const q = 0.45 + r() * 0.75, k = r() < 0.5 ? 'rock4' : 'rock5'; sets[k].add(x, h - 0.7 * q, z, r() * 6.28, q); obstacles.push({ x, z, r: 2.5 * q }); } }); sc(1500, (x, z, h) => { if (h < 1.3 || h > 9) { if (r() < 0.5) put_('rock6D', x, z, h, 0.3, 0.6); } });
}
