Reply caveman style: no filler, fragments ok, short synonyms, technical terms exact.

# TASK: build + run experiment "general-purpose reasoning layer vs vision-only" for robot grip force (MuJoCo sim). Work ONLY inside this folder.

## Hypothesis (owner: Sid)
Vision/detector gives object class + size, not physical handling knowledge (squishy, fragile, slippery, heavy-for-size). Insert small general-reasoning model (SLM) between vision and control → it supplies properties → grip force adapts → fewer drops, less damage, less wasted force. Want: performance difference vs vision-only, and how small model can be (Sid interested 10–20M params up to small LMs).

Prior art (already known, don't redo): DeliGrasp (arXiv 2403.07832, GPT-4 estimates mass/friction/spring const → grasp policy; 80% vs 28–55% baselines on 12 real objects; GPT-4 overestimates mass ~2.5x; no small models tested). Our novelty: SIZE SCALING of the reasoning layer (tiny→small open models) in a controlled sim, + per-property breakdown.

## Starting point
grip_v1_reference.py = working MuJoCo 3.17 two-finger gripper: squeeze (motor force) then lift 10 cm; elliptic cone, impratio 10, noslip; soft object via solref negative (stiffness N/m). Reuse/extend.

## Design
1. OBJECT SET ~30 household objects. Each: name, size (m), true mass, friction μ, stiffness (N/m, soft items), damage threshold (max squeeze N or max squash mm before damage; rigid robust items = high). Use measured values where public (DeliGrasp Table 1 masses for its 12 objects; cite), else reasonable estimates. Mark source per value in objects.csv (measured/cited/estimate). Mix: soft/fragile (sponge, raspberry, egg, tofu, bread, paper cup, chips bag, banana, tomato, stress ball), rigid light (pen, knife handle, plastic bottle empty), heavy (dumbbell 2 kg, brick, full water bottle 1 L, cast-iron pan handle), slippery (soap bar, wet glass, ice cube), plus 4 TRICK pairs that look same to vision but differ physically (foam prop brick vs real brick; empty vs full opaque bottle; hollow vs solid metal ball; raw vs hard-boiled egg). Report tricks separately.
2. ARMS (force rule F = safety 2.0 × m g /(2μ), capped by damage threshold estimate where arm provides one):
   A. vision-only-fixed: one force for all (10 N).
   B. vision-only-size: mass ≈ volume × 600 kg/m³ generic density, μ=0.5 (what a detector + size estimate knows).
   C. reasoning layer, input = object name + size only; model returns JSON {mass_kg, mu, stiffness_N_per_m, max_safe_squeeze_N}. Models (Apple-Silicon, run local via mlx-lm or transformers MPS — your choice, must fit 8 GB RAM): SmolLM2-135M-Instruct, SmolLM2-360M-Instruct, Qwen2.5-0.5B-Instruct, Qwen2.5-1.5B-Instruct, SmolLM2-1.7B-Instruct, Qwen2.5-3B-Instruct 4-bit if fits. Check if any instruct model 10–30M params exists that can emit JSON; if none usable, say so (don't fake). Same prompt for all; temperature 0; parse failure = fallback to arm B values and count it.
   D. oracle: true properties (upper bound).
3. TRIALS: each object × arm, 10 trials with domain randomization (true μ ±20%, mass ±10%). Sim uses TRUE props; arm only sets force.
4. METRICS per arm: success % (held 10 cm, no slip), damage % (squeeze > damage threshold or squash beyond limit), success-without-damage %, mean excess force ratio (F / F_min), parse-fail %, model latency, plus property estimate error (log-ratio) per property per model.
5. OUTPUT: run_all.py (one command reproduces), objects.csv, results.csv (per trial), summary.md: main table per arm, trick-pair table, per-property error, plain-English 10-line conclusion for non-expert, explicit caveats (scripted gripper, soft-contact approx, estimated ground truth). README.md how to run.

## Constraints
- Machine: Apple M1, 8 GB RAM, ~36 GB free disk. Keep downloads < 12 GB. Own venv inside this folder. No global installs, no sudo. Don't touch files outside folder (HF cache in ~/.cache ok).
- Don't overclaim. If result null/negative, report it plainly.
- If blocked (install fails, model won't load), skip that model, note why, continue.
- Final answer: summary.md content + list of files + anything skipped.
