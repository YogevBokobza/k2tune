# Test models

[עברית](README.he.md)

Prefer the slicer's own Calibration menu (`docs/calibration-guide.md`). These are for tests it does not have, or as a fallback.

| Model | Generator | Use |
|---|---|---|
| `vfa_bar_70x10x15.stl` | | Print at 2-3 outer-wall speeds to tell belt-tooth VFA (constant spacing) from a resonance (spacing scales with speed) |
| `cube_35.stl` | | Check that the minimum layer time does not slow the outer wall back into a VFA band |
| `overhang_wall.stl` | `make_overhang_wall.py` | A wall whose lines change speed mid-face, to look for gloss bands where the speed drops |
| `band_block_30x30x4.5.stl` | `make_band_block.py` | Multi-colour CFS check: one band per colour change |
| `zaa_A.stl` .. `zaa_D.stl` | `make_zaa_test.py` | Z anti-aliasing: 5/10/20 degree ramps, a dome, raised labels |
| `temp_tower_230_200.stl` | `make_temp_tower.py` | Fallback: cut from Creality Print's own tower |
| `mvs_test_20_45.stl` | `make_mvs_test.py` | Fallback: cut from Creality Print's own max-flowrate model |

`make_temp_tower.py` and `make_mvs_test.py` read the model from your Creality Print install; edit the `SRC` path at the top if yours differs.
