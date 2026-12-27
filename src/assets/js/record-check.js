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
  /** Unpacks (zlib), up to a limit; null when it isn't packed data or holds more. */
  function unpack(bytes, most) {
    var reader = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('deflate')).getReader(), parts = [], size = 0;
    function next() {
      return reader.read().then(function (got) {
        if (got.done) {
          var out = new Uint8Array(size), at = 0;
          parts.forEach(function (p) { out.set(p, at); at += p.length; });
          return out;
        }
        size += got.value.length;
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

  /** A record's own title, in a PDF without a seal. Phones write it in the file's details, which may be packed. */
  function titled(bytes) {
    var text = latin(bytes), wide = 'Message record '.split('').map(function (c) { return '00' + c.charCodeAt(0).toString(16); }).join('');
    function has(t) { return /Message record \d{4}-\d\d-\d\d to /.test(t) || t.toLowerCase().indexOf(wide) >= 0 || /M\0e\0s\0s\0a\0g\0e\0 \0r\0e\0c\0o\0r\0d\0 /.test(t); }
    if (has(text)) return Promise.resolve(true);
    var packed = [], find = /\/ObjStm\b/g, m;
    while ((m = find.exec(text)) && packed.length < 400) {
      var from = text.indexOf('stream', m.index), to = text.indexOf('endstream', from);
      if (from < 0 || to < 0) break;
      from += text.charAt(from + 6) === '\r' ? 8 : 7;
      packed.push(bytes.subarray(from, to));
    }
    // The details are among the last things written.
    return packed.reverse().reduce(function (known, part) {
      return known.then(function (yes) { return yes || unpack(trimEnd(part), 4 * 1024 * 1024).then(function (out) { return !!out && has(latin(out)); }); });
    }, Promise.resolve(false));
  }
  function trimEnd(part) { var n = part.length; while (n && (part[n - 1] === 10 || part[n - 1] === 13)) n--; return part.subarray(0, n); }

  /**
   * What a file is: { result: 'unchanged', statement, data, timeZone }, or { result } of 'changed' (a seal, but
   * not this file's, or not ours), 'no-seal' (a record without one) or 'not-a-record'.
   * `keys`: { id: { x, y } }, every public key we've ever signed with.
   */
  function check(bytes, keys) {
    var changed = { result: 'changed' };
    if (latin(bytes.subarray(0, 1024)).indexOf('%PDF-') < 0) return Promise.resolve({ result: 'not-a-record' });
    var tail = latin(bytes.subarray(Math.max(0, bytes.length - 1100)));
    var m = /\n%SealedRecordData 1 (\d{1,9}) (\d{1,9}) ([A-Za-z0-9_+\-\/]{1,64})\n%SealedRecordSeal 1 ([A-Za-z0-9_-]+)\.([A-Za-z0-9_-]+)\n$/.exec(tail);
    if (!m) {
      var all = latin(bytes);
      // Any trace of a seal: it was there, and the file has been changed or added to since.
      if (all.indexOf(SEAL) >= 0 || all.indexOf(DATA) >= 0) return Promise.resolve(changed);
      return titled(bytes).then(function (yes) { return { result: yes ? 'no-seal' : 'not-a-record' }; });
    }
    var text = fromBase64url(m[4]), signature = fromBase64url(m[5]), statement = text && parse(text);
    if (!statement || !signature || signature.length !== 64 || !smallS(signature)) return Promise.resolve(changed);
    var key = Object.prototype.hasOwnProperty.call(keys, statement.key) ? keys[statement.key] : null;
    if (!key || statement.v !== 1 || statement.kind !== 'messages') return Promise.resolve(changed);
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
  /** "Ana", "Parent B", or "Former member" for a parent who left (and for an earlier co-parent). */
  function nameOf(data, side) {
    var p = data.parents.filter(function (x) { return x.side === side; })[0];
    return !p || p.left ? 'Former member' : p.name || 'Parent ' + side;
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
    var place = zone.indexOf('/') > 0 && !/^Etc\//.test(zone) ? zone.split('/').pop().replace(/_/g, ' ') + ' time (' + zone + ')' : zone.replace(/^Etc\//, '');
    return { day: day, date: date, time: time, stamp: function (at) { return day(at) + ', ' + time(at); }, zone: place };
  }
  function money(data, cents) { return (data.currency ? data.currency + ' ' : '') + (cents / 100).toFixed(2); }
  /** A plain day such as 2026-12-01, which has no time zone. */
  function plainDay(day) { return new Intl.DateTimeFormat('en-GB', { timeZone: 'UTC', day: 'numeric', month: 'short', year: 'numeric' }).format(new Date(day + 'T00:00:00Z')); }
  var DECIDED = { approved: 'Approved a recurring expense', declined: 'Declined a recurring expense', withdrawn: 'Withdrew a recurring expense', stopped: 'Stopped a recurring expense', skipped: 'Skipped a recurring payment', brought_back: 'Brought back a recurring payment' };
  /** A message's words; for a line about a recurring expense, the facts it's made of. */
  function wordsOf(data, m) {
    if (m.kind === 'text') return m.text || '';
    var r = m.rule, what = r ? ': ' + r.what + ', ' + money(data, r.cents) + (r.every === 'weekly' ? ' every week' : ' every month') + ', ' + plainDay(r.first) + ' to ' + plainDay(r.until) : '';
    if (m.kind === 'recurring_card') return 'Proposed a recurring expense' + what + '.';
    var text = (DECIDED[m.decision] || 'Changed a recurring expense');
    if (m.decision === 'skipped' || m.decision === 'brought_back') return text + (/^\d{4}-\d\d-\d\d$/.test(m.text || '') ? ' due ' + plainDay(m.text) : '') + (r ? ': ' + r.what + ', ' + money(data, r.cents) : '') + '.';
    return text + what + '.' + (m.decision === 'declined' && m.text ? ' Reason: ' + m.text : '');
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
    var parents = data.parents.map(function (p) { return nameOf(data, p.side) + (p.left ? ' (left ' + when.date(p.left) + ')' : ''); });
    lines.push((parents.length === 1 ? 'Parent: ' : 'Parents: ') + parents.join(' and '));
    // `to` is the moment after the last day.
    var last = data.to && Date.parse(data.to) < Date.parse(data.asOf) ? new Date(Date.parse(data.to) - 1).toISOString() : data.asOf;
    lines.push(data.from ? 'Messages from ' + when.date(data.from) + ' to ' + when.date(last) : 'All messages up to ' + when.date(last));
    lines.push('Saved by ' + nameOf(data, data.savedBy) + ', as our server had it on ' + when.stamp(data.asOf));
    lines.push('Times are ' + when.zone + ': when our server received each message.');
    if (data.block) {
      var other = data.block.by === 'A' ? 'B' : 'A';
      lines.push(data.block.included
        ? nameOf(data, other) + '’s messages sent after ' + when.stamp(data.block.since) + ' were hidden in the app by ' + nameOf(data, data.block.by) + '’s block. They’re included here, marked “Hidden by the block”.'
        : 'Not everything is here: ' + nameOf(data, other) + '’s messages sent after ' + when.stamp(data.block.since) + ' were left out, because ' + nameOf(data, data.block.by) + ' blocked them in the app.');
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
    part.appendChild(el('p', 'Go by this list. If a page of the PDF says something different, this is what our server had.'));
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
    'no-seal': ['No seal in this record', [
      'It looks like an Evenstep message record, but it has no seal, so we can’t tell if it’s been changed.',
      'Records saved before sealing began don’t have one, and neither does a record saved when our server couldn’t be reached. A seal can also go missing if the file is edited, or if another app saves it again.',
      'A parent can save the record again in the app to get a sealed one.']],
    'not-a-record': ['Not an Evenstep message record', [
      'We can’t find a seal in this file, or anything else that says it’s a message record from Evenstep. So we can’t tell you anything about it.',
      'Only message records are sealed for now, not calendar records or expense reports. If this is meant to be a message record, ask for the original PDF.']],
    unread: ['We couldn’t read that file', ['Please try again. If it’s in an online drive, download it to this device first.']]
  };

  function run(file) {
    var mine = ++turn;
    said.textContent = 'Checking ' + file.name + '…';
    out.textContent = '';
    // Room for a slow phone to draw the line above before the work starts.
    new Promise(function (go) { setTimeout(go, 30); })
      .then(function () { return new Response(file).arrayBuffer(); })
      .then(function (buffer) { return check(new Uint8Array(buffer), keys); })
      .then(function (got) {
        if (mine !== turn) return;
        said.textContent = 'Checked: ' + file.name;
        if (got.result !== 'unchanged') { show('no', SAY[got.result][0], SAY[got.result][1]); return; }
        var when = clock(got.timeZone);
        show('yes', 'Unchanged since it was sealed', [
          'Our server sealed it on ' + when.date(got.statement.sealed) + ' at ' + when.time(got.statement.sealed) + ', ' + when.zone + '.',
          'This is exactly that file, and not one part of it is different.',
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
