cd /mnt/c/Users/user/papertest
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
for m in qwen smol; do /home/sid/run3_work/run3_env/bin/python vlm.py $m > vlm_$m.log 2>&1; done
