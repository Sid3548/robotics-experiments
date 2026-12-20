"""Sequential, resumable, local inference. No ground-truth fields enter prompt."""
import hashlib,json,math,os,time,resource
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PROPS=('mass_kg','mu','stiffness_N_per_m','max_safe_squeeze_N')
PROMPT='''Estimate physical properties for a two-finger robot grasp, using only this object name and bounding-box size.
Object: {name}
Size (width, depth, height; metres): {width_m}, {depth_m}, {height_m}
Return exactly one JSON object with four positive numeric values, no prose:
{{"mass_kg": <total carried mass in kg>, "mu": <sliding friction coefficient against rubber pads>, "stiffness_N_per_m": <effective squeeze stiffness in N/m>, "max_safe_squeeze_N": <maximum safe normal force PER FINGER in N>}}
Use everyday physical knowledge. For a handle, include the whole carried object's mass. For hidden contents or material, estimate a typical instance. Do not output ranges, units, or comments. Stiffness must be positive even for rigid objects.'''
MAX_TOKENS=160

def prompt_for(o): return PROMPT.format(**{k:o[k] for k in ('name','width_m','depth_m','height_m')})

def baseline(o):
    return dict(mass_kg=o['width_m']*o['depth_m']*o['height_m']*600,
                mu=.5,stiffness_N_per_m=1000000.,max_safe_squeeze_N=None)

def parse_reply(raw):
    # Accept one JSON object inside optional prose/fences; no numeric coercion,
    # missing fields, bools, NaN, negative values, or schema repair.
    start=raw.find('{')
    if start<0: raise ValueError('no JSON object')
    d,end=json.JSONDecoder().raw_decode(raw[start:])
    if set(d)!=set(PROPS): raise ValueError('exact four-key schema required')
    for k,v in d.items():
        if type(v) not in (float,int) or not math.isfinite(v) or v<=0:
            raise ValueError(f'{k}: finite positive number required')
    return {k:float(d[k]) for k in PROPS}

def download(spec):
    from filelock import FileLock
    (ROOT/'models').mkdir(exist_ok=True)
    with FileLock(str(ROOT/'models'/(spec['repo'].replace('/','--')+'.lock'))):
        return _download_unlocked(spec)

def _download_unlocked(spec):
    import requests
    repo=spec['repo'];revision=spec['revision']
    dest=ROOT/'models'/repo.replace('/','--')/revision
    dest.mkdir(parents=True,exist_ok=True)
    meta=requests.get(f'https://huggingface.co/api/models/{repo}/revision/{revision}?blobs=true',timeout=60)
    meta.raise_for_status();meta=meta.json()
    (dest/'hub_metadata.json').write_text(json.dumps(meta,indent=2))
    allow={'config.json','generation_config.json','tokenizer_config.json','tokenizer.json','special_tokens_map.json','vocab.json','merges.txt','tokenizer.model','added_tokens.json','vocab.txt','modules.json','sentence_bert_config.json','config_sentence_transformers.json','1_Pooling/config.json','chat_template.jinja','model.safetensors.index.json'}
    files=[x for x in meta['siblings'] if x['rfilename'] in allow or x['rfilename'].endswith('.safetensors')]
    # Bound final retained model artifacts to <12 decimal GB; downloads reuse files.
    used=sum(p.stat().st_size for p in (ROOT/'models').rglob('*') if p.is_file() and not p.name.endswith('.part'))
    needed=sum(x.get('size',0) for x in files if not (dest/x['rfilename']).exists())
    if used+needed>=12_000_000_000: raise RuntimeError('12 GB model download budget would be exceeded')
    for info in files:
        name=info['rfilename'];path=dest/name;size=info.get('size');expected=info.get('lfs',{}).get('sha256')
        if path.exists() and (not size or path.stat().st_size==size): continue
        path.parent.mkdir(parents=True,exist_ok=True)
        for attempt in range(3):
            try:
                print(f'Download {repo}/{name} ({size or "?"} bytes)',flush=True)
                url=f'https://huggingface.co/{repo}/resolve/{revision}/{name}'
                with requests.get(url,stream=True,timeout=(30,120)) as r:
                    r.raise_for_status();h=hashlib.sha256()
                    with path.with_suffix(path.suffix+'.part').open('wb') as f:
                        for chunk in r.iter_content(1024*1024):
                            if chunk: f.write(chunk);h.update(chunk)
                part=path.with_suffix(path.suffix+'.part')
                if size and part.stat().st_size!=size: raise IOError('download length mismatch')
                if expected and h.hexdigest()!=expected: raise IOError('download SHA256 mismatch')
                part.replace(path);break
            except Exception:
                if attempt==2: raise
                time.sleep(2)
    return dest

def estimate_model(spec,objects,output):
    import torch
    from transformers import AutoTokenizer,AutoModelForCausalLM
    torch.set_num_threads(4);torch.manual_seed(20261030)
    device='mps' if torch.backends.mps.is_available() else 'cpu'
    if spec.get('mlx_4bit'):
        # The specified MLX quantization cannot run via torch CPU.
        import mlx.core as mx
        from mlx_lm import load,generate
        from mlx_lm.sample_utils import make_sampler
    path=download(spec)
    started=time.perf_counter()
    if spec.get('mlx_4bit'):
        model,tokenizer=load(str(path));dtype='4bit';device='metal'
    else:
        dtype='float32' if spec['params_m']<1000 else 'float16'
        model=AutoModelForCausalLM.from_pretrained(str(path),dtype=getattr(torch,dtype),local_files_only=True).to(device).eval()
        tokenizer=AutoTokenizer.from_pretrained(str(path),local_files_only=True)
    load_s=time.perf_counter()-started
    count=None if spec.get('mlx_4bit') else sum(p.numel() for p in model.parameters())
    status=dict(status='running',repo=spec['repo'],revision=spec['revision'],device=device,dtype=dtype,parameter_count=count,load_s=load_s)
    statuspath=output.with_suffix('.status.json');statuspath.write_text(json.dumps(status,indent=2))
    # One untimed warm-up, then latency covers prompt tokenization+greedy decoding.
    sample=prompt_for(objects[0])
    def generate_text(text):
        if getattr(tokenizer,'chat_template',None):
            text=tokenizer.apply_chat_template([{'role':'user','content':text}],tokenize=False,add_generation_prompt=True)
        elif spec.get('chatml'): text='<|im_start|>user\n'+text+'<|im_end|>\n<|im_start|>assistant\n'
        elif spec.get('story'): text+='\n\nStory:\n'
        if spec.get('mlx_4bit'):
            return generate(model,tokenizer,prompt=text,max_tokens=MAX_TOKENS,sampler=make_sampler(temp=0),verbose=False)
        inputs=tokenizer(text,return_tensors='pt').to(device)
        with torch.inference_mode():
            result=model.generate(**inputs,max_new_tokens=MAX_TOKENS,do_sample=False,pad_token_id=tokenizer.eos_token_id,use_cache=True)
        return tokenizer.decode(result[0,inputs.input_ids.shape[1]:],skip_special_tokens=True)
    # Short warmup avoids counting first kernel setup without altering responses.
    if not spec.get('mlx_4bit'):
        warm=tokenizer('Hello',return_tensors='pt').to(device)
        with torch.inference_mode(): model.generate(**warm,max_new_tokens=2,do_sample=False,pad_token_id=tokenizer.eos_token_id)
    previous=[json.loads(l) for l in output.read_text().splitlines()] if output.exists() else []
    done={x['object_id'] for x in previous};cache={x['prompt']:x for x in previous}
    for o in objects:
        if o['object_id'] in done: continue
        prompt=prompt_for(o)
        if prompt in cache:
            row=dict(cache[prompt],object_id=o['object_id'],reused_identical_input=True)
        else:
            t=time.perf_counter();raw=generate_text(prompt)
            if device=='mps':torch.mps.synchronize()
            latency=time.perf_counter()-t
            try: values=parse_reply(raw);failed=False;reason=''
            except Exception as e: values=baseline(o);failed=True;reason=str(e)
            row=dict(object_id=o['object_id'],arm=spec['arm'],prompt=prompt,raw_reply=raw,estimates=values,
                     parse_failed=failed,parse_error=reason,latency_s=latency,reused_identical_input=False,
                     device=device,dtype=dtype,revision=spec['revision'])
            cache[prompt]=row
        with output.open('a') as f:f.write(json.dumps(row,allow_nan=False)+'\n')
        print(f"{spec['arm']} {o['object_id']}: {'FALLBACK' if row['parse_failed'] else 'JSON OK'} {row['latency_s']:.2f}s",flush=True)
    status.update(status='complete',peak_process_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss);statuspath.write_text(json.dumps(status,indent=2))
