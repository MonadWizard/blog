# Blog template

File: `src/content/blog/YYYY-MM-DD-<topic-slug>.md` (today's date, ASCII slug).
The filename is the page address: `/blog/YYYY-MM-DD-<topic-slug>`.

See the house style once before writing: the first 200 lines of the Rate
Limiting post (`ls src/content/blog/*rate-limiting*`).

## Frontmatter

```yaml
---
title: "JWT — ফান্ডামেন্টাল থেকে মাস্টার লেভেল"
description: "One or two sentences in Bangla, 120–160 characters."
pubDate: <today, YYYY-MM-DD>
tags: ["Backend"]
draft: true
audio: false
---
```

A tag is the `name` of a file in `src/content/tags/`. If it doesn't exist,
create `src/content/tags/<slug>.json`: `{"name":"Security"}`.

## Parts

The outline is every `##` heading below, adapted to the subject and split into
10–15 parts, each followed by `TODO: write`. Remove that line as you write the
part. Use `##` for parts and `###` for sections; both feed the table of contents.

| Part | Level | Content |
|---|---|---|
| সূচিপত্র | | Table: part, subject, level (Foundation, Core, Advanced, Master) |
| ফান্ডামেন্টাল | Foundation | The problem, an analogy, definition, vocabulary, look-alike ideas told apart |
| ভেতরে কীভাবে কাজ করে | Core | The low-level mechanism, with a text diagram and worked numbers |
| কোর টেকনিক | Core | Each method in turn, with numbers, then a comparison table |
| আর্কিটেকচার | Core | The high-level view: where it sits, scaling, failure |
| রিয়েল ইমপ্লিমেন্টেশন | Advanced | Complete, working FastAPI/Django code |
| রিয়েল-লাইফ ইউজকেস | Advanced | 5–15 cases: situation, approach, working solution, result |
| সিকিউরিটি ও অ্যান্টি-প্যাটার্ন | Master | How it gets abused, common mistakes |
| টেস্টিং ও মনিটরিং | Master | What to test, what to measure, when to alert |
| চিটশিট, ইন্টারভিউ, অনুশীলন | Master | Decision table, questions with answers, exercises |
| রেফারেন্স | | Links to the docs and sources used |

Every part except the table of contents and the references has a real-life
example and ends with `### Active Recall`: 3–5 self-test questions.

## Checks before finishing

```bash
F=src/content/blog/<file>.md
grep -n 'TODO: write' $F                  # must print nothing
grep -c '^```' $F                         # must be even
wc -m < $F                                # compare with the size setting
```

In prose, put anything like `<name>` or `List<String>` in backticks. Outside
code the browser treats it as HTML and the reader sees nothing.
