"""Cut Creality Print's temperature tower to a start/end range, the way the app's Calibration menu does.

The app's tower (resources/calib/temperature_tower/temperature_tower.stl) is 37 blocks of 10 mm,
labelled 350 C at the bottom down to 170 C at the top. For start S and end E (S > E, step 5) the app
keeps the blocks S..E: from z = (350 - S) / 5 * 10 to z = ((350 - E) / 5 + 1) * 10.
The temperature per block is set in the slicer project with layer G-code (M104 at each block start).

Usage (trimesh[easy] fails to build lxml on Windows, so list the parts):
  uv run --no-project --python 3.12 --with trimesh --with numpy --with scipy --with shapely \
    --with mapbox-earcut --with networkx --with rtree python -I test-models/make_temp_tower.py 230 200
Writes test-models/temp_tower_<S>_<E>.stl.
"""
import sys
from pathlib import Path

import numpy as np
import trimesh

SRC = Path(r"C:\Program Files\Creality\Creality Print 7.2\resources\calib\temperature_tower\temperature_tower.stl")
start, end = int(sys.argv[1]), int(sys.argv[2])
z0 = (350 - start) / 5 * 10 + 1e-4
z1 = ((350 - end) / 5 + 1) * 10 + 1e-4

m = trimesh.load_mesh(SRC)
m = m.slice_plane([0, 0, z1], [0, 0, -1], cap=True)
m = m.slice_plane([0, 0, z0], [0, 0, 1], cap=True)
m.apply_translation([0, 0, -m.bounds[0][2]])
out = Path(__file__).with_name(f"temp_tower_{start}_{end}.stl")
m.export(out)
print(out, "watertight", m.is_watertight, "bounds", np.round(m.bounds, 3).tolist(), "volume mm3", round(m.volume, 1))
