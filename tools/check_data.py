"""Checks for every pull request: the data files are well formed and every lesson day builds."""
import datetime, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "bot"), os.path.join(ROOT, "calendar")]
import send_lesson

bad = []

def load(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as f:
        return json.load(f)

pages = load("data.json")
nums = sorted(p["num"] for p in pages if p.get("num"))
if nums != list(range(1, 25)):
    bad.append(f"data.json: expected lessons 1 to 24, found {nums}")

# The hymns of the weeks after Week 24: pages tone-1 to tone-8, the Sunday resurrection apolytikion of each tone.
import unicodedata
import churchcal
sys.stdout.reconfigure(encoding="utf-8")  # a message below may quote Greek: print it whatever the computer's own encoding

def hymn_page(p):
    """What every page of a hymn of the week needs, whatever the hymn."""
    out, where = [], f"data.json {p['id']}"
    if p.get("num"):
        out.append(f"{where}: it must not have num, or it would count as one of lessons 1 to 24")
    blocks = [b for b in p["blocks"] if b["t"] == "greek"]
    if not blocks:
        out.append(f"{where}: no Greek text")
    for b in blocks:
        card = f"{where}, card '{b.get('cap')}'"
        if not (str(b.get("src") or "").startswith("https://dcs.goarch.org/") or b.get("bnote")):
            out.append(f"{card}: src must be the link to the Digital Chant Stand page the text came from (or bnote, the parish book page)")
        if ("tr" in b) != ("el" in b):  # where both are there, the check further down compares them
            out.append(f"{card}: tr and el go together: the English, and the same English one line per row")
        for r in b.get("rows", []):
            g = r[0] if isinstance(r, list) and r and isinstance(r[0], str) else ""
            if unicodedata.normalize("NFC", g) != g or "\u2019" in g or "'" in g:
                out.append(f"{card}: the Greek must use the same characters as the lessons (accents in NFC, the elision mark U+02BC): {g}")
    return out

def lines(p):
    return [r[0] for b in p["blocks"] if b["t"] == "greek" for r in b.get("rows", []) if isinstance(r, list) and r]

l23 = next((p for p in pages if p.get("num") == 23), {"blocks": []})
openings = next((b["rows"] for b in l23["blocks"] if b["t"] == "table" and b.get("head", [None])[-1] == "Mode"), [])
mode1 = next((b for b in l23["blocks"] if b["t"] == "greek" and openings and b["rows"] and b["rows"][0][0] == openings[0][0]), None)
tone_pages = [p for p in pages if p["id"].startswith("tone-")]
if tone_pages and (len(openings) != 8 or mode1 is None):
    bad.append("data.json lesson-23: its table of the eight opening words and its Mode 1 apolytikion were not found, so the tone pages could not be compared with them")
feast_keys = {k for k, _ in churchcal.FIXED.values()} | set(churchcal.MOVABLE_KEYS.values())
for p in (p for p in pages if p["id"].startswith("feast-")):
    bad += hymn_page(p)
    if p["id"][6:] not in feast_keys:
        bad.append(f"data.json {p['id']}: feast-<key> needs a feast key that churchcal gives")
for p in (p for p in pages if p["id"].startswith("sunday-")):
    bad += hymn_page(p)
for k, v in send_lesson.SUNDAY_PAGES.items():
    if v not in {p["id"] for p in pages}:
        bad.append(f"send_lesson.py SUNDAY_PAGES: no page {v} in data.json")
for p in tone_pages:
    bad += hymn_page(p)
    n = p["id"][5:]
    if n not in list("12345678"):
        bad.append(f"data.json {p['id']}: the tone pages are tone-1 to tone-8")
        continue
    if p.get("title") != churchcal.TONE_NAMES[int(n) - 1]:
        bad.append(f"data.json {p['id']}: the title must be the tone's name as churchcal gives it, {churchcal.TONE_NAMES[int(n) - 1]}")
    if len(openings) == 8 and not (lines(p) and lines(p)[0].rstrip(",.·") == openings[int(n) - 1][0]):
        bad.append(f"data.json {p['id']}: the first line must be the opening words Lesson 23 gives for this tone, {openings[int(n) - 1][0]}")
    if n == "1" and mode1 is not None:
        b = next((b for b in p["blocks"] if b["t"] == "greek"), {})
        if [r[0] for r in b.get("rows", [])] != [r[0] for r in mode1.get("rows", [])]:
            bad.append("data.json tone-1: its Greek lines must be the same as the Mode 1 apolytikion in Lesson 23")

for p in pages:
    for b in p["blocks"]:
        if b["t"] == "greek":
            for r in b["rows"]:
                if len(r) != 3 or not all(isinstance(c, str) for c in r) or not r[0].strip():
                    bad.append(f"data.json {p['id']}, card '{b.get('cap')}': a row needs Greek, transliteration and gloss: {r}")
            who = b.get("who")
            if not isinstance(who, list) or len(who) != len(b["rows"]) or not who or not who[0]:
                bad.append(f"data.json {p['id']}, card '{b.get('cap')}': who needs one entry per row, naming the speaker on the first row")
            el, en = b.get("el"), b.get("book") or b.get("tr", "")
            if el is not None and (len(el) != len(b["rows"]) or " ".join(x for x in el if x) != en):
                bad.append(f"data.json {p['id']}, card '{b.get('cap')}': el needs one line per row, and its lines joined must give the English exactly")

import parish
bad += parish.read()[1]
try:
    import zoneinfo
    zoneinfo.ZoneInfo(parish.P.timezone)
except Exception as ex:
    if zoneinfo.available_timezones():  # this computer knows time zones, so the name is wrong
        bad.append(f"parish.json, timezone: {type(ex).__name__}: {ex}")
    else:  # Windows without the tzdata package: nothing to check the name against
        print("No time zone data on this computer, so the time zone in parish.json was not checked. "
              "To check it: pip install tzdata (on Windows: py -m pip install tzdata)")
if parish.P.channel_start.weekday() != 0:
    bad.append(f"parish.json, channel_start: {parish.P.channel_start} is not a Monday")

for i, s in enumerate(load("bot/services.json"), 1):
    try:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s["date"]):
            raise ValueError("date must look like 2026-12-25")
        datetime.date.fromisoformat(s["date"])
        if not re.fullmatch(r"\d{1,2}:\d{2}", s["time"]):
            raise ValueError("time must look like 09:00")
        datetime.time(*map(int, s["time"].split(":")))
        if not s["name"].strip():
            raise ValueError("name is empty")
        if s.get("kind") not in (None, "orthros", "liturgy"):
            raise ValueError("kind must be orthros or liturgy, or left out")
    except (KeyError, ValueError, TypeError, AttributeError) as ex:
        bad.append(f"services.json entry {i}: {type(ex).__name__}: {ex}")

def lesson_day(n, start, whose=""):
    """Day n of a course that began on start, counted from 0: it has to build, and every message has to fit Telegram."""
    day = start + datetime.timedelta(days=n)
    try:
        msgs = send_lesson.build(day, start)
        if not msgs or any(not m.strip() or len(m) > 4096 for m in msgs):
            bad.append(f"lesson day {n + 1} ({day}){whose}: empty, or longer than Telegram's 4096 characters")
    except Exception as ex:
        bad.append(f"lesson day {n + 1} ({day}){whose}: {type(ex).__name__}: {ex}")

# The channel: every day of the 24 weeks and of the two years after them, then every 13th day up to ten years from the start.
start = send_lesson.CHANNEL_START
weeks24 = 24 * 7
two_years, ten_years = weeks24 + 731, (start.replace(year=start.year + 10) - start).days
for n in list(range(two_years)) + list(range(two_years, ten_years + 1, 13)):
    lesson_day(n, start)
# The bot counts each person's weeks from their own start, which can be any day of the week. For each of the other
# six: every day of the first ten weeks after Week 24, then every 11th day up to ten years from the start.
for shift in range(1, 7):
    own = start + datetime.timedelta(days=shift)
    for n in list(range(weeks24, weeks24 + 70)) + list(range(weeks24 + 70, ten_years + 1, 11)):
        lesson_day(n, own, f", for a course that began on a {own:%A}")

# Every line of Greek that is sent comes from data.json. None is written in the code.
for name in ("bot/send_lesson.py", "bot/bot.py"):
    with open(os.path.join(ROOT, name), encoding="utf-8") as f:
        if re.search("[\u0370-\u03ff\u1f00-\u1fff]", f.read()):
            bad.append(f"{name}: Greek letters in the code. Greek that is sent has to come from data.json.")

sys.path.insert(0, os.path.join(ROOT, "tools"))
import format_data
with open(os.path.join(ROOT, "data.json"), encoding="utf-8") as f:
    _text = f.read()
    if _text != format_data.formatted(_text):
        bad.append("data.json is not in the standard layout. Run: python3 tools/format_data.py")
import check_names
bad += [f"{x}: a blocked name. Call the owner tjm1-1." for x in check_names.check_files()]

print("\n".join(bad) if bad else "data checks passed")
sys.exit(1 if bad else 0)
