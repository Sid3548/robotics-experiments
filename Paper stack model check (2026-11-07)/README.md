# Paper-stack model probes

Saved A/B prompt responses from language models; `sol-6.1/` holds further text probes. `pc/` contains vision/language/action scripts and outputs. No physical grasp-success score is established by these files.

`pc/vla_result.json` records raw output shape `[1, 50, 6]`, mean inference time 0.23 s, dummy zero state, the same image on all three cameras, fixed seed, and no output post-processing. This is a model-output diagnostic, not a robot execution result.

`run_local.py` loads checkpoints from an absolute path to Exp02's ignored `models/`, accepts one directory argument, reads that directory's `a.txt` / `b.txt`, and writes to an existing `out/` subfolder. Exact portable setup: TBD. The `pc/*.sh` launchers contain historical WSL/environment paths and require review before use. No runner was executed during import. See [reproduction notes](../docs/reproduction.md).
