"""Overhang wall for the smooth-speed test (smooth_speed_discontinuity_area).

A 40 mm wide block. The middle 20 mm of the front face flares outward on a concave arc from vertical to
60 deg; the outer 8 mm on each side stay vertical, with a sharp 1 mm blend between. Each front-wall line
therefore changes speed in the middle of a flat face (full speed -> overhang speed -> full speed), not at a
corner, which is where the gloss bands of H2S owners appear and where smooth_speed_discontinuity_area acts.

Usage: py -3.12 -I test-models/make_overhang_wall.py
"""
import math
from collections import Counter
from pathlib import Path

W, H = 40.0, 22.0          # width (X), height (Z)
FOOT_Y, FOOT_Z = 8.0, 3.0  # vertical front face below the flare
R, MAX_DEG = 15.0, 60.0    # arc radius, overhang angle at the top of the arc
EDGE, BLEND = 8.0, 1.0     # vertical strip at each side, sharp 1 mm blend into the flare

z_end = FOOT_Z + R * math.sin(math.radians(MAX_DEG))
zs = [0.0] + [FOOT_Z + (z_end - FOOT_Z) * i / 26 for i in range(27)] + [H]
xs = sorted({W * i / 40 for i in range(41)} | {x for k in range(11) for x in (EDGE + BLEND * k / 10, W - EDGE - BLEND * k / 10)})


def flare(z):
    dz = min(max(z - FOOT_Z, 0.0), z_end - FOOT_Z)
    return R - math.sqrt(R * R - dz * dz)


def weight(x):
    t = min(max((min(x, W - x) - EDGE) / BLEND, 0.0), 1.0)
    return t * t * (3 - 2 * t)  # smoothstep


def front(i, j):
    return (xs[i], FOOT_Y + weight(xs[i]) * flare(zs[j]), zs[j])


tris = []
nx, nz = len(xs), len(zs)
for i in range(nx - 1):
    for j in range(nz - 1):
        A, B, C, D = front(i, j), front(i + 1, j), front(i + 1, j + 1), front(i, j + 1)
        tris += [(A, C, B), (A, D, C)]                                   # front
        e, f, g, h = (xs[i], 0, zs[j]), (xs[i + 1], 0, zs[j]), (xs[i + 1], 0, zs[j + 1]), (xs[i], 0, zs[j + 1])
        tris += [(e, f, g), (e, g, h)]                                   # back
    E, F = (xs[i], 0, 0), (xs[i + 1], 0, 0)
    tris += [(E, front(i + 1, 0), F), (E, front(i, 0), front(i + 1, 0))]                # bottom
    Hh, G = (xs[i], 0, H), (xs[i + 1], 0, H)
    tris += [(Hh, G, front(i + 1, nz - 1)), (Hh, front(i + 1, nz - 1), front(i, nz - 1))]  # top
for j in range(nz - 1):
    p, q, r, s = (0, 0, zs[j]), front(0, j), front(0, j + 1), (0, 0, zs[j + 1])
    tris += [(p, r, q), (p, s, r)]                                       # cap x=0
    p, q, r, s = (W, 0, zs[j]), front(nx - 1, j), front(nx - 1, j + 1), (W, 0, zs[j + 1])
    tris += [(p, q, r), (p, r, s)]                                       # cap x=W

# watertight: every edge shared by exactly two triangles (no T-junctions); outward winding: positive volume
edges = Counter(frozenset(e) for t in tris for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])))
assert all(n == 2 for n in edges.values()), "open edges"
vol = sum(a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0])
          + a[2] * (b[0] * c[1] - b[1] * c[0]) for a, b, c in tris) / 6
assert vol > W * FOOT_Y * H, vol

lines = ["solid overhang_wall"]
for t in tris:
    lines += ["  facet normal 0 0 0", "    outer loop"]
    lines += [f"      vertex {x:.4f} {y:.4f} {z:.4f}" for x, y, z in t]
    lines += ["    endloop", "  endfacet"]
lines.append("endsolid overhang_wall")
Path(__file__).with_name("overhang_wall.stl").write_text("\n".join(lines) + "\n")
print(f"{W} x {FOOT_Y + flare(H):.1f} x {H} mm, {vol / 1000:.1f} cm3, {len(tris)} triangles, flare to {MAX_DEG} deg at z {z_end:.1f}")
