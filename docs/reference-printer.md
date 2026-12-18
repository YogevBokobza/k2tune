# The reference printer

[עברית](reference-printer.he.md)

k2tune was built and tested on one Creality K2 Plus Combo, tuned with it from October to December 2026 over about 210 logged experiments. These are the values it ended up with and why. Use them as starting points and as a sense of scale; measure your own.

## Hardware

| Part | Installed |
|---|---|
| Printer | Creality K2 Plus Combo with CFS, firmware 1.1.5.5, root enabled |
| Extruder | Phaetus DXC2 |
| Hotend | Micro-Swiss FlowTech (M3111), 0.4 mm CHT nozzle |
| Bed | R3men graphite, 1000 W |
| Plate | BIQU CryoGrip Pro Glacier |
| CFS | membrane dehumidifier kit instead of desiccant (humidity stays around 16%) |
| Config | community k2-improvements, plus `START_PRINT_V2`, the purge-line check and skew correction from `printer/` |
| Slicer | Creality Print 7.3 |

## Printer level

| What | Result | How it was found |
|---|---|---|
| Extruder rotation distance | 6.9 -> **7.15** | 100 mm extrusion test. Stock over-extruded by about 3.6% with the DXC2. |
| Belts | 140 N -> **35 N** | Released mechanically, then `BELT_TENSION_v2 TENSION=35` and fine-tuned in `k2tune belt`. The toolhead moved much more smoothly by hand. The resonances moved only about 2 Hz, so tension is not an input-shaping lever. |
| Bed mesh | 0.176 -> **0.127 mm** | Knob procedure (`knowledge/calibration.md` step 5): one `Z_TILT_ADJUST`, three `SCREWS_TILT_CALCULATE` rounds, `G29` to persist. What remains is a slight bow, not a tilt. |
| Input shaper | X **ei 42.2 Hz**, Y **mzv 40.2 Hz** | X has a 35 Hz shoulder next to the 48 Hz main peak in all 49 saved runs since 2025, whatever the base, feet or top load. It forces ei, whose smoothing caps acceleration at about 3000 mm/s2. An A-B-A tower with ei 48 on X showed no visible gain at 3000 mm/s2. |
| Skew | 0.061 -> **0.0096 degrees** | CaliFlower Mk2 before and after `SET_SKEW` in the slicer G-code. Sizes stayed within 0.04%, so no size correction. |
| Z offset (slicer machine preset) | **+0.04** for PLA, **+0.03** for PETG on Glacier | Ridged first-layer lines on Glacier meant the nozzle was too low. 0.01 over-squished PETG; 0.03 printed clean. |

## Process: "HQ Tuned" (0.20 mm, built on Creality's High Quality)

| Setting | Change | Why |
|---|---|---|
| `outer_wall_speed` | 80 -> **120** | Fine vertical lines on X-direction walls were belt-tooth VFA (1.97 mm spacing = GT2 pitch), the same at 50 and 80 mm/s and gone at 120, where the tooth frequency (60 Hz) is above the 40-48 Hz frame modes. |
| `outer_wall_acceleration` | 5000 -> **3000** | Sharper corners; matches the shaper's smoothing limit. |
| `sparse_infill_pattern` | gyroid -> **zig-zag** | Gyroid's material per layer cycles with Z and showed as shade bands on walls. Cubic showed through the shells. |
| `top_surface_pattern` | monotonicline -> **monotonic** | Removed a light line across top surfaces. |
| `solid_infill_direction` | 45 -> **0** | 45 degree top lines shrank into the last corner and left a bump there. |
| `top_solid_infill_flow_ratio` | 1.0 -> **0.95** | Made the last-corner bump unnoticeable, with no gaps in side light. |
| `seam_slope_type` | none -> **external** (scarf seam) | Seam almost gone. |
| `elefant_foot_compensation_layers` | 1 -> **3** | Opened the bed-side end of holes. |
| `xy_hole_compensation` | 0 -> **0.12** | A 5 mm drill and a 6 mm Allen key slide into the Puck's holes. |

Two variants: **Fast Tuned** (inner walls 300 mm/s, sparse infill 300, travel 800, accelerations 10000; outer wall and top surface unchanged; 19:48 instead of 23:20 on the band box, `puck/band_box.stl`) and **HQ Tuned ZAA** (Z anti-aliasing for domes and gentle slopes; it cannot run with the scarf seam).

## Filaments

| Setting | eSUN PLA+ | Creat3D PLA+ |
|---|---|---|
| Nozzle temperature | 220 | **215** (bridges sagged at 220-230) |
| Max volumetric speed | 30 (edge 37.5) | 26 (edge 33) |
| Pressure advance | 0.05 (window 0.039-0.057) | **0.028** (window 0.028-0.030; 0.05 cracked) |
| Flow ratio | 0.98 | 0.955 |
| Retraction | 0.8 | 0.5 (hairs from 0.7) |
| Bed (Glacier) | 55 | 55 |
| Cooling | `slow_down_layer_time` 10, `slow_down_min_speed` 10, `cooling_slowdown_logic` consistent_surface | same |

Two PLA+ filaments from different brands ended up 0.022 apart in PA, and one brand's value sat in the other's crack zone. Tune every brand.

`cooling_slowdown_logic` consistent_surface matters together with the 120 mm/s outer wall: with uniform cooling the 10 s minimum layer time slowed the outer wall of a 35 mm cube back to 91 mm/s, into the belt-tooth band. Consistent surface slows the infill first.

PETG (eSUN, not yet calibrated) printed cleanly on Glacier only after three things: the plate washed with dish soap and water (IPA alone failed), a 5 mm brim for small islands with `brim_object_gap` 0.2 (0.1 welded the brim to the part), and a slow first layer (30/40 mm/s).

## Things that did not help

- `smooth_speed_discontinuity_area`: this printer shows no gloss band where the speed drops, so there was nothing to smooth. In Creality Print 7.3 it also crashed the slicer with arc fitting on.
- Bambu-style spiral lift with wipe 1: strung along the whole tower. Auto lift with wipe 2 stayed.
- A different resonance fitter (mainline Klipper's) on all 49 saved runs: it picked the same shapers.
- Cleaning and greasing the Z lead screws: the faint band every 8 mm (one screw turn) got fainter but stayed.
