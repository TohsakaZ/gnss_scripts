#-*- coding:utf-8

import os
import copy
import math
import logging
from utils.xml_parse import *
from utils.gnss_time import gnss_time
from utils.gnss_file import sp3_file,slr_file
from utils.file_operation import create_dir,copyfile
from utils.config import data_config

from pod_app import pod_xml
from pod_app import pod_config


#SLR_BIN = "/home/zhenghongjie/work/software/slr/great_slr"
#SLR_BIN = "/cache/zhenghongjie/software/slr2/build/Bin/great_slr"
#SLR_BIN = "/cache/zhenghongjie/software/GREAT_SLR_NEW/build/Bin/GREAT_SlrValidation"
SLR_BIN = "/home/zhenghongjie/work/software/GREAT_SLR_NEW/build/Bin/GREAT_SlrValidation"

work_dir = "/home/zhenghongjie/work/project/cnes_cod_diff"
slr_work_dir = "/home/zhenghongjie/work/project/slr"
#work_dir = "/cache/zhenghongjie/project/ultra_slr_diff_onehour"
create_dir(work_dir)

def sp3orb(cfg,work_dir,beg_t,end_t,orbfile,ac="wum_ultra"):
	os.chdir(work_dir)
	#if os.path.exists(orbfile):
	#    print("Aready Have orbfile")
	#    return
	day_length=int(end_t.mjd - beg_t.mjd + 1)
	print(day_length)
	print(ac)
	wum_ultra = sp3_file(beg_t,cfg,ac,day_length) 
	wum_ultra.copy2dstdir(work_dir)
	copyfile(cfg.sys_dir()+"/sp3orb.xml","sp3orb.xml")
	#pod_xml.edit_sp3orb(beg_t,"sp3orb.xml",wum_ultra.src_files[0],f"orb_{beg_t.str_yeardoy()}_{beg_t.str_hour()}") 
	pod_xml.edit_sp3orb(beg_t,"sp3orb.xml"," ".join(wum_ultra.src_files),orbfile)
	sp3orb_xml = great_xml("sp3orb.xml")
	sp3orb_xml.set_gen_beg(beg_t,beg_t.hour)
	sp3orb_xml.set_gen_end(end_t,end_t.hour+1,0)
	sp3orb_xml.write()

	os.system(f"{cfg.bin_dir()}/great_sp3orb -x sp3orb.xml")
	

def ultra_rapid_diff(cfg,beg_t,end_t,delay_hour,input_ac="wum_ultra",ref_ac="cod"):
	print("begin",beg_t.str_yeardoy(),beg_t.str_hour()) 
	pre_t = copy.copy(beg_t)
	pre_t.add_hour(-delay_hour)

	# sp3orb
	print("begin sp3orb ")
	sp3orb(cfg,work_dir,pre_t,end_t,f"orb_{pre_t.str_yeardoy()}_{pre_t.str_hour()}",input_ac)

	os.chdir(work_dir)
	copyfile(cfg.sys_dir()+"/orbdif.xml","orbdif.xml")
	pod_xml.edit_orbdif(beg_t,"orbdif.xml",ref_ac,True)
	orbdif_xml = great_xml("orbdif.xml")
	orbdif_xml.set_gen_beg(beg_t,beg_t.hour)
	orbdif_xml.set_gen_end(end_t,end_t.hour+1,0)
	orbdif_xml.set_gen_sys(["GPS","GAL","BDS","GLO"])
	orbdif_xml.set_node_text(["inputs","orb"],f"orb_{pre_t.str_yeardoy()}_{pre_t.str_hour()}")
	orbdif_xml.set_node_text(["inputs","ics"],"ics_gnss")
	orbdif_xml.set_node_text(["outputs","dif"],f"orbdif_{beg_t.str_yeardoy()}_{input_ac}_{beg_t.str_hour()}")
	t_text = f"{(beg_t).str_ymd()} {beg_t.str_hour()}:00:00"
	orbdif_xml.set_node_text(["orbdif","estimate_beg"],t_text)
	orbdif_xml.write()
	print("begin orbdif ")
	os.system(f"{cfg.bin_dir()}/great_orbdif -x orbdif.xml > orbdif.log")

	print("finish")

def slr_proj(orbfile,marker,beg_t,end_t,length=1):
	#os.chdir("/cache/zhenghongjie/project")
	os.chdir(slr_work_dir)
	project_dir = f"./{marker}_{beg_t.str_yeardoy()}_days{length}"
	if not os.path.exists(project_dir):
		os.makedirs(project_dir)

	os.chdir(project_dir)
	
	xml_file = "slr_2.xml"
	os.system(f"cp /home/zhenghongjie/work/pod_sysdata/{xml_file} ./")
	
	slr_xml =great_xml(xml_file)
	slr_xml.set_gen_beg(beg_t,beg_t.hour,0)
	slr_xml.set_gen_end(end_t,end_t.hour+1,0)
	slr_xml.set_gen_sys(["BDS","GAL","GLO"])

	#nptfile=slr_file(beg_t,data_config("/home/zhenghongjie/work/config/igmas_slr.ini"),length)
	nptfile=slr_file(beg_t,data_config("/home/zhenghongjie/work/config/pod_SRIF_G_test.ini"),length)
	#nptfile.download(5,True)
	nptfile= [os.path.join(nptfile.save_dir[0],item) for item in nptfile.src_files]
	
	slr_xml.set_node_text(["inputs","NPT"],"\n".join(nptfile))

	slr_xml.set_node_text(["inputs","orbit"],orbfile)

	slr_xml.set_node_text(["outputs","RESULT"],f"slr_{beg_t.str_yeardoy()}_{beg_t.hour:02}")
	slr_xml.write()

	# os.system
	#os.system(f"/home/iGMAS/software/slr2/build/Bin/great_slr -x xml/slr_ultra.xml > slr_stdout_{beg_t.str_yeardoy()}_{beg_t.hour:02}.log")
	cmd = f"{SLR_BIN} -x {xml_file} > slr_stdout_{beg_t.str_yeardoy()}_{beg_t.hour:02}.log"
	print(cmd)
	os.system(cmd)
	

	result_str = "generate"
	if os.path.exists(f"slr_{beg_t.str_yeardoy()}_{beg_t.hour:02}"):
		result_str+= f"slr_{beg_t.str_yeardoy()}_{beg_t.hour:02}"
	else:
		result_str="no results"

	print("finish!",result_str)



def slr_ultra(xml_file,beg_t,hour_delay):
	print("begin",beg_t.str_yeardoy(),beg_t.str_hour()) 
	pre_t = copy.copy(beg_t)
	if pre_t.hour < hour_delay:
		pre_t = pre_t-1
		pre_t.hour = beg_t.hour+24 - hour_delay
	else:
		pre_t.hour -= hour_delay

	pre_orbfile = f"/cache/zhenghongjie/project/ultra_slr_diff_onehour/orb_{pre_t.str_yeardoy()}_{pre_t.hour:02}"
	end_t = copy.copy(beg_t)
	end_t.hour += hour_delay
	slr_proj(pre_orbfile,f"SRIF_onehour_{beg_t.hour}",beg_t,end_t)
	return

	os.chdir("/home/zhenghongjie/work/project/pod_SRIF_C/2021106_noise11_QcOpti3")
	os.chdir("/home/zhenghongjie/work/")
	slr_xml =great_xml(xml_file)
	slr_xml.set_gen_beg(t,beg_t.hour,0)
	slr_xml.set_gen_end(t,beg_t.hour+hour_delay+1,0)

	slr_xml.set_node_text(["inputs","orb"],)

	slr_xml.set_node_text(["outputs","RESULT"],f"slr_{beg_t.str_yeardoy()}_{beg_t.hour:02}")
	slr_xml.write()

	# os.system
	os.system(f"/home/iGMAS/software/slr2/build/Bin/great_slr -x xml/slr_ultra.xml > slr_stdout_{beg_t.str_yeardoy()}_{beg_t.hour:02}.log")

	result_str = "generate"
	if os.path.exists(f"slr_{beg_t.str_yeardoy()}_{beg_t.hour:02}"):
		result_str+= f"slr_{beg_t.str_yeardoy()}_{beg_t.hour:02}"
	else:
		result_str="no results"

	print("finish!",result_str)

def get_slr_npt_map(t,metdata_file):
	svn2block={}
	npt2prn={}
	svn2prn={}
	prn2block={}
	with open(metdata_file,"r",errors="ignore") as fileobj:
		for line in fileobj:
			if"+SATELLITE/PRN" in line:
				line = fileobj.readline()
				while "-SATELLITE/PRN " not in line:
					if line[0]!="*":
						line = line.split()
						# check time
						t_beg = line[1].split(":")
						t_beg = gnss_time(t_beg[0],t_beg[1])
						if t_beg > t:
							line = fileobj.readline()
							continue
						t_end = line[2].split(":")
						if int(t_end[0])!=0:
							t_end = gnss_time(t_end[0],t_end[1]) 
							if t_end < t:
								line = fileobj.readline()
								continue
						svn2prn[line[0]]=line[3]
						prn2block[line[3]]=svn2block[line[0]]
					line = fileobj.readline()
			elif "+SATELLITE/IDENTIFIER" in line :
				line = fileobj.readline()
				while "-SATELLITE/IDENTIFIER" not in line:
					if line[0]!="*":
						line = line.split()
						svn2block[line[0]]=line[3]
					line = fileobj.readline()
			elif "+SATELLITE/ECCENTRICITY" in line:
				line = fileobj.readline()
				while "-SATELLITE/ECCENTRICITY" not in line:
					if "LRA" in line:
						line = line.split()
						if svn2prn.get(line[0],None)==None:
							print(f"can't find {line[0]} prn")
							line = fileobj.readline()
							continue 
						if line[-2][0] <'a' or line[-2][0] > 'z':
							continue
						npt2prn[line[-2]]=svn2prn[line[0]]
					line = fileobj.readline()
				break
	return npt2prn,prn2block

if __name__=="__main__":
	logging.basicConfig(level=logging.INFO)
	cfg = pod_config.podConfig("../config/pod_SRIF_G_test.ini")
	pod_config.GlobalPodCfg = cfg
	beg_day = gnss_time(2021,107)
	hour_delay = 1

	#slr_proj("/home/zhenghongjie/work/project/test_ultra_diff/orb_2021107_final","Final",gnss_time(2021,107),7) 
	beg_t = gnss_time(2021,211)
	beg_t.set_hour(0)
	end_t = gnss_time(2021,224)
	end_t.set_hour(24)
	#r1,r2 = get_slr_npt_map(beg_t,"/cache/zhenghongjie/gnss_data/igs_satellite_metadata.txt")
	#result = get_slr_npt_map(beg_t,"/cache/zhenghongjie/gnss_data/metdata.snx")
	#for k,v in r1.items():
	#	print(k,v)
	#for k,v in r2.items():
	#	print(k,v)
	#nptfile=slr_file(beg_t,data_config("/home/zhenghongjie/work/config/igmas_slr.ini"),14)
	#nptfile.download(5,True)

	#E_SRIF_Orb_file="/cache/zhenghongjie/project/pod_SRIF_E_site125_thread8_ambALL_EOP_TIGHT_piecewise/2021210_noise11_QcOpti3/result/orb_2021210_litetb_30_ambfix_multi_15day_QcOpti3_E_noise_11_-6_2_eclipse_4.0_site125_ambfixnew"
	#C_SRIF_Orb_file="/cache/zhenghongjie/project/pod_SRIF_C_site125_thread8_ambALL_EOP_TIGHT_piecewise/2021210_noise11_QcOpti3/result/orb_2021210_litetb_30_ambfix_multi_15day_QcOpti3_C_noise_11_-6_4_eclipse_2.0_site125_ambfixnew"
	#R_SRIF_Orb_file="/cache/zhenghongjie/project/pod_SRIF_R_site125_thread8_ambnone_EOP_TIGHT_piecewise/2021210_noise11_QcOpti3/result/orb_2021210_litetb_30_float_multi_15day_QcOpti3_R_noise_11_-6_2_eclipse_4.0_site125"

	#E_SRIF_Orb_file="/home/zhenghongjie/work/cache2_project/orb_2021210_litetb_30_ambfix_multi_15day_QcOpti3_E_noise_11_-6_2_eclipse_4.0_site151_ambfixnew"
	#C_SRIF_Orb_file="/home/zhenghongjie/work/cache2_project/orb_2021210_litetb_30_ambfix_multi_15day_QcOpti3_C_noise_11_-6_4_eclipse_2.0_site151_ambfixnew"
	#R_SRIF_Orb_file="/home/zhenghongjie/work/cache2_project/orb_2021210_litetb_30_float_multi_15day_QcOpti3_R_noise_11_-6_2_eclipse_4.0_site122"
	#slr_proj(E_SRIF_Orb_file,"SRIF_E",beg_t,end_t,14)
	#slr_proj(C_SRIF_Orb_file,"SRIF_C",beg_t,end_t,14)
	#slr_proj(R_SRIF_Orb_file,"SRIF_R",beg_t,end_t,14)
	
	E_SRIF_PBW_Orb_file="/home/zhenghongjie/work/project/orbdif_SRIF_PBW_E/tmp_orbfile_2021211"
	C_SRIF_PBW_Orb_file="/home/zhenghongjie/work/project/orbdif_SRIF_PBW_C/tmp_orbfile_2021211"
	R_SRIF_PBW_Orb_file="/home/zhenghongjie/work/project/orbdif_SRIF_PBW_R/tmp_orbfile_2021211"

	#slr_proj(E_SRIF_PBW_Orb_file,"SRIF_PBW_E",beg_t,end_t,14)
	#slr_proj(C_SRIF_PBW_Orb_file,"SRIF_PBW_C",beg_t,end_t,14)
	slr_proj(R_SRIF_PBW_Orb_file,"SRIF_PBW_R",beg_t,end_t,14)

	#beg_day = gnss_time(2021,211)
	#for i in range(14):
	#	t = beg_day + i
	#	t.set_hour(0)
	#	CNES_orbfile = f"/home/zhenghongjie/work/project/cnes_cod_diff/orb_{t.str_yeardoy()}_00"
	#	slr_proj(CNES_orbfile,"CNES",t,t+1,1)


	#beg_day = gnss_time(2021,211)
	#for i in range(14):
	#	t= beg_day +i
	#	for hour in range(int(24/hour_delay)):
	#		t.set_hour(hour*hour_delay)
	#		slr_ultra("xml/slr_ultra.xml",t,hour_delay)

	#sp3orb(cfg,gnss_time(2021,210),"orb_2021210_00")
	#beg_day = gnss_time(2021,211)
	#for i in (6,):
	##for i in range(2):
	#	t = beg_day + i
	#	t.set_hour(0)
	#	end_t = t+1
	#	ultra_rapid_diff(cfg,t,end_t,delay_hour=0,input_ac="cnt",ref_ac="cod")
		#for hour in range(int(24/hour_delay)):
		##for hour in (9,):
		#	t.set_hour(hour*hour_delay) 
		#	ultra_rapid_diff(cfg,t,hour_delay)

	#beg_day.set_hour(0)
	#ultra_rapid_diff(cfg,beg_day,hour_delay)
