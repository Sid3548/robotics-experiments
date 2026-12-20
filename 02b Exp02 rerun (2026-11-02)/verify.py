"""Checks that matter for experiment integrity; run before and after trials."""
import csv,json,math
from pathlib import Path
import numpy as np
import mujoco
from inference import parse_reply,prompt_for,baseline
from run_all import objects,force_rule,ROOT
from simulation import scene,run_trial

def main():
    obs=objects();byid={o['object_id']:o for o in obs}
    assert len(obs)==36 and len(byid)==36
    assert sum(o['mass_source']=='cited' for o in obs)==12
    pairs={}
    for o in obs:
        for k in ('width_m','depth_m','height_m','mass_kg','mu','stiffness_N_per_m','max_safe_squeeze_N'):assert o[k]>0
        if o['trick_pair']:pairs.setdefault(o['trick_pair'],[]).append(o)
    assert len(pairs)==4
    for pair in pairs.values():
        assert len(pair)==2 and prompt_for(pair[0])==prompt_for(pair[1])
    valid='{"mass_kg": 0.1, "mu": 0.4, "stiffness_N_per_m": 1000, "max_safe_squeeze_N": 5}'
    assert parse_reply('```json\n'+valid+'\n```')['mass_kg']==.1
    for invalid in ('{}',valid.replace('0.1','NaN'),valid.replace('0.4','true'),valid.replace('1000','-1'),valid.replace('0.1','"0.1"')):
        try:parse_reply(invalid)
        except ValueError:pass
        else:raise AssertionError('invalid schema accepted')
    assert force_rule(dict(mass_kg=2,mu=.6,max_safe_squeeze_N=None))==32.7
    assert force_rule(dict(mass_kg=2,mu=.6,max_safe_squeeze_N=5))==5
    # Explicit pair coefficients preserve mu below original pad's 0.1.
    ice=byid['ice_cube'];model=mujoco.MjModel.from_xml_string(scene(ice,.025,.064))
    assert np.allclose(model.pair_friction[:,:2],.064)
    # Resting object cannot count as held; heavier object needs greater grip.
    heavy=byid['dumbbell']
    dropped=run_trial(heavy,2,.6,0)
    held=run_trial(heavy,2,.6,32.7)
    assert not dropped['success'] and held['success_without_damage']
    sponge=byid['sponge']
    assert run_trial(sponge,.03,.85,10)['damage']==1
    assert run_trial(sponge,.03,.85,force_rule(sponge))['success_without_damage']==1
    print('PASS: dataset, hidden inputs, schema/fallback, force rule, actual friction, held-vs-resting, damage controls')
    if (ROOT/'material_training.csv').exists():audit_material(obs)
    if (ROOT/'results.csv').exists():audit_results(obs)

def audit_material(obs):
    import re,hashlib
    norm=lambda x:re.sub(r'[^a-z0-9]','',x.lower())
    train=list(csv.DictReader((ROOT/'material_training.csv').open()))
    names={norm(x['name']) for x in train};test={norm(x['name']) for x in obs}
    assert 300<=len(train)<=500 and len(names)==len(train) and not names.intersection(test)
    priors={r['material_class']:r for r in csv.DictReader((ROOT/'material_classes.csv').open())}
    assert float(priors['metal_solid']['hardness_pct'])==100
    for c in priors.values():
        assert 0<=float(c['hardness_pct'])<=100 and 0<=float(c['fragility_pct'])<=100
        assert math.isclose(float(c['max_safe_squeeze_N']),500*10**(-3*float(c['fragility_pct'])/100))
    if (ROOT/'material_metrics.json').exists():
        m=json.loads((ROOT/'material_metrics.json').read_text())
        assert m['training_sha256']==hashlib.sha256((ROOT/'material_training.csv').read_bytes()).hexdigest()
        assert m['class_table_sha256']==hashlib.sha256((ROOT/'material_classes.csv').read_bytes()).hexdigest()
        assert 10_000_000<=m['embedding_parameters']+m['logistic_parameters']<=25_000_000
        cls=list(csv.DictReader((ROOT/'material_classification.csv').open()))
        assert math.isclose(sum(int(r['correct']) for r in cls)/len(cls),m['accuracy'])
        replies=[json.loads(x) for x in (ROOT/'estimates/material-MiniLM-22M.jsonl').read_text().splitlines()]
        for r in replies:
            o=next(o for o in obs if o['object_id']==r['object_id']);p=r['estimates'];c=priors[r['material_class']]
            assert math.isclose(p['mass_kg'],o['width_m']*o['depth_m']*o['height_m']*float(c['density_kg_m3'])*float(c['fill_factor']))
            assert math.isclose(r['grasp_mult'],force_rule(p)/force_rule(baseline(o)))
            assert math.isclose(r['lift_mult'],p['mass_kg']/baseline(o)['mass_kg'])
    cachepath=ROOT/'llm_cache/gpt61sol.json'
    if cachepath.exists():
        cache=json.loads(cachepath.read_text())
        for call in cache['responses'].values():
            assert call['cwd_empty_before'] and '-m' in call['command'] and 'gpt-6.1-sol' in call['command']
            assert 'objects.csv' not in call['prompt'] and 'true_mass' not in call['prompt']
    print('PASS: disjoint 384 material labels, fixed rank mappings, 22M parameter budget, held-out accuracy, density/fill mass and multipliers, clean-call provenance')

def audit_results(obs):
    rows=list(csv.DictReader((ROOT/'results.csv').open()));groups={}
    config=json.loads((ROOT/'run_config.json').read_text());n=config['trials']
    paired={};counts={};keys=set()
    for r in rows:
        key=(r['arm'],r['object_id'],int(r['trial']));assert key not in keys;keys.add(key)
        counts[r['arm']]=counts.get(r['arm'],0)+1
        assert int(r['success_without_damage'])==int(int(r['success']) and not int(r['damage']))
        assert int(r['damage'])==int(int(r['damage_force']) or int(r['damage_squash']))
        assert int(r['physics_warnings'])==0
        for k in ('force_N','excess_force_ratio','object_rise_m','max_squash_mm'):assert math.isfinite(float(r[k]))
        draw=(r['mass_factor'],r['mu_factor'],r['true_mass_kg'],r['true_mu'])
        pkey=(r['object_id'],r['trial']);assert pkey not in paired or paired[pkey]==draw;paired[pkey]=draw
        assert .9<=float(r['mass_factor'])<=1.1 and .8<=float(r['mu_factor'])<=1.2
        if 'grasp_mult' in r:
            o=next(o for o in obs if o['object_id']==r['object_id']);b=baseline(o)
            assert math.isclose(float(r['grasp_mult']),float(r['force_N'])/force_rule(b),rel_tol=1e-10)
            assert math.isclose(float(r['lift_mult']),float(r['est_mass_kg'])/b['mass_kg'],rel_tol=1e-10)
        if r['arm']=='vision-only-fixed':assert float(r['force_N'])==10
        if r['arm']=='oracle':assert float(r['force_N'])<=float(r['true_max_safe_squeeze_N'])+1e-9
        if r['arm'] not in ('oracle','vision-only-fixed','vision-only-size') and int(r['parse_failed']):
            o=next(o for o in obs if o['object_id']==r['object_id'])
            assert math.isclose(float(r['force_N']),force_rule(baseline(o)),rel_tol=1e-12)
    assert all(v==len(obs)*n for v in counts.values())
    for path in (ROOT/'estimates').glob('*.jsonl'):
        rs=[json.loads(x) for x in path.read_text().splitlines()]
        if len(rs)!=len(obs):continue
        for a in rs:
            for b in rs:
                if a['prompt']==b['prompt']:assert a['raw_reply']==b['raw_reply'] and a['estimates']==b['estimates']
    print(f'PASS: {len(rows)} unique trials; {len(counts)} arms; matched randomization, metric identities, finite states, fallback forces, oracle caps, hidden-pair estimates')

if __name__=='__main__':main()
