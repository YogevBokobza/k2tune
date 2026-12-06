"""30 x 30 x 4.5 mm block for the multi-colour check: three 1.5 mm colour bands set by layer tool changes.

Usage: py -3.12 -I test-models/make_band_block.py
"""
from pathlib import Path

X, Y, Z = 30.0, 30.0, 4.5
v = [(x, y, z) for z in (0, Z) for y in (0, Y) for x in (0, X)]
# two triangles per face, outward normals
faces = [(0, 2, 1), (1, 2, 3), (4, 5, 6), (5, 7, 6), (0, 1, 4), (1, 5, 4),
         (2, 6, 3), (3, 6, 7), (0, 4, 2), (2, 4, 6), (1, 3, 5), (3, 7, 5)]

lines = ["solid band_block"]
for a, b, c in faces:
    lines += ["  facet normal 0 0 0", "    outer loop"]
    lines += [f"      vertex {v[i][0]} {v[i][1]} {v[i][2]}" for i in (a, b, c)]
    lines += ["    endloop", "  endfacet"]
lines.append("endsolid band_block")
Path(__file__).with_name("band_block_30x30x4.5.stl").write_text("\n".join(lines) + "\n")
