#!/usr/bin/env python3
"""Personal lessons and livestream reminders for the course's Telegram bot.

Runs on a schedule (see .github/workflows/bot.yml). Each run:
  1. reads Start/Stop/button taps sent to the bot since the last run,
  2. sends each subscriber their own day's lesson at the lesson time,
  3. sends livestream reminders 15 minutes before services they chose.

Privacy: for each person it keeps only the Telegram chat number, the date
their Week 1 began and their on/off choices. No names, usernames, phone
numbers or message text are ever stored or logged. The list is encrypted
(AES-256-GCM) and kept as a single commit on the `bot-state` branch,
replaced on every save so old copies don't pile up in history. The key is
made from the STATE_KEY secret, so the bot token can be changed without
losing the list. With no STATE_KEY the key is made from the token itself.
/stop deletes the person's entry.

Env: TG_TOKEN (required), STATE_KEY (recommended), PARISH (the parish's settings, see parish.py). --dry prints instead of
sending (no state saved).
"""
import base64, datetime as dt, hashlib, html, json, os, subprocess, sys, time
import urllib.error, urllib.parse, urllib.request
from zoneinfo import ZoneInfo

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

import parish
import send_lesson

HERE = os.path.dirname(os.path.abspath(__file__))
TZ = ZoneInfo(parish.P.timezone)        # the times, and the wording built from them, come from the parish settings
LIVE = os.environ.get("LIVE_URL", "")  # livestream link, from the LIVE_URL secret
LESSON_AT = parish.P.channel_time   # the bot's lesson goes with the channel's
LEAD = dt.timedelta(minutes=15)       # reminder goes out this long before
LATE = dt.timedelta(minutes=30)       # still send this long after start
HORIZON = dt.timedelta(minutes=8)     # a run waits for events this close
MIN_RUN = dt.timedelta(minutes=float(os.environ.get("RUN_MINUTES") or 2))  # and listens for taps at least this long
BRANCH = "bot-state"
STATE_FILE = "state.bin"
META = 5  # bump to re-send the bot's description and command list

# Built-in Sunday services: kind -> (name, start time)
SUNDAY = {"o": ("Sunday Orthros", parish.P.orthros),
          "d": ("Sunday Divine Liturgy", parish.P.liturgy)}


def reminder_clock(start):
    """When the reminder for a service at this time goes out, as a button shows it: 8:15 for 8:30."""
    return parish.clock((dt.datetime.combine(dt.date(2000, 1, 1), start) - LEAD).time(), ampm=False)


LESSON_CLOCK = parish.clock(LESSON_AT)   # "7:00 AM", as messages say it; no time zone is named
# Subscriber fields: s=start date, l=lessons, o=Orthros, d=Liturgy, f=feasts, ls=last lesson date,
# pz=date the daily lesson was paused, by /pause or the Daily lesson button. While it is set, the next
# lesson is the first one not sent by that date; /next and /resume move the start date to keep it so.
TOGGLES = [("l", f"Daily lesson, {parish.clock(LESSON_AT)}"),
           ("o", f"Sunday Orthros reminder, {reminder_clock(SUNDAY['o'][1])}"),
           ("d", f"Sunday Liturgy reminder, {reminder_clock(SUNDAY['d'][1])}"),
           ("f", "Feast-day service reminders")]
DEFAULTS = {"l": True, "o": False, "d": True, "f": True}

DRY = "--dry" in sys.argv
TOKEN = os.environ.get("TG_TOKEN", "").strip()
STATE_KEY = os.environ.get("STATE_KEY", "").strip()  # encrypts the subscriber list; set once and never changed


# ---------- Telegram ----------

class Blocked(Exception):
    pass


def api(method, **params):
    if DRY and method not in ("getUpdates",):
        print(f"[dry] {method} {json.dumps(params, ensure_ascii=False)[:300]}")
        return {}
    data = urllib.parse.urlencode(
        {k: json.dumps(v) if isinstance(v, (dict, list)) else v for k, v in params.items()}).encode()
    timeout = int(params.get("timeout", 0)) + 15
    for attempt in range(3):
        try:
            with urllib.request.urlopen(f"https://api.telegram.org/bot{TOKEN}/{method}", data, timeout=timeout) as r:
                return json.load(r).get("result")
        except urllib.error.HTTPError as e:
            try:
                body = json.load(e)
            except Exception:
                body = {}
            desc = body.get("description", "")
            if e.code == 403 or "chat not found" in desc or "user is deactivated" in desc:
                raise Blocked(desc)
            if e.code == 429:
                time.sleep(body.get("parameters", {}).get("retry_after", 5) + 1)
                continue
            if e.code == 400 and method in ("answerCallbackQuery", "editMessageReplyMarkup"):
                return None  # stale button or unchanged markup
            print(f"{method}: HTTP {e.code} {desc}")  # never includes chat ids
            if e.code >= 500:  # trouble on Telegram's side: try again, like a network error
                time.sleep(3)
                continue
            return None
        except (urllib.error.URLError, TimeoutError) as e:
            print(f"{method}: network error {type(e).__name__}")
            time.sleep(3)
    return None


def say(chat, text, kb=None):
    p = {"chat_id": chat, "text": text, "parse_mode": "HTML", "disable_web_page_preview": "true"}
    if kb:
        p["reply_markup"] = kb
    return api("sendMessage", **p)


# ---------- encrypted state on the bot-state branch ----------

def keys():
    """The keys that may open the subscriber list, the one to save with first.

    With a STATE_KEY the list is encrypted with a key made from it, and the bot token can change
    freely. The key made from the token comes second: it opens a list saved before STATE_KEY was
    set. With no STATE_KEY it is the only key, as it always was."""
    from_token = hashlib.sha256(b"liturgical-greek-bot state v1|" + TOKEN.encode()).digest()
    if not STATE_KEY:
        return [from_token]
    return [hashlib.sha256(b"liturgical-greek-bot state v2|" + STATE_KEY.encode()).digest(), from_token]


CANNOT_OPEN = """The subscriber list on the bot-state branch cannot be opened with STATE_KEY or with the bot token.
Nothing was changed and nothing was sent.
- If STATE_KEY was changed, put back the value it had. The list was saved with that one.
- If the bot token was changed before the bot had run with a STATE_KEY, the list was saved with the old token and only that token opens it.
- If this is a fork that copied another repository's bot-state branch, that list belongs to the other bot. Delete the branch here and run again."""
rekey = False  # set by load() when the list was opened with the token's key although there is a STATE_KEY


def git(*args, inp=None):
    return subprocess.run(["git", *args], cwd=HERE, input=inp, capture_output=True, check=False)


def load():
    r = git("fetch", "-q", "--depth=1", "origin", f"+refs/heads/{BRANCH}:refs/remotes/origin/{BRANCH}")
    if r.returncode != 0:
        if b"couldn't find remote ref" in r.stderr:
            return {"subs": {}, "rem": []}, ""
        raise SystemExit("could not fetch state branch")
    head = git("rev-parse", f"refs/remotes/origin/{BRANCH}").stdout.decode().strip()
    blob = git("show", f"{head}:{STATE_FILE}").stdout
    raw = base64.b64decode(blob)
    global rekey
    for i, k in enumerate(keys()):
        try:
            plain = AESGCM(k).decrypt(raw[:12], raw[12:], b"state")
        except InvalidTag:
            continue
        rekey = i > 0
        return json.loads(plain), head
    raise SystemExit(CANNOT_OPEN)


def save(state, head):
    if DRY:
        return head
    nonce = os.urandom(12)
    ct = nonce + AESGCM(keys()[0]).encrypt(nonce, json.dumps(state, separators=(",", ":")).encode(), b"state")
    blob = git("hash-object", "-w", "--stdin", inp=base64.b64encode(ct) + b"\n").stdout.decode().strip()
    tree = git("mktree", inp=f"100644 blob {blob}\t{STATE_FILE}\n".encode()).stdout.decode().strip()
    env_id = ["-c", "user.name=bot", "-c", "user.email=bot@users.noreply.github.com"]
    commit = git(*env_id, "commit-tree", tree, "-m", "Encrypted bot state").stdout.decode().strip()
    for _ in range(3):
        r = git("push", "-q", f"--force-with-lease=refs/heads/{BRANCH}:{head}", "origin",
                f"{commit}:refs/heads/{BRANCH}")
        if r.returncode == 0:
            return commit
        time.sleep(3)
    raise SystemExit("could not save state")


# ---------- schedule ----------

def now():
    return dt.datetime.now(TZ)


def week1(today):
    """Week 1 starts today if it's Monday, else next Monday, so the
    Saturday preview and Sunday service days land on the real weekend."""
    return today + dt.timedelta(days=(7 - today.weekday()) % 7)


_services = None
WARN = "::warning::" if os.environ.get("GITHUB_ACTIONS") else "warning: "


def services():
    """[(date, time, kind, name)] from the PARISH secret's "services", or else services.json, read once per run.

    An entry that cannot be read is skipped with a warning that names it, and so is a file
    that does not parse, so a slip in the list cannot stop the lessons."""
    global _services
    if _services is None:
        _services, rows = [], list(parish.P.services)
        if not rows:  # no list in the PARISH secret: read services.json
            try:
                with open(os.path.join(HERE, "services.json"), encoding="utf-8") as f:
                    rows = json.load(f)
                if not isinstance(rows, list):
                    raise ValueError("it must be a list of entries")
            except FileNotFoundError:
                pass
            except ValueError as e:  # includes JSON that does not parse
                print(f"{WARN}services.json skipped: {e}")
                rows = []
        for i, x in enumerate(rows, 1):
            try:
                day = dt.date.fromisoformat(x["date"])
                h, m = map(int, x["time"].split(":"))
                if not x["name"].strip():
                    raise ValueError("name is empty")
                kind = {"orthros": "o", "liturgy": "d"}.get(x.get("kind"), "f")
                _services.append((day, dt.time(h, m), kind, x["name"]))
            except (KeyError, ValueError, TypeError, AttributeError) as e:
                print(f"{WARN}service entry {i} skipped: {type(e).__name__}")
    return _services


def services_on(day):
    """[(key, kind, name, start datetime)] for a date."""
    extra = [(kind, name, dt.datetime.combine(day, t, TZ)) for d, t, kind, name in services() if d == day]
    out = []
    if day.weekday() == 6:
        replaced = {k for k, _, _ in extra if k in SUNDAY}
        for k, (name, t) in SUNDAY.items():
            if k not in replaced:
                out.append((k, name, dt.datetime.combine(day, t, TZ)))
    out += extra
    return [(f"{start:%Y-%m-%dT%H:%M} {k}", k, name, start) for k, name, start in out]


# ---------- progress ----------

def lesson_for(day, start):
    """The day's lesson for someone whose Week 1 began on start. After the weeks of lessons the course goes
    on with no end, each week following its Sunday, so this is empty only before Week 1."""
    return send_lesson.build(day, start)


def week_url(week):
    """The course page at a week of lessons. A week after them opens the course page itself."""
    return f"{send_lesson.COURSE}#week-{week}" if week <= send_lesson.WEEKS else send_lesson.COURSE


def week_of(sub, day):
    return (day - dt.date.fromisoformat(sub["s"])).days // 7 + 1


def done_btn(sub, week):
    on = week in sub.get("w", [])
    return {"text": f"✅ Week {week} done" if on else f"Done ✓ Week {week}", "callback_data": f"w:{week}"}


def lesson_kb(sub, week):
    return {"inline_keyboard": [[{"text": f"Open Week {week}", "url": week_url(week)}, done_btn(sub, week)],
                                [{"text": "Today's practice", "url": f"{send_lesson.COURSE}#today"}]]}


def progress(sub, today):
    """Text and buttons: weeks done so far, with catch-up links for unmarked weeks of lessons. After the
    weeks of lessons, the weeks that follow the Sundays are counted on a line of their own."""
    cur, last = max(0, week_of(sub, today)), send_lesson.WEEKS
    if cur == 0:
        return "Your Week 1 hasn't started yet.", None
    done = [w for w in sub.get("w", []) if w <= min(cur, last)]
    missed = [w for w in range(1, min(cur, last + 1)) if w not in done]
    if cur <= last:
        text = f"<b>Progress:</b> done {len(done)} of {cur} week{'s' if cur > 1 else ''}."
    else:
        after = [w for w in sub.get("w", []) if last < w <= cur]
        text = (f"<b>Progress:</b> done {len(done)} of the {last} weeks of lessons, "
                f"and {len(after)} of the {cur - last} Sunday week{'s' if cur - last > 1 else ''} since.")
    if missed:
        text += " Not marked done yet: Week " + ", ".join(map(str, missed)) + \
                ". Catch up on the course page, then tap Done."
    rows = [[{"text": f"Catch up: Week {w}", "url": week_url(w)}, done_btn(sub, w)] for w in missed[:5]]
    if cur not in sub.get("w", []):
        rows.append([{"text": f"Open Week {cur}", "url": week_url(cur)}, done_btn(sub, cur)])
    return text, ({"inline_keyboard": rows} if rows else None)


# ---------- handlers ----------

def keyboard(sub):
    rows = [[{"text": ("✅ " if sub.get(k) else "⬜ ") + label, "callback_data": "t:" + k}]
            for k, label in TOGGLES]
    rows.append([{"text": "Stop and delete me", "callback_data": "stop"}])
    return {"inline_keyboard": rows}


PRIVACY = ("The bot keeps only the number Telegram uses to reach this chat, "
           "your start date, your choices and the weeks you mark done, encrypted. No name, username, "
           "phone number or messages are kept. /stop deletes all of it.")


def welcome(sub, today):
    s = dt.date.fromisoformat(sub["s"])
    when = "today" if s == today else f"Monday, {s:%B} {s.day}"
    return (f"<b>Liturgical Greek</b>\n\nYour Week 1 begins {when}. A short lesson comes "
            f"every day at {LESSON_CLOCK}, and a reminder before the livestreamed "
            f"services you choose below. Tap a line to turn it on or off.\n\n"
            f"Each lesson has an Open Week link to the course page, a Today's practice link that starts the day's "
            f"flashcards and listening there, and a Done button, "
            f"so your progress follows you to any device. "
            f"On Sundays you get a progress note with catch-up links for weeks not yet marked done.\n\n"
            f"Go at your own pace: /next sends the next lesson now, /pause stops the daily lesson and "
            f"/resume picks up where you left off.\n\n"
            f"{PRIVACY}\n\nCommands: /settings /today /next /pause /resume /progress /restart /stop")


def paused_on(sub):
    """The date the daily lesson was paused, or None. A date left over while lessons are on does not count."""
    return None if sub.get("l") else sub.get("pz")


def unsent(sub, pz):
    """How many days into the course the first lesson not sent by the pause date pz is. 0 is Week 1, day 1."""
    return (dt.date.fromisoformat(pz) - dt.date.fromisoformat(sub["s"])).days + (sub.get("ls") == pz)


def pause(sub, today):
    """Stop the daily lesson and note the day, so the place in the course is kept."""
    if sub.get("l") or not sub.get("pz"):
        sub["pz"] = today.isoformat()
    sub["l"] = False


def resume(sub, today):
    """Turn the daily lesson on. The start date moves so that the first lesson not sent when the
    pause began is the next one to go out: today's, or tomorrow's if one has gone out today."""
    pz = paused_on(sub)
    sub.pop("pz", None)
    if pz and unsent(sub, pz) < 0:
        # Week 1 had not begun. It keeps its Monday if that is still ahead, or takes the next one.
        sub["s"] = max(dt.date.fromisoformat(sub["s"]), week1(today)).isoformat()
    elif pz:
        nxt = unsent(sub, pz) - (sub.get("ls") == today.isoformat())
        sub["s"] = (today - dt.timedelta(days=nxt)).isoformat()
    sub["l"] = True


def handle(state, u, today):
    subs = state["subs"]
    if "my_chat_member" in u:
        m = u["my_chat_member"]
        if m["chat"]["type"] == "private" and m["new_chat_member"]["status"] in ("kicked", "left"):
            subs.pop(str(m["chat"]["id"]), None)
        return
    if "callback_query" in u:
        q = u["callback_query"]
        msg = q.get("message") or {}
        chat = str(msg.get("chat", {}).get("id", ""))
        sub, data, note = subs.get(chat), q.get("data", ""), ""
        if not chat or msg.get("chat", {}).get("type") != "private":
            return
        if sub is None and data != "cancel":
            note = "You're not signed up. Send /start to begin."
        elif data.startswith("w:") and data[2:].isdigit() and 1 <= int(data[2:]) <= week_of(sub, today):
            w = int(data[2:])
            weeks = set(sub.get("w", []))
            weeks ^= {w}
            sub["w"] = sorted(weeks)
            kb = msg.get("reply_markup") or {"inline_keyboard": []}
            kb = {"inline_keyboard": [[done_btn(sub, w) if b.get("callback_data") == data else b for b in row]
                                      for row in kb["inline_keyboard"]]}
            api("editMessageReplyMarkup", chat_id=chat, message_id=msg["message_id"], reply_markup=kb)
            note = f"Week {w} marked done" if w in weeks else f"Week {w} unmarked"
        elif data.startswith("t:") and data[2:] in DEFAULTS:
            if data[2:] == "l":  # the Daily lesson button does what /pause and /resume do
                (pause if sub.get("l") else resume)(sub, today)
            else:
                sub[data[2:]] = not sub.get(data[2:])
            api("editMessageReplyMarkup", chat_id=chat, message_id=msg["message_id"], reply_markup=keyboard(sub))
            note = "Saved"
        elif data == "stop":
            api("editMessageReplyMarkup", chat_id=chat, message_id=msg["message_id"], reply_markup={
                "inline_keyboard": [[{"text": "Yes, delete me", "callback_data": "stopyes"},
                                     {"text": "Cancel", "callback_data": "cancel"}]]})
        elif data == "stopyes":
            subs.pop(chat, None)
            api("editMessageReplyMarkup", chat_id=chat, message_id=msg["message_id"], reply_markup={"inline_keyboard": []})
            say(chat, "Deleted. The bot no longer has anything about you. Send /start any time to begin again.")
        elif data == "cancel" and sub:
            api("editMessageReplyMarkup", chat_id=chat, message_id=msg["message_id"], reply_markup=keyboard(sub))
        api("answerCallbackQuery", callback_query_id=q["id"], text=note)
        return
    m = u.get("message")
    if not m or m.get("chat", {}).get("type") != "private":
        return
    chat = str(m["chat"]["id"])
    cmd = (m.get("text") or "").split()[0].split("@")[0].lower() if m.get("text") else ""
    sub = subs.get(chat)
    if cmd == "/stop":
        subs.pop(chat, None)
        say(chat, "Deleted. The bot no longer has anything about you. Send /start any time to begin again.")
    elif cmd == "/start" and sub is None:
        sub = subs[chat] = {"s": week1(today).isoformat(), **DEFAULTS}
        say(chat, welcome(sub, today), keyboard(sub))
    elif sub is None:
        say(chat, "Send /start to begin the course and choose service reminders.")
    elif cmd == "/restart":
        sub["s"] = week1(today).isoformat()
        sub.pop("ls", None)
        sub.pop("w", None)
        sub.pop("pz", None)
        sub["l"] = True
        say(chat, welcome(sub, today), keyboard(sub))
    elif cmd == "/today":
        msgs = lesson_for(today, dt.date.fromisoformat(sub["s"]))
        if not msgs:
            s = dt.date.fromisoformat(sub["s"])
            msgs = [f"Your Week 1 begins Monday, {s:%B} {s.day}."]
        for i, t in enumerate(msgs):
            say(chat, t, lesson_kb(sub, week_of(sub, today)) if i == len(msgs) - 1 and week_of(sub, today) >= 1 else None)
    elif cmd == "/next":
        # Send the next lesson not yet sent. The start date moves only as far as it takes to make
        # that lesson today's, so nothing is skipped.
        start, pz = dt.date.fromisoformat(sub["s"]), paused_on(sub)
        if pz:
            start = today - dt.timedelta(days=max(unsent(sub, pz), 0))  # carry on from where the pause began
        elif start > today:
            start = today  # Week 1 has not begun: it begins now
        elif sub.get("ls") == today.isoformat():
            start -= dt.timedelta(days=1)  # today's lesson has gone out, so the one after it is next
        # Otherwise today's lesson has not gone out yet and is the next one. The start date stays.
        msgs = lesson_for(today, start)
        if msgs:
            sub["s"] = start.isoformat()
            sub["ls"] = today.isoformat()
            if pz:
                sub["pz"] = today.isoformat()  # still paused, and now one lesson further on
            wk = week_of(sub, today)
            for i, t in enumerate(msgs):
                say(chat, t, lesson_kb(sub, wk) if i == len(msgs) - 1 else None)
    elif cmd == "/pause":
        pause(sub, today)
        say(chat, "Paused. No daily lessons until you send /resume. /next still sends the next lesson any time. "
                  "Service reminders stay as they are.")
    elif cmd == "/resume":
        resume(sub, today)
        wk, s = week_of(sub, today), dt.date.fromisoformat(sub["s"])
        if s > today:
            say(chat, f"Resumed. Your Week 1 begins {s:%A}, {s:%B} {s.day}. Send /next to begin now.")
        else:
            say(chat, f"Resumed. You're on Week {max(1, wk)}. The next lesson comes at {LESSON_CLOCK}, "
                      "or send /next for it now.")
    elif cmd == "/progress":
        say(chat, *progress(sub, today))
    elif cmd == "/privacy":
        say(chat, PRIVACY)
    else:
        say(chat, welcome(sub, today), keyboard(sub))


# ---------- scheduled sends ----------

def send_to(state, chat, texts, kb=None):
    """Send the texts to one chat. True only if Telegram accepted every one of them."""
    try:
        for i, t in enumerate(texts):
            if say(chat, t, kb if i == len(texts) - 1 else None) is None:
                return False
            time.sleep(0.05)
        return True
    except Blocked:
        state["subs"].pop(chat, None)
        return False


_failed = set()  # sends Telegram did not accept in this run; they wait for the next run


def due(state, t):
    """Send everything due at time t. Returns True if state changed.

    A lesson or reminder counts as sent only once Telegram has accepted it. One that failed
    is left for the next run, so a send that keeps failing is tried once every run, not on every pass."""
    today, changed = t.date(), False
    if t.time() >= LESSON_AT:
        for chat, sub in list(state["subs"].items()):
            if not sub.get("l") or sub.get("ls") == today.isoformat() or (chat, "lesson") in _failed:
                continue
            start = dt.date.fromisoformat(sub["s"])
            if start > today:
                continue
            msgs = lesson_for(today, start)
            kb = lesson_kb(sub, week_of(sub, today))
            msgs = send_lesson.addon(today) + msgs  # a feast add-on, on its day, comes before the lesson
            if send_to(state, chat, msgs, kb):
                sub["ls"] = today.isoformat()
                if today.weekday() == 6:
                    text, pkb = progress(sub, today)
                    send_to(state, chat, [text], pkb)
                changed = True
            elif chat in state["subs"]:
                _failed.add((chat, "lesson"))
            else:
                changed = True  # they blocked the bot, so their entry is gone
    # rp: reminder key -> chats that already have it, kept only while some of its sends are failing
    rp, live = state.get("rp", {}), set()
    for k, kind, name, start in services_on(today):
        if k in state["rem"] or not (start - LEAD <= t < start + LATE):
            continue
        live.add(k)
        when = f"{start:%I:%M %p}".lstrip("0")
        text = (f"<b>{html.escape(name)}</b> {'starts' if t < start else 'started'} at {when}.\n"
                + (f'<a href="{LIVE}">Watch the livestream</a>' if LIVE else ""))
        got, failed = rp.get(k, []), False
        for chat, sub in list(state["subs"].items()):
            if not sub.get(kind) or chat in got:
                continue
            if (chat, k) in _failed:
                failed = True
            elif send_to(state, chat, [text]):
                got.append(chat)
                changed = True
            elif chat in state["subs"]:
                failed = True
                _failed.add((chat, k))
            else:
                changed = True
        if failed:
            if got:
                rp[k] = got
        else:
            state["rem"] = (state["rem"] + [k])[-60:]
            changed = True
    for k in [k for k in rp if k not in live or k in state["rem"]]:
        del rp[k]
        changed = True
    if rp:
        state["rp"] = rp
    else:
        state.pop("rp", None)
    return changed


def next_event(state, t):
    """Earliest scheduled send within HORIZON after t, or None."""
    cands = []
    lesson = dt.datetime.combine(t.date(), LESSON_AT, TZ)
    if t < lesson <= t + HORIZON and any(s.get("l") for s in state["subs"].values()):
        cands.append(lesson)
    for day in {t.date(), (t + HORIZON).date()}:
        for k, _, _, start in services_on(day):
            if k not in state["rem"] and t < start - LEAD <= t + HORIZON:
                cands.append(start - LEAD)
    return min(cands) if cands else None


# ---------- main ----------

def main():
    if not TOKEN:
        raise SystemExit("TG_TOKEN not set")
    state, head = load()
    state.setdefault("subs", {}); state.setdefault("rem", [])
    if rekey and not DRY:
        head = save(state, head)
        print("The subscriber list is now saved with STATE_KEY. The bot token can be changed without losing it.")
    if state.get("meta") != META:
        api("setMyCommands", commands=[
            {"command": "start", "description": "Begin the course and choose reminders"},
            {"command": "settings", "description": "Change lessons and reminders"},
            {"command": "today", "description": "Send today's lesson again"},
            {"command": "next", "description": "Send the next lesson now"},
            {"command": "pause", "description": "Pause the daily lesson"},
            {"command": "resume", "description": "Resume where you left off"},
            {"command": "progress", "description": "Weeks done and catch-up links"},
            {"command": "restart", "description": "Start over at Week 1"},
            {"command": "privacy", "description": "What the bot keeps"},
            {"command": "stop", "description": "Stop and delete everything about me"}])
        api("setMyDescription", description=(
            "Daily liturgical Greek lessons and reminders before livestreamed services. "
            "Tap Start, then "
            "allow up to 5 minutes for the first reply. No names or phone numbers are kept."))
        api("setMyShortDescription", short_description="Daily liturgical Greek lessons and livestream reminders.")
        state["meta"] = META
        head = save(state, head)

    begin = now()
    end = begin + MIN_RUN
    offset = None
    handled = polled = 0
    while True:
        t = now()
        nxt = next_event(state, t)
        if nxt:
            end = max(end, nxt + dt.timedelta(seconds=30))
        if due(state, t):
            head = save(state, head)
        left = (end - now()).total_seconds()
        if left <= 0 and polled:
            break
        wait = int(max(0, min(25, left, (nxt - now()).total_seconds() if nxt else 25)))
        p = {"timeout": wait, "allowed_updates": ["message", "callback_query", "my_chat_member"]}
        if offset:
            p["offset"] = offset
        ups = api("getUpdates", **p) or []
        polled = 1
        if ups:
            today = now().date()
            for u in ups:
                try:
                    handle(state, u, today)
                except Blocked:
                    pass
                handled += 1
            head = save(state, head)   # save before confirming the updates
            offset = ups[-1]["update_id"] + 1
        if DRY:
            break
    if offset:
        api("getUpdates", offset=offset, timeout=0)  # confirm the last batch
    print(f"done: {handled} update(s), {len(state['subs'])} subscriber(s), "
          f"ran {int((now() - begin).total_seconds())}s")


if __name__ == "__main__":
    main()
