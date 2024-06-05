#-*- coding:utf-8 -*-

import os
import logging
from utils.run import run 
from utils.gnss_time import gnss_time
from utils.file_operation import copyfile
from utils.xml_parse import great_xml
from utils.gnss_file import sp3_file
from pod_app import pod_xml,pod_config
from pod_app import pod_command
import pod_app.pod_config as cfg

def sp3orb(cfg,work_dir,beg_t,end_t,sp3file_list,orbfile):
	os.chdir(work_dir)

	day_length=int(end_t.mjd - beg_t.mjd + 1)
	print(day_length)

	copyfile(cfg.sys_dir()+"/sp3orb.xml","sp3orb.xml")

	pod_xml.edit_sp3orb(beg_t,"sp3orb.xml"," ".join(sp3file_list),orbfile)

	sp3orb_xml = great_xml("sp3orb.xml")
	sp3orb_xml.set_gen_beg(beg_t,beg_t.hour)
	sp3orb_xml.set_gen_end(end_t,end_t.hour+1,0)
	sp3orb_xml.write()

	os.system(f"{cfg.bin_dir()}/great_sp3orb -x sp3orb.xml")

def sp3orbdif(beg_day,end_day,sp3file_list,cfg,isSeries=False):
	cnt_dir = os.getcwd()

	os.chdir(work_dir)

	orbfile=f"tmp_orbfile_{beg_day.str_yeardoy()}"
	sp3orb(cfg,work_dir,beg_day,end_day,sp3file_list,orbfile)

	os.system(f"cp {cfg.sys_dir()}/gns_pod.xml {work_dir}/orbdif.xml")
	pod_xml.edit_base_xml("orbdif.xml")
	
	for ac in ("cod",):
		pod_xml.edit_orbdif(beg_day,"orbdif.xml",ac,True)
		orbdif_xml = great_xml("orbdif.xml")
		orbdif_xml.set_input_sp3(sp3_file(beg_day-1,cfg,ac,int(end_day.mjd-beg_day.mjd+2)))
		orbdif_xml.set_gen_beg(beg_day,beg_day.hour)
		orbdif_xml.set_gen_end(end_day,end_day.hour+1,0)
		orbdif_xml.set_gen_sys(["GPS","GAL","BDS","GLO"])
		orbdif_xml.set_node_text(["inputs","orb"],orbfile)
		orbdif_xml.set_node_text(["inputs","ics"],"ics_gnss")
		orbdif_xml.set_node_text(["outputs","dif"],f"orbdif_{beg_day.str_yeardoy()}")
		if not isSeries:
			t_text = f"{(beg_day).str_ymd()} 00:00:00"
		else:
			t_text = f"{(beg_day+1).str_ymd()} 00:00:00"
		orbdif_xml.set_node_text(["orbdif","estimate_beg"],t_text)
		orbdif_xml.write()
		run(pod_command.cmd_general(f"great_orbdif","orbdif.xml"),log_info=True)

	os.chdir(cnt_dir)

def orbdif_process():
	cnt_dir = os.getcwd()

	cfg.GlobalPodCfg.create_all_project_dir()

	# Create directory
	work_dir = cfg.GlobalPodCfg.work_dir()
	xml_dir = cfg.GlobalPodCfg.xml_dir()
	
	# Copy template configure file
	os.chdir(work_dir)
	orbdif_xml = f"{xml_dir}/orbdif.xml"
	os.system(f"cp {cfg.GlobalPodCfg.sys_dir()}/orbdif.xml {orbdif_xml}")

	# Generate XML
	pod_xml.edit_orbdif(orbdif_xml)
		
	# Run Orbdif
	run(pod_command.cmd_general("great_orbdif",orbdif_xml),logfile=f"{cfg.GlobalPodCfg.log_dir()}/great_orbdif.stdout",log_info=True)
	
	os.chdir(cnt_dir)

def clkdif_process():
	
	cfg.GlobalPodCfg.create_all_project_dir()

	work_dir = cfg.GlobalPodCfg.work_dir()
	xml_dir = cfg.GlobalPodCfg.xml_dir()

	os.chdir(work_dir)

	clkdif_xml = f'{xml_dir}/clkdif.xml'
	os.system(f"cp {cfg.GlobalPodCfg.sys_dir()}/clkdif.xml {clkdif_xml}")

	pod_xml.edit_clkdif(clkdif_xml)

	run(pod_command.cmd_general("great_clkdif",clkdif_xml),logfile=f"{cfg.GlobalPodCfg.log_dir()}/great_clkdif.stdout",log_info=True)

def get_sp3list_from_sgg1_cache(sys,beg_day,time_length,isSeries):
	start_idx = 0
	if not isSeries:
		start_idx = 1
	if sys in ("E","C"):
		sp3file_list = [f"/home/zhenghongjie/sgg1_cache/project/pod_SRIF_{sys}_PBW_5/grt{(beg_day+i).gwk()}{(beg_day+i).gwkd()}.sp3" for i in range(start_idx,time_length)]
	else:
		sp3file_list = [f"/home/zhenghongjie/sgg1_cache/project/pod_SRIF_{sys}_ECOM2/grt{(beg_day+i).gwk()}{(beg_day+i).gwkd()}.sp3" for i in range(start_idx,time_length)]
	print(sp3file_list)
	return sp3file_list


if __name__=="__main__":

	logging.basicConfig(level=logging.INFO)

	sys = "G"

	#"config"
	cfg = pod_config.podConfig(f"../config/pod_SRIF_{sys}_test.ini")
	pod_config.GlobalPodCfg=cfg

	#"time"
	for sys in ("R",):
		# project setting
		pod_config.GlobalPodCfg.project_info["satsys"]=sys
		beg_day = gnss_time(2021,210)
		beg_day.set_hour(0)
		time_length = 2

		orbdif(beg_day,f"/home/zhenghongjie/work/project/podflt_{sys}_2021210_test",cfg)	
		continue
	
		#"define direcotry or filepath"
		#work_dir = f"/cache/zhenghongjie/project/pod_SRIF_{sys}_site125_thread16_ambALL_sampling300_solver_openblas/2023300_noise11_QcOpti3"
		#work_dir = f"/home/zhenghongjie/work/project/pod_SRIF_{sys}_site125_thread8_ambALL_sampling300_solver_openblas/2023300_noise11_QcOpti3"
		work_dir = f"/home/zhenghongjie/work/project/orbdif_SRIF_PBW_{sys}_oneday"
		os.makedirs(work_dir,exist_ok=True)

		#"orbdif"
		#orbdif(beg_day,work_dir,cfg)
		# Series
		sp3file_list = get_sp3list_from_sgg1_cache(sys,beg_day,time_length,True)
		sp3orbdif(beg_day,beg_day+time_length,sp3file_list,cfg,True)

		# Accuracy 
		# Frist day is the convergence time
		sp3file_list = get_sp3list_from_sgg1_cache(sys,beg_day,time_length,False)
		sp3orbdif(beg_day+1,beg_day+time_length,sp3file_list,cfg,False)

