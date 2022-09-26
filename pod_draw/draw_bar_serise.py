#-*- coding:utf-8 -*-

import argparse
import math
import os
import jinja2
from urllib import parse
import numpy as np
import matplotlib.pyplot as plt
from utils import erase_sats
from utils_orbdif import orbdif_result
from gnss_time import gnss_time

parser = argparse.ArgumentParser()
parser.add_argument("year",type=int,help="year")
parser.add_argument("beg",type=int,help="beg of day")
parser.add_argument("length",type=int,help="length of day")
parser.add_argument("dir",type=str,help="diretory of orb project")
parser.add_argument("save_name",help="name of save figure")
parser.add_argument("--add",type=int,default=1)


				
def draw_ACR(doy_results,save_filename):
	with plt.style.context(['science','no-latex','grid']):
		doy_list = doy_results.keys()
		fig,ax_list = plt.subplots(4,1,sharex=True,figsize=(6,3))
		fig.subplots_adjust(hspace=0.3)
		label_list = ["A","C","R","3D"]
		y_limit=400
		for i in range(4): 
			ax = ax_list[i]
			ax.set_ylim(0,y_limit)
			ax.set_yticks(np.linspace(0,y_limit,3))
			ax.set_yticklabels(np.linspace(0,y_limit/10,3))

			result_y = []
			rms_value = 0.0
			for doy in doy_list:
				result_y.append(doy_results[doy][i])
				rms_value += result_y[-1] ** 2
			rms_value = math.sqrt(rms_value/len(doy_list))

			ax.scatter(range(1,len(doy_list)+1),result_y,label=label_list[i])
			ax.set_xticks(range(1,len(doy_list)+1))
			ax.set_xticklabels(doy_list,rotation="vertical")

			if i==3:
				for x,y in zip(range(1,len(doy_list)+1),result_y):
					if y > y_limit:
						continue
					ax.text(x-0.5,y+2,f"{y/10:0.1f}",fontsize=4)

			#ax.text(0.5,7,"RMS (cm):"+f"{np.mean(result_y):.3f}")
			ax.set_ylabel(label_list[i])

		fig.savefig(save_filename,dpi=300)


def rms(data_list):
	ans = 0.0
	for num in data_list:
		ans += num**2
	return math.sqrt(ans/len(data_list))

		
if __name__ == "__main__":
	args = parser.parse_args()
	#result = read_orbdif_acr("../2020321_no_obs/output/grt2020321.dif")
	total_result = {}
	beg_time = gnss_time(args.year,args.beg)
	for day in range(args.length):
		t = beg_time + day*args.add
		time_label = t.str_yeardoy()
		#result = orbdif_result(os.path.join(args.dir,f"fixrate_{time_label}__logtb_fix_ind_300s")).get_sys_results()

		fname = jinja2.Template(args.dir).render(timelabel=time_label)
		if not os.path.exists(fname):
			print(fname,"not exist! skip")
			continue
		result = orbdif_result(fname).get_sat_results()
		for sat in erase_sats:
			result.pop(sat,None)
		for _,v in result.items():
			total_result.setdefault(t.doy(),[[],[],[],[]])	
			for i in range(4):
				total_result[t.doy()][i].append(v[i])

		for i in range(4):
			total_result[t.doy()][i] = rms(total_result[t.doy()][i])
	draw_ACR(total_result,args.save_name)