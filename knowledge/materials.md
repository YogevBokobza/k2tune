# Materials, plates, chamber

Starting points only. Calibrate per filament (`calibration.md`).

## Limits

- Nozzle: the lowest of the hotend's rating and Klipper's `[extruder] max_temp`. FlowTech nozzles are rated to 300 C. For the stock hotend use Creality's published maximum for your model.
- Bed: the lowest of the bed's rating, Klipper's `[heater_bed] max_temp` and the plate's rating. The R3men graphite bed is rated to 130 C.

## Bed temperature by plate

| Material | BIQU CryoGrip Pro Glacier | Stock plate |
|---|---|---|
| PLA | 50-55 C (BTT minimum 45; users report 55 needed) | the slicer's system preset |
| PETG | 65-70 C (BTT minimum 60) | the slicer's system preset |
| ABS / ASA | unpublished: start at the slicer preset, watch for lifting | the slicer's system preset |
| PA / PC / GF | Glacier supports them; temperatures unpublished | unverified |
| Silk PLA | avoid on Glacier (marks) | the slicer's system preset |

If a part sticks too hard on Glacier, lower the bed temperature next time (BTT wiki). Over-hot PETG is the usual case.

## Chamber

| Material | Chamber |
|---|---|
| PLA, PETG | Lid open, no chamber heating (heat creep risk) |
| ABS, ASA | Creality recommends 60 C; users report jams above about 54 C. Start at 50 C. |
| PA-CF | Creality recommends 50 C |

Creality's stock `START_PRINT` reads only `BED_TEMP` and `EXTRUDER_TEMP`, ignores `CHAMBER_TEMP`, and resets `SET_GCODE_OFFSET Z=0`. Chamber temperature comes from `M141`/`M191` in the slicer start G-code: S <= 40 sets a fan cooling ceiling, S > 40 heats. If you installed the community k2-improvements config, check which of its start macros are really included.

## Max volumetric speed (0.4 mm nozzle)

| Hotend / material | Start value | Basis |
|---|---|---|
| FlowTech 0.4 CHT, PLA / PLA+ | 26-30 mm3/s | Micro-Swiss measured 34 at 220 C; the reference printer measured 33-37 depending on the brand, used at about 80% |
| Stock hotend, PLA | the factory material value (Hyper PLA 23, Generic PLA 14) | Creality RFID defaults |
| PETG, ABS, ASA | unverified: start 15-20, run the MVS test | - |

Speed cap: `speed <= MVS / (layer height x line width)`. Example: 28 / (0.2 x 0.42) = 333 mm/s.

## Filament drying

Wet filament causes stringing, pockmarks and popping that settings cannot fix. Dry first, then tune. Temperatures below are Creality's for the SpacePi X4 dryer; other dryers are similar.

| Material | Temperature | Time (secondary source) |
|---|---|---|
| PLA | 50 C | 4-6 h |
| PETG | 60-65 C | 6-8 h |
| TPU | 60 C | - |
| ABS, ASA, PET, PC, PA, PAHT | 80-85 C | ABS 4-6 h; PA-CF 4 h at 85 C (Creality sample) |

- Check the spool's heat resistance before 80-85 C; cardboard and PLA spools may deform.
- The CFS keeps dry spools dry; it does not dry wet ones (`maintenance.md`).

Sources: https://www.creality.com/products/creality-spacepi-x4, https://dreaming3d.net/blogs/news/creality-space-pi-filament-dryer-2026 (times)
