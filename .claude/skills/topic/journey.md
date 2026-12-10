# Journey template

File: `src/content/journey/<topic>-mastery-journey.json`

Hear the house voice once before writing (one Kafka lesson):

```bash
python3 -c "import json;print(next(s['description'] for s in json.load(open('src/content/journey/apache-kafka-mastery-journey.json'))['steps'] if s['levelPath']=='3.1.2.2'))"
```

That lesson is 2,400 characters. New lessons are longer and deeper.

## File shape

```json
{
  "title": "Redis — শূন্য থেকে এক্সপার্ট",
  "description": "৭টা ফেজ আর ১৪টা মডিউলের একটা সম্পূর্ণ বাংলা রোডম্যাপ — …",
  "pubDate": "<today, YYYY-MM-DD>",
  "tags": ["Redis"],
  "draft": true,
  "audio": false,
  "steps": [
    { "levelPath": "0",       "levelTitle": "Redis Journey",        "title": "REDIS — শূন্য থেকে এক্সপার্ট", "description": "", "markers": [] },
    { "levelPath": "1.0",     "levelTitle": "Phase 0 — ভিত্তি",       "title": "PHASE 0: ভিত্তি",              "description": "", "markers": [] },
    { "levelPath": "2.0.0",   "levelTitle": "Phase 0 · Module 1",   "title": "MODULE 1: Redis আসলে কী",     "description": "", "markers": [] },
    { "levelPath": "3.0.0.0", "levelTitle": "Module 1 · What",      "title": "…",                            "description": "", "markers": [] },
    { "levelPath": "3.0.0.5", "levelTitle": "Module 1 · Do (ল্যাব)", "title": "ল্যাব: …",                      "description": "", "markers": ["strength"] }
  ]
}
```

- `levelPath` is `depth.phase.module.lesson`, counted from 0. The first number
  is the depth: `0` root, `1` phase, `2` module, `3` lesson. Module numbers
  restart in each phase; "Module N" in the labels runs on across the journey.
- Steps are in reading order: a phase, its modules, each with its lessons.
- A tag is the `name` of a file in `src/content/tags/`. If it doesn't exist,
  create `src/content/tags/<slug>.json`: `{"name":"Redis"}`.

## Phases

| Phase | Level | Covers |
|---|---|---|
| 0. ভিত্তি | Zero | The problem it solves, history, vocabulary, install, first run, when *not* to use it |
| 1. কোর | Beginner | Everything needed for daily use |
| 2. ইন্টার্নালস | Low level | What happens inside: storage, memory, protocols, algorithms |
| 3. আর্কিটেকচার | High level | Scaling, replication, consistency, failure, trade-offs |
| 4. ইকোসিস্টেম | Advanced | Design patterns, Python/Django/FastAPI use, related tools, alternatives compared |
| 5. প্রোডাকশন | Advanced | Performance, security, monitoring, cost, backup, upgrades |
| 6. মাস্টার | Master | Debugging real failures, system design, capstone, mock interview |

Rename, split or add phases to suit the subject. OAuth has no storage layer, so
its Phase 2 is tokens and signatures.

## Steps

The last part of `levelTitle` says what a step is. The checker reads it.

| Step | `levelTitle` ends in | Marker | Content |
|---|---|---|---|
| Root | `Journey` | | What the journey is, the What/How/Why/Do table, prerequisites, references with links |
| Phase, module | | | One paragraph: what it covers and why now |
| Lesson, 4–7 per module | `· What`, `· How`, `· Why`, `· ডিবাগিং` | | The lesson parts below |
| Lab, 1 per module | `· Do (ল্যাব)` | `strength` | লক্ষ্য, সেটআপ, ধাপ with commands, যা লক্ষ্য করবেন (real output), break it and fix it, চ্যালেঞ্জ |
| Interview, 1 per module | `· পরীক্ষা` | | 5–8 questions, each with a full answer |
| Corner cases, 1 per module | `· কর্নার কেস` | | 5 or more mistakes that hurt in production: symptom, cause, prevention |
| Checkpoint, last step of each phase | `· চেকপয়েন্ট` | `gate` | "আপনি কি পারবেন?" questions |
| Capstone, last phase | `· ক্যাপস্টোন` | `mock`, `gate` | A full design: requirements, numbers, diagram, trade-offs, failures |
| Mock interview, last phase | `· মক ইন্টারভিউ` | `mock`, `gate` | Question, timebox, model answer, scoring, follow-ups |

## Lesson parts

Use these as `##` headings, in this order:

1. `## সমস্যা` — the problem, with an everyday analogy
2. `## কী` — a plain definition a beginner can follow
3. `## ভেতরে কীভাবে কাজ করে` — the low-level mechanism, step by step, with a
   text diagram or worked numbers
4. `## কেন এই ডিজাইন` — what else was possible, and why this way won
5. `## কোড / কমান্ড` — something to run, and the output to expect
6. `## রিয়েল-লাইফ উদাহরণ` — **REQUIRED.** A named situation, real numbers, what
   went wrong or right, and how this lesson explains it
7. `## ড্রব্যাক` — limits, trade-offs, when it fails
8. `## এক লাইনে` — the one sentence to remember

`## কোড / কমান্ড` is the only optional part, for a lesson with nothing to run.

## Writing and saving

Never hand-edit the JSON text. Write each module to a Markdown file in the
scratchpad, one `@@ <levelPath>` line before each step:

````markdown
@@ 2.0.0
এই মডিউলে …

@@ 3.0.0.0
## সমস্যা
…
````

```bash
T=.claude/skills/topic/journey_tool.py; J=src/content/journey/<topic>-mastery-journey.json
python3 $T todo  $J                      # empty steps, in order
python3 $T fill  $J <module.md>          # saves the module; refuses to overwrite written steps
python3 $T fill  $J <fix.md> --replace   # only to correct a step of this draft
python3 $T check $J                      # must print OK before the journey is finished
```

In prose, put anything like `<name>` or `List<String>` in backticks. Outside
code the browser treats it as HTML and the reader sees nothing.

## Adding to a published journey

Put new material in a new phase at the end. Audio clips are matched by step
position, so a step inserted earlier shifts every clip after it.
