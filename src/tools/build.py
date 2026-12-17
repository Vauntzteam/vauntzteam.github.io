#!/usr/bin/env python3
"""Build the Evenstep website. Sources live in src/; the built pages go to the repo root,
which GitHub Pages serves from the main branch.

Edit the Markdown in src/content/, update UPDATED and VERSION below, then run:
    python3 src/tools/build.py
"""
import html, re, shutil
from pathlib import Path
import markdown

ROOT = Path(__file__).resolve().parent.parent          # src/
OUT = ROOT.parent                                       # repo root (published)
GENERATED = ["index.html", "404.html", "favicon.svg", "apple-touch-icon.png", ".nojekyll", "assets", "calm"]
UPDATED = "22 October 2026"
VERSION = "1.0 (pre-launch)"
# Paste the Google Form link here once the founder has made it (Instagram playbook section 6).
# While it's empty, the /calm/ page asks people to email instead, so nothing broken is ever shown.
EARLY_ACCESS_URL = "https://forms.gle/FTUVDpLibvoAQpgg6"
EMAIL = "vauntz.team@gmail.com"
# The public app on Google Play (founder, 14 Dec 2026: production access granted). Merge this at
# go-live, once Google has published the app, so the link never opens an empty Play page.
PLAY_URL = "https://play.google.com/store/apps/details?id=com.evenstep.app"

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
        version="1.15", updated="18 December 2026",
        history=[("1.15", "18 December 2026", "Evenstep is now on Google Play for Android, outside the EU, EEA and UK, so the note at the top no longer says it's in testing. The app may ask you to rate it, and keeps on your phone only what it needs to decide when (sections 4 and 9); it reads your phone's 12- or 24-hour clock setting to show times (section 4); and if a message you send may mean you're thinking of harming yourself, it shows you a helpline, on your phone only (sections 4 and 8)."),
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
NAV = [("support", "Support"), ("privacy", "Privacy"), ("terms", "Terms")]
FOOT = [("support", "Support"), ("privacy", "Privacy Policy"), ("terms", "Terms of Use"), ("delete-account", "Delete your account")]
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


def shell(page, title, desc, body, h1=None):
    nav = "".join(f'<li><a href="/{k}/"{" aria-current=page" if k == page else ""}>{v}</a></li>' for k, v in NAV)
    foot = "".join(f'<li><a href="/{k}/">{v}</a></li>' for k, v in FOOT)
    full = f"{title} – Evenstep" if page != "home" else "Evenstep – calm co-parenting for two homes"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{full}</title>
<meta name="description" content="{html.escape(desc, quote=True)}">
<meta name="color-scheme" content="light">
<meta name="theme-color" content="#fbeee6">
<meta name="referrer" content="no-referrer">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="stylesheet" href="/assets/style.css">
</head>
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
<nav aria-label="Help and policies"><ul>{foot}</ul></nav>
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
    return shell(key, cfg["title"], cfg["desc"], "\n".join(parts))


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
<p><a class="soon" href="{PLAY_URL}">Get it on Google Play</a></p>
{SCENE}
</section>
<div class="doc">
<h2>What it does</h2>
<ul>
<li><strong>Custody calendar.</strong> See who has the children each day, plan holidays and ask for swaps that the other parent approves.</li>
<li><strong>Shared expenses.</strong> Log costs with a receipt photo. The other parent approves each one, and you can make Excel or PDF reports.</li>
<li><strong>Messages you can rely on.</strong> Every message is time-stamped and can't be edited or deleted. A tone check on your phone helps you keep it calm.</li>
<li><strong>To-dos and private notes.</strong> Share what needs doing, and keep private notes your co-parent never sees.</li>
</ul>
<p>One Evenstep Plus subscription covers both parents, with a 7-day free trial.</p>
<p><strong>Free for co-parents:</strong> <a href="/calm/">12 calm texts to copy-paste</a>. <a href="{PLAY_URL}">Get Evenstep on Google Play</a>.</p>
<h2>Questions</h2>
<p>Read our <a href="/support/">support page</a>, or email <a href="mailto:{EMAIL}">{EMAIL}</a>.</p>
</div>"""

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


def main():
    for name in GENERATED + list(PAGES):  # only ever remove what this script makes
        p = OUT / name
        if p.is_dir():
            shutil.rmtree(p)
        elif p.exists():
            p.unlink()
    (OUT / "assets").mkdir(parents=True)
    shutil.copy(ROOT / "assets" / "style.css", OUT / "assets" / "style.css")
    (OUT / ".nojekyll").write_text("")
    (OUT / "favicon.svg").write_text(favicon())
    touch_icon(OUT / "apple-touch-icon.png")
    (OUT / "index.html").write_text(shell("home", "Evenstep", "Evenstep is a calm co-parenting app for separated parents: a shared custody calendar, expenses, messages and to-dos.", HOME))
    (OUT / "404.html").write_text(shell("404", "Page not found", "This page doesn't exist.", NOTFOUND))
    (OUT / "calm").mkdir()
    (OUT / "calm" / "index.html").write_text(shell("calm", "12 calm texts for co-parents", "Free: 12 short, friendly texts co-parents can copy for pickups, swaps, costs and check-ins.", calm_page()))
    for k, cfg in PAGES.items():
        (OUT / k).mkdir()
        (OUT / k / "index.html").write_text(legal_page(k, cfg))
    built = [p for n in GENERATED + list(PAGES) for p in ([OUT / n] if (OUT / n).is_file() else (OUT / n).rglob("*")) if p.is_file()]
    left = [str(p.relative_to(OUT)) for p in built if p.suffix == ".html" if re.search(r"\[(?!Name\])[^\]]*\]", re.sub(r"<[^>]+>", "", p.read_text()))]  # "[Name]" on /calm/ is intentional
    print("built", sorted(str(p.relative_to(OUT)) for p in built))
    print("pages with [brackets] :", left or "none")
    print("early-access link:", EARLY_ACCESS_URL or "not set", "(no longer shown on the site since go-live)")


if __name__ == "__main__":
    main()
