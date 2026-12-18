# Calibrating a K2 step by step

[עברית](calibration-guide.he.md)

This is the order the reference printer was tuned in (`docs/reference-printer.md`). Each step lists when to do it, what to run, how to read the result and which setting it changes. Do the printer-level steps once, and again after maintenance or a hardware change. Do the filament steps once per filament brand.

You can follow it by hand, or ask the agent: "walk me through step 4". It will give you the exact values for your printer and log the result.

**Before you start:** run `k2tune drift`. A FAIL means a firmware update or an install step left the config wrong; fix that first, or every later step measures the wrong thing.

## Part 1: the printer

### 1. Mechanical check
Belts not frayed, hotend and nozzle tight, fans clean, rails clean. Drop test: send `M84`; with the motors off the bed should move down freely by hand. If it sticks, clean and grease the Z lead screws first (`knowledge/maintenance.md`, Z axis).

### 2. Belt tension (optional)
The stock `BELT_TENSION` tightens to 140 N and can never loosen. The reference printer ran much more smoothly at 35 N. `k2tune belt` opens a local page with live load-cell readings and small, clamped slider moves in both directions. The full procedure and its pitfalls are in `knowledge/maintenance.md`. After any belt change, run `CALIBRATE_CUT_POS` so the CFS cutter still hits.

### 3. PID and extruder
- **PID**, after a new hotend or bed: `NOZZLE_PID` and `BEDPID` from the console.
- **Rotation distance**, after an extruder change. Heat the nozzle, mark the filament 120 mm above the extruder entry, send `M83` and `G1 E100 F60`, and measure what is left to the mark.

  ```
  actual = 120 - remaining
  new rotation_distance = old x actual / 100
  ```
  Repeat until it extrudes 100 mm. Save the value in `printer.cfg`, then `k2tune init --rotation-distance <value>` so the drift check catches a firmware reset.

### 4. Bed level with the knobs
The two Z screws (`Z_TILT_ADJUST`) only fix left-right tilt. The four knobs under the bed fix front-back tilt and twist.

1. Plate on, bed at printing temperature, nozzle at 140 C, lid closed. Wait 2-3 minutes (a graphite bed) or about 10 (stock).
2. `G28`, then `BED_MESH_CLEAR`.
3. Once only: `Z_TILT_ADJUST RETRY_TOLERANCE=0.02 RETRIES=10`, then `G28 Z`.
4. `SCREWS_TILT_CALCULATE`. Front-left is the reference. Turn the other three as told, a little less than asked.
5. Repeat step 4 (not step 3) until all three are under about 5 minutes. Expect 3-4 rounds.
6. Save it: `G29 BED_TEMP=<your bed temp>`.

**Do not press Fluidd's "Save config" afterwards.** `G29` already saved. The Klipper restart that button triggers breaks the next homing on the stock firmware until you switch the printer off and on.

Target: a mesh range of 0.1-0.3 mm.

### 5. Input shaping
Run `INPUTSHAPER` from the screen or the console. If the X axis is limited to ei and about 3000 mm/s2, check whether that is your machine's nature before chasing it: the reference printer showed the same 35 Hz shoulder in every run over ten months, on any base.

### 6. Skew (optional)
Print a CaliFlower Mk2 (100 mm) or a YACS with hole and contour compensation set to 0, let it cool on the plate, and measure. Worth correcting above about 0.1 mm per 100 mm. The calculator gives a `SET_SKEW XY=...` line. Put it in the slicer machine preset:

| Machine G-code | First line | Last line |
|---|---|---|
| Start | `SET_SKEW CLEAR=1` | `SET_SKEW XY=...` (after the purge line) |
| Filament change | `SET_SKEW CLEAR=1` | `SET_SKEW XY=...` |
| End | `SET_SKEW CLEAR=1` | |

Add a `[skew_correction]` section at the end of `config/custom/main.cfg`, then add `skew_correction` to your upgrades so drift checks it.

### 7. Z offset
Print a first-layer test on each plate you use and set the slicer machine preset's `z_offset` (the stock start macro resets the printer's live offset every print). Separate rounded lines with gaps mean the nozzle is too high. Rough, ridged or glossy ploughed lines mean it is too low, and in photos the two look alike, so test one step each way. On the K2 screen the down-Z arrow moves the nozzle away from the bed.

## Part 2: each filament

Use the slicer's **Calibration** menu (Creality Print 7.3, or OrcaSlicer). Before each test, select your tuned machine preset, your everyday process preset and the filament preset being tuned. Turn off the nozzle camera's PA and flow detection for these prints: it can override the slicer's values.

Dry the filament first if it has been open for a while. Wet filament strings and pops whatever you set.

| # | Test (menu item) | Dialog values | How to read it | Change |
|---|---|---|---|---|
| 8 | Temperature | 230 -> 200, step 5 (PLA) | Pick the coolest block with clean bridges and overhangs; snap the tower to check layer bonding | `nozzle_temperature` |
| 9 | Max flowrate | start 20, end 45, step 0.5 | Measure with calipers the height where the walls first turn irregular. Flow there = 20 + height x 0.5. Use 80% of it | `filament_max_volumetric_speed` |
| 10 | PA Calibration | DDE, PA Pattern, 0 -> 0.08, step 0.005 | The sharpest corners with no bulge and no split lines. Then a fine pass around it (step 0.002) | `pressure_advance` |
| 11 | Flow rate, Pass 1 | blocks -20% to +20% | The smoothest top surface | `filament_flow_ratio` |
| 12 | Flow rate, Pass 2 | blocks 0 to -9% on the Pass 1 winner | The middle of the good blocks | `filament_flow_ratio` |
| 13 | Retraction test | distance 0.2 -> 1.6, step 0.1 per mm | The shortest length with a clean gap between the pillars; each 1 mm band is one value | `filament_retraction_length` |
| 14 | The Puck | `puck/puck.stl` | Each feature maps to one or two settings (`puck/README.md`) | as the Puck shows |

Change one thing per test and keep the earlier results in place: PA depends on temperature, flow depends on PA. Ask the agent to write each result as a new preset version (`<filament> [k2tune N]`). Your original preset stays untouched until you are happy and copy the values over.

Things that caught the reference printer out:
- Creality Print's max-flowrate test prints 0.32 mm layers and a 0.7 mm line even though its header says 0.2/0.4. Notches at one low corner are the layer start, not the melt limit.
- A PA that works for one PLA+ brand can be in another's crack zone (0.05 against 0.028). Never copy PA between brands.
- The process's `top_solid_infill_flow_ratio` multiplies the filament flow. If tops look under-filled with one filament, check the product of the two.

## After a firmware update

Run `k2tune drift`. Updates rewrite `printer.cfg` and can drop custom includes; the drift report says exactly which line to restore. Then check that the bed mesh and the Z offset still print a good first layer.
