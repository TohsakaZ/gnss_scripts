#-*- coding:utf-8 -*-

import os,copy
from utils.gnss_file import sp3_file
from utils.gnss_time import gnss_time
from utils.config import data_config


def remove_sp3_record(sp3file,beg_t,hour_delay):
	line_list = []
	if not os.path.exists(sp3file):
		return ""
	with open(sp3file,"r") as myfile:
		keep = True
		for line in myfile:
			if line[0] not in ("*"):
				if keep:
					line_list.append(line)
				continue
			else:
				lines = line.split()
				y = int(lines[1])
				m = int(lines[2])
				d = int(lines[3])
				hour = int(lines[4])
				crt_time = gnss_time(y,m,d)
				if crt_time < beg_t or (crt_time == beg_t and hour < beg_t.hour):
					keep=False
					continue
				elif crt_time == beg_t and hour < beg_t.hour+hour_delay:
					keep=True
					line_list.append(line)
					continue
				else:
					line_list.append("EOF")
					break
				
	output_file = sp3file+"_temp"
	with open(output_file,"w") as myfile:
		myfile.writelines(line_list)
	return output_file

def merge_ultra_func(work_dir,cfg,beg_t,delay_hour,ac="wum_ultra",length=1):
	os.chdir(work_dir)
	#if os.path.exists(orbfile):
	#    print("Aready Have orbfile")
	#    return
	output_file_list=[]
	for day in range(length):
		beg_t.set_hour(0)
		for hour in range(0,24,delay_hour):
			beg_t.set_hour(hour)
			pre_t = copy.copy(beg_t)
			if pre_t.hour < delay_hour:
				pre_t = pre_t-1
				pre_t.hour = beg_t.hour+24 -delay_hour
			else:
				pre_t.hour -= delay_hour

			wum_ultra = sp3_file(pre_t,cfg,ac,1) 
			wum_ultra.copy2dstdir(work_dir)
			output_file_list.append(remove_sp3_record(wum_ultra.src_files[0],beg_t,delay_hour))
		beg_t +=1

	return output_file_list	

def test_func():
	cfg = data_config("/home/zhenghongjie/work/config/ppp_srif_orb.ini")
	print(cfg.sp3_dir(gnss_time(2021,212)))
	print(merge_ultra_func("/cache/zhenghongjie/project/merge_ultra",cfg,gnss_time(2021,212),1))

if __name__=="__main__":
	test_func()