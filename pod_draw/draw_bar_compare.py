#-*- coding:utf-8 -*-

import os
import argparse
import math
import jinja2 #读取ini配置文件
from urllib import parse
import numpy as np
import matplotlib.pyplot as plt
import matplotlib
from utils_orbdif import orbdif_result
from utils import erase_sats,BDS2_IGSO

parser = argparse.ArgumentParser()
parser.add_argument("year",type=int,help="begin of year")
parser.add_argument("beg",type=int,help="begin of doy")
parser.add_argument("length",type=int,help="length of day")
parser.add_argument("abs_filename1",help="absolute template name of read file")
parser.add_argument("abs_filename2",help="absolute template name of read file")
parser.add_argument("save_name",help="name of save figure")

def draw_ACR_compare(results_list,save_filename):
	with plt.style.context(['science','no-latex','grid']):
		matplotlib.rc('font',size=10.5)
		sat_list = list(results_list[0].keys())
		sat_list.sort()	
		# for BDS
		#temp_sats=[]
		#for sat in sat_list:
		#	if sat in BDS2_IGSO:
		#		temp_sats.append(sat)	
		#for sat in sat_list:
		#	if sat not in temp_sats:
		#		temp_sats.append(sat)
		#sat_list = temp_sats
		fig,ax_list = plt.subplots(4,1,sharex=True,figsize=(6.75,4.5))
		#fig,ax_list = plt.subplots(4,1,sharex=True,figsize=(6.0,4.5))
		#fig,ax_list = plt.subplots(4,1,sharex=True)
		fig.subplots_adjust(hspace=0.2)
		ylabel_list = ["Along [cm]","Cross [cm]","Radiaul [cm]","3D [cm]"]
		for i,ax in enumerate(ax_list):
			result_y = [[],[],[]]
			for ii in range(len(results_list)):
				for sat in sat_list:
					result_y[ii].append(results_list[ii][sat][i]/10.0)
			label_list=["QC-old","QC-new-sigma95_stdres"]
			#label_list=["SRIF-Float","SRIF-Fix-IND","SRIF-Fix-ALL"]
			#color_list = ["blue","gold"]
			color_list = ["steelblue","coral"]
			#color_list = ["#82B0D2","#FFBE7A","#FA7F6F"]
			#color_list = ["#4d85bd","#f4903d","#56a95a"]
			#color_list = ["#7fa5b7","#395889","#d22026"]
			for ii in range(len(results_list)):
				#ax.bar([k*1.3-0.6+ii*0.4 for k in range(1,len(sat_list)+1)],result_y[ii],width=0.4,label=label_list[ii],color=color_list[ii])
				ax.bar([k*1.0-0.2+ii*0.4 for k in range(1,len(sat_list)+1)],result_y[ii],width=0.4,label=label_list[ii],color=color_list[ii])
				#ax.bar([k-0.4 for k in range(1,len(sat_list)+1)],result_y[0],width=0.4,color='steelblue',label="post-process")
				#ax.bar([k+0.2 for k in range(1,len(sat_list)+1)],result_y[1],width=0.4,color='coral',label="real-time")
			#ax.legend(loc="upper right",framealpha=0,labelspacing=0.1)
			ax.set_xticks([k*1.0 for k in range(1,len(sat_list)+1)])
			ax.set_xticklabels(sat_list,rotation="vertical")
			#ax.text(0.5,15,"RMS (cm):"+f"{np.mean(result_y):.3f}")
			ax.set_ylabel(ylabel_list[i])
			ax.autoscale(tight=True)
			ax.set_ylim(0,15)
			ax.set_yticks(np.linspace(0,10,3))
			print(ylabel_list[i])
			print(np.mean(result_y[0]),np.mean(result_y[1]))
			#print(np.mean(result_y[0]),np.mean(result_y[1]),np.mean(result_y[2]))
		ax_list[0].legend(ncol=3,loc='lower center',bbox_to_anchor=[0.5,1.0])
		#ax_list[-1].set_ylim(0,40)
		#ax_list[-1].set_yticks(np.linspace(10,30,3))
		fig.savefig(save_filename,dpi=600)

		
if __name__ == "__main__":
	args = parser.parse_args()
	#abs_filename=[args.abs_filename1,args.abs_filename2,"/home/zhenghongjie/work/gnss_product/srif_new/orbdif_{{timelabel}}_COD_logtbQC_fix_all_30s_C"]
	abs_filename=[args.abs_filename1,args.abs_filename2]
	result_list=[]
	for ii in range(len(abs_filename)):
		total_result = {}
		for day in range(args.length):
			#if args.beg+day==133:
			#	continue
			time_label = f"{args.year}{args.beg+day:03}"
			fname = jinja2.Template(abs_filename[ii]).render(timelabel=time_label)
			result = orbdif_result(fname).get_sat_results()
			for k,v in result.items():
				total_result.setdefault(k,[[],[],[],[]])	
				for i in range(4):
					total_result[k][i].append(v[i])
		for sat in erase_sats:
			total_result.pop(sat,None)
		for k,v in total_result.items():
			for i in range(4):
				total_result[k][i] = np.mean(v[i])
		result_list.append(total_result)
	draw_ACR_compare(result_list,args.save_name)
	