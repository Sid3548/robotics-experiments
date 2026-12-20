import sys,glob,os,json,torch
from transformers import AutoTokenizer,AutoModelForCausalLM
base=os.path.expanduser("~/Desktop/Robotics Experiments/02 Reasoning layer vs vision-only (2026-10-30)/models/")
S=sys.argv[1]
dev="mps" if torch.backends.mps.is_available() else "cpu"
for name in ["Qwen--Qwen2.5-1.5B-Instruct","Qwen--Qwen2.5-0.5B-Instruct","HuggingFaceTB--SmolLM2-1.7B-Instruct"]:
    p=glob.glob(base+name+"/*/")[0]
    tok=AutoTokenizer.from_pretrained(p,local_files_only=True)
    m=AutoModelForCausalLM.from_pretrained(p,local_files_only=True,dtype=torch.float16).to(dev).eval()
    for q in "ab":
        t=open(f"{S}/{q}.txt").read().strip()
        ids=tok.apply_chat_template([{"role":"user","content":t}],add_generation_prompt=True,return_tensors="pt",return_dict=True).to(dev)
        o=m.generate(**ids,max_new_tokens=500,do_sample=False)
        r=tok.decode(o[0][ids["input_ids"].shape[1]:],skip_special_tokens=True)
        open(f"{S}/out/{name.split('--')[1]}-{q}.txt","w").write(r); print(name,q,len(r),flush=True)
    del m
    if dev=="mps": torch.mps.empty_cache()
