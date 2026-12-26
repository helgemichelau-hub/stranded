/* Spielfigur: Bewegung, Animation, Kampf, Wuerfe */
import { T, scene, skinned, inst, models, mat, emit, burst } from './engine.js';
import { groundH, slopeAt, caveWall, obstacles, ents, CAVE_X, POND, jungleW, swampW, pathW } from './world.js';
import { clamp, lerp, angDiff, haptic } from './util.js';
import { G, META, D, count, SET } from './state.js';
import { ITEMS, BAL, SKINS } from './config.js';
const SOLID = { palm: 1, baum: 1, banane: 1, fels: 1 }; const grid = new Map();
export function rebuildSolids() { grid.clear(); const put = o => { const k = Math.floor(o.x / 5) + ',' + Math.floor(o.z / 5); if (!grid.has(k)) grid.set(k, []); grid.get(k).push(o); }; obstacles.forEach(put); ents.forEach(e => { if (SOLID[e.type]) put(e); }); }
export function blocked(x, z, r, ignoreBuilds) {
  const cx = Math.floor(x / 5), cz = Math.floor(z / 5); for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) { const c = grid.get((cx + i) + ',' + (cz + j)); if (c) for (const o of c) { if (o.it && o.it.hide) continue; const d = Math.hypot(o.x - x, o.z - z); if (d < o.r + r) return o; } }
  if (!ignoreBuilds) for (const b of G.builds) for (const c of b.col) if (Math.hypot(c.x - x, c.z - z) < c.r + r) return c; return null;
}
export function walkable(x, z, ox, oz, r, ignoreBuilds) {
  if (x > 500) { if (caveWall(x, z) > -0.15) return false; const h = groundH(x, z); return h > -0.75; } const h = groundH(x, z); if (h < -0.62 || (Math.hypot(x - POND.x, z - POND.z) < POND.r && h < POND.y - 0.7)) return false;
  const h0 = groundH(ox, oz), dd = Math.hypot(x - ox, z - oz); if (dd > 1e-5 && (h - h0) / dd > 1.35) return false; const b = blocked(x, z, r, ignoreBuilds); if (b && Math.hypot(b.x - x, b.z - z) < Math.hypot(b.x - ox, b.z - oz)) return false; return true;
}
const ax = new T.Vector3(), q1 = new T.Quaternion(), q2 = new T.Quaternion();
export class Player {
  constructor() {
    const s = skinned('player'); this.obj = s.obj; scene.add(this.obj); this.mx = new T.AnimationMixer(this.obj); this.a = {}; s.clips.forEach(c => { const a = this.mx.clipAction(c); this.a[c.name] = a; }); ['swing', 'throw', 'dodge', 'hurt', 'die'].forEach(n => { this.a[n].setLoop(T.LoopOnce); this.a[n].clampWhenFinished = true; });
    this.x = 0; this.z = 0; this.y = 0; this.yaw = 0; this.vx = 0; this.vz = 0; this.cur = null; this.busy = 0; this.inv = 0; this.b = {}; this.obj.traverse(o => { if (o.isBone) this.b[o.name.replace(/[^a-z]/gi, '').toLowerCase()] = o; if (o.isMesh) { o.frustumCulled = false; if (o.name === 'pack') this.pack = o; } }); this.obj.traverse(o => { if (o.name === 'pack') this.pack = o; });
    this.hand = new T.Group(); this.obj.updateMatrixWorld(true); const hb = this.b.handr, q = new T.Quaternion(); hb.getWorldQuaternion(q); hb.add(this.hand); this.hand.quaternion.copy(q.invert()).multiply(new T.Quaternion().setFromEuler(new T.Euler(Math.PI / 2, 0, 0))); this.hand.position.set(0, 0.07, 0); this.tools = {}; this.tool = null; this.stepT = 0; this.play('idle'); this.skin();
  }
  skin() { const k = SKINS.find(s => s.id === META.activeSkin) || SKINS[0]; mat('p_shirt').color.setHex(k.body).multiplyScalar(2.1); mat('p_pants').color.setHex(k.legs).multiplyScalar(1.9); mat('p_hat').color.setHex(k.hat).multiplyScalar(1.7); mat('p_skin').color.setHex(k.skin).multiplyScalar(1.45); mat('p_hair').color.setHex(k.hair).multiplyScalar(2); mat('p_boots').color.setHex(0x3a2c22); mat('p_pack').color.setHex(0x8a8a5c); }
  setTool(name) { if (this.tool === name) return; if (this.tool) this.tools[this.tool].visible = false; this.tool = name; if (!name) return; if (!this.tools[name]) { const o = inst(name); this.hand.add(o); this.tools[name] = o; } this.tools[name].visible = true; }
  play(n, fade, ts) { const a = this.a[n]; if (this.cur !== n) { const o = this.cur && this.a[this.cur]; a.reset(); a.enabled = true; a.setEffectiveWeight(1); if (o) { a.crossFadeFrom(o, fade === undefined ? 0.16 : fade, false); } a.play(); this.cur = n; } a.setEffectiveTimeScale(ts || 1); }
  oneShot(n, dur, ts) { this.cur = null; Object.keys(this.a).forEach(k => { if (k !== n) this.a[k].fadeOut(0.08); }); const a = this.a[n]; a.reset(); a.setEffectiveWeight(1); a.setEffectiveTimeScale(ts || 1); a.fadeIn(0.05); a.play(); this.cur = n; this.busy = dur; }
  surface() { if (this.x > 500) return groundH(this.x, this.z) < -0.15 ? 'wasser' : 'fels'; if (this.y < 0 || (Math.hypot(this.x - POND.x, this.z - POND.z) < POND.r && this.y < POND.y)) return 'wasser'; if (this.y < 1.4 && swampW(this.x, this.z) < 0.4) return 'sand'; return this.y > 13 || slopeAt(this.x, this.z) > 0.9 ? 'fels' : 'gras'; }
  update(dt, inp) {
    const S = G.S; this.inv = Math.max(0, this.inv - dt); let mx = 0, mz = 0; const act = G.gather || G.mini, dead = S.hp <= 0; if (this.busy > 0) this.busy -= dt;
    const l = Math.hypot(inp.x, inp.y); let run = false, sp = 0; if (l > 0.12) G.sit = false; if (l > 0.12 && !act && !dead && this.busy <= 0) { run = (inp.run || l > 0.93) && S.energy > 4; const c = Math.cos(G.camYaw), s = Math.sin(G.camYaw), k = 1 / Math.max(1, l); mx = (inp.x * c + inp.y * s) * k; mz = (-inp.x * s + inp.y * c) * k; const wet = this.surface() === 'wasser'; sp = (run ? BAL.run : BAL.walk) * (S.energy < 8 ? 0.72 : 1) * (wet ? 0.62 : 1) * (S.hp < 15 ? 0.8 : 1); }
    let tx = mx * sp, tz = mz * sp; if (this.dodgeV) { tx = this.dodgeV[0]; tz = this.dodgeV[1]; if (this.busy <= 0.08) this.dodgeV = null; } const k = Math.min(1, dt * (this.dodgeV ? 20 : (tx || tz) ? 9 : 13)); this.vx += (tx - this.vx) * k; this.vz += (tz - this.vz) * k; const v = Math.hypot(this.vx, this.vz); this.speed = v; this.running = run && v > 4;
    if (v > 0.05) {
      const nx = this.x + this.vx * dt, nz = this.z + this.vz * dt, ox = this.x, oz = this.z, r = 0.3; if (walkable(nx, nz, ox, oz, r)) { this.x = nx; this.z = nz; } else if (walkable(nx, oz, ox, oz, r)) { this.x = nx; this.vz *= 0.5; } else if (walkable(ox, nz, ox, oz, r)) { this.z = nz; this.vx *= 0.5; } else { const b = blocked(nx, nz, r); if (b) { const a = Math.atan2(oz - b.z, ox - b.x), sd = this.vx * -Math.sin(a) + this.vz * Math.cos(a), t = (sd >= 0 ? 1 : -1) * v * 0.7 * dt, qx = ox - Math.sin(a) * t, qz = oz + Math.cos(a) * t; if (walkable(qx, qz, ox, oz, r)) { this.x = qx; this.z = qz; } } else { this.vx *= 0.3; this.vz *= 0.3; } }
      const d = Math.hypot(this.x - ox, this.z - oz); this.moved = d / Math.max(dt, 1e-4); S.st.dist = (S.st.dist || 0) + d; for (const q of S.tasks) if (q.k === 'dist' && !q.ok) { q.p += d; if (q.p >= q.n) { q.p = q.n; q.ok = 0; count('dist', 0); } } if (!this.dodgeV && l > 0.12) { const ta = Math.atan2(this.vx, this.vz); this.yaw += angDiff(ta, this.yaw) * Math.min(1, dt * 11); }
      this.stepT -= d; if (this.stepT <= 0 && !this.dodgeV) { this.stepT = run ? 1.55 : 0.85; const su = this.surface(); G.fx.step(su, run); if (su === 'wasser') burst(5, this.x, this.y + 0.35, this.z, { sp: 1.2, vy: 1.6, g: 6, life: 0.4, size: 0.05, c: [0.7, 0.8, 0.8], a: 0.6 }); else if (run) emit(this.x, this.y + 0.08, this.z, { sp: 0.4, vy: 0.4, life: 0.6, size: 0.16, grow: 0.25, c: su === 'sand' ? [0.55, 0.48, 0.36] : [0.35, 0.33, 0.25], a: 0.28 }); }
    } else this.moved = 0;
    if (G.face && this.busy > 0 && !this.dodgeV) this.yaw += angDiff(Math.atan2(G.face.x - this.x, G.face.z - this.z), this.yaw) * Math.min(1, dt * 14);
    this.y = groundH(this.x, this.z); this.obj.position.set(this.x, this.y, this.z); this.obj.rotation.y = this.yaw; if (this.pack) this.pack.visible = G.has('rucksack');
    if (!dead && this.busy <= 0) { if (act) this.play(G.gather && G.gather.anim ? G.gather.anim : 'gather'); else if (v > 4) this.play('run', 0.15, v / 5.3); else if (v > 0.25) this.play('walk', 0.15, v / 2.1); else this.play(G.sit ? 'sit' : 'idle', 0.25); }
    if (!G.gather || !G.gather.tool) { const w = S.wpn && ITEMS[S.wpn].hand; this.setTool(S.torch > 0 && !G.combat ? 'h_fackel' : G.combat || G.aimT > 0 ? w || (S.torch > 0 ? 'h_fackel' : null) : null); }
    if (this.keep) { this.keep.forEach(k => k[0].quaternion.copy(k[1])); this.keep = null; } // Mixer schreibt nur Geaendertes: eigene Drehung vorher zuruecknehmen
    this.mx.update(dt); if (this.tool === 'h_fackel' && this.busy <= 0 && !dead) { const b = this.b.uarmr, f = this.b.farmr; if (b && f) { this.keep = [[b, b.quaternion.clone()], [f, f.quaternion.clone()]]; this.obj.updateMatrixWorld(true); this.bend(b, -0.45); this.bend(f, -1.0); } }
  }
  bend(b, a) { // Knochen um die Querachse der Figur drehen
    ax.set(Math.cos(this.yaw), 0, -Math.sin(this.yaw)); b.parent.getWorldQuaternion(q1); ax.applyQuaternion(q2.copy(q1).invert()); b.quaternion.premultiply(q2.setFromAxisAngle(ax, a)); b.updateMatrixWorld(true);
  }
  dodge(inp) { const S = G.S; if (this.busy > 0.1 || S.energy < 5 || G.gather) return false; let a = this.yaw; const l = Math.hypot(inp.x, inp.y); if (l > 0.2) { const c = Math.cos(G.camYaw), s = Math.sin(G.camYaw); a = Math.atan2(inp.x * c + inp.y * s, -inp.x * s + inp.y * c); } this.yaw = a; this.dodgeV = [Math.sin(a) * 7.4, Math.cos(a) * 7.4]; this.inv = 0.5; S.energy -= 2.2; this.oneShot('dodge', 0.55); G.fx.sfx('dodge'); return true; }
  attack() { if (this.busy > 0.05 || G.gather) return; const S = G.S, w = S.wpn && G.has(S.wpn) ? ITEMS[S.wpn].wpn : { dmg: G.has('messer') ? 8 : 4, reach: 1.6 }; G.aimT = 4; const t = G.animals.target(this.x, this.z, 6); G.face = t; if (t) this.yaw = Math.atan2(t.x - this.x, t.z - this.z); this.oneShot('swing', 0.62, 0.85); S.energy = Math.max(0, S.energy - 1); G.fx.sfx('swing'); setTimeout(() => { if (G.mode !== 'play' || S.hp <= 0) return; const e = G.animals.target(this.x, this.z, w.reach + 0.6, this.yaw, 1.1); if (e) { e.hit(w.dmg, this); haptic(20); } }, 230); }
  throwSpear() {
    const S = G.S; const id = S.wpn && ITEMS[S.wpn].wpn.thr ? S.wpn : G.has('speer2') ? 'speer2' : G.has('speer') ? 'speer' : null; if (!id || this.busy > 0.05 || G.gather) return; const w = ITEMS[id].wpn, t = G.animals.target(this.x, this.z, 17); G.aimT = 4; G.face = t; S.wpn = id; this.setTool(ITEMS[id].hand); this.oneShot('throw', 0.62); G.fx.sfx('throw');
    setTimeout(() => { if (G.mode !== 'play') return; let dx = Math.sin(this.yaw), dz = Math.cos(this.yaw), dy = 0.10; if (t && !t.dead) { const f = Math.hypot(t.x - this.x, t.z - this.z), tt = f / 19, ax = t.x + t.vx * tt - this.x, az = t.z + t.vz * tt - this.z, l = Math.hypot(ax, az) || 1; dx = ax / l; dz = az / l; dy = ((t.y + 0.35) - (this.y + 1.45)) / Math.max(1.5, l) + 0.5 * 9 * l / 361; } const o = inst(ITEMS[id].hand); scene.add(o); G.take(id); this.setTool(null); shots.push({ o, id, w, x: this.x + dx * 0.5, y: this.y + 1.45, z: this.z + dz * 0.5, vx: dx * 19, vy: dy * 19, vz: dz * 19, l: 0, stuck: 0 }); }, 330);
  }
}
/* ---------- fliegende und steckende Speere ---------- */
export const shots = []; const qv = new T.Quaternion(), up = new T.Vector3(0, 1, 0), dv = new T.Vector3();
export function updateShots(dt) {
  for (let i = shots.length - 1; i >= 0; i--) { const s = shots[i]; if (s.stuck) { continue; } s.l += dt; s.vy -= 9 * dt; s.x += s.vx * dt; s.y += s.vy * dt; s.z += s.vz * dt; dv.set(s.vx, s.vy, s.vz).normalize(); s.o.quaternion.setFromUnitVectors(up, dv); s.o.position.set(s.x, s.y, s.z); const e = G.animals.at(s.x, s.y, s.z); let end = false; if (e) { e.hit(s.w.thr, G.player); end = true; } else if (s.y < groundH(s.x, s.z) + 0.1 || blocked(s.x, s.z, 0.02) || s.l > 4) end = true;
    if (end) { if (Math.random() < s.w.brk) { scene.remove(s.o); shots.splice(i, 1); burst(6, s.x, s.y, s.z, { sp: 2, vy: 1.5, g: 7, life: 0.5, size: 0.05, c: [0.4, 0.3, 0.2] }); G.ui.toast('Der Speer ist zerbrochen.', 'warn'); G.fx.sfx('chop', 0.5); } else { s.stuck = 1; s.y = groundH(s.x, s.z) + 0.55; dv.set(s.vx * 0.5, -14, s.vz * 0.5).normalize(); s.o.quaternion.setFromUnitVectors(up, dv); s.o.position.set(s.x, s.y, s.z); } } }
}
G.shotList = () => shots;
export function restoreShot(s) { const o = inst(ITEMS[s.id].hand), y = groundH(s.x, s.z) + 0.55; scene.add(o); o.quaternion.setFromUnitVectors(up, dv.set(0.3, -1, 0.2).normalize()); o.position.set(s.x, y, s.z); o.visible = (s.x > 500) === !!G.S.cave; shots.push({ o, id: s.id, w: ITEMS[s.id].wpn, x: s.x, y, z: s.z, stuck: 1 }); }
export function clearShots(giveBack) { shots.forEach(s => { scene.remove(s.o); if (giveBack) G.give(s.id, 1, true); }); shots.length = 0; }
