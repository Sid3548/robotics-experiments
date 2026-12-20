"""Deterministic report from actual trials; no invented or skipped model scores."""
import csv,json,math
from collections import defaultdict
import numpy as np
from inference import PROPS

def table(headers,rows):
    return '\n'.join(['| '+' | '.join(headers)+' |','|'+'|'.join(['---']*len(headers))+'|',*['| '+' | '.join(str(x) for x in r)+' |' for r in rows]])

def write_csv(path,rows):
    if not rows:return
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)

def report(root,objects,specs,estimates,trials):
    raw=list(csv.DictReader((root/'results.csv').open()))
    groups=defaultdict(list)
    for r in raw:
        for k in ('success','damage','success_without_damage','parse_failed','physics_warnings'):r[k]=int(r[k])
        for k in ('excess_force_ratio','force_N','true_mass_kg','true_mu','max_squash_mm'):r[k]=float(r[k])
        groups[r['arm']].append(r)
    arms=list(groups);by_id={o['object_id']:o for o in objects}
    statuses={s['arm']:json.loads((root/'estimates'/f"{s['arm']}.status.json").read_text()) for s in specs if (root/'estimates'/f"{s['arm']}.status.json").exists()}
    metrics=[];errors=[];error_table=[]
    for arm,rows in groups.items():
        inference=list(estimates.get(arm,{}).values())
        timed=[r['latency_s'] for r in inference if not r.get('reused_identical_input')]
        metrics.append(dict(arm=arm,n=len(rows),success_pct=100*np.mean([r['success'] for r in rows]),
            damage_pct=100*np.mean([r['damage'] for r in rows]),
            clean_pct=100*np.mean([r['success_without_damage'] for r in rows]),
            excess_force_ratio=np.mean([r['excess_force_ratio'] for r in rows]),
            parse_fail_pct=100*np.mean([r['parse_failed'] for r in inference]) if inference and not any(v.get('kind')=='material' and v['arm']==arm for v in specs) else None,
            latency_mean_s=np.mean(timed) if timed else None,latency_median_s=np.median(timed) if timed else None,
            unique_inference_inputs=len(timed),native_valid_objects=sum(not x['parse_failed'] for x in inference)))
        if inference:
            vals={k:[] for k in PROPS};effective={k:[] for k in PROPS}
            for r in inference:
                o=by_id[r['object_id']]
                for k in PROPS:
                    estimate=r['estimates'][k];truth=o[k]
                    if estimate is None:continue
                    signed=math.log(estimate/truth);effective[k].append(abs(signed))
                    if not r['parse_failed']:vals[k].append(abs(signed))
                    errors.append(dict(arm=arm,object_id=o['object_id'],property=k,estimate=estimate,nominal_truth=truth,
                        ln_ratio=signed,abs_ln_ratio=abs(signed),parse_failed=int(r['parse_failed']),
                        truth_source=o['mass_source'] if k=='mass_kg' else 'estimate'))
            error_table.append([arm,str(sum(not r['parse_failed'] for r in inference))+'/'+str(len(inference)),
                *[f'{np.mean(vals[k]):.2f}' if vals[k] else '—' for k in PROPS]])
    write_csv(root/'arm_summary.csv',metrics);write_csv(root/'property_errors.csv',errors)
    met={m['arm']:m for m in metrics};modelarms=[a for a in arms if a in estimates]
    # Resample whole objects, keeping paired trials and arms together.
    objectmeans={a:np.array([np.mean([r['success_without_damage'] for r in groups[a] if r['object_id']==o['object_id']]) for o in objects]) for a in arms}
    rng=np.random.default_rng(891);indices=rng.integers(0,len(objects),size=(4000,len(objects)))
    comparisons=[]
    for a in modelarms:
        dif=100*(objectmeans[a]-objectmeans['vision-only-size'])
        ci=np.percentile(dif[indices].mean(axis=1),[2.5,97.5])
        comparisons.append(dict(arm=a,delta_clean_pp=float(np.mean(dif)),ci_low_pp=float(ci[0]),ci_high_pp=float(ci[1])))
    write_csv(root/'paired_comparisons.csv',comparisons)
    # Per-object output allows all success/damage trick outcomes to be audited.
    objectstats=[]
    for a in arms:
        for o in objects:
            rs=[r for r in groups[a] if r['object_id']==o['object_id']]
            objectstats.append(dict(arm=a,object_id=o['object_id'],trick_pair=o['trick_pair'],
                success_pct=100*np.mean([r['success'] for r in rs]),damage_pct=100*np.mean([r['damage'] for r in rs]),
                clean_pct=100*np.mean([r['success_without_damage'] for r in rs]),mean_force_N=np.mean([r['force_N'] for r in rs])))
    write_csv(root/'object_summary.csv',objectstats)
    sensitivity=[]
    for a,rs in groups.items():
        for scale in (.5,1.,2.):
            clean=[]
            for r in rs:
                o=by_id[r['object_id']]
                damage=r['force_N']>o['max_safe_squeeze_N']*scale+1e-9 or (o['max_squash_mm']>0 and r['max_squash_mm']>o['max_squash_mm']*scale)
                clean.append(r['success'] and not damage)
            sensitivity.append(dict(arm=a,threshold_scale=scale,clean_pct=100*np.mean(clean)))
    write_csv(root/'damage_sensitivity.csv',sensitivity)
    lookup={(r['arm'],r['object_id']):r for r in objectstats}
    pairs=[('brick_real','brick_foam'),('opaque_empty','opaque_full'),('ball_hollow','ball_solid'),('egg_raw','egg_boiled')]
    tricks=[]
    for a in arms:
        cells=[' / '.join(f"{lookup[a,i]['clean_pct']:.0f}" for i in pair) for pair in pairs]
        rs=[r for r in groups[a] if r['trick_pair']]
        tricks.append([a,*cells,f"{100*np.mean([r['success_without_damage'] for r in rs]):.1f}"])
    kinds={s['arm']:s.get('kind','lm') for s in specs}
    carms=[a for a in modelarms if kinds[a]=='lm']
    nativearms=[a for a in carms if met[a]['native_valid_objects']>0]
    best=max(nativearms,key=lambda a:met[a]['clean_pct']) if nativearms else None
    small=min((s for s in specs if s['arm'] in nativearms),key=lambda s:s['params_m'],default=None)
    tiny=[a for a in carms if next(s for s in specs if s['arm']==a)['params_m']<=31]
    skipped=[(a,s.get('reason','unknown')) for a,s in statuses.items() if s.get('status')!='complete']
    statlines=[]
    for s in specs:
        a=s['arm'];status=statuses.get(a,dict(status='not run'))
        if a in met:
            count=status.get('parameter_count') or (int(s['params_m']*1e6) if s.get('params_m') is not None else 'undisclosed')
            load=status.get('load_s');statlines.append([a,count,status.get('device','?'),status.get('dtype','?'),f'{load:.2f}' if load is not None else '—'])
    material_arm=next((a for a in modelarms if kinds[a]=='material'),None)
    material_metrics=json.loads((root/'material_metrics.json').read_text()) if material_arm else None
    cloud_arm=next((s['arm'] for s in specs if s.get('kind')=='sol_multiplier'),None)
    multiplier_rows=[]
    for a,index in estimates.items():
        for oid,r in index.items():
            if 'grasp_mult' in r:multiplier_rows.append(dict(arm=a,object_id=oid,grasp_mult=r['grasp_mult'],lift_mult=r['lift_mult'],material_class=r.get('material_class',''),reason=r.get('multiplier_reason','')))
    write_csv(root/'multipliers.csv',multiplier_rows)
    key_rows=[]
    for category,arm in [('A fixed','vision-only-fixed'),('B size','vision-only-size'),('C best native-JSON LM',best),('C smallest with any valid JSON',small['arm'] if small else None),('E material classifier',material_arm),('F GPT-6.1-Sol multipliers',cloud_arm),('D true-property rule','oracle')]:
        if arm in met:
            m=met[arm];key_rows.append([category,arm,f"{m['success_pct']:.1f}",f"{m['damage_pct']:.1f}",f"{m['clean_pct']:.1f}",f"{m['excess_force_ratio']:.2f}"])
        else:key_rows.append([category,arm or 'none','—','—','—','skipped / unavailable'])
    write_csv(root/'key_comparison.csv',[dict(zip(['category','arm','success_pct','damage_pct','clean_pct','excess_force_ratio'],r)) for r in key_rows])
    addendum_lines=[]
    material_vs_cloud=None
    if material_arm and cloud_arm in met:
        difference=100*(objectmeans[material_arm]-objectmeans[cloud_arm]);interval=np.percentile(difference[indices].mean(axis=1),[2.5,97.5])
        material_vs_cloud=dict(material_arm=material_arm,general_model_arm=cloud_arm,delta_clean_pp=float(difference.mean()),ci_low_pp=float(interval[0]),ci_high_pp=float(interval[1]))
        write_csv(root/'material_vs_gpt.csv',[material_vs_cloud])
    material_vs_c=None
    if material_arm and best:
        difference=100*(objectmeans[material_arm]-objectmeans[best]);interval=np.percentile(difference[indices].mean(axis=1),[2.5,97.5])
        material_vs_c=dict(material_arm=material_arm,general_lm_arm=best,delta_clean_pp=float(difference.mean()),ci_low_pp=float(interval[0]),ci_high_pp=float(interval[1]))
        write_csv(root/'material_vs_lm.csv',[material_vs_c])
    if material_metrics:
        mm=material_metrics
        addendum_lines=[
            '## Addendum: material classification versus general models',
            table(['Requested arm','Implementation','Success %','Damage %','Clean %','Excess ×'],key_rows),
            f"E: frozen [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) encoder ({mm['embedding_parameters']:,} parameters), documented mean pooling + normalized embeddings, trained multinomial logistic regression ({mm['logistic_parameters']:,} parameters). {mm['training_examples']} model-labelled household training objects; normalized exact name overlap with test set: zero. Encoder frozen; labels never fitted on test objects. Supervised split disjoint, pretraining corpus not guaranteed disjoint.",
            f"Held-out material accuracy: **{100*mm['accuracy']:.1f}% ({round(mm['accuracy']*len(objects))}/{len(objects)})**. Taxonomy covers {mm['known_class_count']}/{len(objects)}; soap/ice have no matching class and count as errors. Accuracy on covered objects: {100*mm['known_class_accuracy']:.1f}%. Training accuracy {100*mm['training_accuracy']:.1f}%. Per-object predictions and confusion matrix saved. Hidden real/foam brick, empty/full bottle and hollow/solid ball have contradictory labels for identical inputs, limiting possible accuracy.",
            '16 material+structure classes. Density, μ, fill factor, hardness/fragility ranks all author estimates in material_classes.csv. Iron/solid steel hardness rank 100. Ranks are ordinal labels, not measured population percentiles. Stiffness = 10^(2 + 4 hardness/100); safe force = 500 × 10^(-3 fragility/100) N. Mass = class density × box volume × fill factor. Same safety-2 force rule and cap. No grasp-result optimization. Table authored after initial baseline run; no blind preregistration claimed.',
            'E writes grasp_mult = F_E/F_B and lift_mult = m_E/m_B. F requests those multipliers directly, in fresh empty working directories, read-only sandbox, tools disabled, stdin closed, no parent transcript or ground truth. Native CLI events audited for unexpected tool use; raw responses/cache at llm_cache/gpt61sol.json. Remote CLI startup/network time is not comparable to local-only inference time. Service parameter count/precision undisclosed, alias not immutable. F does not predict μ, stiffness or safe-force threshold: those property errors stay unreported rather than invented. lift_mult is a mass diagnostic; same scripted lift controller stays in every arm.',
            (f"Observed E versus best native-JSON C: {met[material_arm]['clean_pct']:.1f}% versus {met[best]['clean_pct']:.1f}% clean success. " if best else '')+(f"Cached F completed: {met[cloud_arm]['clean_pct']:.1f}% clean. E−F = {material_vs_cloud['delta_clean_pp']:+.1f} points, bootstrap interval [{material_vs_cloud['ci_low_pp']:+.1f}, {material_vs_cloud['ci_high_pp']:+.1f}]. Material arm does not match cached general-model score here; training/protocol differ." if cloud_arm in met else 'F clean CLI failed before model response; no material-versus-GPT-6.1-Sol verdict possible. Cached error identifies app-server initialization permission failure.'),
            f"E lowers damage versus B ({met[material_arm]['damage_pct']:.1f}% versus {met['vision-only-size']['damage_pct']:.1f}%) but also lowers successful holds ({met[material_arm]['success_pct']:.1f}% versus {met['vision-only-size']['success_pct']:.1f}%). Clean-score difference versus best C: {material_vs_c['delta_clean_pp']:+.1f} points, bootstrap interval [{material_vs_c['ci_low_pp']:+.1f}, {material_vs_c['ci_high_pp']:+.1f}]. Nearby point scores do not establish equivalence." if material_vs_c else '',
            'F provenance: initial clean calls launched by primary agent failed app-server initialization with Operation not permitted. SOL_ARM_NOTE.md confirms Claude ran cloud_layer.run_sol unchanged outside Codex sandbox and supplied successful cache. Primary agent independently audited all 32 recorded prompts, requested model/read-only flags, still-empty directories, no-tool event streams, JSON replies and force arithmetic. Audit passed (llm_cache/gpt61sol_audit.json); all 360 independently recomputed physics trials also match Claude’s external CSV. Cached scores included with this provenance limitation; fresh same-session API execution was not independently reproduced. Earlier failed probes retained; no parent-authored task answers used.',
            'E fixes empty paper cup, knife, dumbbell and real brick versus B, but loses avocado, sponge, stress ball and hollow ball. Shared soft-fruit cap (~1.41 N) undergrips avocado/tomato; low foam-density prior undergrips sponge/stress ball. These are failures relative to assumed benchmark truths.',
            'E egg outcome: predicted '+estimates[material_arm]['egg_raw']['material_class']+' (author label brittle_shell); raw / boiled clean success '+str(round(lookup[material_arm,'egg_raw']['clean_pct']))+'% / '+str(round(lookup[material_arm,'egg_boiled']['clean_pct']))+'%. Correct outcome can coexist with incorrect material label. E objects with incomplete clean success: '+', '.join(o['object_id'] for o in objects if lookup[material_arm,o['object_id']]['clean_pct']<100)+'.',
            'Circularity caveat: same GPT model family authored estimated object ground truth and supplied F answers. No ground-truth file access occurred in recorded calls, but shared priors can favor F. Confidence intervals do not cover this bias or ground-truth uncertainty; measured specimens required before physical-capability claims.',
            'Optional ~4M BERT arm not run. E is a supervised classifier plus hand-authored physical priors; C is zero-shot property generation. This compares complete systems, not equal training data or isolated reasoning ability.',
        ]
    conclusions=[
        f"{len(objects)} objects; {trials} paired trials each, {len(arms)} completed arms.",
        f"Clean lifts: fixed {met['vision-only-fixed']['clean_pct']:.1f}%; size-only {met['vision-only-size']['clean_pct']:.1f}%; oracle {met['oracle']['clean_pct']:.1f}%.",
        f"Best C property-JSON LM: {best}, {met[best]['clean_pct']:.1f}% clean; {met[best]['clean_pct']-met['vision-only-size']['clean_pct']:+.1f} points versus size-only." if best else 'No native property JSON from any completed LM.',
        f"Smallest LM with any valid JSON: {small['arm']}; failure rate {met[small['arm']]['parse_fail_pct']:.1f}%. Any-valid does not mean reliable." if small else 'No smallest working LM established.',
        'All three tiny instruct probes failed JSON on every object; their scores come entirely from fallback.' if tiny and all(met[a]['parse_fail_pct']==100 for a in tiny) else 'Tiny-model reliability varies; see parse-failure table.',
        f"22M material classifier: {met[material_arm]['clean_pct']:.1f}% clean; held-out class accuracy {100*material_metrics['accuracy']:.1f}%." if material_metrics else 'Material classifier unavailable; see skip reason.',
        f"Audited cached GPT arm: {met[cloud_arm]['clean_pct']:.1f}% clean; +{met[cloud_arm]['clean_pct']-met['vision-only-size']['clean_pct']:.1f} points versus size-only." if cloud_arm in met else 'Clean GPT multiplier call blocked by runtime permissions; no score invented.',
        'Same name/size cannot reveal hidden material or contents; shared safe force still works for some pairs.',
        'Stiffness output never changes force here; no stiffness-reasoning benefit established.',
        'Same-family estimated truth may favor GPT. Need measured objects and real-robot trials; minimum useful size remains unknown.'
    ]
    config=json.loads((root/'run_config.json').read_text());env=json.loads((root/'environment.json').read_text())
    oracle_failed=[r for r in groups['oracle'] if not r['success_without_damage']]
    infeasible=sum(r['true_mass_kg']*9.81/(2*r['true_mu'])>float(r['true_max_safe_squeeze_N']) for r in oracle_failed)
    lines=[
        '# Reasoning layer vs vision-only: measured simulation run',
        f"{len(objects)} objects × {len(arms)} completed arms × {trials} trials = **{len(raw):,} MuJoCo trials**. Seed {config['seed']}. No LM fine-tuning, prompt search, or invented model output. Addendum E trains only logistic regression on disjoint labels.",
        '**Small-LM result:** '+(f"Best C arm with any native property JSON {best}: {met[best]['clean_pct']:.1f}% clean success; size-only {met['vision-only-size']['clean_pct']:.1f}%; fixed {met['vision-only-fixed']['clean_pct']:.1f}%. Difference {met[best]['clean_pct']-met['vision-only-size']['clean_pct']:+.1f} percentage points versus size-only. This run does not isolate parameter count from model family/training." if best else 'No valid model estimates; no measured reasoning contribution.'),
        (f"**Main result:** Audited cached GPT multiplier arm: {met[cloud_arm]['clean_pct']:.1f}% clean, {met[cloud_arm]['clean_pct']-met['vision-only-size']['clean_pct']:+.1f} points versus B; Claude-provided clean-call cache, provenance/audit below. Estimated truth authored by same model family: possible circularity." if cloud_arm in met else ''),
        (f"E material arm: {met[material_arm]['clean_pct']:.1f}% clean, {met[material_arm]['clean_pct']-met['vision-only-size']['clean_pct']:+.1f} points versus B; exploratory interval shown below." if material_arm else ''),
        'Standalone size-scaling figure: [scaling.png](scaling.png), [scaling.svg](scaling.svg). Lines connect checkpoints within families; no fitted scaling law.',
        '## Main table',
        'Success = held near 10 cm without losing bilateral support during final 0.5 s. Clean = success AND no damage. Force = commanded normal force per finger. Excess = arithmetic mean F / (randomized m g / (2 μ)); values below 1 can result from safety caps. Low excess with many drops means undergripping, not useful efficiency. Parse failure uses all objects; E parse-failure is not applicable (no text generation); latency uses unique uncached semantic inputs, includes failed replies, excludes downloads/load and two-token warm-up.',
        table(['Arm','N','Success %','Damage %','Clean %','Mean excess ×','Parse fail %','Mean / median s'],[
            [m['arm'],m['n'],f"{m['success_pct']:.1f}",f"{m['damage_pct']:.1f}",f"{m['clean_pct']:.1f}",f"{m['excess_force_ratio']:.2f}",f"{m['parse_fail_pct']:.1f}" if m['parse_fail_pct'] is not None else '—',f"{m['latency_mean_s']:.2f} / {m['latency_median_s']:.2f}" if m['latency_mean_s'] is not None else '—'] for m in metrics]),
        '## Trick pairs, reported separately',
        'Cells = clean success % for first / second member. Each member has identical input name and size. Physical identities below appear only in simulator/report. Hidden truth cannot be inferred; some pairs still admit one common safe force. Real/foam brick nominal safe force intervals do not overlap. Names “foam”, “full”, “solid”, “raw” are never leaked to model on these pairs.',
        table(['Arm','Real / foam brick','Empty / full opaque bottle','Hollow / solid ball','Raw / boiled egg','All tricks %'],tricks),
        '## Per-property error',
        'Mean absolute natural-log ratio |ln(estimate / nominal truth)|; 0 exact, 0.69 ≈ 2× error. Non-fallback property estimates only below; invalid C/F replies excluded, counts explicit. E properties come from class table, not generated JSON. Best-C comparison excludes arms with zero valid estimates; those reproduce fallback baseline exactly. property_errors.csv also records fallback-effective errors and signed log ratios. Different valid subsets prevent direct like-for-like error ranking across models. Most property truths are assumptions; errors are benchmark agreement, not verified physical accuracy.',
        table(['Model','Valid / objects','Mass','μ','Stiffness','Safe squeeze'],error_table),
        'Mass and μ set F = 2 m g / (2 μ). Safe squeeze caps F. Stiffness is requested and scored but unused by controller: causal force contribution exactly zero. Ground-truth stiffness affects contact/damage only. No per-property causal improvement claimed.',
        '## Paired change versus size-only',
        'Clean-success difference, percentage points; 95% object-cluster bootstrap interval (4,000 resamples). Ten randomized trials are not ten independent objects. Intervals describe this assumed benchmark; no correction for choosing best model or multiple comparisons.',
        table(['Model','Change pp','95% interval pp'],[[r['arm'],f"{r['delta_clean_pp']:+.1f}",f"[{r['ci_low_pp']:+.1f}, {r['ci_high_pp']:+.1f}]"] for r in comparisons]),
        *addendum_lines,
        '## Hardware and model status',
        f"MuJoCo {env['packages']['mujoco']}; Python {platform_python(env['python'])}; {env['machine']}. MPS available at simulation: {env.get('mps_available_at_simulation', False)}. Actual inference devices in table; cached replies retain original device/timing. Worker selects backend per model; CPU fallback used where local GPU unavailable. CPU uses four threads per LM in isolated processes; E uses two threads. Background downloads, physics and classifier jobs can contend for resources. CPU timings are descriptive, not isolated benchmarks or M1 GPU latency.",
        table(['Model','Actual parameters','Device','Precision','Load s'],statlines),
        '\n'.join(f'- Skipped **{a}**: {reason.splitlines()[-1]}' for a,reason in skipped) if skipped else 'No skipped model.',
        'Tiny-model search also found [AhiskaAI instruct](https://huggingface.co/AhiskaAI/AhiskaAI-10M-Experimental-v0.1-Instruct) (~10.3M; Turkish-oriented alignment), [TinyStories instruct](https://huggingface.co/Raising-an-llm/tinystories-30m-instruct) (~26.2M; story-specific training) and [Stentor instruct](https://huggingface.co/StentorLabs/Stentor-30M-Instruct) (~30.4M; just above strict 30M bound). All attempted with same property prompt. Their actual JSON performance is above. Search did not establish absence of other usable 10–30M models. 10–20M result applies only to tested checkpoint and English prompt.',
        '## Ten-line conclusion',
        '\n'.join(f'{i}. {s}' for i,s in enumerate(conclusions,1)),
        '## Method and caveats',
        '- 36 objects chosen to cover requested cases plus all 12 DeliGrasp specimens. Those 12 nominal masses and grasp widths are cited from [Table 1](https://arxiv.org/html/2403.07832v3#S3.T1); other dimensions, all friction, stiffness and damage limits are estimates. Citation means measured in original paper, not measured here. Each numeric field has source marker in objects.csv.',
        '- Ground-truth m varies uniformly ±10%, μ ±20%; shared object/trial draws across arms. Models see nominal name and dimensions once. Oracle sees randomized m and μ plus true nominal damage limit, so has more information. Oracle is reference under prescribed force rule, not optimized mathematical upper bound.',
        f'- Oracle clean failures: {len(oracle_failed)}/{len(groups["oracle"])}; {infeasible} have static minimum force above true safe limit. Oracle receives privileged truth but cannot safely hold such trials under this rule.',
        '- Scripted symmetric box gripper; all objects are box proxies, including balls, handles, food and cups. Perfect pose and dimensions, no real detector, perception noise, reasoning trace, grasp planning, tactile policy or fracture dynamics.',
        '- Reference model extended with explicit object–pad contact pairs, so slippery μ is not overwritten by MuJoCo geom friction mixing. Fingers start 0.1 mm from surfaces, force ramps over 0.3 s; elliptic cone, impratio 10, noslip 10, 1 ms timestep. Lift command 10 cm over 1 s; final object rise ≥9 cm, relative slip ≤1 cm and bilateral contacts throughout final 0.5 s.',
        '- Softness uses reference negative-solref contact proxy. MuJoCo solref stiffness is acceleration-space and impedance-scaled, not directly calibrated material N/m; nominal CSV stiffness only controls this approximation. Squash = lost pad aperture, sampled every 5 ms, not real object strain. See [MuJoCo solver/contact documentation](https://mujoco.readthedocs.io/en/stable/modeling.html#solver-parameters).',
        '- damage_sensitivity.csv rescales assumed force/squash damage limits by 0.5× and 2× on same trajectories, holding policy forces fixed. It measures label sensitivity, not a retuned oracle.',
        '- Damage labels use commanded squeeze above true safe threshold OR aperture squash above true limit; damage does not physically break object. Commanded force, measured mean and peak normal forces remain in results.csv; transient stress damage beyond this rule is not modeled. Zero squash threshold denotes force-only rule.',
        '- C arms use same prompt and 160-token budget, greedy decoding (temperature 0 equivalent), model-native chat templates; story suffix only where no chat template. Strict four-key finite-positive numeric schema; optional prose/fences stripped by JSON-object extraction; no repair or value clipping. Invalid reply uses whole size baseline, including no damage cap. Estimates cached across trials; trick inputs share replies.',
        '- Tiny probes have different training objectives and language alignment. Small checkpoints float32, larger checkpoints float16; requested 3B 4-bit arm skipped if unavailable. Family, training, numeric precision and sample choice confound pure size scaling. No minimum useful parameter count established by this single run. JSON failures mix physical knowledge with schema-following ability; failure does not prove absent physical knowledge. A/B use generic baselines; E supplies trained classification plus class-table priors. No learned-force policy or C prompt tuning tested.',
        f"- MuJoCo warning count across trials: {sum(r['physics_warnings'] for r in raw)}. Download revisions pinned in models.json; raw replies, failure reasons, timing and full environment saved. Reproduction instructions in README.md.",
    ]
    main_headline=next((line for line in lines if line.startswith('**Main result:**')),None)
    if main_headline:lines.remove(main_headline);lines.insert(2,main_headline)
    from plotting import plot_scaling
    plot_scaling(root,metrics,specs,statuses,objectmeans,indices)
    (root/'summary.md').write_text('\n\n'.join(lines)+'\n')
    print('Wrote summary.md and audit CSVs.',flush=True)

def platform_python(s):return s.split()[0]
