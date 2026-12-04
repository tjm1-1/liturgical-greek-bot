"""Checks for every pull request: the data files are well formed and every lesson day builds."""
import datetime, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import send_lesson

bad = []

def load(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as f:
        return json.load(f)

pages = load("data.json")
nums = sorted(p["num"] for p in pages if p.get("num"))
if nums != list(range(1, 25)):
    bad.append(f"data.json: expected lessons 1 to 24, found {nums}")
for p in pages:
    for b in p["blocks"]:
        if b["t"] == "greek":
            for r in b["rows"]:
                if len(r) != 3 or not all(isinstance(c, str) for c in r) or not r[0].strip():
                    bad.append(f"data.json {p['id']}, card '{b.get('cap')}': a row needs Greek, transliteration and gloss: {r}")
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

for i, s in enumerate(load("services.json"), 1):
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
for name in ("send_lesson.py", "bot.py"):
    with open(os.path.join(ROOT, name), encoding="utf-8") as f:
        if re.search("[\u0370-\u03ff\u1f00-\u1fff]", f.read()):
            bad.append(f"{name}: Greek letters in the code. Greek that is sent has to come from data.json.")

sys.path.insert(0, os.path.join(ROOT, "tools"))
import check_names
bad += [f"{x}: a blocked name. Call the owner tjm1-1." for x in check_names.check_files()]

print("\n".join(bad) if bad else "data checks passed")
sys.exit(1 if bad else 0)
