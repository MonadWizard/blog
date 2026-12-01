"""Run: python3 -m unittest scripts/test_generate_audio.py"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_audio as ga  # noqa: E402


class GroupSegments(unittest.TestCase):
    def test_packs_consecutive_segments_up_to_max_chars(self):
        self.assertEqual(
            ga.group_segments(["aaa", "bbb", "cccc"], 7),
            [["aaa", "bbb"], ["cccc"]],
        )

    def test_oversized_segment_gets_its_own_group(self):
        self.assertEqual(
            ga.group_segments(["a", "bbbbbbbbbb", "c"], 5),
            [["a"], ["bbbbbbbbbb"], ["c"]],
        )


class SpreadTiming(unittest.TestCase):
    def test_splits_clip_duration_by_sentence_length_from_start_offset(self):
        self.assertEqual(
            ga.spread_timing(["ab", "abcd"], 3.0, 10.0),
            [{"text": "ab", "t": 10.0, "d": 1.0}, {"text": "abcd", "t": 11.0, "d": 2.0}],
        )


class DailyQuota(unittest.TestCase):
    def test_detects_free_tier_per_day_limit_but_not_per_minute(self):
        self.assertTrue(ga.is_daily_quota('"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"'))
        self.assertFalse(ga.is_daily_quota('"quotaId": "GenerateRequestsPerMinutePerProjectPerModel-FreeTier"'))


class Tracker(unittest.TestCase):
    def test_render_summarises_progress_per_section_and_next_item(self):
        md = ga.render_tracker(
            rows=[("jstep:kafka:0", True), ("jstep:kafka:1", False), ("blog:a", False)],
            requests_left=2,
            history={"2026-12-01": 1},
            today="2026-12-01",
            daily=10,
        )
        for line in [
            "**Overall: 1 / 3 items on Gemini (33%)**",
            "| Journey: kafka | 1 | 1 | 2 | 50% |",
            "| Blogs | 0 | 1 | 1 | 0% |",
            "Next up: `jstep:kafka:1`",
            "~2 requests left (~1 day at 10/day)",
            "| 2026-12-01 | 1 |",
        ]:
            self.assertIn(line, md)

    def test_splice_replaces_only_the_auto_block(self):
        old = "Intro\n<!-- AUTO:START -->\nold\n<!-- AUTO:END -->\nNotes\n"
        self.assertEqual(
            ga.splice_tracker(old, "new"),
            "Intro\n<!-- AUTO:START -->\nnew\n<!-- AUTO:END -->\nNotes\n",
        )

    def test_splice_creates_file_with_notes_section_when_missing(self):
        md = ga.splice_tracker(None, "new")
        self.assertIn("<!-- AUTO:START -->\nnew\n<!-- AUTO:END -->", md)
        self.assertIn("## Next steps", md)


class PickModel(unittest.TestCase):
    def test_uses_first_model_whose_daily_limit_is_not_used_up(self):
        self.assertEqual(ga.pick_model(["flash", "lite"], set()), "flash")
        self.assertEqual(ga.pick_model(["flash", "lite"], {"flash"}), "lite")
        self.assertIsNone(ga.pick_model(["flash", "lite"], {"flash", "lite"}))


if __name__ == "__main__":
    unittest.main()
