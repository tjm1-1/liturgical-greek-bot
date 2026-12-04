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

# /next sends the next lesson not yet sent and skips none. Each check names the day of the course that went out:
# 0 is Week 1, day 1.
def cmd(state, text, day, chat="a"):
    bot.handle(state, {"message": {"chat": {"id": chat, "type": "private"}, "text": text}}, day)

def tap(state, data, day, chat="a"):
    bot.handle(state, {"callback_query": {"id": "q", "data": data,
                                          "message": {"message_id": 1, "chat": {"id": chat, "type": "private"}}}}, day)

def course_day(state, day, chat="a"):
    """The day of the course that went out on this date, or None if no lesson did."""
    sub = state["subs"][chat]
    return (day - dt.date.fromisoformat(sub["s"])).days if sub.get("ls") == day.isoformat() else None

WED, FRI, SAT = (MON + dt.timedelta(days=n) for n in (2, 4, 5))
real_api, bot.api = bot.api, lambda method, **params: {}

state = subs("a", start=MON)   # before the morning lesson
bot.due(state, at(MON, 8, 56))
cmd(state, "/next", TUE)
eq("/next before the morning lesson: Tuesday's own lesson", (course_day(state, TUE), state["subs"]["a"]["s"]), (1, MON.isoformat()))
del sent[:]
eq("the morning lesson does not go out twice", (bot.due(state, at(TUE, 8, 56)), sent), (False, []))
bot.due(state, at(WED, 8, 56))
eq("Wednesday follows", course_day(state, WED), 2)

state = subs("a", start=MON)   # after the morning lesson
for day in (MON, TUE):
    bot.due(state, at(day, 8, 56))
cmd(state, "/next", TUE)
eq("/next after the morning lesson: the one after it", course_day(state, TUE), 2)
cmd(state, "/next", TUE)
eq("/next again: the one after that", course_day(state, TUE), 3)
bot.due(state, at(WED, 8, 56))
eq("the morning lesson carries on from there", course_day(state, WED), 4)

for off, on in (("/pause", "/resume"), ("t:l", "t:l")):   # paused by command, or with the Daily lesson button
    state = subs("a", start=MON)
    for day in (MON, TUE):
        bot.due(state, at(day, 8, 56))
    (tap if off == "t:l" else cmd)(state, off, TUE)
    eq(off + ": lessons off", (state["subs"]["a"]["l"], bot.due(state, at(WED, 8, 56))), (False, False))
    cmd(state, "/next", FRI)
    eq(off + ", then /next three days later: Wednesday's lesson", course_day(state, FRI), 2)
    cmd(state, "/next", FRI)
    eq(off + ", /next again: Thursday's lesson", course_day(state, FRI), 3)
    eq(off + ": still paused", (state["subs"]["a"]["l"], bot.due(state, at(SAT, 8, 56))), (False, False))
    (tap if on == "t:l" else cmd)(state, on, SAT)
    bot.due(state, at(SAT, 8, 56))
    eq(on + ": picks up at Friday's lesson", (state["subs"]["a"]["l"], course_day(state, SAT)), (True, 4))

state = subs("a", start=MON)   # paused before that day's lesson, resumed the same day after /next
bot.due(state, at(MON, 8, 56))
cmd(state, "/pause", TUE)
cmd(state, "/next", TUE)
eq("paused before the lesson, /next: Tuesday's lesson", course_day(state, TUE), 1)
cmd(state, "/resume", TUE)
eq("resumed the same day: nothing more today", bot.due(state, at(TUE, 8, 56)), False)
bot.due(state, at(WED, 8, 56))
eq("and Wednesday's lesson the day after", course_day(state, WED), 2)

state = subs("a", start=LATER)   # Week 1 has not begun
tap(state, "t:l", MON)
tap(state, "t:l", WED)
eq("button off and on before Week 1: the start date stays", state["subs"]["a"]["s"], LATER.isoformat())
cmd(state, "/pause", MON)
cmd(state, "/next", TUE)
eq("/next before Week 1, paused: Week 1 begins now", (course_day(state, TUE), state["subs"]["a"]["l"]), (0, False))
cmd(state, "/next", TUE)
eq("and goes on to day 2", course_day(state, TUE), 1)
state = subs("a", start=MON)
cmd(state, "/pause", MON - dt.timedelta(days=3))
cmd(state, "/resume", TUE)
eq("paused before Week 1, resumed after its Monday: the next Monday", state["subs"]["a"]["s"], (MON + dt.timedelta(days=7)).isoformat())

state = subs("a", start=MON - dt.timedelta(days=24 * 7 - 1))   # the last day of the course
bot.due(state, at(MON, 8, 56))
before = dict(state["subs"]["a"])
del sent[:]
cmd(state, "/next", MON)
eq("/next after the last lesson: says so, changes nothing", (sent[0][1][:28], state["subs"]["a"]), ("You've finished all 24 weeks", before))

state = subs("a", start=MON)   # a pause date left over while lessons are on does not count
state["subs"]["a"]["pz"] = MON.isoformat()
for day in (MON, TUE, WED):
    bot.due(state, at(day, 8, 56))
cmd(state, "/next", WED)
eq("lessons on with an old pause date: /next sends the one after today's", course_day(state, WED), 3)
bot.api = real_api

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

# A feast add-on goes out once, a week before its feast, ahead of that day's lesson.
# The day after Week 24 the channel gets a closing post.
sl = bot.send_lesson
with_services("[]")
want = {dt.date(2026, 12, 18): "<b>Add-on A", dt.date(2026, 12, 30): "<b>Add-on B", dt.date(2027, 3, 8): "<b>Add-on C"}
year = [sl.CHANNEL_START + dt.timedelta(days=n) for n in range(366)]
eq("add-ons: a week before Christmas, Theophany and Lent, and on no other day",
   {d: sl.addon(d)[0].split(" · ")[0] for d in year if sl.addon(d)}, want)
for d in want:
    eq(f"add-on of {d}: one message that fits Telegram", [len(m) <= 4096 and "Course page" in m for m in sl.addon(d)], [True])
state = subs("a", "b", start=MON)
state["subs"]["b"]["l"] = False
del sent[:]
bot.due(state, at(dt.date(2026, 12, 18), 8, 56))
eq("the bot sends the add-on, then the lesson, to those with the daily lesson on",
   [(c, h.split(" · ")[0]) for c, h in sent], [("a", "<b>Add-on A"), ("a", "<b>Week 2")])
del sent[:]
bot.handle(state, {"message": {"chat": {"id": "a", "type": "private"}, "text": "/today"}}, dt.date(2026, 12, 18))
eq("/today repeats the lesson without the add-on", [h.split(" · ")[0] for _, h in sent], ["<b>Week 2"])
last = sl.CHANNEL_START + dt.timedelta(days=24 * 7)
eq("the channel's closing post: the day after Week 24 only", [len(sl.closing(last + dt.timedelta(days=n))) for n in (-1, 0, 1)], [0, 1, 0])
eq("the closing post links the bot and the course page", [x in sl.closing(last)[0] for x in (sl.BOT, sl.COURSE)], [True, True])

# The clock time in a reminder.
for hhmm, want in (("09:00", "9:00 AM"), ("10:00", "10:00 AM"), ("12:05", "12:05 PM"), ("18:00", "6:00 PM")):
    with_services(json.dumps([{"date": "2026-12-08", "time": hhmm, "name": "X"}]))
    state = subs("a", start=LATER)
    del sent[:]
    h, m = map(int, hhmm.split(":"))
    bot.due(state, at(TUE, h, m) - bot.LEAD)
    eq("clock time " + hhmm, sent and sent[0][1], f"<b>X</b> starts at {want}.")

# The subscriber list is saved with STATE_KEY, so the bot token can be changed. A list saved with the
# token's key is opened once more with that key and saved again with the new one.
import base64, types

def stored(state, key):
    """The list as it sits on the bot-state branch, encrypted with this key."""
    nonce = b"0" * 12
    return base64.b64encode(nonce + bot.AESGCM(key).encrypt(nonce, json.dumps(state).encode(), b"state"))

class Branch:
    """Stands in for git and the bot-state branch: gives load() the saved list and keeps what save() pushes."""
    def __init__(self, blob):
        self.blob, self.pushed = blob, None
    def __call__(self, *args, inp=None):
        out = b"abc123"
        if args[0] == "show":
            out = self.blob
        elif args[0] == "hash-object":
            self.pushed = inp.strip()
        return types.SimpleNamespace(returncode=0, stdout=out, stderr=b"")

real_git, people = bot.git, {"subs": {"a": {"s": MON.isoformat(), "l": True}}, "rem": []}
bot.TOKEN, bot.STATE_KEY = "the first token", ""
bot.git = Branch(stored(people, bot.keys()[0]))
eq("no STATE_KEY: the token's key opens the list", (bot.load()[0], bot.rekey), (people, False))
bot.STATE_KEY = "a long line that only the owner knows"
eq("STATE_KEY just set: the list still opens, to be saved again", (bot.load()[0], bot.rekey), (people, True))
bot.save(people, "abc123")
bot.git = Branch(bot.git.pushed)
bot.TOKEN = "a new token after /revoke"
eq("the token changed: STATE_KEY opens the list", (bot.load()[0], bot.rekey), (people, False))
bot.STATE_KEY = "some other line"
try:
    bot.load()
    eq("neither key fits: the run stops", "went on", "stopped")
except SystemExit as ex:
    eq("neither key fits: the run stops and says why", "cannot be opened" in str(ex), True)
bot.git, bot.TOKEN, bot.STATE_KEY, bot.rekey = real_git, "", "", False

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

# The parish's settings come from parish.json. With the file as it is, every label and message is unchanged.
import parish
eq("settings file: nothing wrong with it", parish.read()[1], [])
eq("button labels built from the settings", [label for _, label in bot.TOGGLES],
   ["Daily lesson, 8:56 AM", "Sunday Orthros reminder, 8:45", "Sunday Liturgy reminder, 9:45", "Feast-day service reminders"])
eq("the welcome names the lesson time", "every day at 8:56 AM Pacific, and" in bot.welcome({"s": MON.isoformat()}, MON), True)
eq("the Sunday lesson names the service times and the book",
   "No new cards. Orthros 9:00, Liturgy 10:00. Follow along in the red book, then" in bot.send_lesson.build(MON + dt.timedelta(days=6), MON)[0], True)
eq("the built-in Sunday services", [(k, name, f"{start:%H:%M}") for _, k, name, start in bot.services_on(MON + dt.timedelta(days=6))],
   [("o", "Sunday Orthros", "09:00"), ("d", "Sunday Divine Liturgy", "10:00")])

# Another parish's file gives its own values. A value that cannot be read keeps the usual one and is reported.
d = tempfile.mkdtemp()
other = os.path.join(d, "parish.json")
with open(other, "w", encoding="utf-8") as f:
    json.dump({"timezone": "America/New_York", "timezone_name": "Eastern", "lesson_time": "07:30", "orthros": "08:15",
               "liturgy": "9.30", "service_book": "the green book", "channel_start": "2027-01-04", "chanel": "x"}, f)
got, slips = parish.read(other)
eq("another parish: its own values", (got.timezone_name, parish.clock(got.lesson_time), parish.clock(got.orthros, ampm=False), got.service_book,
                                      got.channel_start), ("Eastern", "7:30 AM", "8:15", "the green book", dt.date(2027, 1, 4)))
eq("a time that cannot be read keeps the usual one", parish.clock(got.liturgy), "10:00 AM")
eq("a key left out keeps the usual value", got.bot, parish.P.bot)
eq("both slips are reported", [s.split(":")[0] for s in slips], ["parish.json, liturgy", "parish.json, chanel"])
eq("no file at all: the usual values", parish.read(os.path.join(d, "none.json")), (parish.read()[0], []))
with open(other, "w", encoding="utf-8") as f:
    f.write("{not json")
eq("a file that does not parse: the usual values, and it is reported", (parish.read(other)[0], len(parish.read(other)[1])), (parish.read()[0], 1))
eq("clock times", [parish.clock(dt.time(h, m)) for h, m in ((0, 5), (12, 0), (18, 30))], ["12:05 AM", "12:00 PM", "6:30 PM"])
eq("reminder time on a button", bot.reminder_clock(dt.time(18, 0)), "5:45")

print(f"{bad} failed" if bad else "all bot checks passed")
sys.exit(1 if bad else 0)
