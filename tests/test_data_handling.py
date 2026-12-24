import unittest
import tempfile
from pathlib import Path

from backend.data import UsageRepository, iter_json_array, normalize_records
from backend.metrics import build_dashboard


class DataHandlingTests(unittest.TestCase):
    def test_normalizes_service_and_drops_exact_duplicate(self):
        row = {"date": "2026-10-01", "service": "Payments-API", "region": "ap-south-1",
               "requests": 100, "errors": 2, "p95_ms": 90, "cost_usd": 10.0}
        normalized = normalize_records([row, dict(row)])
        self.assertEqual(len(normalized), 1)
        self.assertEqual(normalized[0]["service"], "payments-api")

    def test_missing_latency_and_negative_cost_are_safe(self):
        rows = normalize_records([
            {"date": "2026-10-01", "service": "search", "region": "x", "requests": 10,
             "errors": 1, "p95_ms": None, "cost_usd": -4},
        ])
        result = build_dashboard(rows)
        self.assertIsNone(result["rows"][0]["p95_ms"])
        self.assertEqual(result["summary"]["spend"], 0)
        self.assertEqual(result["summary"]["error_rate"], 0.1)

    def test_filtering_limits_summary_and_rows(self):
        rows = normalize_records([
            {"date": "2026-10-01", "service": "search", "region": "eu-west-1", "requests": 10,
             "errors": 1, "p95_ms": 90, "cost_usd": 2},
            {"date": "2026-10-02", "service": "auth-api", "region": "us-east-1", "requests": 20,
             "errors": 0, "p95_ms": 60, "cost_usd": 3},
        ])
        result = build_dashboard(rows, service="search", start="2026-10-01", end="2026-10-01")
        self.assertEqual(result["summary"]["requests"], 10)
        self.assertEqual(len(result["rows"]), 1)

    def test_json_array_is_decoded_across_small_chunks(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "usage.json"
            path.write_text('[{"service":"search","date":"2026-10-01","note":"long value"},{}]', encoding="utf-8")
            self.assertEqual(len(list(iter_json_array(path, chunk_size=7))), 2)

    def test_repository_streams_and_deduplicates_records(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "usage.json"
            row = '{"date":"2026-10-01","service":"Payments-API","region":"x","requests":10,"errors":1,"p95_ms":10,"cost_usd":2}'
            path.write_text(f"[{row},{row}]", encoding="utf-8")
            records = list(UsageRepository(path).iter_records(chunk_size=11))
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0]["service"], "payments-api")


if __name__ == "__main__":
    unittest.main()
