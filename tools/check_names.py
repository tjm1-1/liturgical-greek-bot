"""Keeps the owner's real name out of the repo, issues and pull requests.

The owner is called tjm1-1 (the GitHub username) everywhere. Words that must never appear are stored
only as salted SHA-256 hashes, so this file does not contain them.

  python3 tools/check_names.py            check every tracked file (names and contents)
  python3 tools/check_names.py --stdin    check text piped in, such as a PR title and body
  python3 tools/check_names.py --event    in a workflow: replace the word with tjm1-1 in the
                                          issue, pull request or comment that triggered it
"""
import hashlib, json, os, re, subprocess, sys, urllib.error, urllib.request

SALT = "liturgical-greek-names:"
BLOCKED = {
    "793e7134b26c86c12f8e5f0a370fb61aaa791cd0d4dcc516d87ca3609a8e8212",
}
REPLACEMENT = "tjm1-1"
WORD = re.compile(r"[^\W\d_]+")
_seen = {}


def blocked(word):
    w = word.lower()
    if w not in _seen:
        _seen[w] = hashlib.sha256((SALT + w).encode()).hexdigest() in BLOCKED
    return _seen[w]


def find(text):
    return any(blocked(m.group()) for m in WORD.finditer(text))


def clean(text):
    return WORD.sub(lambda m: REPLACEMENT if blocked(m.group()) else m.group(), text)


def check_files():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    paths = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True, check=True).stdout.decode().split("\0")
    bad = []
    for p in filter(None, paths):
        if find(p):
            bad.append(f"{p}: file name")
        try:
            with open(os.path.join(root, p), encoding="utf-8") as f:
                lines = f.read().splitlines()
        except (UnicodeDecodeError, IsADirectoryError, FileNotFoundError):
            continue
        bad += [f"{p}:{i}" for i, line in enumerate(lines, 1) if find(line)]
    return bad


def item_url(event):
    for key in ("comment", "review", "pull_request", "issue"):
        if key in event and event[key].get("html_url"):
            return event[key]["html_url"]
    return "the item that started this run"


def fix_event():
    event = json.load(open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8"))
    repo, token = os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"]
    api = f"https://api.github.com/repos/{repo}"
    method = "PATCH"
    if "comment" in event:
        c = event["comment"]
        kind = "pulls/comments" if "pull_request_review_id" in c else "issues/comments"
        url, fields = f"{api}/{kind}/{c['id']}", {"body": c.get("body") or ""}
    elif "review" in event:
        r, n = event["review"], event["pull_request"]["number"]
        url, fields = f"{api}/pulls/{n}/reviews/{r['id']}", {"body": r.get("body") or ""}
        method = "PUT"
    else:
        item = event.get("pull_request") or event["issue"]
        url = f"{api}/{'pulls' if 'pull_request' in event else 'issues'}/{item['number']}"
        fields = {"title": item.get("title") or "", "body": item.get("body") or ""}
    changed = {k: clean(v) for k, v in fields.items() if find(v)}
    if not changed:
        print("No blocked words.")
        return
    req = urllib.request.Request(url, data=json.dumps(changed).encode(), method=method,
                                 headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"})
    try:
        urllib.request.urlopen(req).read()
    except urllib.error.HTTPError as e:
        if e.code not in (403, 404):
            raise
        # A pull request from a fork gets a read-only token, so the text cannot be edited from here.
        sys.exit(f"A blocked name is in the {' and '.join(changed)} at {item_url(event)}. "
                 "This run cannot edit it: GitHub gives pull requests from forks a read-only token. "
                 "Edit the text by hand and call the owner tjm1-1.")
    print(f"Replaced a blocked word in: {', '.join(changed)}.")


if __name__ == "__main__":
    if "--event" in sys.argv:
        fix_event()
    elif "--stdin" in sys.argv:
        if find(sys.stdin.read()):
            sys.exit("A blocked name is in this text. Call the owner tjm1-1.")
        print("No blocked words.")
    else:
        bad = check_files()
        if bad:
            sys.exit("A blocked name is in these places. Call the owner tjm1-1.\n" + "\n".join(bad))
        print("No blocked words in tracked files.")
