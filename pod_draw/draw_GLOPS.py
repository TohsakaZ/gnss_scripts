#-*- coding:utf-8 -*-

import numpy as np
import matplotlib.pyplot as plt

def read_matrix_multiply_flops(input_file):
	result = []
	with open(input_file,"r") as myfile:
		for line  in myfile:
			if "Thread" in line:
				thread_num = int(line.split()[-2])
				secs_total = 0.0
				for i in range(5):
					line = myfile.readline()
					secs_total += float(line.split()[-2])
				secs = secs_total / 5.0
				gflops = 5000.0**3 / 1e9 / secs
				result.append(gflops)
	print(result)	
				

def read_spend_time(input_file):
	result=[[],[]]
	with open(input_file,"r") as myfile:
		for line in myfile:
			if "Measurement" in line:
				line = line.split()
				result[0].append(float(line[-2]))
			elif "Time_update" in line:
				line = line.split()
				result[1].append(float(line[-2]))

	return result

def draw_scatter(measure_list,timeupdate_list,save_name):
	
	with plt.style.context(['science','no-latex','grid']):
		#fig,ax= plt.subplots(1,1,sharex=True,figsize=(2,1))
		fig,ax = plt.subplots(2,1,sharex=True,figsize=(3,2))
		fig.subplots_adjust(hspace=0.2)
		#ylabel_list=["Along(cm)","Cross(cm)","Radial(cm)"]
		#ax[0].set_ylim(0,y_limit)
		#ax[0].set_yticks(np.linspace(0,y_limit,4))
		#ax[0].set_yticklabels([int(i) for i in np.linspace(0,y_limit,4)])
		ax[0].scatter(range(len(measure_list[0])),measure_list[0],lw=0.1,s=10,label="M_old")
		ax[0].scatter(range(len(measure_list[1])),measure_list[1],lw=0.1,s=10,label="M_new")
		ax[0].set_ylabel("Time (sec)")
		ax[0].legend(ncol=1,edgecolor="white",columnspacing=0,borderpad=0,handletextpad=0,handlelength=1.0,loc='center left',bbox_to_anchor=(1.00,0.5))

		#label_list= x_list

		ax[1].scatter(range(len(timeupdate_list[0])),timeupdate_list[0],lw=0.1,s=10,label="T_old")
		ax[1].scatter(range(len(timeupdate_list[1])),timeupdate_list[1],lw=0.1,s=10,label="T_new")
		ax[1].set_ylabel("Time (sec)")
		ax[1].legend(ncol=1,edgecolor="white",columnspacing=0,borderpad=0,handletextpad=0,handlelength=1.0,loc='center left',bbox_to_anchor=(1.00,0.5))

		#ax.autoscale(tight=True)
		ax[1].set_xlabel("Time Epoch")

		fig.savefig(save_name,dpi=300)

def read_averge_flops(input_file):
	result=[[],[]]
	with open(input_file,"r") as myfile:
		count = 0
		for line in myfile:
			if "matrix" in line:
				line = line.split()
				row = float(line[-3])
				col = float(line[-1])
				flops = 2*col**2*(row-col/3) / 1e9

				line = myfile.readline()
				line = line.split()
				sec = float(line[-2])
				result[count].append(flops/sec);
				count = (count+1)%2

	# average
	#result[0]=np.mean(np.array(result[0])) 
	#result[1]=np.mean(np.array(result[1])) 

	return np.mean(np.array(result[0]+result[1]))

def draw_ACR(x_list,site_results,save_filename):
	y_limit = 150
	with plt.style.context(['science','no-latex','grid']):
		#fig,ax= plt.subplots(1,1,sharex=True,figsize=(2,1))
		fig,ax = plt.subplots(figsize=(3,2))
		fig.subplots_adjust(hspace=0.2)
		#ylabel_list=["Along(cm)","Cross(cm)","Radial(cm)"]
		ax.set_ylim(0,y_limit)
		ax.set_yticks(np.linspace(0,y_limit,4))
		ax.set_yticklabels([int(i) for i in np.linspace(0,y_limit,4)])

		label_list= x_list

		ax.set_xticks(x_list)
		ax.set_xticklabels(label_list)

		ax.set_ylabel("Gflops")

		for site,y_list in site_results.items():
			ax.plot(x_list,y_list,label=site,marker=".")

		ax.legend(title="thread_num",ncol=2,edgecolor="white",columnspacing=0,borderpad=0,handletextpad=0,handlelength=1.0,loc='center left',bbox_to_anchor=(1.00,0.5))
		#ax.legend(title="thread_num",loc='lower left',bbox_to_anchor=(1.20,0.0))
		#ax.autoscale(tight=True)
		ax.set_xlabel("Number of Sites")

		fig.savefig(save_filename,dpi=300)

def read_all():
	result={}
	site_list = (30,60,90,120,150,180,210,240)
	thread_list = (1,2,4,6,8,10,12)
	for site_num in site_list:
		print("site",site_num)
		for thread_num in thread_list:
			result.setdefault(thread_num,[])
			input_file = f"/home/zhenghongjie/work/project/pod_SRIF_GREC_site{site_num}_thread{thread_num}/2021210_noise11_QcOpti3/debug.log"
			ans = read_averge_flops(input_file)
			result[thread_num].append(ans)

	draw_ACR(site_list,result,"QR_parallel.png")

if __name__=="__main__":
	#read_all() 
	#read_matrix_multiply_flops()
	site_num=120
	thread_num=1
	input_file = f"/home/zhenghongjie/work/project/pod_SRIF_GREC_site{site_num}_thread{thread_num}/2021210_noise11_QcOpti3/debug.log"
	m_old,t_old=read_spend_time(input_file)

	thread_num=6
	input_file = f"/home/zhenghongjie/work/project/pod_SRIF_GREC_site{site_num}_thread{thread_num}/2021210_noise11_QcOpti3/debug.log"
	m_new,t_new=read_spend_time(input_file)

	draw_scatter([m_old,m_new],[t_old,t_new],"QR_time.png")

