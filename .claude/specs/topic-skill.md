# Spec: the `/topic` skill

**Status:** approved and built 2026-12-10, in `.claude/skills/topic/`.

You give a topic and a type. Claude writes the whole thing in Bangla, from zero to master level, with real-life examples, and asks you nothing on the way.

## 1. What you type

| You type | You get |
|---|---|
| `/topic journey Redis` | A full step-by-step journey, like Kafka and Git |
| `/topic blog JWT` | One long, complete post, like the Rate Limiting post |
| `/topic continue` | Picks up an unfinished journey or post where it stopped |

Typing it plainly, such as "journey: Redis", works too.

## 2. Settings

**Edit the middle column.** Everything else in this spec follows these values.

| Setting | Value | Why this value |
|---|---|---|
| Language | Bangla, English technical terms, "আপনি" | Same as Kafka, Git and Security |
| Journey size | 6–8 phases, 12–16 modules, 120–160 steps | Kafka has 7, 14 and 148. A bigger topic may go past this; Git has 369 steps |
| Length of one lesson | 3,000–5,000 characters | Kafka steps average 1,450 and System Design 9,500. This is at least twice Kafka's detail |
| Blog size | 10–15 parts, 40,000–75,000 characters | The Rate Limiting post has 16 parts and 74,000 characters |
| Show you the outline first? | No, go straight to writing | You asked not to be called for details |
| Bangla audio | Off | About 79 days of audio is already queued. A new journey would join that queue and delay the rest |
| When finished | Stays on your computer, not committed or pushed. You say "publish" to put it live | Pushing to `main` changes the public site |

## 3. Journey structure

### Phases: from zero to master

| Phase | Level | Covers |
|---|---|---|
| 0. ভিত্তি | Zero | The problem it solves, history, vocabulary, install, first run, when *not* to use it |
| 1. কোর | Beginner | Everything needed for daily use |
| 2. ইন্টার্নালস | Low level | What happens inside: storage, memory, protocols, algorithms |
| 3. আর্কিটেকচার | High level | Scaling, replication, consistency, failure, trade-offs |
| 4. ইকোসিস্টেম | Advanced | Design patterns, Python/Django/FastAPI use, related tools, comparison with alternatives |
| 5. প্রোডাকশন | Advanced | Performance, security, monitoring, cost, backup, upgrades |
| 6. মাস্টার | Master | Debugging real failures, system design, capstone project, mock interview |

Claude renames, splits or adds phases to suit the topic. "OAuth" has no storage layer, for example, so its Phase 2 is tokens and signatures.

### Every module

1. **Intro:** what this module covers and why it comes now
2. **4–7 lessons**, each labelled What, How or Why
3. **ল্যাব:** run it, break it, fix it (⭐)
4. **পরীক্ষা:** 5–8 interview questions with full answers
5. **কর্নার কেস:** 5 or more mistakes that hurt in production

Each phase ends with a checkpoint (🔑). The last phase ends with a capstone and a mock interview (🎯).

### Every lesson

| Part | Content |
|---|---|
| সমস্যা | The problem, with an everyday analogy |
| কী | A plain definition a beginner can follow |
| ভেতরে কীভাবে | The low-level mechanism, step by step, with a diagram or worked numbers |
| কেন এই ডিজাইন | What else was possible, and why this way won |
| কোড / কমান্ড | Something to run, with the output to expect |
| **রিয়েল-লাইফ উদাহরণ** | **Required in every lesson.** See section 5 |
| ড্রব্যাক | Limits, trade-offs, when it fails |
| এক লাইনে | The one sentence to remember |

## 4. Blog structure

One page, with the same climb from zero to master:

1. সূচিপত্র: a table of parts and their levels
2. ফান্ডামেন্টাল: the problem, analogy, definition, vocabulary
3. ভেতরে কীভাবে কাজ করে: the low-level mechanism
4. কোর টেকনিক: each method with numbers and a comparison table
5. আর্কিটেকচার: the high-level view, scaling, failure
6. রিয়েল ইমপ্লিমেন্টেশন: working FastAPI/Django code
7. রিয়েল-লাইফ ইউজকেস: 5–15 complete cases
8. সিকিউরিটি, অ্যান্টি-প্যাটার্ন, টেস্টিং, মনিটরিং
9. চিটশিট, ইন্টারভিউ প্রশ্ন, অনুশীলন

Each part ends with a few self-test questions.

## 5. Quality rules

- **Nothing important is missed.** Before writing, Claude lists every subject in the official docs and the standard books, then gives each one a step. Anything left out is named in the final message, with the reason.
- **Facts are checked.** Versions, defaults, commands and limits come from current official docs, not memory. Labs that can run on this computer are run first. Any that weren't run are listed in the final message.
- **Real-life examples are specific.** They come from your kind of work (notifications, payments, Django/FastAPI, PostgreSQL, Redis), from Bangladesh (Eid traffic, mobile banking, ticket sales), or from a real public incident with a link. Invented scenarios are written as examples, never as news.
- **Private names stay private.** No client, employer or private project names, because the blog is public.
- **Simple first.** Every new term is explained before it is used.

## 6. How Claude does the work

1. **Check:** if the topic already exists, finish what is missing and never overwrite finished text.
2. **Research:** official docs and books, as in section 5.
3. **Outline:** save all the steps as a hidden draft with empty text. The empty steps are the to-do list, so no separate tracker is needed.
4. **Write:** one module at a time, saving after each. A full journey is too long for one sitting. If it is cut off, `/topic continue` starts from the first empty step.
5. **Check again:** run the checker (section 7), build the site, and look at the page in a browser.
6. **Finish:** turn off draft and report the link, the number of steps, and anything skipped.

## 7. What will be built

| File | Purpose |
|---|---|
| `.claude/skills/topic/SKILL.md` | The command: settings, rules, workflow |
| `.claude/skills/topic/journey.md` | Journey template |
| `.claude/skills/topic/blog.md` | Blog template. Replaces `.claude/skills/blog-post.md` |
| `.claude/skills/topic/journey_tool.py` | The checker, with tests. Also saves each module into the journey and lists unfinished steps |

The checker fails a journey that has:

- an empty step, or a lesson shorter than the setting
- a lesson with no real-life example, or a lab with no code
- a step whose parent is missing (the site silently drops it from the menu)
- an unclosed code block, or raw HTML outside code (both break the page)
- a tag that isn't in `src/content/tags/`

Site limits the templates must respect:

- Diagrams are text or images, because the site doesn't draw Mermaid.
- In a published journey with audio, new steps go at the end. Audio is matched by step number, so inserting one shifts every clip after it.

**Not included:** changes to the site's design, changes to the four existing journeys, audio generation, and automatic publishing.

## 8. Other ways considered

| Option | Verdict |
|---|---|
| **One skill with two templates** | **Chosen.** One command to remember, and the quality rules live in one place |
| Two skills, `/journey` and `/blog` | Slightly shorter to type, but the same rules would be kept twice |
| Instructions in `CLAUDE.md` | Loaded into every session even when unused, and can't be called by name |
