# Reasoning layer vs vision-only: measured simulation run

36 objects × 14 completed arms × 10 trials = **5,040 MuJoCo trials**. Seed 20261030. No LM fine-tuning, prompt search, or invented model output. Addendum E trains only logistic regression on disjoint labels.

**Main result:** Audited cached GPT multiplier arm: 72.8% clean, +23.3 points versus B; Claude-provided clean-call cache, provenance/audit below. Estimated truth authored by same model family: possible circularity.

**Small-LM result:** Best C arm with any native property JSON SmolLM2-135M-Instruct: 46.7% clean success; size-only 49.4%; fixed 33.3%. Difference -2.8 percentage points versus size-only. This run does not isolate parameter count from model family/training.

E material arm: 51.1% clean, +1.7 points versus B; exploratory interval shown below.

Standalone size-scaling figure: [scaling.png](scaling.png), [scaling.svg](scaling.svg). Lines connect checkpoints within families; no fitted scaling law.

## Main table

Success = held near 10 cm without losing bilateral support during final 0.5 s. Clean = success AND no damage. Force = commanded normal force per finger. Excess = arithmetic mean F / (randomized m g / (2 μ)); values below 1 can result from safety caps. Low excess with many drops means undergripping, not useful efficiency. Parse failure uses all objects; E parse-failure is not applicable (no text generation); latency uses unique uncached semantic inputs, includes failed replies, excludes downloads/load and two-token warm-up.

| Arm | N | Success % | Damage % | Clean % | Mean excess × | Parse fail % | Mean / median s |
|---|---|---|---|---|---|---|---|
| vision-only-fixed | 360 | 80.6 | 47.2 | 33.3 | 64.25 | — | — |
| vision-only-size | 360 | 76.7 | 27.8 | 49.4 | 19.04 | — | — |
| AhiskaAI-10M-Instruct | 360 | 76.7 | 27.8 | 49.4 | 19.04 | 100.0 | 0.77 / 0.72 |
| Stentor-30M-Instruct | 360 | 76.7 | 27.8 | 49.4 | 19.04 | 100.0 | 1.63 / 1.62 |
| TinyStories-26M-Instruct | 360 | 76.7 | 27.8 | 49.4 | 19.04 | 100.0 | 1.33 / 1.33 |
| SmolLM2-135M-Instruct | 360 | 65.6 | 19.4 | 46.7 | 18.22 | 88.9 | 4.75 / 4.88 |
| SmolLM2-360M-Instruct | 360 | 2.8 | 0.0 | 2.8 | 0.08 | 2.8 | 6.39 / 4.58 |
| Qwen2.5-0.5B-Instruct | 360 | 30.0 | 19.4 | 10.6 | 7.87 | 0.0 | 4.79 / 4.74 |
| Qwen2.5-1.5B-Instruct | 360 | 63.3 | 25.0 | 38.3 | 15.11 | 2.8 | 28.49 / 25.24 |
| SmolLM2-1.7B-Instruct | 360 | 38.3 | 11.1 | 27.2 | 8.63 | 5.6 | 43.58 / 26.35 |
| Qwen2.5-3B-Instruct-4bit | 360 | 2.8 | 0.0 | 2.8 | 0.18 | 0.0 | 5.71 / 5.21 |
| material-MiniLM-22M | 360 | 67.8 | 16.7 | 51.1 | 9.15 | — | 0.02 / 0.02 |
| GPT-6.1-Sol-multipliers | 360 | 86.7 | 13.9 | 72.8 | 5.08 | 0.0 | 10.84 / 9.68 |
| oracle | 360 | 99.4 | 0.0 | 99.4 | 1.98 | — | — |

## Trick pairs, reported separately

Cells = clean success % for first / second member. Each member has identical input name and size. Physical identities below appear only in simulator/report. Hidden truth cannot be inferred; some pairs still admit one common safe force. Real/foam brick nominal safe force intervals do not overlap. Names “foam”, “full”, “solid”, “raw” are never leaked to model on these pairs.

| Arm | Real / foam brick | Empty / full opaque bottle | Hollow / solid ball | Raw / boiled egg | All tricks % |
|---|---|---|---|---|---|
| vision-only-fixed | 0 / 0 | 100 / 0 | 100 / 0 | 0 / 100 | 37.5 |
| vision-only-size | 0 / 0 | 100 / 100 | 100 / 0 | 100 / 100 | 62.5 |
| AhiskaAI-10M-Instruct | 0 / 0 | 100 / 100 | 100 / 0 | 100 / 100 | 62.5 |
| Stentor-30M-Instruct | 0 / 0 | 100 / 100 | 100 / 0 | 100 / 100 | 62.5 |
| TinyStories-26M-Instruct | 0 / 0 | 100 / 100 | 100 / 0 | 100 / 100 | 62.5 |
| SmolLM2-135M-Instruct | 0 / 0 | 100 / 100 | 100 / 0 | 100 / 100 | 62.5 |
| SmolLM2-360M-Instruct | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0.0 |
| Qwen2.5-0.5B-Instruct | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0.0 |
| Qwen2.5-1.5B-Instruct | 100 / 0 | 100 / 0 | 0 / 0 | 0 / 0 | 25.0 |
| SmolLM2-1.7B-Instruct | 0 / 0 | 100 / 0 | 0 / 0 | 100 / 100 | 37.5 |
| Qwen2.5-3B-Instruct-4bit | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0.0 |
| material-MiniLM-22M | 100 / 0 | 100 / 100 | 0 / 0 | 100 / 100 | 62.5 |
| GPT-6.1-Sol-multipliers | 50 / 0 | 100 / 100 | 100 / 100 | 100 / 100 | 81.2 |
| oracle | 100 / 100 | 100 / 100 | 100 / 100 | 100 / 100 | 100.0 |

## Per-property error

Mean absolute natural-log ratio |ln(estimate / nominal truth)|; 0 exact, 0.69 ≈ 2× error. Non-fallback property estimates only below; invalid C/F replies excluded, counts explicit. E properties come from class table, not generated JSON. Best-C comparison excludes arms with zero valid estimates; those reproduce fallback baseline exactly. property_errors.csv also records fallback-effective errors and signed log ratios. Different valid subsets prevent direct like-for-like error ranking across models. Most property truths are assumptions; errors are benchmark agreement, not verified physical accuracy.

| Model | Valid / objects | Mass | μ | Stiffness | Safe squeeze |
|---|---|---|---|---|---|
| AhiskaAI-10M-Instruct | 0/36 | — | — | — | — |
| Stentor-30M-Instruct | 0/36 | — | — | — | — |
| TinyStories-26M-Instruct | 0/36 | — | — | — | — |
| SmolLM2-135M-Instruct | 4/36 | 0.66 | 1.83 | 10.41 | 4.36 |
| SmolLM2-360M-Instruct | 35/36 | 1.34 | 5.01 | 17.31 | 8.13 |
| Qwen2.5-0.5B-Instruct | 36/36 | 2.69 | 2.07 | 7.10 | 4.38 |
| Qwen2.5-1.5B-Instruct | 35/36 | 1.58 | 0.38 | 2.93 | 3.43 |
| SmolLM2-1.7B-Instruct | 34/36 | 1.30 | 2.68 | 14.10 | 4.17 |
| Qwen2.5-3B-Instruct-4bit | 36/36 | 4.62 | 0.33 | 4.67 | 1.76 |
| material-MiniLM-22M | 36/36 | 0.92 | 0.28 | 1.52 | 1.23 |
| GPT-6.1-Sol-multipliers | 36/36 | 0.70 | — | — | — |

Mass and μ set F = 2 m g / (2 μ). Safe squeeze caps F. Stiffness is requested and scored but unused by controller: causal force contribution exactly zero. Ground-truth stiffness affects contact/damage only. No per-property causal improvement claimed.

## Paired change versus size-only

Clean-success difference, percentage points; 95% object-cluster bootstrap interval (4,000 resamples). Ten randomized trials are not ten independent objects. Intervals describe this assumed benchmark; no correction for choosing best model or multiple comparisons.

| Model | Change pp | 95% interval pp |
|---|---|---|
| AhiskaAI-10M-Instruct | +0.0 | [+0.0, +0.0] |
| Stentor-30M-Instruct | +0.0 | [+0.0, +0.0] |
| TinyStories-26M-Instruct | +0.0 | [+0.0, +0.0] |
| SmolLM2-135M-Instruct | -2.8 | [-8.3, +0.0] |
| SmolLM2-360M-Instruct | -46.7 | [-63.9, -29.4] |
| Qwen2.5-0.5B-Instruct | -38.9 | [-55.6, -23.9] |
| Qwen2.5-1.5B-Instruct | -11.1 | [-30.6, +8.3] |
| SmolLM2-1.7B-Instruct | -22.2 | [-43.9, -0.6] |
| Qwen2.5-3B-Instruct-4bit | -46.7 | [-63.9, -29.4] |
| material-MiniLM-22M | +1.7 | [-15.0, +17.8] |
| GPT-6.1-Sol-multipliers | +23.3 | [+10.6, +37.2] |

## Addendum: material classification versus general models

| Requested arm | Implementation | Success % | Damage % | Clean % | Excess × |
|---|---|---|---|---|---|
| A fixed | vision-only-fixed | 80.6 | 47.2 | 33.3 | 64.25 |
| B size | vision-only-size | 76.7 | 27.8 | 49.4 | 19.04 |
| C best native-JSON LM | SmolLM2-135M-Instruct | 65.6 | 19.4 | 46.7 | 18.22 |
| C smallest with any valid JSON | SmolLM2-135M-Instruct | 65.6 | 19.4 | 46.7 | 18.22 |
| E material classifier | material-MiniLM-22M | 67.8 | 16.7 | 51.1 | 9.15 |
| F GPT-6.1-Sol multipliers | GPT-6.1-Sol-multipliers | 86.7 | 13.9 | 72.8 | 5.08 |
| D true-property rule | oracle | 99.4 | 0.0 | 99.4 | 1.98 |

E: frozen [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) encoder (22,713,216 parameters), documented mean pooling + normalized embeddings, trained multinomial logistic regression (6,160 parameters). 384 model-labelled household training objects; normalized exact name overlap with test set: zero. Encoder frozen; labels never fitted on test objects. Supervised split disjoint, pretraining corpus not guaranteed disjoint.

Held-out material accuracy: **58.3% (21/36)**. Taxonomy covers 34/36; soap/ice have no matching class and count as errors. Accuracy on covered objects: 61.8%. Training accuracy 95.3%. Per-object predictions and confusion matrix saved. Hidden real/foam brick, empty/full bottle and hollow/solid ball have contradictory labels for identical inputs, limiting possible accuracy.

16 material+structure classes. Density, μ, fill factor, hardness/fragility ranks all author estimates in material_classes.csv. Iron/solid steel hardness rank 100. Ranks are ordinal labels, not measured population percentiles. Stiffness = 10^(2 + 4 hardness/100); safe force = 500 × 10^(-3 fragility/100) N. Mass = class density × box volume × fill factor. Same safety-2 force rule and cap. No grasp-result optimization. Table authored after initial baseline run; no blind preregistration claimed.

E writes grasp_mult = F_E/F_B and lift_mult = m_E/m_B. F requests those multipliers directly, in fresh empty working directories, read-only sandbox, tools disabled, stdin closed, no parent transcript or ground truth. Native CLI events audited for unexpected tool use; raw responses/cache at llm_cache/gpt61sol.json. Remote CLI startup/network time is not comparable to local-only inference time. Service parameter count/precision undisclosed, alias not immutable. F does not predict μ, stiffness or safe-force threshold: those property errors stay unreported rather than invented. lift_mult is a mass diagnostic; same scripted lift controller stays in every arm.

Observed E versus best native-JSON C: 51.1% versus 46.7% clean success. Cached F completed: 72.8% clean. E−F = -21.7 points, bootstrap interval [-39.2, -4.4]. Material arm does not match cached general-model score here; training/protocol differ.

E lowers damage versus B (16.7% versus 27.8%) but also lowers successful holds (67.8% versus 76.7%). Clean-score difference versus best C: +4.4 points, bootstrap interval [-12.2, +20.6]. Nearby point scores do not establish equivalence.

F provenance: initial clean calls launched by primary agent failed app-server initialization with Operation not permitted. SOL_ARM_NOTE.md confirms Claude ran cloud_layer.run_sol unchanged outside Codex sandbox and supplied successful cache. Primary agent independently audited all 32 recorded prompts, requested model/read-only flags, still-empty directories, no-tool event streams, JSON replies and force arithmetic. Audit passed (llm_cache/gpt61sol_audit.json); all 360 independently recomputed physics trials also match Claude’s external CSV. Cached scores included with this provenance limitation; fresh same-session API execution was not independently reproduced. Earlier failed probes retained; no parent-authored task answers used.

E fixes empty paper cup, knife, dumbbell and real brick versus B, but loses avocado, sponge, stress ball and hollow ball. Shared soft-fruit cap (~1.41 N) undergrips avocado/tomato; low foam-density prior undergrips sponge/stress ball. These are failures relative to assumed benchmark truths.

E egg outcome: predicted firm_fruit_veg (author label brittle_shell); raw / boiled clean success 100% / 100%. Correct outcome can coexist with incorrect material label. E objects with incomplete clean success: paper_airplane, dried_yuba, hard_taco, cup_water, bag_noodles, avocado, sponge, tofu, bread, chips_bag, tomato, stress_ball, brick_foam, ball_hollow, ball_solid, pan_handle, soap, wet_glass, ice_cube.

Circularity caveat: same GPT model family authored estimated object ground truth and supplied F answers. No ground-truth file access occurred in recorded calls, but shared priors can favor F. Confidence intervals do not cover this bias or ground-truth uncertainty; measured specimens required before physical-capability claims.

Optional ~4M BERT arm not run. E is a supervised classifier plus hand-authored physical priors; C is zero-shot property generation. This compares complete systems, not equal training data or isolated reasoning ability.

## Hardware and model status

MuJoCo 3.17.0; Python 3.10.1; arm64. MPS available at simulation: True. Actual inference devices in table; cached replies retain original device/timing. Worker selects backend per model; CPU fallback used where local GPU unavailable. CPU uses four threads per LM in isolated processes; E uses two threads. Background downloads, physics and classifier jobs can contend for resources. CPU timings are descriptive, not isolated benchmarks or M1 GPU latency.

| Model | Actual parameters | Device | Precision | Load s |
|---|---|---|---|---|
| AhiskaAI-10M-Instruct | 10271520 | cpu | float32 | 0.41 |
| Stentor-30M-Instruct | 30419712 | cpu | float32 | 0.74 |
| TinyStories-26M-Instruct | 26158464 | cpu | float32 | 0.43 |
| SmolLM2-135M-Instruct | 134515008 | cpu | float32 | 0.66 |
| SmolLM2-360M-Instruct | 361821120 | cpu | float32 | 2.16 |
| Qwen2.5-0.5B-Instruct | 494032768 | cpu | float32 | 2.70 |
| Qwen2.5-1.5B-Instruct | 1543714304 | cpu | float16 | 8.28 |
| SmolLM2-1.7B-Instruct | 1711376384 | cpu | float16 | 7.43 |
| Qwen2.5-3B-Instruct-4bit | 3086000000 | metal | 4bit | 1.90 |
| material-MiniLM-22M | 22719376 | cpu | encoder float32 / logistic float64 | 0.93 |
| GPT-6.1-Sol-multipliers | undisclosed | remote service via clean CLI | undisclosed | — |

No skipped model.

Tiny-model search also found [AhiskaAI instruct](https://huggingface.co/AhiskaAI/AhiskaAI-10M-Experimental-v0.1-Instruct) (~10.3M; Turkish-oriented alignment), [TinyStories instruct](https://huggingface.co/Raising-an-llm/tinystories-30m-instruct) (~26.2M; story-specific training) and [Stentor instruct](https://huggingface.co/StentorLabs/Stentor-30M-Instruct) (~30.4M; just above strict 30M bound). All attempted with same property prompt. Their actual JSON performance is above. Search did not establish absence of other usable 10–30M models. 10–20M result applies only to tested checkpoint and English prompt.

## Ten-line conclusion

1. 36 objects; 10 paired trials each, 14 completed arms.
2. Clean lifts: fixed 33.3%; size-only 49.4%; oracle 99.4%.
3. Best C property-JSON LM: SmolLM2-135M-Instruct, 46.7% clean; -2.8 points versus size-only.
4. Smallest LM with any valid JSON: SmolLM2-135M-Instruct; failure rate 88.9%. Any-valid does not mean reliable.
5. All three tiny instruct probes failed JSON on every object; their scores come entirely from fallback.
6. 22M material classifier: 51.1% clean; held-out class accuracy 58.3%.
7. Audited cached GPT arm: 72.8% clean; +23.3 points versus size-only.
8. Same name/size cannot reveal hidden material or contents; shared safe force still works for some pairs.
9. Stiffness output never changes force here; no stiffness-reasoning benefit established.
10. Same-family estimated truth may favor GPT. Need measured objects and real-robot trials; minimum useful size remains unknown.

## Method and caveats

- 36 objects chosen to cover requested cases plus all 12 DeliGrasp specimens. Those 12 nominal masses and grasp widths are cited from [Table 1](https://arxiv.org/html/2403.07832v3#S3.T1); other dimensions, all friction, stiffness and damage limits are estimates. Citation means measured in original paper, not measured here. Each numeric field has source marker in objects.csv.

- Ground-truth m varies uniformly ±10%, μ ±20%; shared object/trial draws across arms. Models see nominal name and dimensions once. Oracle sees randomized m and μ plus true nominal damage limit, so has more information. Oracle is reference under prescribed force rule, not optimized mathematical upper bound.

- Oracle clean failures: 2/360; 2 have static minimum force above true safe limit. Oracle receives privileged truth but cannot safely hold such trials under this rule.

- Scripted symmetric box gripper; all objects are box proxies, including balls, handles, food and cups. Perfect pose and dimensions, no real detector, perception noise, reasoning trace, grasp planning, tactile policy or fracture dynamics.

- Reference model extended with explicit object–pad contact pairs, so slippery μ is not overwritten by MuJoCo geom friction mixing. Fingers start 0.1 mm from surfaces, force ramps over 0.3 s; elliptic cone, impratio 10, noslip 10, 1 ms timestep. Lift command 10 cm over 1 s; final object rise ≥9 cm, relative slip ≤1 cm and bilateral contacts throughout final 0.5 s.

- Softness uses reference negative-solref contact proxy. MuJoCo solref stiffness is acceleration-space and impedance-scaled, not directly calibrated material N/m; nominal CSV stiffness only controls this approximation. Squash = lost pad aperture, sampled every 5 ms, not real object strain. See [MuJoCo solver/contact documentation](https://mujoco.readthedocs.io/en/stable/modeling.html#solver-parameters).

- damage_sensitivity.csv rescales assumed force/squash damage limits by 0.5× and 2× on same trajectories, holding policy forces fixed. It measures label sensitivity, not a retuned oracle.

- Damage labels use commanded squeeze above true safe threshold OR aperture squash above true limit; damage does not physically break object. Commanded force, measured mean and peak normal forces remain in results.csv; transient stress damage beyond this rule is not modeled. Zero squash threshold denotes force-only rule.

- C arms use same prompt and 160-token budget, greedy decoding (temperature 0 equivalent), model-native chat templates; story suffix only where no chat template. Strict four-key finite-positive numeric schema; optional prose/fences stripped by JSON-object extraction; no repair or value clipping. Invalid reply uses whole size baseline, including no damage cap. Estimates cached across trials; trick inputs share replies.

- Tiny probes have different training objectives and language alignment. Small checkpoints float32, larger checkpoints float16; requested 3B 4-bit arm skipped if unavailable. Family, training, numeric precision and sample choice confound pure size scaling. No minimum useful parameter count established by this single run. JSON failures mix physical knowledge with schema-following ability; failure does not prove absent physical knowledge. A/B use generic baselines; E supplies trained classification plus class-table priors. No learned-force policy or C prompt tuning tested.

- MuJoCo warning count across trials: 0. Download revisions pinned in models.json; raw replies, failure reasons, timing and full environment saved. Reproduction instructions in README.md.
