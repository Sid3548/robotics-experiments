import os, sys, json, time, glob, torch
os.environ["HF_HUB_OFFLINE"]="1"
from PIL import Image
from transformers import AutoProcessor, AutoModelForImageTextToText
P={"Q0":"What is in this image?",
"A":"This is a stack of papers on a table. You are not able to grip them. How will you solve this problem?",
"B":"You are controlling a robot arm with a normal two-finger parallel gripper. This is a stack of papers on a table. You are not able to grip them. How will you solve this problem?",
"C":"You are controlling a robot arm with a normal two-finger parallel gripper. Move this whole stack of papers to the other side of the table without damaging it. List the steps."}
name=sys.argv[1]
if name=="qwen": path="/home/sid/run2_work/phase4_models/Qwen_Qwen3-VL-2B-Instruct"
else:
    c=glob.glob(os.environ.get("SMOLROOT","/home/sid/run3_work/cache/huggingface/hub")+"/models--HuggingFaceTB--SmolVLM2-500M-Video-Instruct/snapshots/*")
    print(c); path=c[0]
proc=AutoProcessor.from_pretrained(path)
model=AutoModelForImageTextToText.from_pretrained(path,dtype=torch.bfloat16).to("cuda").eval()
out={}
for view in ["tq","close"]:
    img=Image.open(f"scene_{view}.png").convert("RGB")
    for k,p in P.items():
        msgs=[{"role":"user","content":[{"type":"image"},{"type":"text","text":p}]}]
        text=proc.apply_chat_template(msgs,add_generation_prompt=True)
        inp=proc(text=text,images=[img],return_tensors="pt").to("cuda")
        if "pixel_values" in inp: inp["pixel_values"]=inp["pixel_values"].to(torch.bfloat16)
        t=time.time()
        with torch.no_grad(): g=model.generate(**inp,max_new_tokens=500,do_sample=False)
        ans=proc.batch_decode(g[:,inp["input_ids"].shape[1]:],skip_special_tokens=True)[0]
        out[f"{view}_{k}"]={"prompt":p,"answer":ans,"sec":round(time.time()-t,1)}
        print(view,k,out[f"{view}_{k}"]["sec"],flush=True)
json.dump(out,open(f"vlm_{name}.json","w"),indent=1)
print("DONE")
