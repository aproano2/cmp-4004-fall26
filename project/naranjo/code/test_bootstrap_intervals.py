import unittest
from unittest.mock import patch

import bootstrap_intervals as intervals


class BootstrapTests(unittest.TestCase):
    def test_resampling_keeps_all_rows_for_each_instance(self):
        rows = [
            {"instance_id": instance, "level": 7, "seed": seed}
            for instance in ("a", "b")
            for seed in (1, 2, 3)
        ]

        def check_clusters(sample):
            for instance in ("a", "b"):
                counts = [sum(row["instance_id"] == instance and row["seed"] == seed
                              for row in sample) for seed in (1, 2, 3)]
                self.assertEqual(counts[0], counts[1])
                self.assertEqual(counts[1], counts[2])
            return len(sample)

        with patch.object(intervals, "REPLICATES", 5000):
            self.assertEqual(intervals.bootstrap(rows, check_clusters, 7), (2, 6, 6, 6))

    def test_quality_uses_accepted_plans_only(self):
        rows = [
            {"instance_id": "a", "status": "ok", "plan": {"actions": [1, 2]}},
            {"instance_id": "b", "status": "ok", "plan": {"actions": [1, 2, 3]}},
            {"instance_id": "a", "status": "error", "plan": None},
        ]
        reference = {"a": {"optimal_length": 2}, "b": {"optimal_length": 2}}
        self.assertEqual(intervals.quality(rows, reference), 0.5)
        self.assertEqual(intervals.quality(rows, reference, ratio=True), 1.25)


if __name__ == "__main__":
    unittest.main()
