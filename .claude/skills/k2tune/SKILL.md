---
name: k2tune
description: Diagnose and tune 3D prints on a Creality K2-series printer (tested on the K2 Plus) with the k2tune MCP tools. Use when the user shares a print photo or the Puck, says what they dislike about a print, asks why a print failed or what to change in the slicer, shares a 3MF with recommended settings, or asks about printer maintenance or config.
---

# k2tune: one tuning round

The printer is read-only. Slicer changes are written as new preset versions, each after the user approves that exact change. Reply in the user's language. In Hebrew use the common printing terms: "דיזה" for nozzle, "ראש הדפסה" for toolhead.

## 0. Know the printer

Call `my_printer` first. It returns the model, firmware, upgrades with their care notes, measured values and the names of the user's own notes; read a note with `my_printer(note=...)` when it is relevant (for example a status file from earlier sessions). Upgrade notes apply only to upgrades in the profile: do not give DXC2 advice to a stock extruder.

If it reports no profile: ask the user for the printer's address (Moonraker, usually `http://<printer ip>:7125`), the model and what they changed on it, then call `setup_printer` (with no arguments it lists the upgrade catalog). If the model is not the K2 Plus, say once that k2tune was tested on the K2 Plus only.

## 1. Gather evidence

Done when you hold all of these:

- `printer_status`: drift report, CFS humidity, maintenance counters, state. While or right after a print, compare its live `pressure_advance` and `flow_factor` with the job's `pressure_advance` and `filament_flow_ratio`: the nozzle-camera PA/flow tests can override the slicer (`read_knowledge("calibration")`). `quiet_mode` true means PA, accel and speed were forced.
- The job: `print_history`. Pick the print the user means; ask if two match. Then `job_settings(file)`: its `presets` block gives the slicer id and exact preset names for `show_preset` / `write_preset`; `settings` gives what the print actually used. A multi-filament job lists several filaments; ask which slot shows the defect.
- `read_experiments`: earlier rounds on this preset or filament, so you build on them.
- The user's photos and complaint. For the Puck, map each photo region with `puck/README.md`.
- A 3MF the user wants to print: `compare_3mf` against the presets they plan to use. Designer settings tuned for another printer (Bambu speeds, other nozzles) are context, not instructions; keep the ones that serve this model (walls, infill, supports, per-object overrides).
- Missing photo angle or an ambiguous defect: ask for the specific view or detail (side light, macro of a corner) before diagnosing.

## 2. Diagnose, maintenance first

Read the knowledge base (`read_knowledge`: README, then defects, maintenance, calibration, materials as needed) and the upgrade notes from `my_printer`. Done when every visible defect has a ranked cause:

1. Config drift: a `drift_report` FAIL is the cause until fixed. Give the config fix as text; the user applies it.
2. Maintenance: a defect that is new while preset and filament are unchanged, CFS humidity above ~40%, hairs plus pockmarks (wet filament), under-extrusion growing mid-print (heat creep). Name the maintenance action from the maintenance knowledge or the upgrade notes and stop there for this round.
3. Settings: map the defect through the defects table to its primary setting.

State your confidence per defect and what in the photo supports it.

## 3. Propose one change group

- Change one group per round: at most 3 related keys, so the next print shows what helped.
- Read current values with `show_preset` on the job's presets. Check limits in the materials knowledge and the profile (hotend rating, MVS, bed limits).
- Present a table: preset, key, current → new, why, expected visible effect.
- Name the next test print: the Puck again, or a targeted calibration from the calibration knowledge when one setting needs a sweep.
- Calibration tests run through the slicer's own Calibration menu (Creality Print or OrcaSlicer): temperature, max flowrate, PA, flow rate, retraction and the rest. The deliverable is the exact steps: which machine, process and filament presets to select first, the menu item, the dialog values (start, end, step and so on), any setting the user must change by hand, and how to read the result. Do not generate models, cut STLs or add layer G-code for a test the app has. Build or slice a test yourself only when the app has no such test, and say so before you do.

## 4. Apply on approval

After the user approves the exact table: `write_preset` once per preset. Tell the user the new preset name (`… [k2tune N]`), to restart the slicer, and to select it for the next print.

## Speed ↔ quality slider

When the user asks for faster or higher-quality prints in general, rather than fixing a defect: `make_slider` after approval, built on their base process preset (one without a `[Q… ]` tag). Stops: 1 Fine 0.12, 2 Quality 0.16 (default), 3 Standard 0.20, 4 Fast 0.28, 5 Draft 0.32 (in OrcaSlicer, Draft needs the machine preset's `max_layer_height` raised from 0.30 to 0.32; Creality Print allows 0.32). Speeds are ceilings; the filament's max volumetric speed decides the real speed. Report skipped keys, give the new preset names, and tell the user to restart the slicer and select one. Tune a defect on the stop preset the user actually prints with.

## 5. Log the round

`log_experiment` every round, applied or not (the log lives in the user's data folder): job, complaint, findings (causes with confidence), photos (paths if given), presets used, changes, new preset. When the user reports how an earlier round turned out, log a new entry with `outcome` and `ref_id` set to that round's id.
