/* The custody calendar maker on /custody-calendar-maker/ (founder, 22 Dec 2026).
   It works inside the visitor's browser: no requests, no cookies, nothing stored, nothing sent to us.
   The choices are kept after the "#" in the page's address, a part browsers never send to a website,
   so a copied link opens the same calendar. Everything read from there is checked and shown as text. */
(function () {
  'use strict';

  // ---------- days and dates (whole days since 1 Jan 1970, so no clock change can move one) ----------
  var DAY = 864e5;
  function dayFrom(year, month, date) { return Math.round(Date.UTC(year, month - 1, date) / DAY); }
  function isoOf(day) { return new Date(day * DAY).toISOString().slice(0, 10); }
  function dayOf(iso) {
    var m = /^(20\d\d)-(\d\d)-(\d\d)$/.exec(iso || '');
    if (!m) return null;
    var day = dayFrom(+m[1], +m[2], +m[3]);
    return isoOf(day) === iso ? day : null;
  }
  /** 0 is Sunday, 6 is Saturday. */
  function weekday(day) { return (((day + 4) % 7) + 7) % 7; }
  /** The nth (1 to 4) of a weekday in a month; n = -1 is the last one. */
  function nth(year, month, wd, n) {
    if (n > 0) { var first = dayFrom(year, month, 1); return first + ((wd - weekday(first) + 7) % 7) + 7 * (n - 1); }
    var last = dayFrom(year, month + 1, 1) - 1;
    return last - ((weekday(last) - wd + 7) % 7);
  }
  /** Easter Sunday (Western), by the Meeus/Jones/Butcher method: the same sum as guides.py. */
  function easter(y) {
    var a = y % 19, b = Math.floor(y / 100), c = y % 100, d = Math.floor(b / 4), e = b % 4;
    var g = Math.floor((8 * b + 13) / 25), h = (19 * a + b - d - g + 15) % 30, i = Math.floor(c / 4), k = c % 4;
    var l = (32 + 2 * e + 2 * i - h - k) % 7, m = Math.floor((a + 11 * h + 22 * l) / 451), n = h + l - 7 * m + 114;
    return dayFrom(y, Math.floor(n / 31), (n % 31) + 1);
  }

  // ---------- who has which night ----------
  function parentOn(day, start, shape) { var n = shape.length; return shape.charAt((((day - start) % n) + n) % n); }
  function other(who) { return who === 'A' ? 'B' : 'A'; }
  /** The pattern's first night, from the date asked for: that night itself, or, where A is the main home, B's first Friday (night 12 of 14). */
  function startFrom(day, shape, weekend) { return weekend ? day - 11 : day; }
  /** Every other weekend, with the children back on Sunday evening: B has Friday and Saturday night only. */
  function weekendShape(shape, sunday) { return sunday ? shape.slice(0, 13) + 'A' : shape; }
  /** The first day from `from` on that is whole pattern lengths away from `base`, so other months never flip a pattern. */
  function firstFrom(base, length, from) { return base + length * Math.ceil((from - base) / length); }
  /** The pattern's first turns (three, or both when there are only two): "2 nights with A, 2 with B, then 3 with A". */
  function opening(shape) {
    return (shape.match(/A+|B+/g) || []).slice(0, 3).map(function (run) { return { who: run.charAt(0), nights: run.length }; });
  }
  function whoOn(day, start, shape, moved) { return moved[day] || parentOn(day, start, shape); }
  /** Twelve months from "2027-01". */
  function months(from) {
    var y = +from.slice(0, 4), m = +from.slice(5, 7), out = [];
    for (var i = 0; i < 12; i++) out.push({ year: y + Math.floor((m - 1 + i) / 12), month: ((m - 1 + i) % 12) + 1 });
    return out;
  }
  function firstDay(range) { return dayFrom(range[0].year, range[0].month, 1); }
  function lastDay(range) { var z = range[range.length - 1]; return dayFrom(z.year, z.month + 1, 1) - 1; }
  function count(range, start, shape, moved) {
    var n = { A: 0, B: 0 };
    for (var d = firstDay(range), z = lastDay(range); d <= z; d++) n[whoOn(d, start, shape, moved)]++;
    return n;
  }
  /** The nights from a day, as stretches with one parent. */
  function stretches(from, nights, start, shape, moved) {
    var out = [];
    for (var d = from; d < from + nights; d++) {
      var who = whoOn(d, start, shape, moved), last = out[out.length - 1];
      if (last && last.who === who) last.to = d;
      else out.push({ who: who, from: d, to: d });
    }
    return out;
  }

  // ---------- holidays families plan around ----------
  // Matariki is set by law, year by year (Te Kāhui o Matariki Public Holiday Act 2022).
  var MATARIKI = { 2026: [7, 10], 2027: [6, 25], 2028: [7, 14], 2029: [7, 6], 2030: [6, 21] };
  var H = {
    newyear: ['new-years-day', "New Year's Day", function (y) { return dayFrom(y, 1, 1); }],
    mlk: ['martin-luther-king-day', 'MLK Day', function (y) { return nth(y, 1, 1, 3); }],
    presidents: ['presidents-day', "Presidents' Day", function (y) { return nth(y, 2, 1, 3); }],
    familyca: ['family-day', 'Family Day (most provinces)', function (y) { return nth(y, 2, 1, 3); }],
    australia: ['australia-day', 'Australia Day', function (y) { return dayFrom(y, 1, 26); }],
    waitangi: ['waitangi-day', 'Waitangi Day', function (y) { return dayFrom(y, 2, 6); }],
    rights: ['human-rights-day', 'Human Rights Day', function (y) { return dayFrom(y, 3, 21); }],
    goodfriday: ['good-friday', 'Good Friday', function (y) { return easter(y) - 2; }],
    easter: ['easter-sunday', 'Easter Sunday', easter],
    familyza: ['family-day-za', 'Family Day', function (y) { return easter(y) + 1; }],
    anzac: ['anzac-day', 'Anzac Day', function (y) { return dayFrom(y, 4, 25); }],
    freedom: ['freedom-day', 'Freedom Day', function (y) { return dayFrom(y, 4, 27); }],
    mothers: ['mothers-day', "Mother's Day", function (y) { return nth(y, 5, 0, 2); }],
    victoria: ['victoria-day', 'Victoria Day', function (y) { var d = dayFrom(y, 5, 24); return d - ((weekday(d) + 6) % 7); }],
    memorial: ['memorial-day', 'Memorial Day', function (y) { return nth(y, 5, 1, -1); }],
    kingnz: ['kings-birthday', "King's Birthday", function (y) { return nth(y, 6, 1, 1); }],
    youth: ['youth-day', 'Youth Day', function (y) { return dayFrom(y, 6, 16); }],
    fathers: ['fathers-day', "Father's Day", function (y) { return nth(y, 6, 0, 3); }],
    matariki: ['matariki', 'Matariki', function (y) { return MATARIKI[y] ? dayFrom(y, MATARIKI[y][0], MATARIKI[y][1]) : null; }],
    canada: ['canada-day', 'Canada Day', function (y) { return dayFrom(y, 7, 1); }],
    july4: ['independence-day', 'Independence Day', function (y) { return dayFrom(y, 7, 4); }],
    womens: ['national-womens-day', "National Women's Day", function (y) { return dayFrom(y, 8, 9); }],
    fathersdown: ['fathers-day-september', "Father's Day", function (y) { return nth(y, 9, 0, 1); }],
    laborus: ['labor-day', 'Labor Day', function (y) { return nth(y, 9, 1, 1); }],
    truth: ['truth-and-reconciliation-day', 'Truth and Reconciliation Day', function (y) { return dayFrom(y, 9, 30); }],
    labourca: ['labour-day', 'Labour Day', function (y) { return nth(y, 9, 1, 1); }],
    heritage: ['heritage-day', 'Heritage Day', function (y) { return dayFrom(y, 9, 24); }],
    thanksca: ['thanksgiving-canada', 'Thanksgiving', function (y) { return nth(y, 10, 1, 2); }],
    labournz: ['labour-day-nz', 'Labour Day', function (y) { return nth(y, 10, 1, 4); }],
    halloween: ['halloween', 'Halloween', function (y) { return dayFrom(y, 10, 31); }],
    thanksus: ['thanksgiving', 'Thanksgiving', function (y) { return nth(y, 11, 4, 4); }],
    reconciliation: ['day-of-reconciliation', 'Day of Reconciliation', function (y) { return dayFrom(y, 12, 16); }],
    eve: ['christmas-eve', 'Christmas Eve', function (y) { return dayFrom(y, 12, 24); }],
    christmas: ['christmas-day', 'Christmas Day', function (y) { return dayFrom(y, 12, 25); }],
    boxing: ['boxing-day', 'Boxing Day', function (y) { return dayFrom(y, 12, 26); }],
    goodwill: ['day-of-goodwill', 'Day of Goodwill', function (y) { return dayFrom(y, 12, 26); }],
    nye: ['new-years-eve', "New Year's Eve", function (y) { return dayFrom(y, 12, 31); }]
  };
  var SETS = {
    US: 'newyear mlk presidents easter mothers memorial fathers july4 laborus halloween thanksus eve christmas nye',
    CA: 'newyear familyca easter mothers victoria fathers canada labourca truth thanksca halloween eve christmas boxing nye',
    AU: 'newyear australia goodfriday easter anzac mothers fathersdown eve christmas boxing nye',
    NZ: 'newyear waitangi goodfriday easter anzac mothers kingnz matariki fathersdown labournz eve christmas boxing nye',
    ZA: 'newyear rights goodfriday easter familyza freedom mothers youth fathers womens heritage reconciliation eve christmas goodwill nye'
  };
  var IDS = Object.keys(H).map(function (k) { return H[k][0]; });
  /** One country's days in a year, in date order: { id: "thanksgiving-2027", name, day }. */
  function holidays(country, year) {
    if (!Object.prototype.hasOwnProperty.call(SETS, country)) return [];
    return SETS[country].split(' ').map(function (k) { return { id: H[k][0] + '-' + year, name: H[k][1], day: H[k][2](year) }; })
      .filter(function (h) { return h.day != null; })
      .sort(function (a, b) { return a.day - b.day; });
  }
  function holidaysIn(country, range) {
    var from = firstDay(range), to = lastDay(range), out = [];
    for (var y = range[0].year; y <= range[range.length - 1].year; y++) out = out.concat(holidays(country, y));
    return out.filter(function (h) { return h.day >= from && h.day <= to; });
  }

  // ---------- names ----------
  function cleanName(text) {
    // eslint-disable-next-line no-control-regex
    var t = String(text || '').replace(/[\u0000-\u001f\u007f-\u009f\u200b-\u200f\u2028-\u202e\u2066-\u2069]/g, '').replace(/\s+/g, ' ').trim();
    return Array.from(t).slice(0, 24).join('').trim();
  }
  /** Two letters for the squares, always different: the names' first letters, or two of each, or A and B.
      "B" never stands for Parent A, nor "A" for Parent B (Becky and Adam would read back to front). */
  function letters(a, b) {
    var one = function (name, blank) { return name ? Array.from(name)[0].toUpperCase() : blank; };
    var two = function (name) { var c = Array.from(name); return c.length > 1 ? c[0].toUpperCase() + c[1].toLowerCase() : c[0].toUpperCase(); };
    var x = one(a, 'A'), y = one(b, 'B');
    var clear = function () { return x !== y && x !== 'B' && y !== 'A'; };
    if (clear()) return [x, y];
    if (a && b) { x = two(a); y = two(b); if (clear()) return [x, y]; }
    return ['A', 'B'];
  }

  // ---------- the link ----------
  function goodShape(q) { return /^[AB]+$/.test(q || '') && q.length % 7 === 0 && q.length <= 28; }
  function writeLink(state) {
    var out = [], put = function (k, v) { if (v) out.push(k + '=' + encodeURIComponent(v)); };
    ['s', 'd', 'a', 'b', 'm', 'w', 'c', 'v', 'e'].forEach(function (k) { put(k, state[k]); });
    if (state.s === 'own') put('q', state.q);
    put('x', Object.keys(state.x || {}).map(function (id) { return id + ':' + state.x[id]; }).join('.'));
    return '#' + out.join('&');
  }
  /** Only what is there and makes sense; anything else is left out. */
  function readLink(text, schedules) {
    var raw = {}, out = {};
    String(text || '').replace(/^#/, '').split('&').forEach(function (part) {
      var at = part.indexOf('=');
      if (at !== 1) return;
      try { raw[part.charAt(0)] = decodeURIComponent(part.slice(2)); } catch (e) { /* not a real link: left out */ }
    });
    if (schedules.indexOf(raw.s) >= 0) out.s = raw.s;
    if (dayOf(raw.d) != null) out.d = raw.d;
    if (cleanName(raw.a)) out.a = cleanName(raw.a);
    if (cleanName(raw.b)) out.b = cleanName(raw.b);
    if (/^20\d\d-\d\d$/.test(raw.m || '') && dayOf(raw.m + '-01') != null) out.m = raw.m;
    if (raw.w === 'sun' || raw.w === 'mon') out.w = raw.w;
    if (raw.c === 'none' || Object.prototype.hasOwnProperty.call(SETS, raw.c || '')) out.c = raw.c;
    if (raw.v === 'year' || raw.v === 'months') out.v = raw.v;
    if (raw.e === 'sun') out.e = raw.e;
    if (goodShape(raw.q)) out.q = raw.q;
    var x = {}, any = false;
    (raw.x || '').split('.').forEach(function (one) {
      var m = /^([a-z-]+)-(20\d\d):([AB])$/.exec(one);
      if (m && IDS.indexOf(m[1]) >= 0) { x[m[1] + '-' + m[2]] = m[3]; any = true; }
    });
    if (any) out.x = x;
    return out;
  }

  var api = { dayOf: dayOf, isoOf: isoOf, weekday: weekday, parentOn: parentOn, startFrom: startFrom, weekendShape: weekendShape, firstFrom: firstFrom, opening: opening, months: months, count: count, stretches: stretches,
    holidays: holidays, holidaysIn: holidaysIn, letters: letters, writeLink: writeLink, readLink: readLink };
  if (typeof module !== 'undefined' && module.exports) { module.exports = api; return; }

  // ---------- the page ----------
  var form = document.getElementById('maker');
  if (!form) return;
  var $ = function (id) { return document.getElementById(id); };
  var lang = /^en\b/i.test(navigator.language || '') ? navigator.language : 'en-US';
  var said = function (day, how) { return new Date(day * DAY).toLocaleDateString(lang, Object.assign({ timeZone: 'UTC' }, how)); };
  /** "Mon Jan 4" or "Mon 4 Jan", as the visitor's country writes it. */
  var short = function (day) { return said(day, { weekday: 'short' }) + ' ' + said(day, { month: 'short', day: 'numeric' }); };
  var LONG = { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' };
  /** An element with a class, text and children; text is always text, never HTML. */
  function el(tag, cls, kids) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    [].concat(kids == null ? [] : kids).forEach(function (kid) { node.appendChild(typeof kid === 'object' ? kid : document.createTextNode(String(kid))); });
    return node;
  }
  function fill(node, kids) { while (node.firstChild) node.removeChild(node.firstChild); [].concat(kids).forEach(function (kid) { node.appendChild(typeof kid === 'object' ? kid : document.createTextNode(String(kid))); }); }

  var radios = Array.from(form.querySelectorAll('input[name=s]'));
  var schedules = radios.map(function (r) { return r.value; });
  var weekendKinds = radios.filter(function (r) { return r.hasAttribute('data-weekend'); }).map(function (r) { return r.value; });

  var region = (/-([A-Z]{2})\b/.exec(navigator.language || '') || [])[1] || 'US';
  function weekStart() {
    try {
      var l = new Intl.Locale(navigator.language), info = l.getWeekInfo ? l.getWeekInfo() : l.weekInfo;
      if (info) return info.firstDay === 7 ? 'sun' : 'mon';
    } catch (e) { /* an older browser: by country */ }
    return region === 'US' || region === 'CA' ? 'sun' : 'mon';
  }
  var now = new Date(), thisYear = now.getFullYear(), thisMonth = now.getMonth() + 1;
  var year = thisMonth >= 10 ? thisYear + 1 : thisYear;
  var two = function (n) { return (n < 10 ? '0' : '') + n; };

  /** The choices a link holds, on top of the usual ones: names, holidays and all, so nothing stays from the last calendar. */
  function opened() {
    return Object.assign({ s: '2-2-3', d: '', a: '', b: '', m: year + '-01', w: weekStart(), c: SETS[region] ? region : 'none', v: 'year', e: '', q: 'AABBAAABBAABBB', x: {} }, readLink(location.hash, schedules));
  }
  var state = opened();

  var radioOf = function (s) { return radios.filter(function (r) { return r.value === s; })[0]; };
  var isWeekend = function () { return weekendKinds.indexOf(state.s) >= 0; };
  /** The date first offered: the year's first usual weekday (a Monday, or B's Friday), then on by whole pattern
      lengths into the months shown, so choosing other months never swaps the parents. */
  function firstDate() {
    var jan = dayOf(year + '-01-01'), want = +radioOf(state.s).getAttribute('data-first');
    return isoOf(firstFrom(jan + ((want - weekday(jan) + 7) % 7), shapeNow().length, dayOf(state.m + '-01')));
  }
  var dateTouched = !!state.d;
  if (!state.d) state.d = firstDate();

  // The choices of months: this and next year, from this month, and school years.
  function offerMonths() {
    var select = form.elements.m, add = function (value, text) { select.appendChild(new Option(text, value)); };
    fill(select, []);
    add(year + '-01', 'January to December ' + year);
    add(thisYear + '-' + two(thisMonth), 'The 12 months from this one');
    var school = thisMonth >= 8 ? thisYear : thisYear - 1;
    [school, school + 1].forEach(function (y) { add(y + '-08', 'August ' + y + ' to July ' + (y + 1) + ' (school year)'); });
    add(year + 1 + '-01', 'January to December ' + (year + 1));
    if (!Array.from(select.options).some(function (o) { return o.value === state.m; })) {
      var r = months(state.m);
      add(state.m, said(firstDay(r), { month: 'long', year: 'numeric' }) + ' to ' + said(lastDay(r), { month: 'long', year: 'numeric' }));
    }
  }
  offerMonths();

  function shapeNow() {
    if (state.s === 'own') return state.q;
    return weekendShape(radioOf(state.s).getAttribute('data-shape'), isWeekend() && state.e === 'sun');
  }
  var nameOf = function (who) { return who === 'A' ? state.a || 'Parent A' : state.b || 'Parent B'; };
  /** "Start of 2 nights with Alex, 2 with Sam, then 3 with Alex": A has more than one turn, so the question says which. */
  function dateQuestion(shape) {
    if (isWeekend()) return 'First Friday with ' + nameOf('B');
    if (state.s === 'own') return 'The first square is the night of';
    var turns = opening(shape).map(function (t, i) { return t.nights + (i ? ' with ' : ' nights with ') + nameOf(t.who); });
    return 'Start of ' + (turns.length > 2 ? turns[0] + ', ' + turns[1] + ', then ' + turns[2] : turns.join(', then '));
  }

  function chip(who, letter) { var s = el('span', 'sw ' + who.toLowerCase(), letter); s.setAttribute('aria-hidden', 'true'); return s; }

  /** Weekday headings from the chosen first day. */
  function heads(style) {
    var out = [], first = state.w === 'sun' ? 3 : 4; // 4 Jan 1970 was a Sunday, 5 Jan a Monday
    for (var i = 0; i < 7; i++) {
      var th = el('th', '', el('abbr', '', said(first + i, { weekday: style })));
      th.scope = 'col';
      th.firstChild.title = said(first + i, { weekday: 'long' });
      out.push(th);
    }
    return out;
  }
  var column = function (day) { return state.w === 'sun' ? weekday(day) : (weekday(day) + 6) % 7; };

  function monthTable(m, calc, big) {
    var first = dayFrom(m.year, m.month, 1), days = dayFrom(m.year, m.month + 1, 1) - first;
    var table = el('table', 'month' + (big ? ' big' : '')), body = el('tbody'), row = el('tr');
    table.appendChild(el('caption', '', said(first, { month: 'long', year: 'numeric' })));
    table.appendChild(el('thead', '', el('tr', '', heads(big ? 'long' : 'narrow'))));
    for (var i = 0; i < column(first); i++) row.appendChild(el('td', 'e'));
    for (var n = 0; n < days; n++) {
      var day = first + n, who = whoOn(day, calc.start, calc.shape, calc.moved), feast = calc.named[day];
      var cell = el('td', who.toLowerCase() + (feast ? ' h' : ''), [el('span', 'd', n + 1), big ? el('span', 'w', nameOf(who)) : calc.letter[who]]);
      if (feast && big) cell.appendChild(el('span', 'f', feast));
      row.appendChild(cell);
      if (row.childNodes.length === 7) { body.appendChild(row); row = el('tr'); }
    }
    if (row.childNodes.length) { while (row.childNodes.length < 7) row.appendChild(el('td', 'e')); body.appendChild(row); }
    table.appendChild(body);
    return table;
  }

  /** The first four weeks, big enough to check on a phone. */
  function fourWeeks(calc) {
    var from = calc.asked - column(calc.asked), table = el('table', 'cal'), body = el('tbody');
    table.appendChild(el('thead', '', el('tr', '', [el('td')].concat(heads('short')))));
    for (var w = 0; w < 4; w++) {
      var th = el('th', '', said(from + w * 7, { month: 'short', day: 'numeric' })), row = el('tr', '', th);
      th.scope = 'row';
      for (var i = 0; i < 7; i++) {
        var who = whoOn(from + w * 7 + i, calc.start, calc.shape, calc.moved);
        row.appendChild(el('td', who.toLowerCase(), calc.letter[who]));
      }
      body.appendChild(row);
    }
    table.appendChild(body);
    return table;
  }

  function days(run) { return run.from === run.to ? short(run.from) : short(run.from) + (run.to - run.from === 1 ? ' and ' : ' to ') + short(run.to); }

  function ownGrid() {
    var box = $('own-grid'), start = dayOf(state.d), keep = document.activeElement && box.contains(document.activeElement) ? document.activeElement.getAttribute('data-n') : null;
    var letter = letters(state.a, state.b);
    fill(box, Array.from(state.q).map(function (who, i) {
      var b = el('button', who.toLowerCase(), [el('span', 'd', said(start + i, { weekday: 'short' })), who === 'A' ? letter[0] : letter[1]]);
      b.type = 'button';
      b.setAttribute('data-n', i);
      b.setAttribute('aria-label', 'Night ' + (i + 1) + ', ' + said(start + i, { weekday: 'long' }) + ': ' + nameOf(who) + '. Tap to change.');
      return b;
    }));
    if (keep != null && box.children[keep]) box.children[keep].focus();
    form.elements.k.value = String(state.q.length / 7);
  }

  var linkTimer = null;
  function render() {
    var shape = shapeNow(), asked = dayOf(state.d), range = months(state.m), letter = letters(state.a, state.b);
    var feasts = holidaysIn(state.c, range), moved = {}, named = {};
    var start = startFrom(asked, shape, isWeekend());
    feasts.forEach(function (h) {
      named[h.day] = named[h.day] ? named[h.day] + ', ' + h.name : h.name;
      if (state.x[h.id]) moved[h.day] = state.x[h.id];
    });
    var calc = { shape: shape, asked: asked, start: start, moved: moved, named: named, letter: { A: letter[0], B: letter[1] } };

    radios.forEach(function (r) { r.checked = r.value === state.s; r.parentNode.classList.toggle('on', r.checked); });
    $('own').hidden = state.s !== 'own';
    if (state.s === 'own') ownGrid();
    $('la').textContent = isWeekend() ? 'Parent A (main home)' : 'Parent A';
    $('ld').textContent = dateQuestion(shape);
    $('ends').hidden = !isWeekend();
    var tips = [];
    if (!isWeekend() && state.s !== 'own') tips.push("If these aren't your weeks, move the date by a week.");
    if (asked - firstDay(range) > shape.length) tips.push('Nights before this date follow the same pattern.');
    $('tip').textContent = tips.join(' ');
    // An old link or message must not outlive a change.
    $('sent').textContent = '';
    $('link').hidden = true;
    ['a', 'b', 'd', 'm', 'w', 'c', 'v', 'e'].forEach(function (k) { if (form.elements[k] !== document.activeElement || k !== 'a' && k !== 'b') form.elements[k].value = state[k]; });

    // The first three stretches, in words, so a wrong date shows at once. Two whole cycles, so none is cut short.
    var runs = stretches(asked, shape.length * 2, start, shape, moved);
    var said3 = runs.slice(0, 3).map(function (r) { return nameOf(r.who) + ' has ' + days(r); });
    $('check').textContent = (said3.length > 1 ? said3.slice(0, -1).join(', ') + ', then ' + said3[said3.length - 1] : said3[0]) + '.';

    var n = count(range, start, shape, moved), all = n.A + n.B, pct = function (x) { return (Math.round((x * 1000) / all) / 10) + '%'; };
    fill($('nights'), [el('strong', '', nameOf('A')), ' ' + n.A + ' nights (' + pct(n.A) + ') and ', el('strong', '', nameOf('B')), ' ' + n.B + ' nights (' + pct(n.B) + ') in these 12 months.']);
    fill($('four'), fourWeeks(calc));

    var title = 'Custody calendar, ' + (range[0].month === 1 ? range[0].year : said(firstDay(range), { month: 'long', year: 'numeric' }) + ' to ' + said(lastDay(range), { month: 'long', year: 'numeric' }));
    $('ptitle').textContent = title;
    ['pk1', 'pk2'].forEach(function (id) {
      if (!$(id)) return;
      fill($(id), ['A', 'B'].map(function (who) { return el('p', '', [chip(who, calc.letter[who]), nameOf(who)]); }).concat(feasts.length ? [el('p', '', [el('span', 'sw o', ''), 'Holiday'])] : [], [el('p', 'pkey-n', 'Each square is a night.')]));
    });
    fill($('year'), range.map(function (m) { return monthTable(m, calc, false); }));
    fill($('pages'), state.v === 'months' ? range.map(function (m) { return el('div', 'page', [monthTable(m, calc, true), el('p', 'printurl', $('madeat').textContent)]); }) : []);
    document.documentElement.classList.toggle('by-month', state.v === 'months');
    $('paper').textContent = state.v === 'months' ? 'Prints as 12 pages, a month on each, with room to write.' : 'Prints on one page.';

    $('feast-tip').hidden = !feasts.length;
    fill($('feasts'), feasts.map(function (h) {
      var who = whoOn(h.day, start, shape, moved);
      var pair = el('span', 'mk-pair', ['A', 'B'].map(function (p) {
        var b = el('button', (p === who ? 'on ' : '') + p.toLowerCase(), nameOf(p));
        b.type = 'button';
        b.setAttribute('data-id', h.id);
        b.setAttribute('data-who', p);
        b.setAttribute('aria-pressed', String(p === who));
        return b;
      }));
      pair.setAttribute('role', 'group');
      pair.setAttribute('aria-label', h.name + ', ' + said(h.day, LONG));
      return el('div', 'mk-feast', [el('span', 'mk-h', [el('strong', '', h.name), ' ', el('span', '', short(h.day))]), pair]);
    }));
    // On paper: the parent's letter, then the day, so a long name can't push the page to two.
    fill($('feast-print'), feasts.map(function (h) { var who = whoOn(h.day, start, shape, moved); return el('li', '', [el('span', 'sw ' + who.toLowerCase(), calc.letter[who]), ' ' + h.name + ', ' + short(h.day)]); }));

    // Kept in the address, a moment after the last change (some browsers limit how often).
    clearTimeout(linkTimer);
    linkTimer = setTimeout(function () { try { history.replaceState(null, '', writeLink(state)); } catch (e) { /* the calendar still works */ } }, 300);
  }

  form.addEventListener('submit', function (e) { e.preventDefault(); });
  form.addEventListener('input', function (e) {
    var t = e.target, k = t.name;
    if (k === 'a' || k === 'b') state[k] = cleanName(t.value);
    else if (k === 'd') { if (dayOf(t.value) == null) return; state.d = t.value; dateTouched = true; }
    else if (k === 'k') { var len = 7 * +t.value; var q = state.q; while (q.length < len) q += q.slice(0, 14); state.q = q.slice(0, len); }
    else if (k === 's') { var was = isWeekend(); state.s = t.value; if (!dateTouched || was !== isWeekend()) { state.d = firstDate(); dateTouched = false; } }
    else if (k === 'm') { state.m = t.value; if (!dateTouched) state.d = firstDate(); }
    else if (k === 'w' || k === 'c' || k === 'v' || k === 'e') state[k] = t.value;
    else return;
    render();
  });
  $('own-grid').addEventListener('click', function (e) {
    var b = e.target.closest('button');
    if (!b) return;
    var i = +b.getAttribute('data-n');
    state.q = state.q.slice(0, i) + other(state.q.charAt(i)) + state.q.slice(i + 1);
    render();
  });
  $('feasts').addEventListener('click', function (e) {
    var b = e.target.closest('button');
    if (!b) return;
    var id = b.getAttribute('data-id'), who = b.getAttribute('data-who');
    // Back to how the pattern has it: nothing to keep, so a later date change moves it like any other day.
    var shape = shapeNow(), day = holidaysIn(state.c, months(state.m)).filter(function (h) { return h.id === id; })[0].day;
    if (parentOn(day, startFrom(dayOf(state.d), shape, isWeekend()), shape) === who) delete state.x[id];
    else state.x[id] = who;
    render();
    var again = $('feasts').querySelector('button[data-id="' + id + '"][data-who="' + who + '"]');
    if (again) again.focus({ preventScroll: true });
  });

  $('dates').addEventListener('click', function () {
    var on = $('sheet').classList.toggle('dates');
    $('dates').setAttribute('aria-pressed', String(on));
    $('dates').textContent = on ? 'Show the whole year' : 'Show it with dates';
  });

  var status = $('sent');
  $('print').addEventListener('click', function () {
    status.textContent = 'Nothing happened? Pinterest and Instagram open pages in their own small browser, which can’t print. Tap its menu, choose “Open in browser”, and press Print there. Your choices should come with you.';
    try { window.print(); } catch (e) { /* the line above says what to do */ }
  });
  $('send').addEventListener('click', function () {
    var url = location.href.split('#')[0] + writeLink(state);
    var show = function () { var box = $('link'); box.hidden = false; box.value = url; box.focus(); box.select(); status.textContent = 'Copy this link and send it to your co-parent. It opens this same calendar.'; };
    var copy = function () {
      if (!navigator.clipboard || !navigator.clipboard.writeText) return show();
      navigator.clipboard.writeText(url).then(function () { status.textContent = 'Link copied. It opens this same calendar, names included, for anyone you send it to.'; }, show);
    };
    if (navigator.share) navigator.share({ title: 'Our custody calendar', url: url }).catch(function (e) { if (!e || e.name !== 'AbortError') copy(); });
    else copy();
  });
  window.addEventListener('hashchange', function () {
    if (!Object.keys(readLink(location.hash, schedules)).length) return;
    state = opened();
    dateTouched = !!state.d;
    if (!state.d) state.d = firstDate();
    offerMonths();
    document.activeElement.blur();
    render();
  });
  render();
})();
