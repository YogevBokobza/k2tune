"""Run: python -m unittest discover tests"""
import unittest

from k2tune.moonraker import parse_config_block

TAIL = """G1 X1
; CONFIG_BLOCK_START
; layer_height = 0.2
; filament_settings_id = "eSUN PLA+ Yellow";"eSUN PLA+ Black"
; machine_start_gcode = START_PRINT EXTRUDER_TEMP=220\\nM83
; CONFIG_BLOCK_END
"""


class ConfigBlockTest(unittest.TestCase):
    def test_parses_footer(self):
        s = parse_config_block(TAIL)
        self.assertEqual(s["layer_height"], "0.2")
        self.assertEqual(s["filament_settings_id"], '"eSUN PLA+ Yellow";"eSUN PLA+ Black"')
        self.assertEqual(s["machine_start_gcode"], "START_PRINT EXTRUDER_TEMP=220\\nM83")

    def test_missing_or_cut_block(self):
        self.assertEqual(parse_config_block("G1 X1\n"), {})
        self.assertEqual(parse_config_block("; layer_height = 0.2\n; CONFIG_BLOCK_END\n"), {})


if __name__ == "__main__":
    unittest.main()
