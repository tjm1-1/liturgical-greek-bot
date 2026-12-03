"""Record the Greek lines the study page plays, with the Azure neural voice.

Each line gets two MP3s in docs/study/audio/: <id>.mp3 (normal speed) and
<id>-slow.mp3. <id> is the first 16 hex characters of the SHA-256 of the
exact Greek text (UTF-8), so the study page finds a file from the text alone.
index.json lists id -> text for every line that has both files.

Only lines without files are recorded. The text is sent exactly as stored.

  python tools/build_audio.py --list      # count what's missing; no key needed
  AZURE_SPEECH_KEY=... AZURE_SPEECH_REGION=westus2 python tools/build_audio.py
"""
import argparse
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "study" / "audio"
SOURCES = [ROOT / "data.json", ROOT / "docs" / "study" / "data.json"]
VOICE = "el-GR-NestorasNeural"
SLOW = "-30%"
FORMAT = "audio-24khz-48kbitrate-mono-mp3"
GAP = 3.2  # seconds between requests; the free tier allows 20 a minute


def line_id(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def played_lines():
    """Every Greek string the study page gives a speaker button."""
    seen, out = set(), []
    for src in SOURCES:
        if not src.exists():
            continue
        for page in json.loads(src.read_text(encoding="utf-8")):
            for b in page.get("blocks", []):
                rows = []
                if b.get("t") == "greek":
                    rows = [r[0] for r in b.get("rows", []) if r and r[0]]
                elif b.get("t") == "table" and (b.get("head") or [""])[0] in ("Letter", "Pair"):
                    rows = [r[0] for r in b.get("rows", []) if r and r[0]]
                for t in rows:
                    if t not in seen:
                        seen.add(t)
                        out.append(t)
    return out


def ssml(text, rate=None):
    body = escape(text)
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
            if not data:
                raise RuntimeError("empty audio")
            return data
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


def write_index(lines):
    idx = {}
    for t in lines:
        i = line_id(t)
        if (OUT / f"{i}.mp3").exists() and (OUT / f"{i}-slow.mp3").exists():
            idx[i] = t
    old = OUT / "index.json"
    if old.exists():  # keep entries for lines no longer in the lessons; their files stay
        for i, t in json.loads(old.read_text(encoding="utf-8")).items():
            if i not in idx and (OUT / f"{i}.mp3").exists() and (OUT / f"{i}-slow.mp3").exists():
                idx[i] = t
    (OUT / "index.json").write_text(
        json.dumps(dict(sorted(idx.items())), ensure_ascii=False, indent=0) + "\n", encoding="utf-8"
    )
    return idx


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true", help="only count missing lines")
    ap.add_argument("--limit", type=int, default=0, help="record at most this many lines")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    lines = played_lines()
    ids = {}
    for t in lines:
        i = line_id(t)
        if i in ids and ids[i] != t:
            sys.exit(f"Two lines share id {i}; lengthen the id.")
        ids[i] = t
    todo = [t for t in lines
            if not ((OUT / f"{line_id(t)}.mp3").exists() and (OUT / f"{line_id(t)}-slow.mp3").exists())]
    if a.limit:
        todo = todo[: a.limit]
    chars = sum(len(t) for t in todo) * 2
    print(f"{len(lines)} lines on the study page; {len(todo)} to record ({chars} characters, both speeds).")
    if a.list:
        return

    key = os.environ.get("AZURE_SPEECH_KEY", "").strip()
    region = os.environ.get("AZURE_SPEECH_REGION", "").strip()
    if not key or not region:
        sys.exit("AZURE_SPEECH_KEY and AZURE_SPEECH_REGION must be set.")
    OUT.mkdir(parents=True, exist_ok=True)

    failed = 0
    for n, t in enumerate(todo, 1):
        i = line_id(t)
        try:
            for name, rate in ((f"{i}.mp3", None), (f"{i}-slow.mp3", SLOW)):
                if not (OUT / name).exists():
                    (OUT / name).write_bytes(synth(key, region, t, rate))
                    time.sleep(GAP)
            print(f"[{n}/{len(todo)}] {i} {t}")
        except RuntimeError as e:
            failed += 1
            print(f"[{n}/{len(todo)}] {i} FAILED ({e}): {t}")
    idx = write_index(lines)
    print(f"{len(idx)} lines have audio. {failed} failed.")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
