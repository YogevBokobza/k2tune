"""Build the new machine_start_gcode from the system K2 Plus preset; print a diff and save it."""
import difflib, json, sys

src = json.load(open(sys.argv[1], encoding="utf-8"))["machine_start_gcode"]
edits = [
    ("START_PRINT EXTRUDER_TEMP=[nozzle_temperature_initial_layer] BED_TEMP=[bed_temperature_initial_layer_single]\n",
     "START_PRINT EXTRUDER_TEMP=140 BED_TEMP=[bed_temperature_initial_layer_single]\n"
     "PURGE_CHECK\nBOX_GO_TO_EXTRUDE_POS\nM109 S[nozzle_temperature_initial_layer]\nBOX_NOZZLE_CLEAN\n"),
    ("M8200 O\nM204 S2000\nG1 Z3 F600\n", "M8200 O\nM204 S2000\nPURGE_LIFT\nG1 Z3 F600\n"),
    ("G1 X4\nG92 E0\n\n{else}", "G1 X4\nG92 E0\nPURGE_LIFT_END\n\n{else}"),
    ("M83\nG1 X150 Y-1 F30000\n", "M83\nPURGE_LIFT\nG1 X150 Y-1 F30000\n"),
    ("G1 Z1 F600\n{endif}", "G1 Z1 F600\nPURGE_LIFT_END\n{endif}"),
]
new = src
for old, rep in edits:
    n = new.count(old)
    assert n == 1, (n, old)
    new = new.replace(old, rep)
sys.stdout.reconfigure(encoding="utf-8")
print("".join(difflib.unified_diff(src.splitlines(True), new.splitlines(True), "system", "new", n=1)))
json.dump(new, open(sys.argv[2], "w", encoding="utf-8"))
