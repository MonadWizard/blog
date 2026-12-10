# Gemini Bangla audio migration tracker

Goal: every narration clip (journeys first, then blogs) moves from the edge-tts
voice to the Gemini Bangla voice (`gemini-3.8-flash-tts`, then `gemini-3.8-flash-lite-tts`; voice `bn-in-podcaster-1`),
free tier only. A clip not yet redone keeps its edge-tts audio.

## Progress

<!-- AUTO:START -->
_Auto-updated by `scripts/generate_audio.py` (TTS_ENGINE=gemini). Last run: 2026-12-10._

**Overall: 91 / 1256 items on Gemini (7%)** · still edge-tts: 1165

~1567 requests left (~79 days at 20/day)

Next up: `jstep:apache-kafka-mastery-journey:91`

| Section | Gemini | Edge | Total | Done |
|---|---|---|---|---|
| Journey: apache-kafka-mastery-journey | 91 | 57 | 148 | 61% |
| Journey: git-mastery-journey | 0 | 369 | 369 | 0% |
| Journey: security-mastery-journey | 0 | 491 | 491 | 0% |
| Journey: system-design-mastery-journey | 0 | 240 | 240 | 0% |
| Blogs | 0 | 8 | 8 | 0% |

### Daily history

| Date | Items moved to Gemini |
|---|---|
| 2026-12-10 | 22 |
| 2026-12-07 | 22 |
| 2026-12-02 | 18 |
| 2026-12-01 | 29 |
<!-- AUTO:END -->

## Next steps

Claude: read this file at the start of every session, continue from the first
unchecked step, and record what you did or improved below.

- [ ] **User:** add repo secret `GEMINI_API_KEY` (GitHub → Settings → Secrets and variables → Actions). Until then the daily workflow fails and only local runs (`npm run audio:gemini`) make progress.
- [ ] Verify the first CI batch: ffmpeg encode works on the runner, a converted journey step plays to the end in the browser, and sentence highlighting stays roughly in sync.
- [ ] Check the latest "Daily Gemini Bangla audio" workflow run on GitHub; fix failures.
- [ ] Keep the free tier: never link billing. One project/key only — rotating keys across projects to beat the per-project limit breaks Google's API terms (declined 2026-12-01).
- [ ] Possible improvement: pack several short journey steps into one request and split the audio (would cut ~129 days a lot), only if it can be split reliably.

## Notes / improvement log

- 2026-12-01 — Migration set up: Gemini engine in `scripts/generate_audio.py` (TTS_ENGINE=gemini), daily workflow `.github/workflows/gemini-audio.yml` (08:30 UTC), this tracker. Free tier confirmed by Google's 429 ("generate_content_free_tier_requests, limit: 10"). Today's quota was used by testing, so the first real batch is the next run.
- 2026-12-01 — Added model fallback: flash-tts → flash-lite-tts (same `bn-in-podcaster-1` voice, separate free daily limit) ≈ 20 requests/day. 3.1/2.5 TTS models don't have this voice, so they're not used.
- 2026-12-01 — 14:03 local batch after quota reset: 20 more Kafka steps (flash then flash-lite). Total 29/1256. Next: `jstep:apache-kafka-mastery-journey:29`. Only one Google project may be used (user offered projects 2/3 to run in addition — declined; switching to a single other project is fine if the user picks one).
- 2026-12-02 — 11:03 UTC local batch: 18 Kafka steps (29–46; flash 9, flash-lite 9), stopped at both free limits. Total 47/1256. Next: `jstep:apache-kafka-mastery-journey:47`. Audio tests pass (8/8). "Requests left" estimate rose 1299 → 1611 because the system-design journey Bangla expansion (e3a1209) made those steps longer. CI run 46821649894 (2026-12-02 06:03 UTC) failed at "Generate today's audio" — logs need GitHub login; most likely the `GEMINI_API_KEY` secret is still missing (script exits when it's unset). Secret step stays open.
- 2026-12-07 — Local batch: 22 Kafka steps (47–68), stopped at both free limits. Total 69/1256. Next: `jstep:apache-kafka-mastery-journey:69`. Audio tests pass (8/8). Daily CI failed again on 12-03, 12-04, 12-05 and 12-06 at "Generate today's audio", the same failure as before, so the `GEMINI_API_KEY` secret is most likely still missing. Note: the CI runs start at ~17:20 UTC, not the scheduled 08:30 (GitHub cron delay).
- 2026-12-10 — Local batch: 22 Kafka steps (69–90), stopped at both free limits. Total 91/1256. Next: `jstep:apache-kafka-mastery-journey:91`. Audio tests pass (8/8). Daily CI failed again every day 12-05 to 12-09 (cause not confirmed: logs need GitHub login; `GEMINI_API_KEY` secret still the likely one).
