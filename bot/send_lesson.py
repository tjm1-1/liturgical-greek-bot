#!/usr/bin/env python3
"""Send the day's Greek lesson to Telegram.
Usage: send_lesson.py [YYYY-MM-DD] [--dry]
Reads token and chat id from token.txt / chat_id.txt next to this file."""
import json, sys, os, datetime, html, urllib.request, urllib.parse
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)   # data.json and the workflow's token files are at the top of the repo
sys.path.insert(0, os.path.join(ROOT, "calendar"))
import churchcal, parish

COURSE = parish.P.course_page  # this, the channel's start, the bot's link and the Sunday wording come from parish.json
DCS = "https://dcs.goarch.org"
CHANNEL_START = parish.P.channel_start  # Week 1 of the public channel; the bot uses each person's own start
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
BOOK = html.escape(parish.P.service_book)  # as in "Follow along in the service book"
SUNDAY_TIMES = f"Orthros {parish.clock(parish.P.orthros, ampm=False)}, Liturgy {parish.clock(parish.P.liturgy, ampm=False)}."
BOT = parish.P.bot  # the personal bot, named in the channel's closing post
# The feast add-ons in data.json, by the calendar's key for the day each one leads up to. An add-on goes
# out once, ADDON_LEAD days before that day, to the channel and to everyone who gets the daily lesson.
ADDONS = {"nativity": "addon-a", "theophany": "addon-b", "lent": "addon-c"}
ADDON_LEAD = 7
WEEKS = 24  # the lessons, one a week. After them the course goes on, each week with the hymn of its Sunday.
# Where the apolytikion of a great feast is kept, by the calendar's key for the feast: the page of data.json
# and, where that page has other texts too, the title of the card. A feast that is not listed has a page of
# its own, feast-<key>. The first day of Great Lent has a key in the calendar but is not a feast.
FEAST_PAGES = {"nativity": ("addon-a", None), "theophany": ("addon-b", None),
               "pascha": ("lesson-7", "The Paschal troparion")}
NOT_FEASTS = {"lent"}
# Sundays of the movable cycle with an apolytikion of their own in place of the resurrection apolytikion of
# the tone, by days from Pascha: the page of data.json that holds it. Thomas Sunday sings its own apolytikion
# (Chant Stand, Divine Liturgy of April 19, 2026), not the Mode 1 resurrection apolytikion.
SUNDAY_PAGES = {7: "sunday-thomas", -28: "feast-cross"}  # -28: the Sunday of the Holy Cross in Great Lent
# How many days after a great feast its apolytikion is still sung at a Sunday Liturgy: up to the leave-taking
# of the feast, as the Chant Stand prints the Sundays of 2026 (for example the Sunday after Transfiguration
# and the two after Dormition sing the feast's apolytikion; the Sunday after the New Year does not). A feast
# that is not listed is sung only on a Sunday that falls on its day.
AFTERFEAST = {"nativity": 6, "theophany": 8, "presentation": 7, "annunciation": 1, "transfiguration": 7,
              "dormition": 8, "beheading": 1, "nativity-theotokos": 4, "cross": 7, "entry": 4,
              "ascension": 8, "pentecost": 6}
# One day's services on the Digital Chant Stand, with the date as YYYYMMDD. December 6, 2026 is
# https://dcs.goarch.org/goa/dcs/indexes/20261206.html. The address opened on December 4, 2026 for
# December 6, 13 and 25, 2026 and for January 3, May 2 and June 20, 2027. The Chant Stand keeps a day from
# about a month before today to about six months ahead, so the link is only given for a day that is coming.
DCS_DAY = DCS + "/goa/dcs/indexes/{:%Y%m%d}.html"
NO_ROWS, NO_TEXT = "No new rows today.", "No new text this week."
e = html.escape

def items(lesson):
    out = []
    for b in lesson["blocks"]:
        if b["t"] == "greek":
            for r in b["rows"]:
                out.append((b.get("cap") or "", "g", r))
        elif b["t"] == "table":
            for r in b["rows"]:
                out.append((b.get("cap") or "", "t", r))
    return out

def fmt_item(kind, r):
    if kind == "g":
        return f"<b>{e(r[0])}</b>\n" + (f"<i>{e(r[1])}</i>\n" if r[1] else "") + e(r[2])
    return f"<b>{e(r[0])}</b> · " + " · ".join(e(c) for c in r[1:])

def chunk(lst, n, i):
    k, m = divmod(len(lst), n)
    s = i * k + min(i, m)
    return lst[s:s + k + (1 if i < m else 0)]

def cards(rows):
    """Rows as a message shows them: each with its transliteration and gloss, under the title of its card."""
    out, cap = [], None
    for c, kind, r in rows:
        if c and c != cap:
            out.append(f"\n<u>{e(c)}</u>")
            cap = c
        out.append(fmt_item(kind, r))
    return out

_pages, _review = {}, []  # data.json by page id, and the rows for review: read once, however many lessons a run builds

def pages():
    """Every page of data.json, by its id."""
    if not _pages:
        with open(os.path.join(ROOT, "data.json"), encoding="utf-8") as f:
            _pages.update((p["id"], p) for p in json.load(f))
    return _pages

def lesson(week):
    return next(p for p in pages().values() if p.get("num") == week)

def hymn(page_id, cap=None):
    """The Greek texts on a page of data.json, or on one card of it. None if they are not there."""
    blocks = pages().get(page_id, {}).get("blocks", [])
    return [b for b in blocks if b["t"] == "greek" and cap in (None, b.get("cap"))] or None

def hymn_of_week(sunday):
    """The text of the week that ends on this Sunday, for the weeks after the lessons: a list of Greek
    texts from data.json, empty if the week has no new text.

    This follows what the Chant Stand prints for the Sunday's Divine Liturgy. A Sunday with an apolytikion of
    its own (SUNDAY_PAGES) comes first. Then a great feast on the Sunday, or on a day before it whose
    afterfeast still covers the Sunday (AFTERFEAST): its apolytikion, the nearest feast if there are two.
    Otherwise it is the resurrection apolytikion of the Sunday's tone, page tone-<n>. A feast or tone whose
    page data.json does not have is passed over, and so is a Sunday without a tone."""
    own = hymn(SUNDAY_PAGES.get(churchcal.day(sunday)["paschaOffset"], ""))
    if own:
        return own
    for back in range(max(AFTERFEAST.values()) + 1):
        key = churchcal.day(sunday - datetime.timedelta(days=back))["feastKey"]
        found = (key and key not in NOT_FEASTS and back <= AFTERFEAST.get(key, 0)
                 and hymn(*FEAST_PAGES.get(key, (f"feast-{key}", None))))
        if found:
            return found
    tone = churchcal.day(sunday)["tone"]
    return tone and hymn(f"tone-{tone}") or []

def review(day):
    """Two rows to go over again on this day, taken in turn from the Greek texts of the lessons.

    They depend on the date alone, so everyone gets the same two on the same day. Monday to Friday move
    on by two rows a day, from the first row of Lesson 1 on the Monday the channel's first week after the
    lessons begins. A Saturday or Sunday has Friday's again: the calendar week has no review on those days."""
    if not _review:
        for n in range(1, WEEKS + 1):
            _review.extend((f"Review · Lesson {n}: {c}", kind, r) for c, kind, r in items(lesson(n)) if kind == "g")
    first = CHANNEL_START + datetime.timedelta(weeks=WEEKS)
    weeks, wd = divmod((day - first).days + first.weekday(), 7)  # counted from the Monday of that week
    at = 2 * (5 * weeks + min(wd, 4))
    return [_review[(at + i) % len(_review)] for i in range(2)]

def after_the_lessons(day, first):
    """What a day of a week after the lessons is built from: the week's text, as a lesson of its own, and
    the day's review rows. first is the first day of the course week.

    The week follows the first Sunday on or after its first day, the same Sunday all week. That Sunday's
    name heads every lesson of the week, or its tone if it has no name, and its hymn is the week's text."""
    sunday = first + datetime.timedelta(days=(6 - first.weekday()) % 7)
    c = churchcal.day(sunday)
    title = c["sunday"] or c["toneName"] or f"Sunday, {sunday:%B} {sunday.day}"
    return {"title": title, "blocks": hymn_of_week(sunday)}, review(day)

def build(day, start=CHANNEL_START):
    delta = (day - start).days
    if delta < 0:
        return []
    week, wd = delta // 7 + 1, delta % 7
    if week > WEEKS:
        L, again = after_the_lessons(day, start + datetime.timedelta(weeks=week - 1))
    else:
        L, again = lesson(week), []
    # Someone going at their own pace can be off the calendar week. Their lessons are then headed
    # by number, and the two weekend lessons below still go by the real weekend.
    name = DAYS[wd] if wd == day.weekday() else f"Day {wd + 1}"
    head = f"<b>Week {week} · {name}</b> · {e(L['title'])}"
    foot = f'\n\n<a href="{COURSE}">Course page</a>'
    if wd <= 3:
        part = chunk(items(L), 4, wd)
        new = f"New rows {wd+1} of 4" if part else NO_ROWS if items(L) else NO_TEXT
        msgs = [head + f"\n{new}" + "\n" + "\n\n".join(cards(part + again))]
    elif wd == 4:
        body, cap = [], None
        for c, kind, r in items(L):
            if kind != "g":
                continue
            if c != cap:
                body.append(f"\n<u>{e(c)}</u>")
                cap = c
            body.append(e(r[0]) + (f"\n<i>{e(r[1])}</i>" if r[1] else ""))
        msgs = [head + "\nRead the whole lesson aloud, transliteration covered. Record and compare with the livestream.\n" + "\n".join(body)]
        if week > WEEKS:  # the week's text in place of a lesson, if the week has one, then the day's review rows
            aloud = "Read the whole text aloud, transliteration covered. Record and compare with the livestream.\n" + "\n".join(body)
            msgs = [head + "\n" + (aloud if body else NO_TEXT) + "\n" + "\n\n".join(cards(again))]
    elif wd == 5 and week > WEEKS:
        sun = day + datetime.timedelta(days=(6 - day.weekday()) % 7 or 7)  # the next real Sunday
        c = churchcal.day(sun)
        about = "".join(f", {e(x)}" for x in ("; ".join(x for x in (c["sunday"], c["feast"]) if x), c["toneName"]) if x)
        msgs = [head + f"\nPreview Sunday {sun:%b} {sun.day}{about}: open that day on the Digital Chant Stand and read the apolytikion, the Epistle and the Gospel.\n{DCS_DAY.format(sun)}"]
    elif wd == 5:
        sun = day + datetime.timedelta(days=(6 - day.weekday()) % 7 or 7)  # the next real Sunday
        c = churchcal.day(sun)
        about = "; ".join(x for x in (c["sunday"], c["feast"]) if x)
        about = (f", {e(about)}" if about else "") + (f", {c['toneName']}" if c["tone"] else "")
        msgs = [head + f"\nPreview Sunday {sun:%b} {sun.day}{about}: open that Liturgy on the Digital Chant Stand and read the apolytikion and the first lines of the Gospel.\n{DCS}"]
    elif day.weekday() == 6:
        msgs = [head + f"\nNo new cards. {SUNDAY_TIMES} Follow along in {BOOK}, then note which fixed texts you followed without the English."]
    else:  # the week's last lesson on a day that is not a Sunday: no service times
        msgs = [head + f"\nNo new cards. On Sunday, follow along in {BOOK}, then note which fixed texts you followed without the English."]
    msgs[-1] += foot
    # split anything over Telegram's 4096 limit on blank lines
    out = []
    for m in msgs:
        while len(m) > 4000:
            cut = m.rfind("\n\n", 0, 4000)
            cut = cut if cut > 0 else m.rfind("\n", 0, 4000)
            out.append(m[:cut]); m = m[cut:].lstrip("\n")
        out.append(m)
    return out

_addon = {}  # the day last asked about -> its messages, so a run works them out once

def addon(day):
    """The feast add-on that goes out on this day, as a list of messages: the Christmas apolytikion a
    week before December 25, the Theophany apolytikion a week before January 6, and the Akathist
    kontakion a week before Great Lent begins. An empty list on every other day."""
    if day not in _addon:
        _addon.clear()
        _addon[day] = []
        page_id = ADDONS.get(churchcal.day(day + datetime.timedelta(days=ADDON_LEAD)).get("feastKey"))
        page = pages().get(page_id)
        if page:
            _addon[day] = [f"<b>{e(page.get('kicker') or 'Add-on')} · {e(page['title'])}</b>"
                           + (f"\n{e(page['sub'])}" if page.get("sub") else "") + "\n" + "\n\n".join(cards(items(page)))
                           + f'\n\n<a href="{COURSE}">Course page</a>']
    return list(_addon[day])

def closing(day, start=CHANNEL_START):
    """The channel's note on the day after the last week of lessons: the course goes on, Sunday by Sunday.
    It goes out ahead of that day's lesson. An empty list on every other day."""
    if (day - start).days != WEEKS * 7:
        return []
    return ["<b>The course goes on</b>\n"
            f"The {WEEKS} weeks of lessons are done. From today each week follows its Sunday: the hymn of that Sunday, "
            "a few rows a day, and two rows from the lessons to go over again.\n\n"
            f'To take the lessons from Week 1 at your own pace, open <a href="{BOT}">@{BOT.rsplit("/", 1)[-1]}</a> and tap Start. '
            f'Every lesson is on the <a href="{COURSE}">course page</a>.']

def send(text):
    tok = open(os.path.join(ROOT, "token.txt")).read().strip()
    chat = open(os.path.join(ROOT, "chat_id.txt")).read().strip()
    q = urllib.parse.urlencode({"chat_id": chat, "text": text, "parse_mode": "HTML",
                                "disable_web_page_preview": "true"}).encode()
    with urllib.request.urlopen(f"https://api.telegram.org/bot{tok}/sendMessage", q) as r:
        res = json.load(r)
    if not res.get("ok"):
        raise SystemExit(res)

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    try:
        day = (datetime.date.fromisoformat(args[0]) if args
               else datetime.datetime.now(ZoneInfo(parish.P.timezone)).date())
    except ZoneInfoNotFoundError:
        raise SystemExit("No time zone data found. Run: pip install tzdata (on Windows: py -m pip install tzdata)")
    msgs = build(day)
    if msgs:  # the note that the course goes on, and a feast add-on, come before the day's lesson
        msgs = closing(day) + addon(day) + msgs
    stamp = os.path.join(ROOT, "last_sent.txt")
    dry = "--dry" in sys.argv
    if dry:
        sys.stdout.reconfigure(encoding="utf-8")  # the preview prints Greek, whatever the computer's own encoding
    if not dry and "--force" not in sys.argv and os.path.exists(stamp) and open(stamp).read().strip() == str(day):
        raise SystemExit(f"{day}: already sent")
    for m in msgs:
        print(m, "\n---") if "--dry" in sys.argv else send(m)
    if not dry:
        open(stamp, "w").write(str(day))
    print(f"{day}: {len(msgs)} message(s){' (dry run)' if '--dry' in sys.argv else ' sent'}")
