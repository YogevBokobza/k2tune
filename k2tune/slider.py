"""Speed <-> quality slider: five process overlays, written as new process presets (roadmap 6).

Stop 2 "Quality" is the default: visibly clean outer surfaces while the hidden features stay fast.
Speeds above the filament's max volumetric speed are capped by the slicer itself, per filament.
Visible-surface accelerations (outer wall, top surface) stay at or below ~3000 on stops 1-2: Klipper suggests
max_accel ~3200 for the X shaper (ei 41.6 Hz); above it input shaping rounds corners. Stops 3-5 trade that smoothing
for speed on purpose.
Layer heights are multiples of the K2 Plus Z full step (0.04 mm: rotation_distance 8, 200 steps) and span the
0.4 nozzle's range: 0.12 fine end, 0.32 = 80% of nozzle (Prusa KB) and Creality Print's K2 Plus max_layer_height.
Fast/Draft widen lines (thick layers need squish) and lean on the FlowTech CHT's melt capacity (~34 mm3/s PLA).
OrcaSlicer's K2 Plus machine preset caps max_layer_height at 0.30, so Draft needs that raised there.
Values are a starting proposal for the K2 Plus 0.4 nozzle (research note, section speed/quality); the Puck checks them.
"""
STOPS = {
    1: ("Q1 Fine 0.12mm", {
        "layer_height": "0.12", "wall_loops": "3", "wall_sequence": "inner-outer-inner wall", "wall_generator": "arachne",
        "seam_position": "back", "seam_slope_type": "external", "ironing_type": "top",
        "outer_wall_speed": "60", "inner_wall_speed": "150", "sparse_infill_speed": "200",
        "internal_solid_infill_speed": "150", "top_surface_speed": "80",
        "outer_wall_acceleration": "2000", "inner_wall_acceleration": "4000", "top_surface_acceleration": "2000",
        "default_acceleration": "5000"}),
    2: ("Q2 Quality 0.16mm", {
        "layer_height": "0.16", "wall_loops": "3", "wall_sequence": "inner-outer-inner wall", "wall_generator": "arachne",
        "seam_position": "aligned", "seam_slope_type": "external", "ironing_type": "no ironing",
        "outer_wall_speed": "120", "inner_wall_speed": "250", "sparse_infill_speed": "300",
        "internal_solid_infill_speed": "220", "top_surface_speed": "120",
        "outer_wall_acceleration": "3000", "inner_wall_acceleration": "8000", "top_surface_acceleration": "3000",
        "default_acceleration": "8000"}),
    3: ("Q3 Standard 0.20mm", {
        "layer_height": "0.2", "wall_sequence": "inner wall/outer wall", "wall_generator": "arachne",
        "seam_position": "aligned", "seam_slope_type": "none", "ironing_type": "no ironing",
        "outer_wall_speed": "200", "inner_wall_speed": "300", "sparse_infill_speed": "400",
        "internal_solid_infill_speed": "280", "top_surface_speed": "200",
        "outer_wall_acceleration": "6000", "inner_wall_acceleration": "10000", "top_surface_acceleration": "5000",
        "default_acceleration": "12000"}),
    4: ("Q4 Fast 0.28mm", {
        "layer_height": "0.28", "outer_wall_line_width": "0.45", "inner_wall_line_width": "0.45",
        "sparse_infill_line_width": "0.45", "internal_solid_infill_line_width": "0.45", "wall_sequence": "inner wall/outer wall", "wall_generator": "classic",
        "seam_position": "nearest", "seam_slope_type": "none", "ironing_type": "no ironing",
        "outer_wall_speed": "250", "inner_wall_speed": "350", "sparse_infill_speed": "450",
        "internal_solid_infill_speed": "300", "top_surface_speed": "250",
        "outer_wall_acceleration": "10000", "inner_wall_acceleration": "15000", "top_surface_acceleration": "8000",
        "default_acceleration": "15000"}),
    5: ("Q5 Draft 0.32mm", {
        "layer_height": "0.32", "outer_wall_line_width": "0.5", "inner_wall_line_width": "0.5",
        "sparse_infill_line_width": "0.5", "internal_solid_infill_line_width": "0.5", "wall_sequence": "inner wall/outer wall", "wall_generator": "classic",
        "seam_position": "nearest", "seam_slope_type": "none", "ironing_type": "no ironing",
        "outer_wall_speed": "300", "inner_wall_speed": "400", "sparse_infill_speed": "500",
        "internal_solid_infill_speed": "300", "top_surface_speed": "250",
        "outer_wall_acceleration": "12000", "inner_wall_acceleration": "20000", "top_surface_acceleration": "10000",
        "default_acceleration": "20000"}),
}
DEFAULT_STOP = 2


def make(slicer, base_process, stops=(DEFAULT_STOP,)):
    """Write one process preset per stop on top of `base_process`. Returns {stop: (new name, skipped keys)}.

    Keys no preset of this slicer sets are skipped: this slicer version doesn't know them.
    """
    if unknown := set(stops) - set(STOPS):
        raise ValueError(f"unknown slider stops {sorted(unknown)}; use 1-5")
    effective = slicer.resolve("process", base_process)
    known = effective.keys() | slicer.known_keys("process")
    out = {}
    for stop in stops:
        tag, overlay = STOPS[stop]
        changes = {k: v for k, v in overlay.items() if k in known}
        if "wall_loops" in changes and "wall_loops" in effective:  # inner-outer-inner needs 3 walls; never remove walls the user chose
            changes["wall_loops"] = str(max(int(effective["wall_loops"]), int(changes["wall_loops"])))
        out[stop] = (slicer.write_version("process", base_process, changes, tag=tag), sorted(set(overlay) - set(changes)))
    return out
