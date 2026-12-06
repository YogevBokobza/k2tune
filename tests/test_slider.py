"""Run: python -m unittest discover tests"""
import json
import tempfile
import unittest
from pathlib import Path

from k2tune import slider
from k2tune.presets import Slicer


class SliderTest(unittest.TestCase):
    def test_writes_tagged_stop_skips_unknown_keys_and_keeps_walls(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            base = {"name": "Base", "layer_height": "0.2", "outer_wall_speed": "200", "wall_loops": "4",
                    "wall_sequence": "inner wall/outer wall"}
            path = root / "system/Creality/process/Base.json"
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps(base), encoding="utf-8")
            (path.parent / "Other.json").write_text(json.dumps({"name": "Other", "seam_slope_type": "all"}), encoding="utf-8")
            (root / "user/default").mkdir(parents=True)
            s = Slicer(root)

            made = slider.make(s, "Base", [2, 2])
            self.assertEqual([made[2][0]], ["Base [Q2 Quality 0.16mm 2]"])  # second write numbers up
            self.assertIn("ironing_type", made[2][1])  # no preset of this slicer sets it -> skipped
            self.assertNotIn("seam_slope_type", made[2][1])  # another preset sets it -> slicer knows it
            with self.assertRaises(ValueError):
                slider.make(s, "Base", [2, 9])
            eff = s.resolve("process", "Base [Q2 Quality 0.16mm 1]")
            self.assertEqual((eff["layer_height"], eff["outer_wall_speed"], eff["wall_loops"], eff["wall_sequence"]),
                             ("0.16", "120", "4", "inner-outer-inner wall"))

    def test_stops_are_monotonic(self):
        for key in ("layer_height", "outer_wall_speed", "outer_wall_acceleration", "default_acceleration"):
            values = [float(slider.STOPS[i][1][key]) for i in sorted(slider.STOPS)]
            self.assertEqual(values, sorted(values), key)


if __name__ == "__main__":
    unittest.main()
