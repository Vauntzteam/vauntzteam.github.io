"""The page that checks a sealed message record (founder's go, 27 Dec 2026): /check/.

build.py calls body(). The words are plain HTML, so the page says what it does without the script;
src/assets/js/record-check.js does the checking in the visitor's browser.

The address is printed under every page of every sealed PDF: keep /check/ working for good, also after
a move to another domain.
"""
import html
import json

PATH = "/check/"
TITLE = "Check a Message Record from Evenstep"
H1 = "Check a message record"
DESC = "Check that a sealed message record saved from Evenstep hasn't been changed since. It's free, with no sign-up, and the file never leaves your device."
LEDE = "Choose the PDF you were given to see if it's been changed since it was saved, and what our server's copy says."

# Every public key our server has ever sealed with, the newest first. The private halves live only in
# Supabase's Edge Function secrets. NEVER take one out: the records it sealed would stop passing.
# `id` is worked out from x and y (the function does the same); check.test.cjs checks that it fits.
KEYS = [
    {"id": "iwzkR1s7", "x": "BnohbRq_S9axbNko9mvI3T5MMqMdrhDLDr64DJhiB08", "y": "eODayDM0Osk9t7ALJRfVPC40n1XwTWrM_Wz2qtbuSNI", "from": "27 December 2026"},
]

# A page rule the browser itself keeps: only our own script and styles, and no requests anywhere, so a
# file chosen here has no way out.
CSP = "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'none'; form-action 'none'; base-uri 'none'"


def body(email):
    keys = json.dumps({k["id"]: {"x": k["x"], "y": k["y"]} for k in KEYS})
    rows = "".join(f'<li><strong>{html.escape(k["id"])}</strong>, used from {html.escape(k["from"])}. x: <span class="ck-key">{k["x"]}</span>, y: <span class="ck-key">{k["y"]}</span></li>' for k in KEYS)
    return f"""<h1>{H1}</h1>
<p class="lede">{LEDE}</p>
<noscript><p class="notice">The check runs in your browser and needs JavaScript, which is off here.</p></noscript>
<div id="ck-box" class="ck-box">
<input type="file" id="ck-file" accept="application/pdf,.pdf" aria-describedby="ck-safe">
<label for="ck-file" class="btn">Choose the PDF</label>
<p class="ck-drop">or drop it here</p>
<p id="ck-safe" class="meta">The file never leaves your device. It's checked in your browser, and nothing is sent to us.</p>
</div>
<p id="ck-old" class="notice" hidden>This browser is too old to run the check. Please update it, or open this page on another phone or computer.</p>
<p id="ck-said" class="ck-said" role="status"></p>
<div id="ck-out" class="doc"></div>
<div class="doc">
<h2>What the check tells you</h2>
<ul>
<li>If the file is exactly the one our server sealed when a parent saved it.</li>
<li>What our server's own copy of the messages said at that moment: who sent each one, when it reached us, when it was viewed, and its words.</li>
</ul>
<h2>What it can't tell you</h2>
<ul>
<li>If the PDF's pages match our copy. Our server never sees the pages, so go by the list shown here, not by the pages.</li>
<li>Who was holding the phone when a message was written or viewed.</li>
<li>If what a message says is true.</li>
<li>What was said anywhere else, such as in calls or other apps.</li>
</ul>
<h2>How a record is sealed</h2>
<p>Messages in Evenstep, a co-parenting app, can't be edited or deleted. When a parent saves them as a PDF, the phone works out a fingerprint of the file: a short code that changes if anything in the file does. Our server reads the same messages in its own copy, and only if they match does it sign the fingerprint. That signature is the seal. We don't receive the PDF, and we keep nothing about the record.</p>
<p>Either parent can save the same messages from the app to compare.</p>
<h2>Common questions</h2>
<h3>It says it's not the same file, but nobody edited it</h3>
<p>Printing to PDF, signing, highlighting or "save a copy" in another app all change the file. So can sending it through an app that shrinks documents. Ask for the original, sent as a file.</p>
<h3>Can I check a calendar record or an expense report?</h3>
<p>Not yet. This page only checks message records for now. To compare, either parent can save the same calendar record, or an expense report, from the app. An expense report can differ if expenses have changed since.</p>
<h3>Can I check a printout or a screenshot?</h3>
<p>No, only the PDF itself. Ask the parent who saved it to send you the file.</p>
<h3>Who can see that I checked it?</h3>
<p>Nobody. Neither parent is told, and we aren't either. Our website host keeps ordinary visit logs, as our <a href="/privacy/">Privacy Policy</a> says, but they show only that the page was opened.</p>
<details class="toc ck-tech"><summary>For technical readers</summary>
<p>The last line of the file is a statement (base64url JSON) and its ECDSA P-256 signature over SHA-256. The statement holds the SHA-256 of every byte before that line, the SHA-256 of the messages attached inside the PDF (message-record.json), how many there are, when it was sealed, and the key's ID. Our public keys, for checking it yourself:</p>
<ul>{rows}</ul>
</details>
<h2>Questions</h2>
<p>Read our <a href="/support/">support page</a>, or email <a href="mailto:{email}">{email}</a>.</p>
</div>
<script type="application/json" id="ck-keys">{keys}</script>"""
