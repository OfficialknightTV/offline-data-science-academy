"""Execute authored SQL answers and probe important teaching counterexamples."""
import json
from pathlib import Path
import unittest

from backend.sql_runner import run

ROOT = Path(__file__).resolve().parents[1]


class IntermediateSqlContentTests(unittest.TestCase):
    def test_all_solutions_match_declared_results(self):
        catalog = json.loads((ROOT / "content/exercises/sql_intermediate_exercises.json").read_text(encoding="utf-8"))
        for exercise in catalog["exercises"]:
            with self.subTest(exercise=exercise["id"]):
                ok, result = run(exercise["solution"])
                self.assertTrue(ok, result)
                self.assertEqual(result["columns"], exercise["metadata"]["expected_columns"])
                self.assertEqual(result["rows"], exercise["metadata"]["expected_rows"])

    def test_null_comparison_and_count_counterexamples(self):
        base = " FROM customers c LEFT JOIN orders o ON c.customer_id=o.customer_id AND o.product_id=1"
        ok, result = run("SELECT c.customer_name" + base + " WHERE o.order_id = NULL")
        self.assertTrue(ok)
        self.assertEqual(result["rows"], [])
        ok, result = run("SELECT c.customer_name, COUNT(*), COUNT(o.order_id)" + base + " GROUP BY c.customer_id ORDER BY c.customer_name")
        self.assertTrue(ok)
        self.assertEqual(result["rows"], [["Amina", 1, 1], ["Bongani", 1, 0], ["Chipo", 1, 0]])

    def test_window_running_total_keeps_detail_and_reconciles(self):
        ok, result = run("SELECT order_id, SUM(units) OVER (ORDER BY order_id ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS n FROM orders ORDER BY order_id")
        self.assertTrue(ok)
        self.assertEqual(len(result["rows"]), 4)
        ok, total = run("SELECT SUM(units) AS n FROM orders")
        self.assertTrue(ok)
        self.assertEqual(result["rows"][-1][1], total["rows"][0][0])


if __name__ == "__main__":
    unittest.main()
