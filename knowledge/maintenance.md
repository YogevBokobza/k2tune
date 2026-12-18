# Maintenance

## Schedule (Creality `MAINTENANCE_ITEM_PARAM` defaults)

| Item | Interval | If skipped |
|---|---|---|
| Input shaping + belt tension (`INPUTSHAPER`, `BELT_TENSION`) | 500 h shaper, 1000 h belts | Ringing, VFA, shifted cutter position (belts loosening shifts the cut position, per the Creality wiki) |
| Lubricate X rail, Y/Z rods, Z lead screws | 500 h (Creality: every 3 months; every ~5 days with heavy ABS/ASA) | VFA, banding, Z wobble |
| Clean chamber and nozzle cameras | 500 h | AI detection and auto PA/flow unreliable (inference) |
| Clean fans, wiper strip, air filter | 500 h | Curling, overheating, heat creep, dirty nozzle |
| CFS desiccant (not needed with a membrane dehumidifier; see below) | 500 h | Wet filament: stringing, pockmarks |
| PTFE tubes (machine + CFS) | 1000 h | CFS feed failures, drag, under-extrusion |
| Nozzle | 20 kg filament | Pockmarks, rough walls, under-extrusion |
| Cutter blade | 100k cuts | Failed cuts, stuck filament at color change |

Creality's guides use WD-40 Specialist Silicone for rods and rails.

The printer counts these itself (`gcode_macro MAINTENANCE_ITEM`; `printer_status.maintenance_used_pct` shows % of each interval). Time items count seconds of printing (1800000 s = 500 h); nozzle counts grams; cuts count CFS cuts. Reset an item from the screen after doing the job.

## CFS and motion error codes (meanings partly reverse-engineered, unverified)

| Code | Meaning | First check |
|---|---|---|
| key831 | CFS RS-485 timeout | CFS cable |
| key835–838 | Extrusion blockage (by location) | PTFE path, hub, extruder |
| key839 | No filament at box | Spool, slot |
| key845 | Nozzle blocked | Clog / heat creep (`defects.md`) |
| key846 | Empty printing: box feeds slower than the extruder | Spool drag, tangled filament, PTFE wear |
| key847 | Filament tangled | Spool |
| key849–851, key863–865 | Retract failures | Extruder retract edits (DXC2: `k2tune drift`), cutter |
| key853 | Humidity sensor error | CFS sensor |
| key855, key856, key866 | Cutter | Cutter position (`CALIBRATE_CUT_POS`); DXC2: shorter cutter lever |
| key859 | Measuring wheel | CFS |
| key860 | Buffer | CFS buffer |
| key798–803 | Motor (servo) errors | Belts, binding |
| key712–721 | Belt tensioner | `BELT_TENSION` |
| key501, key504 | Bed mesh: large change of the hot bed | Bed carriage level (graphite beds), heat-soak |

### Belt tensioners (`belt_mdl mdlx` / `mdly`)

- `BELT_TENSION` (target 140 N) and the community `BELT_TENSION_v2` (default 35 N) only tighten: in `belt_mdl.py` `run_tension`, the loosening move is commented out, so a belt above the target is left as it is and the tensioner motor does not move. Lowering the target never loosens a belt.
- To loosen, move the slider with `BELT_MDL_MOVE MDL_NAME=mdlx POS=<n>` (absolute position, no limit checks in firmware). Use `k2tune belt`: live load cell readings and small clamped steps.
- The load cell is read only on request (`BELT_MDL_INFO`); the `tension` status field is 0 until then. It is calibrated at two points, 140 N and 160 N, so readings far below that are extrapolated.
- Read with motors off (`M84`) after moving the toolhead back and forth, as the stock routine does; otherwise the two belt spans are not equalised.
- The readings trade against each other as the toolhead moves (for example 138/143, later 143/137); their sum stays nearly constant, so compare sums or equalised readings.
- The slider is a fine adjustment: about 0.1-0.25 N per unit. A large reduction (for example 140 N to 35 N) needs the belts released mechanically first, then tightened up to the target.
- The slider position is a counter in the module's flash: no endstop, no homing. Position 0 is where the factory zeroed it, not a proven mechanical end.
- Never send a negative `POS` on its own: it is stored as 0xFFFFFFxx, and the next move after a flash re-read computes a huge distance and hits an undefined variable in `set_move`. `k2tune belt` "lower zero" runs `BELT_MDL_INFO`, `BELT_MDL_MOVE POS=-n`, `BELT_MDL_CALI DIR=0` as one script instead.
- `k2tune belt` counts the units each zero was lowered in `experiments/belt_zero.json` in your data folder: re-zeroing erases the old position in the module, so that file is the only way back towards the factory zero.
- Procedure that worked on the reference printer (140 N to 35 N): bring both sliders to their lowest position, release the belts with the two mechanical tension screws at the back (both fully closed, then opened 5-6 full turns each) until both read below the target, then `G28 X Y` and the community `BELT_TENSION_v2 TENSION=35`. The belts are coupled: tightening X raises the Y reading. Run the macro once; do not repeat it to chase the last 2 N, then balance by hand in `k2tune belt`. The toolhead moved much more smoothly by hand afterwards.
- After any belt change, run `CALIBRATE_CUT_POS`: the CFS cut position moves with the belts.
- Reading accuracy is about ±3–5 N: a reading taken right after a slider move is not valid (Y went 36.4 → 29.0 N just from moving the toolhead back and forth), and the readings also drift over the first minute after `M84`. Always move the toolhead back and forth twice, return it to the same spot, then read. Change both sliders by the same small step (±5) and do not chase differences below ~3 N.
- Never run `BELT_MDL_CALI` right after a Klipper restart without `BELT_MDL_INFO` first: it writes `idl_adc`/`full_adc` from memory (0xFFFFFFFF until loaded) and erases the factory load cell calibration. No command restores it. Write down your own factory values (`BELT_MDL_INFO` shows `idl_adc`) before experimenting.

Source: firmware 1.1.5.2 strings (`box_wrapper.so`, klippy extras); meanings are partly reverse-engineered.

## Firmware updates

An update replaces `printer.cfg` above the `SAVE_CONFIG` block (calibrations below it survive). Per the firmware's copy script (`etc/init.d` copy_config, 1.1.5.2; unverified on 1.1.5.1), `gcode_macro.cfg`, `box.cfg` and `printer_params.cfg` are only copied when missing, so edits there should survive; community reports say DXC2 edits were lost. Run `k2tune drift` after every update either way.

## Before every important print

- Wash the plate (dish soap + water). Do not touch the surface.
- Check CFS humidity (`printer_status` shows it). A rising value means the desiccant is spent, a membrane lost power, or the CFS seal leaks. Treat >40% RH as suspect (threshold unverified).
- The CFS keeps dry filament dry; it does not dry wet filament. A spool that sat open, or PETG/TPU/PA, goes through a dryer first (`materials.md`).

## CFS membrane dehumidifier (optional)

- Kits such as the chip45 M-3J1R use a Rosahl electrolytic membrane: it removes moisture electrically, with no desiccant to refresh. It needs constant USB-C power.
- It works only if the CFS is well sealed; check the gaskets if humidity climbs.
- Source: https://www.chip45.com/prod/m-3j1r-filament-storage-box-kit

## Upgrade-specific

Care notes for each upgrade live in `k2tune/upgrades.toml` and reach the agent through `my_printer`. Only the upgrades listed in your profile apply to you.

## K2 known problems

| Problem | Print symptom | Fix |
|---|---|---|
| Heat creep (PLA/PETG in closed warm chamber; ABS above ~54 °C chamber) | Under-extrusion growing mid-print, clicking, CFS retract failures | PLA/PETG: lid open, no chamber heating; ABS/ASA: chamber ≤ ~50 °C; clean hotend fan |
| Hotend clumping after part detaches | No extrusion, blob around hotend | Clean, check adhesion and first layer |
| Loose nozzle / hotend / X-rail screws | Layer compression, ringing | Tighten |
| Worn or sharply bent PTFE | CFS pauses, missed color changes | Replace; Creality recommends shorter rear tubes (30/40 cm) |
| Blocked waste chute | CFS errors | Clean |
| PLA snaps in the CFS hub (4-into-1) after days idle | First load after a long pause breaks the tip off inside the hub | The CFS MCU parks every slot just behind the hub sensor, in the curved feeder-to-hub path (Creality: "normal location"); no `[box]` key or macro changes that point, and `Tn_retrude` only sets the extruder pull at the cut. No G-code in `box_wrapper.so` and no RS-485 command in the community decode (github.com/gitstonelabs/creality-cfs-klipper `docs/protocol.md`) takes a length: retract ends on sensors, and `BOX_CTRL_CONNECTION_MOTOR_ACTION` only accepts OPEN/CLOSE/RUN/TIGHT. Moonraker's `box.T1.measuring_wheel` (mm; feed negative) refreshes every ~3 s during a purge but not during the CFS rewind (an 1839 mm rewind arrived as one jump), so a host script cannot stop it at a chosen length. `BOX_MEASURING_WHEEL ADDR=1 ACTION=GET` (ADDR is required) runs silently and only refreshes that value. Before a long pause, press the slot release and pull each spool back past its feeder; or after the pause, pull it out and snip the aged end before reloading |
| Stale strain-gauge Z | First layer uneven | Re-home, adjust Z offset |

## Z axis: shade bands every 8 mm

One faint shade band (no step) every 8 mm is one Z lead-screw revolution (`stepper_z rotation_distance` 8). A band every 4 mm points to two sources out of phase (two screws, or screw plus coupler) or the multi-start T8 thread or nut. A bed that no longer drops under its own weight with the motors off (`M84`) means Z friction has risen.

In order:
1. `M84`, move the bed by hand over its full travel. Catching every ~8 mm points to a screw or nut; uniformly heavy points to dirt and dry screws.
2. Clean both lead screws (`stepper_z`, `stepper_z1`) with IPA and a toothbrush or lint-free cloth.
3. A thin film of lead-screw grease (Creality's, or lithium/PTFE grease). Silicone spray is for rods and rails only.
4. Turn each screw by hand and watch the top end for runout; couplers tight; nut screws not over-tightened.
5. Drop test again: with motors off the bed should move freely.
6. Level the bed (`calibration.md` step 5) and reset the lubrication maintenance item.
7. Reprint `puck/band_box.stl`. On the reference printer the band stayed (fainter) after cleaning and greasing, so friction was not its only cause; screw runout and the couplers remain the next suspects.
