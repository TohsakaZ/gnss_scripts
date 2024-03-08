#-*- coding:utf-8 -*-

import os
import utils
import gnss_time
import numpy as np
import matplotlib.pyplot as plt

def absolute_obs_name(site,t):
	return f"/home/iGMAS/gnss_data/obs/{t.str_year()}/{t.str_doy()}/{site.lower()}{t.str_doy()}0.{t.str_yr()}o"

def read_site_list_from_dir(dir):
	site_list = [] 
	for f in os.listdir(dir):
		if f[-1] == "o":
			site_list.append(f[:4])
	return site_list

def get_sys_site_list(site_list,t,obs_name_func=absolute_obs_name):
	sys_result = {}
	for site in site_list:
		obsname = obs_name_func(site,t)
		if not os.path.exists(obsname):
			print("skipp",obsname)
			continue
		#print("read",obsname)

		with open(obsname,"r") as myfile:
			for line in myfile:
				if "SYS / # / OBS TYPES" in line:
					if line[0] in ['G','R','E','C']:
						sys_result.setdefault(line[0],[]).append(site)
				if line[0] == ">" :
					break

	return sys_result
			



def get_obs_satnum(site_list,t_list,obs_name_func=absolute_obs_name):
	result = {}
	bds3_sitelist=set()
	BDS_satlist = [f"C{i:02}" for i in range(38,47)]
	for sat in BDS_satlist:
		result[sat]=[]

	for t in t_list:
		temp_result={}

		for site in site_list:
			flag=False
			obsname = obs_name_func(site, t)
			count = 0
			if not os.path.exists(obsname):
				print("skipp",obsname)
				continue
			print("read",obsname)
			with open(obsname,"r") as myfile:
				for line in myfile:
					if line[0]=='>':
						break
				for line in myfile:
					if line[0] ==">":
						count+=1
						continue
					line = line.split()
					if line[0][0] =="C":
						if not flag and line[0] in BDS_satlist:
							flag = True
							#break
						temp_result.setdefault(line[0],[0]*2871)
						temp_result[line[0]][count]+=1
			if flag:
				bds3_sitelist.add(site)
		for sat in BDS_satlist:
			result[sat]+=temp_result.setdefault(sat,[0]*2871)
	return result,bds3_sitelist

def draw_sat_obsnum(result,save_filename):
	y_limit = 400
	with plt.style.context(['science','no-latex','grid']):
		fig,ax_list = plt.subplots(1,1,sharex=True,figsize=(4.5,3))
		fig.subplots_adjust(hspace=0.2)
		ax = ax_list
		for k,v in result.items():
			ax.plot(range(1,len(v)+1),v,label=k)
			ax.set_xticks(np.linspace(1,len(v)+1,5))
		ax.legend()
		ax.legend(ncol=2,edgecolor="white",columnspacing=0,borderpad=0,handletextpad=0,handlelength=0.5,loc='center',bbox_to_anchor=(1.10,0.5),markerscale=6.0,fontsize=9)
		fig.savefig(save_filename,dpi=300)

if __name__=="__main__":
	t  = gnss_time.gnss_time(2021,210)
	site_list= utils.read_sitelist("/home/zhenghongjie/work/pod_sysdata/site_list_srif_merge_125")
	#site_list = read_site_list_from_dir("/home/iGMAS/gnss_data/obs/2021/210")
	#utils.write_sitelist(site_list,"site_list_all")
	result,bds3_sitelist = get_obs_satnum(site_list,[t])
	#utils.write_sitelist(list(bds3_sitelist),"site_list_bds3")
	#print(bds3_sitelist)
	#for k,v in result.items():
	#	print(k,len(v))
	#draw_sat_obsnum(result,"temp.png")