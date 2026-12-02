#!/usr/bin/env python3
"""Personal lessons and livestream reminders for @AnnunciationBot.

Runs on a schedule (see .github/workflows/bot.yml). Each run:
  1. reads Start/Stop/button taps sent to the bot since the last run,
  2. sends each subscriber their own day's lesson at 8:56 AM Pacific,
  3. sends livestream reminders 15 minutes before services they chose.

Privacy: for each person it keeps only the Telegram chat number, the date
their Week 1 began and their on/off choices. No names, usernames, phone
numbers or message text are ever stored or logged. The list is encrypted
(AES-256-GCM, key derived from the bot token) and kept as a single commit
on the `bot-state` branch, replaced on every save so old copies don't pile
up in history. /stop deletes the person's entry.

Env: TG_TOKEN (required). --dry prints instead of sending (no state saved).
"""
import base64, datetime as dt, hashlib, json, os, subprocess, sys, time
import urllib.error, urllib.parse, urllib.request
from zoneinfo import ZoneInfo

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

import send_lesson

HERE = os.path.dirname(os.path.abspath(__file__))
TZ = ZoneInfo("America/Los_Angeles")
LIVE = "https://www.youtube.com/live/djx6S5tu650"
LESSON_AT = dt.time(8, 56)
LEAD = dt.timedelta(minutes=15)       # reminder goes out this long before
LATE = dt.timedelta(minutes=30)       # still send this long after start
HORIZON = dt.timedelta(minutes=20)    # a run waits for events this close
MIN_RUN = dt.timedelta(minutes=2)     # and listens for taps at least this long
BRANCH = "bot-state"
STATE_FILE = "state.bin"
META = 1  # bump to re-send the bot's description and command list

# Built-in Sunday services: kind -> (name, start time)
SUNDAY = {"o": ("Sunday Orthros", dt.time(9, 0)),
          "d": ("Sunday Divine Liturgy", dt.time(10, 0))}
# Subscriber fields: s=start date, l=lessons, o=Orthros, d=Liturgy, f=feasts, ls=last lesson date
TOGGLES = [("l", "Daily lesson, 8:56 AM"),
           ("o", "Sunday Orthros reminder, 8:45"),
           ("d", "Sunday Liturgy reminder, 9:45"),
           ("f", "Feast-day service reminders")]
DEFAULTS = {"l": True, "o": False, "d": True, "f": True}

DRY = "--dry" in sys.argv
TOKEN = os.environ.get("TG_TOKEN", "").strip()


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

def key():
    return hashlib.sha256(b"liturgical-greek-bot state v1|" + TOKEN.encode()).digest()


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
    plain = AESGCM(key()).decrypt(raw[:12], raw[12:], b"state")
    return json.loads(plain), head


def save(state, head):
    if DRY:
        return head
    nonce = os.urandom(12)
    ct = nonce + AESGCM(key()).encrypt(nonce, json.dumps(state, separators=(",", ":")).encode(), b"state")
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


def services_on(day):
    """[(key, kind, name, start datetime)] for a date."""
    extra = []
    try:
        for x in json.load(open(os.path.join(HERE, "services.json"))):
            if x.get("date") == day.isoformat():
                h, m = map(int, x["time"].split(":"))
                kind = {"orthros": "o", "liturgy": "d"}.get(x.get("kind"), "f")
                extra.append((kind, x["name"], dt.datetime.combine(day, dt.time(h, m), TZ)))
    except FileNotFoundError:
        pass
    out = []
    if day.weekday() == 6:
        replaced = {k for k, _, _ in extra if k in SUNDAY}
        for k, (name, t) in SUNDAY.items():
            if k not in replaced:
                out.append((k, name, dt.datetime.combine(day, t, TZ)))
    out += extra
    return [(f"{start:%Y-%m-%dT%H:%M} {k}", k, name, start) for k, name, start in out]


# ---------- handlers ----------

def keyboard(sub):
    rows = [[{"text": ("✅ " if sub.get(k) else "⬜ ") + label, "callback_data": "t:" + k}]
            for k, label in TOGGLES]
    rows.append([{"text": "Stop and delete me", "callback_data": "stop"}])
    return {"inline_keyboard": rows}


PRIVACY = ("The bot keeps only the number Telegram uses to reach this chat, "
           "your start date and your choices, encrypted. No name, username, "
           "phone number or messages are kept. /stop deletes all of it.")


def welcome(sub, today):
    s = dt.date.fromisoformat(sub["s"])
    when = "today" if s == today else f"Monday, {s:%B} {s.day}"
    return (f"<b>Liturgical Greek</b>\n\nYour Week 1 begins {when}. A short lesson comes "
            f"every day at 8:56 AM Pacific, and a reminder before the livestreamed "
            f"services you choose below. Tap a line to turn it on or off.\n\n"
            f"{PRIVACY}\n\nCommands: /settings /today /restart /stop")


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
        elif data.startswith("t:") and data[2:] in DEFAULTS:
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
        sub["l"] = True
        say(chat, welcome(sub, today), keyboard(sub))
    elif cmd == "/today":
        msgs = send_lesson.build(today, dt.date.fromisoformat(sub["s"]))
        if not msgs:
            s = dt.date.fromisoformat(sub["s"])
            msgs = [f"Your Week 1 begins Monday, {s:%B} {s.day}." if s > today else "You've finished all 24 weeks."]
        for t in msgs:
            say(chat, t)
    elif cmd == "/privacy":
        say(chat, PRIVACY)
    else:
        say(chat, welcome(sub, today), keyboard(sub))


# ---------- scheduled sends ----------

def send_to(state, chat, texts):
    try:
        for t in texts:
            say(chat, t)
            time.sleep(0.05)
        return True
    except Blocked:
        state["subs"].pop(chat, None)
        return False


def due(state, t):
    """Send everything due at time t. Returns True if state changed."""
    today, changed = t.date(), False
    if t.time() >= LESSON_AT:
        for chat, sub in list(state["subs"].items()):
            if not sub.get("l") or sub.get("ls") == today.isoformat():
                continue
            start = dt.date.fromisoformat(sub["s"])
            if start > today:
                continue
            msgs = send_lesson.build(today, start)
            if not msgs:
                msgs = ["You've finished all 24 weeks of the course. Daily lessons are now off; "
                        "service reminders stay as they are. Send /restart to go through it again."]
                sub["l"] = False
            if send_to(state, chat, msgs) and chat in state["subs"]:
                sub["ls"] = today.isoformat()
            changed = True
    for k, kind, name, start in services_on(today):
        if k in state["rem"] or not (start - LEAD <= t < start + LATE):
            continue
        when = f"{start:%-I:%M %p}"
        text = (f"<b>{name}</b> {'starts' if t < start else 'started'} at {when}.\n"
                f'<a href="{LIVE}">Watch the livestream</a>')
        for chat, sub in list(state["subs"].items()):
            if sub.get(kind):
                send_to(state, chat, [text])
        state["rem"] = (state["rem"] + [k])[-60:]
        changed = True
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
    if state.get("meta") != META:
        api("setMyCommands", commands=[
            {"command": "start", "description": "Begin the course and choose reminders"},
            {"command": "settings", "description": "Change lessons and reminders"},
            {"command": "today", "description": "Send today's lesson again"},
            {"command": "restart", "description": "Start over at Week 1"},
            {"command": "privacy", "description": "What the bot keeps"},
            {"command": "stop", "description": "Stop and delete everything about me"}])
        api("setMyDescription", description=(
            "Daily liturgical Greek lessons and reminders before the livestreamed services "
            "of the Greek Orthodox Church of the Annunciation, Sacramento. Tap Start, then "
            "allow up to 15 minutes for the first reply. No names or phone numbers are kept."))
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
