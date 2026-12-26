/* Spielstand, Dauerfortschritt, gemeinsame Zentrale G */
import { ITEMS, BAL, DIFF, TASKS, ACHIEVEMENTS, RANKS, SUPPORTER_HASHES } from './config.js';
const SAVE = 'gestrandet_v2', METAK = 'gestrandet_meta_v1', SETK = 'gestrandet_set_v2'; export const OLDSAVE = 'gestrandet_v1';
const rd = k => { try { const r = localStorage.getItem(k); return r ? JSON.parse(r) : null; } catch (e) { return null; } }, wr = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch (e) { return false; } };
export const META = Object.assign({ runs: 0, wins: 0, bestDay: 0, totalDays: 0, totalWood: 0, totalItems: 0, cavesExplored: 0, peaksReached: 0, achievements: {}, fastestWin: null, endings: {} }, rd(METAK) || {}); if (!META.achievements) META.achievements = {}; if (!META.endings) META.endings = {};
export const saveMeta = () => wr(METAK, META);
export const SET = Object.assign({ music: 0.7, sfx: 0.9, qual: 'auto', haptic: true, big: false, shake: true, diff: 'normal' }, rd(SETK) || {}); export const saveSet = () => wr(SETK, SET);
/* Zentrale: Module haengen hier ihre Funktionen ein, so gibt es keine Kreisbezuege */
export const G = { S: null, mode: 'load', ui: {}, fx: {}, dirtyInv: true };
export function fresh(diff) {
  return { v: 2, seed: (Math.random() * 1e9) | 0, diff: diff || 'normal', t: 7.6, hp: 82, hunger: 78, thirst: 66, energy: 88, cold: 0, poison: 0, inv: {}, water: 0, clean: false, wpn: null, x: 3, z: 76, yaw: 0, cave: false, torch: 0, got: {}, builds: [], loot: {}, f: {}, st: {}, frags: [], log: [], goal: 0, tasks: [], taskDay: 0, wx: { type: 'clear', until: 20 }, ship: { next: 58, until: 0, a: 0 }, raft: 0, seen: {}, drift: [], dead: {}, rescue: 0, play: 0 };
}
export const hasSave = () => { const s = rd(SAVE); return s && s.v === 2 && !s.ended ? s : null; };
export function save(force) { const S = G.S; if (!S || G.menu || S.ended) return; if (!force && ((G.mode !== 'play' && G.mode !== 'pause') || S.hp <= 0 || G.cine)) return; if (G.shotList) S.shots = G.shotList().map(s => ({ id: s.id, x: s.x, z: s.z })); const p = G.player; if (p) { S.x = p.x; S.z = p.z; S.yaw = p.yaw; } G.saveOk = wr(SAVE, S); }
export function wipe() { try { localStorage.removeItem(SAVE); } catch (e) { /* gesperrt */ } }
export const day = () => Math.floor(G.S.t / 24) + 1, hour = () => G.S.t % 24; export const isNight = () => { const h = hour(); return h >= 20 || h < 5.3; };
export const D = () => DIFF[G.S.diff] || DIFF.normal;
/* Inventar */
G.n = id => G.S.inv[id] || 0; G.has = id => G.n(id) > 0; G.cap = id => (ITEMS[id].tool || ITEMS[id].key) ? 99 : (G.has('rucksack') ? BAL.stackPack : BAL.stack);
/* Platz im Rucksack; full() meldet sich, wenn keiner mehr da ist */
G.room = id => Math.max(0, G.cap(id) - G.n(id)); G.full = (id, n) => { if (G.room(id) >= (n || 1)) return false; G.ui.toast(ITEMS[id].nm + ': mehr kannst du nicht tragen.', 'warn'); G.fx.sfx('error'); return true; };
G.give = (id, n, quiet, still) => { n = n || 1; const S = G.S, c = Math.max(0, G.cap(id) - G.n(id)), k = Math.min(n, c); if (k > 0) { S.inv[id] = G.n(id) + k; if (!still) { count(id, k); count('items', k); } G.dirtyInv = true; if (!quiet) G.ui.gain(id, k); const w = ITEMS[id].wpn; if (w && (!S.wpn || (ITEMS[S.wpn].wpn.dmg < w.dmg))) S.wpn = id; } if (k < n) G.ui.toast(ITEMS[id].nm + ': mehr kannst du nicht tragen.', 'warn'); return k; };
G.take = (id, n) => { const S = G.S; S.inv[id] = Math.max(0, G.n(id) - (n || 1)); if (!S.inv[id]) { delete S.inv[id]; if (S.wpn === id) { S.wpn = null; for (const k in S.inv) if (ITEMS[k].wpn && (!S.wpn || ITEMS[k].wpn.dmg > ITEMS[S.wpn].wpn.dmg)) S.wpn = k; } } G.dirtyInv = true; };
G.afford = c => { for (const k in c) if (G.n(k) < c[k]) return false; return true; }; G.pay = c => { for (const k in c) G.take(k, c[k]); };
/* Zaehler, Tagesaufgaben, Erfolge */
export function count(k, n) {
  const S = G.S; n = n === undefined ? 1 : n; S.st[k] = (S.st[k] || 0) + n; for (const q of S.tasks) if (q.k === k && !q.ok) { q.p = Math.min(q.n, q.p + n); if (q.p >= q.n) { q.ok = 1; S.energy = Math.min(100, S.energy + 15); G.ui.toast('Tagesaufgabe erledigt: ' + q.nm, 'good'); G.fx.sfx('quest'); } }
  if (S.st.items >= 150) ach('collector'); if (S.st.holz >= 60) ach('woodcutter'); if (S.st.boar >= 5) ach('hunter');
}
G.count = count;
export function rollTasks() { const p = TASKS.slice(), r = []; while (r.length < 3) { const q = p.splice(Math.floor(Math.random() * p.length), 1)[0]; r.push({ nm: q.nm, n: q.n, k: q.k, p: 0, ok: 0 }); } G.S.tasks = r; G.S.taskDay = day(); }
export function ach(id) { if (META.achievements[id]) return; META.achievements[id] = Date.now(); saveMeta(); const a = ACHIEVEMENTS.find(x => x.id === id); if (a) G.ui.ach(a); } G.ach = ach;
export function rank() { const p = Object.keys(META.achievements).length * 10 + META.wins * 15 + Math.min(META.bestDay, 20) * 2; let i = 0; while (i < RANKS.length - 1 && p >= RANKS[i + 1][0]) i++; return { p, nm: RANKS[i][1], nx: RANKS[i + 1] || null, lo: RANKS[i][0] }; }
export function endRun(won) { const S = G.S; S.ended = 1; META.runs++; META.totalDays += day(); META.bestDay = Math.max(META.bestDay, day()); META.totalItems += S.st.items || 0; META.totalWood += S.st.holz || 0; if (S.f.segelort) META.cavesExplored++; if (S.f.gipfel) META.peaksReached++; if (won) { META.wins++; META.endings[won] = (META.endings[won] || 0) + 1; ach('first_win'); if (day() <= 5) ach('win_fast'); if (won === 'signal') ach('win_signal'); if (won === 'funk') ach('win_radio'); if (won === 'bleiben') ach('win_stay'); if (META.fastestWin === null || day() < META.fastestWin) META.fastestWin = day(); if (META.wins >= 5) ach('survivor'); } saveMeta(); wipe(); }
/* Supporter-Codes: nur Pruefsummen im Quelltext */
export function redeem(code) { const s = (code || '').trim().toUpperCase() + 'gestrandet_2024_xK9'; let h = 0; for (let i = 0; i < s.length; i++) h = ((h << 5) - h + s.charCodeAt(i)) | 0; if (SUPPORTER_HASHES.indexOf(('00000000' + (h >>> 0).toString(16)).slice(-8)) < 0) return false; META.supporter = true; saveMeta(); return true; }
