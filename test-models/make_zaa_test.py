# /// script
# requires-python = ">=3.11"
# dependencies = ["manifold3d", "numpy", "matplotlib"]
# ///
"""Generate the ZAA (Z anti-aliasing, Creality Print 7.3) test pieces, one per test case.

Run: uv run test-models/make_zaa_test.py    (writes test-models/zaa_A.stl .. zaa_D.stl)

Three ramps rising front to back at 5, 10 and 20 degrees, and a dome. Shallow slopes
show the most stair-stepping with flat layers, so they show the most gain from ZAA.
A tab at the front carries the case in raised text, so the parts stay identifiable
off the plate:

  A  MONO ZAA OFF    top surface monotonic,  ZAA off
  B  MONO ZAA ON     top surface monotonic,  ZAA on
  C  CONC ZAA OFF    top surface concentric, ZAA off
  D  CONC ZAA ON     top surface concentric, ZAA on

Sizes in mm, Z up.
"""
import math
from pathlib import Path

import numpy as np
from manifold3d import CrossSection, FillRule, Manifold
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath

BASE = (76, 32, 2.0)
TAB = 10  # label tab in front of the base
RAMP_W, GAP = 14, 1
ANGLES = (5, 10, 20)
DOME_R = 14
TEXT_H, TEXT_Z = 6.0, 0.6  # cap height, raised height (3 layers at 0.2)
CASES = {"A": "MONO ZAA OFF", "B": "MONO ZAA ON", "C": "CONC ZAA OFF", "D": "CONC ZAA ON"}


def box(x0, y0, z0, x1, y1, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def ramp(x0, angle):
    """Wedge on the base: flat at the front edge, rising toward the back."""
    rise = (BASE[1] - 2) * math.tan(math.radians(angle))
    z = BASE[2]
    pts = [(x, y, zz) for x in (x0, x0 + RAMP_W) for (y, zz) in ((1, z), (BASE[1] - 1, z), (BASE[1] - 1, z + rise))]
    return Manifold.hull_points(pts)


def dome(cx, cy):
    s = Manifold.sphere(DOME_R, 128).translate([cx, cy, BASE[2]])
    return s ^ box(cx - DOME_R, cy - DOME_R, BASE[2], cx + DOME_R, cy + DOME_R, BASE[2] + DOME_R)


def label(text):
    """Raised text centred on the tab."""
    path = TextPath((0, 0), text, size=TEXT_H, prop=FontProperties(family="DejaVu Sans", weight="bold"))
    cs = CrossSection([p.tolist() for p in path.to_polygons()], FillRule.EvenOdd)
    (x0, y0), (x1, y1) = cs.bounds()[:2], cs.bounds()[2:]
    cs = cs.translate([BASE[0] / 2 - (x0 + x1) / 2, -TAB / 2 - (y0 + y1) / 2])
    return Manifold.extrude(cs, TEXT_Z).translate([0, 0, BASE[2]])


def write_stl(manifold, path):
    mesh = manifold.to_mesh()
    v, t = np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts)
    tri = v[t]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    rec = np.zeros(len(t), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"] = n / np.linalg.norm(n, axis=1, keepdims=True)
    rec["v"] = tri
    with path.open("wb") as f:
        f.write(path.stem.encode().ljust(80, b"\0"))
        f.write(np.uint32(len(t)).tobytes())
        f.write(rec.tobytes())


body = box(0, -TAB, 0, *BASE)
for i, a in enumerate(ANGLES):
    body += ramp(1 + i * (RAMP_W + GAP), a)
body += dome(BASE[0] - DOME_R - 1, BASE[1] / 2)

for case, text in CASES.items():
    part = body + label(f"{case}  {text}")
    out = Path(__file__).with_name(f"zaa_{case}.stl")
    write_stl(part, out)
    print(f"{out} ({part.num_tri()} triangles, {part.bounding_box()})")
