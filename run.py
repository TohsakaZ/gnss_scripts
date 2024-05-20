import os
import time
import concurrent.futures
from concurrent.futures import ThreadPoolExecutor

def run_task(day):
	os.system(f"cp ../config/ifcb.ini ../config/ifcb.ini_{day}")
	os.system(f"sed -i '/^time_beg/ctime_beg = 2021 {day}' ../config/ifcb.ini_{day}")
	os.system(f"./venv_2/bin/python manage_upd.py ifcb -c ../config/ifcb.ini_{day}")


def run_task_pod(idx):
	day_begin=210
	day = day_begin+idx
	#os.system(f"cp ../config/pod_srif_G.ini ../config/pod_SRIF_E.ini_{day}")
	#os.system(f"sed -i '/^time_beg/ctime_beg = 2021 {day}' ../config/ifcb.ini_{day}")
	os.system(f"./venv_2/bin/python manage_pod.py 2021 {day} 1 clock_repair ../config/pod_SRIF_G.ini")

def gen_multi_pod(pool):
	def func(day,sys):
		os.system(f"./venv_2/bin/python manage_pod.py 2021 {day} 1 srif ../config/pod_SRIF_{sys}_noise11.ini")
	def func_noise(day,sys,noise_vel,noise_ecom):
		temp_ini =  f"../config/pod_SRIF_{sys}_noise_test_{noise_vel}_{noise_ecom}.ini"
		os.system(f"cp ../config/pod_SRIF_{sys}_noise_test.ini {temp_ini}")
		os.system(f"sed -i '/^rndwk_sat_vel/crndwk_sat_vel = 1.0E-{noise_vel}' {temp_ini}")
		os.system(f"sed -i '/^rndwk_ecom/crndwk_ecom = 1.0E-{noise_ecom}' {temp_ini}")
		os.system(f"sed -i 's/pod_SRIF_{sys}_noise_test/pod_SRIF_{sys}_noise_{noise_vel}_{noise_ecom}/' {temp_ini}")

		os.system(f"./venv_2/bin/python manage_pod.py 2021 {day} 1 srif {temp_ini}")

	def func_noise_fine(day,sys,noise_vel,noise_ecom,ecom_coeff,proj_marker=""):
		temp_ini =  f"../config/pod_SRIF_{sys}_noise_test_{noise_vel}_{noise_ecom}_{ecom_coeff}{proj_marker}.ini"
		os.system(f"cp ../config/pod_SRIF_{sys}_test.ini {temp_ini}")
		os.system(f"sed -i '/^rndwk_sat_vel/crndwk_sat_vel = 1.0E-{noise_vel}' {temp_ini}")
		os.system(f"sed -i '/^rndwk_ecom/crndwk_ecom = {ecom_coeff}E-{noise_ecom}' {temp_ini}")
		os.system(f"sed -i 's/pod_SRIF_{sys}_noise_test/pod_SRIF_{sys}_noise_{noise_vel}_{noise_ecom}_{ecom_coeff}{proj_marker}/' {temp_ini}")

		os.system(f"./venv_2/bin/python manage_pod.py 2021 {day} 1 srif {temp_ini}")

	def func_eclipse(day,sys,ratio):
		temp_ini =  f"../config/pod_SRIF_{sys}_noise_test_eclipse_{ratio}.ini"
		os.system(f"cp ../config/pod_SRIF_{sys}_noise_test.ini {temp_ini}")
		os.system(f"sed -i '/^eclipse_ratio/ceclipse_ratio = {ratio}' {temp_ini}")

		os.system(f"sed -i 's/pod_SRIF_{sys}_noise_test/pod_SRIF_{sys}_noise_eclipse_{ratio}/' {temp_ini}")

		os.system(f"./venv_2/bin/python manage_pod.py 2021 {day} 1 srif {temp_ini}")

	def func_qc_detect_size(day,sys,ratio,site_num,length=1):
		temp_ini =  f"../config/pod_SRIF_{sys}_site{site_num}_qc_detect_{ratio}_days{length}.ini"
		os.system(f"cp ../config/pod_SRIF_{sys}_test.ini {temp_ini}")

		os.system(f"sed -i '/^site_list/csite_list = site_list_srif_merge_{site_num}_test ' {temp_ini}")
		os.system(f"sed -i '/^max_detect_ratio/cmax_detect_ratio = {ratio}' {temp_ini}")

		if length <=1:
			os.system(f"sed -i 's/pod_SRIF_{sys}_noise_test/pod_SRIF_{sys}_site{site_num}_detect_{ratio}/' {temp_ini}")
		else:
			os.system(f"sed -i '/^time_length/ctime_length = {length}' {temp_ini}")
			os.system(f"sed -i 's/pod_SRIF_{sys}_noise_test/pod_SRIF_{sys}_site{site_num}_days{length}_detect_{ratio}/' {temp_ini}")


		os.system(f"./venv_2/bin/python manage_pod.py 2021 {day} 1 srif {temp_ini}")

	def func_site(year,day,sys,site_num,thread_num,fix_mode="none",sampling=30,proj_marker="",qr_solver="eigen"):
		temp_ini =  f"../config/pod_SRIF_{sys}_noise_test_site{site_num}_thread{thread_num}_{fix_mode}{proj_marker}.ini"
		os.system(f"cp ../config/pod_SRIF_{sys}_test.ini {temp_ini}")
		os.system(f"sed -i '/^num_thread/cnum_thread = {thread_num}' {temp_ini}")
		#os.system(f"sed -i '/^site_list/csite_list = site_list_srif_merge_{site_num}_snx_obshour' {temp_ini}")
		os.system(f"sed -i '/^site_list/csite_list = site_list_srif_merge_{site_num}_test ' {temp_ini}")
		os.system(f"sed -i '/^fix_dd_mode/cfix_dd_mode = {fix_mode}'  {temp_ini}")
		os.system(f"sed -i '/^interval/cinterval = {sampling}'  {temp_ini}")
		os.system(f"sed -i '/^read_ofile_mode/cread_ofile_mode = {sampling}'  {temp_ini}")
		os.system(f"sed -i '/^qr_solver/cqr_solver = {qr_solver}'  {temp_ini}")
		
		os.system(f"sed -i 's/pod_SRIF_{sys}_noise_test/pod_SRIF_{sys}_site{site_num}_thread{thread_num}_amb{fix_mode}{proj_marker}/' {temp_ini}")

		os.system(f"python manage_pod.py {year} {day} 1 srif {temp_ini}")


	#return [pool.submit(func,day,sys) for day in (196,203,210,217) for sys in ["C"]]
	#return [pool.submit(func_noise_fine,210,sys,11,6,ecom_coeff) for sys in ["G","E","C"] for ecom_coeff in (2,3,4,5,6)]
	#return [pool.submit(func_site,210,"GREC",site,1,"ALL") for site in [60,90,120,150]] + \
	#		[pool.submit(func_site,210,"G",site,1,"ALL") for site in [60,90,120,150] ] + \
	#		[pool.submit(func_site,210,"GE",site,1,"ALL") for site in [60,90,120,150] ] + \
	#		[pool.submit(func_site,210,"GEC",site,1,"ALL") for site in [60,90,120,150] ]
	#return pool.submit(func_site,210,"G",60,6,"IND")

	#---------------Orbit Accuracy for GREC SRIF POD ----------------------------------
	#return [pool.submit(func_site,210,sys,site,8,fix_mode,proj_marker="_EOP_TIGHT_piecewise") for sys in ("G","E","C") for fix_mode in ("ALL",) for site in (60,90,120,150)] +\
	#	[pool.submit(func_site,210,"R",site,8,"none",proj_marker="_EOP_TIGHT_piecewise") for site in (60,90,120,150)]

	#return	[pool.submit(func_site,210,"GEC",site,6,"IND") for site in [60,90,120,150,180]] 
		#[pool.submit(func_site,210,"G",site,6,"IND") for site in [60,90,120,150,180]] 
	#return	[pool.submit(func_site,210,"GEC",site,6,"IND") for site in [60,90,120,150,180,210]]
	#return  [pool.submit(func_site,210,"GREC",site,thread,"ALL")  for site in [60,90,120,150] for thread in (16,4,8,2,1)]
	#return  [pool.submit(func_site,210,"GREC",site,thread,"ALL")  for site in [150] for thread in (6,10,12)]
	#return  [pool.submit(func_site,210,"GREC",150,thread,"IND") for thread in (1,12,2,4,8,16)] + \
	#return	[pool.submit(func_site,210,"GREC",site,thread,"IND") for site in [60,90,120] for thread in (1,16) ]
	#return [pool.submit(func_site,2023,300,sys,125,8,"ALL",sampling=300,proj_marker=f"_sampling300_solver_{qr}",qr_solver=qr) for qr in ("openblas",) for sys in ("G",)] 
	return [pool.submit(func_site,2023,300,sys,125,12,"none",sampling=300,proj_marker=f"_sampling300_solver_{qr}_clk_init_before",qr_solver=qr) for qr in ("openblas",) for sys in ("C",)] 

	#return [pool.submit(func_site,2023,300,sys,125,12,"ALL",sampling=300,proj_marker=f"_sampling300_solver_{qr}",qr_solver=qr) for qr in ("openblas",) for sys in ("G","R","E","C")] 
	#return [pool.submit(func_site,2023,300,sys,125,8,"ALL",sampling=30,proj_marker=f"_sampling30_solver_{qr}",qr_solver=qr) for qr in ("openblas",) for sys in ("G",)] 

	#--------------Test Sampling for SRIF POD-------------------------------------------
	# eigen in signle thread for testing traditional serial algorithm for speed test
	#return [pool.submit(func_site,2023,300,"GREC",125,1,"none",sampling=300,proj_marker=f"_sampling300_solver_{qr}",qr_solver=qr) for qr in ("eigen",)]
	#return [pool.submit(func_site,2023,300,"GREC",125,16,"none",sampling=30,proj_marker=f"_sampling30_solver_{qr}",qr_solver=qr) for qr in ("eigen",)]

	# testing other optimization strategy for speed test
	#return [pool.submit(func_site,2023,300,"GREC",site,16,"none",sampling=300,proj_marker=f"_sampling300_solver_{qr}",qr_solver=qr) for qr in ("openblas",) for site in (60,)] 
	#return [pool.submit(func_site,2023,300,"GREC",site,thread,"none",sampling=300,proj_marker=f"_sampling300_solver_{qr}",qr_solver=qr) for thread in (4,8) for qr in ("openblas",) for site in (60,90,125,150,180)] 
	#return [pool.submit(func_site,2023,300,"GREC",site,1,"none",sampling=300,proj_marker=f"_sampling300_solver_{qr}",qr_solver=qr) for qr in ("eigen",) for site in (60,90,150,180)]


	


	#return [pool.submit(func_site,210,sys,125,8,"ALL",proj_marker="_sampling30") for sys in ("G","E","C")] +\
	#	[pool.submit(func_site,210,sys,125,8,"none",proj_marker="_sampling30") for sys in ("R")]

	#return [pool.submit(func_site,210,'G',125,8,"ALL",sampling=sampling,proj_marker=f"_sampling{sampling}_debug") for sampling in (30,)]
	#return [pool.submit(func_site,210,sys,125,8,ambfix,proj_marker=f"_sampling30_noise") for sys in ("G","E") for ambfix in ("ALL",)]
	#return [pool.submit(func_site,210,sys,125,8,"ALL",proj_marker="_sampling300") for sys in ("G","E","C")]

	#--------------Test noise for high sampling  of  SRIF POD-------------------------------------------
	#return [pool.submit(func_noise_fine,210,"G",vel_noise,ecom_noise,1,proj_marker=f"_sampling5_debug") for vel_noise in (11,12,13,14) for ecom_noise in (7,8,9)]

	
	#--------------Test Oribt computation efficiency for SRIF POD-------------------------------------------
	#return [pool.submit(func_site,210,"GREC",site,16,"none")  for site in [60,90,120,150]]

	#return [pool.submit(func_site,210,"GREC",site,8,"ALL")  for site in [60,90,120,150,180]]
	#return [pool.submit(func_site,210,"GEC",125,8,"ALL")]
	#return [pool.submit(func_site,210,"GREC",site,thread,"ALL") for site in [60,90,150,180] for thread in (1,8)]
	#return [pool.submit(func_site,210,"GREC",site,thread) for site in [60,90,120,150,180] for thread in (1,12,2,10,4,8,6)]
	#return [pool.submit(func_site,210,"GREC",site,thread) for site in [30,210,240] for thread in (1,12,2,10,4,8,6)]
	#return [pool.submit(func_qc_detect_size,210,"GREC",ratio,site) for ratio in (0.0005,0.00075) for site in (60,120,180,240)]
	#return [pool.submit(func_qc_detect_size,210,"GREC",ratio,site,length) for ratio in (0.0001,0.0025) for site in (120,) for length in (8,15)]
	#return [pool.submit(func_noise,204,"G",noise_vel,noise_ecom) for noise_vel in (10,12) for noise_ecom in (10,11,12)] + \
	#return  [pool.submit(func_noise_fine,210,sys,noise_vel,noise_ecom,ecom_coeff) for sys in ("G","E","C") for noise_vel in (11,) for noise_ecom in (6,) for ecom_coeff in (2,)]
	#return  [pool.submit(func_noise_fine,210,"C",11,6,ecom_coeff) for ecom_coeff in (4,5,6) ]
	#return  [pool.submit(func_eclipse,210,"R",ratio) for ratio in (2,3,4,5,6,7,8,9,10,20) ]
	#return [pool.submit(func_noise_fine,210,"R",11,6,2) ] 
	#return [pool.submit(func_noise,208,"E",noise_vel,noise_ecom) for noise_vel in (10,12) for noise_ecom in (10,11,12)] 
			#[pool.submit(func_noise,208,"E",noise_vel,noise_ecom) for noise_vel in (11,) for noise_ecom in (9,10,11,12,13)]
	#return  [pool.submit(func_eclipse,210,"C",ratio) for ratio in (1,2,4,6,8,10,20,40,60,80,100)]
	#return [pool.submit(func,day,sys) for day in range(92,217,7) for sys in ["C]]
	#return [pool.submit(func,day,"G") for day in [190,197,218,225]] + [pool.submit(func,day,"E") for day in [204]] 

with ThreadPoolExecutor(max_workers=1) as pool:
	#all_works = [pool.submit(run_task_pod,i) for i in range(8)]
	all_works = gen_multi_pod(pool)
	for future in concurrent.futures.as_completed(all_works):
		try:
			res = future.result()
		except KeyboardInterrupt as e:
			exit(0)
		except Exception as e:
			print(str(e))
				

