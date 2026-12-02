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
    -77: "Sunday of Zacchaeus",
    -70: "Sunday of the Publican and the Pharisee",
    -63: "Sunday of the Prodigal Son",
    -57: "Saturday of Souls",
    -56: "Sunday of the Last Judgment (Meatfare)",
    -50: "Saturday of the Holy Ascetics",
    -49: "Forgiveness Sunday (Cheesefare)",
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
    (713, 719, "Sunday of the Holy Fathers of the Fourth Ecumenical Council"),
    (907, 913, "Sunday before the Holy Cross"),
    (915, 921, "Sunday after the Holy Cross"),
    (1011, 1017, "Sunday of the Holy Fathers of the Seventh Ecumenical Council"),
    (1211, 1217, "Sunday of the Holy Forefathers"),
    (1218, 1224, "Sunday before the Nativity"),
    (1226, 1231, "Sunday after the Nativity"),
    (102, 105, "Sunday before Theophany"),
    (107, 113, "Sunday after Theophany"),
]
# Sunday Gospel names for single dates, copied exactly from GOARCH's readings
# pages. The Greek Lukan cycle reorders some Sundays, so these are not computed.
LECTIONARY = {
    "2026-12-06": "Tenth Sunday of Luke",
}
TONE_NAMES = ["First Tone","Second Tone","Third Tone","Fourth Tone","Plagal of the First Tone","Plagal of the Second Tone","Grave Tone","Plagal of the Fourth Tone"]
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
    if 1115 <= m <= 1217:
        return "wine" if m == 1125 else ("strict" if wf else "fish")
    if 1218 <= m <= 1223:
        return "wine"
    if m in (1224, 105):
        return "strict"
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
        return "strict"
    if m == 224 and wf:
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
    return LECTIONARY.get(d.isoformat())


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
