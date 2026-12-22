"""Free guides for co-parents: custody schedule pages, printable custody calendars and the
child-expenses guide (16 Dec 2026, for search). build.py calls this; nothing here writes files.

The schedule shapes are the app's own (Evenstep repo, src/features/calendar/custody.ts, PATTERNS),
read as nights from a Monday: A is one parent, B the other. Every calendar, count and comparison on
the site is worked out from these shapes, so the pages can't disagree with each other or the app.
Guide texts live in src/content/guides/ as Markdown with a short header and {{placeholders}}.
"""
import calendar
import datetime as dt
import html
import re
from pathlib import Path

CAL_YEAR = 2027  # the printable calendars' year; move it on each December
CAL_START = dt.date(2027, 1, 4)  # a Monday: the first night of "week 1" on the printables

# key: URL slug. app: "named" (a pattern in the app's list) or "custom" (the app's own 1-4 week rotation).
PATTERNS = {
    "2-2-3": dict(name="2-2-3", shape="AABBAAABBAABBB", app="named",
                  weekends="Alternate: each parent has every other weekend, Friday to Sunday."),
    "2-2-5-5": dict(name="2-2-5-5", shape="AABBAAAAABBBBB", app="named",
                    weekends="Alternate: each parent has every other weekend, as part of a 5-night stretch."),
    "3-4-4-3": dict(name="3-4-4-3", shape="AABBBBAAAABBBA", app="custom",
                    weekends="Split, the same each week: here B has Friday and Saturday nights, A has Sunday night."),
    "week-on-week-off": dict(name="Week-on, week-off", lname="week-on, week-off", shape="AAAAAAABBBBBBB", app="named", app_name="Alternate weeks",
                             weekends="Alternate: each parent has every other weekend."),
    "every-other-weekend": dict(name="Every other weekend", lname="every-other-weekend", shape="AAAAAAAAAAABBB", app="named",
                                handoffs="2 every 2 weeks, at the start and end of B's weekend",
                                weekends="B has every other weekend, Friday to Sunday night. A has the rest."),
}
# Shown on pages but not in the comparison or the printables.
VARIANTS = {
    "every-other-weekend-midweek": dict(name="Every other weekend plus a midweek night", shape="AABAAAAAABABBB", app="custom"),
    "3-4-4-3-saturday": dict(name="3-4-4-3 with Saturdays that take turns", shape="AABBBAAAABBBBA", app="custom"),
}
# The calendar maker asks for one date and counts from it, so each pattern is written from the night
# asked about. first: the weekday first offered (0 is Sunday). weekend: it asks for B's first Friday
# (nights 12 to 14), because A is the main home. 3-4-4-3 starts with A's 3 nights, a day before the Monday.
MAKER = {
    "2-2-3": dict(shape=PATTERNS["2-2-3"]["shape"], first=1),
    "2-2-5-5": dict(shape=PATTERNS["2-2-5-5"]["shape"], first=1),
    "3-4-4-3": dict(shape=PATTERNS["3-4-4-3"]["shape"][-1:] + PATTERNS["3-4-4-3"]["shape"][:-1], first=0),
    "week-on-week-off": dict(shape=PATTERNS["week-on-week-off"]["shape"], first=1),
    "every-other-weekend": dict(shape=PATTERNS["every-other-weekend"]["shape"], first=5, weekend=True),
    "every-other-weekend-midweek": dict(shape=VARIANTS["every-other-weekend-midweek"]["shape"], first=5, weekend=True),
}
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
CROSS = {"A": "B", "B": "A"}


def lname(key):
    """The pattern's name inside a sentence."""
    p = PATTERNS[key]
    return p.get("lname", p["name"])


def shape_of(key):
    return (PATTERNS.get(key) or VARIANTS[key])["shape"]


def stats(shape):
    """Nights each, handoffs every 2 weeks and the longest stretch away from each parent."""
    n = len(shape)
    handoffs = sum(shape[i] != shape[i - 1] for i in range(n))
    start = next((i for i in range(n) if shape[i] != shape[i - 1]), 0)
    rot = shape[start:] + shape[:start]
    runs = [(m.group(0)[0], len(m.group(0))) for m in re.finditer(r"A+|B+", rot)]
    longest = {p: max([k for q, k in runs if q == p] or [0]) for p in "AB"}
    a = shape.count("A")
    weeks = tuple(sum(shape[i] != shape[i - 1] for i in range(k, k + 7)) for k in (0, 7))
    return dict(a=a, b=n - a, handoffs=handoffs, weeks=weeks,
                away_from_a=longest["B"], away_from_b=longest["A"])


def split_text(s):
    if s["a"] == s["b"]:
        return f"50/50: {s['a']} nights each every 2 weeks"
    pa = round(s["a"] * 100 / 14)
    return f"{s['a']} nights with A and {s['b']} with B every 2 weeks (about {pa}/{100 - pa})"


WORDS = {1: "one", 2: "two", 3: "three", 4: "four"}


def handoff_text(s):
    w1, w2 = s["weeks"]
    if w1 == w2:
        return f"{s['handoffs']} every 2 weeks ({WORDS.get(w1, w1)} a week)"
    return f"{s['handoffs']} every 2 weeks ({w1} one week, {w2} the next)"


def away_text(s):
    if s["away_from_a"] == s["away_from_b"]:
        return f"{s['away_from_a']} nights"
    return f"{s['away_from_a']} nights from A, {s['away_from_b']} nights from B"


def facts(key):
    p = PATTERNS.get(key) or VARIANTS[key]
    s = stats(p["shape"])
    rows = [("Time split", split_text(s)), ("Repeats every", "2 weeks"), ("Handoffs", p.get("handoffs") or handoff_text(s)),
            ("Longest time away from a parent", away_text(s))]
    if p.get("weekends"):
        rows.append(("Weekends", p["weekends"]))
    rows.append(("In the Evenstep app", (f"Ready-made, as \u201c{p['app_name']}\u201d" if p.get("app_name") else "A ready-made pattern")
                 if p["app"] == "named" else "Your own 2-week rotation"))
    items = "".join(f"<div><dt>{html.escape(a)}</dt><dd>{html.escape(b)}</dd></div>" for a, b in rows)
    return f'<div class="facts"><h2 class="facts-h">{html.escape(p["name"])} at a glance</h2><dl>{items}</dl></div>'


def legend(a="Parent A", b="Parent B"):
    return (f'<p class="key"><span class="sw a" aria-hidden="true">A</span> {a}'
            f'<span class="sw b" aria-hidden="true">B</span> {b}</p>')


def example_calendar(key, weeks=4, name=None):
    p = PATTERNS.get(key) or VARIANTS[key]
    shape = p["shape"]
    head = "".join(f'<th scope="col"><abbr title="{DAY_NAMES[i]}">{DAYS[i]}</abbr></th>' for i in range(7))
    rows = ""
    for w in range(weeks):
        cells = "".join(f'<td class="{shape[(w * 7 + d) % 14].lower()}">{shape[(w * 7 + d) % 14]}</td>' for d in range(7))
        rows += f'<tr><th scope="row">Week {w + 1}</th>{cells}</tr>'
    cap = (f"{html.escape(name or p['name'])}: {weeks} weeks. Each square is a night, A or B is the parent your child sleeps at. "
           f"It repeats every 2 weeks.")
    return (f'<div class="calwrap">{legend()}<table class="cal"><caption>{cap}</caption>'
            f'<thead><tr><td></td>{head}</tr></thead><tbody>{rows}</tbody></table></div>')


def compare_table():
    """The schedules side by side, worked out from their shapes."""
    head = ('<thead role="rowgroup"><tr role="row">' + "".join(f'<th role="columnheader">{h}</th>' for h in
            ["Schedule", "Time split", "Longest away from a parent", "Handoffs", "Weekends"]) + "</tr></thead>")
    rows = ""
    for key, p in PATTERNS.items():
        s = stats(p["shape"])
        split = "50/50" if s["a"] == s["b"] else f"{s['a']}/{s['b']} nights"
        wk = p["weekends"].split(":")[0].split(".")[0]
        cells = [("Time split", split), ("Longest away from a parent", away_text(s)),
                 ("Handoffs", (p.get("handoffs") or handoff_text(s)).split(",")[0].replace(" every 2 weeks", " in 2 weeks")), ("Weekends", wk)]
        rows += (f'<tr role="row"><th scope="row" role="rowheader"><a href="/custody-schedules/{key}/">{html.escape(p["name"])}</a></th>'
                 + "".join(f'<td role="cell" data-label="{a}">{html.escape(b)}</td>' for a, b in cells) + "</tr>")
    return (f'<div class="tbl"><table role="table"><caption>The common custody schedules compared, over two weeks</caption>'
            f'{head}<tbody role="rowgroup">{rows}</tbody></table></div>')


# ---------- printable calendars ----------

def symmetric(shape):
    """True when starting a week later is the same as swapping A and B (so one version covers every family)."""
    return shape[7:] + shape[:7] == "".join(CROSS[c] for c in shape)


def month_table(year, month, shape=None, offset=0):
    cal = calendar.Calendar(firstweekday=0)
    head = "".join(f'<th scope="col"><abbr title="{DAY_NAMES[i]}">{DAYS[i][:2]}</abbr></th>' for i in range(7))
    rows = ""
    for week in cal.monthdatescalendar(year, month):
        cells = ""
        for d in week:
            if d.month != month:
                cells += '<td class="e"></td>'
            elif shape:
                who = shape[((d - CAL_START).days + offset) % 14]
                cells += f'<td class="{who.lower()}"><span class="d">{d.day}</span>{who}</td>'
            else:
                cells += f'<td class="n"><span class="d">{d.day}</span></td>'
        rows += f"<tr>{cells}</tr>"
    return (f'<table class="month"><caption>{calendar.month_name[month]} {year}</caption>'
            f"<thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>")


def year_grid(shape=None, offset=0):
    return '<div class="months">' + "".join(month_table(CAL_YEAR, m, shape, offset) for m in range(1, 13)) + "</div>"


def first_week(shape, offset):
    return ", ".join(shape[(i + offset) % 14] for i in range(7))


PRINT_KEY = ('<div class="pkey"><p><span class="sw a" aria-hidden="true">A</span> = <span class="line"></span></p>'
             '<p><span class="sw b" aria-hidden="true">B</span> = <span class="line"></span></p></div>')


def version_label(shape, offset):
    """How to tell the versions apart. When A is the main home, by who has the weekend of 8-10 January;
    in a 50/50 pattern either parent can be A, so by how the whole first week runs."""
    fri = (dt.date(CAL_YEAR, 1, 8) - CAL_START).days
    who = {shape[(fri + i + offset) % 14] for i in range(3)}
    if len(who) == 1 and shape.count("A") > shape.count("B"):
        w = who.pop()
        return f"the weekend of Friday 8 to Sunday 10 January {CAL_YEAR} is with {w}" + (", the main home" if w == "A" else "")
    return f"week 1 begins on Monday 4 January {CAL_YEAR} and runs {first_week(shape, offset)}"


def easter(y):
    """Easter Sunday (Western), by the Meeus/Jones/Butcher method."""
    a, b, c = y % 19, y // 100, y % 100
    d, e = divmod(b, 4)
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month, day = divmod(h + l - 7 * m + 114, 31)
    return dt.date(y, month, day + 1)


def year_summary(shape, offset):
    """This calendar's own numbers: nights each in the year, and who has some big days before any holiday plan."""
    who = lambda d: shape[((d - CAL_START).days + offset) % 14]
    days = [dt.date(CAL_YEAR, 1, 1) + dt.timedelta(n) for n in range(366 if calendar.isleap(CAL_YEAR) else 365)]
    a = sum(who(d) == "A" for d in days)
    big = [("New Year's Day", dt.date(CAL_YEAR, 1, 1)), ("Easter Sunday", easter(CAL_YEAR)),
           ("Christmas Eve", dt.date(CAL_YEAR, 12, 24)), ("Christmas Day", dt.date(CAL_YEAR, 12, 25)),
           ("New Year's Eve", dt.date(CAL_YEAR, 12, 31))]
    parts = [f"{n} ({d.strftime('%A %-d %B')}) is with {who(d)}" for n, d in big]
    return (f"In {CAL_YEAR}, this calendar gives A {a} nights and B {len(days) - a}. Before any holiday plan you agree, "
            + ", ".join(parts[:-1]) + f" and {parts[-1]}.")


def printable_body(key):
    """The printable year for one pattern: one version, or two when the start week matters."""
    shape = PATTERNS[key]["shape"]
    start = CAL_START.strftime("%-d %B %Y")
    if symmetric(shape):
        versions = [("", 0)]
        how = (f"Here {version_label(shape, 0)}. If your rotation is a week out from this one, "
               "write each parent's name next to the other letter: it's the same calendar.")
    else:
        versions = [("Version 1", 0), ("Version 2", 7)]
        how = (f"This pattern changes if you start it a week later, so there are two versions. In version 1, "
               f"{version_label(shape, 0)}. In version 2, {version_label(shape, 7)}. Use the one that matches your family, "
               "and to print only one, choose its pages in the print window.")
    how += (" Handoffs here fall on the same weekdays as the example in the guide. If yours fall on other days, "
            f'the <a href="/custody-calendar-maker/#s={key}">calendar maker</a> can start yours on any date.')
    if MAKER[key].get("weekend"):
        how += " Weekends here run from Friday to Monday morning. If the children go back on Sunday evening, the maker has that choice too."
    out = []
    for label, off in versions:
        h = f'<h2 class="vh">{label}</h2><p class="vnote">{version_label(shape, off)[0].upper() + version_label(shape, off)[1:]}.</p>' if label else ""
        out.append(f'<section class="version">{h}<p class="vnote noprint">{year_summary(shape, off)}</p>{PRINT_KEY}{year_grid(shape, off)}</section>')
    return how, "".join(out)


# ---------- expenses ----------

SPLITS = [(50, 50), (60, 40), (65, 35), (70, 30), (75, 25), (80, 20)]
AMOUNTS = [50, 100, 250, 500, 1000]


def money(x):
    return f"${x:,.2f}".replace(".00", "")


def split_table():
    head = ('<thead role="rowgroup"><tr role="row"><th role="columnheader">Cost</th>'
            + "".join(f'<th role="columnheader">{a}/{b}</th>' for a, b in SPLITS) + "</tr></thead>")
    rows = ""
    for amt in AMOUNTS:
        cells = "".join(f'<td role="cell" data-label="{a}/{b}">{money(amt * a / 100)} / {money(amt * b / 100)}</td>' for a, b in SPLITS)
        rows += f'<tr role="row"><th scope="row" role="rowheader">{money(amt)}</th>{cells}</tr>'
    return (f'<div class="tbl splits"><table role="table"><caption>What each parent pays, by split</caption>'
            f'{head}<tbody role="rowgroup">{rows}</tbody></table></div>')


def robots(site):
    """robots.txt: every page may be crawled, and here's the sitemap."""
    return (f"User-agent: *\nAllow: /\nDisallow: /src/\nDisallow: /CLAUDE.md\nDisallow: /README.md\n\n"
            f"Sitemap: {site}/sitemap.xml\nSitemap: {site}/sitemap-pages.xml\n")


# ---------- guide pages from Markdown ----------

def read_guide(path):
    """A guide file: 'key: value' lines, a line of three dashes, then Markdown."""
    text = path.read_text(encoding="utf-8")
    head, body = text.split("\n---\n", 1)
    meta = {}
    for line in head.strip().splitlines():
        k, v = line.split(":", 1)
        meta[k.strip()] = v.strip()
    return meta, body


def guide_files(root):
    """(url path, file) for every guide, e.g. ('/custody-schedules/2-2-3/', .../2-2-3.md)."""
    out = []
    for f in sorted((root / "content" / "guides").rglob("*.md")):
        rel = f.relative_to(root / "content" / "guides")
        parts = list(rel.parts[:-1]) + ([] if f.stem == "index" else [f.stem])
        out.append(("/" + "/".join(parts) + "/", f))
    return out
