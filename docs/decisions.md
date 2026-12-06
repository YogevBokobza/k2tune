# Design decisions

Written when the project started (October 2026) and kept as the rules the code follows.

## Scope

- **Problem:** prints from a modified K2 Plus were "not perfect", and the cause was unknown: slicer settings, maintenance, or printer config lost after a firmware update.
- **Goal:** a local AI-assisted tool that reads the printer, diagnoses defects from a photo and a complaint, rules out maintenance and config causes first, and proposes slicer changes. It applies them only after the user approves.
- **Success:** a clean diagnostic Puck at slider stop 2, and real models that pass the owner's review.

## Decisions

| # | Question | Rule |
|---|---|---|
| Q1 | Interface | An agent skill plus a local MCP server first. The core stays separate from the MCP layer so a LAN web app can use it later. |
| Q2 | Write authority | k2tune writes only new versioned slicer presets (`<name> [k2tune N]`), and only after the user approves the exact change. The source preset is never modified. The printer is read-only: config fixes are given as text for the user to apply. The drift check flags config that a firmware update reset. |
| Q3 | Slicers | OrcaSlicer and Creality Print. They share the same preset JSON format. |
| Q4 | Moonraker client | Own thin client, read-only. It has no way to send G-code. |
| Q5 | Diagnosis | A compact Puck (about 10 g, 20 min) whose features each point at one or two settings. Targeted calibration prints only when the Puck points at a problem. |
| Q6 | Belt tensioners | The one exception to Q2/Q4. `k2tune belt` may send exactly `BELT_MDL_INFO`, `BELT_MDL_MOVE` and `BELT_MDL_CALI DIR=0` (always after `BELT_MDL_INFO` in the same script, never `DIR=1/2`), and only while the printer is idle. The stock `BELT_TENSION` can only tighten, so an over-tight belt cannot be released any other way. |
| Q7 | Calibration tests | Run through the slicer's own Calibration menu when it has the test. k2tune gives the presets to select, the dialog values and how to read the result. Custom test models only when the slicer has none. |
| Q8 | Personal data | Nothing about a specific printer lives in the repository. Each user's profile, experiment log, photos and notes live in their own data folder (`k2tune where`). |

## Architecture

```
k2tune/moonraker.py   read-only printer client
k2tune/drift.py       live config vs expected values
k2tune/profile.py     the user's printer profile + upgrades.toml catalog
k2tune/presets.py     resolve slicer presets, write new versions
k2tune/slider.py      speed/quality stops
k2tune/experiments.py experiment log
k2tune/mcp_server.py  MCP tools over all of the above
.claude/skills/k2tune the agent workflow (one tuning round)
knowledge/            defect catalog, calibration order, maintenance, materials
```

## Roadmap

- [x] Core read + drift check
- [x] Knowledge base
- [x] Presets: resolve, write new versions, 3MF recommendation diff
- [x] Puck model
- [x] Tuning loop: MCP server + skill
- [x] Speed/quality slider
- [x] Per-user printer profile and upgrade catalog
- [ ] LAN web app
- [ ] Profiles for more K2-series models, tested on real printers
