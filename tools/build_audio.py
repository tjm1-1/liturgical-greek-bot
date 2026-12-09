"""Record the Greek lines the study page plays, with the Azure neural voice.

Each line gets <id>.mp3 (normal speed) and <id>-slow.mp3 in docs/study/audio/;
Greek words and phrases inside notes, tables and lists, and the lines of
Follow the Liturgy (docs/study/liturgy.json), get <id>.mp3 only.
<id> is the first 16 hex characters of the SHA-256 of the exact Greek text
(UTF-8), so the study page finds a file from the text alone. index.json lists
id -> [text, 1 if slow].

Only texts without files are recorded. The voice is given the text in modern
spelling (see spoken()); the stored text and the file names never change.

  python tools/build_audio.py --list      # count what's missing; no key needed
  AZURE_SPEECH_KEY=... AZURE_SPEECH_REGION=westus2 python tools/build_audio.py
"""
import argparse
import hashlib
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "study" / "audio"
SOURCES = [ROOT / "data.json", ROOT / "docs" / "study" / "data.json"]
PAGE = ROOT / "docs" / "study" / "index.html"
LITURGY = ROOT / "docs" / "study" / "liturgy.json"  # the book's lines the Follow the Liturgy page plays
VOICE = "el-GR-NestorasNeural"
SLOW = "-30%"
FORMAT = "audio-24khz-48kbitrate-mono-mp3"
# What the voice is given has changed twice (see SPELLING). A recording is made again only if the spelling of
# its own text changed since the version it was made at. 2: the monotonic spelling. 3: numbers are not read
# out, and a one-syllable word made only of vowels has no accent. 4: a word shortened with an apostrophe is
# joined to the next word, and letters, letter pairs and a lone shortened word are given as sounds (see SOUNDS).
VERSION = 4
GAP = 3.2  # seconds between requests; the free tier allows 20 a minute


def line_id(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


G = "\u0370-\u03ff\u1f00-\u1fff"
# The study page's own pattern for a run of Greek inside English text (GRX in index.html).
GRX = re.compile(f"[{G}][{G}\u02bc'\u2019\u00b7]*(?:[ ,.]+[{G}][{G}\u02bc'\u2019\u00b7]*)*")
# A quoted string in the page that is only Greek: headings and labels the page itself holds.
PAGE_LIT = re.compile(f"'([{G} ,.!;\u00b7\u02bc\u2019]+)'")


def inline_runs(s):
    """Greek runs in a piece of text, skipping word parts written with a hyphen (-ων, -σον)."""
    for m in GRX.finditer(s):
        if (m.start() and s[m.start() - 1] == "-") or (m.end() < len(s) and s[m.end()] == "-"):
            continue
        yield m.group()


def played_lines():
    """Every Greek string the study page plays.

    Returns (lines, words): lines get normal and slow recordings (each line of a
    lesson text, each letter and letter pair, each Greek heading and label in the
    page); words get a normal recording (Greek inside notes, tables and lists).
    """
    lines, words = {}, {}

    def walk(x):
        if isinstance(x, str):
            for t in inline_runs(x):
                words.setdefault(t, None)
        elif isinstance(x, list):
            for y in x:
                walk(y)
        elif isinstance(x, dict):
            for y in x.values():
                walk(y)

    for src in SOURCES:
        if not src.exists():
            continue
        for page in json.loads(src.read_text(encoding="utf-8")):
            for b in page.get("blocks", []):
                if b.get("t") == "greek":
                    for r in b.get("rows", []):
                        if r and r[0]:
                            lines.setdefault(r[0], None)
                elif b.get("t") == "table" and (b.get("head") or [""])[0] in ("Letter", "Pair"):
                    for r in b.get("rows", []):
                        if r and r[0] and not LATIN.search(r[0]):  # a row named in English is not read aloud
                            lines.setdefault(r[0], None)
                            SOUND_ROWS.add(r[0])
            walk(page)
    if LITURGY.exists():  # Follow the Liturgy plays each line of the service at normal speed
        for sec in json.loads(LITURGY.read_text(encoding="utf-8")):
            for r in sec.get("rows", []):
                if r.get("t") == "line" and (r.get("g") or "").strip():
                    words.setdefault(r["g"], None)
    if PAGE.exists():
        html = PAGE.read_text(encoding="utf-8")
        for m in PAGE_LIT.finditer(html):
            t = m.group(1)
            if "fonts.load" in html[max(0, m.start() - 80):m.start()]:  # a sample the page uses to load its font
                continue
            if len(re.findall(f"[{G}]", t)) >= 2:
                lines.setdefault(t, None)
    lines = list(lines)
    return lines, [t for t in words if t not in set(lines)]


LATIN = re.compile("[A-Za-z]")
SOUND_ROWS = set()  # the first cell of each row of a Letter or Pair table: filled in by played_lines()
ELIDED = re.compile(f"^[{G}]+[\u02bc'\u2019]$")  # a word on its own that lost its last vowel (an apostrophe)
JOIN = re.compile(f"([{G}])[\u02bc'\u2019]\\s+(?=[{G}])")  # a shortened word and the word after it
# The sound of each letter and letter pair, in the IPA symbols the voice knows for el-GR, so that the voice says the
# sound and not the letter's name. Longest first.
IPA = [("ου", "u"), ("ει", "i"), ("οι", "i"), ("υι", "i"), ("αι", "e"), ("αυ", "av"), ("ευ", "ev"),
       ("μπ", "mb"), ("ντ", "nd"), ("γγ", "ng"), ("γκ", "ng"), ("γχ", "nx"),
       ("α", "a"), ("β", "v"), ("γ", "\u0263"), ("δ", "\u00f0"), ("ε", "e"), ("ζ", "z"), ("η", "i"), ("θ", "\u03b8"),
       ("ι", "i"), ("κ", "k"), ("λ", "l"), ("μ", "m"), ("ν", "n"), ("ξ", "ks"), ("ο", "o"), ("π", "p"), ("ρ", "\u027e"),
       ("σ", "s"), ("ς", "s"), ("τ", "t"), ("υ", "i"), ("φ", "f"), ("χ", "x"), ("ψ", "ps"), ("ω", "o")]
SOUND_TOKEN = re.compile(r"/([^/\s]+)/(\S+)")


def ipa(item):
    """The sound of a letter, a letter pair or a short word, in IPA."""
    s, out = _letters(unicodedata.normalize("NFD", item)), ""
    while s:
        for g, sound in IPA:
            if s.startswith(g):
                out, s = out + sound, s[len(g):]
                break
        else:
            raise ValueError(f"no sound for {s[0]!r} in {item!r}")
    return out


def is_sound(text):
    """A text the voice is given as sounds: a row of a Letter or Pair table, or a shortened word on its own."""
    return text in SOUND_ROWS or bool(ELIDED.match(text))


def sounds(text):
    """Each different letter or pair in the text, as /sound/letters, with a comma between. "Β β" says v once."""
    items = []
    for it in re.split(r"[,\s]+", text):
        it = _letters(unicodedata.normalize("NFD", it)).replace("\u02bc", "")
        if it and it not in items:
            items.append(it)
    return ", ".join(f"/{ipa(it)}/{it}" for it in items)


WORD = re.compile(f"[{G}]+")
VOWEL_GROUP = re.compile("αι|ει|οι|υι|ου|αυ|ευ|ηυ|[αεηιουω]")
ONLY_VOWELS = re.compile("[αεηιουω]+")
# Words of one syllable that modern Greek still writes with an accent: "or", and the question words "where" and "how".
KEEPS_ACCENT = {unicodedata.normalize("NFC", w) for w in ("ή", "πού", "πώς")}
# "1. " before an article of the Creed, and "(3)" after a line that is said three times.
NUMBER = re.compile(r"^\d+\.\s+|\s*\(\d+\)")
TRIES = 2  # how often the usual spelling is asked for before another one is tried


def _letters(s):
    """The letters of a word, small, without the punctuation that can sit inside the Greek block."""
    return "".join(c for c in s.lower() if unicodedata.category(c)[0] == "L")


def _unaccent(m, only_vowels):
    """A word of one syllable without its accent; any other word as it is."""
    w = m.group()
    d = unicodedata.normalize("NFD", w)
    if "́" not in d or "̈" in d:  # no accent to take off; a diaeresis means two syllables
        return w
    base = _letters(d)
    if _letters(unicodedata.normalize("NFC", w)) in KEEPS_ACCENT or len(VOWEL_GROUP.findall(base)) != 1:
        return w
    if only_vowels and not ONLY_VOWELS.fullmatch(base):
        return w
    return unicodedata.normalize("NFC", d.replace("́", ""))


def spoken(text):
    """What the voice is given at version 4: spoken_v3(text), with a word shortened with an apostrophe joined to
    the next word (the voice read the shortened word letter by letter), and the sounds() of a letter, a letter pair
    or a shortened word on its own (the voice says a letter's name, not its sound)."""
    if is_sound(text):
        return sounds(text)
    return JOIN.sub(r"\1", spoken_v3(text))


def spoken_v3(text):
    """The spelling the voice is given at version 3. Only the voice sees it; the stored text, the file name and everything
    on the page stay exactly as printed. It is spoken_v2(text), with two things the recordings showed:

    - The voice reads a number aloud. So the "1." before an article of the Creed and the "(3)" after a line
      that is said three times are left out.
    - The voice reads an accented word made only of vowels letter by letter, and reads the same word without
      the accent as a sound. So a word of one syllable made only of vowels loses its accent."""
    return WORD.sub(lambda m: _unaccent(m, True), spoken_v2(NUMBER.sub("", text)))


def spoken_v2(text):
    """The spelling of version 2. The voice skips polytonic letters (ὁ, ἀ, ᾳ, ῶ) as unknown, so a word
    like Ἀμήν came out as "min". It gets the same text with breathings and iota subscripts dropped and every
    accent written as the one modern Greek uses."""
    d = unicodedata.normalize("NFD", text.replace("*", ""))  # the book's footnote asterisk is not read aloud
    d = re.sub("[\u0313\u0314\u0343\u0345\u1fbd\u1fbf\u1ffe]", "", d)  # breathings, koronis, iota subscript
    d = re.sub("[\u0300\u0342\u0341]", "\u0301", d)  # grave and circumflex -> acute (tonos)
    d = re.sub("\u0301+", "\u0301", d)
    return unicodedata.normalize("NFC", d)


def modern(say):
    """A spelling from spoken() with the accent taken off every word of one syllable, the way modern Greek
    writes them and the way the voice has learnt them. Words of two or more syllables are not touched."""
    return WORD.sub(lambda m: _unaccent(m, False), say)


def spellings(text):
    """What the voice is given for a text, in the order tried. The first is spoken(text), and nearly every
    text is recorded from it. The others are only for a text the voice answers with no sound: the same with
    one-syllable words unaccented, then each of the two closed with a full stop."""
    first = spoken(text)
    if is_sound(text):
        return [first]
    forms = [first, modern(first)]
    forms += [f + "." for f in forms if f[-1:].isalpha()]
    return list(dict.fromkeys(forms))


def record(text, rate, ask):
    """(audio, the spelling that gave it, how many times the voice was asked) for one recording.

    The voice now and then answers a text it can read with no audio at all (#79). So the usual spelling is
    asked for TRIES times, and then the other spellings once each. With no sound from any of them the audio
    is empty and the spelling is None. ask(spelling, rate) calls the voice."""
    asked = 0
    for n, say in enumerate(spellings(text)):
        for _ in range(TRIES if n == 0 else 1):
            asked += 1
            data = ask(say, rate)
            if data:
                return data, say, asked
    return b"", None, asked


def ssml(say, rate=None):
    """The request for one spelling, exactly as spellings() gives it."""
    body = SOUND_TOKEN.sub(lambda m: f"<phoneme alphabet='ipa' ph='{m.group(1)}'>{m.group(2)}</phoneme>", escape(say))
    if rate:
        body = f"<prosody rate='{rate}'>{body}</prosody>"
    return (
        "<speak version='1.0' xml:lang='el-GR' xmlns='http://www.w3.org/2001/10/synthesis'>"
        f"<voice name='{VOICE}'>{body}</voice></speak>"
    )


def synth(key, region, say, rate):
    req = urllib.request.Request(
        f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1",
        data=ssml(say, rate).encode("utf-8"),
        method="POST",
        headers={
            "Ocp-Apim-Subscription-Key": key,
            "Content-Type": "application/ssml+xml",
            "X-Microsoft-OutputFormat": FORMAT,
            "User-Agent": "liturgical-greek-audio",
        },
    )
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            return data  # empty when the voice has no sound for this spelling; record() then tries again
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < 5:
                wait = int(e.headers.get("Retry-After") or 0) or 15 * (attempt + 1)
                time.sleep(wait)
                continue
            raise RuntimeError(f"HTTP {e.code}") from None
        except urllib.error.URLError as e:
            if attempt < 5:
                time.sleep(10 * (attempt + 1))
                continue
            raise RuntimeError(str(e.reason)) from None


SPELLING = {1: lambda text: text, 2: spoken_v2, 3: spoken_v3, 4: spoken}  # what the voice was given at each version
FRESH = set()  # ids whose recording was made from the spelling the voice is given now
MADE = {}  # id -> the version its recording was made at


def load_fresh():
    """A recording is fresh if the voice was given, when it was made, what it would be given now."""
    old = OUT / "index.json"
    if old.exists():
        for i, v in json.loads(old.read_text(encoding="utf-8")).items():
            MADE[i] = v[2] if len(v) > 2 else 1
            was = SPELLING.get(MADE[i])
            if MADE[i] >= VERSION or (was and was(v[0]) == spoken(v[0])):
                FRESH.add(i)


def files(i, slow):
    return (OUT / f"{i}.mp3").exists() and (not slow or (OUT / f"{i}-slow.mp3").exists())


def has(i, slow):
    return i in FRESH and files(i, slow)


def write_index(texts):
    """index.json: id -> [text, 1 if there is a slow recording else 0, version], for every id with a file."""
    idx = {}
    old = OUT / "index.json"
    if old.exists():  # keep lines no longer in the lessons; their files stay
        for i, v in json.loads(old.read_text(encoding="utf-8")).items():
            if files(i, False):
                idx[i] = [v[0], 1 if files(i, True) else 0, MADE.get(i, 1)]
    for t in texts:
        i = line_id(t)
        if files(i, False):
            idx[i] = [t, 1 if files(i, True) else 0, MADE.get(i, 1)]
    old.write_text(
        json.dumps(dict(sorted(idx.items())), ensure_ascii=False, separators=(",", ":"), indent=0) + "\n",
        encoding="utf-8",
    )
    return idx


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true", help="only count what is missing")
    ap.add_argument("--limit", type=int, default=0, help="record at most this many texts")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    lines, words = played_lines()
    load_fresh()
    jobs = [(t, True) for t in lines] + [(t, False) for t in words]
    ids = {}
    for t, _ in jobs:
        i = line_id(t)
        if i in ids and ids[i] != t:
            sys.exit(f"Two texts share id {i}; lengthen the id.")
        ids[i] = t
    todo = [(t, slow) for t, slow in jobs if not has(line_id(t), slow)]
    if a.limit:
        todo = todo[: a.limit]
    reqs = sum(2 if slow else 1 for t, slow in todo)
    chars = sum(len(t) * (2 if slow else 1) for t, slow in todo)
    print(f"{len(lines)} lines (normal and slow) and {len(words)} words and phrases (normal) on the study page.")
    print(f"To record: {len(todo)} texts, {reqs} recordings, {chars} characters, about {reqs * (GAP + 1) / 60:.0f} minutes.")
    if a.list:
        return

    key = os.environ.get("AZURE_SPEECH_KEY", "").strip()
    region = os.environ.get("AZURE_SPEECH_REGION", "").strip()
    if not key or not region:
        sys.exit("AZURE_SPEECH_KEY and AZURE_SPEECH_REGION must be set.")
    OUT.mkdir(parents=True, exist_ok=True)

    def ask(say, rate):
        data = synth(key, region, say, rate)
        time.sleep(GAP)
        return data

    failed, silent, helped = 0, 0, 0
    for n, (t, slow) in enumerate(todo, 1):
        i = line_id(t)
        notes = []
        try:
            for name, rate in ((f"{i}.mp3", None), (f"{i}-slow.mp3", SLOW))[: 2 if slow else 1]:
                data, say, asked = record(t, rate, ask)
                if not data:
                    raise LookupError
                if say != spoken(t):
                    notes.append(f"no sound as usually spelled; {name} is recorded from: {say}")
                elif asked > 1:
                    notes.append(f"no sound at first; {name} came on try {asked}")
                (OUT / name).write_bytes(data)
            FRESH.add(i)
            MADE[i] = VERSION
            helped += bool(notes)
            print(f"[{n}/{len(todo)}] {i} {t}" + "".join(f" ({x})" for x in notes))
        except LookupError:
            silent += 1
            plays = "the page keeps playing the recording it already has" if files(i, False) else "the page uses the device voice"
            print(f"[{n}/{len(todo)}] {i} no sound for this text in any spelling tried ({' | '.join(spellings(t))}); {plays}: {t}")
        except RuntimeError as e:
            failed += 1
            print(f"[{n}/{len(todo)}] {i} FAILED ({e}): {t}")
        if n % 50 == 0:
            write_index(ids.values())
    idx = write_index(ids.values())
    print(f"{len(idx)} texts have audio. {silent} have no sound. {failed} failed."
          + (f" {helped} needed a second try or another spelling." if helped else ""))
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
