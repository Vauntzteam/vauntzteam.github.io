// Tests for the custody calendar maker's sums (src/assets/js/calendar-maker.js).
// Run: node --test src/tools/maker.test.cjs   (needs python3, to compare with guides.py)
const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const maker = require('../assets/js/calendar-maker.js');

const python = (code) => JSON.parse(execFileSync('python3', ['-c', `import sys, json\nsys.path.insert(0, ${JSON.stringify(__dirname)})\nimport guides, calendar\nimport datetime as dt\n${code}`], { encoding: 'utf8' }));
const iso = (day) => maker.isoOf(day);

test('a day is a whole number, the same in every time zone, and turns back into its date', () => {
  for (const date of ['1970-01-01', '2026-12-31', '2027-01-01', '2028-02-29', '2027-03-28', '2027-10-31']) assert.equal(iso(maker.dayOf(date)), date);
  assert.equal(maker.dayOf('2027-01-05') - maker.dayOf('2027-01-04'), 1);
  assert.equal(maker.weekday(maker.dayOf('2027-01-04')), 1); // Monday
  assert.equal(maker.weekday(maker.dayOf('2027-01-10')), 0); // Sunday
  for (const bad of ['', 'x', '2027-02-30', '2027-13-01', '0027-01-04', '2027-1-4', '9999-12-31', null, undefined]) assert.equal(maker.dayOf(bad), null, String(bad));
});

test('every ready-made calendar is the same as the site’s printable one, night by night', () => {
  const printed = python(`
out = {}
for key, p in guides.PATTERNS.items():
    s = p["shape"]
    out[key] = dict(guides.MAKER[key], year="".join(s[((dt.date(2027,1,1)+dt.timedelta(n)) - guides.CAL_START).days % 14] for n in range(365)))
print(json.dumps(out))`);
  const first = maker.dayOf('2027-01-01');
  assert.equal(Object.keys(printed).length, 5);
  for (const [key, { shape, first: weekday, weekend, year }] of Object.entries(printed)) {
    // The date the page offers first: the first of that weekday in the year.
    const asked = first + ((weekday - maker.weekday(first) + 7) % 7);
    const start = maker.startFrom(asked, shape, weekend);
    const mine = Array.from({ length: 365 }, (_, n) => maker.parentOn(first + n, start, shape)).join('');
    assert.equal(mine, year, key);
  }
});

test('days before the first night follow the same pattern backwards', () => {
  const start = maker.dayOf('2027-01-04');
  const shape = 'AABBAAABBAABBB';
  assert.equal([-3, -2, -1, 0, 1, 2].map((n) => maker.parentOn(start + n, start, shape)).join(''), 'BBBAAB');
});

test('“first Friday with B” puts B’s weekend on that Friday, Saturday and Sunday', () => {
  for (const shape of ['AAAAAAAAAAABBB', 'AABAAAAAABABBB']) {
    const friday = maker.dayOf('2027-01-15');
    const start = maker.startFrom(friday, shape, true);
    assert.equal([-1, 0, 1, 2, 3].map((n) => maker.parentOn(friday + n, start, shape)).join(''), 'ABBBA', shape);
    assert.equal(maker.parentOn(friday + 7, start, shape), 'A');
    assert.equal(maker.parentOn(friday + 14, start, shape), 'B');
  }
  assert.equal(maker.startFrom(100, 'AABBAAABBAABBB', false), 100);
});

test('the holidays are on their real dates', () => {
  const on = (country, year) => Object.fromEntries(maker.holidays(country, year).map((h) => [h.name, iso(h.day)]));
  const us = on('US', 2027);
  assert.deepEqual(us, {
    "New Year's Day": '2027-01-01', 'MLK Day': '2027-01-18', "Presidents' Day": '2027-02-15', 'Easter Sunday': '2027-03-28', "Mother's Day": '2027-05-09',
    'Memorial Day': '2027-05-31', "Father's Day": '2027-06-20', 'Independence Day': '2027-07-04', 'Labor Day': '2027-09-06', Halloween: '2027-10-31', Thanksgiving: '2027-11-25',
    'Christmas Eve': '2027-12-24', 'Christmas Day': '2027-12-25', "New Year's Eve": '2027-12-31',
  });
  const ca = on('CA', 2027);
  assert.equal(ca.Thanksgiving, '2027-10-11');
  assert.equal(ca['Victoria Day'], '2027-05-24');
  assert.equal(on('CA', 2026)['Victoria Day'], '2026-05-18');
  assert.equal(on('AU', 2027)["Father's Day"], '2027-09-05');
  assert.equal(on('NZ', 2027).Matariki, '2027-06-25');
  assert.equal(on('NZ', 2028).Matariki, '2028-07-14');
  assert.equal(on('ZA', 2027)['Family Day'], '2027-03-29');
  assert.deepEqual(maker.holidays('none', 2027), []);
  assert.deepEqual(maker.holidays('XX', 2027), []);
  for (const y of [2026, 2027, 2028, 2029, 2030]) assert.equal(on('US', y)['Easter Sunday'], python(`print(json.dumps(guides.easter(${y}).isoformat()))`), y);
  for (const c of ['US', 'CA', 'AU', 'NZ', 'ZA']) {
    const days = maker.holidays(c, 2027).map((h) => h.day);
    assert.deepEqual(days, [...days].sort((a, b) => a - b), `${c} in date order`);
    assert.equal(new Set(maker.holidays(c, 2027).map((h) => h.id)).size, days.length, `${c} ids are unique`);
  }
});

test('3-4-4-3 starts with A’s three nights, whichever day that is', () => {
  const { shape } = python('print(json.dumps(guides.MAKER["3-4-4-3"]))');
  assert.equal(shape, 'AAABBBBAAAABBB');
});

test('public holidays match the app’s own list, where the app’s repo is here to compare', { skip: !require('node:fs').existsSync('/home/claude/evenstep/src/features/calendar/publicHolidays.json') }, () => {
  const { countries } = require('/home/claude/evenstep/src/features/calendar/publicHolidays.json');
  const same = { AU: ['Australia Day', 'Good Friday', 'Anzac Day', 'Boxing Day'], NZ: ['Waitangi Day', 'Good Friday', 'Anzac Day', "King's Birthday", 'Matariki', 'Labour Day', 'Boxing Day'],
    ZA: ['Human Rights Day', 'Good Friday', 'Family Day', 'Freedom Day', 'Youth Day', "National Women's Day", 'Heritage Day', 'Day of Reconciliation', 'Day of Goodwill'],
    US: ['MLK Day', "Presidents' Day", 'Memorial Day', 'Independence Day', 'Labor Day', 'Thanksgiving'], CA: ['Labour Day', 'Christmas Day'] };
  for (const [country, names] of Object.entries(same)) {
    for (const year of [2026, 2027, 2028, 2029, 2030]) {
      const days = new Set(countries[country].days[year].split(' ').map((e) => e.split('=')[0]));
      const mine = Object.fromEntries(maker.holidays(country, year).map((h) => [h.name, iso(h.day).slice(5).replace('-', '')]));
      for (const name of names) {
        // On a weekend the app shows the day off work instead (Australia Day 2030 is a Saturday).
        const on = maker.weekday(maker.dayOf(`${year}-${mine[name].slice(0, 2)}-${mine[name].slice(2)}`));
        if (on !== 0 && on !== 6) assert.ok(days.has(mine[name]), `${country} ${year} ${name} ${mine[name]}`);
      }
    }
  }
});

test('the letters in the squares come from the names, and are always two different ones', () => {
  assert.deepEqual(maker.letters('', ''), ['A', 'B']);
  assert.deepEqual(maker.letters('Alex', 'sam'), ['A', 'S']);
  assert.deepEqual(maker.letters('Mom', 'Dad'), ['M', 'D']);
  assert.deepEqual(maker.letters('Mike', 'Mary'), ['Mi', 'Ma']);
  assert.deepEqual(maker.letters('Maria', 'Mary'), ['A', 'B']);
  assert.deepEqual(maker.letters('Sam', 'sam'), ['A', 'B']);
  assert.deepEqual(maker.letters('Ben', ''), ['A', 'B']); // one name only: the empty one is still Parent B
  assert.deepEqual(maker.letters('Zoë', 'Élodie'), ['Z', 'É']);
  // "B" never marks Parent A's nights, nor "A" Parent B's (review, 22 Dec 2026: Becky and Adam read back to front).
  assert.deepEqual(maker.letters('Becky', 'Adam'), ['Be', 'Ad']);
  assert.deepEqual(maker.letters('Sam', 'Anna'), ['Sa', 'An']);
  assert.deepEqual(maker.letters('Ben', 'Sam'), ['Be', 'Sa']);
  assert.deepEqual(maker.letters('Bea', 'Beth'), ['A', 'B']);
  assert.deepEqual(maker.letters('Alex', 'Ben'), ['A', 'B']);
  assert.deepEqual(maker.letters('Sam', ''), ['S', 'B']);
});

test('a weekend can end on Sunday evening: two nights, not three', () => {
  assert.equal(maker.weekendShape('AAAAAAAAAAABBB', false), 'AAAAAAAAAAABBB');
  assert.equal(maker.weekendShape('AAAAAAAAAAABBB', true), 'AAAAAAAAAAABBA');
  assert.equal(maker.weekendShape('AABAAAAAABABBB', true), 'AABAAAAAABABBA');
  const friday = maker.dayOf('2027-01-08');
  const nights = (sunday) => { const shape = maker.weekendShape('AAAAAAAAAAABBB', sunday); return maker.count(maker.months('2027-01'), maker.startFrom(friday, shape, true), shape, {}).B; };
  assert.deepEqual([nights(true), nights(false)], [52, 78]);
});

test('other months never flip a pattern: the first date moves by whole pattern lengths', () => {
  const base = maker.dayOf('2027-01-01');
  for (const from of ['2026-08-01', '2026-12-01', '2027-01-01', '2027-08-01', '2028-01-01']) {
    const day = maker.firstFrom(base, 14, maker.dayOf(from));
    assert.equal(Math.abs(day - base) % 14, 0, from);
    assert.ok(day >= maker.dayOf(from) && day < maker.dayOf(from) + 14, from);
  }
  assert.equal(iso(maker.firstFrom(base, 14, maker.dayOf('2026-08-01'))), '2026-08-14');
});

test('the date asked for says which turn it starts, so it can only mean one', () => {
  const opening = (shape) => maker.opening(shape).map((r) => r.nights + r.who).join(' ');
  assert.equal(opening('AABBAAABBAABBB'), '2A 2B 3A');
  assert.equal(opening('AABBAAAAABBBBB'), '2A 2B 5A');
  assert.equal(opening('AAABBBBAAAABBB'), '3A 4B 4A');
  assert.equal(opening('AAAAAAABBBBBBB'), '7A 7B');
});

test('nights are counted for each parent, holidays included', () => {
  const start = maker.dayOf('2027-01-04');
  const shape = 'AABBAAABBAABBB';
  const range = maker.months('2027-01');
  assert.equal(range.length, 12);
  const plain = maker.count(range, start, shape, {});
  assert.deepEqual(plain, { A: 182, B: 183 });
  const xmas = maker.dayOf('2027-12-25');
  const was = maker.parentOn(xmas, start, shape);
  const other = was === 'A' ? 'B' : 'A';
  const moved = maker.count(range, start, shape, { [xmas]: other });
  assert.equal(moved[other], plain[other] + 1);
  assert.equal(moved[was], plain[was] - 1);
  assert.deepEqual(maker.months('2026-08').map((m) => `${m.year}-${m.month}`).slice(0, 6), ['2026-8', '2026-9', '2026-10', '2026-11', '2026-12', '2027-1']);
});

test('a link opens the same calendar again', () => {
  const state = { s: '2-2-3', d: '2027-01-08', a: 'Zoë & co', b: 'Sam', m: '2027-08', w: 'sun', c: 'CA', v: 'months', e: 'sun', q: '', x: { 'christmas-day-2027': 'B' } };
  const said = (o) => Object.fromEntries(Object.entries(o).filter(([, v]) => v && (typeof v !== 'object' || Object.keys(v).length)));
  assert.deepEqual(maker.readLink(maker.writeLink(state), ['2-2-3', 'own']), said(state));
  const own = { ...state, s: 'own', q: 'AAABBBBAAAABBB', x: {} };
  assert.deepEqual(maker.readLink(maker.writeLink(own), ['2-2-3', 'own']), said(own));
});

test('a broken or hostile link can only ever give safe values', () => {
  const read = (text) => maker.readLink(text, ['2-2-3', 'own']);
  assert.deepEqual(read(''), {});
  assert.deepEqual(read('#s=nope&d=2027-02-31&m=2027-13&w=x&c=ZZ&v=big&e=mon&q=AXB&x=bad'), {});
  assert.equal(read(`#a=${encodeURIComponent('<img src=x onerror=alert(1)>')}`).a, '<img src=x onerror=alert');  // 24 characters at most, and shown as text
  assert.equal(read(`#a=${encodeURIComponent('  Al\u0000ex\n ')}`).a, 'Alex');
  assert.deepEqual(read('#q=AAAAAAB&s=own').q, 'AAAAAAB');
  assert.equal(read('#q=AAAAAAAA&s=own').q, undefined); // not whole weeks
  assert.equal(read('#q=' + 'A'.repeat(35)).q, undefined); // more than 4 weeks
  assert.deepEqual(read('#%E0%A4%A').s, undefined);
  assert.deepEqual(read('#x=__proto__:A.christmas-day-2027:C.halloween-2027:A').x, { 'halloween-2027': 'A' });
});

test('the first two weeks are said in words, one stretch at a time', () => {
  const start = maker.dayOf('2027-01-04');
  assert.deepEqual(maker.stretches(start, 14, start, 'AABBAAABBAABBB', {}).map((r) => [r.who, iso(r.from), iso(r.to)]), [
    ['A', '2027-01-04', '2027-01-05'], ['B', '2027-01-06', '2027-01-07'], ['A', '2027-01-08', '2027-01-10'],
    ['B', '2027-01-11', '2027-01-12'], ['A', '2027-01-13', '2027-01-14'], ['B', '2027-01-15', '2027-01-17'],
  ]);
});

test('what the script hides stays hidden: no style may bring it back (22 Dec 2026: the weekend choice showed for every schedule)', () => {
  const css = require('node:fs').readFileSync(path.join(__dirname, '../assets/style.css'), 'utf8');
  assert.match(css, /\[hidden\]\{display:none!important\}/);
});

test('the holiday pages have the same dates as the maker, and the weekend lists are true for every schedule that takes turns', () => {
  const pages = python(`
import holidays
print(json.dumps(dict(
  dates={y: {k: holidays.day(k, y).isoformat() for k in holidays.DAYS} for y in range(2027, 2032)},
  groups=[[[n, f.isoformat()] for n, f in g] for g in holidays.weekend_groups(2027)])))`);
  for (const [year, days] of Object.entries(pages.dates)) {
    const mine = Object.fromEntries(maker.holidays('US', +year).map((h) => [h.id, iso(h.day)]));
    for (const [id, date] of Object.entries(days)) assert.equal(mine[id] ?? mine[`${id}-${year}`], date, `${id} ${year}`);
  }
  const start = maker.dayOf('2027-01-04');
  for (const shape of ['AABBAAABBAABBB', 'AABBAAAAABBBBB', 'AAAAAAABBBBBBB', 'AAAAAAAAAAABBB']) {
    for (const turn of [0, 7]) {
      const has = pages.groups.map((group) => new Set(group.flatMap(([, friday]) => [0, 1, 2].map((n) => maker.parentOn(maker.dayOf(friday) + n, start + turn, shape)))));
      assert.deepEqual(has.map((s) => s.size), [1, 1], `${shape} ${turn}`);
      assert.notDeepEqual([...has[0]], [...has[1]], `${shape} ${turn}`);
    }
  }
});
