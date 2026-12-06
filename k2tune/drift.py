"""Compare the live Klipper config with the values the printer profile expects."""

OPS = {
    "present": None,  # handled in check(): the section exists
    "eq": lambda actual, want: str(actual).lower() == str(want).lower(),
    "le": lambda actual, want: float(actual) <= want,
    "ge": lambda actual, want: float(actual) >= want,
    "contains": lambda actual, want: want in str(actual),
}

# Values worth showing next to the drift result; the tuning loop reads the same ones.
KEY_VALUES = [
    ("extruder", "pressure_advance"),
    ("extruder", "pressure_advance_smooth_time"),
    ("extruder", "rotation_distance"),
    ("extruder", "nozzle_diameter"),
    ("printer", "max_accel"),
    ("printer", "max_velocity"),
    ("printer", "square_corner_velocity"),
    ("input_shaper", "shaper_type_x"),
    ("input_shaper", "shaper_freq_x"),
    ("input_shaper", "shaper_type_y"),
    ("input_shaper", "shaper_freq_y"),
    ("bed_mesh", "probe_count"),
    ("box", "tn_retrude"),
    ("box", "check_cut_pos_x_max"),
]


def check(settings, expects, raw=None):
    """Yield (ok, op, expect, actual) per expect entry. A missing or unparsable value is a failure.
    raw: the unparsed config (configfile.config). Klipper leaves sections without options out of `settings`,
    so `present` also looks there."""
    for e in expects:
        [op] = [k for k in OPS if k in e]  # exactly one operator per entry
        if op == "present":
            found = e["section"] in settings or e["section"] in (raw or {})
            yield found, op, e, "present" if found else None
            continue
        actual = settings.get(e["section"], {}).get(e["key"])
        try:
            ok = actual is not None and OPS[op](actual, e[op])
        except (TypeError, ValueError):
            ok = False
        yield ok, op, e, actual


def report(configfile, expects):
    """Return (text, ok). Entries marked advice = true print WARN and do not affect ok."""
    settings = configfile["settings"]
    lines, all_ok = [], True
    for ok, op, e, actual in check(settings, expects, configfile.get("config")):
        advice = e.get("advice", False)
        all_ok &= ok or advice
        tag = "OK  " if ok else "WARN" if advice else "FAIL"
        if op == "present":
            lines.append(f"{tag} [{e['section']}] {'present' if ok else 'missing'}")
        else:
            lines.append(f"{tag} [{e['section']}] {e['key']} = {actual!r}  (want {op} {e[op]!r})")
        if not ok:
            lines.append(f"     {e['why']}")
    if configfile.get("save_config_pending"):
        lines.append("NOTE SAVE_CONFIG is pending: values above are from the last restart, not the pending changes.")
    lines.append("")
    lines.append("Current key values:")
    for section, key in KEY_VALUES:
        lines.append(f"  [{section}] {key} = {settings.get(section, {}).get(key)!r}")
    return "\n".join(lines), all_ok
