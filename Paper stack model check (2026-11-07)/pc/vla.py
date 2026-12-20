import os, time, json, torch, numpy as np
os.environ["HF_HUB_OFFLINE"]="1"
os.environ["HF_HOME"]="/home/sid/run2_work/phase6/hf_home"
from PIL import Image
from lerobot.policies.smolvla.modeling_smolvla import SmolVLAPolicy
from lerobot.policies.factory import make_pre_post_processors
CK="/home/sid/run2_work/phase6/hf_home/hub/models--lerobot--smolvla_base/snapshots/5e8d12a6e2975b0e5e5fce7c8caf47c371d257b6"
policy=SmolVLAPolicy.from_pretrained(CK).to("cuda").eval()
pre,post=make_pre_post_processors(policy.config,CK)
print("loaded; processors ok")
def img_t(a): return torch.from_numpy(np.asarray(a.resize((256,256)))).permute(2,0,1).float()/255.
scene=Image.open("scene_tq.png").convert("RGB"); blank=Image.new("RGB",(1024,768),(255,255,255))
state=torch.zeros(6)  # DUMMY state
def run(im,task,seed=0):
    x=img_t(im)
    b={"observation.state":state.clone(),"task":task}
    for c in ("camera1","camera2","camera3"): b[f"observation.images.{c}"]=x.clone()
    b=pre(b)
    torch.manual_seed(seed)
    torch.cuda.synchronize(); t=time.time()
    with torch.no_grad(): a=policy.predict_action_chunk(b)
    torch.cuda.synchronize(); dt=time.time()-t
    return a.float().cpu().numpy(), dt
T="pick up the stack of paper and move it to the other side of the table"
run(scene,T)  # warmup
base,dt=run(scene,T); rep,_=run(scene,T)
lat=[run(scene,T)[1] for _ in range(5)]
red,_=run(scene,"pick up the red cube"); bl,_=run(blank,T)
d=lambda a,b: dict(mean_abs_diff=float(np.abs(a-b).mean()), max_abs_diff=float(np.abs(a-b).max()))
res={"output_shape":list(base.shape),"latency_s_each":[round(x,3) for x in lat],"latency_mean_s":round(float(np.mean(lat)),3),
"action_stats":{"mean":float(base.mean()),"std":float(base.std()),"min":float(base.min()),"max":float(base.max())},
"first_step_action_dims0-5":[round(float(v),3) for v in base[0,0,:6]],
"same_input_same_seed":d(base,rep),"instruction_red_cube_vs_base":d(base,red),"blank_image_vs_base":d(base,bl),
"note":"dummy zero state, same image fed to all 3 cameras, fixed noise seed, outputs post-processor NOT applied (raw model output)"}
print(json.dumps(res,indent=1)); json.dump(res,open("vla_result.json","w"),indent=1)
