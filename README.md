# k2tune

**AI-assisted print tuning for Creality K2-series printers.** You show the agent a print you don't like. It reads your printer, rules out config and maintenance causes first, and proposes the one slicer change most likely to fix the print. No slicer preset is written until you approve the exact change.

[עברית](README.he.md)

> **Tested on a Creality K2 Plus Combo** (firmware 1.1.5.5, Creality Print 7.3, Windows). It has not been tested on the K2 or K2 Pro. Most checks should apply to them too; reports are welcome.

| The Puck, printed (Creat3D PLA+ on the reference printer) | The model |
|---|---|
| ![The Puck printed in PLA+](puck/photo.jpg) | ![The Puck model](puck/preview.png) |

## What it does

```
You:    The corners of this box bulge and there are hairs between the pins. [photo]
Agent:  The drift check passes and CFS humidity is 16%, so it is not config or wet filament.
        Bulging corners mean pressure advance is too low for this filament. Your preset
        still has the factory 0.04. Fix PA first: the hairs may thin out with it.
        Next print: Calibration > PA Calibration, DDE, PA Pattern, 0 to 0.08, step 0.005.
You:    Done. The corners between 0.025 and 0.030 are the sharpest.
Agent:  Proposed for "Creat3D - PLA+":  pressure_advance 0.04 -> 0.028. Approve?
You:    Yes.
Agent:  Wrote "Creat3D - PLA+ [k2tune 1]". Restart the slicer and select it.
        Logged as round 12.
```

k2tune is two things your agent loads from this folder: an **MCP server** (`k2tune-mcp`, 13 tools that read the printer, the slicer presets and your log, and write new preset versions) and a **skill** (`.claude/skills/k2tune`, the step-by-step workflow of one tuning round). It also has a command-line tool, `k2tune`, for use without an agent.

- **Reads the printer** over Moonraker: live temperatures, pressure advance, flow factor, quiet mode, CFS humidity and spools, maintenance counters, print history, and the slicer settings each printed G-code used.
- **Checks config drift.** Firmware updates quietly undo upgrade edits (a DXC2's retract length, a graphite bed's thermistor). `k2tune drift` compares the live config with what your upgrades need and says which line to restore.
- **Diagnoses maintenance first.** A knowledge base maps each defect to maintenance checks before slicer settings ([`knowledge/`](knowledge/)).
- **Writes slicer presets safely.** Changes go into a new preset, `<name> [k2tune N]`, in Creality Print or OrcaSlicer. Your original preset is never touched.
- **Keeps a lab notebook.** Every round is logged with complaint, findings and outcome, so the next session builds on the last one.
- **Ships a diagnostic Puck.** One 20-minute print whose features each point at one or two settings ([`puck/`](puck/)).

### What it never does

- It never sends G-code to the printer. The Moonraker client is read-only. The one exception is `k2tune belt`, a local page for the belt tensioners, which sends only the three belt commands, and only while the printer is idle.
- It never edits `printer.cfg`. Config fixes come as text for you to apply.
- The agent writes a slicer preset only after you approve the exact change, and the original preset is never modified. Its own files (your profile and experiment log) live in your data folder.

## Requirements

- A Creality K2-series printer with **root access enabled** and Moonraker reachable on your network (port 7125).
- [uv](https://docs.astral.sh/uv/) (it installs Python 3.11+ for you).
- An MCP-capable agent: [Claude Code](https://claude.com/claude-code) or [OpenCode](https://opencode.ai) are set up out of the box.
- Creality Print 7.x or OrcaSlicer, for the preset tools (tested with Creality Print 7.3 on Windows).

## Install

```bash
git clone https://github.com/YogevBokobza/k2tune.git
cd k2tune
uv sync
uv run k2tune init      # asks for the printer address, model and upgrades
uv run k2tune drift     # first check against the live printer
```

`k2tune init` asks what is installed on your printer. Tick what you have; a stock printer ticks nothing:

```
  1. [ ] Phaetus DXC2 extruder  (extruder)
  2. [ ] Micro-Swiss FlowTech hotend (M3111)  (hotend)
  3. [ ] R3men graphite bed (1000 W)  (bed)
  4. [ ] BIQU CryoGrip Pro Glacier plate  (plate)
  ...
```

Each upgrade brings its own drift checks and care notes ([`k2tune/upgrades.toml`](k2tune/upgrades.toml)). Missing yours? Open a pull request; an entry is a few lines of TOML.

## Connect your agent

Open the `k2tune` folder in your agent and start talking. The repo already carries the config:

| Agent | MCP server | Skill |
|---|---|---|
| Claude Code | `.mcp.json` | `.claude/skills/k2tune` |
| OpenCode | `opencode.json` | `.claude/skills/k2tune` |

To use it from another folder, register the server with an absolute path:

```bash
claude mcp add k2tune -- uv run --project /path/to/k2tune k2tune-mcp
```

No profile yet? Ask the agent "set up my printer" and it will call `setup_printer` for you.

## Calibrating your printer

[`docs/calibration-guide.md`](docs/calibration-guide.md) ([Hebrew](docs/calibration-guide.he.md)) walks through the whole order, as it was done on the reference printer:

| Printer (once) | Each filament |
|---|---|
| 1. Mechanical check, drop test | 8. Temperature tower |
| 2. Belt tension (`k2tune belt`) | 9. Max volumetric speed |
| 3. PID, extruder rotation distance | 10. Pressure advance |
| 4. Bed level with the knobs | 11-12. Flow ratio, two passes |
| 5. Input shaping | 13. Retraction |
| 6. Skew | 14. The Puck |
| 7. Z offset per plate | |

The filament tests run from the slicer's own Calibration menu. The guide gives the dialog values and how to read each result. [`docs/reference-printer.md`](docs/reference-printer.md) lists every value the reference printer ended up with and why, including the findings that surprised us: belt-tooth VFA that disappeared at 120 mm/s, gyroid infill causing shade bands, two PLA+ brands 0.022 apart in PA.

## Your data stays yours

Nothing about your printer is stored in this repository. Your profile, experiment log, photos and notes live in your own data folder:

| OS | Folder |
|---|---|
| Windows | `%APPDATA%\k2tune` |
| macOS | `~/Library/Application Support/k2tune` |
| Linux | `~/.config/k2tune` |

`k2tune where` prints it, and `K2TUNE_HOME` overrides it. Put Markdown files in `notes/` there (a running status file, for example) and the agent reads them through `my_printer`.

## Commands

| Command | Does |
|---|---|
| `k2tune init` | Create or update your printer profile |
| `k2tune upgrades` | List the upgrades k2tune knows |
| `k2tune drift` | Check the live config against your profile; exit 1 on drift |
| `k2tune belt` | Local page: live belt load cells and tensioner moves |
| `k2tune presets creality filament` | List your slicer presets |
| `k2tune show creality process "<name>"` | Effective preset values, inheritance resolved |
| `k2tune write creality filament "<name>" key=value` | Write a new preset version |
| `k2tune slider creality "<process>"` | Speed/quality stops (Fine 0.12 to Draft 0.32) |
| `k2tune 3mf <file> creality --machine .. --process .. --filament ..` | What a downloaded 3MF recommends vs your presets |
| `k2tune where` | Show your data folder |

## What's in the repo

```
k2tune/           Python package: Moonraker client, drift check, presets, MCP server, upgrade catalog
knowledge/        defect catalog, calibration reference, maintenance, materials
puck/             the diagnostic Puck and two band-test models
printer/          optional Klipper macros: START_PRINT_V2, purge-line check
test-models/      test prints and their generators (VFA, ZAA, overhang wall; temperature and MVS fallbacks)
docs/             calibration guide, reference printer, design decisions, research
tests/            unit tests: uv run python -m unittest discover tests
```

## Safety

You run this against your own printer at your own risk. Firmware notes come partly from reverse-engineering stock firmware and are marked "unverified" where they could not be confirmed. Read a macro before you install it, stay near the printer when you try a new start G-code, and never press Fluidd's "Save config" after `G29` on stock firmware (`knowledge/calibration.md` explains why).

## License

MIT, see [LICENSE](LICENSE). The Micro-Swiss manual in `docs/vendor/` is not covered; see Credits.

## Credits

- Tuning knowledge draws on [Ellis' Print Tuning Guide](https://ellis3dp.com/Print-Tuning-Guide/), the [OrcaSlicer wiki](https://github.com/SoftFever/OrcaSlicer/wiki), the [Klipper documentation](https://www.klipper3d.org/), the Creality K2 Plus wiki, and the K2 community's [k2-improvements](https://github.com/jamincollins/k2-improvements) work.
- Skew is measured with [CaliFlower](https://vector3d.shop/) by Vector 3D.
- Upgrade notes follow the install guides from Phaetus (DXC2), R3men (graphite bed) and BIQU (CryoGrip Pro Glacier).
- **`docs/vendor/m3111.pdf` is the FlowTech hotend (M3111) installation manual by [Micro-Swiss](https://store.micro-swiss.com/).** It is included unchanged for convenience and remains their property; it is not covered by this project's MIT license.
