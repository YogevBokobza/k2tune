"""Run: python -m unittest discover tests"""
import unittest

from k2tune.belt import MAX_STEP, parse_info, target, zero_script


def entry(kind, message):
    return {"type": kind, "message": message, "time": 0}


# Captured from the printer on 2026-10-04 (gcode_store after BELT_MDL_INFO for both modules).
STORE = [
    entry("command", "BELT_MDL_INFO MDL_NAME=mdlx"),
    entry("response", "// ACK_mdl_info"),
    entry("response", "// halversion:b'\\x01\\x02'"),
    entry("response", "// current_place:41"),
    entry("response", "// idl_adc:4293701060"),
    entry("response", "// slope:-0.00016297793278862165"),
    entry("response", "// adc_buf:b'\\xff\\xedvB'"),
    entry("response", "// adc_num:4293752386"),
    entry("response", "// pull_num:131.63499462162144"),
    entry("response", "// MDL_NAME: mdlx"),
    entry("command", "BELT_MDL_INFO MDL_NAME=mdly"),
    entry("response", "// current_place:158"),
    entry("response", "// adc_num:4293580410"),
    entry("response", "// pull_num:133.12176514347084"),
]


class BeltTest(unittest.TestCase):
    def test_parses_each_module(self):
        self.assertEqual(parse_info(STORE, "mdlx"), {"place": 41, "adc": 4293752386.0, "tension": 131.63499462162144})
        self.assertEqual(parse_info(STORE, "mdly")["place"], 158)

    def test_missing_or_incomplete_response(self):
        with self.assertRaises(ValueError):
            parse_info([], "mdlx")
        with self.assertRaises(ValueError):
            parse_info(STORE[:4], "mdlx")

    def test_target_stays_in_range(self):
        self.assertEqual(target(41, -5, 500), 36)
        self.assertEqual(target(3, -20, 500), 0)
        self.assertEqual(target(495, 20, 500), 500)
        self.assertEqual(target(883, 20, 500), 883)  # the firmware went past the limit: no tighten, no jump down
        self.assertEqual(target(883, -20, 500), 863)
        for bad in (0, MAX_STEP + 1, -MAX_STEP - 1, 1.5, "5"):
            with self.assertRaises(ValueError):
                target(41, bad, 500)

    def test_zero_script_loads_calibration_before_writing_it(self):
        self.assertEqual(zero_script("mdlx", 5).splitlines(), [
            "BELT_MDL_INFO MDL_NAME=mdlx", "BELT_MDL_MOVE MDL_NAME=mdlx POS=-5", "BELT_MDL_CALI MDL_NAME=mdlx DIR=0"])
        self.assertEqual(zero_script("mdly", 0).splitlines(), [
            "BELT_MDL_INFO MDL_NAME=mdly", "BELT_MDL_CALI MDL_NAME=mdly DIR=0"])
        for bad in (-5, MAX_STEP + 1, 2.5):
            with self.assertRaises(ValueError):
                zero_script("mdlx", bad)


if __name__ == "__main__":
    unittest.main()
