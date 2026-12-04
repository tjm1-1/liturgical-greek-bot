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

start = send_lesson.CHANNEL_START
for n in range(24 * 7):
    day = start + datetime.timedelta(days=n)
    try:
        msgs = send_lesson.build(day, start)
        if not msgs or any(not m.strip() or len(m) > 4096 for m in msgs):
            bad.append(f"lesson day {n + 1} ({day}): empty, or longer than Telegram's 4096 characters")
    except Exception as ex:
        bad.append(f"lesson day {n + 1} ({day}): {type(ex).__name__}: {ex}")

sys.path.insert(0, os.path.join(ROOT, "tools"))
import check_names
bad += [f"{x}: a blocked name. Call the owner tjm1-1." for x in check_names.check_files()]

print("\n".join(bad) if bad else "data checks passed")
sys.exit(1 if bad else 0)
