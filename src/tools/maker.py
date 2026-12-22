"""The custody calendar maker page (founder, 22 Dec 2026: "for 6, I think you can do this now").

build.py calls maker_page(). The form and a ready-made 2027 calendar are plain HTML, so the page says
something to a visitor or a search engine without the script; src/assets/js/calendar-maker.js then
draws the visitor's own calendar in their browser. The patterns come from guides.py, the site's one copy.
"""
import html

import guides

PATH = "/custody-calendar-maker/"
TITLE = "Free Custody Calendar Maker: Printable Schedule for 2027"
H1 = "Custody calendar maker"
DESC = ("Make a free custody calendar with your own schedule, start date and names, then print the year on one page. "
        "2-2-3, week on, week off or your own.")
LEDE = ("Pick your schedule, add your start date and names, and print the whole year on one page. "
        "It's free, with no sign-up, and nothing you type is sent to us.")
CARDS = {
    "2-2-3": ("2-2-3", "50/50, weekends alternate"),
    "2-2-5-5": ("2-2-5-5", "50/50, two set weekdays each"),
    "3-4-4-3": ("3-4-4-3", "50/50, two handoffs a week"),
    "week-on-week-off": ("Week on, week off", "50/50, one handoff a week"),
    "every-other-weekend": ("Every other weekend", "One main home"),
    "every-other-weekend-midweek": ("Every other weekend and a midweek night", "One main home"),
}


def strip(shape):
    return '<span class="mk-strip" aria-hidden="true">' + "".join(f'<i class="{c.lower()}"></i>' for c in shape) + "</span>"


def card(key):
    name, says = CARDS[key]
    m = guides.MAKER[key]
    data = f'data-shape="{m["shape"]}" data-first="{m["first"]}"' + (" data-weekend" if m.get("weekend") else "")
    on = key == "2-2-3"
    return (f'<label class="mk-opt{" on" if on else ""}"><input type="radio" name="s" value="{key}" {data}{" checked" if on else ""}>'
            f'<span class="mk-n">{html.escape(name)}</span>{strip(m["shape"])}<span class="mk-d">{html.escape(says)}</span></label>')


def form():
    own = ('<label class="mk-opt wide"><input type="radio" name="s" value="own" data-shape="AABBAAABBAABBB" data-first="1">'
           '<span class="mk-n">Your own</span><span class="mk-strip own" aria-hidden="true">' + "<i></i>" * 14 + "</span>"
           '<span class="mk-d">Tap each night</span></label>')
    return f"""<form id="maker" class="mk noprint" autocomplete="off">
<fieldset><legend>1. Your schedule</legend>
<div class="mk-opts">{"".join(card(k) for k in CARDS)}{own}</div>
<div id="own" class="mk-own" hidden>
<label class="mk-f">It repeats every<select name="k"><option value="1">1 week</option><option value="2" selected>2 weeks</option><option value="3">3 weeks</option><option value="4">4 weeks</option></select></label>
<p class="mk-hint">Tap a night to give it to the other parent.</p>
<div id="own-grid" class="mk-grid"></div>
</div>
</fieldset>
<fieldset><legend>2. Names, if you like</legend>
<div class="mk-two">
<label class="mk-f"><span><span class="dot a" aria-hidden="true"></span> <span id="la">Parent A</span></span><input name="a" maxlength="24" autocapitalize="words" spellcheck="false" placeholder="Alex"></label>
<label class="mk-f"><span><span class="dot b" aria-hidden="true"></span> Parent B</span><input name="b" maxlength="24" autocapitalize="words" spellcheck="false" placeholder="Sam"></label>
</div>
</fieldset>
<fieldset><legend>3. When it starts</legend>
<label class="mk-f"><span id="ld">Start of 2 nights with Parent A, 2 with Parent B, then 3 with Parent A</span><input type="date" name="d" min="2020-01-01" max="2035-12-31" value="2027-01-04" required></label>
<label id="ends" class="mk-f" hidden>The children go back<select name="e"><option value="" selected>Monday morning (3 nights)</option><option value="sun">Sunday evening (2 nights)</option></select></label>
<p id="check" class="mk-check" aria-live="polite">Parent A has Monday 4 and Tuesday 5 January, Parent B has Wednesday 6 and Thursday 7 January, then Parent A has Friday 8 to Sunday 10 January.</p>
<p id="tip" class="mk-hint">If these aren't your weeks, move the date by a week.</p>
</fieldset>
<details class="toc mk-more"><summary>Who has each holiday</summary>
<label class="mk-f">Holidays from<select name="c"><option value="US">United States</option><option value="CA">Canada</option><option value="AU">Australia</option><option value="NZ">New Zealand</option><option value="ZA">South Africa</option><option value="none">None</option></select></label>
<p id="feast-tip" class="mk-hint">This is how the holidays fall in your pattern. If you've agreed something else, tap the other name and the calendar changes with it.</p>
<div id="feasts" class="mk-feasts"></div>
</details>
<details class="toc mk-more"><summary>Months, week start and paper</summary>
<div class="mk-two">
<label class="mk-f">Which 12 months<select name="m"><option value="2027-01">January to December 2027</option></select></label>
<label class="mk-f">Weeks start on<select name="w"><option value="sun">Sunday</option><option value="mon" selected>Monday</option></select></label>
<label class="mk-f mk-all">Print<select name="v"><option value="year">The year on one page</option><option value="months">A month on each page</option></select></label>
</div></details>
</form>"""


def body(play_cta, disclaimer, link):
    shape = guides.PATTERNS["2-2-3"]["shape"]
    year = guides.CAL_YEAR
    return f"""<noscript><style>.mk,.mk-go,.mk-only{{display:none!important}}</style><p class="notice">The maker needs JavaScript, which is off in this browser. The <a href="/custody-calendar-template/">ready-made {year} calendars</a> work without it.</p></noscript>
{form()}
<div class="doc mk-only noprint">
<h2 class="vh">Check the first four weeks</h2>
<div id="four" class="calwrap"></div>
</div>
<div class="mk-go noprint">
<button type="button" id="print" class="btn">Print or save as PDF</button>
<button type="button" id="send" class="btn ghost">Send the link</button>
<p id="paper" class="meta">Prints on one page.</p>
<p id="sent" class="mk-said" role="status"></p>
<label class="mk-link"><span class="skip">Link to this calendar</span><input id="link" readonly hidden></label>
</div>
<section id="sheet" class="version sheet" aria-label="Your calendar">
<p id="ptitle" class="ptitle">Custody calendar, {year}</p>
<div id="pk1" class="pkey names"><p><span class="sw a" aria-hidden="true">A</span> Parent A</p><p><span class="sw b" aria-hidden="true">B</span> Parent B</p><p class="pkey-n">Each square is a night.</p></div>
<div id="year" class="months">{"".join(guides.month_table(year, m, shape) for m in range(1, 13))}</div>
<ul id="feast-print" class="feast-print"></ul>
<p id="madeat" class="printurl">Made free at {link.split("//")[1]} · Evenstep, the co-parenting app</p>
</section>
<p class="mk-dates mk-only noprint"><button type="button" id="dates" class="btn ghost" aria-pressed="false">Show it with dates</button></p>
<section id="pages" class="pages" aria-hidden="true"></section>
<div class="doc noprint">
<p id="nights" class="mk-nights">In {year}, this 2-2-3 calendar gives Parent A 182 nights and Parent B 183.</p>
<div class="mk-app">
<h2>A printout can't tell you about a swap</h2>
<p>Evenstep is a co-parenting app built around this calendar. Set the same schedule once and you both see it on your phones, ask for swaps, plan holidays and split the children's costs, all in one calm place.</p>
{play_cta}
</div>
<h2>Which schedule should I pick?</h2>
<ul>
<li><a href="/custody-schedules/2-2-3/">2-2-3</a> means nobody goes more than three nights without seeing the children, with three handoffs a week.</li>
<li><a href="/custody-schedules/2-2-5-5/">2-2-5-5</a> keeps the same two weekdays with each parent, so weekly clubs and lessons are simpler to plan, with four handoffs every two weeks.</li>
<li><a href="/custody-schedules/3-4-4-3/">3-4-4-3</a> has two handoffs a week and never more than four nights away from either parent.</li>
<li><a href="/custody-schedules/week-on-week-off/">Week on, week off</a> has one handoff a week and suits children who can manage seven nights away from a parent.</li>
<li><a href="/custody-schedules/every-other-weekend/">Every other weekend</a> gives the children one main home and regular weekends at the other.</li>
</ul>
<p>Still deciding? <a href="/custody-schedules/">Compare the schedules side by side</a>.</p>
<p>Planning the holidays? The <a href="/holiday-custody-schedule/">{year} holiday schedule</a> has ways to share each one, and a one-page planner to print.</p>
<h2>Common questions</h2>
<h3>Can I use a rotation that isn't on the list?</h3>
<p>Yes. Choose "Your own", say how many weeks it takes to repeat (one to four), and tap each night. It also works for shift patterns that repeat every one to four full weeks.</p>
<h3>How many overnights does each parent get?</h3>
<p>The line under the calendar counts them for the 12 months you chose, with the percentage, and it changes when you move a holiday. If overnights affect your child support, check how your state or country counts them.</p>
<h3>Can my co-parent see it?</h3>
<p>Only if you send it. "Send the link" makes a link that opens this same calendar, names and dates included, for anyone you give it to.</p>
<h3>Do you keep what I type?</h3>
<p>No. The calendar is made inside your browser. Your choices sit in the page's address after the # sign, and browsers don't send that part to websites.</p>
<h3>Nothing happens when I press Print</h3>
<p>If you came from Pinterest, Instagram or Facebook, you may be in the app's own small browser, which can't print. Open its menu, choose "Open in browser", and press Print there. Or use the <a href="/custody-calendar-template/">ready-made {year} calendars</a>, which are PDFs you can save.</p>
{disclaimer}
</div>"""
