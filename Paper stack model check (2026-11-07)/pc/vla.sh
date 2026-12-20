cd /mnt/c/Users/user/papertest
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
/home/sid/run3_work/run3_env/bin/python vla.py 2>&1 | grep -v 'Loading weights' | tail -40
