#-*- coding:utf-8 -*-

import os
import argparse
import math
import jinja2 #读取ini配置文件
from urllib import parse
import numpy as np
import matplotlib.pyplot as plt
import matplotlib
import scienceplots
import pandas as pd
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
		#fig,ax_list = plt.subplots(4,1,sharex=True,figsize=(6.75,4.5))
		fig,ax_list = plt.subplots(4,1,sharex=True,figsize=(4.5,4.5),constrained_layout=True)
		#fig,ax_list = plt.subplots(4,1,sharex=True)
		#fig.subplots_adjust(hspace=0.2)
		ylabel_list = ["Along/cm","Cross/cm","Radial/cm","3D/cm"]
		for i,ax in enumerate(ax_list):
			result_y = [[],[],[]]
			for ii in range(len(results_list)):
				for sat in sat_list:
					result_y[ii].append(results_list[ii][sat][i])
			#label_list=["QC-old","QC-new-sigma95_stdres"]
			#label_list=["SRIF-Float","SRIF-Fix-IND","SRIF-Fix-ALL"]
			label_list=["Ultra-Rapid","SRIF-Float","SRIF-Fix"]
			#color_list = ["blue","gold"]
			#color_list = ["steelblue","coral"]
			color_list = ["#82B0D2","#FFBE7A","#FA7F6F"]
			#color_list = ["#4d85bd","#f4903d","#56a95a"]
			#color_list = ["#7fa5b7","#395889","#d22026"]
			for ii in range(len(results_list)):
				#ax.bar([k*1.0-0.2+ii*0.4 for k in range(1,len(sat_list)+1)],result_y[ii],width=0.4,label=label_list[ii],color=color_list[ii])
				ax.bar([k*1.5-0.6+ii*0.4 for k in range(1,len(sat_list)+1)],result_y[ii],width=0.4,label=label_list[ii],color=color_list[ii])
				#ax.bar([k-0.4 for k in range(1,len(sat_list)+1)],result_y[0],width=0.4,color='steelblue',label="post-process")
				#ax.bar([k+0.2 for k in range(1,len(sat_list)+1)],result_y[1],width=0.4,color='coral',label="real-time")
			#ax.legend(loc="upper right",framealpha=0,labelspacing=0.1)
			#ax.set_xticks([k*1.0 for k in range(1,len(sat_list)+1)])
			ax.set_xticks([k*1.5-0.2 for k in range(1,len(sat_list)+1)])
			ax.set_xticklabels(sat_list,rotation="vertical")
			#ax.text(0.5,15,"RMS (cm):"+f"{np.mean(result_y):.3f}")
			ax.set_ylabel(ylabel_list[i])
			ax.autoscale(tight=True)
			ax.set_ylim(0,30)
			ax.set_yticks(np.linspace(0,30,4))
			print(ylabel_list[i])
			print(np.mean(result_y[0]),np.mean(result_y[1]))
			#print(np.mean(result_y[0]),np.mean(result_y[1]),np.mean(result_y[2]))
		ax_list[0].legend(ncol=3,loc='lower center',bbox_to_anchor=[0.5,1.0])
		#ax_list[-1].set_ylim(0,40)
		#ax_list[-1].set_yticks(np.linspace(10,30,3))
		fig.savefig(save_filename,dpi=600)

		
if __name__ == "__main__":
	# example data
	#srif_float =A	18.94011778	15.29896679	16.30403693	19.13232019	10.96254173	20.1237664	18.86942273	15.54687087	17.68608659	9.768711209	7.263034831	10.14978356	8.601911862	9.194155752	8.660305976	10.01765985	10.41832501	15.35752822	17.67804599	13.53129371	12.61459145	11.27370068	12.25901299	13.34435477	7.335397173	8.424763213
	#			 C	14.42488152	12.96265012	14.82584956	15.10825713	11.65135744	12.42179372	7.203756337	5.987304743	8.766790196	9.214584289	9.072700624	8.989938876	8.113540703	6.012417155	6.978958364	5.31194872	6.686199103	3.693247829	4.750721406	4.336987232	4.706166907	7.868626519	6.171918626	4.463721112	5.785657869	5.566983221
	#			 R	7.803671652	7.615482686	8.620938552	11.57368326	9.880874451	10.54528717	3.626011205	3.36240175	2.657541129	4.283951628	4.289263725	4.064924151	4.428283172	4.087674826	3.547045364	5.892745397	5.464570506	6.293075418	6.332594216	6.262910721	6.231649004	2.95022744	4.206046249	5.89435151	5.817104757	3.996270005
	#			 3D	25.05399289	21.44957481	23.66322076	26.98620487	18.80327448	25.89343575	20.52065245	16.9958453	19.91775073	14.09569168	12.38803273	14.1548831	12.62664335	11.72137985	11.67425759	12.77868367	13.53175101	17.00283949	19.36967768	15.52834243	14.8360835	14.06113268	14.35502714	15.25581824	11.00548029	10.85993146
	xlsx = pd.ExcelFile("RMS.xlsx")
	rms_result = pd.read_excel(xlsx,"Sheet1")
	sat_list = rms_result.columns.to_numpy()[2:]
	print(sat_list)
	filter_fix ={}
	filter_float={}
	ultra={}

	sat_MEO = sat_list[6:]	
	print(sat_MEO)
	
	sat_GEO = sat_list[:6]
	print(sat_GEO)

	for sat in sat_MEO:
		filter_fix[sat]=[rms_result.at[0,sat],rms_result.at[1,sat],rms_result.at[2,sat],rms_result.at[3,sat]]
		filter_float[sat]=[rms_result.at[5,sat],rms_result.at[6,sat],rms_result.at[7,sat],rms_result.at[8,sat]]
		ultra[sat]=[rms_result.at[10,sat],rms_result.at[11,sat],rms_result.at[12,sat],rms_result.at[13,sat]]

	result_list=[ultra,filter_float,filter_fix]
	draw_ACR_compare(result_list,"test_bar_compare_MEO.svg")
	exit(0)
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
	