# Gemini Bangla audio migration tracker

Goal: every narration clip (journeys first, then blogs) moves from the edge-tts
voice to the Gemini Bangla voice (`gemini-3.8-flash-tts`, `bn-in-podcaster-1`),
free tier only. A clip not yet redone keeps its edge-tts audio.

## Progress

<!-- AUTO:START -->
_Auto-updated by `scripts/generate_audio.py` (TTS_ENGINE=gemini). Last run: 2026-12-01._

**Overall: 0 / 1256 items on Gemini (0%)** · still edge-tts: 1256

~1328 requests left (~133 days at 10/day)

Next up: `jstep:apache-kafka-mastery-journey:0`

| Section | Gemini | Edge | Total | Done |
|---|---|---|---|---|
| Journey: apache-kafka-mastery-journey | 0 | 148 | 148 | 0% |
| Journey: git-mastery-journey | 0 | 369 | 369 | 0% |
| Journey: security-mastery-journey | 0 | 491 | 491 | 0% |
| Journey: system-design-mastery-journey | 0 | 240 | 240 | 0% |
| Blogs | 0 | 8 | 8 | 0% |

### Daily history

| Date | Items moved to Gemini |
|---|---|
| — | 0 |
<!-- AUTO:END -->

## Next steps

Claude: read this file at the start of every session, continue from the first
unchecked step, and record what you did or improved below.

- [ ] **User:** add repo secret `GEMINI_API_KEY` (GitHub → Settings → Secrets and variables → Actions). Until then the daily workflow fails and only local runs (`npm run audio:gemini`) make progress.
- [ ] Verify the first CI batch: ffmpeg encode works on the runner, a converted journey step plays to the end in the browser, and sentence highlighting stays roughly in sync.
- [ ] Check the latest "Daily Gemini Bangla audio" workflow run on GitHub; fix failures.
- [ ] Keep the free tier: never link billing, never add API keys/projects to get more quota.
- [ ] Possible improvement: pack several short journey steps into one request and split the audio (would cut ~129 days a lot), only if it can be split reliably.

## Notes / improvement log

- 2026-12-01 — Migration set up: Gemini engine in `scripts/generate_audio.py` (TTS_ENGINE=gemini), daily workflow `.github/workflows/gemini-audio.yml` (08:30 UTC), this tracker. Free tier confirmed by Google's 429 ("generate_content_free_tier_requests, limit: 10"). Today's quota was used by testing, so the first real batch is the next run.
