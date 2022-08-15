import os
import time
import concurrent.futures
from concurrent.futures import ThreadPoolExecutor

def run_task(day):
    os.system(f"cp ../config/ifcb.ini ../config/ifcb.ini_{day}")
    os.system(f"sed -i '/^time_beg/ctime_beg = 2021 {day}' ../config/ifcb.ini_{day}")
    os.system(f"./venv/bin/python manage_upd.py ifcb -c ../config/ifcb.ini_{day}")

with ThreadPoolExecutor(max_workers=7) as pool:
    all_works = [pool.submit(run_task,i) for i in range(1,8)]
    for future in concurrent.futures.as_completed(all_works):
        try:
            res = future.result()
        except Exception as e:
            print(str(e))
                

