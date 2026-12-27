# Instructions for Claude sessions in this repo

This repo is the public legal and support website for Evenstep, a co-parenting app. It's published by GitHub Pages from the repo root on `main`. The founder is non-technical and works from a phone only, so explain in plain English.

- Edit only `src/` (content, styles, `src/tools/build.py`). Then run `python3 src/tools/build.py`, which rebuilds the root pages and prints any leftover `[brackets]`. Never hand-edit the built HTML.
- Before pushing, check the pages in Chromium (Playwright) at 360 px and 1280 px, with the browser set to light and to dark (the site is light only since 7 Nov 2026, so both must show the light colours):
  - no sideways scroll;
  - only local requests;
  - one h1 per page;
  - every link and section anchor resolves.
- Legal pages need a version, a "Last updated" date and a line under Changes for every change. Copy changed text back into `launch-handoff/03`–`06` in the claude.ai project. Those copies keep the private founder notes, which never go on the site.
- Keep it free of cookies, analytics, outside requests and web fonts. The privacy policy promises no cookies, analytics or ads.
- Two pages have a script. The custody calendar maker (founder's go, 22 Dec 2026), `src/assets/js/calendar-maker.js`. It's our own, runs only in the visitor's browser, stores nothing and sends nothing; the choices sit after the "#" in the address. Any other script needs the founder's OK. After changing the maker, run `node --test src/tools/maker.test.cjs`, and check that the year still prints on one page for every country and start month, on Letter and A4.
- The other is `/check/`, which checks a sealed message record (founder's go, 27 Dec 2026): words and public keys in `src/tools/check.py`, the check in `src/assets/js/record-check.js`. The chosen file must never leave the browser: keep the page's Content-Security-Policy (`check.CSP`, no requests at all), and use no outside code. After changing it, run `node --test src/tools/check.test.cjs`. Three things must hold for good, because people keep records for years:
  - `/check/` keeps working at this address (it's printed under every page of every sealed PDF), also after a move to another domain;
  - no public key is ever taken out of `check.KEYS`, only new ones added at the top;
  - version 1 records, such as those in `src/tools/samples/`, keep passing.
- The short app note near the top of the pages the Pinterest pins open (27 Dec 2026) is `app_note()` in `build.py`, placed by hand with `{{app:schedule}}`, `{{app:holiday}}`, `{{app:summer}}` or `{{app:costs}}`. It goes after the page's own button or first answer, never before, and the calendar maker has none (its app card follows the finished calendar). iPhones and iPads don't see it: one `@supports` line in `style.css` hides it. When the iPhone app is out, remove that line, add the App Store link, and reword "You'd both need Android" and every "iPhone coming soon" (`grep -n "iPhone coming soon" src -r`).
- The printables' PDFs and pictures (`src/assets/pdf/`, `src/assets/img/`) are made from the built pages: after a new year, a pattern or a print style change, run `python3 src/tools/build.py && python3 src/tools/pictures.py && python3 src/tools/build.py`.
- The holiday pages (`src/content/guides/holiday-custody-schedule/`) and the printable calendars are for one year. Each December:
  - move `CAL_YEAR` on in `src/tools/guides.py`; the tables, the weekend lists, the planner and the calendars follow (`src/tools/holidays.py`);
  - rewrite the sentences that name the old year or its dates by hand (`grep -rn 2027 src/content/guides src/tools`). Which parent has which holidays together changes every year, so check each one against the new weekend lists;
  - read the Texas, Utah and Indiana sources again, because odd and even years swap;
  - remake the PDFs and pictures as above, and update the dates in `src/tools/maker.test.cjs`.
- The logo, favicon and home-screen icon are the app's "e" (7 Nov 2026). `src/assets/app-icon-1024.png` is a copy of the Evenstep repo's `assets/images/ios-icon.png`; copy it again if the app icon changes.
- Read `launch-handoff/07 Website handover.md` in the claude.ai project for decisions, open items and what to change at the first tester release.
- Founder preferences: ask before decisions you're unsure about; have independent agents review legal or visible changes; take a git snapshot before big changes.
