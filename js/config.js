/* Gestrandet – alle Spieldaten an einem Ort: Gegenstaende, Rezepte, Balance, Geschichte.
   Wer nur Werte aendern will, muss nur diese Datei anfassen. */
export const VERSION = '2.0.0';

/* Supporter-Pack: bleibt unsichtbar, bis hier der echte Stripe-Payment-Link steht. */
export const SUPPORTER_LINK = '';
export const SUPPORTER_PRICE = '2,99 €';
export const SUPPORTER_HASHES = ['176360c1', 'aa3845fc', 'da4e1626', '05e286a4'];

export const BAL = {
  dayLen: 540,                 // Sekunden pro Spieltag
  walk: 3.3, run: 5.9,
  hunger: 0.115, thirst: 0.165, energy: 0.075,   // Verlust pro Sekunde
  stack: 20, stackPack: 45,    // Traglast je Gegenstand ohne/mit Rucksack
  fireMax: 30, fireStart: 9, hoursPerLog: 2.5,   // Lagerfeuer in Spielstunden
  torchHours: 7,
};
export const DIFF = {
  leicht: { nm: 'Erkunder', desc: 'Mehr Ruhe. Tiere greifen seltener an, Hunger kommt langsamer.', need: 0.6, dmg: 0.55, aggro: 0.6 },
  normal: { nm: 'Überlebender', desc: 'So ist das Spiel gedacht.', need: 1, dmg: 1, aggro: 1 },
  hart:   { nm: 'Verloren', desc: 'Knappe Vorräte, gefährliche Nächte. Der Tod löscht den Spielstand.', need: 1.4, dmg: 1.5, aggro: 1.35 },
};

export const ITEMS = {
  holz: { nm: 'Holz', d: 'Äste und Scheite. Baumaterial und Brennstoff.' },
  stein: { nm: 'Stein', d: 'Handlich, scharfkantig, überall zu finden.' },
  faser: { nm: 'Pflanzenfaser', d: 'Aus Farn und Schilf. Lässt sich zu Seil drehen.' },
  palmzweig: { nm: 'Palmzweige', d: 'Zum Dachdecken. Auf Glut gelegt geben sie dichten Rauch.' },
  ton: { nm: 'Lehm', d: 'Vom Teich und aus dem Sumpf. Im Feuer wird er hart.' },
  metall: { nm: 'Altmetall', d: 'Blech, Nieten, Beschläge aus den Wracks.' },
  stoff: { nm: 'Stoff', d: 'Sitzbezüge, Kleidung, Planen.' },
  leder: { nm: 'Leder', d: 'Zäh und warm.' },
  seil: { nm: 'Seil', d: 'Aus drei Fasern gedreht. Hält fast alles zusammen.' },
  kohle: { nm: 'Holzkohle', d: 'Brennt heiß genug, um Metall weich zu machen.' },
  draht: { nm: 'Kupferdraht', d: 'Eine Spule aus dem Frachter. Kaum oxidiert.', key: 1 },
  roehre: { nm: 'Funkröhre', d: 'Noch heil. In Tuch gewickelt, als hätte jemand sie retten wollen.', key: 1 },
  batterie: { nm: 'Bordbatterie', d: 'Aus dem Heck des Flugzeugs. Ein Rest Spannung ist noch da.', key: 1 },
  segel: { nm: 'Segeltuch', d: 'Schwer, salzig, fast unbeschädigt.', key: 1 },
  beere: { nm: 'Beeren', d: 'Sauer, aber harmlos.', eat: { hunger: 7, thirst: 3 } },
  kokos: { nm: 'Kokosnuss', d: 'Essen und Trinken in einem.', eat: { hunger: 13, thirst: 18 } },
  banane: { nm: 'Bananen', d: 'Klein und mehlig.', eat: { hunger: 15 } },
  pilz: { nm: 'Leuchtpilz', d: 'Wächst nur im Dunkeln. Im Eintopf unbedenklich, roh nicht.', eat: { hunger: 8, risk: 0.6 } },
  fischRoh: { nm: 'Roher Fisch', d: 'Besser braten.', eat: { hunger: 12, risk: 0.35 }, cook: 'fischGeb' },
  fischGeb: { nm: 'Gebratener Fisch', d: 'Zart und rauchig.', eat: { hunger: 34, heal: 6 }, meal: 1 },
  krabbe: { nm: 'Krabbe', d: 'Muss gegart werden.', cook: 'krabbeGeb' },
  krabbeGeb: { nm: 'Gegarte Krabbe', d: 'Viel Schale, gutes Fleisch.', eat: { hunger: 24, heal: 4 }, meal: 1 },
  fleischRoh: { nm: 'Rohes Fleisch', d: 'Verdirbt nicht, macht aber krank.', eat: { hunger: 14, risk: 0.55 }, cook: 'fleischGeb' },
  fleischGeb: { nm: 'Gebratenes Fleisch', d: 'Eine richtige Mahlzeit.', eat: { hunger: 44, heal: 10 }, meal: 1 },
  trocken: { nm: 'Dörrfleisch', d: 'Hält ewig. Der beste Proviant.', eat: { hunger: 30, energy: 8, heal: 4 }, meal: 1 },
  eintopf: { nm: 'Eintopf', d: 'Warm bis in die Fingerspitzen.', eat: { hunger: 62, thirst: 26, heal: 22, energy: 14, warm: 1 }, meal: 1 },
  konserve: { nm: 'Konserve', d: 'Ohne Etikett. Jedes Mal eine Überraschung.', eat: { hunger: 38 }, meal: 1 },
  heilkraut: { nm: 'Heilkraut', d: 'Wächst am Berghang. Nimmt das Gift aus der Wunde.', eat: { hunger: 2, heal: 10, cure: 1 } },
  verband: { nm: 'Verband', d: 'Stillt die Blutung.', eat: { heal: 30 } },
  salbe: { nm: 'Kräutersalbe', d: 'Heilt tief und nimmt jedes Gift.', eat: { heal: 60, cure: 1 } },
  messer: { nm: 'Messer', d: 'Sammeln geht schneller, Tiere geben mehr her.', tool: 1 },
  axt: { nm: 'Steinaxt', d: 'Fällt Bäume.', tool: 1, wpn: { dmg: 12, reach: 2.0 }, hand: 'h_axt' },
  axt2: { nm: 'Metallaxt', d: 'Fällt Bäume in wenigen Schlägen.', tool: 1, wpn: { dmg: 20, reach: 2.1 }, hand: 'h_axt2' },
  hacke: { nm: 'Spitzhacke', d: 'Bricht große Felsen auf.', tool: 1, hand: 'h_hacke' },
  speer: { nm: 'Holzspeer', d: 'Stechen, werfen, fischen. Kann beim Wurf brechen.', wpn: { dmg: 16, reach: 2.7, thr: 26, brk: 0.3 }, hand: 'h_speer' },
  speer2: { nm: 'Metallspeer', d: 'Fliegt gerade und bricht fast nie.', wpn: { dmg: 26, reach: 2.8, thr: 42, brk: 0.05 }, hand: 'h_speer2' },
  fackel: { nm: 'Fackel', d: 'Licht für die Höhle. Tiere meiden sie.', hand: 'h_fackel' },
  flasche: { nm: 'Kanister', d: 'Fasst drei Rationen Wasser.', tool: 1 },
  topf: { nm: 'Tontopf', d: 'Für Eintopf und Salbe.', tool: 1 },
  rucksack: { nm: 'Rucksack', d: 'Du kannst mehr als doppelt so viel tragen.', tool: 1 },
  weste: { nm: 'Lederweste', d: 'Fängt ein Drittel der Bisse und Stöße ab.', tool: 1 },
  leuchtrakete: { nm: 'Signalrakete', d: 'Eine einzige. Warte auf ein Schiff.', key: 1 },
};

/* st: benoetigte Station in der Naehe. grp: Reiter im Baumenue. n: Ergebnismenge */
export const RECIPES = [
  { id: 'seil', grp: 'tool', cost: { faser: 3 } },
  { id: 'axt', grp: 'tool', cost: { holz: 2, stein: 2, seil: 1 }, uniq: 1 },
  { id: 'speer', grp: 'tool', cost: { holz: 2, stein: 1, seil: 1 } },
  { id: 'fackel', grp: 'tool', cost: { holz: 1, faser: 2 } },
  { id: 'hacke', grp: 'tool', cost: { holz: 3, stein: 4, seil: 2 }, uniq: 1, st: 'werkbank' },
  { id: 'axt2', grp: 'tool', cost: { holz: 2, metall: 4, leder: 1, kohle: 2 }, uniq: 1, st: 'ofen' },
  { id: 'speer2', grp: 'tool', cost: { holz: 2, metall: 3, seil: 1, kohle: 1 }, st: 'ofen' },
  { id: 'messer', grp: 'tool', cost: { holz: 1, metall: 2, kohle: 1 }, uniq: 1, st: 'ofen' },
  { id: 'feuer', grp: 'camp', build: 1, cost: { holz: 4, stein: 3 }, d: 'Wärme, Licht, Kochen. Tiere halten Abstand.' },
  { id: 'schutz', grp: 'camp', build: 1, cost: { holz: 6, palmzweig: 4, faser: 4 }, d: 'Ein Dach zum Schlafen. Hält Regen ab.' },
  { id: 'werkbank', grp: 'camp', build: 1, cost: { holz: 8, stein: 4, seil: 2 }, d: 'Macht bessere Werkzeuge und Bauten möglich.' },
  { id: 'truhe', grp: 'camp', build: 1, cost: { holz: 8, seil: 1 }, d: 'Lagerplatz ohne Gewichtsgrenze.' },
  { id: 'fackelstaender', grp: 'camp', build: 1, cost: { holz: 2, faser: 3 }, d: 'Brennt jede Nacht und schreckt Tiere ab.' },
  { id: 'regenfaenger', grp: 'camp', build: 1, cost: { holz: 5, stoff: 2, seil: 2 }, st: 'werkbank', d: 'Sammelt sauberes Wasser, bei Regen besonders schnell.' },
  { id: 'trockengestell', grp: 'camp', build: 1, cost: { holz: 6, seil: 2 }, st: 'werkbank', d: 'Macht aus rohem Fleisch und Fisch haltbaren Proviant.' },
  { id: 'falle', grp: 'camp', build: 1, cost: { holz: 3, seil: 2 }, st: 'werkbank', d: 'Fängt über Nacht Kleinwild. Am besten im Dschungel.' },
  { id: 'palisade', grp: 'camp', build: 1, cost: { holz: 5, seil: 1 }, st: 'werkbank', d: 'Hält Tiere draußen.' },
  { id: 'ofen', grp: 'camp', build: 1, cost: { ton: 8, stein: 8 }, st: 'werkbank', d: 'Brennt Lehm und schmilzt Metall.' },
  { id: 'huette', grp: 'camp', build: 1, cost: { holz: 20, palmzweig: 10, seil: 6, stoff: 2 }, st: 'werkbank', d: 'Sicher schlafen. Kälte, Sturm und Tiere bleiben draußen.' },
  { id: 'verband', grp: 'care', cost: { stoff: 1, faser: 1 } },
  { id: 'topf', grp: 'care', cost: { ton: 3 }, uniq: 1, st: 'feuer' },
  { id: 'salbe', grp: 'care', cost: { heilkraut: 2, kokos: 1 }, st: 'feuer', needs: 'topf' },
  { id: 'kohle', grp: 'care', n: 2, cost: { holz: 3 }, st: 'ofen' },
  { id: 'rucksack', grp: 'wear', cost: { stoff: 3, seil: 2 }, uniq: 1 },
  { id: 'weste', grp: 'wear', cost: { leder: 4, seil: 2 }, uniq: 1, st: 'werkbank' },
  { id: 'segel', grp: 'wear', cost: { stoff: 7, seil: 3 }, uniq: 1, st: 'werkbank' },
];
export const GROUPS = [['tool', 'Werkzeug'], ['camp', 'Lager'], ['care', 'Versorgung'], ['wear', 'Ausrüstung']];
export const BUILD_NM = { feuer: 'Lagerfeuer', schutz: 'Unterschlupf', huette: 'Hütte', werkbank: 'Werkbank', truhe: 'Truhe', trockengestell: 'Trockengestell', regenfaenger: 'Regenfänger', ofen: 'Brennofen', palisade: 'Palisade', falle: 'Falle', fackelstaender: 'Fackelständer' };
export const RAFT = [
  { nm: 'Rumpf bauen', cost: { holz: 20, seil: 5 } },
  { nm: 'Mast und Segel setzen', cost: { holz: 10, seil: 3, segel: 1 } },
  { nm: 'Proviant verstauen' },
];
export const RAFT_MEALS = 5;

/* Orte auf der Insel: Winkel in Grad (0 = Osten, 90 = Sueden), s = Meter landeinwaerts – oder feste Koordinaten */
export const PLACES = {
  flugzeug: { a: 97, s: 13, nm: 'Absturzstelle', r: 13 },
  bucht: { a: 58, s: 7, nm: 'Floßbucht', r: 9 },
  teich: { x: -16, z: 16, nm: 'Süßwasserteich', r: 10 },
  dschungel: { x: -55, z: -4, nm: 'Dschungel', r: 24 },
  lager: { x: -62, z: -14, nm: 'Verlassenes Lager', r: 8 },
  ruine: { x: -44, z: 14, nm: 'Alte Mauern', r: 8 },
  sumpf: { x: 60, z: 12, nm: 'Sumpf', r: 21 },
  frachter: { a: -38, s: 3, nm: 'Frachterwrack', r: 16 },
  hoehle: { x: 10, z: -22, nm: 'Höhle', r: 7 },
  station: { x: -27, z: -50, nm: 'Wetterstation', r: 9 },
  gipfel: { x: 3, z: -52, nm: 'Gipfel', r: 6 },
  heck: { x: 30, z: 34, nm: 'Flugzeugheck', r: 8 },
};

/* Geschichte: die sieben Blaetter des Vorgaengers (Originaltexte) */
export const FRAGS = [
  { tag: 3, at: 'strandwest', txt: 'Die Rettungsweste hat mich getragen, sonst nichts.\n\nIch ritze die Tage in einen Palmstamm. Es ist albern, aber es ist etwas, das ich tun kann.' },
  { tag: 9, at: 'teich', txt: 'Man muss das Wasser abkochen. Ich habe das auf die harte Tour gelernt, zwei Tage lang.\n\nWer immer das hier liest: fang nicht mit dem Teich an.' },
  { tag: 17, at: 'bucht', txt: 'Der Rumpf steht. Ich habe ihn dreimal umgebaut, bis er nicht mehr knarrt.\n\nNachts träume ich von einer Küste, die ich nie gesehen habe. Ich wache immer auf, bevor ich ankomme.' },
  { tag: 23, at: 'frachter', txt: 'Der Sturm hat das Floß gegen die Felsen geworfen. Zwei Wochen Arbeit in einer Nacht.\n\nIch habe zu weit unten gebaut. Ich habe es besser gewusst.' },
  { tag: 29, at: 'gipfel', txt: 'Ein Schiff. Ich habe geschrien, bis meine Stimme weg war, und mit einem brennenden Ast gewinkt.\n\nEs hat mich nicht gesehen. Ich habe den ganzen Tag am Strand gesessen.' },
  { tag: 34, at: 'hoehle', txt: 'Segeltuch, angespült, kaum beschädigt. Zu spät für den Sturm, gerade recht für den Neuanfang.\n\nIch fange noch einmal von vorne an. Das ist das letzte Mal, das schwöre ich mir.' },
  { tag: 41, at: 'lager', txt: 'Das Fieber kommt in Wellen. Ich bringe das Tuch in die Höhle, dort ist es trocken.\n\nMorgen. Morgen fange ich an.' },
];
export const STATION_LOG = [
  { title: 'Wetterstation · Dienstbuch', txt: 'Barometer fällt seit gestern. Ablösung überfällig.\n\nSender wieder ausgefallen. Es fehlen: eine Röhre, Draht für die Antenne, Strom.\n\nWer das liest und Ersatz hat: nachts senden. Nachts trägt es weiter.' },
];

/* Zielkette: fuehrt durch das Spiel, laesst sich aber jederzeit ueberspringen */
export const GOALS = [
  { id: 'move', ch: 'Kapitel 1 · Angespült', t: 'Sieh dich bei der Absturzstelle um', at: 'flugzeug', ok: g => g.S.f.kanister },
  { id: 'coll', ch: 'Kapitel 1 · Angespült', t: 'Sammle 4 Holz, 3 Steine und 5 Fasern', ok: g => g.S.st.holz >= 4 && g.S.st.stein >= 3 && g.S.st.faser >= 5 },
  { id: 'axt', ch: 'Kapitel 1 · Angespült', t: 'Drehe ein Seil und baue eine Steinaxt', ok: g => g.has('axt') || g.has('axt2') },
  { id: 'fire', ch: 'Kapitel 1 · Angespült', t: 'Entzünde ein Lagerfeuer', ok: g => g.S.st.feuer >= 1 },
  { id: 'water', ch: 'Kapitel 1 · Angespült', t: 'Fülle den Kanister am Teich und koche das Wasser ab', at: 'teich', ok: g => g.S.f.abgekocht },
  { id: 'sleep', ch: 'Kapitel 1 · Angespült', t: 'Baue einen Unterschlupf und überstehe die Nacht', ok: g => g.S.f.geschlafen },
  { id: 'bench', ch: 'Kapitel 2 · Festen Boden gewinnen', t: 'Baue eine Werkbank', ok: g => g.S.st.werkbank >= 1 },
  { id: 'hunt', ch: 'Kapitel 2 · Festen Boden gewinnen', t: 'Baue einen Speer und erlege ein Wildschwein', at: 'dschungel', ok: g => g.S.st.boar >= 1 },
  { id: 'camp', ch: 'Kapitel 2 · Festen Boden gewinnen', t: 'Jemand war vor dir hier. Finde sein Lager im Dschungel', at: 'lager', ok: g => g.S.f.p_lager },
  { id: 'peak', ch: 'Kapitel 3 · Spuren', t: 'Besteige den Gipfel und halte Ausschau', at: 'gipfel', ok: g => g.S.f.gipfel },
  { id: 'cave', ch: 'Kapitel 3 · Spuren', t: 'Nimm Fackeln mit und erkunde die Höhle', at: 'hoehle', ok: g => g.S.f.segelort },
  { id: 'stat', ch: 'Kapitel 3 · Spuren', t: 'Untersuche die Wetterstation am Berg', at: 'station', ok: g => g.S.f.station },
  { id: 'out', ch: 'Kapitel 4 · Fort von hier', t: 'Finde einen Weg nach Hause: Floß, Funk oder ein Schiff', ok: g => false },
];

export const ACHIEVEMENTS = [
  { id: 'first_fire', nm: 'Erster Funke', desc: 'Entzünde dein erstes Lagerfeuer' },
  { id: 'survive_3', nm: 'Durchhalter', desc: 'Überlebe 3 Tage' },
  { id: 'survive_7', nm: 'Eine Woche', desc: 'Überlebe 7 Tage' },
  { id: 'survive_14', nm: 'Hartgesotten', desc: 'Überlebe 14 Tage' },
  { id: 'reach_peak', nm: 'Gipfelstürmer', desc: 'Erreiche den Berggipfel' },
  { id: 'explore_cave', nm: 'Höhlenforscher', desc: 'Finde das trockene Versteck in der Höhle' },
  { id: 'first_win', nm: 'Entkommen', desc: 'Verlasse die Insel zum ersten Mal' },
  { id: 'win_signal', nm: 'Notruf', desc: 'Werde von einem Schiff entdeckt' },
  { id: 'win_radio', nm: 'Hört mich jemand?', desc: 'Repariere den Sender und werde abgeholt' },
  { id: 'win_stay', nm: 'Angekommen', desc: 'Entscheide dich zu bleiben' },
  { id: 'win_fast', nm: 'Schnelle Flucht', desc: 'Entkomme in höchstens 5 Tagen' },
  { id: 'collector', nm: 'Sammler', desc: 'Sammle 150 Gegenstände in einer Runde' },
  { id: 'woodcutter', nm: 'Holzfäller', desc: 'Sammle 60 Holz in einer Runde' },
  { id: 'hunter', nm: 'Jäger', desc: 'Erlege 5 Wildschweine in einer Runde' },
  { id: 'waran', nm: 'Drachentöter', desc: 'Besiege einen Waran' },
  { id: 'smith', nm: 'Schmied', desc: 'Stelle ein Werkzeug aus Metall her' },
  { id: 'home', nm: 'Vier Wände', desc: 'Baue eine Hütte' },
  { id: 'chronist', nm: 'Chronist', desc: 'Finde alle 7 Blätter des Vorgängers' },
  { id: 'cartograph', nm: 'Kartograf', desc: 'Entdecke alle Orte der Insel' },
  { id: 'survivor', nm: 'Überlebenskünstler', desc: 'Entkomme 5 Mal' },
];
export const RANKS = [[0, 'Schiffbrüchig'], [30, 'Strandläufer'], [60, 'Überlebend'], [110, 'Inselkenner'], [170, 'Wildnisprofi'], [240, 'Insellegende'], [330, 'Meister der Wildnis']];

export const SKINS = [
  { id: 'default', nm: 'Überlebende(r)', body: 0xb0583f, legs: 0x6f86a0, hat: 0xffffff, skin: 0xd9a27c, hair: 0x3a2a20, unlock: 'start' },
  { id: 'jungle', nm: 'Dschungel-Scout', body: 0x6f8a4e, legs: 0x54603c, hat: 0x9aa56a, skin: 0xb87f58, hair: 0x201812, unlock: 'ach', req: 'explore_cave' },
  { id: 'sailor', nm: 'Seefahrer', body: 0x44688c, legs: 0xd8d4c8, hat: 0x5a7490, skin: 0xe0ad88, hair: 0x6a4a2a, unlock: 'ach', req: 'first_win' },
  { id: 'veteran', nm: 'Insel-Veteran', body: 0x7d5540, legs: 0x5a4636, hat: 0xa8784e, skin: 0xa06d48, hair: 0x8a8680, unlock: 'ach', req: 'survive_7' },
  { id: 'golden', nm: 'Goldener König', body: 0xd6a634, legs: 0x8f6e2a, hat: 0xffd766, skin: 0xd9a27c, hair: 0x4a3018, unlock: 'ach', req: 'survivor' },
  { id: 'shadow', nm: 'Schattenwandler', body: 0x3c3f4a, legs: 0x2b2d36, hat: 0x55586a, skin: 0xc49a80, hair: 0x15151a, unlock: 'supporter' },
  { id: 'sunset', nm: 'Sonnenuntergang', body: 0xd9603a, legs: 0x9c3c50, hat: 0xeba04a, skin: 0x8a5a3c, hair: 0x1c1210, unlock: 'supporter' },
  { id: 'ocean', nm: 'Tiefsee', body: 0x2f7f92, legs: 0x1f4f63, hat: 0x58a7b4, skin: 0xe0ad88, hair: 0x9a6a3a, unlock: 'supporter' },
];
/* Tagesaufgaben: jeden Morgen drei neue */
export const TASKS = [
  { id: 'holz', nm: 'Sammle 10 Holz', n: 10, k: 'holz' }, { id: 'stein', nm: 'Sammle 6 Steine', n: 6, k: 'stein' },
  { id: 'faser', nm: 'Sammle 8 Fasern', n: 8, k: 'faser' }, { id: 'fisch', nm: 'Fange 2 Fische', n: 2, k: 'fischRoh' },
  { id: 'essen', nm: 'Iss 3 warme Mahlzeiten', n: 3, k: 'meal' }, { id: 'bau', nm: 'Stelle 3 Dinge her', n: 3, k: 'craft' },
  { id: 'jagd', nm: 'Erlege ein Tier', n: 1, k: 'kill' }, { id: 'krabbe', nm: 'Fange 2 Krabben', n: 2, k: 'krabbe' },
  { id: 'weg', nm: 'Lauf 600 Meter', n: 600, k: 'dist' },
];
