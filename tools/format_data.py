"""Write data.json in its standard layout: indented, with each row of plain
values (a lesson line's Greek and transliteration, a table row) on one
line, and other lists of plain values on one line when short, so a change
shows up as a small, readable diff.

    python3 tools/format_data.py          rewrite data.json in place
    python3 tools/format_data.py --check  exit 1 if data.json is not in that layout
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "data.json")


def dump(v, ind=0, in_list=False):
    pad, inner = "  " * ind, "  " * (ind + 1)
    if isinstance(v, dict):
        if not v:
            return "{}"
        items = [f"{inner}{json.dumps(k, ensure_ascii=False)}: {dump(x, ind + 1)}" for k, x in v.items()]
        return "{\n" + ",\n".join(items) + "\n" + pad + "}"
    if isinstance(v, list):
        if not v:
            return "[]"
        if all(not isinstance(x, (dict, list)) for x in v):
            one = json.dumps(v, ensure_ascii=False, separators=(", ", ": "))
            if in_list or len(one) <= 100:
                return one
        return "[\n" + ",\n".join(inner + dump(x, ind + 1, True) for x in v) + "\n" + pad + "]"
    return json.dumps(v, ensure_ascii=False)


def formatted(text):
    return dump(json.loads(text)) + "\n"


if __name__ == "__main__":
    with open(PATH, encoding="utf-8") as f:
        text = f.read()
    out = formatted(text)
    if "--check" in sys.argv:
        if text != out:
            print("data.json is not in the standard layout. Run: python3 tools/format_data.py")
            sys.exit(1)
    elif text != out:
        with open(PATH, "w", encoding="utf-8", newline="\n") as f:
            f.write(out)
        print("data.json reformatted")
