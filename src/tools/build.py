#!/usr/bin/env python3
"""Build the Evenstep website. Sources live in src/; the built pages go to the repo root,
which GitHub Pages serves from the main branch.

Edit the Markdown in src/content/, update UPDATED and VERSION below, then run:
    python3 src/tools/build.py
"""
import datetime as dt, html, re, shutil
from pathlib import Path
from urllib.parse import quote
import markdown
import check
import guides
import holidays
import maker

ROOT = Path(__file__).resolve().parent.parent          # src/
OUT = ROOT.parent                                       # repo root (published)
GENERATED = ["index.html", "404.html", "favicon.svg", "apple-touch-icon.png", ".nojekyll", "assets", "calm",
             "custody-schedules", "holiday-custody-schedule", "custody-calendar-template", "custody-calendar-maker", "split-child-expenses", "check", "robots.txt", "sitemap.xml", "sitemap-pages.xml"]
# The site's address, for canonical links, the sitemap and link previews. If the site moves to its own
# domain, change it here (GitHub Pages then redirects the old github.io addresses to the new domain).
SITE = "https://vauntzteam.github.io"
# Google Search Console's ownership checks (founder: 16 Dec 2026, and 18 Dec 2026 at launch). They must
# stay on the home page: if one is removed, Google stops treating the site as that account's. Bing
# imports the site from Google.
GOOGLE_SITE_VERIFICATION = ("PEbtTO22dkvfjpc0MqFcr5HcS_CujHuIbpJ5eU4Lwbk", "DxuJ-Ol5HqXVv5byQNg36wNTMsm5OgdzZrQZqq25lu0")
UPDATED = "22 October 2026"
VERSION = "1.0 (pre-launch)"
# Paste the Google Form link here once the founder has made it (Instagram playbook section 6).
# While it's empty, the /calm/ page asks people to email instead, so nothing broken is ever shown.
EARLY_ACCESS_URL = "https://forms.gle/FTUVDpLibvoAQpgg6"
EMAIL = "vauntz.team@gmail.com"
# The public app on Google Play (founder, 14 Dec 2026: production access granted). Merge this at
# go-live, once Google has published the app, so the link never opens an empty Play page.
PLAY_URL = "https://play.google.com/store/apps/details?id=com.evenstep.app"
# Proves to Pinterest that the site is ours (claimed 22 Dec 2026 from the Evenstep Pinterest account). It's a
# public code, not a secret: it loads nothing and tracks no one. Pinterest checks it again, so it stays.
PINTEREST_CLAIM = "3b8e79f9e5a03e42d73f91dd5a3579f9"


def play_url(page, spot="website"):
    """The Play link for one page, with a fixed label naming the page it's on (founder, 22 Dec 2026), so
    Play Console can count visits by page. The label is the same for every visitor and says nothing
    about them; the site still has no analytics or cookies. spot says which link on the page it is: "website-top"
    for the note near the top (27 Dec 2026), "website" for every other one, so Play Console can compare them."""
    label = "home" if page == "home" else page.strip("/").replace("/", "-")
    return f"{PLAY_URL}&referrer=" + quote(f"utm_source={spot}&utm_medium=referral&utm_campaign={label}", safe="")

PLAY_TOP = "{play-top}"  # the note's link; shell() swaps it for play_url(page, "website-top")

# The "e" of the app icon (Evenstep repo, docs/icon-handoff/evenstep-e/mark-light.svg; founder,
# 7 Nov 2026): navy on the left, coral on the right, each with a soft shade. One copy of its parts,
# for the header logo and the favicon.
E_DEFS = ('<clipPath id="ec"><circle cx="512" cy="512" r="330"/></clipPath>'
          '<clipPath id="eL"><rect x="-300" y="-300" width="793.75" height="1624"/></clipPath>'
          '<clipPath id="eR"><rect x="493.75" y="-300" width="830.25" height="1624"/></clipPath>'
          '<linearGradient id="gl" gradientUnits="userSpaceOnUse" x1="0" y1="182" x2="0" y2="842">'
          '<stop offset="0" stop-color="#45488c"/><stop offset=".55" stop-color="#2f315f"/><stop offset="1" stop-color="#242549"/></linearGradient>'
          '<linearGradient id="gr" gradientUnits="userSpaceOnUse" x1="0" y1="182" x2="0" y2="842">'
          '<stop offset="0" stop-color="#e9787a"/><stop offset=".55" stop-color="#df6670"/><stop offset="1" stop-color="#cf5664"/></linearGradient>')


def e_half(clip, shade):
    return (f'<g clip-path="url(#{clip})">'
            f'<path d="M257 512A255 255 0 0 0 404.23 743.11A255 255 0 0 0 675.91 707.34" fill="none" stroke="url(#{shade})" stroke-width="150" stroke-linecap="round"/>'
            f'<path d="M257 512A255 255 0 0 1 512 257A255 255 0 0 1 767 512" fill="none" stroke="url(#{shade})" stroke-width="150"/>'
            f'<rect x="182" y="451" width="660" height="122" fill="url(#{shade})" clip-path="url(#ec)"/></g>')


E_SHAPE = f'<g transform="translate(6.9 3.25)">{e_half("eL", "gl")}{e_half("eR", "gr")}</g>'
LOGO = f'<svg viewBox="170 170 684 684" aria-hidden="true"><defs>{E_DEFS}</defs>{E_SHAPE}</svg>'


LAUNCH = "27 November 2026"
PAGES = {
    "privacy": dict(
        title="Privacy Policy", h1="Privacy Policy", toc=True, legal=True,
        version="1.19", updated="27 December 2026",
        history=[("1.19", "27 December 2026", "corrections. We no longer say \"no analytics\", because we do see basic counts, such as how many families use the app or have Plus, and in which countries. And RevenueCat's record belongs to the whole family, so it stays as long as the family's shared records, even if one parent deletes their account; it also starts a separate record when a phone signs out. Nothing new is collected (summary and sections 4, 5, 9, 11 and 12)."),
                 ("1.18", "27 December 2026", "a correction: RevenueCat, which runs our subscriptions, keeps the country one of your family's phones last connected from, and a few details about that phone. This policy didn't say so before. Nothing new is collected (sections 4 and 9)."),
                 ("1.17", "27 December 2026", "message records can now be sealed (from app version 0.5.2): as you save one, our server receives two fingerprints of it, its dates and whether it includes messages your block hides, but never the PDF. It checks them against its own copy, seals the record and keeps nothing, though our security logs may show the request and the dates it covered. The PDF also holds its messages as a small data file, and anyone you give it to can check it on our website, in their own browser (sections 4, 5, 11 and 16)."),
                 ("1.16", "18 December 2026", "Section 9's list is corrected: sign-in emails are sent through our Gmail (Google), not Resend, so Resend is no longer listed."),
                 ("1.15", "18 December 2026", "Evenstep is now on Google Play for Android, outside the EU, EEA and UK, so the note at the top no longer says it's in testing. The app may ask you to rate it, and keeps on your phone only what it needs to decide when (sections 4 and 9); it reads your phone's 12- or 24-hour clock setting to show times (section 4); and if a message you send may mean you're thinking of harming yourself, it shows you a helpline, on your phone only (sections 4 and 8)."),
                 ("1.14 (pre-launch)", "14 December 2026", "a family whose plan has been over for 30 days or more can be offered, once, a discount to come back to Plus. We keep whether and when your family came back (which uses up the offer) and when its plan had ended, and which parents were sent the one alert about it. That alert has its own switch, Offers, on Android only and off until you turn it on; iPhones don't get it (sections 4, 5, 9, 11, 12 and 13)."),
                 ("1.13 (pre-launch)", "9 December 2026", "Settings → Records you saved now also lists the expense reports you save, and keeps each file's name, folder and location on your phone, on your phone only, so you can open, share or delete the file from the app. To open or share a file, the app makes a copy in its own temporary storage on your phone, deleted when you sign out (sections 4, 12 and 16)."),
                 ("1.12 (pre-launch)", "4 December 2026", "event reminders: each parent's phones can get a reminder at about 6 pm the day before calendar events, saying only how many there are (not weekly ones). Each phone's alert settings now include Event reminders, and your saved time zone sets when the reminder comes (sections 4, 5 and 9)."),
                 ("1.11 (pre-launch)", "4 December 2026", "an expense can have a date to pay by, and the parent who owes can mark an expense or the balance as paid. We keep that mark: who made it, when, the amount, which expenses it covers, and whether and when it was taken back. Expense reports show both (sections 4, 11, 12 and 16)."),
                 ("1.10 (pre-launch)", "3 December 2026", "calendar records: you can save the calendar's history as a PDF on your phone, and what one holds (sections 4, 12 and 16); Calm view, an optional setting kept on your phone, uses the on-phone tone check to fold a message that may be upsetting, and a folded message still counts as viewed (sections 4 and 8); the log of changes is kept in full, not just the last 300 changes (section 4); your public holidays choice stays on your phone, and the phone's language and time zone also pick the public holidays first shown and suggest the family's currency (section 4)."),
                 ("1.9 (pre-launch)", "2 December 2026", "a swap, holiday, schedule change or message can now ask for an answer by a time. We keep that time, which question a message answers, and who answered a question, when and how. We also keep a short record of which items already had their one reminder alert, for 14 days (sections 4, 5, 11 and 12)."),
                 ("1.8 (pre-launch)", "27 November 2026", "this whole policy now applies, from 27 November 2026, including to testers (the effective date and the note at the top)."),
                 ("1.7 (pre-launch)", "27 November 2026", "people in the European Economic Area and the United Kingdom can join our closed tests as testers, and this policy covers their data in the same way; Evenstep still isn't offered to the public there (sections 2 and 5)."),
                 ("1.6 (pre-launch)", "20 November 2026", "message records: you can save your messages as a PDF on your phone; what one holds, and that a parent who blocked may include the messages their block hides (sections 4 and 16); the list of records you saved stays on your phone, and deleting your account in the app deletes it (sections 4 and 12); security logs show which requests were made (section 4); the app has no backup file, backup reminder or date-format setting, so that wording now names expense reports and message records and the Appearance setting (sections 4, 12 and 16)."),
                 ("1.5 (pre-launch)", "20 November 2026", "a message, expense or recurring expense you save when the app can't reach us is kept on your phone until it's sent (section 4)."),
                 ("1.4 (pre-launch)", "6 November 2026", "phone alerts: which alerts a phone gets is stored with its notification token, what an alert says and how long alert records are kept (sections 4, 9 and 11); your name and time zone are stored with your account (section 4); deleting your account also deletes your profile and blocks, and withdraws your open requests (section 12)."),
                 ("1.3 (pre-launch)", "6 November 2026", "added blocking a co-parent's messages, and what a message report includes (sections 4 and 11)."),
                 ("1.2 (pre-launch)", "4 November 2026", "receipt photos are deleted about 3 months after they're added, and photos not attached to anything within 2 days (sections 4, 11 and 12)."),
                 ("1.1 (pre-launch)", "23 October 2026", "added the early-access list (sections 3, 4, 5, 9, 11 and 13)."),
                 ("1.0 (pre-launch)", "22 October 2026", "first published.")],
        desc="How Evenstep, the co-parenting app, collects, uses and protects your data.",
        notice="<strong>Evenstep is on Google Play for Android, outside the EU, EEA and UK.</strong> iPhone is coming soon. "
               "This whole policy has applied since 27 November 2026, including to testers."),
    "terms": dict(
        title="Terms of Use", h1="Terms of Use", toc=True, legal=True,
        version="1.7", updated="18 December 2026",
        history=[("1.7", "18 December 2026", "Evenstep is now on Google Play for Android, outside the EU, EEA and UK, so the note at the top no longer says it's in testing. Nothing else changed."),
                 ("1.6 (pre-launch)", "14 December 2026", "we may offer a family a one-time discount to come back to Plus, once; coming back another way first uses it up. Before you buy, the app shows its price, how long it lasts and the price after. A plan with an offer has no free trial (section 4)."),
                 ("1.5 (pre-launch)", "4 December 2026", "alerts and reminders can arrive late or not at all, so don't rely on them alone: check the app (section 3)."),
                 ("1.4 (pre-launch)", "3 December 2026", "Calm view only folds messages on your own screen, may get it wrong, and a folded message still counts as viewed (section 3); if a subscription ends, you can also still save calendar records (section 4)."),
                 ("1.3 (pre-launch)", "27 November 2026", "these Terms now apply, from 27 November 2026, including to testers (the effective date and the note at the top)."),
                 ("1.2 (pre-launch)", "27 November 2026", "the US price of Evenstep Plus is now US$4.99 a month or US$38.99 a year (section 4)."),
                 ("1.1 (pre-launch)", "21 November 2026", "if a subscription ends, you can still see everything and save expense reports and message records; the app has no backup file (section 4)."),
                 ("1.0 (pre-launch)", "22 October 2026", "first published.")],
        desc="The terms for using Evenstep and the Evenstep Plus subscription.",
        notice="<strong>Evenstep is on Google Play for Android, outside the EU, EEA and UK.</strong> iPhone is coming soon. "
               "These Terms have applied since 27 November 2026, including to testers."),
    "support": dict(
        title="Support", h1="Support", toc=False, legal=False,
        desc="Get help with Evenstep: subscriptions, refunds, records and your account.",
        notice="<strong>Evenstep is on Google Play for Android, outside the EU, EEA and UK.</strong> iPhone is coming soon. You can email us with any question."),
    "delete-account": dict(
        title="Delete your account", h1="Delete your Evenstep account", toc=False, legal=False,
        desc="How to delete your Evenstep account, with or without the app, and what is deleted or kept."),
}
# Privacy and Terms are in every page's footer (and linked straight from the app and Google Play).
NAV = [("custody-calendar-maker", "Calendar maker"), ("custody-schedules", "Schedules"), ("support", "Support")]
# The free guides (16 Dec 2026): in the footer of every page and on the home page.
GUIDES = [("custody-calendar-maker", "Custody calendar maker"), ("custody-schedules", "Custody schedules"),
          ("holiday-custody-schedule", f"{guides.CAL_YEAR} holiday schedule"), ("custody-calendar-template", "Printable custody calendars"),
          ("split-child-expenses", "Splitting child expenses"), ("calm", "Calm texts for co-parents")]
FOOT = [("support", "Support"), ("check", "Check a record"), ("privacy", "Privacy Policy"), ("terms", "Terms of Use"), ("delete-account", "Delete your account")]
CHANGES = f"\n\n## Changes\n\n- **Version {VERSION}, {UPDATED}:** first published.\n"


def slug(value, sep):
    s = re.sub(r"[^\w\s-]", "", value).strip().lower()
    return re.sub(r"[\s_]+", sep, s)


def tables(h):
    """Give every cell its column name (for stacked phone layout) and make the first cell a row header."""
    def one(m):
        t = m.group(0)
        heads = [re.sub("<[^>]+>", "", x).strip() for x in re.findall(r"<th[^>]*>(.*?)</th>", t.split("</thead>")[0], re.S)]
        head, body = t.split("</thead>", 1)

        def row(rm):
            cells = re.findall(r"<td[^>]*>(.*?)</td>", rm.group(0), re.S)
            out = []
            for i, c in enumerate(cells):
                if i == 0:
                    out.append(f'<th scope="row">{c}</th>')
                else:
                    lab = html.escape(heads[i] if i < len(heads) else "", quote=True)
                    out.append(f'<td data-label="{lab}">{c}</td>')
            return "<tr>" + "".join(out) + "</tr>"

        body = re.sub(r"<tr>.*?</tr>", row, body, flags=re.S)
        return '<div class="tbl">' + head + "</thead>" + body + "</div>"

    return re.sub(r"<table>.*?</table>", one, h, flags=re.S)


def links(h, page):
    h = h.replace(EMAIL, f'<a href="mailto:{EMAIL}">{EMAIL}</a>')
    if page == "delete-account":  # step 1 pre-fills the subject line
        h = h.replace(f'<strong><a href="mailto:{EMAIL}">{EMAIL}</a></strong>',
                      f'<strong><a href="mailto:{EMAIL}?subject=Delete%20my%20account">{EMAIL}</a></strong>', 1)
    return h


MONTHS = "|".join(dt.date(2000, m, 1).strftime("%B") for m in range(1, 13)) + "|" + "|".join(dt.date(2000, m, 1).strftime("%b") for m in range(1, 13))


def shell(page, title, desc, body, path=None, full=None, og="evenstep", kind="website", script=None, csp=None):
    """One page. page: its nav key; path: its address ("/" for home, None for the 404 page, which has no canonical)."""
    cur = lambda k: ' aria-current="page"' if page == k else ' aria-current="true"' if page.startswith(k + "/") else ""
    nav = "".join(f'<li><a href="/{k}/"{cur(k)}>{v}</a></li>' for k, v in NAV)
    foot = "".join(f'<li><a href="/{k}/">{v}</a></li>' for k, v in FOOT)
    gfoot = "".join(f'<li><a href="/{k}/">{v}</a></li>' for k, v in GUIDES)
    full = full or (f"{title} – Evenstep" if page != "home" else HOME_TITLE)
    e = lambda x: html.escape(x, quote=True)
    body = body.replace(f'href="{PLAY_URL}"', f'href="{e(play_url(page))}"').replace(PLAY_TOP, e(play_url(page, "website-top")))
    # "3-4-4-3" stays on one line, and in the guides so do "6 pm" and "May 9" (outside tags only, so links and addresses aren't touched).
    def tidy(t):
        if kind == "article":
            t = re.sub(r"(?<=\d) (?=[ap]m\b)", "\u00a0", t)
            t = re.sub(rf"\b({MONTHS}) (?=\d{{1,2}}\b)", "\\1\u00a0", t)
        return re.sub(r"\b\d(?:-\d){2,3}\b", r'<span class="nb">\g<0></span>', t)
    body = "".join(t if t.startswith("<") else tidy(t) for t in re.split(r"(<[^>]+>)", body))
    seo = ""
    if path:
        url = SITE + path
        seo = (f'<link rel="canonical" href="{url}">\n'
               f'<meta property="og:type" content="{kind}">\n<meta property="og:site_name" content="Evenstep">\n'
               f'<meta property="og:title" content="{e(full)}">\n<meta property="og:description" content="{e(desc)}">\n'
               f'<meta property="og:url" content="{url}">\n<meta property="og:image" content="{SITE}/assets/og/{og}.png">\n'
               f'<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n'
               f'<meta property="og:image:alt" content="{e(title if page != "home" else full)}, from Evenstep">\n'
               f'<meta name="twitter:card" content="summary_large_image">\n<meta name="twitter:image:alt" content="{e(title if page != "home" else full)}, from Evenstep">\n')
    verify = "".join(f'<meta name="google-site-verification" content="{code}">\n' for code in GOOGLE_SITE_VERIFICATION) + f'<meta name="p:domain_verify" content="{PINTEREST_CLAIM}">\n' if page == "home" else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
{f'<meta http-equiv="Content-Security-Policy" content="{csp}">' + chr(10) if csp else ""}<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(full)}</title>
<meta name="description" content="{e(desc)}">
{seo}{verify}<meta name="color-scheme" content="light">
<meta name="theme-color" content="#fbeee6">
<meta name="referrer" content="no-referrer">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="stylesheet" href="/assets/style.css">
{f'<script defer src="/assets/js/{script}"></script>' + chr(10) if script else ""}</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<div class="wrap">
<header class="top">
<a class="brand" href="/" aria-label="Evenstep home">{LOGO}<span>Evenstep</span></a>
<nav aria-label="Site"><ul class="nav">{nav}</ul></nav>
</header>
<main id="main">
{body}
</main>
<footer class="foot">
<nav aria-label="Free guides"><p class="fh">Free guides</p><ul>{gfoot}</ul></nav>
<nav aria-label="Help and policies"><p class="fh">Help and policies</p><ul>{foot}</ul></nav>
<p>Evenstep is made by Wong Shou Hong, an individual developer in Singapore.</p>
<p>Email: <a href="mailto:{EMAIL}">{EMAIL}</a></p>
</footer>
</div>
</body>
</html>
"""


def legal_page(key, cfg):
    src = (ROOT / "content" / f"{key}.md").read_text(encoding="utf-8")
    if cfg["legal"]:
        if cfg.get("history"):  # a page with its own version history
            src += "\n\n## Changes\n\n" + "".join(f"- **Version {v}, {d}:** {t}\n" for v, d, t in cfg["history"])
        else:
            src += CHANGES
    md = markdown.Markdown(extensions=["tables", "sane_lists", "toc"],
                           extension_configs={"toc": {"slugify": slug, "toc_depth": "2"}})
    h = md.convert(src)
    h = links(tables(h), key)
    parts = [f"<h1>{cfg['h1']}</h1>"]
    if cfg["legal"]:
        parts.append(f'<p class="meta">Effective: {LAUNCH}<br>Last updated: {cfg.get("updated", UPDATED)}<br>Version {cfg.get("version", VERSION)}</p>')
    if cfg.get("notice"):  # top-of-page notes (go-live wording since 18 Dec 2026)
        parts.append(f'<div class="notice" role="note"><p>{cfg["notice"]}</p></div>')
    if cfg["toc"]:
        items = "".join(f'<li><a href="#{t["id"]}">{html.escape(t["name"])}</a></li>' for t in md.toc_tokens)
        parts.append(f'<details class="toc"><summary>Jump to a section</summary><ul>{items}</ul></details>')
    parts.append(f'<div class="doc">{h}</div>')
    return shell(key, cfg["title"], cfg["desc"], "\n".join(parts), path=f"/{key}/")


SCENE = """<svg class="scene" viewBox="0 0 320 150" role="img" aria-label="Two homes, one navy and one coral, joined by a path under the hills">
<path class="m1" d="M-10 98C50 72 110 74 170 92S280 82 330 94V150H-10z"/>
<path class="m2" d="M-10 116C50 100 120 102 170 114S270 108 330 116V150H-10z"/>
<path class="tr" d="M14 124h20L24 98zM16 110h16L24 84z"/>
<path class="tr" d="M296 126h16L304 105zM297.6 114.8h12.8L304 93.8z"/>
<path class="pth" d="M80 124C130 136 200 136 248 124"/>
<path class="wl" d="M44 118V80h56v38z"/><path class="rf rn" d="M36 82L72 46 108 82z"/>
<rect class="rn" x="66" y="94" width="12" height="24" rx="3"/><rect class="wn" x="50" y="90" width="10" height="10" rx="2"/>
<path class="wl" d="M226 118V80h56v38z"/><path class="rf rc" d="M218 82L254 46 290 82z"/>
<rect class="rc" x="248" y="94" width="12" height="24" rx="3"/><rect class="wn" x="266" y="90" width="10" height="10" rx="2"/>
<path class="tr" d="M-10 142C60 132 130 138 190 142S290 136 330 142V150H-10z"/>
</svg>"""

HOME = f"""<section class="hero">
<h1>One calm place for two homes.</h1>
<p class="lede">Evenstep is a co-parenting app for separated parents. You share one custody calendar, agree on expenses, and keep a clear record of what was said.</p>
<p><strong>Now on Google Play for Android</strong> (outside the EU, EEA and UK). iPhone coming soon.</p>
<p class="cta"><a class="btn" href="{PLAY_URL}">Get it on Google Play</a></p>
{SCENE}
</section>
<div class="doc">
<h2>A co-parenting app with a shared custody calendar</h2>
<ul>
<li><strong>Custody calendar.</strong> See who has the children each day, plan holidays and ask for swaps that the other parent approves.</li>
<li><strong>Shared expenses.</strong> Log costs with a receipt photo. The other parent approves each one, and you can make Excel or PDF reports.</li>
<li><strong>Messages you can rely on.</strong> Every message is time-stamped and can't be edited or deleted. A tone check on your phone helps you keep it calm.</li>
<li><strong>To-dos and private notes.</strong> Share what needs doing, and keep private notes your co-parent never sees.</li>
</ul>
<p>One Evenstep Plus subscription covers both parents, with a 7-day free trial.</p>
<p><a href="{PLAY_URL}">Get Evenstep on Google Play</a>.</p>
<h2>Free guides for co-parents</h2>
<ul>
<li><a href="/custody-calendar-maker/">Custody calendar maker</a>: your schedule, dates and names on one printed page.</li>
<li><a href="/custody-schedules/">Custody schedules explained</a>: 2-2-3, 2-2-5-5, 3-4-4-3, week-on, week-off and every other weekend, each with an example calendar.</li>
<li><a href="/holiday-custody-schedule/">2027 holiday custody schedule</a>: Christmas, Thanksgiving, Mother's Day, Father's Day and summer, with a one-page planner to print.</li>
<li><a href="/custody-calendar-template/">Free printable 2027 custody calendars</a>, with your pattern filled in, or blank.</li>
<li><a href="/split-child-expenses/">How to split child expenses</a>, with a split table and a simple agreement to copy.</li>
<li><a href="/calm/">12 calm texts to copy-paste</a> for pickups, swaps, costs and check-ins.</li>
</ul>
<h2>Questions</h2>
<p>Read our <a href="/support/">support page</a>, or email <a href="mailto:{EMAIL}">{EMAIL}</a>.</p>
</div>
<div hidden itemscope itemtype="https://schema.org/WebSite"><meta itemprop="name" content="Evenstep"><link itemprop="url" href="{SITE}/"></div>"""
HOME_TITLE = "Evenstep: Co-Parenting App with a Shared Custody Calendar"
HOME_DESC = ("Evenstep is a calm co-parenting app for separated parents: one shared custody calendar, "
             "shared child expenses with approvals, and messages that stay as sent.")

# The free pack that the Instagram CALM DM and the bio link point to. Keep these 12 texts in sync with
# marketing/kit/calmtexts.json in the claude.ai project (they must never repeat a post's slide-9 scripts).
CALM_TEXTS = [
    ("Plans and pickups", [
        ("Swap", "Could we swap Fri and Sun? No pressure."),
        ("Running late", "Running 15 minutes late, sorry. On my way."),
        ("Confirming", "Confirming: kids with me Thu 5pm to Sun 6pm."),
        ("Holidays", "Can we lock in holiday plans this month?")]),
    ("Money and check-ins", [
        ("New cost", "Soccer signup is $80. Split as usual?"),
        ("Paying back", "Sent my half for the dentist. Thanks for booking."),
        ("Gifts", "Want to set a budget for birthday gifts?"),
        ("Health", "[Name] had a mild cough. Medicine last given 6pm.")]),
    ("Keeping it calm", [
        ("School", "Parent-teacher night is Thu 6pm. Together or separately?"),
        ("Thanks", "Thanks for sorting the school form. Appreciated."),
        ("Pause", "I want to reply properly. Can I answer tonight?"),
        ("Got it", "Got it, thanks.")]),
]


def calm_page():
    groups = "".join(
        f"<h2>{html.escape(g)}</h2><ul>" +
        "".join(f"<li><strong>{html.escape(t)}:</strong> “{html.escape(x)}”</li>" for t, x in items) + "</ul>"
        for g, items in CALM_TEXTS)
    return f"""<h1>12 calm texts for co-parents</h1>
<p class="lede">Free, with no sign-up. Press and hold to select a text, then copy it and make it yours. “[Name]” is where your child's name goes.</p>
<div class="doc">
{groups}
<h2>Want all this in one place?</h2>
<p>Evenstep is now on Google Play for Android (outside the EU, EEA and UK): one shared custody calendar, expenses you both approve, and calm messages that stay as sent. iPhone coming soon.</p>
<p><a href="{html.escape(PLAY_URL, quote=True)}"><strong>Get Evenstep on Google Play</strong></a></p>
<p>More free guides: <a href="/custody-schedules/">custody schedule examples</a>, the <a href="/holiday-custody-schedule/">2027 holiday schedule</a>, <a href="/custody-calendar-template/">printable 2027 custody calendars</a> and <a href="/split-child-expenses/">how to split child expenses</a>.</p>
<p class="meta">Made for cooperative co-parenting, and not legal advice. If you don't feel safe with the other parent, please contact local support. In danger? Call 911 or your local emergency number.</p>
</div>"""


NOTFOUND = """<h1>This page doesn't exist.</h1>
<div class="doc"><p>Check the address, or go to the <a href="/">Evenstep home page</a>. Our <a href="/support/">support page</a>, <a href="/privacy/">Privacy Policy</a> and <a href="/terms/">Terms of Use</a> are always there.</p></div>"""


def favicon():
    """The app icon's look: the "e" on its peach tile, a little larger than on the phone so it reads in a browser tab."""
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="112 112 800 800">'
            f'<defs>{E_DEFS}</defs><rect x="112" y="112" width="800" height="800" rx="176" fill="#f8d9c4"/>{E_SHAPE}</svg>')


def touch_icon(path):
    """The app's own iOS icon (Evenstep repo, assets/images/ios-icon.png, made by `npm run icons`), at 180 px."""
    from PIL import Image
    Image.open(ROOT / "assets" / "app-icon-1024.png").convert("RGB").resize((180, 180), Image.LANCZOS).save(path, optimize=True)


# ---------- free guides (16 Dec 2026): custody schedules, printable calendars, child expenses ----------

PLAY_CTA = (f'<p class="cta"><a class="btn" href="{PLAY_URL}">Get Evenstep on Google Play</a></p>'
            '<p class="meta">For Android phones, outside the EU, EEA and UK. iPhone coming soon.</p>')
DISCLAIMER = ('<p class="meta disclaimer">General information, not legal advice. Follow your court order or parenting plan '
              "and the law where you live. If you don't feel safe with the other parent, please contact a local domestic abuse service or helpline. "
              "In danger? Call 911 or your local emergency number.</p>")
PRINT_PATH = "/custody-calendar-template/"


APP_NOTES = {
    "schedule": ("Want your schedule on a shared calendar?", "Set it up once in the Evenstep app, and you both see whose day it is."),
    "summer": ("Want your summer weeks on a shared calendar?", "Add each stretch in the Evenstep app, and your co-parent approves or declines it."),
    "holiday": ("Want your holidays on a shared calendar?", "Add each one in the Evenstep app, and your co-parent approves or declines it."),
    "costs": ("Want one shared list of costs?", "In the Evenstep app, one of you logs a cost and the other approves or declines it."),
}


def app_note(kind):
    """The short note about the app near the top of the pages the Pinterest pins open (founder, 27 Dec 2026).
    It always comes after the page's own button or first answer, never before. iPhones and iPads don't see it
    until the App Store version is out (a CSS rule, no script): then drop that rule and reword the small line."""
    ask, line = APP_NOTES[kind]
    return (f'<section class="appnote noprint" aria-label="About the Evenstep app" data-nosnippet><p><strong>{ask}</strong> {line}</p>'
            f'<p class="an-go"><a class="btn ghost" href="{PLAY_TOP}">Get Evenstep on Google Play</a></p>'
            '<p class="an-s">You\'d both need Android for now. 7-day free trial, then paid. Not in the EU, EEA or UK.</p></section>')


def iso(day):
    return dt.datetime.strptime(day, "%d %B %Y").date().isoformat()


def crumbs(trail):
    """Breadcrumbs, marked up so search results can show them."""
    items = []
    for i, (name, path) in enumerate(trail, 1):
        inner = (f'<a itemprop="item" href="{path}"><span itemprop="name">{html.escape(name)}</span></a>' if path
                 else f'<span itemprop="name" aria-current="page">{html.escape(name)}</span>')
        items.append(f'<li itemprop="itemListElement" itemscope itemtype="https://schema.org/ListItem">{inner}<meta itemprop="position" content="{i}"></li>')
    return f'<nav class="crumbs noprint" aria-label="Breadcrumb"><ol itemscope itemtype="https://schema.org/BreadcrumbList">{"".join(items)}</ol></nav>'


def trail_for(path, names):
    parts = path.strip("/").split("/")
    trail = [("Home", "/")]
    for i in range(1, len(parts) + 1):
        sub = "/" + "/".join(parts[:i]) + "/"
        trail.append((names[sub], None if sub == path else sub))
    return trail


def article(path, names, h1, lede, updated, inner, published=None, cls=""):
    when = iso(updated)
    return f"""<article{f' class="{cls}"' if cls else ""} itemscope itemtype="https://schema.org/Article">
{crumbs(trail_for(path, names))}
<h1 itemprop="headline">{h1}</h1>
<p class="lede" itemprop="description">{lede}</p>
<link itemprop="image" href="{SITE}/assets/og/{path.strip("/").replace("/", "-")}.png">
<p class="meta byline">Updated <time itemprop="dateModified" datetime="{when}">{updated}</time> · By <span itemprop="author" itemscope itemtype="https://schema.org/Organization"><span itemprop="name">Evenstep</span><link itemprop="url" href="{SITE}/"></span><meta itemprop="datePublished" content="{iso(published or updated)}"></p>
{inner}
</article>"""


def printable_link(key):
    name = "blank" if key == "blank" else guides.lname(key)
    own = "" if key == "blank" else f' <a href="{maker.PATH}#s={key}">Or make one with your dates and names</a>'
    return f'<p class="plink"><a href="{PRINT_PATH}{key}/">Free printable {guides.CAL_YEAR} {html.escape(name)} calendar</a>{own}</p>'


def placeholder(m):
    name, *args = m.group(1).split(":")
    if name == "facts":
        return guides.facts(args[0])
    if name == "calendar":
        return guides.example_calendar(args[0], int(args[1]) if len(args) > 1 else 4, args[2] if len(args) > 2 else None)
    if name == "compare":
        return guides.compare_table()
    if name == "play":
        return PLAY_CTA
    if name == "app":
        return app_note(args[0])
    if name == "printable":
        return printable_link(args[0])
    if name == "printables":
        return printable_cards()
    if name == "splits":
        return guides.split_table()
    if name == "planner":
        return (f'<p class="plink"><a href="{holidays.PLANNER_PATH}">Free printable {guides.CAL_YEAR} holiday planner</a> '
                f'<a href="{maker.PATH}">Or see your year on a calendar</a></p>')
    if name == "versus":
        return holidays.versus_table(*args)
    tables_ = dict(weekends=holidays.weekend_lists, dates=holidays.dates_table, plan=holidays.plan_table, pairing=holidays.pairing_table,
                   mothers=holidays.mothers_table, summer=holidays.summer_table, gaps=holidays.gaps_table)
    if name in tables_:
        return tables_[name]()
    raise ValueError(f"unknown placeholder {m.group(0)}")


def guide_page(path, meta, body, names):
    md = markdown.Markdown(extensions=["tables", "sane_lists", "toc", "fenced_code"],
                           extension_configs={"toc": {"slugify": slug, "toc_depth": "2"}})
    h = links(tables(md.convert(body)), "guide")
    h = re.sub(r"<p>\{\{([^}]+)\}\}</p>", placeholder, h)
    if "{{" in h:
        raise ValueError(f"{path}: a placeholder isn't on a line of its own")
    inner = f'<div class="doc" itemprop="articleBody">{h}\n{DISCLAIMER}</div>'
    return article(path, names, meta["h1"], meta["lede"], meta["updated"], inner, meta.get("published"))


def pdf_name(key):
    """The PDF of a printable calendar, made by src/tools/pictures.py from the page itself."""
    return f"{guides.CAL_YEAR}-{key}-custody-calendar.pdf"


def picture_name(key):
    return f"{guides.CAL_YEAR}-{key}-custody-calendar.png"


MAKER_PICTURE = "custody-calendar-maker-month.png"
PLANNER_FILE = f"{guides.CAL_YEAR}-holiday-custody-planner"  # .pdf and .png, made by pictures.py


def printable_cards():
    """The printable calendars as pictures of the page you get, the maker first."""
    out = [f'<li><a class="pcard" href="{maker.PATH}"><img src="/assets/img/{MAKER_PICTURE}" alt="A custody calendar page for November {guides.CAL_YEAR} with both parents\' names and Thanksgiving marked" width="600" height="776" loading="lazy" decoding="async">'
           '<span class="pcard-t">Make your own</span><span class="pcard-d">Your names, start date and holidays</span></a></li>']
    for k in list(guides.PATTERNS) + ["blank"]:
        name = "Blank, to fill in" if k == "blank" else guides.PATTERNS[k]["name"]
        what = f"blank {guides.CAL_YEAR} custody calendar" if k == "blank" else f"{guides.CAL_YEAR} {guides.lname(k)} custody calendar, color-coded for each parent"
        out.append(f'<li><a class="pcard" href="{PRINT_PATH}{k}/"><img src="/assets/img/{picture_name(k)}" alt="Printable {html.escape(what)}" width="600" height="776" loading="lazy" decoding="async">'
                   f'<span class="pcard-t">{html.escape(name)}</span></a></li>')
    out.append(f'<li><a class="pcard" href="{holidays.PLANNER_PATH}"><img src="/assets/img/{PLANNER_FILE}.png" alt="Printable {guides.CAL_YEAR} holiday planner: each holiday with its date, and room for who has it and when it starts and ends" width="600" height="776" loading="lazy" decoding="async">'
               f'<span class="pcard-t">Holiday planner</span><span class="pcard-d">Who has each {guides.CAL_YEAR} holiday</span></a></li>')
    return f'<ul class="pcards">{"".join(out)}</ul>'


def printable_page(key, names):
    path = f"{PRINT_PATH}{key}/"
    y = guides.CAL_YEAR
    if key == "blank":
        h1 = f"{y} blank custody calendar"
        lede = (f"Free to print: all of {y}, a month to a box, with room to mark each night A or B, or to color it in. "
                "Weeks start on Monday.")
        how = ("Choose a color or letter for each parent and fill in the nights your child sleeps at each home. "
               "Handoff days and holidays can go in the corner of the square.")
        grid = f'<section class="version">{guides.PRINT_KEY}{guides.year_grid()}</section>'
        about = '<p>Want a pattern filled in for you? Pick one of the <a href="/custody-calendar-template/">printable pattern calendars</a>.</p>'
    else:
        p = guides.PATTERNS[key]
        h1 = f"{y} {guides.lname(key)} custody calendar"
        lede = (f"Free to print: all of {y} with the {guides.lname(key)} schedule filled in, night by night, color-coded for each parent. "
                "Each square is a night, and A or B is the parent your child sleeps at. Weeks start on Monday.")
        how, grid = guides.printable_body(key)
        about = f'<p>New to this schedule? Read <a href="/custody-schedules/{key}/">how the {html.escape(guides.lname(key))} schedule works</a>, with its pros and cons.</p>'
    others = "".join(f'<li><a href="{PRINT_PATH}{k}/">{y} {html.escape(guides.lname(k) if k != "blank" else "blank")} calendar</a></li>'
                     for k in list(guides.PATTERNS) + ["blank"] if k != key)
    own = maker.PATH + ("" if key == "blank" else f"#s={key}")
    inner = f"""<div class="doc noprint">
<p class="cta"><a class="btn" href="/assets/pdf/{pdf_name(key)}" download>Download the PDF</a> <a class="btn ghost" href="{own}">Make it yours</a></p>
<p class="meta">{"Two pages, one for each version" if grid.count('class="version"') > 1 else "One page"}, free, with no sign-up. "Make it yours" {"fills in your pattern, names and dates" if key == "blank" else "adds your names, start date and holidays"}. If the colors don't print, turn on "Background graphics".</p>
{app_note("schedule")}
<p>{how}</p>
{about}
</div>
{grid}
<div class="doc noprint"><h2>Other {y} calendars</h2><ul>{others}</ul></div>
<p class="printurl">Free from {SITE.split("//")[1]}{path} · Evenstep, the co-parenting app</p>
<div class="doc noprint">
<h2>Rather not print it?</h2>
<p>Evenstep puts your pattern on one calendar you and your co-parent both see, all year, so nobody has to check a printout. Swaps and holidays are asked for and answered in the app, and the calendar updates for you both.</p>
{PLAY_CTA}
{DISCLAIMER}
</div>"""
    return path, h1, lede, inner


def planner_page():
    """The one-page holiday planner: the year's holidays with dates, and room to write who has each one."""
    y = guides.CAL_YEAR
    h1 = f"{y} holiday custody planner"
    lede = (f"Free to print: one page with the main US holidays of {y} and their dates, and room to write who has each one, "
            "when it starts and when it ends.")
    inner = f"""<div class="doc noprint">
<p class="cta"><a class="btn" href="/assets/pdf/{PLANNER_FILE}.pdf" download>Download the PDF</a> <a class="btn ghost" href="{maker.PATH}">See your year on a calendar</a></p>
<p class="meta">One page, free, with no sign-up.</p>
{app_note("holiday")}
<h2>How to use it</h2>
<ol>
<li>Write your names next to A and B.</li>
<li>Do the big ones first: Thanksgiving, winter break, Mother's Day, Father's Day and summer.</li>
<li>Circle A or B for each day, and fill in the times under From and To.</li>
<li>Add your children's birthdays and any other days that matter to you, such as Eid, Passover, Diwali or Lunar New Year.</li>
<li>Take a photo each, so you both have the same copy.</li>
</ol>
</div>
{holidays.planner_sheet()}
<div class="doc noprint">
<h2>Not sure how to share them?</h2>
<p>The <a href="/holiday-custody-schedule/">{y} holiday schedule</a> has a sample plan, and shows which holidays land on the same parent's weekends. There's more on <a href="/holiday-custody-schedule/christmas/">Christmas</a>, <a href="/holiday-custody-schedule/thanksgiving/">Thanksgiving</a>, <a href="/holiday-custody-schedule/mothers-day-fathers-day/">Mother's Day and Father's Day</a> and <a href="/holiday-custody-schedule/summer/">summer</a>.</p>
</div>
<p class="printurl">Free from {SITE.split("//")[1]}{holidays.PLANNER_PATH} · Evenstep, the co-parenting app</p>
<div class="doc noprint">
<h2>Rather not keep a printout?</h2>
<p>In Evenstep, a co-parenting app, you put in each holiday with its dates and who the children are with. Your co-parent approves or declines it, and the calendar changes for you both.</p>
{PLAY_CTA}
{DISCLAIMER}
</div>"""
    return holidays.PLANNER_PATH, h1, lede, inner


def og_image(out, title, shape=None, says="Free guide"):
    """A 1200 × 630 link-preview picture: the app's icon, the page's title and, for a schedule, its two weeks."""
    from PIL import Image, ImageDraw, ImageFont
    fonts = ROOT / "tools" / "fonts"
    big = ImageFont.truetype(str(fonts / "Nunito_800ExtraBold.ttf"), 68)
    brand = ImageFont.truetype(str(fonts / "Nunito_800ExtraBold.ttf"), 44)
    small = ImageFont.truetype(str(fonts / "Nunito_700Bold.ttf"), 30)
    im = Image.new("RGB", (1200, 630), "#fbeee6")
    d = ImageDraw.Draw(im)
    icon = Image.open(ROOT / "assets" / "app-icon-1024.png").convert("RGB").resize((96, 96), Image.LANCZOS)
    mask = Image.new("L", (96, 96), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, 95, 95), 22, fill=255)
    im.paste(icon, (72, 60), mask)
    d.text((186, 108), "Evenstep", font=brand, fill="#2b2c55", anchor="lm")
    words, lines, line = title.split(), [], ""
    for w in words:
        test = f"{line} {w}".strip()
        if d.textlength(test, font=big) > 1056 and line:
            lines.append(line)
            line = w
        else:
            line = test
    lines.append(line)
    y = 200
    for ln in lines[:3]:
        d.text((72, y), ln, font=big, fill="#2b2c55")
        y += 82
    if shape:
        size, gap = 52, 10
        for i, c in enumerate(shape):
            x0 = 72 + (i % 7) * (size + gap) + (i // 7) * (7 * (size + gap) + 26)
            d.rounded_rectangle((x0, 486, x0 + size, 486 + size), 12, fill="#2b2c55" if c == "A" else "#ee8c7e")
    d.text((1128, 570), f"{says} · vauntzteam.github.io", font=small, fill="#5f6086", anchor="rs")
    im.quantize(64).save(out, optimize=True)


def build_guides():
    """Every guide and printable page; returns (path, lastmod) for the sitemap."""
    files = [(path, *guides.read_guide(f)) for path, f in guides.guide_files(ROOT)]
    names = {path: meta["crumb"] for path, meta, _ in files}
    for k, p in guides.PATTERNS.items():
        names[f"{PRINT_PATH}{k}/"] = f"{guides.CAL_YEAR} {p['name']}"
    names[f"{PRINT_PATH}blank/"] = f"{guides.CAL_YEAR} blank"
    names[holidays.PLANNER_PATH] = "Printable planner"
    (OUT / "assets" / "og").mkdir()
    done = []
    for path, meta, body in files:
        slug_ = path.strip("/").replace("/", "-")
        key = path.strip("/").split("/")[-1]
        og_image(OUT / "assets" / "og" / f"{slug_}.png", meta["h1"][0].upper() + meta["h1"][1:],
                 guides.PATTERNS[key]["shape"] if key in guides.PATTERNS and path.startswith("/custody-schedules/") else None)
        page = shell(path.strip("/"), meta["h1"], meta["desc"], guide_page(path, meta, body, names),
                     path=path, full=meta["title"], og=slug_, kind="article")
        (OUT / path.strip("/")).mkdir(parents=True, exist_ok=True)
        (OUT / path.strip("/") / "index.html").write_text(page)
        done.append((path, iso(meta["updated"])))
    for key in list(guides.PATTERNS) + ["blank"]:
        path, h1, lede, inner = printable_page(key, names)
        slug_ = path.strip("/").replace("/", "-")
        og_image(OUT / "assets" / "og" / f"{slug_}.png", f"Free printable {h1}", guides.PATTERNS[key]["shape"] if key != "blank" else None)
        nm = "blank" if key == "blank" else guides.PATTERNS[key]["name"]
        full = f"{nm.title() if key != '2-2-3' else nm} Custody Calendar {guides.CAL_YEAR}: Free Printable"
        desc = (f"Print a free {guides.CAL_YEAR} custody calendar with the {guides.lname(key) if key != 'blank' else nm} schedule filled in, night by night, "
                "color-coded for each parent. No sign-up." if key != "blank" else
                f"Print a free blank {guides.CAL_YEAR} custody calendar: a month to a box, Monday to Sunday, to mark each parent's nights. No sign-up.")
        (OUT / path.strip("/")).mkdir(parents=True, exist_ok=True)
        (OUT / path.strip("/") / "index.html").write_text(
            shell(path.strip("/"), h1, desc, article(path, names, h1, lede, GUIDES_UPDATED, inner, cls="printable"), path=path, full=full, og=slug_, kind="article"))
        done.append((path, iso(GUIDES_UPDATED)))
    path, h1, lede, inner = planner_page()
    slug_ = path.strip("/").replace("/", "-")
    og_image(OUT / "assets" / "og" / f"{slug_}.png", f"Free printable {h1}", None, "Free, one page")
    (OUT / path.strip("/")).mkdir(parents=True, exist_ok=True)
    (OUT / path.strip("/") / "index.html").write_text(
        shell(path.strip("/"), h1, f"Print a free one-page {guides.CAL_YEAR} holiday custody planner: the main US holidays with their dates, and room for who has each one and the times. No sign-up.",
              article(path, names, h1, lede, PLANNER_UPDATED, inner, cls="printable"), path=path, full=f"Holiday Custody Planner {guides.CAL_YEAR}: Free One-Page Printable", og=slug_, kind="article"))
    done.append((path, iso(PLANNER_UPDATED)))
    return done


GUIDES_UPDATED = "22 December 2026"  # the printable calendars' "Updated" date
MAKER_UPDATED = "23 December 2026"
PLANNER_UPDATED = "23 December 2026"


def build_maker():
    """The calendar maker: the one page with a script (its own, first-party; it sends nothing)."""
    folder = OUT / maker.PATH.strip("/")
    og_image(OUT / "assets" / "og" / "custody-calendar-maker.png", "Free custody calendar maker", guides.PATTERNS["2-2-3"]["shape"], "Free, no sign-up")
    names = {maker.PATH: "Calendar maker"}
    app = (f'<div hidden itemscope itemtype="https://schema.org/WebApplication"><meta itemprop="name" content="{maker.H1}, by Evenstep">'
           f'<link itemprop="url" href="{SITE}{maker.PATH}"><meta itemprop="description" content="{html.escape(maker.DESC, quote=True)}">'
           '<meta itemprop="applicationCategory" content="UtilitiesApplication"><meta itemprop="operatingSystem" content="Any">'
           '<meta itemprop="browserRequirements" content="Requires JavaScript"><meta itemprop="isAccessibleForFree" content="true">'
           '<div itemprop="offers" itemscope itemtype="https://schema.org/Offer"><meta itemprop="price" content="0"><meta itemprop="priceCurrency" content="USD"></div></div>')
    page = f"""<div class="printable maker">
{crumbs(trail_for(maker.PATH, names))}
<h1 class="noprint">{maker.H1}</h1>
<p class="lede noprint">{maker.LEDE}</p>
{maker.body(PLAY_CTA, DISCLAIMER, SITE + maker.PATH)}
{app}
</div>"""
    folder.mkdir()
    (folder / "index.html").write_text(shell(maker.PATH.strip("/"), maker.H1, maker.DESC, page, path=maker.PATH, full=maker.TITLE,
                                             og="custody-calendar-maker", script="calendar-maker.js"))
    return [(maker.PATH, iso(MAKER_UPDATED))]


CHECK_UPDATED = "27 December 2026"


def build_check():
    """The page that checks a sealed message record: our own script, and no requests at all (check.CSP)."""
    if not check.KEYS:
        print("NOT READY: src/tools/check.py has no public key yet, so no record can pass on /check/")
    og_image(OUT / "assets" / "og" / "check.png", check.H1, None, "Free, no sign-up")
    (OUT / "check").mkdir()
    (OUT / "check" / "index.html").write_text(shell("check", check.H1, check.DESC, check.body(EMAIL), path=check.PATH, full=check.TITLE,
                                                    og="check", script="record-check.js", csp=check.CSP))
    return [(check.PATH, iso(CHECK_UPDATED))]


def sitemap(entries):
    rows = "".join(f"<url><loc>{SITE}{p}</loc>" + (f"<lastmod>{m}</lastmod>" if m else "") + "</url>\n" for p, m in entries)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + rows + "</urlset>\n")


def main():
    for name in GENERATED + list(PAGES):  # only ever remove what this script makes
        p = OUT / name
        if p.is_dir():
            shutil.rmtree(p)
        elif p.exists():
            p.unlink()
    (OUT / "assets").mkdir(parents=True)
    shutil.copy(ROOT / "assets" / "style.css", OUT / "assets" / "style.css")
    for folder in ("js", "pdf", "img"):  # the calendar maker's script; the printables' PDFs and pictures (pictures.py)
        if (ROOT / "assets" / folder).is_dir():
            shutil.copytree(ROOT / "assets" / folder, OUT / "assets" / folder)
    (OUT / ".nojekyll").write_text("")
    (OUT / "favicon.svg").write_text(favicon())
    touch_icon(OUT / "apple-touch-icon.png")
    (OUT / "index.html").write_text(shell("home", "Evenstep", HOME_DESC, HOME, path="/"))
    (OUT / "404.html").write_text(shell("404", "Page not found", "This page doesn't exist.", NOTFOUND))
    (OUT / "calm").mkdir()
    (OUT / "calm" / "index.html").write_text(shell("calm", "12 calm texts for co-parents", "Free co-parenting text examples: 12 short, friendly messages to copy for pickups, swaps, shared costs and check-ins, with no sign-up.", calm_page(),
                                                   path="/calm/", full="Co-Parenting Text Examples: 12 Calm Messages to Copy", og="calm"))
    for k, cfg in PAGES.items():
        (OUT / k).mkdir()
        (OUT / k / "index.html").write_text(legal_page(k, cfg))
    entries = [("/", None), ("/calm/", None)] + [(f"/{k}/", iso(cfg["updated"]) if cfg.get("updated") else None) for k, cfg in PAGES.items()]
    guide_entries = build_guides()  # makes assets/og
    entries += build_check() + build_maker() + guide_entries
    og_image(OUT / "assets" / "og" / "evenstep.png", "One calm place for two homes.", "AABBAAABBAABBB")
    og_image(OUT / "assets" / "og" / "calm.png", "12 calm texts for co-parents")
    # The same list under two names: Search Console can stay stuck on "Couldn't fetch" for a github.io sitemap
    # that is fine, and a new name is the usual way past it (22 Dec 2026).
    for name in ("sitemap.xml", "sitemap-pages.xml"):
        (OUT / name).write_text(sitemap(entries))
    (OUT / "robots.txt").write_text(guides.robots(SITE))
    built = [p for n in GENERATED + list(PAGES) for p in ([OUT / n] if (OUT / n).is_file() else (OUT / n).rglob("*")) if p.is_file()]
    left = [str(p.relative_to(OUT)) for p in built if p.suffix == ".html" if re.search(r"\[(?!Name\])[^\]]*\]", re.sub(r"<[^>]+>", "", p.read_text()))]  # "[Name]" on /calm/ is intentional
    print("built", sorted(str(p.relative_to(OUT)) for p in built))
    print("pages with [brackets] :", left or "none")
    print("early-access link:", EARLY_ACCESS_URL or "not set", "(no longer shown on the site since go-live)")


if __name__ == "__main__":
    main()
