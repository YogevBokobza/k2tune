"""The user's printer profile (printer.toml in the data folder) and the upgrade catalog it refers to."""
import tomllib
from pathlib import Path

from . import userdata

CATALOG_PATH = Path(__file__).with_name("upgrades.toml")
MODELS = ("K2 Plus", "K2 Pro", "K2")
TESTED_MODELS = ("K2 Plus",)

# [measured] keys that turn into drift checks: key -> (section, config key, why)
MEASURED = {
    "rotation_distance": ("extruder", "rotation_distance",
                          "Your measured extruder rotation_distance. A firmware update rewrites printer.cfg and "
                          "restores the stock value."),
}


class MissingProfile(FileNotFoundError):
    pass


def catalog():
    return tomllib.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def load(path=None):
    path = Path(path) if path else userdata.profile_path()
    if not path.exists():
        raise MissingProfile(f"no printer profile at {path}. Run `k2tune init`, or ask the agent to call setup_printer.")
    return tomllib.loads(path.read_text(encoding="utf-8"))


def expects(profile, cat=None):
    """Drift checks for this printer: one list built from its upgrades, measured values and own [[expect]]."""
    cat = cat if cat is not None else catalog()
    unknown = [u for u in profile.get("upgrades", []) if u not in cat]
    if unknown:
        raise ValueError(f"unknown upgrade id(s) in printer.toml: {unknown}; known: {sorted(cat)}")
    out = []
    for u in profile.get("upgrades", []):
        out += [{**e, "upgrade": u} for e in cat[u].get("expect", [])]
    for key, value in profile.get("measured", {}).items():
        if key in MEASURED:
            section, cfg_key, why = MEASURED[key]
            out.append({"section": section, "key": cfg_key, "eq": value, "why": why, "upgrade": "measured"})
    out += profile.get("expect", [])
    return out


def describe(profile, cat=None):
    """Profile plus the name and notes of each listed upgrade, for the agent."""
    cat = cat if cat is not None else catalog()
    ups = {u: {"name": cat[u]["name"], "category": cat[u]["category"], "notes": cat[u].get("notes", "").strip()}
           for u in profile.get("upgrades", []) if u in cat}
    tested = profile.get("model") in TESTED_MODELS
    return {**{k: v for k, v in profile.items() if k != "expect"}, "upgrades": ups,
            "own_checks": len(profile.get("expect", [])),
            "model_tested": tested if profile.get("model") else None}


# --- writing -------------------------------------------------------------------------------------------

def _value(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, str):
        return '"' + v.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
    if isinstance(v, list):
        return "[" + ", ".join(_value(x) for x in v) + "]"
    raise TypeError(f"cannot write {type(v).__name__} to TOML")


def dumps(profile):
    """TOML text for a profile: top-level scalars, then tables, then [[expect]] entries."""
    head = ["# k2tune printer profile. Written by `k2tune init` / setup_printer; safe to edit by hand.",
            "# Upgrade ids: k2tune/upgrades.toml. Your own drift checks go in [[expect]] entries at the end.", ""]
    tables, arrays = [], []
    for k, v in profile.items():
        if isinstance(v, dict):
            tables.append((k, v))
        elif isinstance(v, list) and v and all(isinstance(x, dict) for x in v):
            arrays.append((k, v))
        else:
            head.append(f"{k} = {_value(v)}")
    for k, t in tables:
        head += ["", f"[{k}]"] + [f"{kk} = {_value(vv)}" for kk, vv in t.items()]
    for k, items in arrays:
        for item in items:
            head += ["", f"[[{k}]]"] + [f"{kk} = {_value(vv)}" for kk, vv in item.items()]
    return "\n".join(head) + "\n"


def save(profile, path=None):
    path = Path(path) if path else userdata.profile_path()
    expects(profile)  # rejects unknown upgrade ids before anything is written
    tomllib.loads(text := dumps(profile))  # round-trip check
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def update(changes, path=None):
    """Merge changes into the existing profile (or start a new one) and save. None values are ignored;
    tables (measured, hardware) are merged key by key."""
    try:
        current = load(path)
    except MissingProfile:
        current = {}
    for k, v in changes.items():
        if v is None:
            continue
        if isinstance(v, dict) and isinstance(current.get(k), dict):
            current[k] = {**current[k], **v}
        else:
            current[k] = v
    if "url" not in current:
        raise ValueError("the profile needs the printer's Moonraker url, e.g. http://192.168.1.50:7125")
    return save(current, path), current
