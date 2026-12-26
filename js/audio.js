// Gestrandet – gesamter Ton, prozedural (Web Audio API, keine Dateien, keine Imports).
//
// Aufbau:
//  1. Kleine DSP-Werkzeuge in reinem JS (gefiltertes Rauschen, Moden-Resonatoren, Stimmen)
//  2. REZEPTE: jeder Einmal-Klang wird einmal in 1–4 Varianten berechnet und dann nur noch
//     abgespielt (Tonhoehe/Lautstaerke leicht zufaellig). Das spart auf dem Handy viel CPU.
//  3. Ambiente-Schichten: Dauerquellen laufen nur, solange sie hoerbar sind.
//  4. Musik: generative Stuecke mit langen Pausen, eigene Gefahren-Trommel.
//  5. Kontext-Verwaltung (iOS: Geste, 'interrupted', haengende Uhr).
//
// sfx(name,{vol,pan,dist}): dist in Metern (0 = beim Spieler, ab etwa 40 m kaum noch hoerbar).
// Donner: dist 0..1 (0 = Einschlag nebenan, 1 = weit weg) ODER Meter (>1, 3000 m = ganz fern).

// ---------------------------------------------------------------- Hilfen
const PI2 = Math.PI * 2;
const rnd = (a, b) => a + Math.random() * (b - a);
const wahl = (a) => a[Math.floor(Math.random() * a.length)];
const klemm = (x, a, b) => (x < a ? a : x > b ? b : x);
const zahl = (x, d) => (typeof x === 'number' && isFinite(x) ? x : d);
const mtof = (m) => 440 * Math.pow(2, (m - 69) / 12);

// Huellkurven: Funktionen von (t in s, u 0..1)
const stoss = (a, d) => (t) => (t < a ? t / a : Math.exp(-(t - a) / d));
const bogen = (p) => (t, u) => Math.pow(Math.sin(Math.PI * klemm(u, 0, 1)), p || 1);
const huell = (a, h, r) => (t) => (t < a ? t / a : t < a + h ? 1 : Math.max(0, 1 - (t - a - h) / r));
const gleit = (a, b, p) => (u) => a * Math.pow(b / a, p ? Math.pow(u, p) : u);

// Gefiltertes Rauschen (oder Signal opt.src) in o hineinmischen.
// opt: k 'w'|'p'|'b' Rauschfarbe, typ 'lp'|'bp'|'hp', f Zahl|fn(u), q, g, env fn(t,u)
function rausch(o, R, t0, dur, opt) {
  const i0 = Math.floor(t0 * R), n = Math.min(Math.floor(dur * R), o.length - i0);
  const src = opt.src || null, k = opt.k || 'w', typ = opt.typ || 'bp';
  const g = zahl(opt.g, 1), env = opt.env || null, kq = 1 / zahl(opt.q, 0.7);
  const fFest = typeof opt.f === 'number';
  let ic1 = 0, ic2 = 0, a1 = 0, a2 = 0, a3 = 0, b0 = 0, b1 = 0, b2 = 0, br = 0;
  for (let i = 0; i < n; i++) {
    if ((i & 31) === 0 && (i === 0 || !fFest)) {
      const f = klemm(fFest ? opt.f : opt.f(i / n), 15, R * 0.46);
      const gg = Math.tan(Math.PI * f / R);
      a1 = 1 / (1 + gg * (gg + kq)); a2 = gg * a1; a3 = gg * a2;
    }
    let x;
    if (src) x = src[i] || 0;
    else {
      x = Math.random() * 2 - 1;
      if (k === 'p') {
        b0 = 0.99765 * b0 + x * 0.0990460; b1 = 0.963 * b1 + x * 0.2965164; b2 = 0.57 * b2 + x * 1.0526913;
        x = (b0 + b1 + b2 + x * 0.1848) * 0.3;
      } else if (k === 'b') { br = (br + 0.03 * x) / 1.03; x = br * 6; }
    }
    const v3 = x - ic2, v1 = a1 * ic1 + a2 * v3, v2 = ic2 + a2 * ic1 + a3 * v3;
    ic1 = 2 * v1 - ic1; ic2 = 2 * v2 - ic2;
    const y = typ === 'lp' ? v2 : typ === 'hp' ? x - kq * v1 - v2 : v1 * kq;
    o[i0 + i] += y * g * (env ? env(i / R, i / n) : 1);
  }
}

// Modale Resonatoren: kurzer Rausch-Anschlag regt gedaempfte Eigenschwingungen an (Holz, Stein, Metall)
function moden(o, R, t0, liste, g, exc) {
  const i0 = Math.floor(t0 * R), ne = Math.max(2, Math.floor((exc || 0.002) * R));
  const ex = new Float32Array(ne);
  for (let i = 0; i < ne; i++) ex[i] = (Math.random() * 2 - 0.92) * (1 - i / ne) / Math.sqrt(ne);
  for (let m = 0; m < liste.length; m++) {
    const f = liste[m][0], tau = liste[m][2];
    if (f > R * 0.45) continue;
    const w = PI2 * f / R, r = Math.exp(-1 / (tau * R)), c = 2 * r * Math.cos(w), rr = r * r;
    const a = liste[m][1] * g * Math.sin(w), n = Math.min(Math.floor(tau * 7 * R) + ne, o.length - i0);
    let y1 = 0, y2 = 0;
    for (let i = 0; i < n; i++) {
      const y = (i < ne ? ex[i] : 0) + c * y1 - rr * y2;
      y2 = y1; y1 = y; o[i0 + i] += y * a;
    }
  }
}
// Moden leicht verstimmen, damit jede Variante ein anderes Stueck Material ist
const streu = (l, s, f) => l.map((m) => [m[0] * (f || 1) * rnd(1 - s, 1 + s), m[1] * rnd(0.6, 1.3), m[2] * rnd(0.8, 1.2)]);
const HOLZ = [[175, 1, 0.055], [318, 0.9, 0.045], [560, 0.7, 0.032], [905, 0.5, 0.022], [1480, 0.35, 0.014], [2350, 0.25, 0.009]];
const STEIN = [[640, 0.5, 0.018], [1260, 0.8, 0.03], [2180, 1, 0.034], [3350, 0.8, 0.026], [4800, 0.5, 0.018], [6700, 0.3, 0.012]];
const METALL = [[820, 0.6, 0.16], [1910, 1, 0.22], [2870, 0.7, 0.16], [4210, 0.5, 0.1], [6130, 0.3, 0.06]];

// Klang mit gleitender Frequenz; form(p) = Wellenform ueber Phase 0..1
const SIN = (p) => Math.sin(PI2 * p);
const WEICH = (p) => Math.sin(PI2 * p) + 0.22 * Math.sin(2 * PI2 * p) + 0.07 * Math.sin(3 * PI2 * p);
const SAEGE = (p) => 1 - 2 * p;
function ton(o, R, t0, dur, f, env, g, form) {
  const i0 = Math.floor(t0 * R), n = Math.min(Math.floor(dur * R), o.length - i0);
  const w = form || SIN, fest = typeof f === 'number';
  let p = 0;
  for (let i = 0; i < n; i++) {
    const u = i / n;
    p += (fest ? f : f(u)) / R; p -= Math.floor(p);
    o[i0 + i] += w(p) * g * env(i / R, u);
  }
}

// Tier-/Menschenstimme: rauer Glottis-Ton durch Formanten
// opt: rauh 0..1 (Zufall je Periode), hauch (Rauschanteil), form [[f,amp,q],...]
function stimme(o, R, t0, dur, f, env, g, opt) {
  const n = Math.floor(dur * R), s = new Float32Array(n), rauh = opt.rauh || 0, hauch = opt.hauch || 0;
  let p = 0, amp = 1, det = 1;
  for (let i = 0; i < n; i++) {
    const u = i / n;
    p += f(u) * det / R;
    if (p >= 1) { p -= 1; amp = 1 - Math.random() * rauh; det = 1 + (Math.random() - 0.5) * rauh * 0.35; }
    const puls = p < 0.6 ? Math.sin(Math.PI * p / 0.6) : -1.1 * Math.sin(Math.PI * (p - 0.6) / 0.4);
    s[i] = (puls * amp * (1 - hauch) + (Math.random() * 2 - 1) * hauch * (0.4 + 0.6 * amp)) * env(i / R, u);
  }
  opt.form.forEach((m) => rausch(o, R, t0, dur, { src: s, typ: 'bp', f: m[0], q: m[2], g: g * m[1] }));
}

// Fluessigkeitsblase: Tonhoehe steigt beim Aufstieg
function blase(o, R, t0, f, g, tau) {
  ton(o, R, t0, tau * 6, (u) => f * (1 + 0.9 * u), stoss(0.002, tau), g);
}

// Knackser (Feuer, Splitter, Kies)
function knacks(o, R, t, f, g, tau) {
  rausch(o, R, t, tau * 6, { f: f, q: rnd(0.8, 2.5), g: g, env: stoss(0.0004, tau) });
}

// Lautheit angleichen: lautestes 60-ms-Fenster (Bass abgewertet wie Ohr/Handylautsprecher) auf ziel bringen
function pegel(o, R, ziel) {
  const w = Math.floor(0.06 * R), a = Math.exp(-PI2 * 420 / R), tief = PI2 * 45 / R;
  let l1 = 0, l2 = 0, ls = 0, sum = 0, max = 1e-9, c = 0;
  for (let i = 0; i < o.length; i++) {
    if (!isFinite(o[i])) o[i] = 0;
    ls += (o[i] - ls) * tief; o[i] -= ls; // unhoerbaren Tiefstbass entfernen
    l1 = a * l1 + (1 - a) * o[i];
    const m = o[i] - l1; l2 = a * l2 + (1 - a) * m;
    const h = m - l2;
    sum += h * h;
    if (++c === w || i === o.length - 1) { max = Math.max(max, sum / w); sum = 0; c = 0; }
  }
  const g = ziel / Math.sqrt(max), aus = Math.min(o.length, Math.floor(0.012 * R));
  for (let i = 0; i < o.length; i++) {
    let x = o[i] * g;
    const b = Math.abs(x);
    if (b > 0.5) x = (x < 0 ? -1 : 1) * (0.5 + 0.42 * Math.tanh((b - 0.5) / 0.42)); // weiche Saettigung
    const rest = o.length - 1 - i;
    o[i] = rest < aus ? x * rest / aus : x;
  }
}

// ---------------------------------------------------------------- Rezepte
// n Varianten, d Dauer (s), R Abtastrate, lv Ziel-Lautheit, h Hallanteil, f(o,R,v)
const REZ = {
  // --- Werkzeug
  chop: { n: 4, d: 0.45, lv: 0.23, h: 0.12, f(o, R) {
    moden(o, R, 0.002, streu(HOLZ, 0.09), 1.5, 0.003);
    rausch(o, R, 0, 0.03, { typ: 'hp', f: 2200, g: 0.5, env: stoss(0.0006, 0.005) });
    rausch(o, R, 0.001, 0.12, { k: 'p', typ: 'lp', f: 700, g: 0.7, env: stoss(0.001, 0.022) });
    ton(o, R, 0, 0.2, gleit(190, 95, 0.5), stoss(0.002, 0.035), 0.2);
    for (let i = 0; i < 6; i++) knacks(o, R, rnd(0.03, 0.2), rnd(1400, 4200), rnd(0.05, 0.22), rnd(0.002, 0.005));
  } },
  stone: { n: 4, d: 0.55, lv: 0.2, h: 0.18, f(o, R) {
    moden(o, R, 0.001, streu(STEIN, 0.1), 1.2, 0.0015);
    rausch(o, R, 0, 0.1, { typ: 'bp', f: 1900, q: 0.6, g: 0.6, env: stoss(0.0005, 0.014) });
    ton(o, R, 0, 0.12, gleit(210, 110), stoss(0.001, 0.028), 0.45);
    for (let i = 0; i < 9; i++) moden(o, R, 0.06 + Math.pow(Math.random(), 1.4) * 0.38, streu(STEIN.slice(1, 5), 0.2, rnd(1, 1.5)).map((m) => [m[0], m[1], m[2] * 0.3]), rnd(0.04, 0.2), 0.001);
  } },
  craft: { n: 3, d: 0.95, lv: 0.13, h: 0.08, f(o, R) {
    [0.0, 0.17].forEach((t, i) => { moden(o, R, t + rnd(0, 0.02), streu(HOLZ, 0.08, 1.7 + i * 0.2), 0.9, 0.002); knacks(o, R, t, 2600, 0.15, 0.004); });
    // Seil wird festgezogen: ruckelndes Knarzen
    let t = 0.36; while (t < 0.72) { knacks(o, R, t, 700 + 1500 * (t - 0.3), rnd(0.12, 0.3), 0.004); t += rnd(0.011, 0.024); }
    rausch(o, R, 0.34, 0.4, { k: 'p', f: gleit(900, 2100), q: 0.9, g: 0.25, env: bogen(1.5) });
    moden(o, R, 0.78, streu(HOLZ, 0.08, 1.3), 1.0, 0.003);
  } },
  build: { n: 3, d: 1.15, lv: 0.19, h: 0.16, f(o, R) {
    [0, 0.29, 0.55].forEach((t, i) => {
      const s = t + rnd(-0.01, 0.015) + 0.01;
      moden(o, R, s, streu(HOLZ, 0.06, 0.82 + i * 0.07), 1.4 + i * 0.15, 0.003);
      moden(o, R, s, streu(STEIN, 0.1, 0.8), 0.16, 0.001);
      ton(o, R, s, 0.2, gleit(170, 82, 0.5), stoss(0.002, 0.04), 0.22);
    });
    for (let t = 0.72; t < 1; t += rnd(0.014, 0.035)) knacks(o, R, t, rnd(500, 900), rnd(0.06, 0.16), 0.006);
  } },
  swing: { n: 3, d: 0.32, lv: 0.075, h: 0.03, f(o, R) {
    rausch(o, R, 0, 0.3, { k: 'p', f: (u) => 380 + 1500 * Math.sin(Math.PI * Math.pow(u, 0.8)), q: 1.3, g: 1, env: bogen(2.2) });
    rausch(o, R, 0.05, 0.2, { typ: 'hp', f: 3500, g: 0.09, env: bogen(2) });
  } },
  throw: { n: 2, d: 0.4, lv: 0.085, h: 0.04, f(o, R) {
    rausch(o, R, 0, 0.09, { f: 1700, q: 0.7, g: 0.35, env: stoss(0.01, 0.022) });
    rausch(o, R, 0.05, 0.34, { k: 'p', f: gleit(650, 2300), q: 2.2, g: 1.2, env: bogen(1.6) });
    for (let i = 0; i < 6; i++) rausch(o, R, 0.08 + i * 0.045, 0.045, { f: 900 + i * 180, q: 1.5, g: 0.35 * (1 - i / 7), env: bogen(1) });
  } },
  dodge: { n: 3, d: 0.5, lv: 0.09, h: 0.03, f(o, R) {
    rausch(o, R, 0, 0.24, { k: 'p', f: gleit(500, 1300), q: 0.9, g: 0.8, env: bogen(1.6) });
    for (let i = 0; i < 26; i++) knacks(o, R, 0.12 + Math.random() * 0.26, rnd(900, 3800), rnd(0.05, 0.22), rnd(0.002, 0.007));
    ton(o, R, 0.2, 0.15, gleit(130, 70), stoss(0.004, 0.035), 0.5);
    rausch(o, R, 0.2, 0.2, { k: 'p', typ: 'lp', f: 480, g: 0.6, env: stoss(0.004, 0.04) });
  } },
  // --- Gegenstaende, Essen
  pickup: { n: 4, d: 0.3, lv: 0.085, h: 0.02, f(o, R) {
    rausch(o, R, 0, 0.14, { f: gleit(1300, 2600), q: 0.8, g: 0.35, env: bogen(1.3) });
    for (let i = 0; i < 10; i++) knacks(o, R, Math.random() * 0.15, rnd(1500, 4500), rnd(0.05, 0.2), 0.003);
    moden(o, R, 0.13, streu(HOLZ, 0.12, 1.5), 0.45, 0.004);
    rausch(o, R, 0.13, 0.1, { k: 'p', typ: 'lp', f: 600, g: 0.5, env: stoss(0.003, 0.02) });
  } },
  eat: { n: 3, d: 1.05, lv: 0.1, h: 0, f(o, R) {
    [0.01, 0.34, 0.64].forEach((t0, i) => {
      const f = [1700, 1100, 800][i];
      for (let j = 0; j < 22; j++) knacks(o, R, t0 + Math.pow(Math.random(), 1.5) * 0.14, f * rnd(0.6, 1.8), rnd(0.1, 0.45) * (1 - i * 0.22), rnd(0.002, 0.006));
      rausch(o, R, t0, 0.16, { k: 'p', f: f * 0.45, q: 1.6, g: 0.7, env: stoss(0.012, 0.035) });
    });
    rausch(o, R, 0.86, 0.14, { k: 'p', typ: 'lp', f: 420, g: 0.6, env: bogen(1.5) });
  } },
  drink: { n: 3, d: 1.1, lv: 0.07, h: 0, f(o, R) {
    [0.02, 0.33, 0.64].forEach((t0) => {
      const f = rnd(210, 270);
      rausch(o, R, t0, 0.13, { k: 'p', f: gleit(900, 420), q: 2, g: 0.5, env: bogen(1) });
      ton(o, R, t0 + 0.07, 0.12, (u) => f * (1 + 1.3 * u * u), bogen(1.4), 0.55, WEICH);
      ton(o, R, t0 + 0.15, 0.07, (u) => f * (2.1 + 1.2 * u), bogen(1.6), 0.18);
      blase(o, R, t0 + rnd(0.02, 0.1), rnd(500, 900), 0.12, 0.012);
    });
  } },
  bubble: { n: 4, d: 0.55, lv: 0.08, h: 0.08, f(o, R) {
    let t = 0; for (let i = 0; i < 5; i++) { blase(o, R, t, rnd(320, 950), rnd(0.25, 0.7), rnd(0.012, 0.024)); t += rnd(0.03, 0.12); }
    rausch(o, R, 0, 0.35, { k: 'p', f: 700, q: 0.8, g: 0.08, env: bogen(1) });
  } },
  splash: { n: 3, d: 1.1, lv: 0.14, h: 0.12, f(o, R) {
    rausch(o, R, 0, 0.55, { k: 'p', typ: 'lp', f: gleit(4200, 500), g: 1, env: stoss(0.012, 0.1) });
    rausch(o, R, 0.03, 0.8, { typ: 'bp', f: gleit(2300, 4200), q: 0.6, g: 0.28, env: stoss(0.06, 0.17) });
    for (let i = 0; i < 26; i++) blase(o, R, 0.05 + Math.pow(Math.random(), 1.3) * 0.75, rnd(450, 2600), rnd(0.03, 0.16), rnd(0.005, 0.014));
  } },
  // --- Feuer
  fire_lit: { n: 2, d: 1.9, lv: 0.14, h: 0.08, f(o, R) {
    [0, 0.16].forEach((t) => { moden(o, R, t, streu(STEIN, 0.08, 1.3), 0.35, 0.001); rausch(o, R, t, 0.09, { typ: 'hp', f: 3800, g: 0.35, env: stoss(0.004, 0.018) }); });
    rausch(o, R, 0.28, 1.6, { k: 'p', typ: 'lp', f: (u) => 260 + 1300 * Math.sin(Math.PI * Math.pow(u, 0.45)), g: 1.3, env: (t, u) => Math.pow(Math.sin(Math.PI * Math.pow(u, 0.42)), 1.5) * (0.8 + 0.2 * Math.sin(t * 61 + 2 * Math.sin(t * 23))) });
    for (let i = 0; i < 24; i++) knacks(o, R, 0.4 + Math.random() * 1.4, rnd(900, 5200), rnd(0.08, 0.55), rnd(0.001, 0.004));
  } },
  extinguish: { n: 2, d: 2.0, lv: 0.11, h: 0.08, f(o, R) {
    rausch(o, R, 0, 1.95, { typ: 'bp', f: gleit(5200, 1900), q: 0.5, g: 0.8, env: (t) => Math.min(1, t / 0.03) * (0.75 * Math.exp(-t / 0.28) + 0.25 * Math.exp(-t / 0.75)) });
    rausch(o, R, 0, 0.3, { k: 'p', typ: 'lp', f: 600, g: 0.8, env: stoss(0.01, 0.06) });
    for (let i = 0; i < 60; i++) knacks(o, R, Math.pow(Math.random(), 1.5) * 1.7, rnd(2000, 6000), rnd(0.03, 0.2), 0.002);
  } },
  // --- Kampf
  hit: { n: 4, d: 0.35, lv: 0.24, h: 0.05, f(o, R) {
    rausch(o, R, 0, 0.2, { k: 'p', typ: 'lp', f: gleit(1600, 260, 0.5), g: 1.3, env: stoss(0.001, 0.035) });
    ton(o, R, 0, 0.22, gleit(230, 88, 0.45), stoss(0.002, 0.04), 0.4, WEICH);
    rausch(o, R, 0.012, 0.12, { f: rnd(750, 1100), q: 1.6, g: 1.1, env: stoss(0.004, 0.026) });
    rausch(o, R, 0, 0.02, { typ: 'hp', f: 2500, g: 0.35, env: stoss(0.0005, 0.003) });
  } },
  hurt: { n: 4, d: 0.6, lv: 0.17, h: 0.04, f(o, R) {
    rausch(o, R, 0, 0.15, { k: 'p', typ: 'lp', f: 700, g: 1.1, env: stoss(0.001, 0.028) });
    ton(o, R, 0, 0.18, gleit(180, 85, 0.5), stoss(0.002, 0.035), 0.3, WEICH);
    const f0 = rnd(118, 138), d = rnd(0.24, 0.36);
    stimme(o, R, 0.05, d, (u) => f0 * (1.25 - 0.5 * u + 0.1 * Math.sin(u * 5)), (t, u) => Math.min(1, t / 0.018) * Math.pow(1 - u, 1.2), 1.8,
      { rauh: 0.3, hauch: 0.24, form: [[rnd(540, 640), 1, 5], [rnd(980, 1150), 0.7, 7], [2450, 0.28, 8], [240, 0.2, 2]] });
    rausch(o, R, 0.05 + d * 0.7, 0.2, { k: 'p', f: 1300, q: 0.8, g: 0.14, env: bogen(1.2) });
  } },
  // --- Tiere
  boar: { n: 4, d: 0.95, lv: 0.13, h: 0.1, f(o, R, v) {
    const form = [[290, 1, 3], [780, 0.8, 5], [1650, 0.4, 5], [2700, 0.2, 5]];
    if (v === 3) { // Quieken
      stimme(o, R, 0, 0.8, (u) => 420 + 620 * Math.sin(Math.PI * Math.pow(u, 0.55)) + 45 * Math.sin(u * 70), (t, u) => Math.min(1, t / 0.03) * Math.pow(1 - u, 0.7), 0.8,
        { rauh: 0.5, hauch: 0.2, form: [[1050, 1, 2.5], [2300, 0.8, 4], [3500, 0.4, 4]] });
      return;
    }
    let t = 0; const z = [2, 3, 1][v];
    for (let i = 0; i < z; i++) {
      const d = z === 1 ? 0.7 : rnd(0.17, 0.27), f0 = rnd(62, 88);
      stimme(o, R, t, d, (u) => f0 * (1 + 0.45 * Math.sin(Math.PI * u)), (s, u) => Math.min(1, s / 0.025) * Math.pow(Math.sin(Math.PI * (0.12 + 0.88 * u)), 0.7), 1,
        { rauh: 0.75, hauch: 0.36, form: form.map((m) => [m[0] * rnd(0.9, 1.12), m[1], m[2]]) });
      rausch(o, R, t, d, { k: 'p', f: 1100, q: 1, g: 0.2, env: bogen(1) });
      t += d + rnd(0.05, 0.11);
    }
  } },
  hiss: { n: 3, d: 1.35, lv: 0.1, h: 0.05, f(o, R) {
    const m = rnd(17, 24), e = (t, u) => Math.min(1, t / 0.12) * Math.pow(1 - u, 0.7) * (0.82 + 0.18 * Math.sin(PI2 * m * t + 3 * Math.sin(t * 9)));
    rausch(o, R, 0, 1.3, { f: gleit(5600, 4300), q: 0.8, g: 0.8, env: e });
    rausch(o, R, 0, 1.3, { f: 2300, q: 1.6, g: 0.25, env: e });
    for (let i = 0; i < 14; i++) knacks(o, R, 0.1 + i * 0.045 + rnd(0, 0.02), rnd(3000, 5000), 0.12, 0.002); // Rasseln der Schuppen
  } },
  monitor: { n: 3, d: 1.3, lv: 0.125, h: 0.1, f(o, R) {
    const e = (t, u) => Math.min(1, t / 0.09) * Math.pow(1 - u, 0.8);
    const f0 = rnd(30, 38), s = new Float32Array(Math.floor(1.25 * R));
    let p = 0, a = 1;
    for (let i = 0; i < s.length; i++) { // rauer Luftstrom, von der Kehle zerhackt
      const u = i / s.length; p += f0 * (1.3 - 0.5 * u) / R; if (p > 1) { p -= 1; a = rnd(0.5, 1); }
      s[i] = (Math.random() * 2 - 1) * (0.3 + 0.7 * a * Math.exp(-p * 3.2)) * e(i / R, u);
    }
    [[430, 1, 2], [1050, 0.9, 2.2], [2500, 0.55, 1.5], [4300, 0.3, 1]].forEach((m) => rausch(o, R, 0, 1.25, { src: s, f: (u) => m[0] * (1.12 - 0.3 * u), q: m[2], g: m[1] }));
    stimme(o, R, 0.05, 0.9, (u) => 58 - 14 * u, bogen(0.8), 0.45, { rauh: 0.8, hauch: 0.2, form: [[260, 1, 2], [620, 0.5, 3]] });
  } },
  crab: { n: 4, d: 0.5, lv: 0.08, h: 0.03, f(o, R) {
    let t = 0; while (t < 0.42) {
      moden(o, R, t, [[rnd(1900, 2500), 1, 0.006], [rnd(3300, 4300), 0.8, 0.004], [rnd(5200, 6500), 0.4, 0.003]], rnd(0.3, 1), 0.0008);
      t += Math.random() < 0.25 ? rnd(0.06, 0.1) : rnd(0.022, 0.04);
    }
    rausch(o, R, 0, 0.45, { k: 'p', f: 2600, q: 0.7, g: 0.05, env: bogen(1) });
  } },
  // --- Papier, Oberflaeche (alles aus Holz, Stoff, Leder – keine Piepser)
  page: { n: 3, d: 0.62, lv: 0.085, h: 0.02, f(o, R) {
    let a = 0, z = 0;
    const e = (t, u) => { if (Math.random() < 0.012) z = Math.random(); a += (z - a) * 0.02; return a * Math.pow(Math.sin(Math.PI * Math.pow(u, 0.7)), 0.8); };
    rausch(o, R, 0, 0.58, { f: gleit(2400, 4200), q: 0.6, g: 0.9, env: e });
    for (let i = 0; i < 18; i++) knacks(o, R, 0.04 + Math.random() * 0.48, rnd(2200, 6500), rnd(0.08, 0.35), 0.0015);
    rausch(o, R, 0.4, 0.12, { k: 'p', f: 900, q: 0.8, g: 0.4, env: stoss(0.006, 0.025) });
  } },
  click: { n: 3, d: 0.09, lv: 0.085, h: 0, f(o, R) {
    moden(o, R, 0.001, streu(HOLZ, 0.06, 2.1).map((m) => [m[0], m[1], m[2] * 0.45]), 1, 0.0015);
  } },
  open: { n: 2, d: 0.4, lv: 0.07, h: 0.02, f(o, R) {
    rausch(o, R, 0, 0.3, { k: 'p', f: gleit(600, 1900), q: 0.9, g: 0.7, env: bogen(1.4) });
    for (let i = 0; i < 9; i++) knacks(o, R, 0.03 + i * 0.024 + rnd(0, 0.012), 1200 + i * 120, rnd(0.08, 0.2), 0.004);
    moden(o, R, 0.27, streu(HOLZ, 0.05, 1.6), 0.35, 0.002);
  } },
  close: { n: 2, d: 0.34, lv: 0.07, h: 0.02, f(o, R) {
    rausch(o, R, 0, 0.18, { k: 'p', f: gleit(1700, 520), q: 0.9, g: 0.6, env: bogen(1.3) });
    moden(o, R, 0.15, streu(HOLZ, 0.05, 1.0), 0.6, 0.004);
    rausch(o, R, 0.15, 0.12, { k: 'p', typ: 'lp', f: 500, g: 0.6, env: stoss(0.002, 0.025) });
  } },
  error: { n: 2, d: 0.34, lv: 0.09, h: 0, f(o, R) {
    [[0, 1.15], [0.13, 0.92]].forEach((x) => { moden(o, R, x[0], streu(HOLZ.slice(0, 4), 0.03, x[1]).map((m) => [m[0], m[1], m[2] * 0.6]), 1, 0.005); });
  } },
  heartbeat: { n: 2, d: 0.6, lv: 0.14, h: 0, f(o, R) {
    [[0.01, 1], [0.25, 0.7]].forEach((x) => { // Obertoene, damit es auch auf Handylautsprechern da ist
      ton(o, R, x[0], 0.22, gleit(92 * (x[1] < 1 ? 1.15 : 1), 48, 0.5), stoss(0.008, 0.045), x[1], (p) => Math.tanh(2.4 * Math.sin(PI2 * p)) + 0.4 * Math.sin(2 * PI2 * p) + 0.25 * Math.sin(4 * PI2 * p));
      rausch(o, R, x[0], 0.12, { k: 'p', typ: 'lp', f: 480, g: 0.9 * x[1], env: stoss(0.006, 0.025) });
    });
  } },
  // --- Grosse Ereignisse
  donner_nah: { n: 2, d: 6.5, R: 22050, lv: 0.34, h: 0.35, f(o, R) {
    for (let i = 0, t = 0; i < 16; i++) { // Zerreissen der Luft
      rausch(o, R, t, 0.16, { typ: 'hp', f: rnd(500, 2200), g: rnd(0.3, 1) * Math.exp(-t * 2.2), env: stoss(0.001, rnd(0.008, 0.035)) });
      t += rnd(0.012, 0.07);
    }
    rausch(o, R, 0.05, 1.2, { k: 'p', typ: 'lp', f: gleit(2600, 260, 0.6), g: 1.5, env: stoss(0.01, 0.24) });
    let t = 0.3; while (t < 4.6) { const st = Math.exp(-t * 0.5); rausch(o, R, t, 1.8, { k: 'b', typ: 'lp', f: rnd(170, 520) * (0.5 + st * 0.6), g: rnd(0.5, 1.3) * st, env: bogen(rnd(0.8, 1.8)) }); t += rnd(0.18, 0.5); }
  } },
  donner_fern: { n: 2, d: 7.5, R: 16000, lv: 0.15, h: 0.5, f(o, R) {
    let t = 0; while (t < 5) { rausch(o, R, t, rnd(1.4, 2.4), { k: 'b', typ: 'lp', f: rnd(130, 330), g: rnd(0.35, 1) * Math.sin(Math.PI * Math.pow((t + 0.7) / 6.2, 0.6)), env: bogen(rnd(1, 2)) }); t += rnd(0.25, 0.6); }
  } },
  ship: { n: 1, d: 5.2, R: 22050, lv: 0.13, h: 0.7, f(o, R) {
    const e = huell(0.35, 3.1, 1.4), s = new Float32Array(Math.floor(5 * R));
    [87.3, 88.0, 110.4, 131.2].forEach((f, i) => ton(s, R, 0, 4.9, (u) => f * (1 - 0.03 * Math.exp(-u * 30) - 0.02 * Math.max(0, u - 0.72)), e, [0.6, 0.5, 0.45, 0.25][i], SAEGE));
    rausch(o, R, 0, 5, { src: s, typ: 'lp', f: (u) => 240 + 620 * Math.min(1, u * 9) * (u > 0.7 ? 1 - (u - 0.7) * 2.6 : 1), q: 0.9, g: 1 });
    rausch(o, R, 0, 4.8, { k: 'p', f: 520, q: 0.8, g: 0.12, env: e });
  } },
  flare: { n: 1, d: 3.4, lv: 0.14, h: 0.3, f(o, R) {
    ton(o, R, 0, 0.2, gleit(230, 70, 0.5), stoss(0.001, 0.04), 1, WEICH);
    rausch(o, R, 0, 0.25, { k: 'p', typ: 'lp', f: gleit(5000, 500), g: 1.4, env: stoss(0.001, 0.045) });
    rausch(o, R, 0.04, 3.3, { f: (u) => 1300 + 2100 * Math.sin(Math.PI * Math.pow(u, 0.5)), q: 1.1, g: 0.8, env: (t) => Math.min(1, t / 0.12) * Math.exp(-t / 0.95) * (0.85 + 0.15 * Math.sin(t * 95)) });
    for (let i = 0; i < 45; i++) { const t = 0.4 + Math.random() * 2.7; knacks(o, R, t, rnd(2500, 6500), rnd(0.05, 0.28) * Math.exp(-t * 0.5), 0.0015); }
  } },
  radio: { n: 1, d: 4.2, R: 22050, lv: 0.08, h: 0.03, f(o, R) {
    const e = huell(0.05, 3.7, 0.35), s = new Float32Array(Math.floor(4.15 * R));
    let w = 0.6, z = 0.6;
    rausch(s, R, 0, 4.1, { k: 'w', typ: 'bp', f: 1500, q: 0.6, g: 0.55, env: () => { if (Math.random() < 0.0006) z = rnd(0.25, 1); w += (z - w) * 0.002; return w; } });
    ton(s, R, 0, 4.1, (u) => 900 + 700 * Math.sin(u * 5 + 1) * Math.exp(-u * 4) , (t, u) => 0.07 * Math.exp(-u * 7), 1); // Pfeifen beim Einstellen
    const d = 0.075; let t = 0.95; // SOS, schwach und schwankend
    '...---...'.split('').forEach((c, i) => {
      if (i === 3 || i === 6) t += 2 * d;
      const l = c === '.' ? d : 3 * d;
      ton(s, R, t, l + 0.008, 640, huell(0.006, l - 0.006, 0.008), rnd(0.2, 0.32), (p) => Math.tanh(1.8 * Math.sin(PI2 * p)));
      t += l + d;
    });
    for (let i = 0; i < 16; i++) knacks(s, R, Math.random() * 3.9, 2000, rnd(0.3, 0.9), 0.002);
    for (let i = 0; i < s.length; i++) s[i] = Math.tanh(s[i] * 1.8) * e(i / R);
    rausch(o, R, 0, 4.1, { src: s, f: 1250, q: 0.8, g: 1 }); // kleiner Lautsprecher
  } },
  atem: { n: 1, d: 3.6, R: 22050, lv: 0.05, h: 0.1, f(o, R) {
    rausch(o, R, 0.05, 1.3, { k: 'p', f: gleit(700, 1250), q: 1.3, g: 0.55, env: bogen(1.6) });
    rausch(o, R, 1.55, 1.95, { k: 'p', f: gleit(950, 420), q: 1.1, g: 0.9, env: (t, u) => Math.pow(Math.sin(Math.PI * Math.pow(u, 0.6)), 1.4) });
  } },
  // --- Schritte
  step_sand: { n: 4, d: 0.24, lv: 0.055, h: 0, f(o, R) {
    rausch(o, R, 0, 0.2, { k: 'p', f: gleit(1100, 1900), q: 0.7, g: 0.6, env: bogen(1.3) });
    for (let i = 0; i < 28; i++) knacks(o, R, 0.01 + Math.random() * 0.15, rnd(1800, 5200), rnd(0.02, 0.14), 0.002);
    rausch(o, R, 0, 0.1, { k: 'p', typ: 'lp', f: 300, g: 0.6, env: stoss(0.006, 0.02) });
  } },
  step_gras: { n: 4, d: 0.26, lv: 0.055, h: 0, f(o, R) {
    rausch(o, R, 0, 0.22, { f: gleit(2600, 4200), q: 0.7, g: 0.3, env: bogen(1.8) });
    rausch(o, R, 0.01, 0.1, { k: 'p', typ: 'lp', f: 420, g: 0.8, env: stoss(0.005, 0.022) });
    for (let i = 0; i < 9; i++) knacks(o, R, Math.random() * 0.17, rnd(1500, 4000), rnd(0.06, 0.26), rnd(0.002, 0.005));
  } },
  step_fels: { n: 4, d: 0.18, lv: 0.055, h: 0.06, f(o, R) {
    moden(o, R, 0.001, streu(STEIN, 0.12, 0.55).map((m) => [m[0], m[1], m[2] * 0.5]), 0.7, 0.003);
    rausch(o, R, 0, 0.09, { k: 'p', f: 850, q: 0.7, g: 0.8, env: stoss(0.001, 0.014) });
    for (let i = 0; i < 6; i++) knacks(o, R, 0.02 + Math.random() * 0.1, rnd(2200, 5000), rnd(0.05, 0.2), 0.002);
  } },
  step_wasser: { n: 4, d: 0.5, lv: 0.07, h: 0.03, f(o, R) {
    rausch(o, R, 0, 0.35, { k: 'p', typ: 'lp', f: gleit(2600, 600), g: 0.7, env: stoss(0.02, 0.06) });
    rausch(o, R, 0.05, 0.4, { f: 2900, q: 0.7, g: 0.14, env: bogen(1.6) });
    for (let i = 0; i < 9; i++) blase(o, R, 0.03 + Math.random() * 0.3, rnd(420, 1900), rnd(0.05, 0.2), rnd(0.006, 0.014));
  } },
  step_holz: { n: 4, d: 0.24, lv: 0.06, h: 0.04, f(o, R) {
    moden(o, R, 0.001, streu(HOLZ, 0.08, 0.75), 0.9, 0.006);
    rausch(o, R, 0, 0.06, { k: 'p', f: 1200, q: 0.7, g: 0.3, env: stoss(0.002, 0.01) });
    if (Math.random() < 0.5) for (let t = 0.07; t < 0.17; t += rnd(0.009, 0.018)) knacks(o, R, t, 620, 0.08, 0.005);
  } },
  // --- Ambiente-Bausteine
  knack: { n: 8, d: 0.09, lv: 0.12, h: 0.02, f(o, R, v) {
    knacks(o, R, 0, rnd(700, 4800), 1, rnd(0.0008, 0.005)); if (v > 4) { knacks(o, R, rnd(0.008, 0.04), rnd(1200, 3800), 0.6, 0.002); moden(o, R, 0, streu(HOLZ, 0.15, 1.6), 0.5, 0.001); }
  } },
  tropfen: { n: 6, d: 0.3, lv: 0.08, h: 1, f(o, R) {
    const f = rnd(620, 1500); blase(o, R, 0.012, f, 0.8, rnd(0.015, 0.03)); knacks(o, R, 0, 3500, 0.2, 0.0015); if (Math.random() < 0.5) blase(o, R, rnd(0.05, 0.12), f * 1.5, 0.25, 0.01);
  } },
  blatt: { n: 4, d: 0.12, lv: 0.07, h: 0.05, f(o, R) {
    rausch(o, R, 0, 0.1, { k: 'p', f: rnd(600, 1500), q: 1.6, g: 1, env: stoss(0.001, rnd(0.008, 0.018)) });
  } },
  // Voegel (erfundene Arten): Taube, Triller, Pfeifer, Kraechzer, Klopfer, Schwaetzer
  taube: { n: 2, d: 2.1, R: 22050, lv: 0.07, h: 0.5, f(o, R) {
    const f = rnd(400, 470);
    [[0, 0.3, 1.06], [0.42, 0.7, 1], [1.25, 0.7, 0.97]].forEach((x) => {
      ton(o, R, x[0], x[1], (u) => f * x[2] * (0.94 + 0.08 * Math.sin(Math.PI * u)), bogen(0.9), 0.6, WEICH);
      rausch(o, R, x[0], x[1], { f: f * 1.5, q: 2, g: 0.09, env: bogen(1) });
    });
  } },
  triller: { n: 3, d: 1.5, lv: 0.05, h: 0.5, f(o, R) {
    const f = rnd(2700, 3600), z = 7 + Math.floor(Math.random() * 6);
    for (let i = 0; i < z; i++) ton(o, R, i * 0.105 + rnd(0, 0.008), 0.075, (u) => f * (1 - i * 0.018) * (1.16 - 0.34 * u + 0.05 * Math.sin(u * 26)), bogen(1.3), 0.4 + 0.6 * Math.sin(Math.PI * (i + 1) / (z + 1)), WEICH);
  } },
  pfeifer: { n: 3, d: 1.7, lv: 0.05, h: 0.6, f(o, R) {
    const f = rnd(1500, 2000), b = rnd(1.2, 1.5);
    ton(o, R, 0, 0.55, (u) => f * (1 + 0.03 * Math.sin(u * 40)) * (1 + 0.05 * u), bogen(0.9), 0.7, WEICH);
    ton(o, R, 0.66, 0.24, gleit(f * b, f * b * 1.12), bogen(1.2), 0.8, WEICH);
    ton(o, R, 0.95, 0.6, (u) => f * b * (1.05 - 0.28 * u) * (1 + 0.012 * Math.sin(u * 95)), bogen(1.1), 0.7, WEICH);
  } },
  kraechz: { n: 3, d: 1.0, lv: 0.055, h: 0.6, f(o, R) {
    const z = 1 + Math.floor(Math.random() * 3), f = rnd(520, 700);
    for (let i = 0; i < z; i++) stimme(o, R, i * 0.31, 0.27, (u) => f * (1.15 - 0.4 * u), (t, u) => Math.min(1, t / 0.02) * Math.pow(1 - u, 0.6), 1, { rauh: 0.65, hauch: 0.25, form: [[1300, 1, 3], [2500, 0.7, 4], [3900, 0.3, 4]] });
  } },
  klopfer: { n: 2, d: 2.4, R: 22050, lv: 0.055, h: 0.6, f(o, R) {
    const f = rnd(640, 860); let t = 0, s = 0.34;
    while (t < 2.2) { ton(o, R, t, 0.1, (u) => f * (1.12 - 0.2 * u), stoss(0.006, 0.02), 0.5 + 0.4 * (1 - s / 0.34), WEICH); t += s; s = Math.max(0.09, s * 0.86); }
  } },
  schwatz: { n: 4, d: 1.6, lv: 0.045, h: 0.5, f(o, R) {
    let t = 0; while (t < 1.4) {
      const d = rnd(0.05, 0.15), a = rnd(1900, 4200), b = a * rnd(0.65, 1.5), m = rnd(0, 0.1), mf = rnd(20, 70);
      ton(o, R, t, d, (u) => (a + (b - a) * u) * (1 + m * Math.sin(u * mf)), bogen(1.2), rnd(0.3, 1), WEICH); t += d + rnd(0.02, 0.12);
    }
  } },
  seevogel: { n: 3, d: 1.8, lv: 0.055, h: 0.6, f(o, R) {
    const f = rnd(620, 760); let t = 0;
    for (let i = 0; i < 3; i++) { const d = i ? rnd(0.28, 0.4) : 0.55; stimme(o, R, t, d, (u) => f * (0.8 + 0.6 * Math.sin(Math.PI * Math.pow(u, 0.6))), bogen(0.7), 1 - i * 0.2, { rauh: 0.18, hauch: 0.12, form: [[1500, 1, 2.5], [2700, 0.6, 4]] }); t += d + rnd(0.06, 0.14); }
  } },
  frosch: { n: 4, d: 1.2, R: 22050, lv: 0.06, h: 0.35, f(o, R, v) {
    if (v < 2) { // tiefes Quaken: Pulsfolge
      const f = rnd(270, 380); for (let i = 0; i < 2; i++) for (let j = 0; j < 11; j++) moden(o, R, i * 0.5 + j * 0.027, [[f, 1, 0.012], [f * 2.4, 0.7, 0.008], [f * 4.1, 0.3, 0.005]], 0.4 + 0.6 * Math.sin(Math.PI * (j + 1) / 12), 0.002);
    } else { // heller Ruf
      const f = rnd(900, 1300); for (let i = 0; i < 3; i++) ton(o, R, i * 0.3, 0.12, (u) => f * (0.9 + 0.35 * u), (t, u) => Math.sin(Math.PI * u) * (0.7 + 0.3 * Math.sin(t * 520)), 0.7, WEICH);
    }
  } },
  fernruf: { n: 2, d: 3.2, R: 22050, lv: 0.05, h: 1, f(o, R) {
    const f = rnd(300, 380);
    ton(o, R, 0, 2.6, (u) => f * (0.82 + 0.42 * Math.sin(Math.PI * Math.pow(u, 0.5))) * (1 + 0.012 * Math.sin(u * 60)), (t, u) => Math.pow(Math.sin(Math.PI * Math.pow(u, 0.7)), 1.3), 0.7, WEICH);
    rausch(o, R, 0, 2.6, { f: f * 2, q: 3, g: 0.12, env: bogen(1.3) });
  } },
  // --- Trommeln der Gefahrenmusik
  trommel: { n: 3, d: 1.1, R: 22050, lv: 0.2, h: 0.35, f(o, R) {
    ton(o, R, 0, 1, (u) => 62 + 48 * Math.exp(-u * 26), stoss(0.004, 0.2), 0.8, (p) => Math.tanh(1.7 * Math.sin(PI2 * p)) + 0.18 * Math.sin(3 * PI2 * p));
    moden(o, R, 0, streu([[128, 0.8, 0.1], [196, 0.6, 0.07], [287, 0.4, 0.05], [410, 0.25, 0.03]], 0.03), 1.3, 0.006);
    rausch(o, R, 0, 0.12, { k: 'p', typ: 'lp', f: 900, g: 0.5, env: stoss(0.002, 0.02) });
  } },
  rand: { n: 3, d: 0.25, lv: 0.07, h: 0.4, f(o, R) { moden(o, R, 0, streu(HOLZ.slice(1), 0.05, 1.2), 1, 0.002); } }
};

// ---------------------------------------------------------------- Musikinstrumente (additiv berechnet)
// art 'filz' = Klavier mit Filzdaempfer, 'zupf' = weiche Darmsaite, 'schale' = Klangschale
function instrument(o, R, f0, art) {
  const zupf = art === 'zupf', schale = art === 'schale', K = schale ? 6 : zupf ? 14 : 11;
  const SV = [1, 2.71, 5.12, 7.9, 11.1, 14.6];
  for (let k = 1; k <= K; k++) {
    const f = schale ? f0 * SV[k - 1] : f0 * k * Math.sqrt(1 + (zupf ? 0.0001 : 0.0004) * k * k);
    if (f > R * 0.44) break;
    let a = schale ? [1, 0.45, 0.2, 0.09, 0.04, 0.02][k - 1] : Math.abs(Math.sin(k * Math.PI * (zupf ? 0.23 : 0.12))) / Math.pow(k, zupf ? 1.25 : 0.95) * Math.exp(-f / (zupf ? 2400 : 1250));
    const tau = schale ? 2.4 / k : (zupf ? 1.25 : 2.1) * Math.pow(220 / f0, 0.4) / (1 + (zupf ? 0.45 : 0.3) * (k - 1));
    for (let s = 0; s < 2; s++) { // zwei leicht verstimmte Saiten -> lebendiges Schweben
      const w = PI2 * f * (1 + (s ? 1 : -1) * (schale ? 0.0009 : 0.00035)) / R, r = Math.exp(-1 / (tau * (s ? 1.35 : 0.65) * R)), c = 2 * r * Math.cos(w), rr = r * r;
      const ph = Math.random() * PI2;
      let y1 = Math.sin(ph - w) / r, y2 = Math.sin(ph - 2 * w) / rr;
      for (let i = 0; i < o.length; i++) { const y = c * y1 - rr * y2; y2 = y1; y1 = y; o[i] += y * a * 0.5; }
    }
  }
  const an = Math.floor((zupf ? 0.0025 : 0.009) * R), n = o.length; // weicher Anschlag, sauberes Ende
  for (let i = 0; i < an; i++) o[i] *= 0.5 - 0.5 * Math.cos(Math.PI * i / an);
  for (let i = 0; i < n * 0.25; i++) o[n - 1 - i] *= i / (n * 0.25);
  if (!schale) rausch(o, R, 0, 0.12, { k: 'p', typ: 'lp', f: zupf ? 1200 : 420, g: zupf ? 0.06 : 0.12, env: stoss(0.003, 0.016) });
}
// Flaechenklang nach dem PADsynth-Gedanken: viele eng gestreute Teiltoene, nahtlose Schleife
function flaeche(o, R, f0) {
  const T = o.length / R;
  for (let k = 1; k <= 9; k++) {
    const f = f0 * k, bw = f * 0.011 + 0.35, z = 5 + Math.min(6, k * 2), a = 1 / Math.pow(k, 1.45) / Math.sqrt(z);
    for (let j = 0; j < z; j++) {
      const g = (Math.random() + Math.random() + Math.random() - 1.5) / 1.5, fi = Math.round((f + g * bw * 1.6) * T) / T;
      if (fi > R * 0.44) continue;
      const w = PI2 * fi / R, c = 2 * Math.cos(w), ph = Math.random() * PI2;
      let y1 = Math.sin(ph - w), y2 = Math.sin(ph - 2 * w);
      for (let i = 0; i < o.length; i++) { const y = c * y1 - y2; y2 = y1; y1 = y; o[i] += y * a; }
    }
  }
}

// ---------------------------------------------------------------- Zustand
let AC = null;          // AudioContext
let N = null;           // Knoten des Grundgeruests
let puffer = {};        // Klangpuffer-Zwischenspeicher
let letzte = {};        // zuletzt gespielte Variante
let zuletzt = {};       // Zeitpunkt je Name (Schutz vor Dopplungen)
let aktiv = 0;          // laufende Einmal-Klaenge
let gewollt = false;    // soll Ton laufen?
let volM = 0.7, volS = 0.8;
let S = null;           // Schichten
let M = null;           // Musikzustand
let Z = null;           // Zeitgeber des Ambientes
let bauten = {};         // angefangene Schleifen
let vorrat = [];        // noch vorzuberechnende Klaenge
let takt = 0, uhr = -1, uhrSteht = 0, hoehle = false, lauscher = false;

function neuerPuffer(kan, dur, R) { return AC.createBuffer(kan, Math.max(1, Math.floor(dur * R)), R); }

function hol(name, v) {
  const key = name + v;
  if (puffer[key]) return puffer[key];
  const r = REZ[name], R = r.R || 32000, b = neuerPuffer(1, r.d, R), o = b.getChannelData(0);
  r.f(o, R, v); pegel(o, R, r.lv);
  puffer[key] = b;
  return b;
}
function variante(name) { // nie zweimal hintereinander dieselbe
  const n = REZ[name].n; let v = Math.floor(Math.random() * n);
  if (n > 1 && v === letzte[name]) v = (v + 1) % n;
  letzte[name] = v; return v;
}
const LAGEN = { filz: [38, 45, 52, 59, 66, 73, 80], zupf: [45, 54, 63, 72], schale: [66], flaeche: [45, 57] };
function holTon(art, midi) {
  let b = LAGEN[art][0];
  LAGEN[art].forEach((m) => { if (Math.abs(m - midi) < Math.abs(b - midi)) b = m; });
  const key = art + '_' + b;
  if (!puffer[key]) {
    const fl = art === 'flaeche', R = fl ? 16000 : 22050, buf = neuerPuffer(1, fl ? 6 : art === 'zupf' ? 3.2 : 5, R), o = buf.getChannelData(0);
    if (fl) flaeche(o, R, mtof(b)); else instrument(o, R, mtof(b), art);
    let max = 1e-9; for (let i = 0; i < o.length; i++) max = Math.max(max, Math.abs(o[i]));
    for (let i = 0; i < o.length; i++) o[i] *= 0.8 / max;
    puffer[key] = buf;
  }
  return { b: puffer[key], r: Math.pow(2, (midi - b) / 12) };
}

// Nahtlose Rausch-Schleifen (einmalig)
function rauschPuffer(k, dur) {
  const R = AC.sampleRate, n = Math.floor(dur * R), F = Math.floor(0.25 * R), t = new Float32Array(n + F);
  let b0 = 0, b1 = 0, b2 = 0, br = 0;
  for (let i = 0; i < t.length; i++) {
    const x = Math.random() * 2 - 1;
    if (k === 'w') t[i] = x * 0.6;
    else if (k === 'p') { b0 = 0.99765 * b0 + x * 0.0990460; b1 = 0.963 * b1 + x * 0.2965164; b2 = 0.57 * b2 + x * 1.0526913; t[i] = (b0 + b1 + b2 + x * 0.1848) * 0.2; }
    else { br = (br + 0.02 * x) / 1.02; t[i] = br * 3.4; }
  }
  const buf = AC.createBuffer(1, n, R), o = buf.getChannelData(0);
  naht(t, o, F); return buf;
}
function naht(t, o, F) { // Ende weich in den Anfang ueberblenden
  const n = o.length;
  for (let i = 0; i < n; i++) o[i] = t[i];
  for (let i = 0; i < F; i++) { const u = i / F; o[i] = t[i] * Math.sqrt(u) + t[n + i] * Math.sqrt(1 - u); }
}

// Stereo-Schleifen fuer dichte Texturen: Regen, Zikaden, Grillen
// Als Generator, damit die Vorberechnung in Haeppchen laeuft und kein Bild haengt
function schleife(art) {
  if (!puffer['l_' + art]) { const g = bauten[art] || (bauten[art] = schleifenBau(art)); while (!g.next().done) { /* zu Ende rechnen */ } delete bauten[art]; }
  return puffer['l_' + art];
}
function* schleifenBau(art) {
  const R = 32000, T = 6, n = R * T, F = 6400, b = neuerPuffer(2, T, R), k = [b.getChannelData(0), b.getChannelData(1)];
  const dazu = (tmp, i0, gl, gr) => { for (let i = 0; i < tmp.length; i++) { const j = (i0 + i) % n; k[0][j] += tmp[i] * gl; k[1][j] += tmp[i] * gr; } };
  if (art === 'regen') {
    for (let c = 0; c < 2; c++) { const t = new Float32Array(n + F); yield; rausch(t, R, 0, T + 0.2, { typ: 'bp', f: 3400, q: 0.45, g: 0.13 }); yield; rausch(t, R, 0, T + 0.2, { k: 'p', typ: 'bp', f: 750, q: 0.5, g: 0.16 }); naht(t, k[c], F); }
    for (let i = 0; i < 1100; i++) {
      if (i % 150 === 0) yield;
      const tmp = new Float32Array(420), p = Math.random();
      if (Math.random() < 0.22) blase(tmp, R, 0, rnd(900, 2800), rnd(0.05, 0.2), rnd(0.002, 0.004)); else knacks(tmp, R, 0, rnd(1600, 7500), rnd(0.05, 0.4), rnd(0.0006, 0.002));
      dazu(tmp, Math.floor(Math.random() * n), Math.sqrt(1 - p), Math.sqrt(p));
    }
  } else if (art === 'zikaden') {
    for (const z of [[4300, 96, 0.3, 1], [5400, 121, 0.75, 2], [6700, 152, 0.5, 1]]) {
      const t = new Float32Array(n + F), o = new Float32Array(n), ph = Math.random() * PI2, am = Math.round(z[1] * T) / T;
      rausch(t, R, 0, T + 0.2, { f: z[0], q: 9, g: 1 }); naht(t, o, F); yield;
      for (let i = 0; i < n; i++) { const s = i / R, h = 0.5 + 0.5 * Math.sin(PI2 * z[3] * s / T + ph); o[i] *= (0.25 + 0.75 * Math.pow(0.5 + 0.5 * Math.sin(PI2 * am * s), 3)) * (0.12 + 0.88 * h * h); }
      dazu(o, 0, Math.sqrt(1 - z[2]), Math.sqrt(z[2])); yield;
    }
  } else { // Grillen: jede zirpt mit eigener Tonhoehe, eigenem Takt und Platz
    for (const g of [[3950, 9, 0.15, 0.5, 3], [4420, 7, 0.8, 0.42, 4], [4830, 11, 0.55, 0.2, 3], [3560, 5, 0.35, 0.25, 5], [5250, 13, 0.95, 0.14, 2]]) {
      for (let i = 0; i < g[1]; i++) {
        if (Math.random() < 0.16) continue;
        const tmp = new Float32Array(Math.floor(0.03 * g[4] * R) + 700), v = rnd(0.7, 1);
        for (let j = 0; j < g[4]; j++) ton(tmp, R, j * 0.029, 0.021, (u) => g[0] * (1.012 - 0.03 * u), bogen(0.8), g[3] * v * (0.6 + 0.4 * j / g[4]), (p) => Math.sin(PI2 * p) + 0.12 * Math.sin(2 * PI2 * p));
        dazu(tmp, Math.floor((i / g[1] + rnd(0, 0.012)) * n), Math.sqrt(1 - g[2]), Math.sqrt(g[2]));
      }
      yield;
    }
    for (let c = 0; c < 2; c++) { const t = new Float32Array(n + F); rausch(t, R, 0, T + 0.2, { f: 4600, q: 5, g: 0.035 }); const o = new Float32Array(n); naht(t, o, F); for (let i = 0; i < n; i++) k[c][i] += o[i]; }
  }
  puffer['l_' + art] = b;
}

// Impulsantwort: dichter, nach hinten dunkler werdender Nachhall
function impuls(dur, dunkel, frueh) {
  const R = AC.sampleRate, n = Math.floor(dur * R), b = AC.createBuffer(2, n, R);
  for (let c = 0; c < 2; c++) {
    const o = b.getChannelData(c); let y = 0, z = 0;
    for (let i = 0; i < n; i++) {
      const t = i / R, a = Math.max(0.02, dunkel * Math.exp(-t * 1.6 / dur * 2));
      y += ((Math.random() * 2 - 1) - y) * a; z += (y - z) * Math.min(1, a * 2);
      o[i] = z / Math.sqrt(a) * Math.exp(-6.2 * t / dur) * Math.min(1, t / 0.012);
    }
    for (let j = 0; j < frueh; j++) { const i = Math.floor(rnd(0.008, 0.13) * R); o[i] += rnd(-1, 1) * 1.6; } // Einzelechos der Waende
    let s = 0; for (let i = 0; i < n; i++) { s += (o[i] - s) * 0.006; o[i] -= s; } // kein Bass-Wummern
  }
  return b;
}

// ---------------------------------------------------------------- Knoten
function gain(v, ziel) { const g = AC.createGain(); g.gain.value = v; if (ziel) g.connect(ziel); return g; }
function filt(typ, f, q, ziel) { const b = AC.createBiquadFilter(); b.type = typ; b.frequency.value = Math.min(f, AC.sampleRate * 0.45); b.Q.value = q; if (ziel) b.connect(ziel); return b; }
function panner(p, ziel) {
  const n = AC.createStereoPanner ? AC.createStereoPanner() : AC.createGain(); // sehr altes Safari: mittig
  if (n.pan) n.pan.value = klemm(p, -1, 1);
  if (ziel) n.connect(ziel);
  return n;
}
function zu(param, v, tc) { param.setTargetAtTime(v, AC.currentTime, tc); }
function trenn(liste) { liste.forEach((n) => { try { n.disconnect(); } catch (e) { /* schon getrennt */ } }); }

function aufbau() {
  puffer = {}; bauten = {}; letzte = {}; zuletzt = {}; aktiv = 0; hoehle = false; uhr = -1; uhrSteht = 0; takt = 0;
  N = {};
  // Ausgang: Kompressor -> Begrenzer-Kennlinie (kann rechnerisch nie ueber 0.96) -> Lautsprecher
  const kurve = new Float32Array(2049);
  for (let i = 0; i < 2049; i++) { const x = (i / 1024 - 1) * 2, b = Math.abs(x); kurve[i] = (x < 0 ? -1 : 1) * (b < 0.6 ? b : 0.6 + 0.36 * Math.tanh((b - 0.6) / 0.36)); }
  N.shaper = AC.createWaveShaper(); N.shaper.curve = kurve; N.shaper.connect(AC.destination);
  N.vor = gain(0.5, N.shaper);
  N.komp = AC.createDynamicsCompressor();
  N.komp.threshold.value = -12; N.komp.knee.value = 8; N.komp.ratio.value = 6; N.komp.attack.value = 0.004; N.komp.release.value = 0.22;
  N.komp.connect(N.vor);
  N.master = gain(0.72, N.komp);

  N.w = rauschPuffer('w', 3); N.p = rauschPuffer('p', 7); N.b = rauschPuffer('b', 9);

  // Zwei Hallraeume: weite, dunkle Landschaft (auch fuer Musik) und Hoehle
  N.hall = AC.createConvolver(); N.hall.buffer = impuls(2.8, 0.45, 0); N.hall.connect(N.master);
  N.hallHoehle = AC.createConvolver(); N.hallHoehle.buffer = impuls(3.4, 0.6, 14); N.hallHoehle.connect(N.master);
  N.sendAussen = gain(1, N.hall); N.sendHoehle = gain(0, null); // Hoehlenhall haengt nur in der Hoehle am Netz
  N.send = gain(volS, null); N.send.connect(N.sendAussen); N.send.connect(N.sendHoehle);

  N.sfx = gain(volS, N.master);
  N.ambHP = filt('highpass', 65, 0.5, N.master);  // kein Wummern unter dem Dauergeraeusch
  N.amb = gain(volS, N.ambHP);
  N.aussenTP = filt('lowpass', 18000, 0.5, N.amb);
  N.aussen = gain(1, N.aussenTP);
  N.aussenSend = gain(1, N.send);

  N.musik = gain(volM, N.master);
  N.ruhe = gain(1, N.musik);                       // ruhige Stuecke
  N.ruheTP = filt('lowpass', 5200, 0.4, N.ruhe);
  N.musikSend = gain(volM, N.hall);
  N.ruheSend = gain(1, N.musikSend);
  N.gefahr = gain(1, N.musik); N.gefahrSend = gain(1, N.musikSend);

  // Schichten: Name -> { g, bau }
  S = {};
  const neu = (name, ziel, bau) => { S[name] = { g: gain(0, ziel), z: 0, bau: bau, q: null, still: 0 }; };
  const lauf = (buf, rate) => { const s = AC.createBufferSource(); s.buffer = buf; s.loop = true; s.playbackRate.value = rate || 1; s.start(0, Math.random() * buf.duration * 0.9); return s; };
  neu('brandung', N.aussen, (g) => { const f = filt('lowpass', 330, 0.4, g), s = lauf(N.b, 0.9); s.connect(f); return { q: [s], k: [f] }; });
  neu('wind', N.aussen, (g) => {
    const s = lauf(N.p, 0.8), f = filt('bandpass', 420, 0.6, g), h = gain(0, g), f2 = filt('bandpass', 900, 9, h);
    s.connect(f); s.connect(f2); return { q: [s], k: [f, f2, h], f: f, pf: f2, pg: h };
  });
  neu('regen', N.aussen, (g) => { const s = lauf(schleife('regen')); s.connect(g); return { q: [s], k: [] }; });
  neu('guss', N.aussen, (g) => { const f = filt('lowpass', 900, 0.4, g), s = lauf(N.p, 1.1); s.connect(f); return { q: [s], k: [f] }; });
  neu('zikaden', N.aussen, (g) => { const s = lauf(schleife('zikaden'), rnd(0.96, 1.03)); s.connect(g); return { q: [s], k: [] }; });
  neu('grillen', N.aussen, (g) => { const s = lauf(schleife('grillen'), rnd(0.97, 1.02)); s.connect(g); return { q: [s], k: [] }; });
  neu('blaetter', N.aussen, (g) => { const f = filt('bandpass', 3000, 0.5, g), s = lauf(N.p, 1.2); s.connect(f); return { q: [s], k: [f], f: f }; });
  neu('feuer', N.amb, (g) => {
    const s = lauf(N.b, 1.1), s2 = lauf(N.p, 0.7), f = filt('lowpass', 210, 0.7, g), h = gain(0.35, g), f2 = filt('bandpass', 520, 0.6, h);
    s.connect(f); s2.connect(f2); return { q: [s, s2], k: [f, f2, h], pg: h };
  });
  neu('hoehle', N.amb, (g) => {
    const s = lauf(N.b, 0.7), k = [], h1 = gain(1, g); // Resonanzen des Hohlraums; 110/165 Hz tragen auch auf kleinen Lautsprechern
    [[55, 14, 1.3], [82, 16, 0.9], [110, 18, 0.9], [164, 20, 0.6]].forEach((r) => { const h = gain(r[2], h1), f = filt('bandpass', r[0], r[1], h); s.connect(f); k.push(f, h); });
    k.push(h1); return { q: [s], k: k, pg: h1 };
  });

  Z = { welle: 0.5, boe: 0, vogel: rnd(2, 5), see: rnd(8, 20), frosch: rnd(2, 6), ruf: rnd(30, 70), tropf: 1, blatt: 0, donner: 0, wind: 0.3 };
  M = { art: '', ev: [], pause: 2, gef: false, schritt: 0, naechst: 0, fl: 0, gefZeit: 0 };

  // Reihenfolge der Vorberechnung: Haeufiges zuerst
  vorrat = [];
  const vorn = ['click', 'open', 'close', 'step_sand', 'step_gras', 'pickup', 'chop', 'swing', 'hit', 'hurt', 'stone', 'step_fels', 'step_wasser', 'craft', 'build'];
  vorn.concat(Object.keys(REZ).filter((x) => vorn.indexOf(x) < 0)).forEach((x) => { for (let v = 0; v < REZ[x].n; v++) vorrat.push(x + '|' + v); });
  LAGEN.filz.concat().forEach((m, i) => vorrat.splice(i * 4 + 2, 0, 'filz|' + m)); // dazwischen: Instrumente und Schleifen
  ['flaeche', 'zupf', 'schale'].forEach((a) => LAGEN[a].forEach((m, i) => vorrat.splice(32 + i * 3, 0, a + '|' + m)));
  ['regen', 'grillen', 'zikaden'].forEach((a) => vorrat.splice(20, 0, '~' + a));
}

// Einmal-Klang abspielen, Knoten nach Ende abraeumen
function spiel(buf, ziel, p) {
  const t = Math.max(AC.currentTime, p.t || 0), s = AC.createBufferSource(), g = AC.createGain(), k = [s, g];
  s.buffer = buf; s.playbackRate.value = p.rate || 1;
  g.gain.value = p.g;
  let ein = g;
  if (p.lp && p.lp < 15000) { ein = filt('lowpass', p.lp, 0.4, g); k.push(ein); }
  s.connect(ein);
  if (p.pan) { const pn = panner(p.pan, ziel); g.connect(pn); k.push(pn); } else g.connect(ziel);
  if (p.send && p.sz) { const h = gain(p.send, p.sz); g.connect(h); k.push(h); }
  aktiv++;
  s.onended = () => { aktiv--; s.onended = null; trenn(k); };
  s.start(t);
  return s;
}

// ---------------------------------------------------------------- Musik-Stimmen
function note(art, midi, t, v, o) {
  const x = holTon(art, midi), op = o || {};
  spiel(x.b, op.ziel || N.ruheTP, { t: t, rate: x.r, g: v, pan: op.pan === undefined ? klemm((midi - 62) / 45, -0.4, 0.4) : op.pan, send: zahl(op.send, 0.5), sz: op.sz || N.ruheSend, lp: op.lp });
}
function flaechenTon(midi, t, dur, v, o) {
  const op = o || {}, x = holTon('flaeche', midi), g = gain(0, op.ziel || N.ruheTP), h = gain(0.5, op.sz || N.ruheSend), f = filt('lowpass', op.lp || 700, 0.3, g), k = [g, h, f];
  g.connect(h);
  const an = op.an || dur * 0.4, q = [];
  g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + an); g.gain.setValueAtTime(v, t + dur - an * 0.9); g.gain.linearRampToValueAtTime(0, t + dur);
  f.frequency.setValueAtTime((op.lp || 700) * 0.5, t); f.frequency.linearRampToValueAtTime(op.lp || 700, t + dur * 0.5); f.frequency.linearRampToValueAtTime((op.lp || 700) * 0.45, t + dur);
  [-0.6, 0.6].forEach((p, i) => { // zweimal dieselbe Schleife versetzt = breites Stereobild
    const s = AC.createBufferSource(), pn = panner(p, f); s.buffer = x.b; s.loop = true; s.playbackRate.value = x.r * (i ? 1.0012 : 0.9988);
    s.connect(pn); s.start(t, Math.random() * 5.5); s.stop(t + dur + 0.05); k.push(s, pn); q.push(s);
  });
  aktiv++;
  q[1].onended = () => { aktiv--; q[1].onended = null; trenn(k); };
}

// Stimmungen. akk: Akkorde (MIDI, tief->hoch), skala: Melodietoene, bar: s je Akkord, dichte 0..1
const D_DOR = [62, 64, 65, 67, 69, 72, 74, 76, 77, 79];
const STIL = {
  menue: { akk: [[[38, 50, 57, 65], [46, 53, 58, 65], [41, 53, 60, 69], [48, 52, 55, 67]], [[38, 50, 57, 64], [43, 50, 58, 62], [45, 52, 57, 60], [38, 50, 57, 65]]], skala: D_DOR, bar: 8, n: 8, dichte: 0.8, inst: ['filz'], thema: 0.75, pause: [9, 18], v: 0.3 },
  tag: { akk: [[[38, 50, 57, 64], [43, 50, 59, 62], [45, 52, 55, 60], [38, 50, 57, 65]], [[41, 53, 57, 64], [48, 52, 55, 62], [43, 50, 59, 62], [38, 50, 57, 64]]], skala: D_DOR, bar: 9.5, n: 5, dichte: 0.55, inst: ['zupf', 'filz'], thema: 0.25, pause: [50, 120], v: 0.24 },
  nacht: { akk: [[[45, 52, 59, 60], [41, 53, 57, 64], [40, 52, 55, 62], [45, 52, 57, 60]], [[38, 50, 57, 65], [45, 52, 57, 59], [41, 48, 57, 64], [40, 52, 55, 59]]], skala: [57, 59, 60, 62, 64, 67, 69, 71, 72], bar: 12, n: 5, dichte: 0.4, inst: ['filz'], thema: 0.1, pause: [55, 130], v: 0.24 },
  hoehle: { akk: [[[40, 47, 52], [41, 48, 52], [40, 47, 55], [38, 45, 53]]], skala: [52, 53, 55, 59, 60, 64, 65], bar: 14, n: 4, dichte: 0.22, inst: ['filz', 'schale'], thema: 0, pause: [40, 90], v: 0.2 }
};
// Leitmotiv (Schlag 0..8, Skalenstufe): fragend auf, muede zurueck
const THEMA = [[[0, 4], [1.5, 6], [2.5, 5], [4, 4]], [[0.5, 3], [2, 4], [4, 2]], [[0, 4], [1.5, 7], [2.5, 6], [4, 5], [6, 4]], [[0.5, 3], [2, 1], [4, 0]]];

function stueck(art) { // schreibt ein ganzes Stueck als Ereignisliste
  const c = STIL[art], t0 = AC.currentTime + 0.4, akk = wahl(c.akk), inst = wahl(c.inst), ev = [], bt = c.bar / 8, nS = c.skala.length;
  // Eigenes Motiv: 3–4 Toene, das variiert wiederkehrt – dadurch wirkt es komponiert
  const motiv = []; let stufe = 2 + Math.floor(Math.random() * 4), b = wahl([0, 0.5, 1]);
  while (b < 6 && motiv.length < 4) { motiv.push([b, stufe]); b += wahl([1, 1.5, 2, 2.5]); stufe = klemm(stufe + wahl([-2, -1, -1, 1, 1, 2, 3]), 0, nS - 1); }
  const thema = Math.random() < c.thema;
  for (let i = 0; i < c.n; i++) {
    const a = akk[i % akk.length], t = t0 + i * c.bar, letzter = i === c.n - 1;
    const bogenV = 0.65 + 0.35 * Math.sin(Math.PI * (i + 0.6) / c.n);
    a.slice(1).forEach((m, j) => ev.push({ t: t + j * 0.25, f: (z) => flaechenTon(m, z, c.bar * 1.45, c.v * 0.13 * bogenV, { lp: art === 'hoehle' ? 480 : 800 }) }));
    if (art !== 'hoehle' || i % 2 === 0) ev.push({ t: t + rnd(0.02, 0.08), f: (z) => note('filz', a[0], z, c.v * 0.75 * bogenV) });
    if (Math.random() < c.dichte) ev.push({ t: t + bt * 4 + rnd(0, 0.06), f: (z) => note('filz', a[1 + Math.floor(Math.random() * (a.length - 1))], z, c.v * 0.42) });
    // Jeder dritte Akkord bleibt frei: Platz zum Atmen
    if (!letzter && (thema || i % 3 !== 2 || Math.random() < c.dichte * 0.4)) {
      const linie = thema ? THEMA[i % 4] : motiv, versatz = thema ? 0 : wahl([0, 0, 1, -1, 2]);
      linie.forEach((x, j) => {
        if (!thema && Math.random() > c.dichte + 0.35) return;
        let m = c.skala[klemm(x[1] + versatz, 0, nS - 1)];
        if (j === 0 || j === linie.length - 1) { // Rand-Toene in den Akkord ziehen
          let best = m, d = 9; a.forEach((q) => { for (let o = -12; o <= 36; o += 12) { const e = Math.abs(q + o - m); if (e < d) { d = e; best = q + o; } } }); if (d <= 2) m = best;
        }
        const art2 = inst === 'schale' ? (m >= 59 ? 'schale' : 'filz') : inst;
        ev.push({ t: t + x[0] * bt + rnd(-0.03, 0.05), f: (z) => note(art2, m, z, c.v * rnd(0.55, 0.85) * bogenV * (art2 === 'schale' ? 0.4 : 1), { send: art === 'hoehle' ? 0.9 : 0.55 }) });
      });
    }
    if (letzter) ev.push({ t: t + 1.2, f: (z) => { note(inst === 'schale' ? 'filz' : inst, a[a.length - 1], z, c.v * 0.6); note('filz', a[1], z + 0.35, c.v * 0.45); } });
  }
  ev.sort((x, y) => x.t - y.t);
  M.ev = ev; M.pause = c.n * c.bar + rnd(c.pause[0], c.pause[1]);
}

function musikTakt(dt, e) {
  const jetzt = AC.currentTime, d = e.danger;
  if (volM <= 0.001) { M.ev = []; M.pause = Math.max(M.pause, 1); M.gef = false; return; }
  // --- Gefahr (mit Hysterese)
  if (!M.gef && d > 0.3) {
    M.gef = true; M.schritt = 0; M.naechst = jetzt + 0.1; M.fl = 0; M.gefZeit = 0; M.ev = [];
    zu(N.ruhe.gain, 0, 0.9); zu(N.ruheSend.gain, 0, 0.9);
  } else if (M.gef && d < 0.2) { // Ausklang: letzter Schlag, tiefe Quinte loest auf
    M.gef = false; M.pause = rnd(14, 26); M.art = '';
    const o = { ziel: N.gefahr, sz: N.gefahrSend, lp: 520, an: 1.5 };
    if (M.gefZeit > 3) { spiel(hol('trommel', 0), N.gefahr, { t: jetzt + 0.05, g: 0.6, rate: 0.8, send: 0.6, sz: N.gefahrSend }); flaechenTon(38, jetzt, 8, 0.05, o); flaechenTon(45, jetzt + 0.4, 8, 0.04, o); note('filz', 50, jetzt + 2.2, 0.16, { ziel: N.gefahr, sz: N.gefahrSend }); note('filz', 57, jetzt + 3.4, 0.12, { ziel: N.gefahr, sz: N.gefahrSend }); }
  }
  if (M.gef) {
    M.gefZeit += dt;
    const x = klemm((d - 0.3) / 0.7, 0, 1), sl = 30 / (56 + 44 * x);
    if (M.naechst < jetzt - 0.3) M.naechst = jetzt + 0.05;
    while (M.naechst < jetzt + 0.25) {
      const s = M.schritt % 8, an = Math.min(1, 0.5 + M.gefZeit / 8);
      let v = 0;
      if (s === 0) v = 1; else if (s === 1 && x < 0.75) v = 0.45; else if (s === 4 && x > 0.2) v = 0.7; else if (s === 5 && x > 0.45) v = 0.4;
      else if (s === 3 && x > 0.55) v = 0.6; else if (s === 6 && x > 0.35) v = 0.5; else if (x > 0.8) v = 0.32;
      if (v > 0) spiel(hol('trommel', variante('trommel')), N.gefahr, { t: M.naechst + rnd(0, 0.012), g: v * an * (0.42 + 0.4 * x) * rnd(0.88, 1.05), rate: s === 0 ? 0.86 : rnd(0.98, 1.06), pan: s % 2 ? 0.15 : -0.1, send: 0.25, sz: N.gefahrSend });
      if (x > 0.6 && (s === 2 || s === 7) && Math.random() < x) spiel(hol('rand', variante('rand')), N.gefahr, { t: M.naechst, g: 0.45 * x, pan: 0.35, send: 0.4, sz: N.gefahrSend });
      M.schritt++; M.naechst += sl;
    }
    M.fl -= dt;
    if (M.fl <= 0) { // dunkle Reibung unter der Trommel
      M.fl = 6; const o = { ziel: N.gefahr, sz: N.gefahrSend, lp: 380 + 500 * x, an: 2.4 };
      flaechenTon(38, jetzt + 0.05, 9, 0.05 + 0.03 * x, o); if (x > 0.25) flaechenTon(wahl([39, 44, 51]), jetzt + 1, 7.5, 0.018 + 0.03 * x, o);
    }
    return;
  }
  // --- Ruhige Stuecke
  const art = e.menu ? 'menue' : e.cave ? 'hoehle' : e.night > 0.5 ? 'nacht' : 'tag';
  if (art !== M.art) { // Ortswechsel: laufendes Stueck ausblenden, spaeter neu ansetzen
    const erst = M.art === '';
    M.art = art;
    if (!erst || !M.ev.length) { M.ev = []; M.pause = art === 'menue' ? 1.2 : erst ? Math.max(M.pause, 8) : rnd(9, 20); if (!erst) { zu(N.ruhe.gain, 0, 1.3); zu(N.ruheSend.gain, 0, 1.3); } }
  }
  M.pause -= dt;
  if (M.pause <= 0 && !e.sleep) {
    N.ruhe.gain.cancelScheduledValues(jetzt); N.ruheSend.gain.cancelScheduledValues(jetzt);
    zu(N.ruhe.gain, 1, 0.15); zu(N.ruheSend.gain, 1, 0.15);
    stueck(art);
  }
  if (M.ev.length && M.ev[0].t < jetzt - 0.5) { const v = jetzt - M.ev[0].t + 0.1; M.ev.forEach((x) => { x.t += v; }); } // nach Unterbrechung: weiterruecken statt Notenknaeuel
  while (M.ev.length && M.ev[0].t < jetzt + 0.3) { const x = M.ev.shift(); x.f(Math.max(x.t, jetzt + 0.01)); }
}

// ---------------------------------------------------------------- Ambiente
function schichtZiel(name, z, tc) {
  const s = S[name]; z = z < 0.002 ? 0 : z;
  if (z > 0 && !s.q) s.q = s.bau(s.g);
  if (Math.abs(z - s.z) > 0.002 || (z === 0 && s.z !== 0)) { zu(s.g.gain, z, tc || 0.9); s.z = z; }
}
function schichtenPflege(dt) { // stumme Schichten abschalten
  Object.keys(S).forEach((n) => {
    const s = S[n];
    if (s.q && s.z === 0) { s.still += dt; if (s.still > 7) { s.q.q.forEach((x) => { try { x.stop(); } catch (e) { /* egal */ } }); trenn(s.q.q); trenn(s.q.k); s.q = null; s.still = 0; } } else s.still = 0;
  });
}

// Eine einzelne Welle: Anrollen (dumpf), Brechen (oeffnet sich), Zurueckziehen (Zischen im Sand)
function welle(sturm) {
  const t = AC.currentTime + 0.03, gr = rnd(0.55, 1) + sturm * 0.35, auf = rnd(1.7, 3), br = rnd(0.22, 0.5), rueck = rnd(3.2, 5.2), ende = t + auf + br + rueck + 1.6, tb = t + auf, p = rnd(-0.6, 0.6);
  const s1 = AC.createBufferSource(), s2 = AC.createBufferSource(), pn = panner(p, S.brandung.g), g1 = gain(0, pn), g2 = gain(0, pn), f1 = filt('lowpass', 170, 0.5, g1), f2 = filt('bandpass', 2400, 0.45, g2);
  s1.buffer = N.p; s2.buffer = N.w; s1.loop = s2.loop = true; s1.connect(f1); s2.connect(f2);
  f1.frequency.setValueAtTime(170, t); f1.frequency.exponentialRampToValueAtTime(420, tb); f1.frequency.exponentialRampToValueAtTime(900 + 1500 * gr, tb + br); f1.frequency.setTargetAtTime(330, tb + br, rueck * 0.28);
  g1.gain.setValueAtTime(0, t); g1.gain.linearRampToValueAtTime(0.22 * gr, t + auf * 0.75); g1.gain.linearRampToValueAtTime(0.4 * gr, tb); g1.gain.linearRampToValueAtTime(1.05 * gr, tb + br); g1.gain.setTargetAtTime(0.0001, tb + br, rueck * 0.26);
  f2.frequency.setValueAtTime(2000, t); f2.frequency.setValueAtTime(2000, tb); f2.frequency.linearRampToValueAtTime(3300, tb + br + 0.5); f2.frequency.linearRampToValueAtTime(5400, ende);
  g2.gain.setValueAtTime(0, t); g2.gain.setValueAtTime(0, tb); g2.gain.linearRampToValueAtTime(0.17 * gr, tb + br + 0.25); g2.gain.setTargetAtTime(0.0001, tb + br + 0.5, rueck * 0.34);
  g1.gain.setTargetAtTime(0, ende - 0.4, 0.08); g2.gain.setTargetAtTime(0, ende - 0.4, 0.08);
  if (pn.pan) { pn.pan.setValueAtTime(klemm(p, -1, 1), t); pn.pan.linearRampToValueAtTime(p * 0.3, tb + br); }
  s1.start(t, Math.random() * 6); s2.start(t, Math.random() * 2.5); s1.stop(ende); s2.stop(ende);
  aktiv++;
  s1.onended = () => { aktiv--; s1.onended = null; trenn([s1, s2, f1, f2, g1, g2, pn]); };
}

// Ein Tier irgendwo da draussen: Entfernung macht leiser, dumpfer, halliger
function fern(name, v, nah) {
  const d = rnd(nah || 0.15, 1);
  spiel(hol(name, variante(name)), N.aussen, { t: AC.currentTime + 0.02, g: v * (1 - 0.72 * d), rate: rnd(0.93, 1.08), pan: rnd(-0.9, 0.9), lp: 9000 - 7200 * d, send: REZ[name].h * v * (0.35 + 0.5 * d), sz: N.aussenSend });
}

function ambTakt(dt, e) {
  const jetzt = AC.currentTime, tag = 1 - e.night, an = volS > 0.001 ? 1 : 0;
  if (e.menu && e.coast < 0.55) e.coast = 0.55;
  const unruhe = klemm((e.danger - 0.25) * 2, 0, 1); // Tiere verstummen bei Gefahr
  const nass = klemm(e.rain * 1.2, 0, 1);

  // Hoehle/Schlaf daempfen die Aussenwelt
  if (e.cave !== hoehle) {
    hoehle = e.cave;
    if (hoehle) { N.sendHoehle.connect(N.hallHoehle); Z.hoehleAus = 0; } else Z.hoehleAus = 6;
    zu(N.sendHoehle.gain, hoehle ? 1.5 : 0, 0.4); zu(N.sendAussen.gain, hoehle ? 0 : 1, 0.4); zu(N.aussenSend.gain, hoehle ? 0.15 : 1, 0.4);
  }
  if (Z.hoehleAus > 0) { Z.hoehleAus -= dt; if (Z.hoehleAus <= 0 && !hoehle) trenn([N.sendHoehle]); }
  const dumpf = e.cave ? 420 : e.sleep ? 900 : 18000, leis = e.cave ? 0.3 : e.sleep ? 0.55 : 1;
  if (Z.dumpf !== dumpf) { Z.dumpf = dumpf; zu(N.aussenTP.frequency, Math.min(dumpf, AC.sampleRate * 0.45), 0.5); zu(N.aussen.gain, leis, 0.5); }

  // Brandung: Grundrauschen in der Ferne + einzelne Wellen
  schichtZiel('brandung', an * Math.pow(e.coast, 1.3) * (0.3 + 0.2 * e.storm), 1.2);
  if (S.brandung.z > 0.01) { Z.welle -= dt; if (Z.welle <= 0) { welle(e.storm); Z.welle = rnd(4.5, 9.5) * (1 - 0.45 * e.storm); } }

  // Wind mit Boeen: neue Zielstaerke alle paar Sekunden
  Z.boe -= dt;
  const wind = klemm(0.13 + 0.05 * e.coast + 0.5 * e.height + 0.75 * e.storm + 0.12 * e.rain, 0, 1.25);
  if (Z.boe <= 0) {
    Z.boe = rnd(1.8, 6) * (1 - 0.4 * e.storm); Z.wind = Math.random() < 0.35 ? rnd(0.75, 1.15) : rnd(0.25, 0.65);
    schichtZiel('wind', an * wind * Z.wind * 0.8, rnd(0.6, 1.8));
    if (S.wind.q) { const q = S.wind.q, tc = rnd(0.6, 1.6); zu(q.f.frequency, 240 + 620 * Z.wind * (0.5 + 0.5 * wind), tc); zu(q.pf.frequency, 520 + 620 * Z.wind + 200 * e.storm, tc * 0.8); zu(q.pg.gain, klemm(wind - 0.35, 0, 0.8) * Z.wind * 0.45, tc); }
    schichtZiel('blaetter', an * e.jungle * (0.03 + 0.2 * wind) * Z.wind, rnd(0.5, 1.4));
  }

  // Regen
  schichtZiel('regen', an * Math.pow(e.rain, 0.8) * 0.55 * (0.8 + 0.3 * e.storm), 1.4);
  schichtZiel('guss', an * klemm(e.rain - 0.35, 0, 1) * 0.55 + an * e.storm * e.rain * 0.15, 1.6);
  if (an && e.rain > 0.08 && !e.cave) { Z.blatt -= dt; if (Z.blatt <= 0) { Z.blatt = rnd(0.05, 0.5) / (0.3 + e.rain) / (0.5 + e.jungle); if (aktiv < 30) spiel(hol('blatt', variante('blatt')), N.aussen, { g: rnd(0.15, 0.7) * (0.5 + 0.5 * e.jungle), rate: rnd(0.7, 1.4), pan: rnd(-0.8, 0.8) }); } }

  // Insekten und Tiere
  const daemm = 1 - klemm(Math.abs(e.hour - 18.5) / 2, 0, 1), frueh = 1 - klemm(Math.abs(e.hour - 6.5) / 2, 0, 1);
  schichtZiel('zikaden', an * tag * (0.75 * e.jungle + 0.06) * (1 - nass) * (0.55 + 0.45 * daemm) * (1 - 0.6 * unruhe) * 0.3, 2);
  schichtZiel('grillen', an * e.night * (0.35 + 0.65 * e.jungle) * (1 - 0.5 * e.coast) * (1 - 0.85 * nass) * (1 - 0.75 * unruhe) * 0.32, 2);
  if (an && !e.cave && !e.sleep && aktiv < 26) {
    const vg = e.jungle * tag * (1 - nass * 0.9) * (1 - unruhe);
    if (vg > 0.05) { Z.vogel -= dt * (0.4 + 0.6 * vg) * (1 + 1.2 * frueh); if (Z.vogel <= 0) {
      const a = wahl(['taube', 'taube', 'triller', 'pfeifer', 'pfeifer', 'kraechz', 'klopfer', 'schwatz', 'schwatz']);
      fern(a, 1.1 * Math.sqrt(vg)); Z.vogel = Math.random() < 0.3 ? rnd(1, 2.5) : rnd(4, 13); // mal Antwort, mal Stille
    } }
    const sg = e.coast * tag * (1 - nass) * (1 - unruhe);
    if (sg > 0.3) { Z.see -= dt; if (Z.see <= 0) { fern('seevogel', 0.8 * sg, 0.45); Z.see = rnd(16, 50); } }
    const fr = e.night * (0.25 + 0.75 * e.jungle) * (1 + 0.5 * e.rain) * (1 - unruhe) * (1 - 0.7 * e.coast);
    if (fr > 0.1) { Z.frosch -= dt * fr; if (Z.frosch <= 0) { fern('frosch', 0.8); Z.frosch = Math.random() < 0.5 ? rnd(0.5, 1.6) : rnd(3, 9); } }
    if (e.night > 0.6 && !e.menu) { Z.ruf -= dt * (1 - unruhe); if (Z.ruf <= 0) { fern('fernruf', 1, 0.6); Z.ruf = rnd(55, 150); } }
  }

  // Feuer: Grollen flackert, Knistern in Schueben
  schichtZiel('feuer', an * e.fire * 0.42, 0.7);
  if (an && e.fire > 0.05) {
    if (S.feuer.q) zu(S.feuer.q.pg.gain, rnd(0.15, 0.6), 0.12);
    Z.schub = klemm(zahl(Z.schub, 1) + rnd(-0.35, 0.35), 0.15, 1.8);
    let z = dt * 7 * Z.schub; while (z > Math.random()) { z -= 1; if (aktiv < 34) spiel(hol('knack', Math.floor(Math.random() * 8)), N.amb, { t: jetzt + rnd(0, dt), g: Math.pow(Math.random(), 2.2) * 0.8 * e.fire + 0.04, rate: rnd(0.6, 1.5), pan: rnd(-0.35, 0.35), send: hoehle ? 0.3 : 0, sz: N.send }); }
  }

  // Hoehle: Droehnen und Tropfen
  schichtZiel('hoehle', e.cave ? an * 1.15 : 0, 1.2);
  if (an && e.cave) {
    if (S.hoehle.q && Math.random() < dt * 0.4) zu(S.hoehle.q.pg.gain, rnd(0.55, 1.1), 2);
    Z.tropf -= dt; if (Z.tropf <= 0) { const v = rnd(0.2, 0.9); spiel(hol('tropfen', variante('tropfen')), N.amb, { g: v * 0.7, rate: rnd(0.75, 1.3), pan: rnd(-0.9, 0.9), send: v * 0.8, sz: N.send }); Z.tropf = Math.random() < 0.25 ? rnd(0.15, 0.5) : rnd(0.9, 4.5); }
  }
  schichtenPflege(dt);
}

// ---------------------------------------------------------------- Zusammengesetzte Einmal-Klaenge (Instrumente)
const MOTIV = {
  // jede Zeile: [Instrument, MIDI, Zeit, Staerke]
  discover: { v: 1, l: [['zupf', 57, 0, 0.4], ['zupf', 62, 0.13, 0.42], ['zupf', 69, 0.27, 0.42], ['schale', 74, 0.42, 0.1], ['filz', 76, 0.6, 0.2]] },
  quest: { v: 1, l: [['filz', 43, 0, 0.42], ['filz', 55, 0.02, 0.28], ['filz', 62, 0.16, 0.32], ['filz', 67, 0.34, 0.34], ['filz', 71, 0.55, 0.32], ['filz', 74, 0.95, 0.24]], extra: 'quest' },
  ach: { v: 1, l: [['zupf', 50, 0, 0.35], ['zupf', 57, 0.08, 0.35], ['zupf', 64, 0.17, 0.36], ['zupf', 69, 0.27, 0.36], ['schale', 69, 0.4, 0.16], ['zupf', 74, 0.55, 0.26]] },
  win: { v: 1, l: [['filz', 38, 0, 0.45], ['filz', 57, 0.5, 0.3], ['filz', 62, 1, 0.34], ['filz', 66, 1.5, 0.36], ['filz', 43, 2.6, 0.42], ['filz', 71, 2.65, 0.36], ['filz', 74, 3.4, 0.36], ['filz', 69, 4.2, 0.34], ['filz', 38, 5.2, 0.45], ['filz', 57, 5.25, 0.3], ['filz', 66, 5.4, 0.32], ['filz', 74, 5.9, 0.3], ['schale', 74, 6.2, 0.1]], fl: [[50, 0, 7, 0.07], [57, 0.2, 7, 0.06], [55, 2.6, 6, 0.05], [62, 2.6, 8, 0.05], [54, 5, 7, 0.06]] },
  death: { v: 1.6, l: [['filz', 50, 0.5, 0.36], ['filz', 57, 1.3, 0.26], ['filz', 56, 2.2, 0.26], ['filz', 53, 3.2, 0.26], ['filz', 38, 4.2, 0.45], ['filz', 45, 4.25, 0.24]], fl: [[38, 0, 7.5, 0.1], [45, 0.6, 6, 0.07], [51, 1.6, 4, 0.035]], extra: 'death' },
  sleep: { v: 1, l: [['filz', 45, 0.1, 0.22], ['filz', 57, 0.9, 0.2], ['filz', 64, 1.8, 0.18], ['filz', 60, 2.9, 0.16]], fl: [[45, 0, 5.5, 0.05], [52, 0.4, 5, 0.04]], extra: 'sleep' }
};
function motivSpielen(name, vol) {
  const m = MOTIV[name], t = AC.currentTime + 0.02; vol *= m.v;
  const z = { ziel: N.sfx, sz: N.send, send: 0.4 };
  m.l.forEach((x) => note(x[0], x[1], t + x[2], x[3] * vol, z));
  if (m.fl) m.fl.forEach((x) => flaechenTon(x[0], t + x[1], x[2], x[3] * vol, { ziel: N.sfx, sz: N.send, lp: 900 }));
  if (m.extra === 'quest') spiel(hol('trommel', 1), N.sfx, { t: t, g: 0.3 * vol, rate: 1.1, send: 0.15, sz: N.send });
  if (m.extra === 'death') { spiel(hol('trommel', 0), N.sfx, { t: t, g: 0.75 * vol, rate: 0.72, send: 0.5, sz: N.send }); spiel(hol('trommel', 1), N.sfx, { t: t + 4.2, g: 0.45 * vol, rate: 0.7, send: 0.5, sz: N.send }); }
  if (m.extra === 'sleep') spiel(hol('atem', 0), N.sfx, { t: t + 0.3, g: vol });
}

// ---------------------------------------------------------------- Kontext / iOS
function weiter() { // resume() darf ablehnen, haengen oder fehlen
  if (!AC || !gewollt || AC.state === 'running' || AC.state === 'closed') return Promise.resolve();
  try {
    const p = AC.resume();
    if (!p || !p.then) return Promise.resolve();
    return Promise.race([p.catch(() => {}), new Promise((r) => setTimeout(r, 800))]);
  } catch (e) { return Promise.resolve(); }
}
function lauscherAn() { // nach Anruf/Siri/Tabwechsel ('interrupted') holt die naechste Beruehrung den Ton zurueck
  if (lauscher || typeof window === 'undefined' || !window.addEventListener) return;
  lauscher = true;
  ['touchend', 'pointerup', 'mousedown', 'keydown'].forEach((n) => window.addEventListener(n, () => { weiter(); }, { capture: true, passive: true }));
  window.addEventListener('pageshow', () => { weiter(); });
  if (typeof document !== 'undefined') document.addEventListener('visibilitychange', () => { if (!document.hidden) weiter(); });
}
function bereit() { return !!(AC && N && gewollt && AC.state === 'running'); }

function normEnv(e) {
  const x = e || {}, h = (v) => klemm(zahl(v, 0), 0, 1);
  return { night: h(x.night), coast: h(x.coast), jungle: h(x.jungle), height: h(x.height), rain: h(x.rain), storm: h(x.storm), fire: h(x.fire), danger: h(x.danger), cave: !!x.cave, sleep: !!x.sleep, menu: !!x.menu, hour: zahl(x.hour, 12) };
}

function warne(wo, e) { if (typeof console !== 'undefined') console.warn('Ton (' + wo + '):', e); }

// Pro Takt ein Haeppchen: Klang, Instrumententon oder Teil einer Schleife
function vorberechnen() {
  if (!vorrat.length) return;
  const x = vorrat[0].split('|');
  if (x[0][0] === '~') {
    const a = x[0].slice(1);
    if (!puffer['l_' + a]) { if (!bauten[a]) bauten[a] = schleifenBau(a); if (!bauten[a].next().done) return; delete bauten[a]; }
  } else if (LAGEN[x[0]]) holTon(x[0], +x[1]); else hol(x[0], +x[1]);
  vorrat.shift();
}

// ---------------------------------------------------------------- Oeffentliche Schnittstelle
export const Audio2 = {
  // Aus einer Nutzergeste aufrufen. Mehrfachaufruf ist erlaubt. Liefert true, wenn der Ton laeuft.
  async start() {
    try {
      gewollt = true;
      if (AC && AC.state === 'closed') { AC = null; N = null; }
      if (!AC) {
        const K = typeof window !== 'undefined' ? (window.AudioContext || window.webkitAudioContext) : null;
        if (!K) return false;
        try { AC = new K({ latencyHint: 'interactive' }); } catch (e) { AC = new K(); }
      }
      const p = weiter(); // noch synchron in der Geste
      if (!N) {
        const q = AC.createBufferSource(); q.buffer = AC.createBuffer(1, 1, 22050); q.connect(AC.destination); q.start(0); // entsperrt aeltere iOS-Versionen
        q.onended = () => trenn([q]);
        aufbau();
      }
      lauscherAn();
      await p;
      return AC.state === 'running';
    } catch (e) { warne('start', e); if (!N || !N.gefahrSend || !M) N = null; return false; }
  },

  setVolumes(musik, sfx) {
    volM = klemm(zahl(musik, volM), 0, 1); volS = klemm(zahl(sfx, volS), 0, 1);
    if (!AC || !N) return;
    try { zu(N.musik.gain, volM, 0.05); zu(N.musikSend.gain, volM, 0.05); zu(N.sfx.gain, volS, 0.05); zu(N.amb.gain, volS, 0.05); zu(N.send.gain, volS, 0.05); } catch (e) { warne('setVolumes', e); }
  },

  suspend() {
    gewollt = false;
    try { if (AC && AC.state === 'running') { const p = AC.suspend(); if (p && p.catch) p.catch(() => {}); } } catch (e) { warne('suspend', e); }
  },

  resume() { if (!AC) return; gewollt = true; weiter(); },

  sfx(name, { vol = 1, pan = 0, dist = 0 } = {}) {
    if (!bereit()) { weiter(); return; }
    if (volS <= 0.001) return;
    try {
      const jetzt = AC.currentTime;
      if (zuletzt[name] !== undefined && jetzt - zuletzt[name] < 0.03) return; // Dopplungen im selben Bild
      const v = klemm(zahl(vol, 1), 0, 2), p = klemm(zahl(pan, 0), -1, 1), d = Math.max(0, zahl(dist, 0));
      if (aktiv > 44 && v < 0.9) return;
      zuletzt[name] = jetzt;
      if (MOTIV[name]) { motivSpielen(name, v); return; }
      if (name === 'thunder') {
        const x = klemm(d <= 1 ? d : d / 3000, 0, 1), n = Math.pow(1 - x, 1.3);
        if (n > 0.08) spiel(hol('donner_nah', variante('donner_nah')), N.sfx, { g: v * n, rate: rnd(0.88, 1.08), pan: p, lp: 900 + 14000 * n * n, send: 0.35 * v * n, sz: N.send });
        if (x > 0.15) spiel(hol('donner_fern', variante('donner_fern')), N.sfx, { t: jetzt + x * 0.3, g: v * (0.55 + 0.45 * Math.min(1, x * 2)) * (1 - 0.35 * x), rate: rnd(0.8, 1.1), pan: p, send: 0.5 * v, sz: N.send });
        return;
      }
      const r = REZ[name]; if (!r) return;
      const a = 1 / (1 + Math.pow(d / 9, 1.7)); if (a * v < 0.01) return;
      const fest = name === 'ship' || name === 'radio' || name === 'heartbeat' || name === 'flare';
      spiel(hol(name, variante(name)), N.sfx, { g: v * a, rate: fest ? 1 : rnd(0.94, 1.07), pan: p, lp: d > 2 ? Math.max(500, 15000 * Math.exp(-d / 16)) : 0, send: v * (Math.max(r.h, hoehle ? 0.35 : 0) * a + (d > 2 ? 0.25 * Math.sqrt(a) * Math.min(1, d / 20) : 0)), sz: N.send });
    } catch (e) { warne('sfx ' + name, e); }
  },

  step(surface, run) {
    if (!bereit() || volS <= 0.001 || aktiv > 34) return;
    try {
      const n = REZ['step_' + surface] ? 'step_' + surface : 'step_sand', jetzt = AC.currentTime;
      if (zuletzt.schritt !== undefined && jetzt - zuletzt.schritt < 0.09) return;
      zuletzt.schritt = jetzt; Z.fuss = -(Z.fuss || 1);
      spiel(hol(n, variante(n)), N.sfx, { g: (run ? 1.35 : 0.9) * rnd(0.8, 1.05), rate: (run ? 1.06 : 0.97) * rnd(0.94, 1.06), pan: 0.1 * Z.fuss, send: hoehle ? 0.35 : REZ[n].h, sz: N.send });
    } catch (e) { warne('step', e); }
  },

  // Jedes Bild aufrufen; intern wird nur etwa zehnmal pro Sekunde gerechnet
  update(dt, env) {
    if (!AC || !N || !gewollt) return;
    const d = klemm(zahl(dt, 0.016), 0, 0.5);
    if (AC.state !== 'running') return;
    try {
      takt += d; if (takt < 0.1) return;
      const s = takt; takt = 0;
      // iOS-Eigenheit: Zustand 'running', aber die Uhr steht -> einmal neu anstossen
      if (AC.currentTime === uhr) { uhrSteht += s; if (uhrSteht > 2) { uhrSteht = -4; const p = AC.suspend(); if (p && p.then) p.then(() => weiter(), () => {}); return; } } else { uhr = AC.currentTime; if (uhrSteht > 0) uhrSteht = 0; }
      const e = normEnv(env);
      ambTakt(s, e); musikTakt(s, e);
      vorberechnen();
    } catch (e) { takt = 0; warne('update', e); }
  }
};
