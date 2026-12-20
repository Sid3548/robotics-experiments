# Robotics experiments

Sid's personal robotics research: grip-force selection, a language-model reasoning layer for grasping, and ESP32-based hardware control. The research proposal is in the top-level **Abstract - Physical Intuition for Robotic Grasping (2026-10-31)** PDF/DOCX. Simulation scores below are recorded results, not newly reproduced measurements.

Current hardware code: [`esp32-bridge/`](esp32-bridge/README.md). The ESP32 handles ultrasound telemetry and servo limits; `host.py` and `grab.py` run on the laptop. Neither implements the proposed LLM reasoning layer. `servo180/` is superseded. Older sketches may attach the servo during boot.

## Timeline

Dates come from folder/document names or the telemetry filename; unrecorded dates remain TBD. Commands run inside the named folder and are reference instructions only: nothing was executed during this documentation import.

| Folder / record | Date | What | Status | Key result | How to run |
|---|---|---|---|---|---|
| `01 Grip force sim (2026-10-30)` | 2026-10-30 | Fixed vs property-aware grip | Recorded simulation | Fixed 10 N drops the weight; property-aware 32.70 N lifts it 9.3 cm. Sponge squash 8.7 vs 0.8 mm. Source: `results.txt`. | Existing `README.txt`: venv, install mujoco/numpy, `python grip.py` |
| `02 Reasoning layer vs vision-only (2026-10-30)` | 2026-10-30 | Name/size property inference + MuJoCo | Recorded synthetic benchmark | 4,680 rows / 13 arms. Clean: size 49.4%, material 51.1%, cached GPT 76.9%, oracle 99.4%. | Existing `README.md`; `python3 run_all.py` needs downloads and may call remote inference |
| Abstract PDF/DOCX | 2026-10-31 | General intuition layer proposal | Draft proposal | Future state/environment tests proposed; no new physical results established here. | Open documents |
| `02b Exp02 rerun (2026-11-02)` | 2026-11-02 | Exp02 rerun, including MLX arm | Recorded rerun; stale verification record | `results.csv`: 5,040 rows / 14 arms; cached GPT 72.8% clean. `verification.txt` still says 4,680 / 13. | Existing README; reproduction cautions below |
| `Gripper rig order (2026-11-07)` | 2026-11-07 | Parts shopping research | Historical log; purchase status TBD | Requested order list saved; no completed purchase evidence. | Read `sol_order.log`; historical prices not rechecked |
| `Paper stack model check (2026-11-07)` | 2026-11-07 | Saved language/vision/action probes | Exploratory outputs | `pc/vla_result.json`: mean 0.23 s; raw actions with dummy state, no physical success metric. | See folder README; paths/environment require review |
| `Experiment 1 — Baseline (2026-11-08).md/.txt` | 2026-11-08 | Image classifier → class priors → force rule | Planning record | “Nothing built yet” in this dated note; image dataset and property table undecided. | Read planning note; no runner |
| `Squeeze rig (2026-11-14)` | 2026-11-14 | Servo and signal diagnostics | Historical firmware | GPIO18 / 50 Hz sketches; measured force results TBD. | Folder README; ESP32Servo required |
| Load-cell placement SVG | TBD | Load-cell mounting diagram | Design note | Diagram specifies 1 kg cell → HX711 → ESP32; acquisition/calibration code TBD. | Open top-level SVG |
| `gripper_center` | TBD | Horn-centering sketch | Historical utility | Commands 1500 µs immediately at boot; no physical fit claim. | Folder README; Arduino + ESP32Servo |
| `gripper-cad` | TBD | Original 3MF + DS3218/MG995 redesign | Geometry checked in existing logs; not test-printed/fitted | Existing README reports 19.45 mm/rack, 92.9° total ideal stroke; pad gap unknown. | Read `mg995/README.md`; build/verify have machine-specific paths |
| `servo180` | TBD | Direct servo pulse/angle sketch | Superseded by esp32-bridge | Immediate 90° command at boot; no speed ramp. | Historical sketch only; see folder README |
| `esp32-bridge` | 2026-12-20 telemetry | Current safe-servo firmware + laptop behavior | Current source; calibration remains hardware-specific | CSV has 595 samples over timestamps 0.329–30.027 s; distance log is not force/grasp validation. | Folder README; upload firmware, then `python3 host.py --port <PORT>` |

## Hardware inventory and wiring

| Part / connection | File evidence / status |
|---|---|
| ESP32-S3 DevKitC-1 N8R8 | Requested inventory. Firmware confirms ESP32-S3 DevKitC only; exact DevKitC-1/N8R8 variant TBD in files. |
| Servo signal | GPIO18, confirmed by current firmware. DS3218 separate 6.1 V supply + common GND recorded in older `servo_test.ino`; current installed servo/supply TBD. |
| HC-SR04 Trig | GPIO4, confirmed by current firmware. |
| HC-SR04 Echo | GPIO5 via 1 kΩ / 2 kΩ divider; current firmware states 5 V echo. |
| UART CP2102 | Requested current setup; older order log prefers CP2102 on a WROOM board. Current S3 bridge chip TBD in files. |
| Upload | Owner-requested procedure: 115200 upload speed, hold BOOT. Source confirms 115200 serial baud; upload speed/BOOT sequence not independently recorded in files. |
| Load-cell force sensing | SVG specifies 1 kg cell, HX711, mounting gap 1–2 mm. ESP32 pin assignments/calibration TBD. |

Safety: current firmware leaves servo unattached at boot; hard speed cap **30°/s** (default 20°/s). **ARM only at a known physical angle** inside calibrated limits. Saved JSON and firmware position are commanded positions, not encoder feedback. `grab.py` uses 5°/s and automatically arms from saved position. Check that position physically before use. See [hardware notes](docs/hardware.md).

## Reproduction, exclusions, and provenance

Small CSV/JSON/PNG/Markdown/Python/Arduino/STL artifacts are retained. `.gitignore` excludes model directories/checkpoints (including `.bin` weights), HF and LLM caches, Python environments/bytecode, build/toolchain files, Arduino CLI binaries, `.DS_Store`, environment files, and extracted `gripper-cad/src/unz/`. Existing files above **50,000,000 bytes** all fall under ignore rules. Git patterns cannot enforce size for future files; apply the staged-blob gate in [local import](docs/local-import.md).

For a later authorized model re-download, use each experiment's pinned `models.json`, `download_inventory.json`, `requirements.txt`, and existing README. [Reproduction notes](docs/reproduction.md) describe a download-only recipe and cache/provenance limits. **No network or experiment/hardware runs occurred during this import.** Full runners overwrite results and can invoke remote inference.

Original gripper archives embed **MakerWorld Exclusive License** and designer attribution. Modified STLs remain derived from that geometry; do not assume permissive redistribution rights. No blanket project license was added. See [provenance](docs/provenance.md) and [scan/import audit](docs/import-audit.md).

Local Git initialization is blocked by this session's read-only `.git` policy. Documentation and ignore rules are prepared; actual local staging/commit remain pending. Audit staging uses temporary metadata only; it does not change the enclosing home-directory repository.
