"""MCP layer over the k2tune core. Printer access is read-only; the writes are new preset versions, the user's
experiment log and the user's own printer profile."""
import functools
import time
import urllib.error
from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from . import experiments, presets, profile, slider, userdata
from .drift import report
from .moonraker import Moonraker

KNOWLEDGE = Path(__file__).parents[1] / "knowledge"
READ = ToolAnnotations(readOnlyHint=True)
WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False)

server = MCPServer("k2tune", instructions=(
    "Tuning tools for a Creality K2-series printer (tested on the K2 Plus). Follow the k2tune skill. Start with "
    "my_printer: it says which upgrades this printer has. If it reports no profile, set one up with setup_printer "
    "after asking the user. The printer is read-only. Call write_preset only after the user approved that exact change."))


def _profile():
    try:
        return profile.load()
    except profile.MissingProfile as e:
        raise ToolError(str(e)) from e


def _printer():
    return Moonraker(_profile()["url"])


def tool(annotations):
    """Register a tool; expected failures reach the model as a readable ToolError instead of a bare 'Error'."""
    def register(fn):
        @functools.wraps(fn)
        def wrapped(*args, **kwargs):
            try:
                return fn(*args, **kwargs)
            except urllib.error.URLError as e:  # includes HTTPError (e.g. 404 for an unknown file)
                raise ToolError(f"printer request failed: {e}") from e
            except (KeyError, ValueError, OSError) as e:
                raise ToolError(f"{type(e).__name__}: {e}") from e
        return server.tool(annotations=annotations)(wrapped)
    return register


@tool(READ)
def printer_status() -> dict:
    """Live printer state, live pressure advance and flow factor (M221), quiet mode, motion limits, maintenance
    counters (% of Creality's interval used), CFS humidity and spools, and the config drift check."""
    prof, printer = _profile(), _printer()
    text, ok = report(printer.configfile(), profile.expects(prof))
    return {**printer.status(), "drift_ok": ok, "drift_report": text,
            "model": prof.get("model"), "upgrades": prof.get("upgrades", []), "hardware": prof.get("hardware", {})}


@tool(READ)
def print_history(limit: int = 10) -> list[dict]:
    """Recent print jobs, newest first: file, result, duration, slicer, layer height, filament."""
    keys = ("slicer", "layer_height", "filament_type", "filament_name", "estimated_time")
    return [{"file": j["filename"], "status": j["status"], "print_min": round(j["print_duration"] / 60),
             "ended": time.strftime("%Y-%m-%d %H:%M", time.localtime(j["end_time"] or j["start_time"])),
             **{k: (j.get("metadata") or {}).get(k) for k in keys}} for j in _printer().history(limit)]


@tool(READ)
def job_settings(file: str, keys: list[str] | None = None) -> dict:
    """Slicer settings a printed G-code used, plus the presets (slicer, machine, process, filaments) to pass to
    show_preset / write_preset. Default: quality-relevant keys; keys=["*"] returns all."""
    printer = _printer()
    settings = printer.gcode_settings(file)
    if not settings:
        raise ToolError(f"no slicer config block at the end of {file}; was it sliced by Orca or Creality Print?")
    used = presets.job_presets(settings, printer.metadata(file).get("slicer"))
    chosen = settings if keys == ["*"] else {k: settings[k] for k in (keys or presets.QUALITY_KEYS) if k in settings}
    return {"presets": used, "settings": chosen}


@tool(READ)
def list_presets(slicer: str, kind: str) -> list[str]:
    """User presets. slicer: orca | creality. kind: machine | process | filament."""
    return presets.Slicer(presets.slicer_root(slicer)).names(kind)


@tool(READ)
def show_preset(slicer: str, kind: str, name: str, keys: list[str] | None = None) -> dict:
    """Effective preset values with inheritance resolved. Missing keys run at the slicer's built-in default."""
    eff = presets.Slicer(presets.slicer_root(slicer)).resolve(kind, name)
    return {k: eff.get(k, "(slicer built-in default)") for k in keys} if keys else eff


@tool(READ)
def compare_3mf(path: str, slicer: str, machine: str, process: str, filament: str) -> dict:
    """Settings a 3MF project recommends vs the user's presets, plus per-object overrides."""
    s = presets.Slicer(presets.slicer_root(slicer))
    effective = {**s.resolve("machine", machine), **s.resolve("process", process), **s.resolve("filament", filament)}
    d = presets.diff(presets.project_settings(path), effective)
    return {"differences": {k: {"yours": cur, "3mf": rec} for k, (cur, rec) in d.items()},
            "object_overrides": presets.object_overrides(path)}


@tool(WRITE)
def write_preset(slicer: str, kind: str, name: str, changes: dict[str, str]) -> str:
    """Write changes as a new preset '<name> [k2tune N]'; the source is never modified.
    Only call after the user approved this exact change. The user must restart the slicer to see it.
    List-valued keys: a single value replaces element 0 only (first filament / normal mode); a comma-separated
    value replaces the whole list, e.g. "0.04,0.04" for two filaments."""
    return presets.Slicer(presets.slicer_root(slicer)).write_version(kind, name, changes)


@tool(WRITE)
def make_slider(slicer: str, base_process: str, stops: list[int] | None = None) -> dict:
    """Write speed/quality slider stops as new process presets on top of base_process:
    1 Fine 0.12, 2 Quality 0.16 (default), 3 Standard 0.20, 4 Fast 0.28, 5 Draft 0.32.
    Only call after the user approved. Returns {stop: {"preset": name, "skipped": keys this slicer's preset lacks}}."""
    made = slider.make(presets.Slicer(presets.slicer_root(slicer)), base_process, stops or [slider.DEFAULT_STOP])
    return {stop: {"preset": name, "skipped": skipped} for stop, (name, skipped) in made.items()}


@tool(WRITE)
def log_experiment(job: str, complaint: str, findings: str, photos: list[str] | None = None,
                   presets_used: dict[str, str] | None = None, changes: dict[str, str] | None = None,
                   new_preset: str | None = None, outcome: str | None = None, ref_id: int | None = None) -> int:
    """Append one tuning round to the experiment log; returns its id. Log every diagnosis, applied or not.
    ref_id: the earlier round this one reports the outcome of or builds on."""
    return experiments.append(job=job, complaint=complaint, findings=findings, photos=photos or [],
                              presets_used=presets_used or {}, changes=changes or {}, new_preset=new_preset,
                              outcome=outcome, ref_id=ref_id)


@tool(READ)
def read_experiments(limit: int = 10) -> list[dict]:
    """Most recent tuning rounds, newest last."""
    return experiments.read(limit)


@tool(READ)
def my_printer(note: str | None = None) -> dict:
    """The user's printer profile: model, firmware, upgrades with their care notes, measured values, and the
    names of the user's own notes. Call it first in a tuning session. note="<name>" returns that note's text."""
    notes = userdata.notes_dir()
    if note:
        path = notes / (note if note.endswith(".md") else note + ".md")
        if path.resolve().parent != notes.resolve() or not path.exists():
            raise ToolError(f"no note {note!r} in {notes}")
        return {"note": path.name, "text": path.read_text(encoding="utf-8")}
    return {**profile.describe(_profile()), "data_folder": str(userdata.home()),
            "notes": sorted(p.name for p in notes.glob("*.md")) if notes.exists() else []}


@tool(WRITE)
def setup_printer(url: str | None = None, model: str | None = None, firmware: str | None = None,
                  cfs: bool | None = None, upgrades: list[str] | None = None,
                  measured: dict[str, float] | None = None, hardware: dict[str, str] | None = None) -> dict:
    """Create or update the user's printer profile (printer.toml in their data folder). Ask the user first.
    url: Moonraker address, e.g. http://192.168.1.50:7125. model: K2 Plus | K2 Pro | K2.
    upgrades: ids from the catalog; call with no arguments to list them. upgrades replaces the whole list.
    measured: values the user measured, e.g. {"rotation_distance": 7.15}; merged key by key.
    hardware: free-form facts (plate, dryer, stand); merged key by key."""
    cat = profile.catalog()
    if all(v is None for v in (url, model, firmware, cfs, upgrades, measured, hardware)):
        return {"catalog": {k: f"{v['name']} ({v['category']})" for k, v in cat.items()},
                "models": profile.MODELS, "measured_keys": sorted(profile.MEASURED)}
    if model is not None and model not in profile.MODELS:
        raise ToolError(f"model must be one of {profile.MODELS}")
    path, prof = profile.update({"url": url, "model": model, "firmware": firmware, "cfs": cfs,
                                 "upgrades": upgrades, "measured": measured, "hardware": hardware})
    return {"saved": str(path), "profile": profile.describe(prof, cat)}


@tool(READ)
def read_knowledge(topic: str) -> str:
    """Tuning knowledge shipped with k2tune. topic: README | defects | maintenance | calibration | materials."""
    path = KNOWLEDGE / f"{topic.removesuffix('.md')}.md"  # English; the .he.md translations are for people
    if path.resolve().parent != KNOWLEDGE.resolve() or not path.exists():
        raise ToolError(f"unknown topic {topic!r}; try " + ", ".join(sorted(p.stem for p in KNOWLEDGE.glob("*.md") if not p.stem.endswith(".he"))))
    return path.read_text(encoding="utf-8")


def main():
    server.run()


if __name__ == "__main__":
    main()
