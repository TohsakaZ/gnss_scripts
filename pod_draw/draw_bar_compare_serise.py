#-*- coding:utf-8 -*-

import os
import argparse
import math
import jinja2 #读取ini配置文件
from urllib import parse
import numpy as np
import matplotlib
import matplotlib.pyplot as plt
from utils_orbdif import orbdif_result
from utils import erase_sats

parser = argparse.ArgumentParser()
parser.add_argument("year",type=int,help="begin of year")
parser.add_argument("beg",type=int,help="begin of doy")
parser.add_argument("length",type=int,help="length of day")
parser.add_argument("abs_filename1",help="absolute template name of read file")
parser.add_argument("abs_filename2",help="absolute template name of read file")
parser.add_argument("save_name",help="name of save figure")

def draw_ACR_compare_series(results_list,save_filename):
	with plt.style.context(['science','no-latex','grid']):
		matplotlib.rc('font',size=10.5)
		#sat_list = results_list[0].keys()
		beg_doy = 126
		sat_list = [beg_doy +i for i in range(len(results_list[0]))]
		fig,ax_list = plt.subplots(4,1,sharex=True)
		fig.subplots_adjust(hspace=0.3)
		ylabel_list = ["Along\n[cm]","Cross\n[cm]","Radiaul\n[cm]","3D\n[cm]"]
		for i,ax in enumerate(ax_list):
			result_y = [[],[],[]]
			for ii in range(len(results_list)):
				for k in range(len(sat_list)):
					result_y[ii].append(results_list[ii][k][i]/10.0)
			label_list=["SRIF-Fix-IND","SRIF-Fix-ALL"]
			#label_list=["Post-Process QC","Real-Time QC"]
			marker_list=['v','v']
			#color_list = ["steelblue","coral"]
			for ii in range(len(results_list)):
				#ax.bar([k*1.0-0.2+ii*0.4 for k in range(1,len(sat_list)+1)],result_y[ii],width=0.4,label=label_list[ii])
				ax.scatter([k*1.0 for k in range(1,len(sat_list)+1)],result_y[ii],marker=marker_list[ii],label=label_list[ii])
				#ax.bar([k-0.4 for k in range(1,len(sat_list)+1)],result_y[0],width=0.4,color='steelblue',label="post-process")
				#ax.bar([k+0.2 for k in range(1,len(sat_list)+1)],result_y[1],width=0.4,color='coral',label="real-time")
			#ax.legend(loc="upper right",framealpha=0,labelspacing=0.1)
			ax.set_xticks([k*1.0 for k in range(1,len(sat_list)+1,int(len(sat_list)/5))])
			ax.set_xticklabels([sat_list[i] for i in range(0,len(sat_list),int(len(sat_list)/5))])
			#ax.text(0.5,15,"RMS (cm):"+f"{np.mean(result_y):.3f}")
			ax.set_ylabel(ylabel_list[i])
			ax.autoscale(tight=True)
			ax.set_ylim(0,15)
			ax.set_yticks(np.linspace(10,15,2))
			print(ylabel_list[i])
			print(np.mean(result_y[0]),np.mean(result_y[1]))
		ax_list[0].legend(ncol=2,loc="lower center",bbox_to_anchor=[0.5,1.1])
		#ax_list[-1].set_ylim(0,20)
		#ax_list[-1].set_yticks(np.linspace(0,20,2))
		#ax_list[-1].set_xlabel("DOY of 2021")
		fig.savefig(save_filename,dpi=300)




		
if __name__ == "__main__":
	args = parser.parse_args()
	#abs_filename=[args.abs_filename1,args.abs_filename2,"/home/zhenghongjie/work/gnss_product/srif/orbdif_{{timelabel}}_COD_logtb_fix_300s"]
	abs_filename=[args.abs_filename1,args.abs_filename2]
	result_list=[[],[]]
	for ii in range(len(abs_filename)):
		total_result = {}
		for day in range(args.length):
			time_label = f"{args.year}{args.beg+day:03}"
			fname = jinja2.Template(abs_filename[ii]).render(timelabel=time_label)
			if not os.path.exists(fname):
				print("skip",fname)
				continue
			result = orbdif_result(fname).get_sys_results()
			result_list[ii].append(result["G"])
	draw_ACR_compare_series(result_list,args.save_name)
	