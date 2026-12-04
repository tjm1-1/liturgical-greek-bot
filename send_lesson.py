#!/usr/bin/env python3
"""Send the day's Greek lesson to Telegram.
Usage: send_lesson.py [YYYY-MM-DD] [--dry]
Reads token and chat id from token.txt / chat_id.txt next to this file."""
import json, sys, os, datetime, html, urllib.request, urllib.parse
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import churchcal

HERE = os.path.dirname(os.path.abspath(__file__))
COURSE = "https://tjm1-1.github.io/liturgical-greek-bot/study/"
DCS = "https://dcs.goarch.org"
CHANNEL_START = datetime.date(2026, 11, 30)  # Week 1 of the public channel; the bot uses each person's own start
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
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

def build(day, start=CHANNEL_START):
    data = json.load(open(os.path.join(HERE, "data.json"), encoding="utf-8"))
    lessons = {x["num"]: x for x in data if x.get("num")}
    delta = (day - start).days
    if delta < 0:
        return []
    week, wd = delta // 7 + 1, delta % 7
    if week > 24:
        return []
    L = lessons[week]
    # Someone going at their own pace can be off the calendar week. Their lessons are then headed
    # by number, and the two weekend lessons below still go by the real weekend.
    name = DAYS[wd] if wd == day.weekday() else f"Day {wd + 1}"
    head = f"<b>Week {week} · {name}</b> · {e(L['title'])}"
    foot = f'\n\n<a href="{COURSE}">Course page</a>'
    if wd <= 3:
        part = chunk(items(L), 4, wd)
        body, cap = [], None
        for c, kind, r in part:
            if c and c != cap:
                body.append(f"\n<u>{e(c)}</u>")
                cap = c
            body.append(fmt_item(kind, r))
        msgs = [head + f"\nNew rows {wd+1} of 4" + "\n" + "\n\n".join(body)]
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
    elif wd == 5:
        sun = day + datetime.timedelta(days=(6 - day.weekday()) % 7 or 7)  # the next real Sunday
        c = churchcal.day(sun)
        about = "; ".join(x for x in (c["sunday"], c["feast"]) if x)
        about = (f", {e(about)}" if about else "") + (f", {c['toneName']}" if c["tone"] else "")
        msgs = [head + f"\nPreview Sunday {sun:%b} {sun.day}{about}: open that Liturgy on the Digital Chant Stand and read the apolytikion and the first lines of the Gospel.\n{DCS}"]
    elif day.weekday() == 6:
        msgs = [head + "\nNo new cards. Orthros 9:00, Liturgy 10:00. Follow along in the red book, then note which fixed texts you followed without the English."]
    else:  # the week's last lesson on a day that is not a Sunday: no service times
        msgs = [head + "\nNo new cards. On Sunday, follow along in the red book, then note which fixed texts you followed without the English."]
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

def send(text):
    tok = open(os.path.join(HERE, "token.txt")).read().strip()
    chat = open(os.path.join(HERE, "chat_id.txt")).read().strip()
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
               else datetime.datetime.now(ZoneInfo("America/Los_Angeles")).date())
    except ZoneInfoNotFoundError:
        raise SystemExit("No time zone data found. Run: pip install tzdata (on Windows: py -m pip install tzdata)")
    msgs = build(day)
    stamp = os.path.join(HERE, "last_sent.txt")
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
