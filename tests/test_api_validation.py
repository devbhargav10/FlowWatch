import unittest
from unittest.mock import patch

from backend import app as flowwatch_app


class ApiQueryValidationTests(unittest.TestCase):
    def setUp(self):
        flowwatch_app.app.config.update(TESTING=True)
        self.client = flowwatch_app.app.test_client()
        self.start_patcher = patch.object(flowwatch_app, "ensure_started")
        self.ensure_started = self.start_patcher.start()
        self.addCleanup(self.start_patcher.stop)

    def test_flows_rejects_non_integer_limit_without_starting_services(self):
        response = self.client.get("/api/flows?limit=abc")

        self.assertEqual(response.status_code, 400)
        self.assertIn("integer", response.get_json()["error"])
        self.ensure_started.assert_not_called()

    def test_flows_rejects_limits_outside_bounds(self):
        for limit in ("0", "501"):
            with self.subTest(limit=limit):
                response = self.client.get(f"/api/flows?limit={limit}")
                self.assertEqual(response.status_code, 400)

        self.ensure_started.assert_not_called()

    def test_flows_accepts_boundary_limits(self):
        with patch.object(flowwatch_app.store, "recent_flows", return_value=[]) as recent:
            for limit in (1, 500):
                with self.subTest(limit=limit):
                    response = self.client.get(f"/api/flows?limit={limit}")
                    self.assertEqual(response.status_code, 200)
                    recent.assert_called_with(limit=limit, tier=None)

        self.ensure_started.assert_any_call()

    def test_flows_rejects_unknown_tier(self):
        response = self.client.get("/api/flows?tier=urgent")

        self.assertEqual(response.status_code, 400)
        self.assertIn("tier", response.get_json()["error"])
        self.ensure_started.assert_not_called()

    def test_metrics_rejects_non_integer_window_without_starting_services(self):
        response = self.client.get("/api/metrics?since_seconds=1h")

        self.assertEqual(response.status_code, 400)
        self.assertIn("integer", response.get_json()["error"])
        self.ensure_started.assert_not_called()

    def test_metrics_rejects_window_outside_bounds(self):
        for window in ("0", "604801"):
            with self.subTest(window=window):
                response = self.client.get(f"/api/metrics?since_seconds={window}")
                self.assertEqual(response.status_code, 400)

        self.ensure_started.assert_not_called()

    def test_metrics_accepts_boundary_windows(self):
        with patch.object(flowwatch_app.store, "engine_stats", return_value={}), patch.object(
            flowwatch_app.store, "tier_counts", return_value={}
        ) as counts:
            for window in (1, 604800):
                with self.subTest(window=window):
                    response = self.client.get(f"/api/metrics?since_seconds={window}")
                    self.assertEqual(response.status_code, 200)
                    counts.assert_called_with(since_seconds=window)

        self.ensure_started.assert_any_call()


if __name__ == "__main__":
    unittest.main()
