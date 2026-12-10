---
name: topic
description: Use when the user names a subject and asks for a journey or a blog post on it ("/topic journey Redis", "/topic blog JWT", "journey: Docker", "blog: OAuth"), asks to continue or publish an unfinished one ("/topic continue", "/topic publish"), or asks for a zero-to-master Bangla guide on this site.
argument-hint: journey|blog <topic> | continue | publish
---

# /topic: zero to master, in Bangla

Request: $ARGUMENTS

Write the complete subject, from zero to master, low level to high level, with
real-life examples. **The user gives only a type and a topic. Make every other
choice from this file and keep going to the end without asking.** The one
question allowed is "journey or blog?", when the type is missing.

| Request | Do |
|---|---|
| `journey <topic>` | Read [journey.md](journey.md), then follow the workflow |
| `blog <topic>` | Read [blog.md](blog.md), then follow the workflow |
| `continue` | Find the unfinished draft (below), read its template, resume at step 4 |
| `publish` | See Publishing |

## Settings (the user edits these)

| Setting | Value |
|---|---|
| Language | Bangla prose, English technical terms, "আপনি" |
| Journey size | 6–8 phases, 12–16 modules, 120–160 steps; more if the subject needs it |
| Lesson length | 3,000–5,000 characters (minimum is also `LESSON_MIN` in `journey_tool.py`) |
| Blog size | 10–15 parts, 40,000–75,000 characters |
| Show the outline first | No |
| Bangla audio | Off: write `audio: false` in the file |
| When finished | Leave in the working tree. No commit, no push |

## Workflow

1. **Check for an existing one.** `ls src/content/journey src/content/blog`.
   Unfinished draft: resume it. Finished and published: say so and stop.
   Finished text is never overwritten.
2. **Research coverage.** List every subject in the official documentation and
   the standard books. Each gets a step or part, or goes on a "left out" list
   with its reason. Take versions, defaults, commands and limits from current
   official docs (Context7, or a web search), not memory.
3. **Save the outline as a hidden draft** (`draft: true`), complete, with empty
   text. The empty places are the to-do list.
4. **Write one module or part at a time,** in order, saving after each. A full
   journey outlasts one sitting: keep going until it is done or cut off.
5. **Verify.** Turn `draft` off, then run the template's checks and
   `npm run build`, and open the page in a browser. Fix what fails. If it can't
   be fixed now, turn `draft` back on.
6. **Report:** the local page path, the number of steps or parts, the "left out"
   list, and any lab that was not run.

Finding unfinished work:

```bash
grep -l '"draft": true' src/content/journey/*.json; grep -l 'TODO: write' src/content/blog/*.md
```

## Quality rules

- **Real-life example in every lesson or part.** Draw on the owner's kind of
  work (notifications, payments, Django/FastAPI, PostgreSQL, Redis), on
  Bangladesh (Eid traffic, mobile banking, train tickets), or on a real public
  incident. A real incident carries a link to its source. An invented scenario
  reads as an example ("ধরুন একটা…"), never as news.
- **Beginner first.** Explain each new term before using it, then go down to the
  mechanism: bytes, algorithms, state machines, worked numbers.
- **Public site.** Never name a client, an employer or a private project.
- **Labs run in throwaway Docker containers** named `topic-lab-*` and removed
  afterwards. Install nothing on this computer. Show the real output. A lab
  that can't run here is still written, and goes on the "not run" list.
- **Security subjects are taught defensively,** with labs on one's own systems only.
- **Diagrams are text** in a code block, or images. The site doesn't draw Mermaid.

## Publishing

Only when the user says "publish". Commit only this topic's files (the content
file and any new tag). Pushing to `main` on the `github` remote puts it live. If
the current branch has other commits that `main` lacks, say how many would go
live with it and get a yes before pushing.
