"""Read-only Moonraker client. Deliberately has no way to send G-code (decision Q2/Q4)."""
import json
import urllib.parse
import urllib.request

TAIL_BYTES = 400_000  # Orca/Creality Print write the full settings block at the end of the G-code


class Moonraker:
    def __init__(self, url):
        self.url = url.rstrip("/")

    def _open(self, path, headers=None):
        return urllib.request.urlopen(urllib.request.Request(self.url + path, headers=headers or {}), timeout=20)

    def _get(self, path):
        with self._open(path) as r:
            return json.load(r)["result"]

    def configfile(self):
        """Parsed config as of the last Klipper restart (keyed by lowercase section), the raw config (which also
        lists sections without options) and the pending-save flag."""
        return self._get("/printer/objects/query?configfile=settings,config,save_config_pending")["status"]["configfile"]

    def query(self, *objects):
        """Live status of Klipper objects, e.g. query("extruder", "box")."""
        return self._get("/printer/objects/query?" + "&".join(urllib.parse.quote(o) for o in objects))["status"]

    def status(self):
        """Live state for diagnosis: job, temperatures, live PA, flow/speed factors, quiet mode, motion limits,
        maintenance counters (% used) and CFS spools/humidity."""
        s = self.query("print_stats", "virtual_sdcard", "extruder", "heater_bed", "temperature_sensor chamber_temp",
                       "toolhead", "box", "gcode_move", "gcode_macro Qmode", "gcode_macro MAINTENANCE_ITEM")
        # Creality's maintenance counters: {group: {item: {cur_value, threshold, timeout}}} -> {item: % used}
        maint = {item: round(100 * v["cur_value"] / v["threshold"])
                 for group in s.get("gcode_macro MAINTENANCE_ITEM", {}).values() if isinstance(group, dict)
                 for item, v in group.items() if isinstance(v, dict) and v.get("threshold")}
        box = s.get("box", {})
        names = {code: name for code, _color, _slots, name in box.get("same_material", [])}
        cfs = {}
        for unit in ("T1", "T2", "T3", "T4"):
            u = box.get(unit, {})
            if u.get("state") != "connect":
                continue
            slots = zip("ABCD", u["material_type"], u.get("color_value", ["?"] * 4), u["remain_len"])
            cfs[unit] = {"humidity_pct": u.get("dry_and_humidity"), "temperature_c": u.get("temperature"),
                         "slots": [{"slot": unit + letter, "material": names.get(code, code), "color": color,
                                    "remaining_m": remain} for letter, code, color, remain in slots if code != "-1"]}
        ex, th = s["extruder"], s["toolhead"]
        return {
            "state": s["print_stats"]["state"], "file": s["print_stats"]["filename"],
            "progress": round(s["virtual_sdcard"]["progress"], 3),
            "nozzle": {"temp": ex["temperature"], "target": ex["target"], "pressure_advance": ex["pressure_advance"],
                       "pa_smooth_time": ex["smooth_time"]},
            "bed": {"temp": s["heater_bed"]["temperature"], "target": s["heater_bed"]["target"]},
            "chamber_temp": s["temperature_sensor chamber_temp"]["temperature"],
            "motion": {k: th[k] for k in ("max_velocity", "max_accel", "square_corner_velocity")},
            # M221 / M220 multipliers: the nozzle-camera flow test sets M221, overriding the slicer's flow ratio
            "flow_factor": s["gcode_move"]["extrude_factor"], "speed_factor": s["gcode_move"]["speed_factor"],
            # Quiet mode silently forces PA 0.05, accel 2500, speed 50%
            "quiet_mode": bool(s.get("gcode_macro Qmode", {}).get("flag")),
            "maintenance_used_pct": maint,
            "cfs": cfs,
        }

    def metadata(self, filename):
        """Moonraker's parsed G-code metadata (slicer, layer height, filament, estimates)."""
        return self._get("/server/files/metadata?filename=" + urllib.parse.quote(filename))

    def history(self, limit=10):
        """Most recent print jobs first, with the G-code metadata Moonraker captured."""
        return self._get(f"/server/history/list?limit={int(limit)}&order=desc")["jobs"]

    def gcode_settings(self, filename):
        """Slicer settings used for a G-code file, read from its config block."""
        path = "/server/files/gcodes/" + urllib.parse.quote(filename)
        with self._open(path, {"Range": f"bytes=-{TAIL_BYTES}"}) as r:
            return parse_config_block(r.read().decode("utf-8", errors="replace"))


def parse_config_block(text):
    """{key: value} from the '; CONFIG_BLOCK_START' ... '; CONFIG_BLOCK_END' footer; {} if absent."""
    start, end = text.rfind("; CONFIG_BLOCK_START"), text.rfind("; CONFIG_BLOCK_END")
    if start < 0 or end < start:
        return {}
    out = {}
    for line in text[start:end].splitlines()[1:]:
        key, sep, value = line.removeprefix("; ").partition(" = ")
        if sep:
            out[key] = value
    return out
