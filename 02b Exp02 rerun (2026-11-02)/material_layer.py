"""Frozen 22M MiniLM + trained multinomial logistic regression, no test labels fit."""
import csv,json,time,resource,hashlib
from collections import Counter
from pathlib import Path
import numpy as np
from inference import ROOT,baseline,download,PROPS

def visible(o):
    return f"{o['name']}; bounding box {float(o['width_m']):g} x {float(o['depth_m']):g} x {float(o['height_m']):g} metres"

def run_material(spec,objects,output):
    import torch
    from transformers import AutoTokenizer,AutoModel
    torch.set_num_threads(2)
    path=download(spec);started=time.perf_counter()
    tokenizer=AutoTokenizer.from_pretrained(str(path),local_files_only=True)
    encoder=AutoModel.from_pretrained(str(path),local_files_only=True).eval()
    params=sum(p.numel() for p in encoder.parameters());load_s=time.perf_counter()-started
    def encode(texts,batch_size=16):
        chunks=[]
        with torch.inference_mode():
            for start in range(0,len(texts),batch_size):
                inputs=tokenizer(texts[start:start+batch_size],padding=True,truncation=True,max_length=256,return_tensors='pt')
                hidden=encoder(**inputs).last_hidden_state
                mask=inputs['attention_mask'].unsqueeze(-1).float()
                mean=(hidden*mask).sum(1)/mask.sum(1).clamp_min(1e-9)
                chunks.append(torch.nn.functional.normalize(mean,p=2,dim=1).numpy())
        return np.concatenate(chunks)
    training=list(csv.DictReader((ROOT/'material_training.csv').open()))
    labels=list(csv.DictReader((ROOT/'material_test_labels.csv').open()))
    priors={r['material_class']:r for r in csv.DictReader((ROOT/'material_classes.csv').open())}
    start=time.perf_counter()
    x=encode([visible(o) for o in training])
    classes=sorted({o['material_class'] for o in training});class_index={v:i for i,v in enumerate(classes)}
    features=torch.tensor(x,dtype=torch.float64);targets=torch.tensor([class_index[o['material_class']] for o in training])
    clf=torch.nn.Linear(features.shape[1],len(classes),dtype=torch.float64)
    torch.nn.init.zeros_(clf.weight);torch.nn.init.zeros_(clf.bias)
    # Multinomial logistic regression: sum cross entropy + (1/2C)||W||², C=1.
    optimizer=torch.optim.LBFGS(clf.parameters(),lr=1,max_iter=500,line_search_fn='strong_wolfe',tolerance_grad=1e-8,tolerance_change=1e-11)
    def closure():
        optimizer.zero_grad();loss=torch.nn.functional.cross_entropy(clf(features),targets)+clf.weight.square().sum()/(2*len(training));loss.backward();return loss
    optimizer.step(closure);clf.eval()
    fit_s=time.perf_counter()-start
    torch.save(dict(classes=classes,state_dict=clf.state_dict(),regularization_C=1.),ROOT/'material_classifier.pt');np.save(ROOT/'material_training_embeddings.npy',x)
    truth={r['object_id']:r['material_class'] for r in labels};rows=[];preds=[];cache={}
    encode(['warmup'])
    for o in objects:
        text=visible(o)
        if text in cache:row=dict(cache[text],object_id=o['object_id'],reused_identical_input=True)
        else:
            start=time.perf_counter();vec=encode([text])
            with torch.inference_mode():probabilities=clf(torch.tensor(vec,dtype=torch.float64)).softmax(-1)[0].numpy()
            cls=classes[int(probabilities.argmax())];prior=priors[cls]
            mass=np.prod([o[k] for k in ('width_m','depth_m','height_m')])*float(prior['density_kg_m3'])*float(prior['fill_factor'])
            p=dict(mass_kg=float(mass),mu=float(prior['mu']),stiffness_N_per_m=float(prior['stiffness_N_per_m']),max_safe_squeeze_N=float(prior['max_safe_squeeze_N']))
            force=min(mass*9.81/p['mu'],p['max_safe_squeeze_N'],500.)
            b=baseline(o);bforce=b['mass_kg']*9.81/b['mu']
            row=dict(object_id=o['object_id'],arm=spec['arm'],prompt=text,raw_reply=json.dumps(dict(material_class=cls,**p)),
                     estimates=p,parse_failed=False,parse_error='',latency_s=time.perf_counter()-start,reused_identical_input=False,
                     device='cpu',dtype='encoder float32 / logistic float64',revision=spec['revision'],material_class=cls,confidence=float(probabilities.max()),
                     grasp_mult=float(force/bforce),lift_mult=float(mass/b['mass_kg']),class_probabilities={str(k):float(v) for k,v in zip(classes,probabilities)})
            cache[text]=row
        rows.append(row);preds.append(row['material_class'])
        print(o['object_id'],row['material_class'],'truth',truth[o['object_id']],flush=True)
    output.write_text(''.join(json.dumps(r,allow_nan=False)+'\n' for r in rows))
    gold=[truth[o['object_id']] for o in objects]
    accuracy=float(np.mean(np.array(preds)==np.array(gold)))
    known=np.array([v in priors for v in gold]);known_accuracy=float(np.mean((np.array(preds)==np.array(gold))[known]))
    allclasses=sorted(set(gold)|set(preds));cm=np.zeros((len(allclasses),len(allclasses)),dtype=int)
    for a,b in zip(gold,preds):cm[allclasses.index(a),allclasses.index(b)]+=1
    with (ROOT/'material_confusion.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['true_class',*allclasses]);w.writerows([[c,*row] for c,row in zip(allclasses,cm.tolist())])
    evaluation=[dict(object_id=o['object_id'],input_name=o['name'],true_class=truth[o['object_id']],predicted_class=p,correct=int(p==truth[o['object_id']]),trick_pair=o['trick_pair']) for o,p in zip(objects,preds)]
    with (ROOT/'material_classification.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,list(evaluation[0]));w.writeheader();w.writerows(evaluation)
    metrics=dict(training_examples=len(training),test_examples=len(objects),classes=len(priors),accuracy=accuracy,known_class_accuracy=known_accuracy,
                 known_class_count=int(known.sum()),uncovered=['soap','ice_cube'],fit_embedding_plus_classifier_s=fit_s,
                 logistic_parameters=sum(p.numel() for p in clf.parameters()),embedding_parameters=params,
                 training_accuracy=float((clf(features).argmax(-1)==targets).double().mean().item()),
                 classification_labels='author model-labelled; only supervised training names disjoint, not pretraining corpus',
                 table_source='fixed estimated priors, ordinal percentile labels; no grip-result optimization',
                 training_sha256=hashlib.sha256((ROOT/'material_training.csv').read_bytes()).hexdigest(),
                 class_table_sha256=hashlib.sha256((ROOT/'material_classes.csv').read_bytes()).hexdigest())
    (ROOT/'material_metrics.json').write_text(json.dumps(metrics,indent=2))
    status=dict(status='complete',repo=spec['repo'],revision=spec['revision'],parameter_count=params+metrics['logistic_parameters'],device='cpu',dtype='encoder float32 / logistic float64',load_s=load_s,
                peak_process_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,**metrics)
    output.with_suffix('.status.json').write_text(json.dumps(status,indent=2))
    print('Held-out accuracy',accuracy,flush=True)
