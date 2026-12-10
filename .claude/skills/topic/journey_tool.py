"""Helper for /topic journeys.

  python3 .claude/skills/topic/journey_tool.py todo  <journey.json>
  python3 .claude/skills/topic/journey_tool.py fill  <journey.json> <module.md> [--replace]
  python3 .claude/skills/topic/journey_tool.py check <journey.json>
"""
import argparse
import json
import os
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

LESSON_MIN = 3000  # characters; the "Length of one lesson" setting in SKILL.md
NOT_LESSONS = ("Do", "পরীক্ষা", "কর্নার কেস", "চেকপয়েন্ট", "ক্যাপস্টোন", "মক")


def nfc(text):
    return unicodedata.normalize("NFC", text)


RULES = []


def rule(fn):
    """Register fn(steps) -> list of error strings."""
    RULES.append(fn)
    return fn


def parent(path):
    depth, *rest = path.split(".")
    up = int(depth) - 1
    return "0" if up == 0 else ".".join([str(up), *rest[:-1]])


@rule
def parents_exist(steps):
    paths = {s["levelPath"] for s in steps}
    return [f"{p}: parent {parent(p)} is missing"
            for p in (s["levelPath"] for s in steps) if p != "0" and parent(p) not in paths]


def malformed_paths(steps):
    # "depth.phase.module.lesson": the first number says how many follow it.
    return [f"{p}: malformed levelPath" for p in (s["levelPath"] for s in steps)
            if not re.fullmatch(r"\d+(\.\d+)*", p) or p.count(".") != int(p.split(".")[0])]


@rule
def paths_unique(steps):
    counts = Counter(s["levelPath"] for s in steps)
    return [f"{p}: used {n} times" for p, n in counts.items() if n > 1]


@rule
def in_reading_order(steps):
    # The page shows array order, the menu shows tree order; they must match.
    paths = [s["levelPath"] for s in steps]
    key = lambda p: [int(n) for n in p.split(".")[1:]]
    return [f"{b}: out of order, must come before {a}"
            for a, b in zip(paths, paths[1:]) if key(b) < key(a)]


def empty_paths(steps):
    return [s["levelPath"] for s in steps if not s["description"].strip()]


@rule
def not_empty(steps):
    return [f"{p}: empty" for p in empty_paths(steps)]


def is_lesson(step):
    label = nfc(step["levelTitle"].split("·")[-1].strip())
    return int(step["levelPath"].split(".")[0]) >= 3 and not label.startswith(tuple(map(nfc, NOT_LESSONS)))


@rule
def lessons_long_enough(steps):
    return [f'{s["levelPath"]}: lesson has {len(s["description"])} characters, needs {LESSON_MIN}'
            for s in steps if is_lesson(s) and s["description"].strip() and len(s["description"]) < LESSON_MIN]


@rule
def lessons_have_real_life(steps):
    return [f'{s["levelPath"]}: lesson has no রিয়েল-লাইফ heading' for s in steps
            if is_lesson(s) and s["description"].strip()
            and not re.search(nfc(r"^#{2,4} .*রিয়েল-লাইফ"), nfc(s["description"]), re.M)]


@rule
def labs_have_code(steps):
    return [f'{s["levelPath"]}: lab has no code block' for s in steps
            if s["levelTitle"].split("·")[-1].strip().startswith("Do")
            and s["description"].strip() and "```" not in s["description"]]


def split_fences(text):
    """(text outside code blocks, opening line of a block left unclosed or None)"""
    outside, fence = [], None
    for line in text.splitlines():
        m = re.match(r"\s*(`{3,}|~{3,})(.*)", line)
        if fence is None and m:
            fence = line.strip()
        elif fence is None:
            outside.append(line)
        elif m and not m[2].strip() and re.match(r"`+|~+", fence)[0] in m[1]:
            fence = None
    return "\n".join(outside), fence


@rule
def code_blocks_closed(steps):
    return [f'{s["levelPath"]}: unclosed code block' for s in steps if split_fences(s["description"])[1]]


@rule
def no_raw_html(steps):
    found = []
    for s in steps:
        prose = re.sub(r"(?<!`)(`+)(?!`).+?(?<!`)\1(?!`)", "", split_fences(s["description"])[0])
        found += [f'{s["levelPath"]}: raw HTML outside code: {tag}'
                  for tag in re.findall(r"<(?!https?:|mailto:)/?[A-Za-z!][^<>\n]*>", prose)]
    return found


@rule
def no_mermaid(steps):
    return [f'{s["levelPath"]}: Mermaid is not drawn on this site, use a text diagram'
            for s in steps if "```mermaid" in s["description"]]


def fill(journey, markdown, replace=False):
    """Put each '@@ <levelPath>' section of markdown into that step's description."""
    _, *parts = re.split(r"^@@ (\d+(?:\.\d+)*)[ \t]*$", markdown, flags=re.M)
    texts = {path: text.strip() for path, text in zip(parts[::2], parts[1::2])}
    old = {s["levelPath"]: s["description"].strip() for s in journey["steps"]}
    for problem, paths in (
        ("given twice", [p for p, n in Counter(parts[::2]).items() if n > 1]),
        ("not in the outline", [p for p in texts if p not in old]),
        ("already written", [] if replace else [p for p in texts if old.get(p)]),
    ):
        if paths:
            raise ValueError(f"{problem}: {', '.join(paths)}")
    if not texts:
        raise ValueError("no '@@ <levelPath>' sections found")
    for s in journey["steps"]:
        if s["levelPath"] in texts:
            s["description"] = texts[s["levelPath"]]
    return list(texts)


def check(journey, known_tags):
    steps = journey["steps"]
    if bad := malformed_paths(steps):
        return bad  # the other rules need readable paths
    bad_tags = [f"tag {t!r} is not in src/content/tags"
                for t in journey.get("tags", []) if t not in known_tags]
    return bad_tags + [e for fn in RULES for e in fn(steps)]


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["todo", "fill", "check"])
    ap.add_argument("journey", type=Path)
    ap.add_argument("module", type=Path, nargs="?")
    ap.add_argument("--replace", action="store_true", help="fill: overwrite steps that already have text")
    args = ap.parse_args(argv)
    if args.command == "fill" and not args.module:
        ap.error("fill needs a module.md file")

    journey = json.loads(args.journey.read_text(encoding="utf-8"))
    steps = journey["steps"]

    if args.command == "check":
        tags = {json.loads(f.read_text(encoding="utf-8"))["name"]
                for f in (ROOT / "src/content/tags").glob("*.json")}
        problems = check(journey, tags)
        print("\n".join(problems) or f"OK: {len(steps)} steps")
        return 1 if problems else 0

    if args.command == "fill":
        try:
            filled = fill(journey, args.module.read_text(encoding="utf-8"), args.replace)
        except ValueError as e:
            print(f"refused, nothing saved: {e}")
            return 1
        tmp = args.journey.with_suffix(".tmp")  # a crash mid-write must not lose the journey
        tmp.write_text(json.dumps(journey, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, args.journey)
        print(f"filled {len(filled)}, still empty {len(empty_paths(steps))} of {len(steps)}")
        return 0

    empty = set(empty_paths(steps))
    print(f"still empty {len(empty)} of {len(steps)}")
    for s in steps:
        if s["levelPath"] in empty:
            print(f'{s["levelPath"]} | {s["levelTitle"]} | {s["title"]}')
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
