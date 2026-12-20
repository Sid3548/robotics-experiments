# Gripper CAD

Original third-party design: MakerWorld 2096467 / GrabCAD parallel-finger-robotic-gripper-1, originally STS3215. `src/gripper_mgn7c.3mf` is original source; `astra/` also contains an archive copy. Both embed “MakerWorld Exclusive License” and designer attribution. See [licensing notes](../docs/provenance.md).

`mg995/` contains eight STLs, verification renders/logs, and the detailed [assembly/design README](mg995/README.md). DS3218 is primary; MG995 uses a shim. Existing records report geometry checks, not physical print/fit validation. Keep the measurement checklist before printing.

`scripts/inspect.py` reads a supplied mesh with trimesh/numpy. `scripts/mg995/` builds/checks the redesign; absolute `src/unz/`, output, and temporary pickle paths need review. Extracted `src/unz/` is ignored. No CAD build/check was run during import.
