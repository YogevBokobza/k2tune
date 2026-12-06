# Printer-side add-ons (optional)

[עברית](README.he.md)

Klipper macros used on the reference printer. Read each file before installing it: they run on your printer.

| File | What it does | Install |
|---|---|---|
| `start_print_v2.cfg` | Creality's `START_PRINT` order plus a `Z_TILT_ADJUST` on the hot bed before the final `G28 Z`, defaults for missing parameters and `M221 S100`. Skips its own homing when the slicer's auto calibration already ran. | Copy to `config/custom/`, add `[include start_print_v2.cfg]` to `custom/main.cfg`, `FIRMWARE_RESTART`, then call `START_PRINT_V2` instead of `START_PRINT` in the slicer start G-code. |
| `purge_check.cfg` | Probes the purge spot with the strain gauge at 140 C. A leftover purge line is measured and the new one is printed on top of it; above the limit the print stops. | See the header of the file. |
| `build_start_gcode.py` | Builds the slicer start G-code for the purge check from Creality's system K2 Plus machine preset and prints the diff. | `python build_start_gcode.py "<system preset json>" out.json` |

After installing, add `start_print_v2` and `purge_check` to your upgrades (`k2tune init`) so `k2tune drift` warns when a firmware update drops the include.
