/* Renderer, Materialien, Modelle, Instanzierung */
import * as T from '../vendor/three.js';
import { clamp } from './util.js';
export const U = { // gemeinsame Shader-Werte
  time: { value: 0 }, wind: { value: 0.35 }, occ: { value: new T.Vector4(0, 0, 0, 0) }, res: { value: new T.Vector2(1, 1) }, cloud: { value: 0.5 }, wet: { value: 0 }, cave: { value: 0 },
};
/* Filmische Tonwertkurve mit leicht entsaettigter, kuehler Gradation statt teurer Nachbearbeitung */
T.ShaderChunk.tonemapping_pars_fragment = T.ShaderChunk.tonemapping_pars_fragment.replace(/vec3 CustomToneMapping\(\s*vec3 color\s*\)\s*{[^}]*}/, `vec3 CustomToneMapping( vec3 color ){
  color *= toneMappingExposure; float l = dot(color, vec3(.2126,.7152,.0722)); color = mix(vec3(l), color, .86);
  vec3 a = color*(2.51*color+.03); vec3 b = color*(2.43*color+.59)+.14; color = clamp(a/b,0.,1.);
  l = dot(color, vec3(.2126,.7152,.0722)); color *= mix(vec3(.90,.99,1.10), vec3(1.05,1.0,.92), smoothstep(.0,.7,l)); return clamp(color,0.,1.); }`);
export const QUAL = {
  niedrig: { pr: 1, shadow: 1024, range: 0.72, grass: 0.4, normal: false, soft: false },
  mittel: { pr: 1.5, shadow: 1536, range: 0.9, grass: 0.75, normal: true, soft: true },
  hoch: { pr: 2, shadow: 2048, range: 1.1, grass: 1, normal: true, soft: true },
};
export let Q = QUAL.mittel;
export let renderer, scene, cam, sun, hemi, pts = [], maxAniso = 4;
export function initEngine(canvas, qual) {
  Q = QUAL[qual] || QUAL.mittel;
  renderer = new T.WebGLRenderer({ canvas, antialias: Q !== QUAL.niedrig, powerPreference: 'high-performance' });
  renderer.toneMapping = T.CustomToneMapping; renderer.toneMappingExposure = 1.5; renderer.shadowMap.enabled = true; renderer.shadowMap.type = Q.soft ? T.PCFShadowMap : T.BasicShadowMap;
  maxAniso = Math.min(4, renderer.capabilities.getMaxAnisotropy());
  scene = new T.Scene(); scene.fog = new T.Fog(0x9fb0b4, 30, 150);
  cam = new T.PerspectiveCamera(38, 1, 0.3, 420); scene.add(cam);
  hemi = new T.HemisphereLight(0xb9c8d2, 0x4a4436, 1); scene.add(hemi);
  sun = new T.DirectionalLight(0xffffff, 2); sun.castShadow = true; sun.shadow.mapSize.set(Q.shadow, Q.shadow);
  const c = sun.shadow.camera; c.left = c.bottom = -24; c.right = c.top = 24; c.near = 1; c.far = 130; sun.shadow.bias = -0.0008; sun.shadow.normalBias = 0.05; scene.add(sun, sun.target);
  for (let i = 0; i < 2; i++) { const p = new T.PointLight(0xff9a4a, 0, 16, 1.7); p.position.y = -50; scene.add(p); pts.push(p); } // feste Anzahl: kein Neuuebersetzen der Shader
  resize();
}
let scaleK = 1;
export function resize() {
  const w = window.innerWidth, h = window.innerHeight; renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, Q.pr) * scaleK); renderer.setSize(w, h, false);
  cam.aspect = w / h; cam.fov = w < h ? 46 : 36; cam.updateProjectionMatrix(); renderer.getDrawingBufferSize(U.res.value);
}
/* Haelt die Bildrate, indem die Aufloesung in kleinen Schritten sinkt oder steigt */
let fAcc = 0, fN = 0;
export function autoScale(dt) {
  fAcc += dt; fN++; if (fAcc < 2.5) return; const fps = fN / fAcc; fAcc = 0; fN = 0; const o = scaleK;
  if (fps < 34 && scaleK > 0.6) scaleK = Math.max(0.6, scaleK - 0.1); else if (fps > 56 && scaleK < 1) scaleK = Math.min(1, scaleK + 0.05); if (o !== scaleK) resize();
}
/* ---------- Texturen & Materialien ---------- */
const TL = new T.TextureLoader(); const texP = [];
function tex(name, srgb) {
  let t; texP.push(new Promise(res => { t = TL.load('assets/tex/' + name, res, undefined, () => res(null)); })); t.wrapS = t.wrapT = T.RepeatWrapping; t.anisotropy = maxAniso; t.flipY = false; if (srgb) t.colorSpace = T.SRGBColorSpace; return t;
}
export const loadTex = tex; export const texturesReady = () => Promise.all(texP);
const DEF = { // Textur, Metall, Rauheit, Verdeckung ausblenden
  bark_palm: ['bark_palm', 0, 0.95, 1], bark: ['bark', 0, 0.95, 1], wood: ['wood', 0, 0.85, 1], rust: ['rust', 0.25, 0.75, 1], alu: ['alu', 0.3, 0.5, 1], cloth: ['cloth', 0, 0.95, 1, 1], thatch: ['thatch', 0, 1, 1, 1],
  fur: ['fur', 0, 0.95, 0], scales: ['scales', 0, 0.55, 0], skin: ['skin', 0, 0.75, 0], rock: ['rock', 0, 0.92, 1], plain: [null, 0, 0.8, 1], metal: [null, 0.4, 0.42, 1], glass: [null, 0, 0.12, 0], glow: [null, 0, 1, 0],
  p_skin: ['skin', 0, 0.7, 0], p_shirt: ['cloth', 0, 0.95, 0], p_pants: ['cloth', 0, 0.95, 0], p_hat: ['thatch', 0, 1, 0, 1], p_hair: ['fur', 0, 0.9, 0], p_boots: ['skin', 0, 0.8, 0], p_pack: ['cloth', 0, 0.95, 0],
};
const matCache = {};
const OCC_L = `{ vec2 q = gl_FragCoord.xy/uRes*2.-1.-uOcc.xy; q.x *= uRes.x/uRes.y; float dz = uOcc.z - vViewPosition.z; if(uOcc.w>.5 && dz>1.1){ float k = max(1.-smoothstep(.20,.55,length(q)), 1.-smoothstep(.30,.62,vViewPosition.z/uOcc.z)); float n = fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))); if(n < k*min(1.,(dz-1.1)*.6)*.97) discard; } }`;
const OCC_F = `{ vec2 q = gl_FragCoord.xy/uRes*2.-1.-uOcc.xy; q.x *= uRes.x/uRes.y; float dz = uOcc.z - vViewPosition.z; if(uOcc.w>.5 && dz>1.1){ float k = 1.-smoothstep(.10,.27,length(q)); float n = fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))); if(n < k*min(1.,(dz-1.1)*.6)*.92) discard; } }`;
export function mat(name) {
  if (matCache[name]) return matCache[name]; let m;
  if (name === 'leaves') {
    const t = tex('leaves.webp', true); t.wrapS = t.wrapT = T.ClampToEdgeWrapping; m = new T.MeshStandardMaterial({ map: t, alphaTest: 0.42, side: T.DoubleSide, roughness: 0.82, vertexColors: true }); m.name = name;
    m.onBeforeCompile = s => {
      Object.assign(s.uniforms, { uTime: U.time, uWind: U.wind, uOcc: U.occ, uRes: U.res });
      s.vertexShader = 'uniform float uTime,uWind; varying float vVar;\n' + s.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
        vec3 ip = vec3(0.);
        #ifdef USE_INSTANCING
          ip = instanceMatrix[3].xyz;
        #endif
        float hh = max(0., position.y); float sw = min(1., hh*.35) * uWind; float ph = uTime*1.5 + ip.x*.23 + ip.z*.19;
        transformed.x += (sin(ph) + .45*sin(ph*2.7+position.z*1.7))*.10*sw; transformed.z += (cos(ph*.8) + .4*sin(ph*3.1+position.x*2.1))*.08*sw; transformed.y += sin(ph*3.3+position.x*3.+position.z*2.)*.022*sw;
        vVar = fract(sin(dot(floor(ip.xz*3.),vec2(12.9898,78.233)))*43758.5453);`);
      s.fragmentShader = 'uniform vec4 uOcc; uniform vec2 uRes; varying float vVar;\n' + s.fragmentShader.replace('#include <clipping_planes_fragment>', OCC_L)
        .replace('#include <color_fragment>', '#include <color_fragment>\n diffuseColor.rgb *= mix(vec3(.80,.84,.80), vec3(1.22,1.10,.88), vVar);')
        .replace('#include <normal_fragment_begin>', T.ShaderChunk.normal_fragment_begin.replace(/float faceDirection = [^;]*;/, 'float faceDirection = 1.0;'))
        .replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\n reflectedLight.directDiffuse += diffuseColor.rgb*.06*directLightTranslucency();')
        .replace('void main() {', 'float directLightTranslucency(){\n#if NUM_DIR_LIGHTS > 0\n return dot(directionalLights[0].color, vec3(.33));\n#else\n return 0.;\n#endif\n}\nvoid main() {');
    };
  } else {
    const d = DEF[name] || DEF.plain; const o = { roughness: d[2], metalness: d[1], vertexColors: true, side: T.DoubleSide }; if (d[0]) { o.map = tex(d[0] + '.jpg', true); if (Q.normal) o.normalMap = tex(d[0] + '_n.jpg'); }
    if (!d[4] && name.slice(0, 2) !== 'p_') o.side = T.FrontSide; if (name === 'glow') { o.emissive = 0xffffff; o.emissiveIntensity = 0.62; o.color = 0x222222; } if (name === 'plain') o.side = T.DoubleSide;
    if (name === 'glass') { o.transparent = true; o.opacity = 0.72; o.emissive = 0x223038; }
    m = new T.MeshStandardMaterial(o); m.name = name;
    m.onBeforeCompile = s => {
      Object.assign(s.uniforms, { uOcc: U.occ, uRes: U.res }); let f = 'uniform vec4 uOcc; uniform vec2 uRes;\n' + s.fragmentShader; if (d[3]) f = f.replace('#include <clipping_planes_fragment>', OCC_F);
      if (name === 'glow') f = f.replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance = vColor.rgb * .75;'); if (name.slice(0, 2) === 'p_') f = f.replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\n reflectedLight.indirectDiffuse *= 1.75;'); s.fragmentShader = f;
    };
  }
  m.customProgramCacheKey = () => name; // sonst teilen sich verschiedene Materialien denselben Shader
  matCache[name] = m; return m;
}
/* ---------- Modelle: ein Paket (models.bin) = Laenge + JSON-Index + GLB-Dateien hintereinander ---------- */
export const models = {};
export async function loadModels(onProg) {
  const r = await fetch('assets/models.bin'); if (!r.ok) throw new Error('models.bin fehlt'); let buf;
  if (r.body && r.body.getReader) { const tot = +r.headers.get('content-length') || 6e6, rd = r.body.getReader(), ch = []; let n = 0; for (;;) { const c = await rd.read(); if (c.done) break; ch.push(c.value); n += c.value.length; onProg(clamp(n / tot, 0, 1) * 0.7); } const a = new Uint8Array(n); let o = 0; ch.forEach(c => { a.set(c, o); o += c.length; }); buf = a.buffer; } else buf = await r.arrayBuffer();
  const len = new DataView(buf).getUint32(0, true), idx = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, len))), L = new T.GLTFLoader(); let k = 0; const N = Object.keys(idx).length;
  for (const name in idx) {
    const e = idx[name], g = await L.parseAsync(buf.slice(4 + len + e[0], 4 + len + e[0] + e[1]), '');
    g.scene.traverse(o => { if (o.isMesh) { o.material = mat(o.material.name.replace(/\.\d+$/, '')); o.castShadow = o.receiveShadow = true; } }); g.scene.updateMatrixWorld(true); models[name] = g; k++; if (k % 6 === 0) { onProg(0.7 + 0.3 * k / N); await new Promise(z => setTimeout(z)); }
  }
}
export function inst(name) { const o = models[name].scene.clone(); return o; }
export function skinned(name) { const m = models[name]; return { obj: T.cloneSkinned(m.scene), clips: m.animations }; }
/* ---------- Dynamische Instanzen: nur was nahe am Blickpunkt liegt, wird gezeichnet ---------- */
const CS = 12; export const sets = {};
export class InstSet {
  constructor(name, range, o) {
    o = o || {}; this.range = range; this.items = []; this.cells = new Map(); this.meshes = []; this.dirty = true; this.name = name; this.shadow = o.shadow !== false; this.max = o.max || 400; this.last = [1e9, 1e9];
    this.attr = new T.InstancedBufferAttribute(new Float32Array(this.max * 16), 16); this.attr.setUsage(T.DynamicDrawUsage);
    models[name].scene.traverse(q => { if (q.isMesh) { const g = q.geometry.clone(); g.applyMatrix4(q.matrixWorld); const m = new T.InstancedMesh(g, q.material, 1); m.instanceMatrix = this.attr; m.castShadow = this.shadow; m.receiveShadow = true; m.frustumCulled = false; m.count = 0; scene.add(m); this.meshes.push(m); } }); sets[name + (o.tag || '')] = this;
  }
  add(x, y, z, ry, s, sy, tilt) { const m = new T.Matrix4().compose(new T.Vector3(x, y, z), new T.Quaternion().setFromEuler(new T.Euler(tilt || 0, ry, 0)), new T.Vector3(s, sy || s, s)); const it = { x, y, z, ry, s, m, hide: false }; this.items.push(it); const k = Math.floor(x / CS) + ',' + Math.floor(z / CS); if (!this.cells.has(k)) this.cells.set(k, []); this.cells.get(k).push(it); return it; }
  update(fx, fz) {
    if (!this.dirty && Math.hypot(fx - this.last[0], fz - this.last[1]) < 2.5) return; this.dirty = false; this.last = [fx, fz]; const R = this.range * Q.range, a = this.attr.array; let n = 0; const r = Math.ceil(R / CS), cx = Math.floor(fx / CS), cz = Math.floor(fz / CS);
    for (let i = -r; i <= r; i++) for (let j = -r; j <= r; j++) { const c = this.cells.get((cx + i) + ',' + (cz + j)); if (!c) continue; for (const it of c) { if (it.hide || n >= this.max) continue; const dx = it.x - fx, dz = it.z - fz; if (dx * dx + dz * dz < R * R) { a.set(it.m.elements, n * 16); n++; } } }
    this.attr.needsUpdate = true; for (const m of this.meshes) { m.count = n; m.visible = n > 0; }
  }
}
export function updateSets(x, z) { for (const k in sets) sets[k].update(x, z); }
/* ---------- Partikel: ein Puffer fuer alles, kein Speicherverlust ---------- */
const PN = 360; let pGeo, pI = 0; const P = [];
export function initParticles() {
  pGeo = new T.BufferGeometry(); ['position', 'pc'].forEach(k => pGeo.setAttribute(k, new T.BufferAttribute(new Float32Array(PN * (k === 'pc' ? 4 : 3)), k === 'pc' ? 4 : 3))); pGeo.setAttribute('ps', new T.BufferAttribute(new Float32Array(PN), 1));
  const m = new T.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { uRes: U.res }, vertexShader: 'attribute vec4 pc; attribute float ps; varying vec4 vC; uniform vec2 uRes; void main(){ vC=pc; vec4 p=modelViewMatrix*vec4(position,1.); gl_Position=projectionMatrix*p; gl_PointSize=ps*uRes.y/(-p.z)*1.3; }', fragmentShader: 'varying vec4 vC; void main(){ float d=length(gl_PointCoord-.5)*2.; float a=vC.a*(1.-smoothstep(.35,1.,d)); if(a<.01) discard; gl_FragColor=vec4(vC.rgb,a); }' });
  const p = new T.Points(pGeo, m); p.frustumCulled = false; p.renderOrder = 5; scene.add(p); for (let i = 0; i < PN; i++) P.push({ l: 0 });
}
export function emit(x, y, z, o) { const p = P[pI = (pI + 1) % PN]; const s = o.sp || 0; p.x = x + (Math.random() - 0.5) * (o.r || 0); p.y = y + (Math.random() - 0.5) * (o.r || 0) * 0.5; p.z = z + (Math.random() - 0.5) * (o.r || 0); p.vx = (Math.random() - 0.5) * s + (o.vx || 0); p.vy = (o.vy || 0) * (0.7 + Math.random() * 0.6); p.vz = (Math.random() - 0.5) * s + (o.vz || 0); p.g = o.g || 0; p.l = p.L = (o.life || 1) * (0.7 + Math.random() * 0.6); p.s = (o.size || 0.1) * (0.7 + Math.random() * 0.6); p.gr = o.grow || 0; p.c = o.c || [1, 1, 1]; p.a = o.a === undefined ? 1 : o.a; }
export function burst(n, x, y, z, o) { for (let i = 0; i < n; i++) emit(x, y, z, o); }
export function updateParticles(dt) {
  const a = pGeo.attributes.position.array, c = pGeo.attributes.pc.array, s = pGeo.attributes.ps.array;
  for (let i = 0; i < PN; i++) { const p = P[i]; if (p.l <= 0) { s[i] = 0; c[i * 4 + 3] = 0; continue; } p.l -= dt; p.vy -= p.g * dt; p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt; const k = Math.max(0, p.l / p.L); a[i * 3] = p.x; a[i * 3 + 1] = p.y; a[i * 3 + 2] = p.z; c[i * 4] = p.c[0]; c[i * 4 + 1] = p.c[1]; c[i * 4 + 2] = p.c[2]; c[i * 4 + 3] = p.a * Math.min(1, k * 2) * Math.min(1, (1 - k) * 8); s[i] = p.s + p.gr * (1 - k); }
  for (const k in pGeo.attributes) pGeo.attributes[k].needsUpdate = true;
}
export { T };
