# Knowledge base

[עברית](README.he.md)

What the agent reads before diagnosing a print (`read_knowledge` tool, or the files directly). The agent reads the English versions; each file also has a Hebrew translation. "Unverified" marks gaps to confirm on a real printer. "Reference printer" marks a value measured on the K2 Plus this project was built on; your printer may differ.

| File | Use it to |
|---|---|
| [`defects.md`](defects.md) | Map a visible defect to maintenance checks first, then slicer settings |
| [`maintenance.md`](maintenance.md) | Decide whether a defect is a maintenance problem; schedule, belts, CFS, Z axis |
| [`calibration.md`](calibration.md) | Pick the next calibration print and the setting it changes |
| [`materials.md`](materials.md) | Starting temperatures, plate and chamber choices, flow limits |

Upgrade-specific care (DXC2, FlowTech, R3men, Glacier and others) is in `k2tune/upgrades.toml`; `my_printer` returns only the notes for the upgrades in the user's profile.

## Diagnosis rule

1. Check config drift: `drift_report` from the `printer_status` tool, or `k2tune drift` in a shell. A FAIL is a config problem; fix it before touching settings.
2. If the defect is new, the slicer presets are unchanged, and the filament printed fine before: rank maintenance causes first (`maintenance.md`).
3. Only then change slicer settings, one group at a time, and log the change.
