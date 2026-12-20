cd /mnt/c/Users/user/papertest
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
ls /home/sid/run2_work/phase6/hf_home/hub/models--HuggingFaceTB--SmolVLM2-500M-Video-Instruct/snapshots/*/
cp vlm_smol.log vlm_smol_run3cache_error.log
SMOLROOT=/home/sid/run2_work/phase6/hf_home/hub setsid nohup /home/sid/run3_work/run3_env/bin/python vlm.py smol > vlm_smol.log 2>&1 < /dev/null &
sleep 2; echo started
