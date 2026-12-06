"""OrcaSlicer / Creality Print presets: resolve inheritance, write new versions only (decisions Q2, Q3).

Both slicers share the Bambu-style layout: <root>/system/<vendor>/<kind>/**/<name>.json and
<root>/user/<id>/<kind>/<name>.json, where a user preset stores only its diff over `inherits`.
"""
import glob
import json
import os
import sys
import re
import time
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

KINDS = ("machine", "process", "filament")
ID_KEY = {"machine": "printer_settings_id", "process": "print_settings_id", "filament": "filament_settings_id"}
# Keys that identify or wire a preset rather than describe how to print; never part of a diff.
META = {"name", "inherits", "from", "instantiation", "version", "is_custom_defined", "base_id", "setting_id",
        "print_settings_id", "filament_settings_id", "printer_settings_id", "post_process", "type",
        "different_settings_to_system", "inherits_group", "print_compatible_printers", "upward_compatible_machine",
        "default_filament_profile", "default_print_profile", "printer_model", "printer_variant", "printer_technology"}


# Settings that decide print quality; the tuning loop reads these from a printed job unless asked for more.
QUALITY_KEYS = [
    "printer_settings_id", "print_settings_id", "filament_settings_id", "filament_type", "curr_bed_type", "z_offset",
    "layer_height", "initial_layer_print_height", "line_width", "outer_wall_line_width", "inner_wall_line_width",
    "wall_loops", "wall_sequence", "wall_generator", "seam_position", "seam_gap", "seam_slope_type",
    "top_shell_layers", "bottom_shell_layers", "sparse_infill_density", "sparse_infill_pattern", "top_surface_pattern",
    "outer_wall_speed", "inner_wall_speed", "sparse_infill_speed", "internal_solid_infill_speed", "top_surface_speed",
    "initial_layer_speed", "bridge_speed", "travel_speed", "default_acceleration", "outer_wall_acceleration",
    "inner_wall_acceleration", "top_surface_acceleration", "travel_acceleration", "default_jerk", "outer_wall_jerk",
    "nozzle_temperature", "nozzle_temperature_initial_layer", "hot_plate_temp", "textured_plate_temp",
    "overall_chamber_temperature", "filament_flow_ratio", "enable_pressure_advance", "pressure_advance",
    "filament_max_volumetric_speed", "retraction_length", "retraction_speed", "deretraction_speed", "z_hop", "wipe",
    "fan_min_speed", "fan_max_speed", "slow_down_layer_time", "overhang_fan_speed", "bridge_flow", "ironing_type",
    "elefant_foot_compensation", "xy_hole_compensation", "xy_contour_compensation", "resonance_avoidance",
]
SLICER_IDS = {"Creality_Print": "creality", "OrcaSlicer": "orca"}  # Moonraker metadata "slicer" -> our slicer id


def job_presets(settings, slicer_name):
    """Which presets a printed job used, as names show_preset/write_preset accept."""
    return {"slicer": SLICER_IDS.get(slicer_name, slicer_name),
            "machine": settings.get("printer_settings_id"), "process": settings.get("print_settings_id"),
            "filaments": [f.strip('"') for f in settings.get("filament_settings_id", "").split(";") if f]}


def _config_base():
    """Where slicers keep their user folders: %APPDATA% on Windows, Application Support on macOS, ~/.config else."""
    if os.environ.get("APPDATA"):
        return Path(os.environ["APPDATA"])
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support"
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")


def slicer_root(slicer):
    appdata = _config_base()
    if slicer == "orca":
        return appdata / "OrcaSlicer"
    if slicer == "creality":
        versions = [p for p in (appdata / "Creality" / "Creality Print").iterdir() if re.fullmatch(r"\d+(\.\d+)*", p.name)]
        return max(versions, key=lambda p: tuple(map(int, p.name.split("."))))
    raise ValueError(f"unknown slicer {slicer!r} (orca | creality)")


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


class Slicer:
    def __init__(self, root):
        self.root = Path(root)
        # The app config names the active user folder when logged in to a cloud account; empty means "default".
        conf = next(self.root.glob("*.conf"), None)
        m = conf and re.search(r'"preset_folder":\s*"([^"]+)"', conf.read_text(encoding="utf-8", errors="replace"))
        self.user = self.root / "user" / (m.group(1) if m else "default")
        if not self.user.is_dir():
            raise KeyError(f"no user preset folder: {self.user}")

    def _user_files(self, kind):
        return list((self.user / kind).rglob("*.json"))  # Creality Print keeps custom filaments in filament/base/

    def names(self, kind):
        """User preset names of one kind (the JSON name, which can differ from the file name)."""
        return sorted(_load(p).get("name", p.stem) for p in self._user_files(kind))

    def find(self, kind, name, near=None):
        """Path of a preset by name: user first, then system, preferring the vendor of `near`."""
        pattern = glob.escape(name) + ".json"
        user = list((self.user / kind).glob(f"**/{pattern}"))
        if user:
            return user[0]
        system = list(self.root.glob(f"system/*/{kind}/**/{pattern}"))
        if near and system:
            vendor = near.relative_to(self.root).parts[:2]
            system.sort(key=lambda p: p.relative_to(self.root).parts[:2] != vendor)
        if system:
            return system[0]
        # File names can be mangled (encoding); fall back to matching the JSON name of user presets.
        user = [p for p in self._user_files(kind) if _load(p).get("name") == name]
        if user:
            return user[0]
        raise KeyError(f"{kind} preset not found: {name!r}")

    def resolve(self, kind, name):
        """Effective settings of a preset: the whole `inherits` chain merged, child winning.

        A key absent from every file in the chain uses the slicer's built-in default, which lives in its code.
        """
        chain, seen, path = [], set(), self.find(kind, name)
        while path:
            if path in seen:
                raise ValueError(f"inheritance cycle at {path}")
            seen.add(path)
            data = _load(path)
            chain.append(data)
            parent = data.get("inherits")
            path = self.find(kind, parent, near=path) if parent else None
        effective = {}
        for data in reversed(chain):
            effective.update(data)
        return effective

    def known_keys(self, kind):
        """Every key any system preset of this kind sets: the keys this slicer version understands."""
        keys = set()
        for p in self.root.glob(f"system/*/{kind}/**/*.json"):
            keys |= _load(p).keys()
        return keys

    def write_version(self, kind, name, changes, tag="k2tune"):
        """Write `changes` as a new user preset '<name> [<tag> N]'. The source preset is never modified.

        For list-valued keys a single value replaces element 0 only (machine limits keep their silent-mode entry,
        multi-filament lists their other slots); a comma-separated value sets the whole list of a multi-element key.
        Single-element lists (notes, G-code) keep commas inside their one value.
        """
        if META & changes.keys():
            raise ValueError(f"refusing to change preset identity keys: {sorted(META & changes.keys())}")
        src = self.find(kind, name)
        effective = self.resolve(kind, name)
        if src.is_relative_to(self.user):
            data = _load(src)  # keep the user's own diff and its system parent
        else:
            data = {"from": "User", "inherits": name, "is_custom_defined": "0", "version": effective.get("version", "")}
        for key, value in changes.items():
            old = effective.get(key)
            value = str(value)
            if isinstance(old, list) and len(old) > 1 and "," in value:
                data[key] = value.split(",")
            elif isinstance(old, list):
                data[key] = [value, *old[1:]]
            else:
                data[key] = value

        suffix = rf" \[{re.escape(tag)} (\d+)\]"
        base = re.sub(suffix + "$", "", name)
        taken = [int(m.group(1)) for n in self.names(kind) if (m := re.fullmatch(re.escape(base) + suffix, n))]
        new = f"{base} [{tag} {max(taken, default=0) + 1}]"
        data["name"] = new
        data[ID_KEY[kind]] = [new] if kind == "filament" else new

        target = self.user / kind / f"{new}.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "x", encoding="utf-8") as f:  # "x": refuse to overwrite
            json.dump(data, f, indent=4, ensure_ascii=False)
        base_id = data.get("base_id") or effective.get("setting_id", "")
        target.with_suffix(".info").write_text(
            f"sync_info = \nuser_id = \nsetting_id = \nbase_id = {base_id}\nupdated_time = {int(time.time())}\n", encoding="utf-8")
        return new


def project_settings(path_3mf):
    """Settings embedded in a 3MF project (machine + process + filament, merged).

    Only Orca-family slicers (Orca, Bambu Studio, Creality Print) embed them; other 3MFs raise ValueError.
    """
    with zipfile.ZipFile(path_3mf) as z:
        if "Metadata/project_settings.config" not in z.namelist():
            raise ValueError(f"{path_3mf}: no Orca/Bambu/Creality Print settings inside (plain or Cura 3MF)")
        return json.loads(z.read("Metadata/project_settings.config"))


def object_overrides(path_3mf):
    """Per-object setting overrides in a 3MF: {object name: {key: value}}."""
    with zipfile.ZipFile(path_3mf) as z:
        if "Metadata/model_settings.config" not in z.namelist():
            return {}
        root = ET.fromstring(z.read("Metadata/model_settings.config"))
    out = {}
    for obj in root.iter("object"):
        meta = {m.get("key"): m.get("value") for m in obj.findall("metadata") if m.get("key")}
        name = meta.pop("name", obj.get("id"))
        meta.pop("extruder", None)
        if meta:
            out[name] = meta
    return out


def diff(recommended, effective):
    """{key: (current, recommended)} for printing settings that differ.

    A key the presets don't set shows current None: it runs at the slicer's built-in default.
    ponytail: list values compare only the first element (first filament); multi-filament projects need per-slot mapping.
    """
    out = {}
    for key, rec in recommended.items():
        if key in META or key.endswith("_gcode") or key.startswith("compatible_"):
            continue
        cur = effective.get(key)
        a = cur[0] if isinstance(cur, list) and cur else cur
        b = rec[0] if isinstance(rec, list) and rec else rec
        if str(a).rstrip("%") != str(b).rstrip("%"):  # "15" and "15%" mean the same density
            out[key] = (a, b)
    return out
