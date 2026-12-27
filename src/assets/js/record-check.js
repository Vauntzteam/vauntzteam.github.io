/* Checks a sealed Evenstep message record on /check/ (founder's go, 27 Dec 2026).
   It works inside the visitor's browser: the file is read there and never sent, and the page's own rules
   (its Content-Security-Policy) stop it from asking any address for anything. Our own code, nothing else's.

   A sealed file, as the app writes it (Evenstep repo, src/lib/sealedPdf.ts):
     the PDF, with a packed data file in it
     %SealedRecordData 1 <where the data starts> <how many bytes> <time zone>
     %SealedRecordSeal 1 <statement>.<signature>      (base64url; the last line)
   The statement, signed by our server, holds the fingerprint (SHA-256) of the data and of everything
   before the last line. Records are kept for years, so this must go on reading version 1 for good. */
(function () {
  'use strict';

  var SEAL = '%SealedRecordSeal 1 ', DATA = '%SealedRecordData 1 ';
  /** More than a record of 3,000 long messages needs; a packed file that opens into more is refused. */
  var MOST_DATA = 60 * 1024 * 1024;

  // ---------- bytes ----------
  function latin(bytes) {
    var out = '', i;
    for (i = 0; i < bytes.length; i += 8192) out += String.fromCharCode.apply(null, bytes.subarray(i, i + 8192));
    return out;
  }
  function bytesOf(text) { var out = new Uint8Array(text.length); for (var i = 0; i < text.length; i++) out[i] = text.charCodeAt(i); return out; }
  function toBase64url(bytes) { return btoa(latin(bytes)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, ''); }
  /** The bytes, or null unless the text is their one and only way of being written. */
  function fromBase64url(text) {
    try {
      var bytes = bytesOf(atob(text.replace(/-/g, '+').replace(/_/g, '/')));
      return toBase64url(bytes) === text ? bytes : null;
    } catch (e) { return null; }
  }
  function fingerprint(bytes) { return crypto.subtle.digest('SHA-256', bytes).then(function (d) { return toBase64url(new Uint8Array(d)); }); }
  /** Unpacks (zlib), up to a limit; null when it isn't packed data or holds more. `spent` hears how much came out. */
  function unpack(bytes, most, spent) {
    var reader = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('deflate')).getReader(), parts = [], size = 0;
    function next() {
      return reader.read().then(function (got) {
        if (got.done) {
          var out = new Uint8Array(size), at = 0;
          parts.forEach(function (p) { out.set(p, at); at += p.length; });
          return out;
        }
        size += got.value.length;
        if (spent) spent(got.value.length);
        if (size > most) { reader.cancel().catch(function () {}); return null; }
        parts.push(got.value);
        return next();
      });
    }
    return next().catch(function () { return null; });
  }

  // ---------- the check ----------
  /** Half the curve's order: a signature has two good forms, and only the one with the smaller s is ours. */
  var HALF = '7fffffff800000007fffffffffffffffde737d56d38bcf4279dce5617e3192a8';
  function smallS(signature) {
    var s = '';
    for (var i = 32; i < 64; i++) s += (signature[i] < 16 ? '0' : '') + signature[i].toString(16);
    return s <= HALF;
  }
  function parse(bytes) { try { return JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(bytes)); } catch (e) { return null; } }

  /**
   * What a PDF without a seal says it is, by its title: 'no-seal' (a message record), 'calendar-record' or
   * 'expense-report', else 'not-a-record'. A message record is also known by the data file only a sealed one has
   * (another app saved it again, and the seal went). Both sit in the file's details, which may be packed.
   * Anyone can type a title, so it only picks the words: "looks like", never "is". And a sign of a message
   * record wins over any other title, so one whose seal was cut off can't be passed off as a calendar record.
   */
  var TITLES = [
    ['no-seal', /Message record \d{4}-\d\d-\d\d to /],
    ['calendar-record', /Calendar record \d{4}-\d\d-\d\d to /],
    ['expense-report', /Expense report \d{4}-\d\d-\d\d/]
  ];
  /** The most a file's packed details may open into, all together: a real one's are far smaller. */
  var MOST_DETAILS = 32 * 1024 * 1024;
  function titled(bytes) {
    var text = latin(bytes), left = MOST_DETAILS;
    function kindOf(t) {
      if (t.indexOf('message-record.json') >= 0) return 'no-seal';
      // A title may be written plainly, or as two bytes a letter: in hex, or as they are.
      var ways = [t, /r\0e\0[cp]\0o\0r/.test(t) ? t.replace(/\0/g, '') : '', (t.match(/<FEFF[0-9A-F]+>/gi) || []).map(function (hex) {
        return hex.slice(5, -1).replace(/[0-9A-F]{4}/gi, function (c) { return String.fromCharCode(parseInt(c, 16)); });
      }).join('\n')];
      for (var i = 0; i < TITLES.length; i++) for (var w = 0; w < ways.length; w++) if (TITLES[i][1].test(ways[w])) return TITLES[i][0];
      return null;
    }
    var plain = kindOf(text);
    if (plain === 'no-seal') return Promise.resolve(plain);
    var packed = [], find = /\/ObjStm\b/g, m;
    while ((m = find.exec(text)) && packed.length < 400) {
      var word = text.indexOf('stream', m.index), to = text.indexOf('endstream', word);
      if (word < 0 || to < 0) break;
      var from = word + (text.charAt(word + 6) === '\r' ? 8 : 7);
      packed.push(endsOf(text, m.index, word, from, to).map(function (end) { return bytes.subarray(from, end); }));
    }
    function spent(n) { left -= n; }
    /** The first of a part's possible ends that opens. */
    function open(ways) {
      return ways.reduce(function (known, part) {
        return known.then(function (out) { return out || left <= 0 ? out : unpack(part, Math.min(left, 4 * 1024 * 1024), spent); });
      }, Promise.resolve(null));
    }
    // The details are among the last things written.
    return packed.reverse().reduce(function (known, ways) {
      return known.then(function (kind) {
        if (kind === 'no-seal' || left <= 0) return kind;
        return open(ways).then(function (out) {
          var here = out && kindOf(latin(out));
          return here === 'no-seal' ? here : kind || here;
        });
      });
    }, Promise.resolve(plain)).then(function (kind) { return kind || 'not-a-record'; });
  }
  /**
   * Where a packed part may end, the likeliest first. The file says how long it is. If it doesn't, one line break
   * before "endstream" isn't part of it, but only one: packed data can itself end in the same byte as a line break,
   * and taking that off too made about one real record in a hundred unreadable (founder, 27 Dec 2026).
   */
  function endsOf(text, at, word, from, to) {
    var said = /\/Length\s+(\d+)(?!\d*\s+\d+\s+R)/.exec(text.slice(Math.max(text.lastIndexOf('obj', at), at - 2000), word));
    var last = text.charAt(to - 1), two = text.slice(to - 2, to) === '\r\n';
    return [said ? from + +said[1] : 0, last === '\n' || last === '\r' ? to - 1 : 0, two ? to - 2 : 0, to]
      .filter(function (end, i, all) { return end > from && end <= text.length && all.indexOf(end) === i; });
  }

  /**
   * What a file is: { result: 'unchanged', statement, data, timeZone }, or { result } of 'changed' (a seal, but
   * not this file's), 'unknown-seal' (made with a key this page doesn't have, or in a later way), 'no-seal' (a
   * message record without one), 'calendar-record' or 'expense-report' (never sealed so far), or 'not-a-record'.
   * `keys`: { id: { x, y } }, every public key we've ever signed with.
   * `name`: the file's name, only for a PDF with no title in it (a record saved on an iPhone before 0.5.2): the
   * app names its files the same way, and a name, like a title, only picks the words.
   */
  function check(bytes, keys, name) {
    var changed = { result: 'changed' };
    if (latin(bytes.subarray(0, 1024)).indexOf('%PDF-') < 0) return Promise.resolve({ result: 'not-a-record' });
    var tail = latin(bytes.subarray(Math.max(0, bytes.length - 1100)));
    var m = /\n%SealedRecordData 1 (\d{1,9}) (\d{1,9}) ([A-Za-z0-9_+\-\/]{1,64})\n%SealedRecordSeal 1 ([A-Za-z0-9_-]+)\.([A-Za-z0-9_-]+)\n$/.exec(tail);
    if (!m) {
      var all = latin(bytes);
      // Any trace of a seal: it was there, and the file has been changed or added to since.
      if (all.indexOf(SEAL) >= 0 || all.indexOf(DATA) >= 0) return Promise.resolve(changed);
      return titled(bytes).then(function (kind) {
        var called = String(name || '').replace(/_/g, ' ');
        return { result: kind !== 'not-a-record' ? kind : TITLES.reduce(function (known, t) { return known || (t[1].test(called) ? t[0] : null); }, null) || kind };
      });
    }
    var text = fromBase64url(m[4]), signature = fromBase64url(m[5]), statement = text && parse(text);
    if (!statement || !signature || signature.length !== 64 || !smallS(signature)) return Promise.resolve(changed);
    var key = Object.prototype.hasOwnProperty.call(keys, statement.key) ? keys[statement.key] : null;
    if (!key || statement.v !== 1 || statement.kind !== 'messages') return Promise.resolve({ result: 'unknown-seal' });
    var sealed = bytes.subarray(0, bytes.length - (SEAL.length + m[4].length + 1 + m[5].length + 1));
    var from = +m[1], length = +m[2];
    var signing = { name: 'ECDSA', namedCurve: 'P-256' };
    return crypto.subtle.importKey('jwk', { kty: 'EC', crv: 'P-256', x: key.x, y: key.y }, signing, false, ['verify'])
      .then(function (open) { return crypto.subtle.verify({ name: 'ECDSA', hash: 'SHA-256' }, open, signature, text); })
      .then(function (ours) { return ours ? fingerprint(sealed) : null; })
      .then(function (file) { return file && file === statement.file && from + length <= sealed.length ? unpack(sealed.subarray(from, from + length), MOST_DATA) : null; })
      .then(function (packed) {
        if (!packed) return changed;
        return fingerprint(packed).then(function (print) {
          var data = print === statement.data ? parse(packed) : null;
          if (!data || data.v !== 1 || data.kind !== 'messages' || !Array.isArray(data.messages) || data.messages.length !== statement.count) return changed;
          return { result: 'unchanged', statement: statement, data: data, timeZone: m[3] };
        });
      });
  }

  // ---------- words ----------
  /** A name or a title inside a sentence: kept to its own direction, with nothing in it that could turn the rest around. */
  function inline(text) { return '\u2068' + String(text).replace(/[\u0000-\u001f\u007f-\u009f\u200e\u200f\u2028\u2029\u202a-\u202e\u2066-\u2069]/g, ' ') + '\u2069'; }
  function alike(a, b) { function plain(t) { return t.normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{N}]/gu, ''); } return plain(a) === plain(b); }
  /** "Ana", "Parent B", or "Former member" for a parent who left (and for an earlier co-parent). Two parents with one name are told apart. */
  function nameOf(data, side, always) {
    var p = data.parents.filter(function (x) { return x.side === side; })[0];
    if (!p || p.left) return 'Former member';
    if (!p.name) return 'Parent ' + side;
    var names = data.parents.filter(function (x) { return x.name && !x.left; });
    var same = names.length === 2 && alike(names[0].name, names[1].name);
    return inline(p.name) + (always || same ? ' (Parent ' + side + ')' : '');
  }
  /** How moments read, in the time zone the PDF names (the browser's own if it doesn't know that one). */
  function clock(timeZone) {
    var zone = timeZone;
    try { new Intl.DateTimeFormat('en-GB', { timeZone: zone }); } catch (e) { zone = 'UTC'; }
    function make(options) { options.timeZone = zone; var f = new Intl.DateTimeFormat('en-GB', options); return function (at) { return f.format(new Date(at)); }; }
    var day = make({ weekday: 'short', day: 'numeric', month: 'short', year: 'numeric' });
    var date = make({ day: 'numeric', month: 'long', year: 'numeric' });
    var plain = make({ hour: 'numeric', minute: '2-digit', hour12: true });
    // "9:12 am" stays on one line.
    var time = function (at) { return plain(at).replace(/\s(?=[ap]m$)/, '\u00a0'); };
    var seconds = make({ hour: 'numeric', minute: '2-digit', second: '2-digit', hour12: true });
    /** The zone with how far it is from UTC at that moment: a name alone can mislead ("Etc/GMT+8" is 8 hours behind). */
    function zoneAt(at) {
      var moment = Math.floor(Date.parse(at) / 60000) * 60000, there = {};
      new Intl.DateTimeFormat('en-GB', { timeZone: zone, year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric', hourCycle: 'h23' })
        .formatToParts(new Date(moment)).forEach(function (x) { there[x.type] = +x.value; });
      var ahead = Math.round((Date.UTC(there.year, there.month - 1, there.day, there.hour, there.minute) - moment) / 60000), size = Math.abs(ahead);
      var off = 'UTC' + (ahead ? (ahead < 0 ? '\u2212' : '+') + Math.floor(size / 60) + (size % 60 ? ':' + (size % 60 < 10 ? '0' : '') + size % 60 : '') : '');
      return zone.indexOf('/') > 0 && !/^Etc\//.test(zone) ? zone.split('/').pop().replace(/_/g, ' ') + ' time (' + zone + ', ' + off + ')' : off;
    }
    return {
      day: day, date: date, time: time, zoneAt: zoneAt,
      stamp: function (at) { return day(at) + ', ' + time(at); },
      /** To the second when it isn't a whole minute, so a cut inside a day can't pass for a whole one. */
      exact: function (at) { return date(at) + ', ' + (Date.parse(at) % 60000 ? seconds(at).replace(/\s(?=[ap]m$)/, '\u00a0') : time(at)); }
    };
  }
  function money(data, cents) { return (data.currency ? data.currency + ' ' : '') + (cents / 100).toFixed(2); }
  /** A plain day such as 2026-12-01, which has no time zone. */
  function plainDay(day) { return new Intl.DateTimeFormat('en-GB', { timeZone: 'UTC', day: 'numeric', month: 'short', year: 'numeric' }).format(new Date(day + 'T00:00:00Z')); }
  var DECIDED = { approved: 'Approved the recurring expense', declined: 'Declined the recurring expense', withdrawn: 'Withdrew the recurring expense', stopped: 'Stopped the recurring expense', skipped: 'Skipped the recurring payment', brought_back: 'Brought back the recurring payment' };
  /** A message's words; for a line about a recurring expense, its facts in the words the PDF uses. */
  function wordsOf(data, m) {
    if (m.kind === 'text') return m.text || '';
    var r = m.rule, every = r && (r.every === 'weekly' ? 'every ' + new Intl.DateTimeFormat('en-GB', { timeZone: 'UTC', weekday: 'long' }).format(new Date(r.first + 'T00:00:00Z')) : 'every month');
    var what = r ? ': ' + inline(r.what) + ', ' + money(data, r.cents) + ' ' + every : '';
    if (m.kind === 'recurring_card') return 'Proposed a recurring expense' + what + (r ? ', ' + plainDay(r.first) + ' to ' + plainDay(r.until) : '') + '.';
    var text = (DECIDED[m.decision] || 'Changed a recurring expense');
    if (m.decision === 'skipped' || m.decision === 'brought_back') return text + (/^\d{4}-\d\d-\d\d$/.test(m.text || '') ? ' due ' + plainDay(m.text) : '') + (r ? ': ' + inline(r.what) + ', ' + money(data, r.cents) : '') + '.';
    return text + what + '.' + (m.decision === 'declined' && m.text ? ' Reason: ' + m.text : '') + (m.decision === 'stopped' ? ' No new payments will be added.' : '');
  }
  function metaOf(data, m, when) {
    var viewed = m.hidden ? 'Hidden by the block' : m.viewed ? 'Viewed by ' + nameOf(data, m.viewed.by) + ' ' + (when.day(m.viewed.at) === when.day(m.sent) ? when.time(m.viewed.at) : when.stamp(m.viewed.at)) : 'Not viewed';
    return nameOf(data, m.by) + ' · Sent ' + when.time(m.sent) + ' · ' + viewed;
  }
  function questionOf(data, m, when) {
    if (m.question) {
      var q = m.question, asked = q.by ? 'Needs an answer by ' + when.stamp(q.by) : 'Needs an answer', a = q.answered;
      if (!a) return asked + (q.by && Date.parse(q.by) <= Date.parse(data.asOf) ? ' · No answer by then' : ' · Still open on ' + when.day(data.asOf));
      return asked + (a.how === 'marked' ? ' · Marked answered by ' : ' · Answered by ') + nameOf(data, a.by) + ' ' + when.stamp(a.at) + (a.n ? ' (message ' + a.n + ')' : '');
    }
    return m.answers ? (m.answers.n ? 'Answer to message ' + m.answers.n : 'Answer to an earlier question') : '';
  }
  /** What the list covers, as short lines under its heading. */
  function factsOf(data, when) {
    var lines = [];
    var parents = data.parents.map(function (p) { return nameOf(data, p.side, true) + (p.left ? ' (left ' + when.date(p.left) + ')' : ''); });
    lines.push((parents.length === 1 ? 'Parent: ' : 'Parents: ') + parents.join(' and '));
    // Both moments in full: the dates alone would hide a record cut in the middle of a day. `to` itself isn't in it.
    var last = data.to && Date.parse(data.to) < Date.parse(data.asOf) ? data.to : data.asOf;
    lines.push(data.from ? 'Only messages from ' + when.exact(data.from) + ' up to ' + when.exact(last) : 'All messages up to ' + when.exact(last));
    lines.push('Saved by ' + nameOf(data, data.savedBy) + ', as our server had it on ' + when.stamp(data.asOf));
    lines.push('Times are ' + when.zoneAt(data.asOf) + ': when our server received each message.');
    if (data.block) {
      var blocked = nameOf(data, data.block.of);
      lines.push(data.block.included
        ? blocked + '’s written messages sent after ' + when.stamp(data.block.since) + ' were hidden in the app by ' + nameOf(data, data.block.by) + '’s block. They’re included here, marked “Hidden by the block”.'
        : 'Not everything is here: ' + blocked + '’s written messages sent after ' + when.stamp(data.block.since) + ' were left out, because ' + nameOf(data, data.block.by) + ' blocked them in the app.');
    }
    return lines;
  }

  var api = { check: check, clock: clock, wordsOf: wordsOf, metaOf: metaOf, questionOf: questionOf, factsOf: factsOf, nameOf: nameOf };
  if (typeof module !== 'undefined' && module.exports) { module.exports = api; return; }

  // ---------- the page ----------
  function $(id) { return document.getElementById(id); }
  function el(tag, text, cls) { var e = document.createElement(tag); if (text) e.textContent = text; if (cls) e.className = cls; return e; }
  var box = $('ck-box'), input = $('ck-file'), said = $('ck-said'), out = $('ck-out'), keys = JSON.parse($('ck-keys').textContent), turn = 0;

  if (!window.crypto || !crypto.subtle || typeof DecompressionStream === 'undefined') {
    box.hidden = true;
    $('ck-old').hidden = false;
    return;
  }

  /** Each result as its own card: a heading (focused, so a screen reader starts there), then plain words. */
  function show(kind, heading, lines) {
    out.textContent = '';
    var card = el('div', '', 'ck-card ' + kind), h = el('h2', heading);
    h.tabIndex = -1;
    card.appendChild(h);
    lines.forEach(function (line) { card.appendChild(el('p', line)); });
    out.appendChild(card);
    h.focus();
    return card;
  }
  /** The signed list. Everything in it is put in as text, each message kept to its own direction and box. */
  function list(data, when) {
    var part = el('section'), day = '', group = null;
    var h = el('h2', data.count === 1 ? 'The 1 message our server sealed' : 'The ' + data.count.toLocaleString('en-GB') + ' messages our server sealed');
    h.id = 'ck-list';
    part.setAttribute('aria-labelledby', 'ck-list');
    part.appendChild(h);
    part.appendChild(el('p', 'Go by this list. If a page of the PDF says something different, this is what our server had. Dates, times and amounts may be written in a different style here.'));
    var facts = el('ul', '', 'ck-facts');
    factsOf(data, when).forEach(function (line) { facts.appendChild(el('li', line)); });
    part.appendChild(facts);
    data.messages.forEach(function (m) {
      var today = when.day(m.sent);
      if (today !== day) {
        day = today;
        part.appendChild(el('h3', today));
        group = el('ol', '', 'ck-list');
        group.start = m.n;
        part.appendChild(group);
      }
      var li = el('li', '', m.kind === 'text' ? '' : 'line'), words = el('p', wordsOf(data, m), 't'), q = questionOf(data, m, when);
      li.value = m.n;
      li.appendChild(el('p', metaOf(data, m, when), 'who'));
      words.dir = 'auto';
      li.appendChild(words);
      if (q) li.appendChild(el('p', q, 'who'));
      group.appendChild(li);
    });
    return part;
  }

  var SAY = {
    changed: ['Not the same file', [
      'This isn’t the exact file our server sealed. Something in it is different.',
      'It may have been edited. Or another app may have saved it again, which changes a file even when it looks the same.',
      'Ask for the original PDF, sent as a file, and check that one.']],
    'unknown-seal': ['We don’t know this seal', [
      'It isn’t one this page recognises, so we can’t tell you anything about this file.',
      'If this page has been open for a while, reload it and check again. If it says the same, the seal may not be ours. Ask for the original PDF, or email us.']],
    'no-seal': ['This looks like an Evenstep message record', [
      'It has no seal, so this page can’t tell you if it’s been changed. That’s normal for records saved before version 0.5.2.',
      'A record saved when our server couldn’t be reached doesn’t have one either. A seal can also go missing if the file is edited, or if another app saves it again.',
      'With version 0.5.2 or later, a parent can save the record again in the app to get a sealed one.']],
    'calendar-record': ['This looks like an Evenstep calendar record', [
      'This page only checks message records for now, so it can’t tell you if this file has been changed since it was saved. That’s the same for every calendar record, and it doesn’t mean anything is wrong with yours.',
      'To compare, either parent can save the same calendar record from the app.']],
    'expense-report': ['This looks like an Evenstep expense report', [
      'This page only checks message records for now, so it can’t tell you if this file has been changed since it was saved. That’s the same for every expense report, and it doesn’t mean anything is wrong with yours.',
      'To compare, either parent can save an expense report from the app. It can differ if expenses have changed since.']],
    'not-a-record': ['We don’t know this file', [
      'We can’t find a seal in it, or a sign that it’s a message record from Evenstep. So we can’t tell you anything about it.',
      'Only message records are sealed for now, not calendar records or expense reports. An Evenstep record without a seal, saved on an iPhone, can look like this too. If it’s meant to be a message record, ask for the original PDF, sent as a file.']],
    unread: ['We couldn’t read that file', ['Please try again. If it’s in an online drive, download it to this device first.']]
  };

  function run(file) {
    var mine = ++turn;
    said.textContent = 'Checking ' + file.name + '…';
    out.textContent = '';
    // Room for a slow phone to draw the line above before the work starts.
    new Promise(function (go) { setTimeout(go, 30); })
      .then(function () { return new Response(file).arrayBuffer(); })
      .then(function (buffer) { return check(new Uint8Array(buffer), keys, file.name); })
      .then(function (got) {
        if (mine !== turn) return;
        said.textContent = 'Checked: ' + file.name;
        if (got.result !== 'unchanged') { show('no', SAY[got.result][0], SAY[got.result][1]); return; }
        var when = clock(got.timeZone);
        show('yes', 'Unchanged since it was sealed', [
          'Our server sealed it on ' + when.date(got.statement.sealed) + ' at ' + when.time(got.statement.sealed) + ', ' + when.zoneAt(got.statement.sealed) + '.',
          'This is exactly that file, and not one part of it is different. Our server never sees a PDF’s pages, so go by the list of messages here.',
          'It doesn’t tell you who was holding the phone, or if what a message says is true.']);
        out.appendChild(list(got.data, when));
      })
      .catch(function () { if (mine === turn) { said.textContent = ''; show('no', SAY.unread[0], SAY.unread[1]); } });
  }

  input.addEventListener('change', function () {
    if (input.files && input.files[0]) run(input.files[0]);
    // The same file can be picked again.
    input.value = '';
  });
  // Dropped anywhere on the page, so a near miss doesn't open the PDF instead.
  document.addEventListener('dragover', function (e) { e.preventDefault(); box.classList.add('over'); });
  document.addEventListener('dragleave', function (e) { if (!e.relatedTarget) box.classList.remove('over'); });
  document.addEventListener('drop', function (e) {
    e.preventDefault();
    box.classList.remove('over');
    if (e.dataTransfer && e.dataTransfer.files[0]) run(e.dataTransfer.files[0]);
  });
})();
