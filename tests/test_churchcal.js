// node test_churchcal.js — checks churchcal.js against published calendar values.
const C = require('../calendar/churchcal.js');
let bad = 0;
const eq = (what, got, want) => { if (got !== want) { bad++; console.log('FAIL', what, 'got', got, 'want', want); } };
const T = require('../calendar/churchcal_checks.json');
for (const [y, d] of Object.entries(T.pascha)) eq('pascha ' + y, C.iso(C.pascha(+y)), d);
for (const [d, t] of Object.entries(T.tone)) eq('tone ' + d, C.tone(d), t);
for (const [d, n] of Object.entries(T.names)) { const x = C.day(d), g = x.movable || x.sunday || x.feast; eq('name ' + d, g && n.startsWith(g) ? n : g, n); }
for (const [d, f] of Object.entries(T.fast)) eq('fast ' + d, C.fast(d), f);
console.log(bad ? bad + ' failed' : 'all ' + (Object.keys(T.pascha).length + Object.keys(T.tone).length + Object.keys(T.names).length + Object.keys(T.fast).length) + ' checks passed');
process.exit(bad ? 1 : 0);
