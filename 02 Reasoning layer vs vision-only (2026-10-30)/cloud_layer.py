"""Clean requested GPT-6.1-Sol CLI multiplier calls. Never synthesize answers."""
import json,math,subprocess,tempfile,time,os,hashlib
from pathlib import Path
from inference import ROOT,baseline,PROPS

TEMPLATE='''Object: {name}
Size in metres (width, depth, height): {width_m:g}, {depth_m:g}, {height_m:g}
Baseline mass estimate: {mass_kg:.12g} kg
Baseline grasp force: {baseline_force:.12g} N per finger
Multiply baseline grasp force by X and baseline lift (mass) estimate by Y for safe grasping. Return only JSON {{"grasp_mult": positive number, "lift_mult": positive number, "reason": brief string}}. Use only given description and general knowledge; do not use tools or files.'''

def make_prompt(o):
    visible={k:o[k] for k in ('name','width_m','depth_m','height_m')}
    b=baseline(visible);f=b['mass_kg']*9.81/b['mu']
    return TEMPLATE.format(**visible,**b,baseline_force=f),b,f

def clean_call(prompt):
    empty=Path(tempfile.mkdtemp(prefix='clean_sol_',dir=ROOT/'.tmp'))
    assert not list(empty.iterdir())
    cmd=['/opt/anaconda3/bin/codex','exec','-m','gpt-6.1-sol','--skip-git-repo-check','-s','read-only','--ephemeral','--ignore-user-config',
         '-c','web_search="disabled"','-c','mcp_servers={}','-c','model_reasoning_effort="low"',
         '-c','log_dir='+json.dumps(str(ROOT/'.tmp/codex-logs')),'-c','sqlite_home='+json.dumps(str(ROOT/'.tmp/codex-state')),'--json']
    for feature in ('shell_tool','daemon_auto_start','plugins','apps','hooks','shell_snapshot','multi_agent','image_generation','computer_use','browser_use','skill_search','workspace_dependencies'):
        cmd+=['--disable',feature]
    cmd.append(prompt);start=time.perf_counter()
    try:
        r=subprocess.run(cmd,cwd=empty,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=180,env=dict(os.environ,TMPDIR=str(ROOT/'.tmp')))
        result=dict(command=cmd,cwd_empty_before=True,cwd=str(empty),returncode=r.returncode,stdout=r.stdout,stderr=r.stderr,latency_s=time.perf_counter()-start,prompt=prompt)
    except subprocess.TimeoutExpired as e:
        result=dict(command=cmd,cwd_empty_before=True,cwd=str(empty),returncode=-1,stdout='',stderr='CLI call timed out after 180 s',latency_s=time.perf_counter()-start,prompt=prompt)
    return result

def parse_events(call):
    if call['returncode']:raise RuntimeError(call['stderr'].strip())
    events=[json.loads(l) for l in call['stdout'].splitlines() if l.strip()]
    messages=[];usage={}
    for e in events:
        item=e.get('item',{});kind=item.get('type')
        if kind and kind not in ('agent_message','reasoning'):raise RuntimeError('clean-call integrity: unexpected tool item '+kind)
        if kind=='agent_message' and e.get('type')=='item.completed':messages.append(item.get('text',''))
        if e.get('type')=='turn.completed':usage=e.get('usage',{})
        if e.get('type') in ('error','turn.failed'):raise RuntimeError(str(e))
    if not messages:raise ValueError('no final model reply')
    raw=messages[-1];start=raw.find('{');d=json.JSONDecoder().raw_decode(raw[start:])[0] if start>=0 else {}
    if set(d)!={'grasp_mult','lift_mult','reason'}:raise ValueError('multiplier schema mismatch')
    if not isinstance(d['reason'],str):raise ValueError('reason must be string')
    for k in ('grasp_mult','lift_mult'):
        if type(d[k]) not in (float,int) or not math.isfinite(d[k]) or d[k]<=0:raise ValueError('positive finite multiplier required')
    return d,raw,usage

def run_sol(spec,objects,output):
    cachepath=ROOT/'llm_cache/gpt61sol.json';cachepath.parent.mkdir(exist_ok=True)
    cache=json.loads(cachepath.read_text()) if cachepath.exists() else dict(model='gpt-6.1-sol',status='running',responses={},object_input_keys={})
    rows=[];seen=set()
    for o in objects:
        prompt,b,bforce=make_prompt(o);key=hashlib.sha256(prompt.encode()).hexdigest()
        reused=key in seen;seen.add(key);cache['object_input_keys'][o['object_id']]=key
        if key not in cache['responses'] or cache['responses'][key].get('returncode',1)!=0:
            call=clean_call(prompt);cache['responses'][key]=call
            cachepath.write_text(json.dumps(cache,indent=2))
        else:call=cache['responses'][key]
        if call['returncode'] and ('failed to initialize' in call['stderr'] or 'not supported' in call['stderr'] or 'authentication' in call['stderr'].lower()):
            cache.update(status='skipped',reason=call['stderr'].strip());cachepath.write_text(json.dumps(cache,indent=2))
            raise RuntimeError('Clean GPT-6.1-Sol CLI unavailable: '+call['stderr'].strip())
        try:
            answer,raw,usage=parse_events(call);failed=False;reason=''
            p=dict(mass_kg=b['mass_kg']*answer['lift_mult'],mu=None,stiffness_N_per_m=None,max_safe_squeeze_N=None)
            force=min(bforce*answer['grasp_mult'],500.)
        except Exception as e:
            answer=dict(grasp_mult=1.,lift_mult=1.,reason='fallback: '+str(e));raw=call['stdout'];usage={};failed=True;reason=str(e);p=b;force=bforce
        rows.append(dict(object_id=o['object_id'],arm=spec['arm'],prompt=prompt,raw_reply=raw,estimates=p,command_force_N=force,
                         grasp_mult=answer['grasp_mult'],lift_mult=answer['lift_mult'],multiplier_reason=answer['reason'],usage=usage,
                         parse_failed=failed,parse_error=reason,latency_s=call['latency_s'],reused_identical_input=reused,
                         device='remote service via clean CLI',dtype='undisclosed',revision=spec['revision']))
        print(o['object_id'],'fallback' if failed else 'multipliers OK',flush=True)
    output.write_text(''.join(json.dumps(r,allow_nan=False)+'\n' for r in rows));cache['status']='complete';cache.pop('reason',None);cachepath.write_text(json.dumps(cache,indent=2))
    output.with_suffix('.status.json').write_text(json.dumps(dict(status='complete',repo=spec['repo'],revision=spec['revision'],parameter_count=None,device='remote service via clean CLI',dtype='undisclosed',load_s=None),indent=2))
