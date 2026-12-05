"""Record the Greek lines the study page plays, with the Azure neural voice.

Each line gets <id>.mp3 (normal speed) and <id>-slow.mp3 in docs/study/audio/;
Greek words and phrases inside notes, tables and lists get <id>.mp3 only.
<id> is the first 16 hex characters of the SHA-256 of the exact Greek text
(UTF-8), so the study page finds a file from the text alone. index.json lists
id -> [text, 1 if slow].

Only texts without files are recorded. The text is sent exactly as stored.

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
VOICE = "el-GR-NestorasNeural"
SLOW = "-30%"
FORMAT = "audio-24khz-48kbitrate-mono-mp3"
# Recordings made before this version are made again. 2: the voice is given the monotonic spelling (see spoken()).
VERSION = 2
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
                        if r and r[0]:
                            lines.setdefault(r[0], None)
            walk(page)
    if PAGE.exists():
        for m in PAGE_LIT.finditer(PAGE.read_text(encoding="utf-8")):
            t = m.group(1)
            if len(re.findall(f"[{G}]", t)) >= 2:
                lines.setdefault(t, None)
    lines = list(lines)
    return lines, [t for t in words if t not in set(lines)]


def spoken(text):
    """The spelling the voice is given. The voice skips polytonic letters (ὁ, ἀ, ᾳ, ῶ) as unknown, so a word
    like Ἀμήν came out as "min". It gets the same text with breathings and iota subscripts dropped and every
    accent written as the one modern Greek uses. Only the voice sees this; the stored text, the file name and
    everything on the page stay exactly as printed."""
    d = unicodedata.normalize("NFD", text.replace("*", ""))  # the book's footnote asterisk is not read aloud
    d = re.sub("[\u0313\u0314\u0343\u0345\u1fbd\u1fbf\u1ffe]", "", d)  # breathings, koronis, iota subscript
    d = re.sub("[\u0300\u0342\u0341]", "\u0301", d)  # grave and circumflex -> acute (tonos)
    d = re.sub("\u0301+", "\u0301", d)
    return unicodedata.normalize("NFC", d)


def ssml(text, rate=None):
    body = escape(spoken(text))
    if rate:
        body = f"<prosody rate='{rate}'>{body}</prosody>"
    return (
        "<speak version='1.0' xml:lang='el-GR' xmlns='http://www.w3.org/2001/10/synthesis'>"
        f"<voice name='{VOICE}'>{body}</voice></speak>"
    )


def synth(key, region, text, rate):
    req = urllib.request.Request(
        f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1",
        data=ssml(text, rate).encode("utf-8"),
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
            return data  # empty for marks with no sound (a lone breathing or accent)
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


FRESH = set()  # ids recorded at VERSION


def load_fresh():
    old = OUT / "index.json"
    if old.exists():
        for i, v in json.loads(old.read_text(encoding="utf-8")).items():
            if (len(v) > 2 and v[2] >= VERSION) or spoken(v[0]) == v[0]:  # version 1 sent the text as stored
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
                idx[i] = [v[0], 1 if files(i, True) else 0, VERSION if i in FRESH else 1]
    for t in texts:
        i = line_id(t)
        if files(i, False):
            idx[i] = [t, 1 if files(i, True) else 0, VERSION if i in FRESH else 1]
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

    load_fresh()
    lines, words = played_lines()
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

    failed, silent = 0, 0
    for n, (t, slow) in enumerate(todo, 1):
        i = line_id(t)
        try:
            for name, rate in ((f"{i}.mp3", None), (f"{i}-slow.mp3", SLOW))[: 2 if slow else 1]:
                data = synth(key, region, t, rate)
                time.sleep(GAP)
                if not data:
                    raise LookupError
                (OUT / name).write_bytes(data)
            FRESH.add(i)
            print(f"[{n}/{len(todo)}] {i} {t}")
        except LookupError:
            silent += 1
            print(f"[{n}/{len(todo)}] {i} no sound for this text; the page uses the device voice: {t}")
        except RuntimeError as e:
            failed += 1
            print(f"[{n}/{len(todo)}] {i} FAILED ({e}): {t}")
        if n % 50 == 0:
            write_index(ids.values())
    idx = write_index(ids.values())
    print(f"{len(idx)} texts have audio. {silent} have no sound. {failed} failed.")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
