#-*- coding:utf-8 -*-
import os
import jinja2
import argparse
import enum
import numpy as np
import math
import pandas as pd
import matplotlib.pyplot as plt
import scienceplots
from utils import mjd2ymd,erase_sats,ymd2doy
from gnss_time import gnss_time

parser = argparse.ArgumentParser()
parser.add_argument("year",type=int,help="begin of year")
parser.add_argument("doy",type=int,help="begin of doy")
parser.add_argument("length",type=int,help="length of day")
parser.add_argument("orbdif",help="directory of the orbdif file")
parser.add_argument("save_name",help="name of save figure")
parser.add_argument("--part",action="store_true",default=False,help="draw sats partly")
parser.add_argument("--add",type=int,default=1)

def read_orbdif(filename,results):
	sat_list = []

	with open(filename,'r') as myfile:
		for line in myfile:
			line_list = line.split()
			if line_list[0] == "SAT":
				sat_list = line_list[1:]
				continue
			elif line_list[0] == "ACR":
				mjd = int(line_list[1])
				sod = int(line_list[2])
				y,m,d = mjd2ymd(mjd)
				_,doy = ymd2doy(y,m,d)
				results["time"].append((f"{doy}",int(sod)/60))
				for i,sat in enumerate(sat_list):
					if sat in erase_sats:
						continue	
					sat_result = results.setdefault(sat,[[],[],[]])	
					sat_result[0].append(float(line_list[3+i*3]))
					sat_result[1].append(float(line_list[4+i*3]))
					sat_result[2].append(float(line_list[5+i*3]))
				continue

	return

def get_convergence_time(sat_results,time_length,limit):
	ACR_convergence=[[],[],[]]
	for sat in sat_results.keys():
		if sat == "time":
			continue
		for i in range(3):
			count = 0
			for idx,item in enumerate(sat_results[sat][i]):
				if abs(item) <= limit[i]:
					count+=1
				else:
					count=0
				if count >=time_length:
					break
			ACR_convergence[i].append((idx-count)/12.0)
	print(ACR_convergence)
	for i in range(3):
		ACR_convergence[i]=np.mean(ACR_convergence[i])

	print(ACR_convergence)
	return ACR_convergence
				
			

def draw_ACR(sat_results,save_filename):
	y_limit = 400
	with plt.style.context(['science','no-latex','grid']):
		fig,ax_list = plt.subplots(3,1,sharex=True,figsize=(4.5,3))
		fig.subplots_adjust(hspace=0.2)
		ylabel_list=["Along(cm)","Cross(cm)","Radial(cm)"]
		for k,ax in enumerate(ax_list):
			ax.set_ylim(-y_limit,y_limit)
			ax.set_yticks(np.linspace(-y_limit,y_limit,5))
			ax.set_yticklabels(np.linspace(-y_limit/10,y_limit/10,5))
			x_list = []
			label_list=[]
			for i,item in enumerate(sat_results["time"]):
				if item[1] % 86400 == 0:
					x_list.append(i)	
					label_list.append(f"{int(item[0]):03d}")
			x_list = [ x_list[i] for i in range(0,len(x_list),max(1,int(len(x_list)/7.0)))]
			label_list= [ label_list[i] for i in range(0,len(label_list),max(1,int(len(label_list)/7.0)))]

			ax.set_xticks(x_list)
			ax.set_xticklabels(label_list)
			ax.set_ylabel(ylabel_list[k])

		del sat_results["time"]
		for sat in sat_results.keys():
			sat_data = sat_results[sat]
			time_x = range(len(sat_data[0]))
			for i,ax in enumerate(ax_list):
				#ax.scatter(time_x,sat_data[i],label=sat,marker="o",s=0.5)
				ax.plot(time_x,sat_data[i],label=sat)
				ax_list[1].legend(ncol=2,edgecolor="white",columnspacing=0,borderpad=0,handletextpad=0,handlelength=0.5,loc='center',bbox_to_anchor=(1.10,0.5),markerscale=6.0,fontsize=9)
		ax_list[-1].set_xlabel("Day of Year")
		fig.savefig(save_filename,dpi=300)

def draw_ACR_part(sat_results,save_filename):
	y_limit = 400
	with plt.style.context(['science','no-latex','grid']):
		sats = list(sat_results.keys())
		sats.remove("time")
		sats_num = len(sats)
		rows_num = math.ceil(sats_num/14)

		fig,ax_list = plt.subplots(rows_num*3,2,sharex=True,sharey=True,figsize=(4.5*2,3*rows_num))
		print(ax_list.shape)
		fig.subplots_adjust(hspace=0.3)
		ylabel_list=["Along(cm)","Cross(cm)","Radial(cm)"]

		xticks_list = []
		xtickslabel_list=[]
		for i,item in enumerate(sat_results["time"]):
			if item[1] % 86400 == 0:
				xticks_list.append(i)	
				xtickslabel_list.append(f"{int(item[0]):03d}")
		del sat_results["time"]

		xticks_list = [ xticks_list[i] for i in range(0,len(xticks_list),max(1,int(len(xticks_list)/7)))]
		xtickslabel_list= [ xtickslabel_list[i] for i in range(0,len(xtickslabel_list),max(1,int(len(xtickslabel_list)/7)))]
	
		# part cycle
		for part in range(math.ceil(sats_num/7)):
			row_idx = int(part / 2)
			col_idx = int(part % 2)
			
			# ACR ax cycle
			for acr_idx in range(len(ylabel_list)):
				print(row_idx*3+acr_idx,col_idx)
				ax = ax_list[row_idx*3+acr_idx,col_idx]	

				ax.set_ylim(-y_limit,y_limit)
				ax.set_yticks(np.linspace(-y_limit,y_limit,5))
				ax.set_yticklabels(np.linspace(-y_limit/10,y_limit/10,5))
				ax.set_xticks(xticks_list)
				ax.set_xticklabels(xtickslabel_list)
				if col_idx == 0:
					ax.set_ylabel(ylabel_list[acr_idx])

				sats_part = sats[part*7:(part+1)*7]
				for sat in sats_part:
					sat_data = sat_results[sat]
					time_x = range(len(sat_data[0]))
					ax.plot(time_x,sat_data[acr_idx],label=sat)
				
				# set legend
				if acr_idx == 1:
					ax.legend(ncol=1,edgecolor="white",loc='center',labelspacing=0.5,borderpad=0,handletextpad=0.5,handlelength=0.5,bbox_to_anchor=(1.10,0.5),markerscale=6.0,fontsize=9)

		ax_list[-1,0].set_xlabel("Day of Year")
		ax_list[-1,1].set_xlabel("Day of Year")
		fig.savefig(save_filename,dpi=300)


if __name__=="__main__":
	args = parser.parse_args()
	
	beg_time = gnss_time(args.year,args.doy)
	for i in range(args.length):
		t = beg_time + i*args.add
		
		orbdif_file = jinja2.Template(args.orbdif).render(timelabel=t.str_yeardoy())
		if not os.path.exists(orbdif_file):
			print("skipp",orbdif_file)
			continue

		result = {}
		result["time"] = []
		read_orbdif(orbdif_file,result)
		#for sat in list(result.keys()):
		#	if sat == "time":
		#		continue
		#	if sat[0] !="G":
		#		result.pop(sat,None)	
		for sat in erase_sats:
			result.pop(sat,None)
		#for sat in list(result.keys()):
		#	#if sat in ["E11","E12","E13","E15","E26","E33","E36"]:
		#	if sat not in ["time"]:
		#		result.pop(sat,None)
		get_convergence_time(result,144,[250,250,250])
		save_name = jinja2.Template(args.save_name).render(timelabel=t.str_yeardoy())
		if args.part:
			draw_ACR_part(result,save_name)
		else:
			draw_ACR(result,save_name)