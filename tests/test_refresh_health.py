import unittest
from datetime import datetime, timezone

from scripts.check_refresh_health import check, RefreshAlert


class RefreshHealthTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2027, 1, 2, 10, tzinfo=timezone.utc)
        self.report = {
            "last_run_status": "success", "publication": "published",
            "target_month": "2027-01", "completed_at": "2027-01-02T03:12:00Z",
            "sources": {"ember": "refreshed_with_retention", "jrc_storage": "failed_optional"},
        }
        self.payload = {"status": "ok", "atlas_database": "ok", "monthly_refresh": self.report}

    def test_published_with_warnings_is_success(self):
        self.assertEqual(check(self.payload, self.now), "Published 2027-01")

    def test_healthy_server_does_not_hide_failed_publication(self):
        self.report.update(last_run_status="failed", publication="not_published",
                           sources={"ember": "failed_critical", "private": "failed_critical"})
        with self.assertRaisesRegex(RefreshAlert, "for ember$"):
            check(self.payload, self.now)

    def test_year_boundary_and_deadline(self):
        self.report.update(target_month="2026-12", completed_at="2026-12-02T03:12:00Z")
        self.assertEqual(check(self.payload, self.now.replace(hour=9, minute=59)), "Published 2026-12")
        with self.assertRaisesRegex(RefreshAlert, "No update for 2027-01"):
            check(self.payload, self.now)

    def test_live_and_stalled_workers(self):
        self.report.update(last_run_status="running", publication="not_published",
                           started_at="2027-01-02T09:00:00Z")
        self.assertIn("in progress", check(self.payload, self.now))
        for start in ("2027-01-02T04:00:00Z", "2027-01-02T11:00:00Z", None, "invalid"):
            self.report["started_at"] = start
            with self.subTest(start=start), self.assertRaises(ValueError):
                check(self.payload, self.now)

    def test_missing_invalid_or_inconsistent_report(self):
        for changes in ({"completed_at": "2026-12-21T11:00:00Z"}, {"completed_at": None},
                        {"publication": "not_published"}, {"target_month": []},
                        {"last_run_status": "not_run"}, {"last_run_status": "unreadable_report"}):
            self.payload["monthly_refresh"] = {**self.report, **changes}
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                check(self.payload, self.now)
        del self.payload["monthly_refresh"]
        with self.assertRaises(RefreshAlert):
            check(self.payload, self.now)
