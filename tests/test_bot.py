"""python3 test_bot.py: the bot's scheduled sends, with a stand-in for Telegram. Nothing is sent."""
import contextlib, datetime as dt, io, json, os, sys, tempfile, urllib.error
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "bot"), os.path.join(ROOT, "calendar")]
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
eq("failed lesson: nothing to save", bot.due(state, at(MON, 9, 0)), False)
eq("failed lesson: not marked", state["subs"]["a"].get("ls"), None)
fail.clear()
eq("same run: not tried again", (bot.due(state, at(MON, 9, 1)), sent), (False, []))
next_run()
eq("next run: something to save", bot.due(state, at(MON, 9, 1)), True)
eq("next run: marked", state["subs"]["a"].get("ls"), MON.isoformat())
eq("no second copy", (bot.due(state, at(MON, 9, 2)), [c for c, _ in sent]), (False, ["a"]))

# After the weeks of lessons the daily lesson goes on: Week 25 and Week 200 each get a lesson, with an Open and a Done button.
for wk in (25, 200):
    state = subs("a", start=MON - dt.timedelta(weeks=wk - 1))
    del sent[:]
    eq(f"Week {wk}: a lesson goes out", (bot.due(state, at(MON, 9, 30)), state["subs"]["a"]["l"], sent[-1][1].startswith(f"<b>Week {wk} · Mon</b>")), (True, True, True))
    eq(f"Week {wk}: the course page itself", bot.lesson_kb(state["subs"]["a"], wk)["inline_keyboard"][0][0]["url"], bot.send_lesson.COURSE)
    eq(f"Week {wk}: a link to today's practice", bot.lesson_kb(state["subs"]["a"], wk)["inline_keyboard"][1][0]["url"], bot.send_lesson.COURSE + "#today")
    text, kb = bot.progress(state["subs"]["a"], MON)
    eq(f"Week {wk}: progress counts the Sunday weeks on their own", f"and 0 of the {wk - 24} Sunday week" in text, True)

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
bot.due(state, at(MON, 9, 0))
cmd(state, "/next", TUE)
eq("/next before the morning lesson: Tuesday's own lesson", (course_day(state, TUE), state["subs"]["a"]["s"]), (1, MON.isoformat()))
del sent[:]
eq("the morning lesson does not go out twice", (bot.due(state, at(TUE, 9, 0)), sent), (False, []))
bot.due(state, at(WED, 9, 0))
eq("Wednesday follows", course_day(state, WED), 2)

state = subs("a", start=MON)   # after the morning lesson
for day in (MON, TUE):
    bot.due(state, at(day, 9, 0))
cmd(state, "/next", TUE)
eq("/next after the morning lesson: the one after it", course_day(state, TUE), 2)
cmd(state, "/next", TUE)
eq("/next again: the one after that", course_day(state, TUE), 3)
bot.due(state, at(WED, 9, 0))
eq("the morning lesson carries on from there", course_day(state, WED), 4)

for off, on in (("/pause", "/resume"), ("t:l", "t:l")):   # paused by command, or with the Daily lesson button
    state = subs("a", start=MON)
    for day in (MON, TUE):
        bot.due(state, at(day, 9, 0))
    (tap if off == "t:l" else cmd)(state, off, TUE)
    eq(off + ": lessons off", (state["subs"]["a"]["l"], bot.due(state, at(WED, 9, 0))), (False, False))
    cmd(state, "/next", FRI)
    eq(off + ", then /next three days later: Wednesday's lesson", course_day(state, FRI), 2)
    cmd(state, "/next", FRI)
    eq(off + ", /next again: Thursday's lesson", course_day(state, FRI), 3)
    eq(off + ": still paused", (state["subs"]["a"]["l"], bot.due(state, at(SAT, 9, 0))), (False, False))
    (tap if on == "t:l" else cmd)(state, on, SAT)
    bot.due(state, at(SAT, 9, 0))
    eq(on + ": picks up at Friday's lesson", (state["subs"]["a"]["l"], course_day(state, SAT)), (True, 4))

state = subs("a", start=MON)   # paused before that day's lesson, resumed the same day after /next
bot.due(state, at(MON, 9, 0))
cmd(state, "/pause", TUE)
cmd(state, "/next", TUE)
eq("paused before the lesson, /next: Tuesday's lesson", course_day(state, TUE), 1)
cmd(state, "/resume", TUE)
eq("resumed the same day: nothing more today", bot.due(state, at(TUE, 9, 0)), False)
bot.due(state, at(WED, 9, 0))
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
bot.due(state, at(MON, 9, 0))
before = dict(state["subs"]["a"])
del sent[:]
cmd(state, "/next", MON)
eq("/next after the last lesson: Week 25 begins", sent[0][1][:20], "<b>Week 25 · Mon</b>")

# Done works for a week after the lessons, and not for a week still to come.
state = subs("a", start=MON - dt.timedelta(weeks=29))
tap(state, "w:30", MON)
tap(state, "w:31", MON)
eq("Done on Week 30, not on Week 31", state["subs"]["a"].get("w"), [30])

state = subs("a", start=MON)   # a pause date left over while lessons are on does not count
state["subs"]["a"]["pz"] = MON.isoformat()
for day in (MON, TUE, WED):
    bot.due(state, at(day, 9, 0))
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
# The day after Week 24 the channel gets a note that the course goes on.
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
bot.due(state, at(dt.date(2026, 12, 18), 9, 0))
eq("the bot sends the add-on, then the lesson, to those with the daily lesson on",
   [(c, h.split(" · ")[0]) for c, h in sent], [("a", "<b>Add-on A"), ("a", "<b>Week 2")])
del sent[:]
bot.handle(state, {"message": {"chat": {"id": "a", "type": "private"}, "text": "/today"}}, dt.date(2026, 12, 18))
eq("/today repeats the lesson without the add-on", [h.split(" · ")[0] for _, h in sent], ["<b>Week 2"])
last = sl.CHANNEL_START + dt.timedelta(days=24 * 7)
eq("the note that the course goes on: the day after Week 24 only", [len(sl.closing(last + dt.timedelta(days=n))) for n in (-1, 0, 1)], [0, 1, 0])
eq("the note links the bot and the course page", [x in sl.closing(last)[0] for x in (sl.BOT, sl.COURSE)], [True, True])
eq("the note does not say the course is over", [x in sl.closing(last)[0] for x in ("complete", "goes on")], [False, True])
eq("the add-ons go out in later years too", sl.addon(dt.date(2027, 12, 18))[0].split(" · ")[0], "<b>Add-on A")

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
eq("blocked: something to save", bot.due(state, at(MON, 9, 0)), True)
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
bot.due(state, at(TUE, 9, 0))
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
eq("on the calendar week: Sunday gives no service times", ("Orthros" in lesson(SUN, MON)[1], "No new cards. Follow along" in lesson(SUN, MON)[1]), (False, True))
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

# After Week 24 the channel's lessons go on. Each week follows its Sunday and brings that Sunday's hymn.
# The hymn pages here are stand-ins made from a card of Lesson 23, so the checks hold whatever pages data.json has.
cal, real = sl.churchcal, dict(sl.pages())
card = next(b for b in sl.lesson(23)["blocks"] if b["t"] == "greek")
TONES = [f"tone-{n}" for n in range(1, 9)]

def with_pages(*ids):
    """Give send_lesson the pages of data.json without any hymn pages of its own, and a stand-in for each of these ids."""
    sl._pages.clear()
    sl._pages.update({k: v for k, v in real.items() if not k.startswith(("tone-", "feast-", "sunday-"))})
    sl._pages.update({i: {"id": i, "title": i, "blocks": [dict(card, cap=i)]} for i in ids})

def hymn(sunday):
    """The cards that make up the text of the week ending on this Sunday."""
    return [b["cap"] for b in sl.hymn_of_week(sunday)]

def sunday_of(day):
    return day + dt.timedelta(days=(6 - day.weekday()) % 7)

def rows(text):
    """How many rows a message gives in full: Greek in bold, transliteration, gloss."""
    return text.count("\n<b>")

eq("the channel has a lesson on the day after Week 24 and on every day after it",
   [bool(sl.build(last + dt.timedelta(days=n))) for n in (0, 1, 6, 7, 400, 3000)], [True] * 6)

with_pages(*TONES)
run = [dt.date(2027, 9, 26) + dt.timedelta(weeks=k) for k in range(8)]   # eight Sundays in a row with no great feast in their weeks
eq("the run of Sundays has no feast", {cal.day(s - dt.timedelta(days=n))["feastKey"] for s in run for n in range(7)}, {None})
eq("a plain week: the hymn of its Sunday's tone", [hymn(s) for s in run], [[f"tone-{cal.day(s)['tone']}"] for s in run])
eq("eight Sundays in a row bring all eight tones", sorted(cal.day(s)["tone"] for s in run), list(range(1, 9)))
eq("a Sunday that has no name: its tone heads the week",
   (cal.day(run[0])["sunday"], lesson(run[0], sl.CHANNEL_START)[1].split("\n")[0].split("</b> · ")[1]), (None, cal.day(run[0])["toneName"]))

dormition = sunday_of(dt.date(2027, 8, 15))
eq("a great feast in the week, with no page for it: the tone's hymn", hymn(dormition), [f"tone-{cal.day(dormition)['tone']}"])
with_pages("feast-dormition", *TONES)
eq("a great feast in the week: its apolytikion", hymn(dormition), ["feast-dormition"])
eq("the week before it is a plain week", hymn(dormition - dt.timedelta(days=7)), [f"tone-{cal.day(dormition - dt.timedelta(days=7))['tone']}"])
both = sunday_of(dt.date(2029, 1, 1))                                     # January 1 and January 6, 2029 fall in one week
addon_b = [b["cap"] for b in real["addon-b"]["blocks"] if b["t"] == "greek"]
eq("two feasts in one week: the nearer one's, still in its afterfeast", hymn(both), addon_b)
with_pages("feast-circumcision", *TONES)
eq("the Circumcision has no afterfeast: not sung on the Sunday after it", hymn(both), addon_b)
eq("the Circumcision on a Sunday: its apolytikion", hymn(dt.date(2034, 1, 1)), ["feast-circumcision"])
with_pages("feast-newyear", "feast-dormition", "feast-beheading", "feast-cross", *TONES)
newyear = sunday_of(dt.date(2027, 9, 1))
eq("a feast earlier in the week with no afterfeast: the tone's hymn", hymn(newyear), [f"tone-{cal.day(newyear)['tone']}"])
eq("the Sunday after Dormition is in its afterfeast", hymn(dt.date(2027, 8, 22)), ["feast-dormition"])
eq("the Sunday after the leave-taking of Dormition is not", hymn(dt.date(2027, 8, 29)), ["feast-beheading"])
eq("the Sunday of the Holy Cross in Great Lent sings the Cross's apolytikion",
   hymn(dt.date.fromisoformat(cal.day(dt.date(2027, 6, 1))["pascha"]) - dt.timedelta(days=28)), ["feast-cross"])
sl._pages.clear()
sl._pages.update(real)
dcs_2026 = {"2026-01-11": "addon-b", "2026-02-08": "feast-presentation", "2026-03-15": "feast-cross",
            "2026-04-05": "feast-palm", "2026-04-12": "lesson-7", "2026-04-19": "sunday-thomas",
            "2026-05-24": "feast-ascension", "2026-05-31": "feast-pentecost", "2026-08-09": "feast-transfiguration",
            "2026-08-16": "feast-dormition", "2026-08-23": "feast-dormition", "2026-08-30": "feast-beheading",
            "2026-09-20": "feast-cross", "2026-11-22": "feast-entry", "2026-12-27": "addon-a"}
caps = {b["cap"]: p for p in real for b in real[p]["blocks"] if b.get("t") == "greek"}
got = {}
for k in range(52):
    s26 = dt.date(2026, 1, 4) + dt.timedelta(weeks=k)
    page = caps[sl.hymn_of_week(s26)[0]["cap"]]
    if not page.startswith("tone-"):
        got[s26.isoformat()] = page
eq("the Sundays of 2026 sing what the Chant Stand prints for them", got, dcs_2026)
with_pages("feast-circumcision", *TONES)
eq("Christmas week: the add-on's apolytikion, not a copy of it",
   hymn(sunday_of(dt.date(2027, 12, 25))), [b["cap"] for b in real["addon-a"]["blocks"] if b["t"] == "greek"])

pascha = dt.date.fromisoformat(cal.day(dt.date(2028, 6, 1))["pascha"])
troparion = next(b for b in sl.lesson(7)["blocks"] if b.get("cap") == "The Paschal troparion")
eq("the week that ends on Pascha: the Paschal troparion of Lesson 7", hymn(pascha), ["The Paschal troparion"])
head, text = lesson(pascha - dt.timedelta(days=6), sl.CHANNEL_START)
eq("its Monday brings the first row, headed by Pascha",
   (troparion["rows"][0][0] in text, text.split("\n")[0].endswith(cal.day(pascha)["sunday"]), rows(text)), (True, True, 1 + 2))
palm = pascha - dt.timedelta(days=7)
eq("Palm Sunday has no tone: with no page of its own the week has no new text", (cal.day(palm)["tone"], hymn(palm)), (None, []))
with_pages("feast-lent", "feast-palm", *TONES)
orthodoxy = pascha - dt.timedelta(days=42)                                # the Sunday that ends the first week of Great Lent
eq("the first day of Great Lent is in the calendar but is not a feast: the tone's hymn",
   (cal.day(orthodoxy - dt.timedelta(days=6))["feastKey"], hymn(orthodoxy)), ("lent", [f"tone-{cal.day(orthodoxy)['tone']}"]))
eq("Palm Sunday with a page of its own: that page", hymn(palm), ["feast-palm"])
thomas = pascha + dt.timedelta(days=7)
eq("Thomas Sunday without its page: the tone's hymn", hymn(thomas), [f"tone-{cal.day(thomas)['tone']}"])
with_pages("sunday-thomas", "feast-lent", "feast-palm", *TONES)
eq("Thomas Sunday: its own apolytikion, not the tone's", hymn(thomas), ["sunday-thomas"])
eq("the Sunday after it: the tone's hymn again", hymn(thomas + dt.timedelta(days=7)), [f"tone-{cal.day(thomas + dt.timedelta(days=7))['tone']}"])

with_pages()                                                              # no hymn pages at all
monday = run[1] - dt.timedelta(days=6)                                    # a week whose Sunday has a name
texts = [sl.build(monday + dt.timedelta(days=n))[0] for n in range(5)]
eq("a week whose hymn page is missing: no error, no new text, two rows of review a day",
   (hymn(run[1]), [sl.NO_TEXT in t for t in texts], [rows(t) for t in texts]), ([], [True] * 5, [2] * 5))

with_pages(*TONES)                                                        # the stand-in hymn has twelve rows
week = [lesson(monday + dt.timedelta(days=n), sl.CHANNEL_START) for n in range(7)]
number = (monday - sl.CHANNEL_START).days // 7 + 1
eq("a week after Week 24: headed by its number, the day and the Sunday's name",
   [t.split("\n")[0] for _, t in week], [f"<b>Week {number} · {d}</b> · {cal.day(run[1])['sunday']}" for d in sl.DAYS])
eq("Monday to Thursday: the hymn in four parts, each with two rows of review", [rows(t) for _, t in week[:4]], [3 + 2] * 4)
eq("Friday: the whole hymn to read aloud, then two rows of review",
   ("Read the whole text aloud" in week[4][1], all(r[0] in week[4][1] for r in card["rows"]), rows(week[4][1])), (True, True, 2))
eq("Saturday: the Sunday's name and tone, and that day on the Chant Stand",
   [x in week[5][1] for x in (f"Preview Sunday {run[1]:%b} {run[1].day}", cal.day(run[1])["sunday"], cal.day(run[1])["toneName"],
                              f"https://dcs.goarch.org/goa/dcs/indexes/{run[1]:%Y%m%d}.html")], [True] * 4)
eq("Saturday and Sunday: no rows", ([rows(t) for _, t in week[5:]], "No new cards." in week[6][1]), ([0, 0], True))

# The review rows come from the Greek texts of Lessons 1 to 24, in order, and depend on the date alone.
greek = [r for n in range(1, 25) for b in sl.lesson(n)["blocks"] if b["t"] == "greek" for r in b["rows"]]
days = [last + dt.timedelta(days=n) for n in range(7 * (len(greek) // 10 + 1))]
seen = [r for d in days if d.weekday() < 5 for _, _, r in sl.review(d)]
eq("review: two rows each weekday from the first row of Lesson 1, every row in its turn", seen[:len(greek)], greek)
eq("review: then it starts again", seen[len(greek):len(greek) + 2], greek[:2])  # seen runs through the rows in turn, so this holds for an odd number of rows too
eq("review: a Saturday or Sunday has Friday's rows", [sl.review(last + dt.timedelta(days=n)) for n in (5, 6)], [sl.review(last + dt.timedelta(days=4))] * 2)
ahead = sl.CHANNEL_START - dt.timedelta(weeks=3, days=2)                  # another reader, weeks ahead and off the calendar week
ours, theirs = (sl.build(monday + dt.timedelta(days=1), s)[0] for s in (sl.CHANNEL_START, ahead))
eq("review: the same rows for every reader on the same day",
   (ours.split("\n")[0] == theirs.split("\n")[0], ours[ours.index("<u>Review"):]), (False, theirs[theirs.index("<u>Review"):]))

# Off the calendar week, a week follows the first Sunday on or after its first day, and keeps it all week.
first_day = monday + dt.timedelta(days=2)                                 # a week that begins on a Wednesday
own = [sl.build(first_day + dt.timedelta(days=n), first_day - dt.timedelta(weeks=30))[0].split("\n")[0] for n in range(7)]
eq("off the calendar week: one Sunday heads all seven days", [h.split("</b> · ")[1] for h in own], [cal.day(run[1])["sunday"]] * 7)
eq("off the calendar week: headed by number", [h.split("</b>")[0] for h in own], [f"<b>Week 31 · Day {n}" for n in range(1, 8)])

sl._pages.clear()
sl._pages.update(real)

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

# The parish's settings come from parish.json (example values) and the PARISH secret. With the file as it is, every label and message is built from it.
import parish
eq("settings file: nothing wrong with it", parish.read()[1], [])
eq("the channel and the bot's lesson both at 7:00", (parish.clock(parish.P.channel_time), parish.clock(bot.LESSON_AT)), ("7:00 AM", "7:00 AM"))
eq("button labels built from the settings", [label for _, label in bot.TOGGLES],
   ["Daily lesson, 7:00 AM", "Sunday Orthros reminder, 8:15", "Sunday Liturgy reminder, 9:15", "Feast-day service reminders"])
eq("the welcome names the lesson time, and no time zone", "every day at 7:00 AM, and" in bot.welcome({"s": MON.isoformat()}, MON), True)
eq("the Sunday lesson names the book, not the service times",
   "No new cards. Follow along in the service book, then" in bot.send_lesson.build(MON + dt.timedelta(days=6), MON)[0], True)
eq("the built-in Sunday services", [(k, name, f"{start:%H:%M}") for _, k, name, start in bot.services_on(MON + dt.timedelta(days=6))],
   [("o", "Sunday Orthros", "08:30"), ("d", "Sunday Divine Liturgy", "09:30")])

# Another parish's file gives its own values. A value that cannot be read keeps the usual one and is reported.
d = tempfile.mkdtemp()
other = os.path.join(d, "parish.json")
with open(other, "w", encoding="utf-8") as f:
    json.dump({"timezone": "America/New_York", "channel_time": "07:30", "orthros": "08:15",
               "liturgy": "9.30", "service_book": "the green book", "channel_start": "2027-01-04", "chanel": "x"}, f)
got, slips = parish.read(other)
eq("another parish: its own values", (got.timezone, parish.clock(got.channel_time), parish.clock(got.orthros, ampm=False), got.service_book,
                                      got.channel_start), ("America/New_York", "7:30 AM", "8:15", "the green book", dt.date(2027, 1, 4)))
eq("a time that cannot be read keeps the usual one", parish.clock(got.liturgy), "9:30 AM")
eq("a key left out keeps the usual value", got.bot, parish.P.bot)
eq("both slips are reported", [s.split(":")[0] for s in slips], ["parish.json, liturgy", "parish.json, chanel"])
eq("no file at all: the usual values", parish.read(os.path.join(d, "none.json")), (parish.read()[0], []))
with open(other, "w", encoding="utf-8") as f:
    f.write("{not json")
eq("a file that does not parse: the usual values, and it is reported", (parish.read(other)[0], len(parish.read(other)[1])), (parish.read()[0], 1))
# The PARISH secret wins over parish.json, and carries the parish's own services.
secret = json.dumps({"timezone": "America/New_York", "timezone_name": "Eastern", "service_book": "the green book",
                     "services": [{"date": "2026-12-08", "time": "18:00", "name": "Vespers"}], "colour": "red"})
got, slips = parish.read(secret=secret)
eq("secret: its own values", (got.timezone, got.service_book, got.channel_time, len(got.services)), ("America/New_York", "the green book", dt.time(7, 0), 1))
eq("secret: an unknown key is reported, a retired one (timezone_name) is not", [s.split(":")[0] for s in slips], ["PARISH secret, colour"])
eq("secret that does not parse: parish.json is used, and it is reported", (parish.read(secret="{oops")[0].timezone, len(parish.read(secret="{oops")[1])), ("UTC", 1))
eq("no secret: no services", parish.read(secret="")[0].services, [])
saved, bot._services = bot.parish.P, None
bot.parish.P = got
eq("the secret's services are used", [(name, kind) for _, kind, name, _ in bot.services_on(dt.date(2026, 12, 8))], [("Vespers", "f")])
bot.parish.P, bot._services = saved, None
eq("clock times", [parish.clock(dt.time(h, m)) for h, m in ((0, 5), (12, 0), (18, 30))], ["12:05 AM", "12:00 PM", "6:30 PM"])
eq("reminder time on a button", bot.reminder_clock(dt.time(18, 0)), "5:45")

print(f"{bad} failed" if bad else "all bot checks passed")
sys.exit(1 if bad else 0)
