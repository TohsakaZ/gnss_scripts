#-*- coding:utf-8 -*-
# draw ambiguity fix pic 
#      scatter figure
import jinja2
import argparse
import  matplotlib.pyplot as plt
import numpy as np

parser = argparse.ArgumentParser()
parser.add_argument("year",type=int,help="begin of year")
parser.add_argument("beg",type=int,help="begin of doy")
parser.add_argument("length",type=int,help="length of day")
parser.add_argument("abs_filename1",help="absolute template name of read file")
parser.add_argument("abs_filename2",help="absolute template name of read file")
parser.add_argument("save_name",help="name of save figure")

def read_fix_rate_file(filename):
	wl_rate=[]
	nl_rate=[]
	with open(filename,"r") as myfile:
		for line in myfile:
			if "Dd WL" in line:
				line = line.split()
				wl_rate.append(float(line[9])/float(line[4])*100.0)
			elif "Dd NL" in line:
				line = line.split()
				nl_rate.append(float(line[9])/float(line[4])*100.0)
	return wl_rate,nl_rate
	#return np.mean(wl_rate)*100.0,np.mean(nl_rate)*100.0

def read_fix_num_file(filename):
	wl_rate=[]
	nl_rate=[]
	with open(filename,"r") as myfile:
		for line in myfile:
			if "Dd WL" in line:
				line = line.split()
				wl_rate.append(float(line[9]))
			elif "Dd NL" in line:
				line = line.split()
				nl_rate.append(float(line[9]))
	return wl_rate,nl_rate
	
def draw_fix_rate(wl_results,nl_results,day_length,save_filename):
	with plt.style.context(['science','no-latex','grid']):
		fig,ax_list = plt.subplots(2,1,sharex=True)
		fig.subplots_adjust(hspace=0.1)
		results=[wl_results,nl_results]
		beg_day = 126
		ylabel_list = ["WL [%]","NL [%]"]
		for i,ax in enumerate(ax_list):
			label_list = ["SRIF-Fix-IND","SRIF-Fix-ALL"]
			color_list = ["#fe817d","#81b8df"]
			for ii in range(len(results[i])):
				#doy_list = [beg_day+i for i in range(len(results[i][ii]))]
				doy_list = np.linspace(beg_day,beg_day+day_length,len(results[i][ii]))
				ax.plot(doy_list,results[i][ii],marker=".",label=label_list[ii],color=color_list[ii])
				print(np.mean(results[i][ii]))
			ax.set_ylabel(ylabel_list[i])
			ax.autoscale(tight=True)
			ax.set_yticks(np.linspace(50,100,2))
			ax.set_ylim(0,100)
			print(ylabel_list[i])
		ax_list[0].legend(ncol=2,loc='lower center',bbox_to_anchor=[0.5,1])
		ax_list[-1].set_xlabel("DOY of 2021")
		fig.savefig(save_filename,dpi=300)

if __name__ == "__main__":
	args = parser.parse_args()
	abs_filename=[args.abs_filename1,args.abs_filename2]
	#abs_filename=[args.abs_filename1]
	wl_list=[[],[]]
	nl_list=[[],[]]
	for ii in range(len(abs_filename)):
		total_result = {}
		for day in range(args.length):
			time_label = f"{args.year}{args.beg+day:03}"
			fname = jinja2.Template(abs_filename[ii]).render(timelabel=time_label)
			wl,nl= read_fix_rate_file(fname)
			#wl,nl= read_fix_num_file(fname)
			#wl_list[ii].append(wl)
			#nl_list[ii].append(nl)
			wl_list[ii] += wl
			nl_list[ii] +=nl
	draw_fix_rate(wl_list,nl_list,args.length,args.save_name)