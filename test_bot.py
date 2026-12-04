"""python3 test_bot.py: the bot's scheduled sends, with a stand-in for Telegram. Nothing is sent."""
import contextlib, datetime as dt, io, json, os, sys, tempfile, urllib.error
import bot

bad = 0
def eq(what, got, want):
    global bad
    if got != want:
        bad += 1
        print("FAIL", what, "got", got, "want", want)

sent, fail = [], set()  # (chat, first line) of each message accepted; chats whose sends fail
def say(chat, text, kb=None):
    if chat == "blocked":
        raise bot.Blocked("bot was blocked by the user")
    if chat in fail:
        return None
    sent.append((chat, text.split("\n")[0]))
    return {"message_id": 1}
bot.say = say
bot.time.sleep = lambda s: None

def at(day, hh, mm):
    return dt.datetime.combine(day, dt.time(hh, mm), bot.TZ)

def with_services(text):
    """Point the bot at a services.json holding this text."""
    d = tempfile.mkdtemp()
    with open(os.path.join(d, "services.json"), "w", encoding="utf-8") as f:
        f.write(text)
    bot.HERE, bot._services = d, None

def next_run():
    """What a new run starts with: nothing remembered about failed sends."""
    bot._failed.clear()

def subs(*chats, start):
    return {"subs": {c: {"s": start.isoformat(), **bot.DEFAULTS} for c in chats}, "rem": []}

MON, TUE, LATER = dt.date(2026, 12, 7), dt.date(2026, 12, 8), dt.date(2027, 1, 4)
with_services("[]")

# A lesson that fails to send is not marked as sent. It waits for the next run and goes out then.
state = subs("a", start=MON)
fail.add("a")
eq("failed lesson: nothing to save", bot.due(state, at(MON, 8, 56)), False)
eq("failed lesson: not marked", state["subs"]["a"].get("ls"), None)
fail.clear()
eq("same run: not tried again", (bot.due(state, at(MON, 8, 57)), sent), (False, []))
next_run()
eq("next run: something to save", bot.due(state, at(MON, 9, 1)), True)
eq("next run: marked", state["subs"]["a"].get("ls"), MON.isoformat())
eq("no second copy", (bot.due(state, at(MON, 9, 2)), [c for c, _ in sent]), (False, ["a"]))

# The closing message turns lessons off only once it has been delivered.
state = subs("a", start=MON - dt.timedelta(days=24 * 7))
fail.add("a")
bot.due(state, at(MON, 9, 30))
eq("closing message failed: lessons stay on", state["subs"]["a"]["l"], True)
fail.clear()
next_run()
bot.due(state, at(MON, 9, 35))
eq("closing message delivered: lessons off", state["subs"]["a"]["l"], False)

# A reminder goes again only to the people it failed for.
with_services(json.dumps([{"date": "2026-12-08", "time": "09:00", "name": "Sts. Peter & Paul"}]))
state = subs("a", "b", "c", start=LATER)
del sent[:]
fail.add("b")
bot.due(state, at(TUE, 8, 45))
eq("reminder: first pass", [c for c, _ in sent], ["a", "c"])
eq("reminder: not marked done", state["rem"], [])
fail.clear()
next_run()
bot.due(state, at(TUE, 8, 50))
eq("reminder: the next run sends it to b alone", [c for c, _ in sent], ["a", "c", "b"])
eq("reminder: marked done", (len(state["rem"]), "rp" in state), (1, False))
eq("reminder: name escaped", sent[0][1], "<b>Sts. Peter &amp; Paul</b> starts at 9:00 AM.")
bot.due(state, at(TUE, 8, 55))
eq("reminder: not sent again", len(sent), 3)

# The clock time in a reminder.
for hhmm, want in (("09:00", "9:00 AM"), ("10:00", "10:00 AM"), ("12:05", "12:05 PM"), ("18:00", "6:00 PM")):
    with_services(json.dumps([{"date": "2026-12-08", "time": hhmm, "name": "X"}]))
    state = subs("a", start=LATER)
    del sent[:]
    h, m = map(int, hhmm.split(":"))
    bot.due(state, at(TUE, h, m) - bot.LEAD)
    eq("clock time " + hhmm, sent and sent[0][1], f"<b>X</b> starts at {want}.")

# Someone who blocked the bot is removed.
state = subs("blocked", start=MON)
eq("blocked: something to save", bot.due(state, at(MON, 8, 56)), True)
eq("blocked: removed", state["subs"], {})

# A bad entry in services.json is skipped with a warning. The other entries and the lessons still go out.
with_services('[{"date": "2026-12-08", "time": "10am", "name": "A"},'
              ' {"date": "12/08/2026", "time": "10:00", "name": "B"},'
              ' {"date": "2026-12-08", "time": "10:00"}, "C",'
              ' {"date": "2026-12-08", "time": "18:00", "name": "Vespers", "kind": "liturgy"}]')
out = io.StringIO()
with contextlib.redirect_stdout(out):
    eq("bad entries skipped", [(name, kind) for _, kind, name, _ in bot.services_on(TUE)], [("Vespers", "d")])
eq("one warning for each bad entry", out.getvalue().count("skipped"), 4)
for text in ('[{"date": "2026-12-08", "time": "10:00", "name": "A"},]', '{"date": "2026-12-08"}', ""):
    with_services(text)
    with contextlib.redirect_stdout(io.StringIO()):
        eq("unreadable file: no services, no error", bot.services_on(TUE), [])
state = subs("a", start=MON)
del sent[:]
bot.due(state, at(TUE, 8, 56))
eq("the lesson still goes out", [c for c, _ in sent], ["a"])

# Off the calendar week, lessons are headed by number and the two weekend lessons go by the real weekend.
def lesson(day, start):
    """The heading and the rest of the lesson built for this day, for someone whose Week 1 began on start."""
    text = bot.send_lesson.build(day, start)[0]
    return text.split("</b>")[0].replace("<b>", ""), text

SUN = MON + dt.timedelta(days=6)                # Sunday, December 13, 2026
for n, name in enumerate(bot.send_lesson.DAYS):
    eq("on the calendar week: headed " + name, lesson(MON + dt.timedelta(days=n), MON)[0], "Week 1 · " + name)
eq("on the calendar week: Saturday previews the next day", "Preview Sunday Dec 13" in lesson(SUN - dt.timedelta(days=1), MON)[1], True)
eq("on the calendar week: Sunday has the service times", "Orthros 9:00, Liturgy 10:00" in lesson(SUN, MON)[1], True)
early = MON - dt.timedelta(days=1)              # one /next: Week 1 began a day early, on a Sunday
head, text = lesson(MON + dt.timedelta(days=4), early)
eq("a day ahead: Friday brings day 6", head, "Week 1 · Day 6")
eq("a day ahead: the preview names the real next Sunday", "Preview Sunday Dec 13" in text, True)
head, text = lesson(SUN - dt.timedelta(days=1), early)
eq("a day ahead: Saturday brings day 7", head, "Week 1 · Day 7")
eq("a day ahead: no service times on a Saturday", ("Orthros" in text, "No new cards. On Sunday, follow along" in text), (False, True))
eq("a day ahead: Sunday brings day 1 of Week 2", lesson(SUN, early)[0], "Week 2 · Day 1")
head, text = lesson(SUN, TUE)                   # a day behind: day 6 falls on a Sunday
eq("a day behind: Sunday brings day 6", head, "Week 1 · Day 6")
eq("a day behind: the preview is for the Sunday after", "Preview Sunday Dec 20" in text, True)
eq("a day behind: Monday brings day 7, without service times", "Orthros" in lesson(SUN + dt.timedelta(days=1), TUE)[1], False)

# A server error from Telegram is tried again.
calls = []
def urlopen(url, data, timeout):
    calls.append(url)
    if len(calls) < 3:
        raise urllib.error.HTTPError(url, 502, "Bad Gateway", None, io.BytesIO(b'{"description": "Bad Gateway"}'))
    return io.BytesIO(b'{"ok": true, "result": {"message_id": 7}}')
bot.urllib.request.urlopen = urlopen
with contextlib.redirect_stdout(io.StringIO()):
    eq("server error: tried again", bot.api("sendMessage", chat_id="a", text="x"), {"message_id": 7})
eq("server error: three tries", len(calls), 3)

print(f"{bad} failed" if bad else "all bot checks passed")
sys.exit(1 if bad else 0)
