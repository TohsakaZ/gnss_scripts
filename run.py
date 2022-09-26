import os
import time
import concurrent.futures
from concurrent.futures import ThreadPoolExecutor

def run_task(day):
	os.system(f"cp ../config/ifcb.ini ../config/ifcb.ini_{day}")
	os.system(f"sed -i '/^time_beg/ctime_beg = 2021 {day}' ../config/ifcb.ini_{day}")
	os.system(f"./venv_2/bin/python manage_upd.py ifcb -c ../config/ifcb.ini_{day}")


def run_task_pod(idx):
	day_begin=127
	day = day_begin+idx
	#os.system(f"cp ../config/pod_srif_G.ini ../config/pod_SRIF_E.ini_{day}")
	#os.system(f"sed -i '/^time_beg/ctime_beg = 2021 {day}' ../config/ifcb.ini_{day}")
	os.system(f"./venv_2/bin/python manage_pod.py 2021 {day} 1 srif ../config/pod_SRIF_G.ini")

def gen_multi_pod(pool):
	def func(day,sys):
		os.system(f"./venv_2/bin/python manage_pod.py 2021 {day} 1 srif ../config/pod_SRIF_{sys}_noise11.ini")
	#return [pool.submit(func,day,sys) for day in range(162,245,7) for sys in ["G","E","C"]]
	#return [pool.submit(func,day,sys) for day in range(1,161,7) for sys in ["C"]]
	return [pool.submit(func,day,"G") for day in [190,197,218,225]] + [pool.submit(func,day,"E") for day in [204]] 

with ThreadPoolExecutor(max_workers=15) as pool:
	#all_works = [pool.submit(run_task_pod,i) for i in range(9)]
	all_works = gen_multi_pod(pool)
	for future in concurrent.futures.as_completed(all_works):
		try:
			res = future.result()
		except KeyboardInterrupt as e:
			exit(0)
		except Exception as e:
			print(str(e))
				

