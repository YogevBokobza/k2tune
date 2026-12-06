"""Run: python -m unittest discover tests"""
import tempfile
import unittest
from pathlib import Path

from k2tune import experiments


class ExperimentsTest(unittest.TestCase):
    def test_ids_follow_max_and_read_limits(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "experiments" / "log.jsonl"
            self.assertEqual(experiments.read(log=log), [])
            self.assertEqual(experiments.append(log, job="a"), 1)
            log.write_text('{"id": 7, "job": "x"}\n', encoding="utf-8")  # hand-edited log
            self.assertEqual(experiments.append(log, job="b", ref_id=7), 8)
            self.assertEqual([e["id"] for e in experiments.read(1, log)], [8])
            self.assertEqual(experiments.read(0, log), [])


if __name__ == "__main__":
    unittest.main()
