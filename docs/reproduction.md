# Reproduction and excluded model artifacts

This import did not install dependencies, download files, run experiments, or operate hardware. The following commands are reference recipes for later authorized work. Existing scripts can overwrite saved results; preserve records before reproducing under separate authorization.

## Grip-force simulation

In `01 Grip force sim (2026-10-30)`, existing `README.txt` specifies a `.venv`, `mujoco`, `numpy`, and `grip.py`. Versions are not pinned there: TBD.

## Exp02 and rerun

Both existing READMEs document `python3 run_all.py`, exact dependency versions in `requirements.txt`, and pinned checkpoint metadata in `models.json`. The runner creates/reuses `.venv`, installs dependencies, downloads model artifacts, launches inference, simulates, and writes reports. The multiplier arm can invoke remote Codex inference. A full run is not an offline read-only check. Even `--phase report` enters bootstrap and writes reports.

Later download-only reference, from either experiment directory after separately preparing its dependencies:

```python
import json
from pathlib import Path
from huggingface_hub import snapshot_download

for spec in json.loads(Path('models.json').read_text()):
    if spec.get('kind') == 'sol_multiplier':
        continue  # service alias, not a downloadable checkpoint
    destination = Path('models') / spec['repo'].replace('/', '--') / spec['revision']
    snapshot_download(repo_id=spec['repo'], revision=spec['revision'],
                      local_dir=str(destination))
```

This recipe downloads pinned snapshots, potentially including formats beyond the files selected by the original pipeline. Consult `download_inventory.json` for the captured file list and verification hashes; `material_model_research.json` records the MiniLM checkpoint. The original runner's README states a 12 decimal GB model-artifact guard; the standalone recipe does not implement that guard. Check available disk before a future download. Do not put credentials into tracked files.

Checkpoint families listed locally: AhiskaAI, Stentor, TinyStories, SmolLM2 135M/360M/1.7B, Qwen2.5 0.5B/1.5B, MLX Qwen2.5 3B 4-bit, and all-MiniLM-L6-v2. Exact IDs and revisions remain in each `models.json`. The service alias is not an immutable model revision.

Ignored `llm_cache/` contains raw service audit records referenced by existing documents. Kept `estimates/*.jsonl`, CSVs, status records, and summaries do not guarantee fresh cloud reproduction. Excluded `material_classifier.pt` and training embeddings are regenerable outputs; exact original fitting recipe is documented in each existing README and `material_layer.py`. Independent new reproduction was not attempted.

## Recorded-result integrity

Original `results.csv`: 4,680 rows, 13 arms. Rerun: 5,040 rows, 14 arms, including completed MLX checkpoint. Rerun `verification.txt` and copied `reproduction_check.json` must be interpreted against actual CSVs and dated reports; at least `verification.txt` is stale (4,680 / 13). These files were preserved unchanged.

Clean success combines a held lift with no simulated damage. The nominal material truth and damage thresholds are estimates. Objects are box proxies; contact softness is not calibrated material stiffness. Same model family authored truth and multiplier answers, creating shared-prior bias. “Vision-only” baselines in this benchmark receive supplied semantic dimensions, not a deployed camera pipeline.

## Other runners

- Paper-stack `run_local.py`: hardcoded model path, reads `<argument>/a.txt` and `b.txt`, writes `<argument>/out/`. It needs the output folder and checkpoint environment. `pc/*.sh` uses historical WSL and environment paths. Portable one-command setup: TBD.
- CAD `scripts/mg995/`: numpy, trimesh with manifold boolean engine, matplotlib, shapely; no pinned environment found. Absolute source/output paths and temporary pickle paths prevent portable replay. Read `mg995/README.md` and existing verification logs. Do not load an untrusted pickle.
- Current ESP32 host requires pyserial; firmware requires ESP32Servo and a matching ESP32 Arduino core. Exact installed versions: TBD.
