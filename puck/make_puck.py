# /// script
# requires-python = ">=3.11"
# dependencies = ["manifold3d", "numpy"]
# ///
"""Generate the k2tune diagnostic Puck: one small print whose features each point at one or two settings.

Run: uv run puck/make_puck.py    (writes puck/puck.stl)
Feature map and how to read it: puck/README.md. All sizes in mm, Z up, origin at the front-left slab corner.
"""
import math
from pathlib import Path

import numpy as np
from manifold3d import Manifold, OpType

SLAB = (62, 50, 1.0)


def box(x0, y0, z0, x1, y1, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def cyl(x, y, z0, h, r0, r1=None, segments=48):
    return Manifold.cylinder(h, r0, r0 if r1 is None else r1, segments).translate([x, y, z0])


def tower():
    """Hollow 25x25 tower, sharp corners. Notches: 1 on the front face (X moves), 2 on the right face (Y moves)."""
    t = box(3, 22, 0, 28, 47, 16) - box(4.6, 23.6, 1.0, 26.4, 45.4, 17)
    notch = lambda x0, y0, x1, y1: box(x0, y0, 3, x1, y1, 17)
    return t - notch(8, 21.9, 9, 22.6) - notch(27.4, 30, 28.1, 31) - notch(27.4, 33, 28.1, 34)


def overhang_fins():
    """Four fins whose undersides overhang 45/55/65/75 degrees from vertical toward the front."""
    fins = []
    for i, angle in enumerate((45, 55, 65, 75)):
        x0 = 32 + i * 6.5
        x1 = x0 + 5
        z0 = 8 - 5 / math.tan(math.radians(angle))  # underside rises 5 mm out over (8 - z0) mm of height
        tri = [(x, y, z) for x in (x0, x1) for (y, z) in ((46, z0), (41, 8), (46, 8))]
        fins += [box(x0, 46, 0, x1, 48, 8), Manifold.hull_points(tri)]
    return fins


def bridge():
    """18 mm unsupported span between two pillars."""
    return [box(32, 28, 0, 35, 34, 8), box(53, 28, 0, 56, 34, 8), box(35, 28, 7, 53, 34, 8)]


CLEARANCE = 0.1  # a well-tuned printer gives a light sliding fit at this clearance


def holes():
    """Through holes: 6 mm hex (fit a 6 mm Allen key) and 5 mm round (fit a 5 mm drill), plus CLEARANCE."""
    hex_r = (6.0 + CLEARANCE) / 2 / math.cos(math.radians(30))  # across-flats 6.1
    return [cyl(9, 10, -1, 7, hex_r, segments=6), cyl(21, 10, -1, 7, (5.0 + CLEARANCE) / 2)]


def thin_walls():
    """0.6 / 0.8 / 1.0 mm walls: gap fill, Arachne vs classic, minimum feature."""
    return [box(x, 12, 0, x + w, 22, 9) for x, w in ((30.5, 0.6), (33, 0.8), (35.8, 1.0))]


def puck():
    parts = [box(0, 0, 0, *SLAB), tower(), box(3, 4, 0, 27, 16, 5), *overhang_fins(), *bridge(), *thin_walls(),
             cyl(40, 6, 0, 13, 1.5), cyl(58, 6, 0, 13, 1.5),  # stringing pins, 18 mm apart
             cyl(48, 18, 0, 24, 3.5, 0.2)]  # spire: its top 8 mm print alone, so min layer time kicks in
    return Manifold.batch_boolean(parts, OpType.Add) - Manifold.batch_boolean(holes(), OpType.Add)


def write_stl(manifold, path):
    mesh = manifold.to_mesh()
    verts = np.asarray(mesh.vert_properties)[:, :3].astype(np.float32)
    tris = verts[np.asarray(mesh.tri_verts)]
    normals = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    normals /= np.linalg.norm(normals, axis=1, keepdims=True) + 1e-12
    rec = np.zeros(len(tris), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = normals, tris
    with open(path, "wb") as f:
        f.write(b"k2tune diagnostic puck".ljust(80, b" "))
        f.write(np.uint32(len(tris)).tobytes())
        f.write(rec.tobytes())


if __name__ == "__main__":
    p = puck()
    assert p.status().name == "NoError", p.status()
    assert len(p.decompose()) == 1, "floating part: every feature must touch the slab"
    out = Path(__file__).with_name("puck.stl")
    write_stl(p, out)
    vol = p.volume() / 1000  # cm3
    print(f"wrote {out}: {p.num_tri()} triangles, solid volume {vol:.1f} cm3 (~{vol * 1.24:.0f} g PLA if 100% infill)")
