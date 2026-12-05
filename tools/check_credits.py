#!/usr/bin/env python3
"""Fail if any commit in BASE..HEAD carries an AI author, committer or credit line, or a personal email.

GitHub turns each commit author of a pull request into a "Co-authored-by" line when it is
squash-merged, so an AI git identity puts AI credit on main even when no message mentions it.

Usage: python3 tools/check_credits.py BASE HEAD
"""
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_names  # noqa: E402  the same private words and email rule as the files

AI = re.compile(r"\b(claude|anthropic|copilot|codex|openai|chatgpt|fable)\b", re.I)
NOREPLY = re.compile(r"(@users\.noreply\.github\.com|^noreply@github\.com)$", re.I)  # GitHub's private addresses
CREDIT = re.compile(r"^\s*(co-authored-by:|claude-session:|generated (with|by)\b)|claude\.ai/code", re.I)


def main(base, head):
    out = subprocess.run(["git", "log", "--format=%h%x00%an%x00%ae%x00%cn%x00%ce%x00%B%x1e", f"{base}..{head}"],
                         check=True, capture_output=True, text=True).stdout
    bad = []
    for rec in filter(str.strip, out.split("\x1e")):
        h, an, ae, cn, ce, body = rec.strip("\n").split("\x00", 5)
        for who, name, mail in (("author", an, ae), ("committer", cn, ce)):
            if AI.search(name) or AI.search(mail):
                bad.append(f"{h}: {who} is {name} <{mail}>. Commit under your own name or as tjm1-1.")
            elif not NOREPLY.search(mail):
                bad.append(f"{h}: the {who}'s email is not a GitHub noreply address. Turn on \"Keep my email addresses private\" "
                           "in GitHub's email settings and commit with the noreply address it shows.")
        if check_names.find("\n".join((an, ae, cn, ce, body))):
            bad.append(f"{h}: a blocked name, private word or personal email address is in the commit's author, committer or message.")
        for line in body.splitlines():
            if CREDIT.search(line) and AI.search(line):
                bad.append(f"{h}: remove the line \"{line.strip()}\"")
    for b in bad:
        print(b)
    if bad:
        print("No AI authors or credit lines: a squash merge turns every commit author into a Co-authored-by line on main.")
        print("To fix your branch: git rebase BASE --exec 'git commit --amend --no-edit --reset-author' with your own git name and email set.")
        return 1
    print("No AI authors or credit lines.")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
