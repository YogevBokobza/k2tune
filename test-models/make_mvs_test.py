"""Cut Creality Print's max-volumetric-speed test to a start/end flow range, the way the app's Calibration menu does.

The app keeps the lower (end - start + 1) / step mm of resources/calib/volumetric_speed/Max_volumetric_speed.stl
(180 x 100 x 280 mm) and prints it in vase mode with 0.32 mm layers and 0.7 mm lines, flow = start + step * z.
The flow ramp itself is set in the slicer project (outer wall speed for the start flow, then M220 per layer).
Prefer the slicer's own Calibration > Max flowrate test; this script is a fallback.

Usage (trimesh[easy] fails to build lxml on Windows, so list the parts):
  uv run --no-project --python 3.12 --with trimesh --with numpy --with scipy --with shapely \
    --with mapbox-earcut --with networkx --with rtree python -I test-models/make_mvs_test.py 20 45 0.5
Writes test-models/mvs_test_<start>_<end>.stl.
"""
import sys
from pathlib import Path

import numpy as np
import trimesh

SRC = Path(r"C:\Program Files\Creality\Creality Print 7.2\resources\calib\volumetric_speed\Max_volumetric_speed.stl")
start, end, step = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3])
height = (end - start + 1) / step

m = trimesh.load_mesh(SRC)
m.apply_translation(-m.bounds[0])
m = m.slice_plane([0, 0, height], [0, 0, -1], cap=True)
m.merge_vertices()
m.fill_holes()
out = Path(__file__).with_name(f"mvs_test_{start:g}_{end:g}.stl")
m.export(out)
print(out, "watertight", m.is_watertight, "bounds", np.round(m.bounds, 3).tolist())
