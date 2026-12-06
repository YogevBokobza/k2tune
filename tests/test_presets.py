"""Run: python -m unittest discover tests"""
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from k2tune.presets import Slicer, diff, job_presets, object_overrides, project_settings


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


class PresetsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        write(root / "system/Creality/process/fdm_common.json", {"name": "fdm_common", "layer_height": "0.2", "wall_loops": "2"})
        write(root / "system/Other/process/fdm_common.json", {"name": "fdm_common", "layer_height": "9"})  # same name, other vendor
        write(root / "system/Creality/process/0.20mm HQ @K2.json",
              {"name": "0.20mm HQ @K2", "inherits": "fdm_common", "setting_id": "GP004", "outer_wall_speed": "200"})
        write(root / "system/Creality/filament/PLA.json", {"name": "PLA", "pressure_advance": ["0.04"], "setting_id": "GF1"})
        write(root / "user/default/process/Mine.json",
              {"name": "Mine", "inherits": "0.20mm HQ @K2", "from": "User", "wall_loops": "3", "print_settings_id": "Mine"})
        self.slicer = Slicer(root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_resolve_merges_chain_and_prefers_same_vendor(self):
        eff = self.slicer.resolve("process", "Mine")
        self.assertEqual((eff["layer_height"], eff["wall_loops"], eff["outer_wall_speed"]), ("0.2", "3", "200"))

    def test_write_version_keeps_source_and_numbers_versions(self):
        src = self.slicer.user / "process/Mine.json"
        before = src.read_text(encoding="utf-8")
        first = self.slicer.write_version("process", "Mine", {"outer_wall_speed": 120})
        second = self.slicer.write_version("process", first, {"outer_wall_speed": 100})
        self.assertEqual((first, second), ("Mine [k2tune 1]", "Mine [k2tune 2]"))
        self.assertEqual(src.read_text(encoding="utf-8"), before)
        data = json.loads((self.slicer.user / "process/Mine [k2tune 2].json").read_text(encoding="utf-8"))
        self.assertEqual((data["inherits"], data["wall_loops"], data["outer_wall_speed"], data["print_settings_id"]),
                         ("0.20mm HQ @K2", "3", "100", "Mine [k2tune 2]"))
        self.assertEqual(self.slicer.resolve("process", second)["layer_height"], "0.2")

    def test_write_version_from_system_preset_keeps_list_type(self):
        new = self.slicer.write_version("filament", "PLA", {"pressure_advance": 0.035})
        data = json.loads((self.slicer.user / f"filament/{new}.json").read_text(encoding="utf-8"))
        self.assertEqual((data["inherits"], data["pressure_advance"], data["filament_settings_id"]), ("PLA", ["0.035"], [new]))
        self.assertIn("base_id = GF1", (self.slicer.user / f"filament/{new}.info").read_text(encoding="utf-8"))

    def test_missing_preset_raises(self):
        with self.assertRaises(KeyError):
            self.slicer.resolve("process", "nope")

    def test_3mf_diff_and_object_overrides(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("Metadata/project_settings.config", json.dumps(
                {"name": "x", "wall_loops": "4", "sparse_infill_density": "15%", "layer_height": "0.2", "pressure_advance": ["0.05", "0.02"],
                 "machine_start_gcode": "G28", "only_in_3mf": "1"}))
            z.writestr("Metadata/model_settings.config",
                       '<config><object id="2"><metadata key="name" value="Gear"/><metadata key="extruder" value="1"/><metadata face_count="9"/>'
                       '<metadata key="sparse_infill_density" value="40%"/></object></config>')
        effective = {**self.slicer.resolve("process", "Mine"), **self.slicer.resolve("filament", "PLA"), "machine_start_gcode": "X", "sparse_infill_density": "15"}
        self.assertEqual(diff(project_settings(buf), effective),
                         {"wall_loops": ("3", "4"), "pressure_advance": ("0.04", "0.05"), "only_in_3mf": (None, "1")})
        self.assertEqual(object_overrides(buf), {"Gear": {"sparse_infill_density": "40%"}})

    def test_creality_base_subfolder_and_mangled_file_name(self):
        write(self.slicer.user / "filament/base/My PLA.json", {"name": "My PLA", "inherits": "PLA", "from": "User"})
        write(self.slicer.user / "filament/Mגtal.json", {"name": "Métal", "inherits": "PLA", "from": "User"})
        self.assertEqual(self.slicer.resolve("filament", "My PLA")["pressure_advance"], ["0.04"])
        self.assertEqual(self.slicer.resolve("filament", "Métal")["pressure_advance"], ["0.04"])
        self.assertEqual(self.slicer.names("filament"), ["My PLA", "Métal"])
        new = self.slicer.write_version("filament", "My PLA", {"pressure_advance": "0.03"})
        data = json.loads((self.slicer.user / f"filament/{new}.json").read_text(encoding="utf-8"))
        self.assertEqual(data["inherits"], "PLA")  # keeps the user diff and its system parent

    def test_inheritance_cycle_raises(self):
        write(self.slicer.user / "process/A.json", {"name": "A", "inherits": "B"})
        write(self.slicer.user / "process/B.json", {"name": "B", "inherits": "A"})
        with self.assertRaises(ValueError):
            self.slicer.resolve("process", "A")

    def test_list_write_keeps_other_slots_and_refuses_identity_keys(self):
        write(self.slicer.root / "system/Creality/machine/K2.json", {"name": "K2", "machine_max_jerk_x": ["300", "20"]})
        one = self.slicer.write_version("machine", "K2", {"machine_max_jerk_x": "200"})
        both = self.slicer.write_version("machine", "K2", {"machine_max_jerk_x": "250,15"})
        self.assertEqual(self.slicer.resolve("machine", one)["machine_max_jerk_x"], ["200", "20"])
        self.assertEqual(self.slicer.resolve("machine", both)["machine_max_jerk_x"], ["250", "15"])
        with self.assertRaises(ValueError):
            self.slicer.write_version("process", "Mine", {"inherits": "x"})

    def test_single_element_list_keeps_commas(self):
        notes = '{"id":"30101","vendor":"eSUN","type":"PLA","name":"eSUN PLA+"}'
        write(self.slicer.user / "filament/Noted.json", {"name": "Noted", "inherits": "PLA", "from": "User", "filament_notes": ["old"]})
        new = self.slicer.write_version("filament", "Noted", {"filament_notes": notes})
        self.assertEqual(self.slicer.resolve("filament", new)["filament_notes"], [notes])


class JobPresetsTest(unittest.TestCase):
    def test_parses_quoted_multi_filament(self):
        used = job_presets({"printer_settings_id": "K2", "print_settings_id": "P",
                            "filament_settings_id": '"eSUN PLA+ Yellow";"eSUN PLA+ Black"'}, "Creality_Print")
        self.assertEqual(used, {"slicer": "creality", "machine": "K2", "process": "P",
                                "filaments": ["eSUN PLA+ Yellow", "eSUN PLA+ Black"]})
        self.assertEqual(job_presets({"filament_settings_id": "Generic PLA"}, "OrcaSlicer")["filaments"], ["Generic PLA"])


if __name__ == "__main__":
    unittest.main()
