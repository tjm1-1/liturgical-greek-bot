"""The parish's own settings.

send_lesson.py and bot.py take their times, links and wording from here. parish.json next to
this file holds example values only. The real ones, and the parish's own extra services, go in
the PARISH secret (one line of JSON with the same keys, plus "services"), so the public files
do not say where or when the parish meets. A key in PARISH wins over the same key in parish.json.

A key that is missing or cannot be read keeps the value below and prints a warning: a slip in
the settings must not stop the lessons. `python3 tools/check_data.py` reports slips in
parish.json as errors, on every pull request.
"""
import datetime, json, os, types

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "parish.json")
WARN = "::warning::" if os.environ.get("GITHUB_ACTIONS") else "warning: "


def _time(v):
    if not isinstance(v, str) or len(v.split(":")) != 2:
        raise ValueError("a time must look like 08:56")
    h, m = map(int, v.split(":"))
    return datetime.time(h, m)


def _text(v):
    if not isinstance(v, str) or not v.strip():
        raise ValueError("must be a line of text")
    return v.strip()


def _link(v):
    v = _text(v)
    if not v.startswith(("https://", "http://")):
        raise ValueError("a link must begin with https://")
    return v


# key in parish.json -> (how to read it, the value used when it is missing or wrong)
KEYS = {
    "timezone": (_text, "UTC"),                        # for the lesson time and the service times
    "timezone_name": (_text, "UTC"),                   # how messages name it: "9:00 AM UTC"
    "channel_time": (_time, "09:00"),                  # the daily lesson, in the channel and from the bot
    "orthros": (_time, "09:00"),                       # Sunday Orthros
    "liturgy": (_time, "10:00"),                       # Sunday Divine Liturgy
    "service_book": (_text, "the service book"),       # "Follow along in the service book"
    "course_page": (_link, "https://tjm1-1.github.io/liturgical-greek-bot/study/"),
    "bot": (_link, "https://t.me/AnnunciationBot"),    # named in the channel's closing post
    "channel_start": (datetime.date.fromisoformat, "2026-11-30"),  # Week 1 of the channel; a Monday
}


RETIRED = {"lesson_time"}  # older settings, ignored: the bot's lesson now goes at channel_time


def read(path=None, secret=None):
    """(settings, problems). The settings always hold every key; problems lists what was wrong.

    secret is the PARISH secret's text (by default the PARISH environment variable): its keys win
    over parish.json. Its "services" list is kept as settings.services ([] when there is none)."""
    raw, problems = {}, []
    try:
        with open(path or FILE, encoding="utf-8") as f:
            raw = json.load(f)
        if not isinstance(raw, dict):
            raise ValueError("it must be one set of keys in { }")
    except FileNotFoundError:
        pass  # no file: every key keeps its usual value
    except ValueError as e:  # includes JSON that does not parse
        problems.append(f"parish.json cannot be read: {e}")
        raw = {}
    secret = os.environ.get("PARISH", "") if secret is None else secret
    services = []
    if secret.strip():
        try:
            extra = json.loads(secret)
            if not isinstance(extra, dict):
                raise ValueError("it must be one set of keys in { }")
        except ValueError as e:
            problems.append(f"PARISH secret cannot be read ({type(e).__name__}), so parish.json is used")
            extra = {}
        services = extra.pop("services", [])
        if not isinstance(services, list):
            problems.append("PARISH secret, services: must be a list of entries")
            services = []
        for key in extra:
            if key not in KEYS and key not in RETIRED:
                problems.append(f"PARISH secret, {key}: not a setting. The settings are {', '.join(KEYS)}, services")
        raw = {**raw, **{k: v for k, v in extra.items() if k in KEYS}}
    for key in RETIRED:
        raw.pop(key, None)
    out = {"services": services}
    for key, (convert, usual) in KEYS.items():
        out[key] = convert(usual)
        if key in raw:
            try:
                out[key] = convert(raw[key])
            except (ValueError, TypeError) as e:
                problems.append(f"parish.json, {key}: {e}. Using {usual}")
    problems += [f"parish.json, {key}: not a setting. The settings are {', '.join(KEYS)}" for key in raw if key not in KEYS]
    return types.SimpleNamespace(**out), problems


def clock(t, ampm=True):
    """A time as messages show it: 8:56 AM, or 8:56 with ampm=False."""
    return f"{t.hour % 12 or 12}:{t.minute:02d}" + ((" AM" if t.hour < 12 else " PM") if ampm else "")


P, _problems = read()
for _p in _problems:
    print(WARN + _p)
if os.environ.get("TG_TOKEN") and not os.environ.get("PARISH", "").strip():
    print(WARN + "The PARISH secret is not set, so the example settings in parish.json are used.")
