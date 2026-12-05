"""python3 test_build_audio.py: what the voice is given for each text, and what happens when it answers
with no sound. The voice is a stand-in; nothing is recorded and no key is needed."""
import os, re, sys, unicodedata

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
import build_audio as ba

bad = 0
def eq(what, got, want):
    global bad
    if got != want:
        bad += 1
        print("FAIL", what, "got", got, "want", want)

lines, words = ba.played_lines()
texts = lines + words
eq("the page plays some Greek", len(texts) > 1000, True)

# The marks spoken() takes off or rewrites: breathings, koronis, iota subscript, and the three accents.
MARKS = "̓̔̓ͅ᾽᾿῝́́͂"
def letters(s):
    """A text with those marks, and the book's footnote asterisk, left out: what must never change, whatever the voice is given."""
    return unicodedata.normalize("NFC", "".join(c for c in unicodedata.normalize("NFD", s.replace("*", "")) if c not in MARKS))
def accents(s):
    return unicodedata.normalize("NFD", s).count("́")
def syllables(word):
    plain = "".join(c for c in unicodedata.normalize("NFD", word.lower()) if unicodedata.category(c)[0] == "L")
    return len(ba.VOWEL_GROUP.findall(plain))

# The vowel groups are written with the plain small letters of the Greek alphabet, not look-alikes.
eq("vowel pattern is plain Greek", {ord(c) for c in ba.VOWEL_GROUP.pattern if c not in "|[]"} <= set(range(0x3B1, 0x3CA)), True)

changed_by_modern = 0
for t in texts:
    forms = ba.spellings(t)
    if forms[0] != ba.spoken(t):
        eq("the first spelling is the usual one: " + t, forms[0], ba.spoken(t))
    if len(forms) != len(set(forms)) or not 1 <= len(forms) <= 4:
        eq("spellings are few and all different: " + t, forms, "1 to 4 different spellings")
    for f in forms:
        if letters(f.rstrip(".")) != letters(t).rstrip(".") and letters(f) != letters(t):
            eq("a spelling keeps every letter and every other sign: " + t, f, t)
        if re.search("[ἀ-῿̀̓̔͂ͅ]", unicodedata.normalize("NFD", f)):
            eq("a spelling has no polytonic letter or mark: " + t, f, "modern letters only")
    usual, mod = forms[0], ba.modern(forms[0])
    changed_by_modern += usual != mod
    uw, mw = usual.split(" "), mod.split(" ")
    if len(uw) != len(mw):
        eq("modern() keeps the words: " + t, mod, usual)
        continue
    for a, b in zip(uw, mw):
        if a == b:
            continue
        # A word modern() changed: it had one accent, has one syllable, and lost nothing but the accent.
        if not (accents(a) >= 1 and accents(b) == 0 and syllables(a) == 1 and letters(a) == letters(b)):
            eq("modern() only takes the accent off a word of one syllable: " + t, b, a)
    for b in mw:
        if syllables(b) >= 2 and accents(b) == 0 and accents(uw[mw.index(b)]) > 0:
            eq("modern() leaves longer words alone: " + t, b, uw[mw.index(b)])
eq("modern() changes some texts and not all", 0 < changed_by_modern < len(texts), True)

# The phrase of #79, found by its file id so that no Greek is typed here.
ID79 = "5d55a254b01656d4"
phrase = [t for t in texts if ba.line_id(t) == ID79]
eq("the phrase of #79 is still on the page", len(phrase), 1)
if phrase:
    t = phrase[0]
    f = ba.spellings(t)
    eq("#79: four spellings", len(f), 4)
    eq("#79: the file id comes from the stored text, not from a spelling", ba.line_id(t), ID79)
    eq("#79: three words, three accents as usually spelled", (len(f[0].split()), accents(f[0])), (3, 3))
    eq("#79: the one-syllable word in the middle loses its accent", [accents(w) for w in f[1].split()], [1, 0, 1])
    eq("#79: then the usual spelling with a full stop", f[2], f[0] + ".")
    eq("#79: then the modern spelling with a full stop", f[3], f[1] + ".")

    # A stand-in voice: it answers from a list, one answer for each time it is asked.
    def voice(answers):
        asked = []
        def ask(say, rate):
            asked.append((say, rate))
            return answers[len(asked) - 1] if len(asked) <= len(answers) else b""
        return ask, asked

    ask, asked = voice([b"mp3"])
    eq("sound at once: one request", ba.record(t, None, ask), (b"mp3", f[0], 1))
    ask, asked = voice([b"", b"mp3"])
    eq("no sound, then sound: the usual spelling is asked for twice", ba.record(t, "-30%", ask), (b"mp3", f[0], 2))
    eq("the slow rate goes with every request", asked, [(f[0], "-30%"), (f[0], "-30%")])
    ask, asked = voice([b"", b"", b"mp3"])
    eq("no sound as usually spelled: the modern spelling is next", ba.record(t, None, ask), (b"mp3", f[1], 3))
    ask, asked = voice([b"", b"", b"", b"mp3"])
    eq("then the usual spelling with a full stop", ba.record(t, None, ask), (b"mp3", f[2], 4))
    ask, asked = voice([])
    eq("no sound from any spelling", ba.record(t, None, ask), (b"", None, 5))
    eq("the order asked", [a[0] for a in asked], [f[0], f[0], f[1], f[2], f[3]])

# A text that ends in a comma or a full stop gets no full stop added.
for t in [x for x in texts if x[-1:] in ",."][:50]:
    if any(s.endswith((",.", "..")) for s in ba.spellings(t)):
        eq("no full stop after punctuation: " + t, ba.spellings(t), "no doubled punctuation")

# The request carries the spelling exactly, with the three XML signs written safely.
eq("request holds the spelling", ba.ssml("a & b < c") .count("a &amp; b &lt; c"), 1)
eq("request: slow recordings name the rate", "<prosody rate='-30%'>x</prosody>" in ba.ssml("x", "-30%"), True)
eq("request: normal recordings have no rate", "prosody" in ba.ssml("x"), False)

print(f"{bad} failed" if bad else "all audio checks passed")
sys.exit(1 if bad else 0)
