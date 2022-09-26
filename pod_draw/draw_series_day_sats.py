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
#parser.add_argument("abs_filename2",help="absolute template name of read file")
parser.add_argument("save_name",help="name of save figure")

def draw_ACR_compare_series(results_list,save_filename):
	with plt.style.context(['science','no-latex','grid']):
		matplotlib.rc('font',size=10.5)
		sats = list(results_list.keys())
		sats_num = len(sats)
		rows = math.ceil(sats_num / 14 )
		fig,ax_list = plt.subplots(rows,2,sharex=True,sharey=True,figsize=(6,3))
		fig.subplots_adjust(hspace=0.3,wspace=1)
		ylabel_list = ["Along\n[cm]","Cross\n[cm]","Radiaul\n[cm]","3D\n[cm]"]
		marker_list=['v','v']
		print(ax_list.shape)
		for i in range(math.ceil(sats_num/7)):
			print(math.floor(i/2),i%2)
			for ii in range(7):
				if i*7+ii >= sats_num:
					break
				sat = sats[i*7+ii]
				v = results_list[sat]	
				x_list,y_list = np.array(v).T
				ax_list[math.floor(i/2),i%2].plot(x_list,y_list,label=sat)
			if i%2 ==0:
				ax_list[math.floor(i/2),i%2].set_ylabel(ylabel_list[-1])

			ax_list[math.floor(i/2),i%2].legend(ncol=2,edgecolor="white",columnspacing=0,borderpad=0,handletextpad=0,handlelength=0.5,loc='upper left',bbox_to_anchor=(1.0,1.1),markerscale=1.0,fontsize=9)
			
		ax_list[-1,0].set_xlabel("DOY of 2021")
		ax_list[-1,1].set_xlabel("DOY of 2021")
		#ax.set_xticks([k*1.0 for k in range(1,len(sat_list)+1,int(len(sat_list)/5))])
		#ax.set_xticklabels([sat_list[i] for i in range(0,len(sat_list),int(len(sat_list)/5))])
		#ax.text(0.5,15,"RMS (cm):"+f"{np.mean(result_y):.3f}")
		#ax_list.autoscale(tight=True)
		#ax_list.set_ylim(0,15)
		#ax_list.set_yticks(np.linspace(10,15,2))
		#print(ylabel_list[i])
		#print(np.mean(result_y[0]),np.mean(result_y[1]))
		#ax_list[0].legend(ncol=2,loc="lower center",bbox_to_anchor=[0.5,1.1])
		fig.savefig(save_filename,dpi=300)




		
if __name__ == "__main__":
	args = parser.parse_args()
	#abs_filename=[args.abs_filename1,args.abs_filename2,"/home/zhenghongjie/work/gnss_product/srif/orbdif_{{timelabel}}_COD_logtb_fix_300s"]
	#abs_filename=[args.abs_filename1,args.abs_filename2]
	abs_filename=[args.abs_filename1]
	for ii in range(len(abs_filename)):
		total_result = {}
		for day in range(args.length):
			time_label = f"{args.year}{args.beg+day:03}"
			fname = jinja2.Template(abs_filename[ii]).render(timelabel=time_label)
			if not os.path.exists(fname):
				print("skip",fname)
				continue
			result = orbdif_result(fname).get_sat_results()
			for k,v in result.items():
				if k[0]!="G":
					continue
				total_result.setdefault(k,[]).append([args.beg+day,v[3]])
	draw_ACR_compare_series(total_result,args.save_name)
	