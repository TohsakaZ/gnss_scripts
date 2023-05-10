#-*- coding:utf-8 -*-

import os
import argparse
import math
import jinja2 #读取ini配置文件
from urllib import parse
import numpy as np
import scienceplots
import matplotlib
import matplotlib.pyplot as plt
from utils_orbdif import orbdif_result
from utils import erase_sats

parser = argparse.ArgumentParser()
parser.add_argument("year",type=int,help="begin of year")
parser.add_argument("beg",type=int,help="begin of doy")
parser.add_argument("length",type=int,help="length of day")
parser.add_argument("abs_filename",help="absolute template name of read file")
parser.add_argument("save_name",help="name of save figure")

# pipe figure
def draw_pipe(save_filename):
	# Total 
	spend_time_data = [103.460/5,6.309+13.531,99.226,57.424,11.345,340.338-57.424-99.226-11.354-6.309-13.531-145.773]
	label=["Orbit integration","Combine observe euation","Measurement update","Time update","Ambiguity fixing","Others"]
	with plt.style.context(['science','no-latex']):
		fig,ax= plt.subplots(figsize=(4.5,3))
		ax.pie(spend_time_data, labels=label,autopct="%3.2f%%",center=(-0.75,0),
       	labeldistance=None,wedgeprops={"linewidth": 1, "edgecolor": "white"}, frame=False)
		#ax.axautoscale(tight=True)
		ax.axis('equal')
		ax.set_xlim(-1.5,1.5)
		ax.set_ylim(-1.0,1.0)
		ax.legend(loc='lower left',bbox_to_anchor=(0.65,0.2),markerscale=6.0,fontsize=9)
		fig.savefig(save_filename,dpi=300)

def read_measure_update(filename):
	with open(filename,"r") as myfile:
		for line in myfile:
			if "###MEASURE" in line:
				measure = float(line.split()[4])/10.0
			elif "###TIMEUPDATE" in line:
				timeupdate = float(line.split()[4])/10.0

	return measure,timeupdate

def read_all_time_log():
	result=[[],[],[],[],[],[]]
	for i in range(1,11):
		a,b,c = read_time_log(f"/home/zhenghongjie/work/project/pod_LSQ_3d/2021126/debug.log_QR_site{i*10}")
		for i in range(2):
			result[3*i].append(c[i])
			result[3*i+1].append(a[i])
			result[3*i+2].append(b[i])
	return result

def draw_bar_time(results,save_filename):
	with plt.style.context(['science','no-latex','grid']):
		fig,ax= plt.subplots(3,1,sharex=True)
		fig.subplots_adjust(hspace=0.2)
		site_list = [i*10 for i in range(1,11)]
		scattler_label=["pars","observations"]
		ylabel_list= ["Time[s]","Time[s]","Number"]
		for i in range(3):
			label_list = ["Time update","Measurement update"]
			color_list = ["#FFBE7A","#FA7F6F"]
			for j in range(2):
				ax[i].scatter(range(1,len(site_list)+1),results[j*3+(2-i)%3],label=label_list[j])
				#print(results[i*3+2])
				#print(results[i*3+1])
				ax[i].set_xticks(range(1,len(site_list)+1))
				ax[i].set_xticklabels(site_list)

				ax[i].autoscale(tight=True)
				ax[i].set_xlim(0,len(site_list)+1)
				#ax[i].set_ylabel("Time [s]")
			ax[i].set_ylabel(ylabel_list[i])
			#ax[i].legend(ncol=2,loc='lower center',columnspacing=2.0,bbox_to_anchor=(0.5,1))
		ax[1].set_ylim(0,6)
		ax[1].set_yticks(np.linspace(0,4,3))
		ax[0].set_ylim(0,60)
		ax[0].set_yticks(np.linspace(0, 40,3))
		ax[2].set_ylim(0,6000)
		ax[2].set_yticks(np.linspace(0,4000,3))
		#ax[2].scatter(range(1,len(site_list)+1),results[0],label=scattler_label[i],color="#FFBE7A")
		#ax[2].scatter(range(1,len(site_list)+1),results[3],label=scattler_label[i],color="#FA7F6F")
		#ax[2].legend(loc='upper left')
		#ax[2].set_ylabel("Number")

		ax[0].legend(ncol=2,loc='lower center',columnspacing=2.0,bbox_to_anchor=(0.5,1))
		ax[-1].set_xlabel("Number of sites")
		fig.align_ylabels(ax[:])
		fig.savefig(save_filename,dpi=300)


def read_time_log(filename):
	with open(filename,"r") as myfile:
		eigen_time=[[],[]]
		newmat_time=[[],[]]
		par=[[],[]]
		count =0
		for line in myfile:
			if "matrix" in line:
				count= (count+1) %2
				if count ==1:
					par[count].append(int(line.split()[3])-int(line.split()[5]))
				else:
					par[count].append(int(line.split()[-1]))
			elif "Eigen" in line:
				eigen_time[count].append(float(line.split()[2]))
			elif "Nemat" in line:
				newmat_time[count].append(float(line.split()[2]))
	for i in range(2):
		eigen_time[i] =np.mean(eigen_time[i])
		newmat_time[i] = np.mean(newmat_time[i])
		par[i] = np.mean(par[i])
	return eigen_time,newmat_time,par

def read_combine_equ(filename):
	with open(filename,"r") as myfile:
		for line in myfile:
			if "###COMBINE_EQU" in line:
				return 	float(line.split()[4])/10.0
	return None

def read_all_combine_equ():
	result=[[],[],[],[]]
	speed_up=[]
	for thread in [1,2,3,4,5,6,7,8]:
		temp_up=[]
		for i in range(4):
			result[i].append(read_combine_equ(f"/home/zhenghongjie/work/project/pod_LSQ_3d/2021126/great_podlsq.app_log_thread{thread}_site{25*(i+1)}"))
			temp_up.append(result[i][0]/result[i][-1])
		speed_up.append(np.mean(temp_up))
	#result.insert(0,speed_up)
	return result

def read_debug_log(filename):
	with open(filename,"r") as myfile:
		for line in myfile:
			if "####InitOI:" in line:
				return float(line.split()[1])/1000.0

def read_all_debug_log():
	result=[]
	for thread in range(1,11):
		result.append(read_debug_log(f"/home/zhenghongjie/work/project/pod_LSQ_3d/2021126/debug.log_oi_thread{thread}"))
	return result
		
def draw_bar_speedup(result,save_filename):
	with plt.style.context(['science','no-latex','grid']):
		fig,ax= plt.subplots(1,1,sharex=True)
		label_list = ["A","C","R","1D"]
		thread_list = range(1,11)
		ax.bar(range(1,11),result,label="Orbit Integration")

		ax.set_xticks(range(1,len(thread_list)+1))
		ax.set_xticklabels(thread_list)
		ax.autoscale(tight=True)
		ax.set_xlim(0,len(thread_list)+1)
		ax.set_ylim(0,120)
		ax.set_yticks(np.linspace(0,120,7))
		ax.set_ylabel("Time [s]")

		ax2 = ax.twinx()
		up_ration = [result[0]/float(result[i])*100.0 for i in range(len(thread_list))]
		e_data = [up_ration[i]/100.0/(i+1) for i in range(len(up_ration))]
		print(e_data)
		ax2.scatter(range(1,len(thread_list)+1),up_ration,label="Speedup",color="red")
		ax2.set_ylim(0,600)
		ax2.set_ylabel("Speedup [%]")

		ax.set_xlabel("Number of thread")
		ax.legend(ncol=2,loc='lower center',columnspacing=2.0,bbox_to_anchor=(0.15,1))
		ax2.legend(ncol=2,loc='lower center',columnspacing=2.0,bbox_to_anchor=(0.85,1))

		fig.savefig(save_filename,dpi=300)


def read_all_time(filename,epoch_num,site):
	total_time = 0.0
	with open(filename,"r") as myfile:
		for line in myfile:
			if "###" not in line:
				continue
			if "TOTAL" in line:
				break
			if "OI" in line:
				total_time += float(line[1]) / 288
			if "AMBFIX" in line:
				total_time += float(line.split()[-2]) / 60
				if int(float(line.split()[-2])) == 0:
					with open(f"/home/zhenghongjie/work/project/pod_SRIF_GEC_site{site}_thread1/2021210_noise11_QcOpti3/great_podlsq.app_log","r") as myfile:
						for line in myfile:
							if "AMBFIX" in line:
								total_time += float(line.split()[-2]) /60
			else:	
				total_time += float(line.split()[-2]) / epoch_num
	with open("debug.log","r") as myfile:
		for line in myfile:
			if "####InitOI" in line:
				line = line.split()
				total_time += float(line[1]) / 288
	return total_time

def draw_bar_compare_time(results,save_filename):
	with plt.style.context(['science','no-latex','grid']):
		matplotlib.rc('font',size=10.5)
		sys_list = list(results.keys())
		sys_list.sort()	

		fig,ax_list = plt.subplots(1,1,sharex=True,figsize=(6.75,4.5))
		fig.subplots_adjust(hspace=0.2)
		ylabel_list = ["CPU Time (sec)"]
		ax = ax_list
		label_list=["G","GE","GEC","GREC"]
		color_list = ["steelblue","coral"]
		count = 0
		for sys,sys_result in results.items():
			ax.bar([k*2.0-0.6+count*0.4 for k in range(1,len(sys_result)+1)],sys_result,width=0.4,label=sys)
			count += 1	

		ax.set_xticks([k*2.0 for k in range(1,len(range(60,180,30))+1)])
		ax.set_xticklabels(range(60,180,30))
		#ax.text(0.5,15,"RMS (cm):"+f"{np.mean(result_y):.3f}")
		ax.set_xlabel("Number of Stations")
		ax.set_ylabel(ylabel_list[0])
		ax.autoscale(tight=True)
		#ax.set_ylim(0,15)
		ax.set_yticks(np.linspace(0,100,6))
		ax.legend(ncol=4,loc='lower center',bbox_to_anchor=[0.5,1.0])

		#ax_list[-1].set_ylim(0,40)
		#ax_list[-1].set_yticks(np.linspace(10,30,3))
		#fig.align_ylabels(ax[:])
		fig.savefig(save_filename,dpi=600)
	

def draw_bar(results,save_filename):
	with plt.style.context(['science','no-latex','grid']):
		fig,ax= plt.subplots(3,1,sharex=True,figsize=(4,4))
		fig.subplots_adjust(hspace=0.3)
		label_list = ["A","C","R","1D"]
		thread_list = [1,2,3,4,5,6,7,8]
		for i in range(4):
			ax[0].bar(range(1,len(thread_list)+1),results[i],label=f'site-{25*(4-i)}')
		ax[0].set_xticks(range(1,len(thread_list)+1))
		ax[0].set_xticklabels(thread_list)
		ax[0].autoscale(tight=True)
		ax[0].set_xlim(0,len(thread_list)+1)
		ax[0].set_ylim(0,0.65)
		ax[0].set_ylabel("Time [s]")
		ax[0].legend(ncol=2,loc='lower center',columnspacing=2.0,bbox_to_anchor=(0.5,1))

		#ax2 = ax.twinx()
		#ax2.scatter(range(1,len(thread_list)+1),results[-1],label="speedup")
		for i in range(4):
			y_data= [ results[i][0]/results[i][k]*100.0 for k in range(len(results[i]))]
			ax[1].scatter(range(1,len(thread_list)+1),y_data,label=f'site-{25*(i+1)}')
			e_data = [ y_data[i]/100.0/(i+1) for i in range(len(y_data))]
			ax[2].plot(range(1,len(thread_list)+1),e_data,marker="v",label=f'site-{25*(i+1)}')
		ax[2].set_xticks(range(1,len(thread_list)+1))
		ax[2].set_xticklabels(thread_list)
		ax[2].autoscale(tight=True)
		ax[2].set_xlim(0,len(thread_list)+1)
		ax[1].set_ylim(0,400)
		ax[2].set_ylim(0,1.2)
		ax[1].set_ylabel("Speedup [%]")
		ax[2].set_ylabel("Efficiency")
		#ax[1].legend(ncol=2,loc='lower center',columnspacing=2.0,bbox_to_anchor=(0.5,1))


		ax[2].set_xlabel("Number of thread")
		#for i,ax in enumerate(ax_list):
		#	ax.set_ylim(0,20)
		#	ax.set_yticks(np.linspace(0,20,5))
		#	result_y = []
		#	rms_value = 0.0
		#	for sat in sat_list:
		#		result_y.append(sat_results[sat][i]/10.0)
		#		rms_value += result_y[-1] ** 2
		#	rms_value = math.sqrt(rms_value/len(sat_list))
		#	ax.bar(range(1,len(sat_list)+1),result_y,width=0.6,label=label_list[i])
		#	ax.set_xticks(range(1,len(sat_list)+1))
		#	ax.set_xticklabels(sat_list,rotation="vertical")
		#	ax.text(0.5,15,"RMS (cm):"+f"{np.mean(result_y):.3f}")
		#	ax.set_ylabel(label_list[i])

		fig.align_ylabels(ax[:])
		fig.savefig(save_filename,dpi=300)


		
if __name__ == "__main__":
	crt_dir = os.getcwd()
	results={}
	for sys in ["G","GE","GEC","GREC"]:
		results.setdefault(sys,[])
		for site in range(60,180,30):
			dirname = f"/home/zhenghongjie/work/project/pod_SRIF_{sys}_site{site}_thread1/2021210_noise11_QcOpti3"
			print("chdir ",dirname)
			os.chdir(dirname)
			if "R" in sys:
				epoch_num = 60
			else:
				epoch_num = 288+60
			results[sys].append(read_all_time("great_podlsq.app_log",epoch_num,site))
	os.chdir(crt_dir)	
	print(results)
	draw_bar_compare_time(results,"all_time_statistic.png")
