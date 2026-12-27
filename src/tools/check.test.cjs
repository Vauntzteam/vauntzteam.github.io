// Tests for the page that checks a sealed message record (src/assets/js/record-check.js).
// Run: node --test src/tools/check.test.cjs   (needs python3, to read the keys in check.py)
// The samples are a made-up family's, printed and sealed by the app's own code with a throwaway key
// (Evenstep repo, supabase/tests/seal/sample.test.ts). They must pass for good: real records are kept for years.
const test = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync, existsSync } = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const { createHash, generateKeyPairSync, sign } = require('node:crypto');
const { execFileSync } = require('node:child_process');
const page = require('../assets/js/record-check.js');

const read = (name) => new Uint8Array(readFileSync(path.join(__dirname, 'samples', name)));
const key = JSON.parse(readFileSync(path.join(__dirname, 'samples', 'key.json'), 'utf8'));
const keys = { [key.id]: { x: key.x, y: key.y } };
const sealed = read('sealed.pdf');
const latin = (b) => Buffer.from(b).toString('latin1');
const bytes = (s) => new Uint8Array(Buffer.from(s, 'latin1'));
const join = (...parts) => new Uint8Array(Buffer.concat(parts.map((p) => Buffer.from(p))));
/** Without the marks that only keep words on a line, or a name to its own direction. */
const plain = (s) => s.replace(/\u00a0/g, ' ').replace(/[\u2068\u2069]/g, '');
const is = async (file, result, why, known = keys) => assert.equal((await page.check(file, known)).result, result, why);
/** The parts of a sealed file. */
const text = latin(sealed);
const sealAt = text.lastIndexOf('%SealedRecordSeal 1 ');
const [, dataFrom, dataLength] = /%SealedRecordData 1 (\d+) (\d+) /.exec(text).map(Number);

test('the original passes, and gives the server’s own copy of the messages', async () => {
  const got = await page.check(sealed, keys);
  assert.equal(got.result, 'unchanged');
  assert.equal(got.timeZone, 'Asia/Singapore');
  assert.deepEqual({ ...got.statement, data: 0, file: 0 }, { v: 1, kind: 'messages', data: 0, file: 0, count: 9, sealed: '2026-12-27T08:00:09.000Z', key: key.id });
  const when = page.clock(got.timeZone);
  assert.deepEqual(page.factsOf(got.data, when).map(plain), [
    'Parents: Ana (Parent A) and Ben (Parent B)',
    'All messages up to 27 December 2026, 4:00 pm',
    'Saved by Ana, as our server had it on Sun, 27 Dec 2026, 4:00 pm',
    'Times are Singapore time (Asia/Singapore, UTC+8): when our server received each message.',
    'Ben’s written messages sent after Sun, 20 Dec 2026, 11:00 am were hidden in the app by Ana’s block. They’re included here, marked “Hidden by the block”.',
  ]);
  const line = (n) => { const m = got.data.messages[n - 1]; return [page.metaOf(got.data, m, when), page.wordsOf(got.data, m), page.questionOf(got.data, m, when)].map(plain); };
  assert.deepEqual(line(1), ['Ana · Sent 9:12 am · Viewed by Ben 9:17 am', 'Can we swap Saturday?', '']);
  assert.equal(line(3)[1], 'Übergabe um 17 Uhr, 明天三点见, مرحبا، هل يمكننا التبديل؟');
  assert.equal(line(4)[1], 'Proposed a recurring expense: Piano lessons, SGD 80.00 every month, 1 Dec 2026 to 1 Nov 2027.');
  assert.equal(line(5)[1], 'Approved the recurring expense: Piano lessons, SGD 80.00 every month.');
  assert.equal(line(6)[2], 'Needs an answer by Fri, 4 Dec 2026, 9:00 am · Answered by Ben Thu, 3 Dec 2026, 10:30 am (message 7)');
  assert.equal(line(7)[2], 'Answer to message 6');
  assert.deepEqual(line(9), ['Ben · Sent 10:00 am · Hidden by the block', 'Sent while blocked', '']);
});

test('a record that left blocked messages out says so, so a gap can’t hide behind a seal', async () => {
  const got = await page.check(read('sealed-without-hidden.pdf'), keys);
  assert.equal(got.result, 'unchanged');
  assert.equal(got.data.count, 8);
  assert.match(plain(page.factsOf(got.data, page.clock(got.timeZone)).at(-1)), /^Not everything is here: Ben’s written messages sent after .* were left out, because Ana blocked them in the app\.$/);
});

test('one changed byte, anywhere in the file, and it doesn’t pass', async () => {
  const places = new Set([0, 5, sealed.length - 1, sealed.length - 2, dataFrom, dataFrom + dataLength - 1, sealAt - 1, sealAt]);
  for (let i = sealAt - 60; i < sealed.length; i++) places.add(i); // every byte of the last two lines
  for (let i = 0; i < 400; i++) places.add(Math.floor((sealed.length * i) / 400));
  for (const at of places) {
    for (const flip of [1, 32]) {
      const file = sealed.slice();
      file[at] ^= flip;
      const { result } = await page.check(file, keys);
      assert.notEqual(result, 'unchanged', `byte ${at} ^ ${flip}`);
    }
  }
});

test('a removed page, bytes added at the end or in the middle, a cut-off file', async () => {
  await is(join(sealed, bytes('\n')), 'changed', 'a line added');
  await is(join(sealed, bytes('%%EOF\n')), 'changed');
  await is(join(sealed, sealed), 'changed', 'the file twice');
  await is(join(sealed.subarray(0, 1000), bytes(' '), sealed.subarray(1000)), 'changed');
  await is(join(sealed.subarray(0, 1000), sealed.subarray(1200)), 'changed', 'a part taken out');
  await is(sealed.subarray(0, sealed.length - 1), 'changed');
  await is(sealed.subarray(0, sealAt), 'changed', 'the seal cut off, the data line left');
  // A page taken out by a PDF app that writes everything again.
  const again = '/tmp/check-again.pdf';
  require('node:fs').writeFileSync('/tmp/check-sealed.pdf', sealed);
  try {
    execFileSync('qpdf', ['/tmp/check-sealed.pdf', again], { stdio: 'ignore' });
    const { result } = await page.check(new Uint8Array(readFileSync(again)), keys);
    assert.equal(result, 'no-seal', 'saved again by another app: the seal is gone, and the page says it can go missing that way');
  } catch (e) { if (e.code !== 'ENOENT') throw e; }
});

test('a seal copied to another PDF', async () => {
  const lines = sealed.subarray(text.lastIndexOf('\n%SealedRecordData'));
  await is(join(read('older-no-seal.pdf'), lines), 'changed');
  const other = read('sealed-without-hidden.pdf');
  await is(join(other.subarray(0, latin(other).lastIndexOf('%SealedRecordSeal')), sealed.subarray(sealAt)), 'changed', 'one record’s seal on another');
});

/** A file with another list inside, and a statement and signature made by someone else. */
function forge({ list, signer, id, statement = {} }) {
  const packed = zlib.deflateSync(Buffer.from(list));
  const head = Buffer.concat([Buffer.from('%PDF-1.7\n'), packed, Buffer.from(`\n%%EOF\n%SealedRecordData 1 9 ${packed.length} UTC\n`)]);
  const hash = (b) => createHash('sha256').update(b).digest('base64url');
  const words = Buffer.from(JSON.stringify({ v: 1, kind: 'messages', data: hash(Buffer.from(list)), file: hash(head), count: JSON.parse(list).messages.length, sealed: '2027-01-02T00:00:00.000Z', key: id, ...statement }));
  for (;;) {
    const s = sign('sha256', words, { key: signer, dsaEncoding: 'ieee-p1363' });
    if (s[32] < 0x7f) return new Uint8Array(Buffer.concat([head, Buffer.from(`%SealedRecordSeal 1 ${words.toString('base64url')}.${s.toString('base64url')}\n`)]));
  }
}
const mine = generateKeyPairSync('ec', { namedCurve: 'P-256' }).privateKey;
const { x, y } = mine.export({ format: 'jwk' });
const LIST = JSON.stringify({ v: 1, kind: 'messages', asOf: '2027-01-02T00:00:00.000Z', from: null, to: null, parents: [{ side: 'A', name: 'Ana', left: null }], savedBy: 'A', block: null, currency: null, count: 1, messages: [{ n: 1, by: 'A', sent: '2027-01-01T00:00:00.000Z', viewed: null, kind: 'text', text: 'Hi' }] });

test('a forged list or the wrong key: nothing signed by anyone else passes, whatever key it names', async () => {
  await is(forge({ list: LIST, signer: mine, id: 'mykey123' }), 'unchanged', 'the forger’s own check would pass', { mykey123: { x, y } });
  await is(forge({ list: LIST, signer: mine, id: 'mykey123' }), 'unknown-seal', 'a key that isn’t ours, or one this page doesn’t have yet');
  await is(sealed, 'unknown-seal', 'a genuine file on a page without its key isn’t called edited', {});
  await is(forge({ list: LIST, signer: mine, id: key.id }), 'changed', 'our key’s name on someone else’s seal');
  for (const id of ['__proto__', 'constructor', 'toString', '', null, 7]) await is(forge({ list: LIST, signer: mine, id }), 'unknown-seal', String(id));
  // The real seal and file, with the list inside swapped for another packed one.
  const swapped = join(sealed.subarray(0, dataFrom), zlib.deflateSync(Buffer.from(LIST)), sealed.subarray(dataFrom + dataLength));
  await is(swapped, 'changed');
});

test('even a file signed with our key passes only when its list is whole and of a kind this page knows', async () => {
  const known = { mykey123: { x, y } };
  const file = (statement, list = LIST) => forge({ list, signer: mine, id: 'mykey123', statement });
  await is(file({ count: 2 }), 'changed', 'a wrong count', known);
  await is(file({ v: 2 }), 'unknown-seal', 'a later version', known);
  await is(file({ kind: 'calendar' }), 'unknown-seal', 'another kind', known);
  await is(file({ data: createHash('sha256').update('x').digest('base64url') }), 'changed', 'another list’s fingerprint', known);
  await is(file({}, LIST.replace('"kind":"messages"', '"kind":"calendar"')), 'changed', 'a list of another kind', known);
});

test('nothing in the list can mislead about whose, when or how much', () => {
  const data = (more) => ({ ...JSON.parse(LIST), parents: [{ side: 'A', name: 'Ana', left: null }, { side: 'B', name: 'Ben', left: null }], ...more });
  const facts = (d, zone = 'Asia/Singapore') => page.factsOf(d, page.clock(zone)).map(plain);
  // A record cut in the middle of a day says so, to the second.
  assert.equal(facts(data({ from: '2026-12-03T01:00:00.124Z', to: '2026-12-05T11:59:00.000Z', asOf: '2027-01-02T00:00:00.000Z' }))[1], 'Only messages from 3 December 2026, 9:00:00 am up to 5 December 2026, 7:59 pm');
  assert.equal(facts(data({ from: '2026-12-02T16:00:00.000Z', to: '2026-12-05T16:00:00.000Z' }))[1], 'Only messages from 3 December 2026, 12:00 am up to 6 December 2026, 12:00 am');
  // A zone whose name says the opposite of what it is ("Etc/GMT+8" is 8 hours behind), a half-hour one, and one that isn't.
  assert.match(facts(data(), 'Etc/GMT+8')[3], /^Times are UTC−8: /);
  assert.match(facts(data(), 'Asia/Kolkata')[3], /^Times are Kolkata time \(Asia\/Kolkata, UTC\+5:30\): /);
  for (const zone of ['UTC', 'Not/AZone']) assert.match(facts(data(), zone)[3], /^Times are UTC: /);
  // Two parents with one name, however it's typed.
  for (const name of ['Ana', ' ANA', 'Ａｎａ', 'A.n.a']) {
    const twins = data({ parents: [{ side: 'A', name: 'Ana', left: null }, { side: 'B', name, left: null }] });
    assert.equal(plain(page.nameOf(twins, 'A')), 'Ana (Parent A)');
    assert.match(plain(page.nameOf(twins, 'B')), / \(Parent B\)$/);
  }
  // A name can't turn the rest of its line around, or start a new one.
  const tricky = page.nameOf(data({ parents: [{ side: 'A', name: 'Ana\u202e\u2069\nBen', left: null }] }), 'A');
  assert.doesNotMatch(tricky.slice(1, -1), /[\u202a-\u202e\u2066-\u2069\n]/);
  // A block on an earlier co-parent isn't pinned on the one who joined since.
  assert.match(facts(data({ block: { by: 'A', of: 'former', since: '2026-12-01T00:00:00.000Z', included: false } }))[4], /^Not everything is here: Former member’s written messages/);
});

test('without a seal: an older record is told from a file that isn’t one', async () => {
  await is(read('older-no-seal.pdf'), 'no-seal');
  await is(bytes('%PDF-1.4\n1 0 obj << /F (message-record.json) >> endobj\n%%EOF'), 'no-seal', 'a sealed file saved again by another app, with no title');
  await is(new Uint8Array(readFileSync(path.join(__dirname, '../assets/pdf/2027-blank-custody-calendar.pdf'))), 'not-a-record');
  await is(bytes('hello'), 'not-a-record');
  await is(new Uint8Array(0), 'not-a-record');
  await is(bytes('PK\u0003\u0004 a zip, or an Excel file'), 'not-a-record');
});

test('a calendar record or an expense report is called what it is: those aren’t sealed (founder, 27 Dec 2026)', async () => {
  const pdf = (title) => bytes(`%PDF-1.7\n1 0 obj << /Title ${title} >> endobj\n%%EOF`);
  const wide = (t) => `<FEFF${[...t].map((c) => c.charCodeAt(0).toString(16).toUpperCase().padStart(4, '0')).join('')}>`;
  // As the app saves one on Android: the title is packed away with the file's other details.
  const packed = (t) => packedAs(wide(t));
  const packedAs = (title) => {
    const z = zlib.deflateSync(Buffer.from(`1 0 << /Title ${title} >>`, 'latin1'));
    return join(Buffer.from(`%PDF-1.7\n2 0 obj << /Type /ObjStm /N 1 /First 4 /Filter /FlateDecode /Length ${z.length} >>\nstream\n`), z, Buffer.from('\nendstream\nendobj\n%%EOF'));
  };
  await is(pdf('(Calendar record 2026-09-27 to 2026-12-27)'), 'calendar-record');
  await is(pdf(wide('Calendar record 2026-09-27 to 2026-12-27')), 'calendar-record');
  await is(packed('Calendar record 2026-09-27 to 2026-12-27'), 'calendar-record');
  await is(pdf('(Expense report 2026-12-01)'), 'expense-report');
  await is(packed('Expense report 2026-12-01'), 'expense-report');
  await is(packed('Message record 2026-09-27 to 2026-12-27'), 'no-seal');
  // A title as raw two-byte letters, plain and packed.
  const raw = (t) => `(\u00fe\u00ff${[...t].map((c) => `\0${c}`).join('')})`;
  await is(pdf(raw('Calendar record 2026-09-27 to 2026-12-27')), 'calendar-record');
  await is(packedAs(raw('Expense report 2026-12-01')), 'expense-report');
  // A message record whose seal was cut off can't pass for one of these by its title (review, 27 Dec 2026).
  const cut = sealed.subarray(0, text.lastIndexOf('\n%SealedRecordData'));
  await is(join(cut, bytes('\n9 0 obj << /Title (Calendar record 2026-09-27 to 2026-12-27) >> endobj\n%%EOF')), 'no-seal');
  await is(join(cut, packedAs(wide('Calendar record 2026-09-27 to 2026-12-27'))), 'no-seal');
  const script = readFileSync(path.join(__dirname, '../assets/js/record-check.js'), 'utf8');
  // Said by what it is, never as a fault (founder, 27 Dec 2026); "looks like", because anyone can type a title.
  assert.match(script, /'calendar-record': \['This looks like an Evenstep calendar record', \[/);
  assert.match(script, /'expense-report': \['This looks like an Evenstep expense report', \[/);
  assert.doesNotMatch(script, /aren’t sealed/);
  assert.match(script, /'no-seal': \['This looks like an Evenstep message record', \[\n\s+'It has no seal, so this page can’t tell you if it’s been changed\. That’s normal for records saved before version 0\.5\.2\./);
  assert.match(script, /A seal can also go missing if the file is edited/, 'whoever checks a newer record must still read this');
  await is(pdf('(Calendar record keeping for beginners)'), 'not-a-record', 'somebody else’s title');
  await is(pdf('(Expense report March)'), 'not-a-record');
});

test('packed details open whatever byte they end with (founder’s own record, 27 Dec 2026)', async () => {
  // Squeezed data can end in the same byte as a line break. Taking that byte off as if it were one broke about
  // one file in a hundred: a real record was answered with "We don’t know this file".
  const ends = new Set(), missed = [];
  for (let i = 0; i < 1500; i++) {
    const z = zlib.deflateSync(Buffer.from(`1 0 << /Title (Message record 2026-09-27 to 2026-12-27) /Pad (${i.toString(36)}) >>`));
    ends.add(z[z.length - 1]);
    for (const length of [`/Length ${z.length}`, '/Length 9 0 R', '']) for (const eol of ['\n', '\r\n', '\r', '']) {
      const file = join(Buffer.from(`%PDF-1.7\n2 0 obj\n<<\n/Filter /FlateDecode\n/Type /ObjStm\n/N 1\n/First 4\n${length}\n>>\nstream\n`), z, Buffer.from(`${eol}endstream\nendobj\n\nstartxref\n9\n%%EOF`));
      const { result } = await page.check(file, keys);
      if (result !== 'no-seal') missed.push([i, z[z.length - 1], length, JSON.stringify(eol)].join(' '));
    }
  }
  assert.ok(ends.has(10) && ends.has(13), 'both line-break bytes came up');
  assert.deepEqual(missed.slice(0, 5), [], `${missed.length} missed`);
});

test('a PDF with no title is named by its file name, as the app writes it; a seal’s trace still decides first', async () => {
  const blank = bytes('%PDF-1.7\n1 0 obj << /Producer (iOS Quartz PDFContext) >> endobj\n%%EOF');
  const named = async (name, file = blank) => (await page.check(file, keys, name)).result;
  assert.equal(await named('Message record 2026-09-27 to 2026-12-27.pdf'), 'no-seal');
  assert.equal(await named('Message_record_2026-09-27_to_2026-12-27 (1).pdf'), 'no-seal');
  assert.equal(await named('Calendar record 2026-09-27 to 2026-12-27.pdf'), 'calendar-record');
  assert.equal(await named('holiday photos.pdf'), 'not-a-record');
  assert.equal(await named('Message record 2026-09-27 to 2026-12-27.pdf', bytes('PK\u0003\u0004 a zip')), 'not-a-record', 'not a PDF at all');
  assert.equal(await named('Calendar record 2026-09-27 to 2026-12-27.pdf', read('older-no-seal.pdf')), 'no-seal', 'the title inside goes before the name');
  assert.equal(await named('Calendar record 2026-09-27 to 2026-12-27.pdf', join(sealed, bytes('x'))), 'changed');
});

test('a packed list that opens into far too much is refused, not opened', async () => {
  const known = { mykey123: { x, y } };
  await is(forge({ list: JSON.stringify({ messages: [], pad: 'a'.repeat(70 * 1024 * 1024) }), signer: mine, id: 'mykey123' }), 'changed', 'over the limit', known);
});

test('the page: its own script only, no way out for a file, every key fits its ID, and the words we promised', () => {
  const html = readFileSync(path.join(__dirname, '../../check/index.html'), 'utf8');
  assert.match(html, /http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'none'; form-action 'none'/);
  assert.deepEqual(html.match(/<script[^>]*>/g), ['<script defer src="/assets/js/record-check.js">', '<script type="application/json" id="ck-keys">']);
  assert.match(html, /The file never leaves your device\./);
  const script = readFileSync(path.join(__dirname, '../assets/js/record-check.js'), 'utf8');
  assert.doesNotMatch(script, /fetch\(|XMLHttpRequest|sendBeacon|WebSocket|localStorage|sessionStorage|indexedDB|cookie|innerHTML|insertAdjacentHTML|document\.write|eval\(/);
  for (const words of [html, script]) assert.doesNotMatch(words, /tamper|certif|court|\u2014/i);
  const listed = JSON.parse(/id="ck-keys">(.*?)<\/script>/.exec(html)[1]);
  for (const [id, k] of Object.entries(listed)) assert.equal(createHash('sha256').update(`${k.x}.${k.y}`).digest('base64url').slice(0, 8), id);
  assert.ok(!Object.keys(listed).includes(key.id), 'the samples’ throwaway key must never be a real one');
});
