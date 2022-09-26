#-*- coding:utf-8 -*-

import os
import argparse
import math
import jinja2 #读取ini配置文件
from urllib import parse
import numpy as np
import matplotlib.pyplot as plt
from utils_orbdif import orbdif_result
from utils import erase_sats

parser = argparse.ArgumentParser()
parser.add_argument("year",type=int,help="begin of year")
parser.add_argument("beg",type=int,help="begin of doy")
parser.add_argument("length",type=int,help="length of day")
parser.add_argument("abs_filename",help="absolute template name of read file")
parser.add_argument("save_name",help="name of save figure")


def draw_ACR(sat_results,save_filename):
	with plt.style.context(['science','no-latex','grid']):
		sat_list = sat_results.keys()
		fig,ax_list = plt.subplots(4,1,sharex=True,figsize=(4.5,3))
		fig.subplots_adjust(hspace=0.05)
		label_list = ["Along\n[cm]","Cross\n[cm]","Radial\n[cm]","3D\n[cm]"]
		for i,ax in enumerate(ax_list):
			ax.set_yticks(np.linspace(0,20,5))
			result_y = []
			rms_value = 0.0
			for sat in sat_list:
				result_y.append(sat_results[sat][i]/10.0)
				rms_value += result_y[-1] ** 2
			rms_value = math.sqrt(rms_value/len(sat_list))
			ax.bar(range(1,len(sat_list)+1),result_y,label=label_list[i])
			ax.set_xticks(range(1,len(sat_list)+1))
			ax.set_xticklabels(sat_list,rotation="vertical")
			ax.text(4,22,"Mean:"+f"{np.mean(result_y):.1f}")
			ax.set_ylabel(label_list[i])
			ax.autoscale(tight=True)
			ax.set_ylim(0,45)
			ax.set_yticks(np.linspace(20,40,2))

		fig.savefig(save_filename,dpi=300)

		
if __name__ == "__main__":
	args = parser.parse_args()
	total_result = {}
	for day in range(args.length):
		time_label = f"{args.year}{args.beg+day:03}"
		fname = jinja2.Template(args.abs_filename).render(timelabel=time_label)
		if not os.path.exists(fname):
			print(fname,"not exist! skip")
			continue
		result = orbdif_result(fname).get_sat_results()
		for k,v in result.items():
			total_result.setdefault(k,[[],[],[],[]])	
			for i in range(4):
				total_result[k][i].append(v[i])
	for sat in erase_sats:
		total_result.pop(sat,None)

	#for s in list(total_result.keys()):
	#	if s[0]!="E":
	#		total_result.pop(s,None)
		#if s in ["E11","E12","E13","E15","E26","E33","E36"]:
		#	total_result.pop(s,None)

	for k,v in total_result.items():
		for i in range(4):
			total_result[k][i] = np.mean(v[i])
	draw_ACR(total_result,args.save_name)
	