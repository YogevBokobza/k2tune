"""Run: python -m unittest discover tests"""
import unittest

from k2tune import profile
from k2tune.drift import check, report

PROFILE = {"url": "http://printer:7125", "model": "K2 Plus",
           "upgrades": ["dxc2", "flowtech", "r3men_bed", "glacier_plate"], "measured": {"rotation_distance": 7.15}}
EXPECTS = profile.expects(PROFILE)

# Trimmed from a live K2 Plus response.
LIVE = {
    "heater_bed": {"sensor_type": "R3men_bed", "control": "pid", "max_temp": 135.0},
    "gcode_macro quit_material_retrude_material": {"gcode": "\nG91\nG0 E-40 F360\nG90\nM400\n"},
    "box": {"tn_retrude": -20.0},
    "extruder": {"max_temp": 390.0, "rotation_distance": 7.15},
}


def failed(settings, expects=EXPECTS):
    return {(e["section"], e.get("key")) for ok, _, e, _ in check(settings, expects) if not ok}


class DriftTest(unittest.TestCase):
    def test_live_config_passes_with_advice_warning(self):
        text, ok = report({"settings": LIVE}, EXPECTS)
        self.assertTrue(ok)
        self.assertIn("WARN [extruder] max_temp", text)

    def test_firmware_reset_is_caught(self):
        reset = {**LIVE, "box": {"tn_retrude": -10.0}, "gcode_macro quit_material_retrude_material": {"gcode": "G0 E-25 F360"},
                 "extruder": {"max_temp": 300.0, "rotation_distance": 6.9}}
        self.assertEqual(failed(reset), {("box", "tn_retrude"), ("gcode_macro quit_material_retrude_material", "gcode"),
                                         ("extruder", "rotation_distance")})

    def test_unparsable_or_missing_value_fails_without_crash(self):
        self.assertIn(("box", "tn_retrude"), failed({**LIVE, "box": {"tn_retrude": "n/a"}}))
        text, ok = report({"settings": {}, "save_config_pending": True}, EXPECTS)
        self.assertFalse(ok)
        self.assertIn("FAIL [heater_bed] sensor_type = None", text)
        self.assertIn("SAVE_CONFIG is pending", text)

    def test_stock_printer_has_no_upgrade_checks(self):
        self.assertEqual(profile.expects({"url": "x", "upgrades": []}), [])
        text, ok = report({"settings": {}}, [])
        self.assertTrue(ok)

    def test_present_operator(self):
        expects = profile.expects({"upgrades": ["purge_check", "skew_correction"]})
        # Klipper omits option-less sections like [skew_correction] from settings; the raw config has them.
        configfile = {"settings": {"gcode_macro purge_check": {"gcode": "..."}}, "config": {"skew_correction": {}}}
        text, ok = report(configfile, expects)
        self.assertTrue(ok)
        self.assertIn("OK   [skew_correction] present", text)
        text, ok = report({"settings": {"skew_correction": {}}}, expects)
        self.assertFalse(ok)
        self.assertIn("FAIL [gcode_macro purge_check] missing", text)


if __name__ == "__main__":
    unittest.main()
