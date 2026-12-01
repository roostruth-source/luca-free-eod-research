import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

from scheduled_observation_guard import (
    EXPECTED_APPROVAL, EXPECTED_BRANCHES, evaluate, recheck,
)

ET = ZoneInfo("America/New_York")


class ScheduledObservationGuardTests(unittest.TestCase):
    def check(self, raw, event="schedule", branch="research/v10-rabbitstock-eval", approval=""):
        return evaluate(datetime.fromisoformat(raw), event, branch, approval)

    def test_regular_session_slot_is_allowed(self):
        result = self.check("2026-12-01T10:15:00-05:00")
        self.assertTrue(result["run_scan"])
        self.assertEqual(result["market_session"], "REGULAR")

    def test_premarket_and_after_hours_are_allowed(self):
        pre = self.check("2026-12-01T04:15:00-05:00")
        post = self.check("2026-12-01T16:15:00-05:00")
        self.assertTrue(pre["run_scan"])
        self.assertEqual(pre["market_session"], "PREMARKET")
        self.assertTrue(post["run_scan"])
        self.assertEqual(post["market_session"], "AFTER_HOURS")

    def test_friday_late_after_hours_is_allowed_but_saturday_et_is_not(self):
        friday_late = self.check("2026-12-04T19:15:00-05:00")
        saturday = self.check("2026-12-05T00:15:00-05:00")
        self.assertTrue(friday_late["run_scan"])
        self.assertEqual(friday_late["market_session"], "AFTER_HOURS")
        self.assertFalse(saturday["run_scan"])

    def test_daylight_saving_and_standard_time_sessions(self):
        summer = self.check("2026-07-06T16:15:00-04:00")
        winter = self.check("2026-12-01T16:15:00-05:00")
        self.assertTrue(summer["run_scan"])
        self.assertTrue(winter["run_scan"])
        self.assertEqual(summer["market_session"], "AFTER_HOURS")
        self.assertEqual(winter["market_session"], "AFTER_HOURS")

    def test_closed_minutes_and_overnight_are_skipped(self):
        for stamp in (
            "2026-12-01T04:00:00-05:00",
            "2026-12-01T09:30:00-05:00",
            "2026-12-01T16:00:00-05:00",
            "2026-12-01T20:00:00-05:00",
        ):
            self.assertFalse(self.check(stamp)["run_scan"], stamp)

    def test_weekend_and_known_holiday_are_skipped(self):
        self.assertFalse(self.check("2026-12-05T10:15:00-05:00")["run_scan"])
        self.assertFalse(self.check("2026-12-25T10:15:00-05:00")["run_scan"])

    def test_early_close_uses_1300_regular_close(self):
        regular = self.check("2026-11-27T12:45:00-05:00")
        gap = self.check("2026-11-27T13:15:00-05:00")
        self.assertTrue(regular["run_scan"])
        self.assertFalse(gap["run_scan"])

    def test_early_close_unverified_after_hours_is_blocked(self):
        result = self.check("2026-11-27T16:15:00-05:00")
        self.assertFalse(result["run_scan"])
        self.assertIn("EARLY_CLOSE_EXTENDED_FEED_UNVERIFIED", result["reasons"])
        self.assertIn("건너뜀", result["decision_ko"])

    def test_korean_decision_matches_recheck(self):
        initial = self.check("2026-12-01T10:15:00-05:00")
        later = self.check("2026-12-01T10:30:00-05:00")
        self.assertIn("허용", initial["decision_ko"])
        self.assertIn("건너뜀", recheck(initial, later)["decision_ko"])

    def test_wrong_branch_event_or_manual_approval_is_blocked(self):
        self.assertTrue(self.check(
            "2026-12-01T10:15:00-05:00", branch="main")["run_scan"])
        self.assertFalse(self.check(
            "2026-12-01T10:15:00-05:00", branch="feature/random")["run_scan"])
        self.assertFalse(self.check(
            "2026-12-01T10:15:00-05:00", event="push")["run_scan"])
        self.assertFalse(self.check(
            "2026-12-01T10:15:00-05:00",
            event="workflow_dispatch")["run_scan"])
        self.assertTrue(self.check(
            "2026-12-01T10:15:00-05:00",
            event="workflow_dispatch",
            approval=EXPECTED_APPROVAL)["run_scan"])

    def test_schedule_accepts_bounded_startup_delay(self):
        for minute in (15, 17, 20):
            self.assertTrue(self.check(f"2026-12-01T10:{minute}:00-05:00")["run_scan"])
        self.assertFalse(self.check("2026-12-01T20:02:00-05:00")["run_scan"])

    def test_schedule_must_align_to_15_minute_slot(self):
        result = self.check("2026-12-01T10:21:00-05:00")
        self.assertFalse(result["run_scan"])
        self.assertIn("NOT_A_SCHEDULED_15_MINUTE_SLOT", result["reasons"])

    def test_observation_slot_is_stable_across_delay_and_timezone(self):
        first = self.check("2026-12-01T10:15:00-05:00")
        delayed = self.check("2026-12-01T15:20:00+00:00")
        next_slot = self.check("2026-12-01T10:30:00-05:00")
        self.assertEqual(first["observation_slot_utc"], delayed["observation_slot_utc"])
        self.assertNotEqual(first["observation_slot_utc"], next_slot["observation_slot_utc"])

    def test_recheck_preserves_slot_and_rejects_migration(self):
        initial = self.check("2026-12-01T10:15:00-05:00")
        same = self.check("2026-12-01T10:19:00-05:00")
        later = self.check("2026-12-01T10:30:00-05:00")
        self.assertTrue(recheck(initial, same)["run_scan"])
        self.assertFalse(recheck(initial, later)["run_scan"])
        self.assertIn("RECHECK_CHANGED_OBSERVATION_SLOT_UTC", recheck(initial, later)["reasons"])
        blocked = self.check("2026-12-01T10:14:00-05:00")
        self.assertFalse(recheck(blocked, initial)["run_scan"])

    def test_unknown_calendar_year_fails_closed(self):
        result = self.check("2029-12-03T10:15:00-05:00")
        self.assertFalse(result["run_scan"])
        self.assertIn("NYSE_CALENDAR_YEAR_NOT_SUPPORTED", result["reasons"])

    def test_all_outputs_keep_watch_only_safety_flags(self):
        result = self.check("2026-12-01T10:15:00-05:00")
        self.assertTrue(result["WATCH_ONLY"])
        self.assertTrue(result["NO_ORDERS"])
        self.assertEqual(result["validation_status"], "NOT_VALIDATED")


if __name__ == "__main__":
    unittest.main()
