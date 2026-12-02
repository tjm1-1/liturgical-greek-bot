/* churchcal.js — Greek Orthodox (GOARCH) church calendar for any date.
 *
 * Fixed feasts follow the Revised Julian ("New") calendar, so they keep the
 * same civil date every year. The movable cycle (Triodion, Great Lent,
 * Holy Week, Pentecostarion) is counted from each year's Orthodox Pascha,
 * computed with the Julian Paschalion and converted to the civil calendar.
 * The tone of the week (Octoechos) restarts every year after Thomas Sunday.
 *
 * Mirror of churchcal.py; both must give identical results
 * (test: node test_churchcal.js && python3 test_churchcal.py).
 *
 * Browser: <script src="churchcal.js"></script> defines window.ChurchCal.
 * Node:    const ChurchCal = require('./churchcal.js');
 */
(function (root) {
  'use strict';
  const DAY = 864e5;

  // ---------- dates (local midnight, DST-safe arithmetic) ----------
  function mk(y, m, d) { return new Date(y, m - 1, d); }
  function toDate(x) {
    if (x instanceof Date) return mk(x.getFullYear(), x.getMonth() + 1, x.getDate());
    const p = String(x).split('-').map(Number);
    return mk(p[0], p[1], p[2]);
  }
  function iso(d) {
    const p = n => String(n).padStart(2, '0');
    return d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate());
  }
  function addDays(d, n) { return mk(d.getFullYear(), d.getMonth() + 1, d.getDate() + n); }
  function diff(a, b) { return Math.round((Date.UTC(a.getFullYear(), a.getMonth(), a.getDate()) - Date.UTC(b.getFullYear(), b.getMonth(), b.getDate())) / DAY); }
  function md(d) { return (d.getMonth() + 1) * 100 + d.getDate(); }

  // ---------- Pascha ----------
  // Julian computus (Meeus), then shift to the civil (Gregorian) date.
  function pascha(year) {
    const a = year % 4, b = year % 7, c = year % 19;
    const d = (19 * c + 15) % 30, e = (2 * a + 4 * b - d + 34) % 7;
    const month = Math.floor((d + e + 114) / 31), day = ((d + e + 114) % 31) + 1;
    const shift = Math.floor(year / 100) - Math.floor(year / 400) - 2;
    return mk(year, month, day + shift);
  }

  // ---------- movable cycle, by days from Pascha ----------
  const MOVABLE = {
    '-70': 'Sunday of the Publican and Pharisee',
    '-63': 'Sunday of the Prodigal Son',
    '-57': 'Saturday of Souls',
    '-56': 'Judgment Sunday (Meatfare Sunday)',
    '-50': 'Saturday of the Holy Ascetics',
    '-49': 'Forgiveness Sunday',
    '-48': 'Clean Monday',
    '-43': 'Saturday of St. Theodore',
    '-42': 'Sunday of Orthodoxy',
    '-35': 'Sunday of St. Gregory Palamas',
    '-28': 'Sunday of the Holy Cross',
    '-21': 'Sunday of St. John of the Ladder',
    '-15': 'Saturday of the Akathist',
    '-14': 'Sunday of St. Mary of Egypt',
    '-8': 'Saturday of Lazarus',
    '-7': 'Palm Sunday',
    '-6': 'Holy Monday', '-5': 'Holy Tuesday', '-4': 'Holy Wednesday',
    '-3': 'Holy Thursday', '-2': 'Holy Friday', '-1': 'Holy Saturday',
    '0': 'Holy Pascha',
    '1': 'Bright Monday', '2': 'Bright Tuesday', '3': 'Bright Wednesday',
    '4': 'Bright Thursday', '5': 'Life-giving Spring', '6': 'Bright Saturday',
    '7': 'Sunday of Thomas',
    '14': 'Sunday of the Myrrh-bearing Women',
    '21': 'Sunday of the Paralytic',
    '24': 'Mid-Pentecost',
    '28': 'Sunday of the Samaritan Woman',
    '35': 'Sunday of the Blind Man',
    '38': 'Apodosis of Pascha',
    '39': 'Holy Ascension',
    '42': 'Sunday of the Holy Fathers of the First Ecumenical Council',
    '48': 'Saturday of Souls',
    '49': 'Holy Pentecost',
    '50': 'Monday of the Holy Spirit',
    '56': 'Sunday of All Saints'
  };
  // Great feasts (and Great Lent's first day) worth a "next feast" card.
  const MOVABLE_KEYS = { '-48': 'lent', '-7': 'palm', '0': 'pascha', '39': 'ascension', '49': 'pentecost' };

  // ---------- fixed feasts (same civil date every year) ----------
  const FIXED = {
    901: ['newyear', 'Ecclesiastical New Year'],
    908: ['nativity-theotokos', 'Nativity of the Theotokos'],
    914: ['cross', 'Elevation of the Holy Cross'],
    1121: ['entry', 'Entry of the Theotokos into the Temple'],
    1225: ['nativity', 'Nativity of Christ'],
    101: ['circumcision', 'Circumcision of Christ; St. Basil the Great'],
    106: ['theophany', 'Holy Theophany'],
    202: ['presentation', 'Presentation of Christ in the Temple'],
    325: ['annunciation', 'Annunciation of the Theotokos'],
    629: ['apostles', 'Holy Apostles Peter and Paul'],
    806: ['transfiguration', 'Holy Transfiguration'],
    815: ['dormition', 'Dormition of the Theotokos'],
    829: ['beheading', 'Beheading of St. John the Baptist']
  };
  // Sundays named by a fixed window of dates.
  const FIXED_SUNDAYS = [
    [713, 719, 'Sunday of the Holy Fathers of the 4th Ecumenical Council'],
    [907, 913, 'Sunday before Holy Cross'],
    [915, 921, 'Sunday after Holy Cross'],
    [1011, 1017, 'Sunday of the 7th Ecumenical Council'],
    [1211, 1217, '11th Sunday of Luke'],
    [1218, 1224, 'Sunday before Nativity'],
    [1226, 1231, 'Sunday after Nativity'],
    [102, 105, 'Sunday before Epiphany'],
    [107, 113, 'Sunday after Epiphany']
  ];
  // Feasts whose readings replace the Sunday of Luke or Matthew that day.
  const TAKES_SUNDAY = new Set([130, 202, 806, 901, 815, 829, 914, 926, 1018, 1116, 1121, 1130]);
  // Wednesdays and Fridays outside the long fasts that GOARCH relaxes for a feast.
  const RELAX_FISH = new Set([202, 806, 908, 1121]);
  const RELAX_WINE = new Set([702, 901, 1001, 1006, 1112]);

  const TONE_NAMES = ['First Tone', 'Second Tone', 'Third Tone', 'Fourth Tone',
    'Plagal of the First Tone', 'Plagal of the Second Tone', 'Grave Tone', 'Plagal of the Fourth Tone'];
  // Bright Week: each day takes its own tone (Grave is skipped).
  const BRIGHT_TONES = [1, 2, 3, 4, 5, 6, 8];

  // Tone of the week: Sunday k weeks after Pascha has tone ((k-1) mod 8)+1,
  // counted from the latest Pascha; weekdays take the tone of the Sunday before.
  // No tone from Lazarus Saturday to Holy Saturday.
  function tone(d) {
    d = toDate(d);
    const y = d.getFullYear();
    let o = diff(d, pascha(y));
    if (o >= 0 && o <= 6) return BRIGHT_TONES[o];
    if (o >= -8 && o <= -1) return null;
    if (o < 0) o = diff(d, pascha(y - 1));
    const k = Math.floor(o / 7);
    return ((k - 1) % 8 + 8) % 8 + 1;
  }

  function season(d, o) {
    const m = md(d);
    if (o >= -70 && o <= -49) return 'Triodion';
    if (o >= -48 && o <= -9) return 'Great Lent';
    if (o >= -8 && o <= -1) return 'Holy Week';
    if (o >= 0 && o <= 6) return 'Bright Week';
    if (o >= 7 && o <= 56) return 'Pentecostarion';
    if (m >= 1115 && m <= 1224) return 'Nativity Fast';
    if (m >= 1225 || m <= 105) return 'Twelve Days of Christmas';
    if (o >= 57 && m <= 628) return 'Apostles’ Fast';
    if (m >= 801 && m <= 814) return 'Dormition Fast';
    return null;
  }

  // Fasting level: 'strict' | 'wine' (wine and oil) | 'fish' | 'dairy' | 'free'.
  function fast(d) {
    d = toDate(d);
    const m = md(d), dow = d.getDay(), wf = dow === 3 || dow === 5, wkend = dow === 0 || dow === 6;
    const o = diff(d, pascha(d.getFullYear()));
    // Nativity fast and the Twelve Days
    if (m >= 1115 && m <= 1211) return m === 1121 ? 'fish' : (wf ? 'strict' : 'fish');
    if (m >= 1212 && m <= 1220) return wkend || m === 1215 || m === 1217 || m === 1220 ? 'wine' : 'strict';
    if (m >= 1221 && m <= 1224 || m === 105) return wkend ? 'wine' : 'strict';
    if (m >= 1225 || m <= 104 || m === 106) return 'free';
    // movable cycle
    if ((o >= -69 && o <= -64) || (o >= 0 && o <= 6) || (o >= 50 && o <= 55)) return 'free';
    if (o >= -55 && o <= -49) return 'dairy';
    if (o >= -48 && o <= -1) {
      if (m === 325 || o === -7) return 'fish';
      if (o === -8 || o === -3) return 'wine';
      return wkend && o < -6 ? 'wine' : 'strict';
    }
    if (o >= 7 && o <= 49) return wf ? 'wine' : 'free';
    // Apostles' fast: Monday after All Saints to June 28
    if (o >= 57 && m <= 628) return wf ? 'wine' : 'fish';
    // Dormition fast
    if (m >= 801 && m <= 814) return m === 806 ? 'fish' : (wkend ? 'wine' : 'strict');
    if (m === 829 || m === 914) return wkend ? 'wine' : 'strict';
    if (wf && RELAX_FISH.has(m)) return 'fish';
    if (wf && (RELAX_WINE.has(m) || m === 224)) return 'wine';
    return wf ? 'strict' : 'free';
  }

  function sundayName(d, o) {
    if (d.getDay() !== 0) return null;
    if (MOVABLE[o] !== undefined) return MOVABLE[o];
    const m = md(d);
    for (const [a, b, name] of FIXED_SUNDAYS) if (m >= a && m <= b) return name;
    if (TAKES_SUNDAY.has(m)) return null;
    return lectionary(d, o);
  }

  function ordinal(n) {
    const s = (n % 100 >= 11 && n % 100 <= 13) ? 'th' : ({ 1: 'st', 2: 'nd', 3: 'rd' }[n % 10] || 'th');
    return n + s;
  }
  function sundaysBetween(a, b) {          // Sundays strictly after a and strictly before b
    const out = [];
    for (let s = addDays(a, 7 - a.getDay()); diff(b, s) > 0; s = addDays(s, 7)) out.push(s);
    return out;
  }
  function sundayAfter(y, m, dd) { const x = mk(y, m, dd); return addDays(x, 7 - x.getDay()); }

  // Autumn Sundays of Luke (Greek order). The count starts the Monday after the
  // Sunday after the Holy Cross. Fixed points: the 7th Council Sunday (Oct 11-17)
  // takes the 4th reading, the Sunday Oct 30-Nov 5 the 5th, the Sunday before
  // Dec 11-17 the 10th; the rest go in order 1,2,3,6,7,8,9, then 13,14.
  function lukeAutumn(y) {
    const start = sundayAfter(y, 9, 14), ff = sundayAfter(y, 12, 10);
    const slots = sundaysBetween(start, ff), out = {}, seq = [1, 2, 3, 6, 7, 8, 9, 13, 14];
    slots.forEach((s, i) => {
      const m = md(s);
      if (m >= 1011 && m <= 1017) return;
      const n = i === slots.length - 1 ? 10 : m >= 1030 && m <= 1105 ? 5 : seq.shift();
      out[iso(s)] = n;
    });
    return { names: out, left: seq.filter(n => n >= 13) };
  }
  // Winter Sundays after Epiphany to the Triodion: 12th first, 15th (Zacchaeus)
  // last, autumn leftovers between; extra Sundays take the 16th of Matthew and
  // the Canaanite before the Triodion. Feast Sundays (Jan 30, Feb 2) are skipped.
  function lukeWinter(y) {
    const after = sundayAfter(y, 1, 6), P70 = addDays(pascha(y), -70);
    const slots = sundaysBetween(after, P70).filter(s => !TAKES_SUNDAY.has(md(s)));
    let core = [12].concat(lukeAutumn(y - 1).left).concat([15]);
    while (core.length > slots.length && core.length > 2) core.splice(1, 1);
    if (core.length > slots.length) core = core.slice(core.length - slots.length);
    const extra = slots.length - core.length;
    const tail = extra >= 2 ? ['M16', 'M17'] : extra === 1 ? ['M17'] : [];
    const names = core.concat(Array(Math.max(0, extra - 2)).fill(null)).concat(tail);
    const out = {};
    slots.forEach((s, i) => { out[iso(s)] = names[i]; });
    return out;
  }
  function lectionary(d, o) {
    const y = d.getFullYear(), m = md(d);
    const afterCross = sundayAfter(y, 9, 14);
    if (o > 56 && diff(d, afterCross) < 0) return ordinal(Math.floor((o - 56) / 7) + 1) + ' Sunday of Matthew';
    if (diff(d, afterCross) > 0 && m < 1211) {
      const n = lukeAutumn(y).names[iso(d)];
      return n ? ordinal(n) + ' Sunday of Luke' : null;
    }
    if (o < -70 && m >= 114) {
      const n = lukeWinter(y)[iso(d)];
      return n === 'M16' ? '16th Sunday of Matthew' : n === 'M17' ? 'Sunday of the Canaanite' : n ? ordinal(n) + ' Sunday of Luke' : null;
    }
    return null;
  }

  function day(x) {
    const d = toDate(x), y = d.getFullYear(), P = pascha(y);
    const o = diff(d, P);
    const fx = FIXED[md(d)];
    const t = tone(d);
    return {
      iso: iso(d),
      pascha: iso(P),
      paschaOffset: o,
      season: season(d, o),
      sunday: sundayName(d, o),
      movable: MOVABLE[o] !== undefined ? MOVABLE[o] : null,
      feast: fx ? fx[1] : null,
      feastKey: fx ? fx[0] : (MOVABLE_KEYS[o] || null),
      tone: t,
      toneName: t ? TONE_NAMES[t - 1] : null,
      fast: fast(d)
    };
  }

  // Next n great feasts (fixed and movable) on or after `from`.
  function nextFeasts(from, n) {
    const d0 = toDate(from || new Date());
    const out = [];
    for (let y = d0.getFullYear(); y <= d0.getFullYear() + 1; y++) {
      for (const k in FIXED) {
        const m = +k, d = mk(y, Math.floor(m / 100), m % 100);
        out.push({ date: iso(d), key: FIXED[k][0], name: FIXED[k][1] });
      }
      const P = pascha(y);
      for (const o in MOVABLE_KEYS) {
        const name = o === '-48' ? 'Great Lent begins' : MOVABLE[o];
        out.push({ date: iso(addDays(P, +o)), key: MOVABLE_KEYS[o], name: name });
      }
    }
    const s = iso(d0);
    return out.filter(f => f.date >= s).sort((a, b) => a.date < b.date ? -1 : a.date > b.date ? 1 : 0).slice(0, n || 5);
  }

  const api = { pascha, tone, fast, day, nextFeasts, iso, toDate, TONE_NAMES };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.ChurchCal = api;
})(typeof window !== 'undefined' ? window : this);
