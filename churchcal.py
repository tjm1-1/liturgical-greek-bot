"""churchcal.py: Greek Orthodox (GOARCH) church calendar for any date.

Fixed feasts follow the Revised Julian ("New") calendar, so they keep the
same civil date every year. The movable cycle (Triodion, Great Lent,
Holy Week, Pentecostarion) is counted from each year's Orthodox Pascha,
computed with the Julian Paschalion and converted to the civil calendar.
The tone of the week (Octoechos) restarts every year after Thomas Sunday.

Mirror of churchcal.js; both must give identical results
(test: node test_churchcal.js && python3 test_churchcal.py).
"""
import datetime

MOVABLE = {
    0: "Holy Pascha",
    1: "Bright Monday",
    2: "Bright Tuesday",
    3: "Bright Wednesday",
    4: "Bright Thursday",
    5: "Life-giving Spring",
    6: "Bright Saturday",
    7: "Sunday of Thomas",
    14: "Sunday of the Myrrh-bearing Women",
    21: "Sunday of the Paralytic",
    24: "Mid-Pentecost",
    28: "Sunday of the Samaritan Woman",
    35: "Sunday of the Blind Man",
    38: "Apodosis of Pascha",
    39: "Holy Ascension",
    42: "Sunday of the Holy Fathers of the First Ecumenical Council",
    48: "Saturday of Souls",
    49: "Holy Pentecost",
    50: "Monday of the Holy Spirit",
    56: "Sunday of All Saints",
    -70: "Sunday of the Publican and Pharisee",
    -63: "Sunday of the Prodigal Son",
    -57: "Saturday of Souls",
    -56: "Judgment Sunday (Meatfare Sunday)",
    -50: "Saturday of the Holy Ascetics",
    -49: "Forgiveness Sunday",
    -48: "Clean Monday",
    -43: "Saturday of St. Theodore",
    -42: "Sunday of Orthodoxy",
    -35: "Sunday of St. Gregory Palamas",
    -28: "Sunday of the Holy Cross",
    -21: "Sunday of St. John of the Ladder",
    -15: "Saturday of the Akathist",
    -14: "Sunday of St. Mary of Egypt",
    -8: "Saturday of Lazarus",
    -7: "Palm Sunday",
    -6: "Holy Monday",
    -5: "Holy Tuesday",
    -4: "Holy Wednesday",
    -3: "Holy Thursday",
    -2: "Holy Friday",
    -1: "Holy Saturday",
}
MOVABLE_KEYS = {0: "pascha", 39: "ascension", 49: "pentecost", -48: "lent", -7: "palm"}
FIXED = {
    101: ("circumcision", "Circumcision of Christ; St. Basil the Great"),
    106: ("theophany", "Holy Theophany"),
    202: ("presentation", "Presentation of Christ in the Temple"),
    325: ("annunciation", "Annunciation of the Theotokos"),
    629: ("apostles", "Holy Apostles Peter and Paul"),
    806: ("transfiguration", "Holy Transfiguration"),
    815: ("dormition", "Dormition of the Theotokos"),
    829: ("beheading", "Beheading of St. John the Baptist"),
    901: ("newyear", "Ecclesiastical New Year"),
    908: ("nativity-theotokos", "Nativity of the Theotokos"),
    914: ("cross", "Elevation of the Holy Cross"),
    1121: ("entry", "Entry of the Theotokos into the Temple"),
    1225: ("nativity", "Nativity of Christ"),
}
FIXED_SUNDAYS = [
    (713, 719, "Sunday of the Holy Fathers of the 4th Ecumenical Council"),
    (907, 913, "Sunday before Holy Cross"),
    (915, 921, "Sunday after Holy Cross"),
    (1011, 1017, "Sunday of the 7th Ecumenical Council"),
    (1211, 1217, "11th Sunday of Luke"),
    (1218, 1224, "Sunday before Nativity"),
    (1226, 1231, "Sunday after Nativity"),
    (102, 105, "Sunday before Epiphany"),
    (107, 113, "Sunday after Epiphany"),
]
TONE_NAMES = ["First Tone","Second Tone","Third Tone","Fourth Tone","Plagal of the First Tone","Plagal of the Second Tone","Grave Tone","Plagal of the Fourth Tone"]
# Feasts whose readings replace the Sunday of Luke or Matthew that day.
TAKES_SUNDAY = {130, 202, 806, 901, 815, 829, 914, 926, 1018, 1116, 1121, 1130}
# Wednesdays and Fridays outside the long fasts that GOARCH relaxes for a feast.
RELAX_FISH = {202, 806, 908, 1121}
RELAX_WINE = {702, 901, 1001, 1006, 1112}
# Bright Week: each day takes its own tone (Grave is skipped).
BRIGHT_TONES = [1, 2, 3, 4, 5, 6, 8]


def to_date(x):
    if isinstance(x, datetime.datetime):
        return x.date()
    if isinstance(x, datetime.date):
        return x
    return datetime.date.fromisoformat(str(x))


def _md(d):
    return d.month * 100 + d.day


def _dow(d):
    """0 = Sunday ... 6 = Saturday (same as JavaScript getDay)."""
    return (d.weekday() + 1) % 7


def pascha(year):
    """Orthodox Pascha: Julian computus (Meeus), shifted to the civil date."""
    a, b, c = year % 4, year % 7, year % 19
    d = (19 * c + 15) % 30
    e = (2 * a + 4 * b - d + 34) % 7
    month, day = (d + e + 114) // 31, (d + e + 114) % 31 + 1
    shift = year // 100 - year // 400 - 2
    return datetime.date(year, month, day) + datetime.timedelta(days=shift)


def tone(x):
    """Tone of the week (1-8), or None from Lazarus Saturday to Holy Saturday.
    Sunday k weeks after Pascha has tone ((k-1) mod 8)+1, counted from the
    latest Pascha; weekdays take the tone of the Sunday before."""
    d = to_date(x)
    o = (d - pascha(d.year)).days
    if 0 <= o <= 6:
        return BRIGHT_TONES[o]
    if -8 <= o <= -1:
        return None
    if o < 0:
        o = (d - pascha(d.year - 1)).days
    k = o // 7
    return (k - 1) % 8 + 1


def season(d, o):
    m = _md(d)
    if -70 <= o <= -49:
        return "Triodion"
    if -48 <= o <= -9:
        return "Great Lent"
    if -8 <= o <= -1:
        return "Holy Week"
    if 0 <= o <= 6:
        return "Bright Week"
    if 7 <= o <= 56:
        return "Pentecostarion"
    if 1115 <= m <= 1224:
        return "Nativity Fast"
    if m >= 1225 or m <= 105:
        return "Twelve Days of Christmas"
    if o >= 57 and m <= 628:
        return "Apostles’ Fast"
    if 801 <= m <= 814:
        return "Dormition Fast"
    return None


def fast(x):
    """'strict' | 'wine' (wine and oil) | 'fish' | 'dairy' | 'free'."""
    d = to_date(x)
    m, dow = _md(d), _dow(d)
    wf, wkend = dow in (3, 5), dow in (0, 6)
    o = (d - pascha(d.year)).days
    if 1115 <= m <= 1211:
        return "fish" if m == 1121 else ("strict" if wf else "fish")
    if 1212 <= m <= 1220:
        return "wine" if wkend or m in (1215, 1217, 1220) else "strict"
    if 1221 <= m <= 1224 or m == 105:
        return "wine" if wkend else "strict"
    if m >= 1225 or m <= 104 or m == 106:
        return "free"
    if -69 <= o <= -64 or 0 <= o <= 6 or 50 <= o <= 55:
        return "free"
    if -55 <= o <= -49:
        return "dairy"
    if -48 <= o <= -1:
        if m == 325 or o == -7:
            return "fish"
        if o in (-8, -3):
            return "wine"
        return "wine" if wkend and o < -6 else "strict"
    if 7 <= o <= 49:
        return "wine" if wf else "free"
    if o >= 57 and m <= 628:   # Apostles' fast
        return "wine" if wf else "fish"
    if 801 <= m <= 814:        # Dormition fast
        return "fish" if m == 806 else ("wine" if wkend else "strict")
    if m in (829, 914):
        return "wine" if wkend else "strict"
    if wf and m in RELAX_FISH:
        return "fish"
    if wf and (m in RELAX_WINE or m == 224):
        return "wine"
    return "strict" if wf else "free"


def _sunday_name(d, o):
    if _dow(d) != 0:
        return None
    if o in MOVABLE:
        return MOVABLE[o]
    m = _md(d)
    for a, b, name in FIXED_SUNDAYS:
        if a <= m <= b:
            return name
    if m in TAKES_SUNDAY:
        return None
    return _lectionary(d, o)


def _ordinal(n):
    s = "th" if 11 <= n % 100 <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{s}"


def _sundays_between(a, b):
    """Sundays strictly after a and strictly before b."""
    out, s = [], a + datetime.timedelta(days=7 - _dow(a))
    while (b - s).days > 0:
        out.append(s)
        s += datetime.timedelta(days=7)
    return out


def _sunday_after(y, m, dd):
    x = datetime.date(y, m, dd)
    return x + datetime.timedelta(days=7 - _dow(x))


def _luke_autumn(y):
    """Autumn Sundays of Luke (Greek order); see churchcal.js lukeAutumn."""
    start, ff = _sunday_after(y, 9, 14), _sunday_after(y, 12, 10)
    slots, out, seq = _sundays_between(start, ff), {}, [1, 2, 3, 6, 7, 8, 9, 13, 14]
    for i, s in enumerate(slots):
        m = _md(s)
        if 1011 <= m <= 1017:
            continue
        out[s.isoformat()] = 10 if i == len(slots) - 1 else 5 if 1030 <= m <= 1105 else seq.pop(0)
    return out, [n for n in seq if n >= 13]


def _luke_winter(y):
    """Sundays after Epiphany to the Triodion; see churchcal.js lukeWinter."""
    after, p70 = _sunday_after(y, 1, 6), pascha(y) - datetime.timedelta(days=70)
    slots = [s for s in _sundays_between(after, p70) if _md(s) not in TAKES_SUNDAY]
    core = [12] + _luke_autumn(y - 1)[1] + [15]
    while len(core) > len(slots) and len(core) > 2:
        del core[1]
    if len(core) > len(slots):
        core = core[len(core) - len(slots):]
    extra = len(slots) - len(core)
    tail = ["M16", "M17"] if extra >= 2 else ["M17"] if extra == 1 else []
    names = core + [None] * max(0, extra - 2) + tail
    return {s.isoformat(): names[i] for i, s in enumerate(slots)}


def _lectionary(d, o):
    y, m = d.year, _md(d)
    after_cross = _sunday_after(y, 9, 14)
    if o > 56 and (d - after_cross).days < 0:
        return _ordinal((o - 56) // 7 + 1) + " Sunday of Matthew"
    if (d - after_cross).days > 0 and m < 1211:
        n = _luke_autumn(y)[0].get(d.isoformat())
        return _ordinal(n) + " Sunday of Luke" if n else None
    if o < -70 and m >= 114:
        n = _luke_winter(y).get(d.isoformat())
        if n == "M16":
            return "16th Sunday of Matthew"
        if n == "M17":
            return "Sunday of the Canaanite"
        return _ordinal(n) + " Sunday of Luke" if n else None
    return None


def day(x):
    d = to_date(x)
    P = pascha(d.year)
    o = (d - P).days
    fx = FIXED.get(_md(d))
    t = tone(d)
    return {
        "iso": d.isoformat(),
        "pascha": P.isoformat(),
        "paschaOffset": o,
        "season": season(d, o),
        "sunday": _sunday_name(d, o),
        "movable": MOVABLE.get(o),
        "feast": fx[1] if fx else None,
        "feastKey": fx[0] if fx else MOVABLE_KEYS.get(o),
        "tone": t,
        "toneName": TONE_NAMES[t - 1] if t else None,
        "fast": fast(d),
    }


def next_feasts(from_date=None, n=5):
    """Next n great feasts (fixed and movable) on or after from_date."""
    d0 = to_date(from_date or datetime.date.today())
    out = []
    for y in (d0.year, d0.year + 1):
        for k in sorted(FIXED):
            out.append({"date": datetime.date(y, k // 100, k % 100).isoformat(),
                        "key": FIXED[k][0], "name": FIXED[k][1]})
        P = pascha(y)
        # same order as the JS object: non-negative offsets first, then negatives
        for o in sorted(k for k in MOVABLE_KEYS if k >= 0) + [k for k in MOVABLE_KEYS if k < 0]:
            name = "Great Lent begins" if o == -48 else MOVABLE[o]
            out.append({"date": (P + datetime.timedelta(days=o)).isoformat(),
                        "key": MOVABLE_KEYS[o], "name": name})
    s = d0.isoformat()
    out = sorted((f for f in out if f["date"] >= s), key=lambda f: f["date"])
    return out[:n]
