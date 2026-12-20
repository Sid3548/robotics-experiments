#!/usr/bin/env python3
"""One-command reproduction. All writes and caches remain in this folder."""
import argparse,csv,hashlib,json,os,platform,subprocess,sys,time,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
for key,rel in {'HF_HOME':'.cache/huggingface','XDG_CACHE_HOME':'.cache','MPLCONFIGDIR':'.cache/matplotlib','TMPDIR':'.tmp'}.items():
    p=ROOT/rel;p.mkdir(parents=True,exist_ok=True);os.environ[key]=str(p)
os.environ['HF_HUB_DISABLE_XET']='1'
os.environ['TOKENIZERS_PARALLELISM']='false'
os.environ['PYTHONDONTWRITEBYTECODE']='1'

def bootstrap():
    venv=ROOT/'.venv';exe=venv/'bin/python'
    if Path(sys.prefix).resolve()!=venv.resolve():
        if not exe.exists():subprocess.run([sys.executable,'-m','venv',str(venv)],check=True)
        subprocess.run([str(exe),'-m','pip','install','--no-cache-dir','-r',str(ROOT/'requirements.txt')],check=True)
        os.execv(str(exe),[str(exe),str(ROOT/'run_all.py'),*sys.argv[1:]])

def objects():
    out=list(csv.DictReader((ROOT/'objects.csv').open()))
    for o in out:
        for k in ('width_m','depth_m','height_m','mass_kg','mu','stiffness_N_per_m','max_safe_squeeze_N','max_squash_mm'):o[k]=float(o[k])
    return out

def force_rule(p):
    f=p['mass_kg']*9.81/p['mu']
    if p.get('max_safe_squeeze_N') is not None:f=min(f,p['max_safe_squeeze_N'])
    return min(f,500.)

def write_csv(path,rows):
    if not rows: return
    temp=path.with_name('.'+path.name+'.tmp')
    with temp.open('w',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
    temp.replace(path)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--phase',choices=['all','infer','sim','report'],default='all')
    ap.add_argument('--models',help='comma-separated arm names; default all manifest models')
    ap.add_argument('--worker',help=argparse.SUPPRESS)
    ap.add_argument('--trials',type=int,default=10)
    ap.add_argument('--seed',type=int,default=20261030)
    args=ap.parse_args();bootstrap()
    if args.trials<1:ap.error('--trials must be positive')
    from inference import baseline,estimate_model,PROPS,PROMPT,MAX_TOKENS
    obs=objects();specs=json.loads((ROOT/'models.json').read_text())
    (ROOT/'estimates').mkdir(exist_ok=True);(ROOT/'logs').mkdir(exist_ok=True)
    if args.worker:
        spec=next(s for s in specs if s['arm']==args.worker)
        out=ROOT/'estimates'/f"{spec['arm']}.jsonl"
        try:
            if spec.get('kind')=='material':
                from material_layer import run_material
                run_material(spec,obs,out)
            elif spec.get('kind')=='sol_multiplier':
                from cloud_layer import run_sol
                run_sol(spec,obs,out)
            else:estimate_model(spec,obs,out)
        except Exception as e:
            status=dict(status='skipped',repo=spec['repo'],revision=spec['revision'],reason=f'{type(e).__name__}: {e}')
            out.with_suffix('.status.json').write_text(json.dumps(status,indent=2))
            traceback.print_exc();return 2
        return 0
    selected=[s for s in specs if not args.models or s['arm'] in args.models.split(',')]
    if args.models and set(args.models.split(','))!={s['arm'] for s in selected}:ap.error('unknown model arm')
    config=dict(seed=args.seed,trials=args.trials,prompt=PROMPT,max_tokens=MAX_TOKENS,
                objects_sha256=hashlib.sha256((ROOT/'objects.csv').read_bytes()).hexdigest(),
                model_manifest_sha256=hashlib.sha256((ROOT/'models.json').read_bytes()).hexdigest())
    for extra in ('material_training.csv','material_classes.csv','material_test_labels.csv'):
        if (ROOT/extra).exists():config[extra+'_sha256']=hashlib.sha256((ROOT/extra).read_bytes()).hexdigest()
    # Never silently reuse replies when input schema or generation settings change.
    old=json.loads((ROOT/'run_config.json').read_text()) if (ROOT/'run_config.json').exists() else config
    guard_keys=['prompt','max_tokens','objects_sha256']+[k for k in config if k.endswith('.csv_sha256') and k in old]
    if any(old.get(k)!=config[k] for k in guard_keys):
        raise RuntimeError('inputs changed; archive/remove estimates and run_config.json before rerun')
    (ROOT/'run_config.json').write_text(json.dumps(config,indent=2))
    if args.phase in ('all','infer'):
        for spec in selected:
            statuspath=ROOT/'estimates'/f"{spec['arm']}.status.json"
            if statuspath.exists() and json.loads(statuspath.read_text()).get('status')=='complete':
                print('Cached complete:',spec['arm'],flush=True);continue
            log=ROOT/'logs'/f"{spec['arm']}.log"
            print('Start',spec['arm'],'log:',log.name,flush=True)
            with log.open('a') as f:
                try:
                    result=subprocess.run([sys.executable,str(ROOT/'run_all.py'),'--worker',spec['arm']],stdout=f,stderr=subprocess.STDOUT,timeout=7200)
                    if result.returncode and (not statuspath.exists() or json.loads(statuspath.read_text()).get('status') not in ('complete','skipped')):
                        statuspath.write_text(json.dumps(dict(status='skipped',reason=f'worker exit {result.returncode}; see {log.name}')))
                except subprocess.TimeoutExpired:
                    statuspath.write_text(json.dumps(dict(status='skipped',reason='worker exceeded 7200 s')))
            print(statuspath.read_text() if statuspath.exists() else 'No status',flush=True)
    if args.phase=='infer':return 0
    import numpy as np
    from simulation import run_trial
    estimates={}
    for spec in selected:
        p=ROOT/'estimates'/f"{spec['arm']}.jsonl";status=p.with_suffix('.status.json')
        if p.exists() and status.exists() and json.loads(status.read_text()).get('status')=='complete':
            rows=[json.loads(x) for x in p.read_text().splitlines()];index={x['object_id']:x for x in rows}
            if any(x['revision']!=spec['revision'] for x in rows):raise RuntimeError('cached model revision changed')
            if set(index)!={o['object_id'] for o in obs}:raise RuntimeError('incomplete estimates')
            estimates[spec['arm']]=index
    if args.phase in ('all','sim'):
        rng=np.random.default_rng(args.seed);draws=[];results=[]
        sim_manifest=dict(seed=args.seed,trials=args.trials,objects_sha256=config['objects_sha256'],
                          simulation_sha256=hashlib.sha256((ROOT/'simulation.py').read_bytes()).hexdigest())
        manifest_path=ROOT/'simulation_manifest.json';reuse={};physics_calls=0
        if manifest_path.exists() and json.loads(manifest_path.read_text())==sim_manifest and (ROOT/'results.csv').exists():
            for row in csv.DictReader((ROOT/'results.csv').open()):
                reuse[(row['object_id'],int(row['trial']),row['arm'])]=row
        if not manifest_path.exists() or json.loads(manifest_path.read_text())!=sim_manifest:
            (ROOT/'results.csv').write_text('')
        manifest_path.write_text(json.dumps(sim_manifest,indent=2))
        arms=['vision-only-fixed','vision-only-size',*estimates,'oracle']
        for o in obs:
            for trial in range(args.trials):
                mf=float(rng.uniform(.9,1.1));uf=float(rng.uniform(.8,1.2))
                mass=o['mass_kg']*mf;mu=o['mu']*uf
                draws.append(dict(object_id=o['object_id'],trial=trial,mass_factor=mf,mu_factor=uf))
                for arm in arms:
                    if arm=='oracle': p={k:o[k] for k in PROPS};p.update(mass_kg=mass,mu=mu)
                    elif arm in estimates:p=estimates[arm][o['object_id']]['estimates']
                    else:p=baseline(o)
                    f=10. if arm=='vision-only-fixed' else (estimates[arm][o['object_id']]['command_force_N'] if arm in estimates and 'command_force_N' in estimates[arm][o['object_id']] else force_rule(p))
                    cached=reuse.get((o['object_id'],trial,arm))
                    if cached and all(np.isclose(float(cached[k]),v,rtol=1e-13,atol=0) for k,v in (('force_N',f),('true_mass_kg',mass),('true_mu',mu))):
                        for prop in PROPS:cached['est_'+prop]=p[prop]
                        cached['parse_failed']=int(estimates[arm][o['object_id']]['parse_failed']) if arm in estimates else 0
                        basep=baseline(o);cached['grasp_mult']=f/(basep['mass_kg']*9.81/basep['mu']);cached['lift_mult']=p['mass_kg']/basep['mass_kg']
                        results.append(cached);continue
                    r=run_trial(o,mass,mu,f);physics_calls+=1
                    row=dict(object_id=o['object_id'],name=o['name'],trick_pair=o['trick_pair'],trial=trial,arm=arm,
                             mass_factor=mf,mu_factor=uf,true_mass_kg=mass,true_mu=mu,
                             true_stiffness_N_per_m=o['stiffness_N_per_m'],true_max_safe_squeeze_N=o['max_safe_squeeze_N'],
                             est_mass_kg=p['mass_kg'],est_mu=p['mu'],est_stiffness_N_per_m=p['stiffness_N_per_m'],
                             est_max_safe_squeeze_N=p['max_safe_squeeze_N'],
                             parse_failed=int(estimates[arm][o['object_id']]['parse_failed']) if arm in estimates else 0,
                             **r)
                    basep=baseline(o);row['grasp_mult']=f/(basep['mass_kg']*9.81/basep['mu']);row['lift_mult']=p['mass_kg']/basep['mass_kg']
                    results.append(row)
            print('Sim complete',o['object_id'],f'{len(results)} trials',flush=True)
            # Checkpoints allow inspecting completed object groups.
            write_csv(ROOT/'results.csv',results)
        (ROOT/'randomization.json').write_text(json.dumps(draws,indent=2))
        inventory=[]
        for metadata_path in (ROOT/'models').rglob('hub_metadata.json'):
            metadata=json.loads(metadata_path.read_text())
            for entry in metadata['siblings']:
                artifact=metadata_path.parent/entry['rfilename']
                if artifact.is_file():inventory.append(dict(repo=metadata['id'],revision=metadata['sha'],filename=entry['rfilename'],bytes=artifact.stat().st_size,expected_lfs_sha256=entry.get('lfs',{}).get('sha256')))
        (ROOT/'download_inventory.json').write_text(json.dumps(dict(model_file_bytes=sum(x['bytes'] for x in inventory),files=inventory),indent=2))
        import importlib.metadata as md
        env=dict(python=sys.version,platform=platform.platform(),machine=platform.machine(),
                 packages={k:md.version(k) for k in ('mujoco','numpy','torch','transformers','mlx','mlx-lm')},
                 mps_available_at_simulation=__import__('torch').backends.mps.is_available(),result_rows=len(results),physics_trials_this_run=physics_calls,reused_trials=len(results)-physics_calls,arms=arms,run_finished=time.strftime('%Y-%m-%dT%H:%M:%S%z'))
        (ROOT/'environment.json').write_text(json.dumps(env,indent=2))
    from reporting import report
    report(ROOT,obs,selected,estimates,args.trials)
    return 0

if __name__=='__main__':sys.exit(main())
