# Defect catalog

Z offset changes: see `calibration.md` (stock `START_PRINT` resets live offsets; "Z offset↑" = nozzle farther from bed).
`first_layer_flow_ratio` and other per-feature flow keys need Orca ≥ 2.3.2 with `set_other_flow_ratios = true`; they may be missing in Creality Print (unverified).

Columns: ranked causes; maintenance/mechanical checks (do these first when the defect is new); slicer fixes (OrcaSlicer / Creality Print keys, Klipper commands); Puck feature that shows it.

Sources: Ellis Print Tuning Guide troubleshooting, Orca wiki, Klipper docs, Simplify3D quality guide, Creality K2 Plus wiki.

| Defect | Ranked causes | Maintenance first | Slicer fix | Puck feature |
|---|---|---|---|---|
| Stringing / hairs | 1 wet filament 2 temp too high 3 PA too low 4 retraction short/slow 5 over-extrusion | Dry filament (check CFS humidity); clean nozzle; nozzle tight, no leak at threads | `nozzle_temperature`↓, `pressure_advance`, `retraction_length`/`retraction_speed`, `wipe`, `z_hop` ≤0.3, `reduce_crossing_wall` | Pins |
| Blobs / zits | 1 PA low 2 seam start/stop 3 over-extrusion 4 wet filament | Dry filament; partial clog check | `pressure_advance`, `seam_gap`, `wipe_on_loops`, scarf seam (`seam_slope_type`), `filament_flow_ratio` | Tower seam, tower corners |
| Pockmarks / pits | 1 random seam 2 wet filament 3 worn nozzle | Dry filament; replace nozzle (20 kg interval) | `seam_position` not random | Tower walls |
| Visible / bulging Z seam | 1 seam strategy 2 PA 3 seam gap 4 wall order | — | `seam_position` aligned/back, `seam_gap`, scarf seam, `staggered_inner_seams`, `wall_sequence` | Tower seam |
| Ringing / ghosting | 1 accel too high for shaper 2 stale input shaping 3 outer wall speed/accel 4 SCV high | Belts (run `BELT_TENSION`), loose nozzle/hotend screws, fans vibrating, printer on solid surface | Re-run `INPUTSHAPER`; `outer_wall_acceleration`↓; slicer jerk (`default_jerk`, `outer_wall_jerk`) ↓ (live SCV 10; tune with the Orca Cornering test, `calibration.md` step 7) | Tower notches |
| VFA (fine regular vertical lines) | 1 belt/pulley teeth 2 motor resonance band 3 rails/bearings. Reference printer: GT2 belt teeth, 1.97 mm spacing on X-direction walls, the same at 50 and 80 mm/s, gone at 120 (tooth frequency 60 Hz, above the 40–48 Hz frame modes) | Belt tension, clean pulleys/idlers, rail lube | `resonance_avoidance` band, move `outer_wall_speed` out of band (reference printer: 120). Check the speed the wall really ran at in the G-code: the minimum layer time can slow it back into the band on small parts; filament `cooling_slowdown_logic` consistent_surface keeps it | VFA bar at 3 speeds (`test-models/vfa_bar_70x10x15.stl`) |
| Wood grain / innie-outie | 1 extruder backlash or idler tension 2 filament diameter | Extruder idler tension (DXC2: rocker arm), gear wear | `wall_sequence` outer first may help | Tower walls |
| Elephant foot | 1 too much squish 2 bed too hot 3 first layer flow | Stale mesh/Z offset | Z offset↑ (baby-step), `elefant_foot_compensation`, bed temp↓, `first_layer_flow_ratio` | Slab edge |
| Warping / corner lift | 1 dirty plate 2 drafts / chamber (ABS/ASA) 3 fan too high 4 bed temp | Wash plate with dish soap + water; no finger oils; door closed for ABS | Brim, bed temp, `close_fan_the_first_x_layers`, chamber heat | Slab corners |
| Curling overhangs | 1 cooling / layer time 2 temp high 3 overhang speed | Part-cooling fan and duct clean | `overhang_fan_speed`, `slow_down_layer_time`, overhang speeds, temp↓ | Overhang fins, spire |
| Layer shift | 1 nozzle hits curled part 2 accel/speed too high 3 binding 4 motor/driver | Belts, pulley grub screws, rails; K2 servo error codes | `z_hop` 0.2–0.3, fix curling, `default_acceleration`/`travel_acceleration`↓ | Whole print |
| Under-extrusion | 1 over MVS 2 partial clog / heat creep 3 flow low 4 temp low 5 wet / tangled filament | Heat creep (lid open for PLA/PETG); CFS path and PTFE drag; extruder gears | `filament_max_volumetric_speed`↓, temp↑, `filament_flow_ratio` | Hole block top, thin walls |
| Under-extrusion worsening mid-print | Heat creep in warm chamber | PLA/PETG: lid open, no chamber heating; ABS/ASA: chamber ≤ ~50 °C; clean hotend fan | — | Tower (late layers) |
| Over-extrusion / rough top | 1 flow high 2 small areas (normal) | — | Flow calibration, `top_solid_infill_flow_ratio`, `only_one_wall_top`, `top_surface_speed`/`top_surface_acceleration`↓, ironing | Hole block top, spire |
| Gaps between walls and infill | 1 flow low 2 PA wrong 3 overlap 4 over MVS | Partial clog | Flow, PA, `infill_wall_overlap`, MVS | Hole block top |
| Perimeter separation | 1 outer line narrow vs layer height 2 flow low 3 temp low 4 speed | — | `outer_wall_line_width` ≥ nozzle, layer height ≤ ~50–60% of line width, flow, temp, `outer_wall_speed`↓ | Tower walls |
| Single light line / seam on a top surface, between features | 1 `monotonicline` top pattern seam (OrcaSlicer wiki) 2 nozzle drag on travel (check z-hop in G-code) | — | `top_surface_pattern` monotonicline→monotonic (no time cost), `top_surface_speed`↓, ironing | Slab top |
| Pillowing | 1 few top layers 2 sparse infill 3 top cooling 4 flow low | — | `top_shell_layers`, `sparse_infill_density`, fan, flow | Hole block top |
| Poor bridges | 1 cooling 2 bridge speed/flow 3 temp high | Fan duct | `bridge_speed`, `bridge_flow`, `overhang_fan_speed`, `adaptive_pressure_advance_bridges`, `thick_bridges` | Bridge |
| Banding / Z wobble | 1 fan speed changing per layer 2 layer height vs Z step 3 temp swings 4 infill whose amount per layer cycles with Z (gyroid on the reference printer: layer time 20–28 s every ~8 layers, shade bands on walls; gone with rectilinear; OrcaSlicer wiki rates each pattern's "layer time variability") 5 chamber fan cycling around its target 6 one faint shade band (no step) repeating every 8 mm = one Z lead-screw revolution (`rotation_distance` 8). Check: a 20 mm tall part shows two bands 8 mm apart (`puck/band_box.stl`) | Z lead screws clean/lubed, bed thermal cycling | Constant fan, layer height a multiple of 0.04 mm (K2 Plus Z full step), PID | Tower walls |
| Bad first layer | 1 Z offset 2 dirty plate 3 stale mesh 4 speed/temp | Wash plate; bed carriage level (graphite beds); mesh range | Z offset, `initial_layer_speed`/`initial_layer_acceleration`, bed temp, `first_layer_flow_ratio` | Slab underside |
| Layer compression (first layers squashed) | Z offset, loose nozzle/hotend screws, loose X-rail screws, bulging magnetic sheet | Tighten hotend/nozzle (FlowTech: 15 in-lb cold), X-rail screws | Z offset | Slab edge |
| Poor layer adhesion / weak | 1 temp low 2 too much cooling (ABS) 3 over MVS 4 layer height > 80% of nozzle | Dry filament; drafts | Temp↑, fan↓ for ABS/ASA, MVS, layer height | — |
| Small features droop / glossy blobs | Overheating, short layer time | Lid open for PLA | `slow_down_layer_time`, `fan_min_speed`, temp↓ | Spire |
| Holes too small / parts don't fit | Shrinkage, XY compensation | — | `xy_hole_compensation`, `xy_contour_compensation`, `filament_shrink` | Holes |

## Reading tips

- Ringing vs VFA: ringing echoes after a corner or notch and fades; VFA is evenly spaced along the whole wall.
- VFA source: print the same wall at two or three speeds and measure the spacing over many waves. Spacing that scales with speed = a fixed frequency (resonance); constant spacing = a fixed pitch (belt teeth 2.0 mm, rail balls, extruder steps). Count gaps, not marks: 10 marks span 9 gaps.
- Corner bulge = PA too low; corner gap/divot = PA too high.
- First layer: separate rounded lines with gaps = nozzle too high; rough ridges, plowed or glossy ridged lines, transparent thin spots = nozzle too low. These look alike in photos. On the reference printer (Glacier plate) ridged lines turned out to be too LOW (Z offset -0.02 made it worse, +0.04 better). Test one step in each direction live before committing.
- Hairs plus pockmarks together point to wet filament, not retraction.
- Problems that appear only at speed point to MVS or acceleration, not flow ratio.
