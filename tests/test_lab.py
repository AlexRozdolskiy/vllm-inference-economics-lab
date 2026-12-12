import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from aggregate import diminishing_return, primary_series  # noqa: E402
from charts import latency_svg, occupancy_svg, throughput_svg  # noqa: E402
from layout import allocate_run_directory  # noqa: E402
from report import mac_seconds_per_million, success_rate  # noqa: E402


class MetricsTest(unittest.TestCase):
    def test_zero_output_tokens_has_no_occupancy(self):
        self.assertIsNone(mac_seconds_per_million(30, 0))

    def test_occupancy_formula(self):
        self.assertEqual(mac_seconds_per_million(30, 1_000_000), 30)

    def test_success_rate(self):
        self.assertAlmostEqual(success_rate(99, 1), 0.99)
        self.assertEqual(success_rate(0, 0), 0.0)


class SeriesTest(unittest.TestCase):
    def test_primary_series_keeps_printout_separate_from_rerun(self):
        points = primary_series(ROOT)
        self.assertEqual([point["concurrency"] for point in points], [1, 2, 4, 8, 16])
        self.assertEqual(points[0]["source"], "benchmark-printout")
        self.assertEqual(points[1]["source"], "json")
        self.assertAlmostEqual(points[0]["ttft_p95_ms"], 798)
        self.assertGreater(points[0]["ttft_p95_ms"], 500)
        self.assertLess(
            points[4]["hardware_seconds_per_million_output_tokens"],
            points[0]["hardware_seconds_per_million_output_tokens"],
        )

    def test_diminishing_throughput_after_concurrency_8(self):
        gain = diminishing_return(primary_series(ROOT))
        self.assertGreater(gain["throughput_gain_1_to_8"], gain["throughput_gain_8_to_16"] * 5)

    def test_charts_use_series_and_slo(self):
        points = primary_series(ROOT)
        latency = latency_svg(points, 500)
        self.assertIn("SLO 500 ms", latency)
        self.assertIn('stroke-dasharray="5 4"', latency)
        throughput = throughput_svg(points)
        self.assertIn("8 to 16:", throughput)
        occupancy = occupancy_svg(points)
        self.assertIn("Not dollars and not watt-hours.", occupancy)


class LayoutTest(unittest.TestCase):
    def test_allocate_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = allocate_run_directory(root, "20261212T000000Z", 2)
            self.assertTrue(first.is_dir())
            with self.assertRaises(FileExistsError):
                allocate_run_directory(root, "20261212T000000Z", 2)

    def test_session_id_cannot_escape_results(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                allocate_run_directory(Path(tmp), "../escape", 1)


if __name__ == "__main__":
    unittest.main()
