# General-purpose reasoning layer vs vision-only grip force

Run from this folder:

```sh
python3 run_all.py
```

Script creates/reuses `.venv`, installs exact `requirements.txt` versions, downloads pinned public checkpoints under `models/`, runs local inference one model per process, runs paired headless MuJoCo trials, writes `summary.md`. No global install, viewer, or sudo. Local arms need no API key; F uses existing Codex auth for requested remote inference. Everything written inside this folder, including HF/pip temporary files. First run needs internet; successful checkpoint downloads are reused and verified against Hub LFS SHA256. Kept model artifacts guarded below 12 decimal GB. Dependencies add roughly 0.4 GB download. Full run may take tens of minutes or longer on CPU.

This captured session exposes no Metal/MPS device despite running on Apple M1. Five requested unquantized checkpoints and tiny probes can use PyTorch CPU fallback. Requested 3B MLX 4-bit checkpoint is attempted and skipped on MLX import failure; reason saved, no fabricated scores. On an ordinary GPU-enabled M1 terminal, PyTorch automatically selects MPS and MLX 3B may run. Check actual device and precision in report; CPU latency is not GPU latency. Large unquantized checkpoints use float16; small models use float32. Separate worker processes release each model before loading next.

Useful commands:

```sh
.venv/bin/python verify.py
.venv/bin/python run_all.py --phase infer
.venv/bin/python run_all.py --phase sim
.venv/bin/python run_all.py --phase report
.venv/bin/python run_all.py --models SmolLM2-135M-Instruct --trials 10
```

`--phase report` regenerates reports from existing trials. `--phase sim` repeats physics using completed cached estimates only. `--models` restricts model arms but always retains both baselines and oracle. It overwrites root trial/report files; preserve copies first if wanted. Trial trajectories resume only when simulator code, object CSV, seed, trial count and per-trial force/true properties match (`simulation_manifest.json`). Model output resumes per object; completed models are reused. Failed models are retried on next inference run. Removing one model's `estimates/<arm>.jsonl` and `.status.json` forces fresh model generation. Never edit cached replies. If object inputs, prompt, material training data, class priors or evaluation labels change, archive/move estimates and `run_config.json` first; cache guard rejects stale inputs. Preserve existing results if comparing variants.

## Experiment specification

- 36 objects: requested everyday categories, all 12 DeliGrasp Table 1 objects/masses/grasp widths, four hidden-property pairs. Nominal sources per numeric field in `objects.csv`. Published masses describe original paper's specimens, not measured specimens here. All μ, stiffness, and damage thresholds are estimates.
- Vision baseline A: 10 N per finger. B: bounding-box volume × 600 kg/m³, μ=0.5, no safe-force knowledge. Volume is box volume even for balls and cups; this weak baseline deliberately matches brief.
- Model input only semantic name + nominal bounding-box size. Prompt saved in `inference.py` and `run_config.json`. Native chat template or documented model wrapper; same instruction content, no demonstrations, greedy generation, 160-token budget. Four strictly positive finite numeric fields required. Optional fences/prose can surround JSON. No schema repair or fieldwise rescue. Any parse/schema failure falls back entirely to B; no safe-force cap then.
- Force rule F = 2 m g / (2 μ), capped by provided maximum safe per-finger squeeze. Hardware ceiling 500 N. Stiffness output is scored but never used by this controller. Consequently no causal benefit from predicted stiffness can be inferred.
- Ten trials per object/arm; uniform mass ±10%, μ ±20%, seed 20261030. Each object/trial draw identical across arms. Model inference once per unique name/size, reused across trials and hidden pairs. Oracle receives realized randomized m/μ and nominal true damage cap. Baselines/models do not.
- Hand lifts nominal 10 cm. Held means object rise ≥9 cm, relative hand-object slip ≤1 cm and both pads contacting throughout last 0.5 s. Force ramps over 0.3 s. Start pads 0.1 mm off object to remove ballistic closing impact. Scripted known pose, 1 ms physics; metrics sample 5 ms.
- Damage means command F above nominal safe squeeze OR total lost aperture above permitted squash. Damage labels never modify dynamics. Force transient and fracture damage not otherwise simulated. Zero squash threshold means force-only damage rule.
- Objects all box proxies with negative-solref soft contacts where applicable. MuJoCo negative solref is an acceleration-space, impedance-scaled proxy, **not calibrated material stiffness in N/m**. CSV stiffness is nominal benchmark quantity; squash is aperture proxy, not material strain. Robust objects use stiff contact defaults. Explicit object–pad contact pairs ensure low μ remains below pad μ; no accidental friction max mixing.
- Trick names/sizes exactly identical: `brick`, `opaque water bottle`, `metal ball`, `egg`. Physical labels real/foam, empty/full, hollow/solid, raw/boiled appear only in CSV truth and report. Hidden properties are unidentifiable from these inputs; some pairs nevertheless admit one common safe force. Brick pair's nominal feasible force intervals do not overlap.
- Mean excess force uses realized minimum m g/(2 μ), including failed/damaged trials. Low ratio alongside failed lifts is undergripping, not useful efficiency. Property errors use nominal truth, not randomized realization. Native-only errors avoid disguising fallback as model knowledge; detailed CSV includes effective fallback errors where defined. Safe-force error absent for fallback because B has no estimate.
- JSON failure measures whole protocol, not physical knowledge alone. A/B use generic baselines; E adds classification plus class-table priors. No learned-force policy or C prompt tuning tested.
- Confidence intervals resample objects with matched trials, not individual rows. One fixed dataset/prompt, no correction for multiple models or winner selection. Model family/training/precision confound pure parameter scaling.

## Files

- `scaling.png`, `scaling.svg`: exported size/performance and JSON-failure figure; no fitted scaling law.
- `summary.md`: observed outcome, all-arm metrics, trick pairs, property errors, paired intervals, ten-line conclusion, caveats, skips.
- `results.csv`: one row per object × arm × randomized trial, including forces, rise, slip, contacts, squash, damage components and warning counts.
- `objects.csv`, `make_objects.py`: nominal benchmark and deterministic data constructor. Do not tune thresholds from arm results.
- `arm_summary.csv`, `object_summary.csv`, `property_errors.csv`, `paired_comparisons.csv`, `damage_sensitivity.csv`: machine-readable analysis; sensitivity holds policy forces fixed and rescales assumed damage limits by 0.5× and 2×.
- `estimates/*.jsonl`: original replies, prompt, parsed/fallback values, parse errors, device, precision, timing and revision.
- `estimates/*.status.json`, `logs/*.log`: completion/skip status and diagnostics.
- `models.json`, `model_research.json`: checkpoint IDs, revisions, sizes; actual parameter counts in status files.
- `randomization.json`, `run_config.json`, `environment.json`, `requirements.txt`: reproduction metadata.
- `nominal_oracle_controls.csv`: pre-main-run sanity controls on nominal properties.
- `run_all.py`, `inference.py`, `simulation.py`, `reporting.py`, `verify.py`: runnable pipeline and scientific integrity checks.
- `sources.md`: citations and tiny-model search notes.
- `grip_v1_reference.py`, `BRIEF.md`: supplied original inputs; unchanged.

`verify.py` checks actual low-friction pair settings, zero-force resting rejection, heavy lift control, sponge damage control, parsing, force caps, hidden-pair input identity, completed grid, randomization pairing, metric identities, warning-free finite states and fallback force equality. It does not validate assumed household material values.

## Sid's addendum: material and multiplier arms

`BRIEF_ADDENDUM.md` discovered during run; prior arms and matched trial values retained. `python3 run_all.py` includes both additions, retrying unavailable workers and recording skip reasons.

E (`material-MiniLM-22M`): pinned `sentence-transformers/all-MiniLM-L6-v2`, frozen 22,713,216-parameter encoder, official mean-pooling + L2 normalization recipe, trained 6,160-parameter multinomial logistic regression. PyTorch LBFGS optimizes mean cross entropy + `||W||²/(2 N C)`, C=1, with unpenalized bias and fixed zero initialization. Uses raw Transformers + PyTorch because installed SciPy wheel failed dynamic loading on this macOS. Broken SciPy/sklearn/wrapper dependencies removed; no global changes.

384 authored/model-labelled training objects, 24 per each of 16 material+structure classes. Training names checked disjoint from normalized test names. Sizes are synthetic estimates. Test labels only used after fitting for evaluation. Pretrained embedding corpus is not guaranteed to exclude these everyday names. Taxonomy has no correct soap/ice class; both count wrong in all-object accuracy. Classification task and prior table were authored after initial baseline run, without optimizing against grasp outcomes. Report shows held-out accuracy, coverage, confusion matrix and per-object labels. Optional 4M BERT classifier not run.

`material_classes.csv` contains estimated density, friction, fill fraction, hardness/fragility ranks and implied stiffness/safe-force limits. Iron/solid steel hardness=100; these are ordinal design ranks, not empirical population percentiles. Mapping: `k=10**(2+4*hardness/100)` and `Fsafe=500*10**(-3*fragility/100)`. Class mass uses density × box volume × fill factor. Outputs include `grasp_mult=F_E/F_B` and `lift_mult=m_E/m_B`; latter is diagnostic because lift motion/controller stays identical across arms. No table tuning after classifier outcomes.

F (`GPT-6.1-Sol-multipliers`): exact requested `/opt/anaconda3/bin/codex exec -m gpt-6.1-sol --skip-git-repo-check -s read-only` from a fresh empty directory inside `.tmp`, stdin closed. Adds `--ephemeral --ignore-user-config`, disables shell/web/MCP/plugin/tool entry points, specifies local log/state paths and low reasoning effort. Each independent prompt includes only name, size, B's baseline mass/grasp force, and required multiplier JSON. No parent transcript or CSV/true properties. Event audit rejects unexpected tool items. Same hidden-pair input reuses same cached answer. No assistant-authored surrogate answer. See [official non-interactive CLI documentation](https://learn.chatgpt.com/docs/non-interactive-mode).

Initial primary-session CLI calls failed app-server initialization with `Operation not permitted`, even with local state/log paths. SOL_ARM_NOTE.md confirms Claude ran cloud_layer.run_sol unchanged outside sandbox and supplied successful 32-call cache during run. Primary agent audited recorded commands, exact projected prompts, requested model/read-only flags, empty directories, absence of tool events, parsed replies and force arithmetic; audit passed. Primary independently recomputed 360 F physics trials; all shared metrics match results_sol_claude.csv at 1e-12 tolerance. F scores use those cached replies, with this provenance limitation; successful fresh execution was not independently reproduced inside primary managed session. Raw attempted invocations at `llm_cache/clean_probe*.json` and `llm_cache/gpt61sol.json`; earlier worker log preserves error; current complete status reflects cached success. `llm_cache/gpt61sol_audit.json` records audit and source hash. Same script reuses completed cache; remove/archive F estimates and status to retry fresh from a permitted ordinary terminal. Successful F returns only multiplier-derived mass; unreturned friction/stiffness/safe-force estimates remain absent, not inferred or invented. Applied grip capped at hardware 500 N; requested multipliers remain in cache.

Extra files: `make_material_data.py`, `material_layer.py`, `cloud_layer.py`, `material_training.csv`, `material_classes.csv`, `material_test_labels.csv`, `material_overlap_check.json`, `material_metrics.json`, `material_classifier.pt`, `material_training_embeddings.npy`, `material_classification.csv`, `material_confusion.csv`, `multipliers.csv`, `key_comparison.csv`, `material_vs_lm.csv`, `material_vs_gpt.csv`, `material_model_research.json`, `llm_cache/`. Sources and limitations in `sources.md` and `summary.md`.

Same GPT family authored estimated ground truth and F answers: possible circularity/shared-prior bias. No file leakage required for this bias. Treat F result as synthetic-benchmark score, not independently measured physical capability.
