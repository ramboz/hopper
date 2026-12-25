"""SessionStart: the working rules, one line per decision in force, and the open slices."""
import json
import re
import sys
from pathlib import Path


def status(text):
    match = re.match(r"---\n.*?^status:\s*(\w+)", text, re.S | re.M)
    return match.group(1).lower() if match else ""


def title(text):
    return next((line[2:] for line in text.splitlines() if line.startswith("# ")), "")


def index(root, pattern, wanted):
    for path in sorted(root.glob(pattern)):
        text = path.read_text(encoding="utf-8")
        if status(text) == wanted:
            yield f"- {title(text)} ({path.relative_to(root)})"


def main():
    root = Path(json.load(sys.stdin).get("cwd") or ".")
    print((Path(__file__).parent / "RULES.md").read_text(encoding="utf-8"))
    print("## Decisions in force\n", *index(root, "docs/decisions/adr-*.md", "accepted"), sep="\n")
    print("\n## Slices ready to build\n", *index(root, "docs/specs/*/slice-*.md", "ready"), sep="\n")


main()
