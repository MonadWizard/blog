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


if __name__ == "__main__":
    unittest.main()
