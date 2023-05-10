#-*- coding:utf-8 -*-

import numpy as np
import matplotlib.pyplot as plt

def read_qc_num_time(input_file):
	time=[]
	num=[]
	with open(input_file,"r") as myfile:
		for line in myfile:
			if "QualityControl" in line:
				line = line.split()
				num.append(int(line[-1]))
				time.append(float(line[-5]))
	return num,time

def draw_scatter(num_list,label_list,time_list,save_filename):
	y_limit = 150
	with plt.style.context(['science','no-latex','grid']):
		#fig,ax= plt.subplots(1,1,sharex=True,figsize=(2,1))
		fig,ax = plt.subplots(2,1,sharex=True,figsize=(3,2))
		fig.subplots_adjust(hspace=0.2)
		#ylabel_list=["Along(cm)","Cross(cm)","Radial(cm)"]
		#ax[0].set_ylim(0,y_limit)
		#ax[0].set_yticks(np.linspace(0,y_limit,4))
		#ax[0].set_yticklabels([int(i) for i in np.linspace(0,y_limit,4)])
		ax[0].scatter(range(len(num_list)),num_list,lw=0.1,s=10)
		ax[0].set_ylabel("Outliers")

		#label_list= x_list

		#ax[1].set_ylim(0,y_limit)
		#ax[1].set_yticks(np.linspace(0,y_limit,4))
		#ax[1].set_yticklabels([int(i) for i in np.linspace(0,y_limit,4)])
		for label,time in zip(label_list,time_list):
			ax[1].scatter(range(len(time)),time,lw=0.01,s=10,label=label)
			ax[1].set_ylabel("Time (sec)")
		#ax[1].legend(title="ratio",loc='lower left',bbox_to_anchor=(1.20,0.0))
		ax[1].legend(title="ratio",ncol=2,edgecolor="white",columnspacing=0,borderpad=0,handletextpad=0,handlelength=1.0,loc='center left',bbox_to_anchor=(1.05,0.5))
		#ax.set_xticks(x_list)
		#ax.set_xticklabels(label_list)

		#ax.autoscale(tight=True)
		ax[1].set_xlabel("Time epoch")

		fig.savefig(save_filename,dpi=300)

def main():
	#label_list=["0.0001","0.0002","0.0004","0.0006","0.0008","0.001","0.005"]
	label_list=["0.0001","0.0005","0.001","0.005","0.01"]
	time_list=[]
	num_list=[]
	for label in label_list:
		num,time  = read_qc_num_time(f"/home/zhenghongjie/work/project/pod_SRIF_GREC_detect_{label}/2021210_noise11_QcOpti3/debug.log")
		time_list.append(time)
		num_list.append(num)
	draw_scatter(num_list[1],label_list,time_list,"SRIF_QC_confidence90.png")

if __name__=="__main__":
	main()