#-*- coding:utf-8 -*-

import os
import gnss_time
import matplotlib.pyplot as plt

def absolute_obs_name(site,t):
	return f"/home/iGMAS/gnss_data/obs/{t.str_year()}/{t.str_doy()}/{site}{t.str_doy()}0.{t.str_yr()}o"

def get_obs_satnum(obsname):
	result = {}
	BDS_satlist = [f"C{i:02}" for i in range(1,62)]
	for sat in BDS_satlist:
		result[sat]=[]

	with open(obsname,"r") as myfile:
		for line in myfile:
			if line[0]=='>':
				for sat in BDS_satlist:
					result[sat].append(0)
				break
		for line in myfile:
			if line[0] ==">":
				for sat in BDS_satlist:
					result[sat].append(0)
				continue
			line = line.split()
			if line[0][0] =="C":
				result[line[0]][-1] +=1
	return result

def draw_sat_obsnum(result,save_filename):
	y_limit = 400
	with plt.style.context(['science','no-latex','grid']):
		fig,ax_list = plt.subplots(1,1,sharex=True,figsize=(4.5,3))
		fig.subplots_adjust(hspace=0.2)
		ax = ax_list
		for k,v in result.items():
			ax.scatter(range(1,len(v)+1),v,label=k)
			ax.set_xticks(np.linspace(1,len(v)+1),5)
		ax.legend()

		fig.savefig(save_filename,dpi=300)

if __name__=="__main__":
	t  = gnss_time.gnss_time(2021,210)
	result = get_obs_satnum(absolute_obs_name("wuh2", t))
	for k,v in result.items():
		print(k,len(v))
	draw_sat_obsnum(result,"temp.png")