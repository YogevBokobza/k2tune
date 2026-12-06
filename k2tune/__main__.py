import argparse
import json
import sys
import xml.etree.ElementTree as ET
import zipfile

from . import belt, presets, profile, slider, userdata
from .drift import report
from .moonraker import Moonraker


def main():
    p = argparse.ArgumentParser(prog="k2tune")
    sub = p.add_subparsers(dest="command", required=True)

    i = sub.add_parser("init", help="describe your printer (address, model, upgrades) and save your profile")
    i.add_argument("--url", help="Moonraker URL, e.g. http://192.168.1.50:7125")
    i.add_argument("--model", choices=profile.MODELS)
    i.add_argument("--firmware", help="Creality firmware version shown on the printer screen")
    i.add_argument("--cfs", choices=["yes", "no"])
    i.add_argument("--upgrades", help="comma-separated upgrade ids (see `k2tune upgrades`); 'none' for a stock printer")
    i.add_argument("--rotation-distance", type=float, help="your measured extruder rotation_distance")
    sub.add_parser("upgrades", help="list the upgrades k2tune knows")
    sub.add_parser("where", help="show the data folder (profile, experiment log, notes)")

    d = sub.add_parser("drift", help="check the live printer config against your profile and upgrades",
                       epilog="exit codes: 0 ok, 1 drift found, 2 printer unreachable or bad arguments")
    d.add_argument("--url", help="Moonraker URL (default: from your profile)")

    def slicer_args(sp):
        sp.add_argument("slicer", choices=["orca", "creality"])
        sp.add_argument("kind", choices=presets.KINDS)

    slicer_args(sub.add_parser("presets", help="list user presets"))
    s = sub.add_parser("show", help="effective settings of a preset (inheritance resolved)")
    slicer_args(s)
    s.add_argument("name")
    s.add_argument("keys", nargs="*", help="only these keys")
    w = sub.add_parser("write", help="write changes as a new preset version; the source is never modified")
    slicer_args(w)
    w.add_argument("name")
    w.add_argument("changes", nargs="+", metavar="key=value")
    sl = sub.add_parser("slider", help="write speed/quality stops (1 Fine .. 5 Draft) as new process presets")
    sl.add_argument("slicer", choices=["orca", "creality"])
    sl.add_argument("base", help="process preset to build on")
    sl.add_argument("--stops", type=int, nargs="+", choices=sorted(slider.STOPS), default=[slider.DEFAULT_STOP])
    t = sub.add_parser("3mf", help="settings a 3MF recommends vs your presets")
    t.add_argument("file")
    t.add_argument("slicer", choices=["orca", "creality"])
    t.add_argument("--process", required=True)
    t.add_argument("--filament", required=True)
    t.add_argument("--machine", required=True, help="printer preset (3MFs carry machine keys like retraction too)")
    b = sub.add_parser("belt", help="local screen: live belt load cells and manual tensioner moves")
    b.add_argument("--url", help="Moonraker URL (default: from your profile)")
    args = p.parse_args()

    if args.command == "init":
        try:
            sys.exit(init(args))
        except (ValueError, IndexError) as e:
            print(f"k2tune: invalid answer ({e}); nothing was saved", file=sys.stderr)
            sys.exit(2)
    if args.command == "upgrades":
        for uid, u in profile.catalog().items():
            print(f"{uid:18} {u['category']:9} {u['name']}")
        return
    if args.command == "where":
        print(userdata.home())
        return
    if args.command in ("drift", "belt"):
        try:
            prof = profile.load()
        except profile.MissingProfile as e:
            if not args.url:
                print(f"k2tune: {e}", file=sys.stderr)
                sys.exit(2)
            prof = {}
        args.url = args.url or prof["url"]

    if args.command == "belt":
        try:
            belt.serve(args.url)
        except (OSError, KeyError, ValueError) as e:
            print(f"k2tune: cannot read {args.url}: {e}", file=sys.stderr)
            sys.exit(2)
        except KeyboardInterrupt:
            pass
        return

    if args.command == "drift":
        try:
            configfile = Moonraker(args.url).configfile()
        except (OSError, KeyError, ValueError) as e:
            print(f"k2tune: cannot read {args.url}: {e}", file=sys.stderr)
            sys.exit(2)
        text, ok = report(configfile, profile.expects(prof))
        print(text)
        sys.exit(0 if ok else 1)

    try:
        run_slicer(args)
    except (KeyError, ValueError, OSError, zipfile.BadZipFile, ET.ParseError) as e:  # missing preset, bad key=value, bad 3MF
        print(f"k2tune: {e}", file=sys.stderr)
        sys.exit(2)


def ask(question, default=None):
    shown = f" [{default}]" if default not in (None, "") else ""
    try:
        answer = input(f"{question}{shown}: ").strip()
    except EOFError:  # no terminal after all (piped input): keep the default
        print()
        return default
    return answer or default


def init(args):
    """Interactive unless every answer came as a flag. Existing values are the defaults."""
    try:
        current = profile.load()
    except profile.MissingProfile:
        current = {}
    interactive = sys.stdin.isatty()
    cat = profile.catalog()

    url = args.url or (ask("Moonraker URL of the printer (http://<printer ip>:7125)", current.get("url"))
                       if interactive else current.get("url"))
    if not url:
        print("k2tune: the printer URL is required (--url)", file=sys.stderr)
        return 2
    if not url.startswith("http"):
        url = f"http://{url}" + ("" if ":" in url else ":7125")

    model = args.model
    if not model and interactive:
        print("Model: " + ", ".join(f"{n} {m}" for n, m in enumerate(profile.MODELS, 1)))
        pick = ask("Pick a number", str(profile.MODELS.index(current["model"]) + 1) if current.get("model") in
                   profile.MODELS else "1")
        model = profile.MODELS[int(pick) - 1]
    model = model or current.get("model")

    firmware = args.firmware or (ask("Firmware version on the printer screen (optional)", current.get("firmware"))
                                 if interactive else current.get("firmware"))
    cfs = args.cfs or (ask("Do you use a CFS? (yes/no)", "yes" if current.get("cfs", True) else "no")
                       if interactive else None)

    if args.upgrades is not None:
        ups = [] if args.upgrades.strip() == "none" else [u.strip() for u in args.upgrades.split(",") if u.strip()]
    elif interactive:
        ids = list(cat)
        print("\nWhat is installed on your printer? Stock parts need nothing.")
        for n, uid in enumerate(ids, 1):
            mark = "x" if uid in current.get("upgrades", []) else " "
            print(f"  {n:2}. [{mark}] {cat[uid]['name']}  ({cat[uid]['category']})")
        have = ",".join(str(ids.index(u) + 1) for u in current.get("upgrades", []) if u in ids)
        picked = ask("Numbers, comma-separated (empty for none)", have) or ""
        ups = [ids[int(n) - 1] for n in picked.replace(" ", "").split(",") if n]
    else:
        ups = current.get("upgrades", [])

    measured = dict(current.get("measured", {}))
    rd = args.rotation_distance
    if rd is None and interactive and "dxc2" in ups:
        answer = ask("Measured extruder rotation_distance (empty if not measured yet)",
                     measured.get("rotation_distance"))
        rd = float(answer) if answer not in (None, "") else None
    if rd is not None:
        measured["rotation_distance"] = rd

    changes = {"url": url, "model": model, "firmware": firmware or None,
               "cfs": None if cfs is None else cfs.lower().startswith("y"), "upgrades": ups,
               "measured": measured or None}
    try:
        path, prof = profile.update(changes)
    except ValueError as e:
        print(f"k2tune: {e}", file=sys.stderr)
        return 2
    print(f"\nSaved {path}")
    if prof.get("model") not in profile.TESTED_MODELS:
        print(f"Note: k2tune was tested on the {', '.join(profile.TESTED_MODELS)} only. Most checks apply to the "
              "whole K2 series, but treat model-specific advice with care.")
    print("Next: `k2tune drift` checks the live config against this profile.")
    return 0


def run_slicer(args):
    slicer = presets.Slicer(presets.slicer_root(args.slicer))
    if args.command == "presets":
        print("\n".join(slicer.names(args.kind)))
    elif args.command == "show":
        eff = slicer.resolve(args.kind, args.name)
        shown = {k: eff.get(k, "(slicer built-in default)") for k in args.keys} if args.keys else eff
        print(json.dumps(shown, indent=2, ensure_ascii=False))
    elif args.command == "write":
        if bad := [c for c in args.changes if "=" not in c]:
            raise ValueError(f"changes must be key=value: {bad}")
        changes = dict(c.split("=", 1) for c in args.changes)
        unset = set(changes) - set(slicer.resolve(args.kind, args.name))
        if unset:
            print(f"note: not set anywhere in the preset chain (built-in default, or a typo?): {sorted(unset)}")
        print(f"wrote {slicer.write_version(args.kind, args.name, changes)!r}; restart the slicer to load it")
    elif args.command == "slider":
        for stop, (name, skipped) in slider.make(slicer, args.base, args.stops).items():
            print(f"stop {stop}: wrote {name!r}" + (f" (skipped, not in this slicer's preset: {skipped})" if skipped else ""))
        print("restart the slicer to load them")
    elif args.command == "3mf":
        effective = {**slicer.resolve("machine", args.machine), **slicer.resolve("process", args.process),
                     **slicer.resolve("filament", args.filament)}
        for key, (cur, rec) in sorted(presets.diff(presets.project_settings(args.file), effective).items()):
            print(f"{key}: yours {'(built-in default)' if cur is None else repr(cur)} -> 3MF {rec!r}")
        for obj, overrides in presets.object_overrides(args.file).items():
            print(f"\nobject {obj!r} overrides: {overrides}")


if __name__ == "__main__":
    main()
