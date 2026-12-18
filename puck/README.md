# Diagnostic Puck

[עברית](README.he.md)

One small print (62 × 50 mm, 24 mm tall at the spire, < 10 g even at 100% infill) whose features each point at one or two settings.
Regenerate with `uv run puck/make_puck.py` (writes `puck.stl`).

![The Puck printed in Creat3D PLA+](photo.jpg)

Budget: about 10 g and 20 minutes.

## How to print it

- Use the exact process and filament preset you want to judge. Don't add ironing, brim or supports.
- Orientation: as exported. The front face is the long slab edge at Y=0 (holes and pins side).
- One color, CFS slot as usual.
- After printing, photograph: top view, front-left, back-right, and underside. Side light shows surface defects best.

## Feature map

"Primary" is what to change first; "then" is the next suspect. Full ranked causes are in `knowledge/defects.md`.

| Feature | Where | Shows | Primary | Then |
|---|---|---|---|---|
| Slab underside | Bottom | First-layer squish | Z offset | Plate cleanliness, bed temp |
| Slab edge and corners | Perimeter of the 62 × 50 base | Elephant foot, warping, corner lift | `elefant_foot_compensation`; plate cleaning for lift | Bed temp |
| Hole block top | 24 × 12 flat top, front-left | Flow, pillowing, rough top | `filament_flow_ratio` | `top_shell_layers` |
| Holes | 6 mm hex and 5 mm round through holes, 0.1 mm clearance | XY hole accuracy. Pass: 6 mm Allen key and 5 mm drill slide in with light force. Needs force: holes undersized. Loose: oversized. | `xy_hole_compensation` | `filament_shrink` |
| Tower walls | 25 × 25 hollow tower, 16 mm tall | Surface quality, VFA, banding, wood grain | Outer wall speed/accel | `resonance_avoidance`; mechanics if irregular |
| Tower corners | 4 sharp vertical corners | Bulge = PA too low; gap/divot = PA too high | `pressure_advance` | — |
| Tower seam | Corner the slicer picks | Seam visibility, zits | `seam_position` | `seam_gap` / scarf seam |
| Tower notches | 1 notch on the front face (X moves), 2 on the right face (Y moves) | Ringing echoes after each notch, per axis | Input shaping (re-run `INPUTSHAPER`) | `outer_wall_acceleration` |
| Overhang fins | 4 fins at the back: 45°, 55°, 65°, 75° from vertical (left to right) | Highest clean overhang angle, curling | `overhang_fan_speed` | Overhang speeds |
| Bridge | 18 mm span between two pillars, right-middle | Sag, strand separation | `bridge_flow` | `bridge_speed` |
| Pins | Two 3 mm pins 18 mm apart, front-right | Stringing, hairs (also between pins and spire) | Retraction | Temperature; dry the filament if hairs plus pockmarks |
| Spire | Cone 7 mm → point, 24 mm tall; top 8 mm prints alone | Overheating of small layers, droop, gloss | `slow_down_layer_time` | Fan, temperature |
| Thin walls | 0.6 / 0.8 / 1.0 mm walls, middle | Gap fill, minimum wall | `wall_generator` | Line widths |

## Limits

- Ringing on a 25 mm tower is weaker than on a large part. If the notches look clean but big parts ring, print Orca's ringing tower.
- Warping shows only mildly on a part this size; large ABS/ASA parts need their own check.
- Layer shifts show only by chance.

## Validation prints

Printed more than ten times on the reference printer (K2 Plus) while tuning eSUN PLA+ and Creat3D PLA+. It found the PA, hole-compensation, top-surface and stringing problems listed in `docs/reference-printer.md`. Add your own results in a pull request.

Other models here: `band_box.stl` (60 × 60 mm box, 12 mm tall, for shade bands; gyroid vs rectilinear infill, the 8 mm Z band) and `seam_cylinder.stl` (30 mm across, 20 mm tall; seam and Z bands).
