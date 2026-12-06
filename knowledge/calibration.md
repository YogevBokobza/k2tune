# Calibration reference

Agent-facing reference. The step-by-step walkthrough for people is `docs/calibration-guide.md`; values found on the reference printer are in `docs/reference-printer.md`.

Order matters: PA depends on input shaping and temperature; flow and retraction depend on PA. Costs are estimates for a 0.4 mm nozzle.

## Printer level (once, and after maintenance or a hardware change)

1. **Mechanical check:** belts, hotend tight, fans, rails clean, Z lead screws clean and greased. Drop test: with `M84`, the bed should move freely by hand.
2. **Belts:** the K2 has load-cell tensioners. `BELT_TENSION` only tightens; to loosen, use `k2tune belt` (see `maintenance.md`).
3. **PID:** printer macros `NOZZLE_PID` and `BEDPID`, or `PID_CALIBRATE HEATER=extruder TARGET=<t>`. Required after a new hotend or bed.
4. **Extruder rotation distance:** required after an extruder change. Heat the nozzle to printing temperature, mark the filament 120 mm above the extruder entry, extrude 100 mm (`M83`, `G1 E100 F60`), measure what remains to the mark. `actual = 120 - remaining`; `new = old x actual / 100`. Repeat until stable. Put the result under `[measured]` in the profile so `k2tune drift` notices a firmware reset.
5. **Bed level (knobs):** two Z screws only fix left-right tilt; the four bed knobs fix front-back tilt and twist.
   1. Plate on, bed at printing temperature, nozzle 140 C, lid closed. Soak 2-3 min (graphite bed) or about 10 min (stock bed).
   2. `G28`, `BED_MESH_CLEAR`.
   3. Once only: `Z_TILT_ADJUST RETRY_TOLERANCE=0.02 RETRIES=10`, then `G28 Z`. Do not repeat between knob rounds: each run leaves a new small roll error that the knobs then chase.
   4. `SCREWS_TILT_CALCULATE`. Front-left is the reference; turn the other three a little less than asked (the readings include noise). On M4 knobs one minute is about 0.0117 mm.
   5. Repeat step 4 until all three are under about 5-6 minutes or stop changing. Expect 3-4 rounds.
   6. Persist: `G29 BED_TEMP=<bed temp>`. The stock `G29` runs the whole Z calibration, writes the per-screw adjustments and saves the mesh with `CXSAVE_CONFIG`. A bare `Z_TILT_ADJUST` is lost at the next restart.
   7. Do not press Fluidd's "Save config" afterwards (see cautions below).
   Target mesh range: 0.1-0.3 mm.
6. **Input shaping:** `INPUTSHAPER` macro. "Suggested max_accel" limits smoothing (rounded corners), not ringing; a correct shaper suppresses ringing at any acceleration. After `INPUTSHAPER_EXCITATE_AXIS_AT_FREQ`, run `SHAPER_CALIBRATE ... HZ_PER_SEC=1` or restart, or the next calibration takes about 33 minutes.
7. **Square corner velocity:** the slicer's jerk settings send `SET_VELOCITY_LIMIT SQUARE_CORNER_VELOCITY=` per print and override the config, so tune it in the slicer.
8. **VFA:** only if seen. Print a wall at 2-3 speeds (`test-models/vfa_bar_70x10x15.stl`). Constant spacing = a fixed pitch (GT2 belt teeth: 2.0 mm); spacing that scales with speed = a resonance. Move `outer_wall_speed` out of the band.
9. **Skew:** CaliFlower Mk2 (calculator gives `SET_SKEW XY=...`) or YACS. Print with `xy_hole_compensation` and `xy_contour_compensation` 0, let it cool on the plate. Worth correcting above about 0.1 mm per 100 mm. Apply from the slicer machine preset: `SET_SKEW CLEAR=1` first in the start, filament-change and end G-code; `SET_SKEW XY=...` last in the start and filament-change G-code. Clearing around the filament change keeps the CFS cut position. Needs `[skew_correction]` in `config/custom/main.cfg`.
10. **Z offset:** set it in the slicer machine preset (`z_offset`). Stock `START_PRINT` runs `SET_GCODE_OFFSET Z=0`, so live baby-stepping lasts one print.

## Plate level (per surface)

- Wash, then first-layer squish per plate.
- Bed temperature per plate and material (`materials.md`).
- `elefant_foot_compensation` if the slab edge flares; `elefant_foot_compensation_layers` 3 helps holes on the bed side.

## Filament level (per brand and type)

Run these from Creality Print's Calibration menu (OrcaSlicer has the same tests). Select the machine, process and the filament preset being tuned first. Turn the nozzle-camera PA/flow detection off.

| Step | Menu item and dialog | Read | Setting | Cost |
|---|---|---|---|---|
| Temperature | Temperature: start, end, step (e.g. 230 -> 200, step 5) | Bridges, overhangs, stringing per block; snap the tower to check layer bonding | `nozzle_temperature`, `nozzle_temperature_initial_layer` | 8-15 g, 25-40 min |
| Max volumetric speed | Max flowrate: start 20, end 45, step 0.5 | Height where the walls first turn irregular; flow there = start + height in mm x step (20 + 26 x 0.5 = 33). Use about 80% of it | `filament_max_volumetric_speed` | 15-25 g, 15-25 min |
| Pressure advance | PA Calibration: DDE, PA Pattern, 0-0.08 step 0.005; then a fine pass around the best value (step 0.002) | Sharpest corners, no bulge (too low) and no gap or split lines (too high) | `pressure_advance` | 2-5 g, 5-10 min |
| Flow ratio | Flow rate: Pass 1 (blocks -20 to +20%), then Pass 2 (0 to -9%) on the winner | Smoothest top surface, no gaps; take the middle of the good blocks | `filament_flow_ratio` | 10-15 g, 15-25 min |
| Retraction | Retraction test, distance: 0.2-1.6, step 0.1 per mm | Shortest length where the gap between the pillars is clean | `filament_retraction_length` | 3-6 g, 15-25 min |
| Check | Print the Puck (`puck/README.md`) | Every feature maps to one or two settings | - | under 10 g, about 20 min |

Pitfalls seen on the reference printer:
- Creality Print's Max flowrate test printed 0.32 mm layers and a 0.7 mm line despite a 0.2/0.4 header. Notches at a low corner sat at the fixed layer start, not at the melt limit. Measure the failure height with calipers.
- A filament can have a very different PA from another of the same type: two PLA+ brands measured 0.05 and 0.028, and 0.05 was in the second one's crack zone. Never copy PA between brands.
- Process `top_solid_infill_flow_ratio` multiplies the filament flow. A process tuned with one filament can under-fill tops with another.

Re-run PA after a big temperature change, a nozzle change or an input shaping change.

## K2-specific cautions

- **The nozzle camera can override PA and flow.** With the camera PA/flow tests enabled, the printer prints its own PA line test and, for PLA, a flow test ending in `M221 S<pct>`. It can then send `ENABLE_PRESSURE_ADVANCE VALUE=0`, after which slicer `SET_PRESSURE_ADVANCE` is ignored until `END_PRINT`. When tuning PA or flow by hand, turn the camera detection off, and compare `printer_status` (`pressure_advance`, `flow_factor`) with the job's values.
- **Quiet mode** (`Qmode`) forces PA 0.05, accel 2500, SCV 5 and 50% speed. `printer_status.quiet_mode` shows it.
- **Factory material defaults** (per CFS RFID): Hyper PLA PA 0.04 / flow 0.95 / MVS 23; Generic PLA 0.04 / 0.95 / 14; Hyper PETG 0.05 / 0.98 / 23; Generic PETG 0.1 / 0.95 / 16.
- **Z offset:** the screen's Z offset is saved as `[prtouch_v3] z_offset`. "Z offset up" means the nozzle farther from the bed. On the K2 screen (Expert mode, Z offset) the arrows read the other way round: the down-Z arrow gives a positive value, which moves the nozzle farther from the bed. Live screen changes last one print; do not save them with `SAVE_CONFIG`. Check the job's `z_offset` (`job_settings`) before reading the printer's offset.
- **Layer height:** the Z full step is 0.04 mm (rotation_distance 8, 200 steps), so use multiples of 0.04. For a 0.4 nozzle: 0.08-0.32 mm absolute, 0.12-0.28 recommended.
- **`SAVE_CONFIG` restarts the host:** never during a print. Creality's `CXSAVE_CONFIG` saves without a restart.
- **Power-cycle after `SAVE_CONFIG` or `RESTART`, before the next `G28`.** A Klipper-only restart leaves the stock firmware's motor state wrong: the next print start can fail Y homing with `key22`, make a loud noise and run a slow ZDOWN. Stock macros that store data (`G29`, `INPUTSHAPER`, `Z_AXIS_CALIBRATION`, the screen's Z offset) already save with `CXSAVE_CONFIG`, so Fluidd's "Save config" button is never needed after them.
- **Firmware updates** replace `printer.cfg` above the `SAVE_CONFIG` block and can reset upgrade edits. Run `k2tune drift` after every update.
