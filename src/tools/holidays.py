"""The holiday pages' dates, tables and one-page planner (22 Dec 2026). build.py calls this.

Every table with a date is worked out from guides.CAL_YEAR, so moving the year on each December moves
them all. The sentences in src/content/guides/holiday-custody-schedule/ name 2027's dates too: rewrite
those by hand at the same time. The calendar maker has these days in its own script, and
maker.test.cjs compares the two.
"""
import datetime as dt
import html

import guides

YEAR = guides.CAL_YEAR


def nth(y, m, wd, n):
    """The nth (1 to 4) of a weekday (0 is Monday) in a month; n = -1 is the last one."""
    first = dt.date(y, m, 1)
    if n > 0:
        return first + dt.timedelta((wd - first.weekday()) % 7 + 7 * (n - 1))
    last = (first + dt.timedelta(31)).replace(day=1) - dt.timedelta(1)
    return last - dt.timedelta((last.weekday() - wd) % 7)


# The maker's id, the name on the pages, and the date.
DAYS = {
    "new-years-day": ("New Year's Day", lambda y: dt.date(y, 1, 1)),
    "martin-luther-king-day": ("MLK Day", lambda y: nth(y, 1, 0, 3)),
    "presidents-day": ("Presidents' Day", lambda y: nth(y, 2, 0, 3)),
    "easter-sunday": ("Easter Sunday", guides.easter),
    "mothers-day": ("Mother's Day", lambda y: nth(y, 5, 6, 2)),
    "memorial-day": ("Memorial Day", lambda y: nth(y, 5, 0, -1)),
    "fathers-day": ("Father's Day", lambda y: nth(y, 6, 6, 3)),
    "independence-day": ("Fourth of July", lambda y: dt.date(y, 7, 4)),
    "labor-day": ("Labor Day", lambda y: nth(y, 9, 0, 1)),
    "halloween": ("Halloween", lambda y: dt.date(y, 10, 31)),
    "thanksgiving": ("Thanksgiving", lambda y: nth(y, 11, 3, 4)),
    "christmas-eve": ("Christmas Eve", lambda y: dt.date(y, 12, 24)),
    "christmas-day": ("Christmas Day", lambda y: dt.date(y, 12, 25)),
    "new-years-eve": ("New Year's Eve", lambda y: dt.date(y, 12, 31)),
}


def day(key, y=YEAR):
    return DAYS[key][1](y)


def short(d):
    """Sun, May 9: the holiday pages are read mostly in the US, so the month comes first."""
    return d.strftime("%a, %b %-d")


def span(first, days=3):
    """February 12 to 14, or December 31 to January 2."""
    last = first + dt.timedelta(days - 1)
    return f"{first.strftime('%B %-d')} to {last.strftime('%-d' if last.month == first.month else '%B %-d')}"


def weekend_of(d):
    """The Friday of the weekend a holiday goes with (a Monday ends one, a Thursday leads into one); None midweek."""
    back = {0: -3, 3: 1, 4: 0, 5: -1, 6: -2}.get(d.weekday())
    return None if back is None else d + dt.timedelta(back)


def weekend_groups(y=YEAR):
    """The year's big weekends in two lists: with weekends that alternate, each list is one parent's."""
    named = {}
    for key, (name, date) in DAYS.items():
        if key == "new-years-day":
            continue
        friday = weekend_of(date(y))
        if friday is None:
            continue
        monday_or_thursday = date(y).weekday() in (0, 3)
        named.setdefault(friday, []).append(f"{name} weekend" if monday_or_thursday else name)
    fridays = sorted(named)
    groups = ([], [])
    for f in fridays:
        groups[((f - fridays[0]).days // 7) % 2].append((" and ".join(named[f]), f))
    return groups


def table(head, rows, caption, cls=""):
    """A table that turns into cards on a phone. rows: lists of HTML cells, the first being the row's name."""
    th = "".join(f'<th role="columnheader">{h}</th>' for h in head)
    body = ""
    for r in rows:
        body += (f'<tr role="row"><th scope="row" role="rowheader">{r[0]}</th>'
                 + "".join(f'<td role="cell" data-label="{html.escape(h, quote=True)}">{c}</td>' for h, c in zip(head[1:], r[1:])) + "</tr>")
    return (f'<div class="tbl{" " + cls if cls else ""}"><table role="table"><caption>{caption}</caption>'
            f'<thead role="rowgroup"><tr role="row">{th}</tr></thead><tbody role="rowgroup">{body}</tbody></table></div>')


def chip(who):
    return f'<span class="sw {who.lower()}">{who}</span>'


def weekend_lists():
    one, two = weekend_groups()
    items = lambda group: "".join(f"<li><strong>{html.escape(n)}</strong>, {span(f)}</li>" for n, f in group)
    return (f'<div class="pairs"><div class="pair a"><h3>Whoever has {span(one[0][1])} has</h3><ul>{items(one)}</ul></div>'
            f'<div class="pair b"><h3>And the other parent has</h3><ul>{items(two)}</ul></div></div>')


def dates_table(years=4):
    ys = range(YEAR, YEAR + years)
    keys = [k for k in DAYS if k not in ("new-years-day", "christmas-eve", "new-years-eve")]
    rows = [[html.escape(DAYS[k][0])] + [short(day(k, y)) for y in ys] for k in keys]
    return table(["Holiday"] + [str(y) for y in ys], rows, f"US holiday dates, {YEAR} to {YEAR + years - 1}")


# A sample year. The letter is who has it in the first year; the next year it's the other parent's.
PLAN = [
    ("Spring break", "Your school's dates", "A"),
    ("Easter weekend", "easter-sunday", "B"),
    ("Mother's Day", "mothers-day", "Mom"),
    ("Memorial Day weekend", "memorial-day", "A"),
    ("Father's Day", "fathers-day", "Dad"),
    ("Fourth of July", "independence-day", "B"),
    ("Labor Day weekend", "labor-day", "A"),
    ("Halloween", "halloween", "B"),
    ("Thanksgiving, Wednesday to Sunday", "thanksgiving", "A"),
    ("Winter break to noon on December 26", "School's last day to December 26", "B"),
    ("Winter break from noon on December 26", "December 26 until school starts", "A"),
    ("Children's birthdays", "", "B"),
]


def plan_table():
    rows = []
    for name, when, who in PLAN:
        date = short(day(when)) if when in DAYS else when or "Fill in yours"
        first, then = (chip(who), chip(guides.CROSS[who])) if who in "AB" else (who, who)
        rows.append([html.escape(name), html.escape(date), first, then])
    return table(["Holiday", f"In {YEAR}", str(YEAR), str(YEAR + 1)], rows, f"A sample holiday plan for {YEAR} and {YEAR + 1}")


def pairing_table(years=4):
    """Thanksgiving with one parent and Christmas Day with the other, swapping every year."""
    rows = []
    for i in range(years):
        y = YEAR + i
        a, b = ("A", "B") if i % 2 == 0 else ("B", "A")
        rows.append([f"{y} ({'odd' if y % 2 else 'even'})", f"{chip(a)} {short(day('thanksgiving', y))}",
                     f"{chip(b)} {short(day('christmas-day', y))}", chip(a)])
    return table(["Year", "Thanksgiving", "Christmas Day", "Rest of winter break"], rows,
                 "Taking turns: each year, one parent has Thanksgiving and the other has Christmas Day")


def mothers_table(years=6):
    rows = []
    for y in range(YEAR, YEAR + years):
        m, f = day("mothers-day", y), day("fathers-day", y)
        weeks = (f - m).days // 7
        rows.append([str(y), short(m), short(f), f"{weeks} weeks", "One parent has both" if weeks % 2 == 0 else "Each parent has one"])
    return table(["Year", "Mother's Day", "Father's Day", "Apart", "If you take turns with weekends"], rows,
                 "Mother's Day and Father's Day in the US, Canada and South Africa")


SUMMER = (dt.date(2027, 6, 5), 10)  # a Saturday, and the weeks in the example
SUMMER_WAYS = [("Week on, week off", "ABABABABAB"), ("Two weeks at a time", "ABBAABBAAB"), ("Half each", "AAAAABBBBB")]


def summer_table():
    start, weeks = SUMMER
    marks = {day("fathers-day"): "Father's Day", day("independence-day"): "Fourth of July"}
    head = "".join(f'<th scope="col">{n}</th>' for n, _ in SUMMER_WAYS)
    rows = ""
    for w in range(weeks):
        sat = start + dt.timedelta(7 * w)
        note = "".join(f"<br><small>{n}</small>" for d, n in marks.items() if sat <= d < sat + dt.timedelta(7))
        rows += (f'<tr><th scope="row">{sat.strftime("%b %-d")}{note}</th>'
                 + "".join(f'<td class="{s[w].lower()}">{s[w]}</td>' for _, s in SUMMER_WAYS) + "</tr>")
    end = start + dt.timedelta(7 * weeks)
    return (f'<div class="calwrap">{guides.legend()}<table class="cal weeks"><caption>Ten weeks, three ways. Each row is a week from Saturday, '
            f'{start.strftime("%B %-d")} to {end.strftime("%B %-d, %Y")}. All three give each parent five weeks.</caption>'
            f'<thead><tr><td></td>{head}</tr></thead><tbody>{rows}</tbody></table></div>')


# What the same weekdays and weekends do in each pattern, in words; checked against the shapes below.
WORDS = {
    "2-2-3": ("Swap parents every week", "Take turns: the whole weekend, every other week", "Younger children, homes close together"),
    "2-2-5-5": ("Stay the same: Monday and Tuesday with one parent, Wednesday and Thursday with the other",
                "Take turns: the whole weekend, every other week", "School-age children with weekly activities"),
    "week-on-week-off": ("One week with one parent, the next with the other", "Take turns: the whole weekend, every other week",
                         "Older children and teens, homes further apart"),
    "3-4-4-3": ("Stay the same, except Wednesday, which takes turns",
                "The same every week: Friday and Saturday nights with one parent, Sunday night with the other",
                "School-age children, parents with fixed workdays"),
}


def _check_words():
    same = {k: [d for d in range(7) if guides.PATTERNS[k]["shape"][d] == guides.PATTERNS[k]["shape"][d + 7]] for k in WORDS}
    assert same == {"2-2-3": [], "2-2-5-5": [0, 1, 2, 3], "week-on-week-off": [], "3-4-4-3": [0, 1, 3, 4, 5, 6]}, same


def versus_table(a, b):
    _check_words()
    cols = [(guides.PATTERNS[k], guides.stats(guides.PATTERNS[k]["shape"]), WORDS[k]) for k in (a, b)]
    rows = [["Time split"] + ["50/50, 7 nights each every 2 weeks" for _ in cols],
            ["Handoffs"] + [guides.handoff_text(s) for _, s, _ in cols],
            ["Handoffs in a year"] + [f"About {s['handoffs'] * 26}" for _, s, _ in cols],
            ["Longest time away from a parent"] + [guides.away_text(s) for _, s, _ in cols],
            ["Weekdays"] + [w[0] for _, _, w in cols],
            ["Weekends"] + [w[1] for _, _, w in cols],
            ["Often suits"] + [w[2] for _, _, w in cols]]
    names = [p["name"] for p, _, _ in cols]
    return table([""] + names, rows, f"{names[0]} and {names[1]} side by side", "versus")


def gaps_table():
    """The schedules by their longest stretch, shortest first: the number that matters most for a small child."""
    rows = []
    for k in ("2-2-3", "3-4-4-3", "2-2-5-5", "week-on-week-off", "every-other-weekend"):
        s = guides.stats(guides.PATTERNS[k]["shape"])
        longest = max(s["away_from_a"], s["away_from_b"])
        rows.append([f'<a href="/custody-schedules/{k}/">{html.escape(guides.PATTERNS[k]["name"])}</a>', f"{longest} nights",
                     "2 every 2 weeks" if k == "every-other-weekend" else guides.handoff_text(s)])
    return table(["Schedule", "Longest time away from a parent", "Handoffs"], rows, "Longest gap in each schedule, shortest first")


# ---------- the printable planner ----------

PLANNER_PATH = "/holiday-custody-schedule/planner/"


def planner_rows():
    w = lambda key, before, days: span(day(key) + dt.timedelta(before), days)
    return [("New Year's Day", short(day("new-years-day"))),
            ("MLK Day weekend", w("martin-luther-king-day", -3, 4)),
            ("Presidents' Day weekend", w("presidents-day", -3, 4)),
            ("Spring break", ""),
            ("Easter Sunday", short(day("easter-sunday"))),
            ("Mother's Day", short(day("mothers-day"))),
            ("Memorial Day weekend", w("memorial-day", -3, 4)),
            ("Juneteenth", short(dt.date(YEAR, 6, 19))),
            ("Father's Day", short(day("fathers-day"))),
            ("Fourth of July", short(day("independence-day"))),
            ("Summer break, first part", ""),
            ("Summer break, second part", ""),
            ("Labor Day weekend", w("labor-day", -3, 4)),
            ("Halloween", short(day("halloween"))),
            ("Thanksgiving Day", short(day("thanksgiving"))),
            ("Thanksgiving weekend", w("thanksgiving", 1, 3)),
            ("Christmas Eve", short(day("christmas-eve"))),
            ("Christmas Day", short(day("christmas-day"))),
            ("Winter break, the rest", ""),
            ("New Year's Eve", short(day("new-years-eve"))),
            ("A child's birthday", ""),
            ("A child's birthday", ""),
            ("", ""), ("", ""), ("", "")]


def planner_sheet():
    rows = "".join(f'<tr><th scope="row">{html.escape(n) or "<span class=skip-text>Another day</span>"}</th><td>{d}</td><td class="ab"><i></i><i></i></td><td></td><td></td></tr>' for n, d in planner_rows())
    return (f'<section class="version sheet planner"><p class="ptitle">Holiday plan, {YEAR}</p>{guides.PRINT_KEY}'
            '<table><thead><tr><th scope="col">Holiday</th><th scope="col">Date</th><th scope="col">With A or B</th><th scope="col">Starts</th><th scope="col">Ends</th></tr></thead>'
            f"<tbody>{rows}</tbody></table></section>")
