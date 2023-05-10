#-*- coding:utf-8 -*-

import math
import numpy as np
import matplotlib
import matplotlib.pyplot as plt
from draw_ifcb import sat_list_II,pointlist2xy

def resize(number):
    if (number < -0.5):
        number+=1
    elif (number > 0.5):
        number -=1
    
    return number

def read_ewl(doy_list):
    sat_data = {}
    # read all
    for doy in doy_list:
        filename = f"../upd_ewl_2021{doy:03}_G"
        with open(filename,"r") as myfile:
            for line in myfile:
                if line[0] in ("%","x"):
                    continue
                line = line.split()
                if len(line) < 2:
                    continue
                sat = line[0]
                value = float(line[1])
                sat_data.setdefault(sat,[]).append(value)
    ref_sat = list(sat_data.keys())[0]
    for sat in sat_data.keys():
        if sat == ref_sat:
            continue
        for i in range(len(sat_data[sat])):
            sat_data[sat][i] -= sat_data[ref_sat][i]
            sat_data[sat][i] =resize(sat_data[sat][i])

    sat_data.pop(ref_sat)

    for sat in sat_data.keys():
        ref_value = None
        for i in range(len(sat_data[sat])):
            if sat_data[sat][i] == 0.0:
                continue
            if not ref_value:
                ref_value =sat_data[sat][i]

            sat_data[sat][i] = ref_value+resize(sat_data[sat][i] - ref_value)

    return sat_data

def read_ewl_epoch(filename):
    sat_data={}
    with open(filename,"r") as myfile:
        cnt_time = 0
        for line in myfile:
            if line[0] in ('%','x'):
                continue
            line = line.split()
            if len(line) < 3:
                continue
            if line[0] == "EPOCH-TIME":
                cnt_time = float(line[2]) / 3600.0
                continue
            sat = line[0]
            value = float(line[1])
            sat_data.setdefault(sat,[]).append([cnt_time,value])
    ref_sat = list(sat_data.keys())[0]
    for sat in sat_data.keys():
        if sat==ref_sat:
            continue
        for idx,item in enumerate(sat_data[sat]):
            item[1] -= sat_data[ref_sat][idx][1]

    sat_data.pop(ref_sat)

    for sat in sat_data.keys():
        mean = np.average(np.array(sat_data[sat]),axis=1)[1]
        if mean > 0.1:
            for item in sat_data[sat]:
                item[1]-=0.9
        if mean < -0.5:
            for item in sat_data[sat]:
                item[1]+=1

    return sat_data


def draw_ewl():
    doy_list = range(1,19)
    ewl_data = read_ewl(doy_list)
    sats = list(ewl_data.keys())
    sats = ["G06","G08","G09","G14","G18","G23","G24","G26","G27","G30","G32"]
    col  = math.ceil(len(sats)/6)
    with plt.style.context(['science','no-latex','scatter','grid']):
        fig,ax_list = plt.subplots(1,2,sharey=True,figsize=(8,4))
        fig.subplots_adjust(wspace=0)
        for i in range(2):
            ax = ax_list[i]
            for sat in sats[i*6:(i+1)*6]:
                ax.plot(doy_list,ewl_data[sat],label=sat)
            ax.set_ylim([-1,1])
            ax.set_yticks(np.linspace(-1,1,11))
            ax.set_xticks(np.linspace(2,18,9))
            #ax.set_xlabel("Time(doy)")
            #ax.set_ylabel("EWL(m)")
            #ax.autoscale(tight=True)
            #ax.legend(ncol=3,loc='upper right',bbox_to_anchor=(0.9,1.2))
            ax.legend(ncol=3,columnspacing=0)
        fig.savefig(f"ewl_result.jpg",dpi=300)

def draw_ewl_epoch_std(data_ewl,sat_list,save_file_name):
    stdlist = [[],[]]
    x_sats = []
    for sat in sat_list:
        if not data_ewl[0].get(sat):
            continue
        x_sats.append(sat)
        for i in range(2):
            stdlist[i].append(np.std(data_ewl[i][sat],axis=1)[1])
    # using sharex and shrey
    with plt.style.context(['science','no-latex','grid']):
        fig,ax = plt.subplots(1,1)
        x_list = [ i for i in range(1,len(x_sats)+1)]
        ax.bar(x_list,stdlist[0],label="Using IFCB")
        ax.bar(x_list,stdlist[1],label="No IFCB")
        ax.set_xticks(x_list)
        ax.set_xticklabels(x_sats)
        fig.savefig(save_file_name,dpi=600)

def draw_ewl_epoch_compare(data_ewl,sat_list,save_file_name):
    row = len(data_ewl)
    col = 2
    #row = math.ceil(len(sat_list)/(col*6))
    # using sharex and shrey
    with plt.style.context(['science','no-latex','scatter','grid']):
        matplotlib.rc('font',family='sans-serif',size=10)
        # figsize(8,8)
        fig,ax_list= plt.subplots(row,col,sharex=True,sharey=True,figsize=(5.07,3.2))
        fig.subplots_adjust(hspace=0,wspace=0.1)
        for r_i in range(row):
            for c_i in range(col):
                i = r_i*col+c_i
                if (i >= len(sat_list)):
                    continue
                print(i)
                if row == 1:
                    ax = ax_list[c_i]
                else:
                    ax = ax_list[r_i,c_i]
                for sat in sat_list[c_i*6:(c_i+1)*6]:
                    if data_ewl[r_i].get(sat,None) is None:
                        continue
                    nx,ny = pointlist2xy(data_ewl[r_i][sat])
                    ax.plot(nx,ny,marker='o',ms=0.8,label=sat)
                ax.set_xlim([0,24])
                ax.set_ylim([-1.0,1.0])
                ax.set_xticks(np.linspace(4,20,5))
                ax.set_yticks(np.linspace(-0.8,0.8,5))
                #ax.legend(loc='best',ncol=3,columnspacing=0)
                ax.autoscale(tight=True)
        ax_list[0,0].legend(loc='lower center',bbox_to_anchor=(0.5,1),ncol=5,columnspacing=0,markerscale=3,handlelength=0.7,handletextpad=0.0,borderpad=0,edgecolor="white")
        ax_list[0,1].legend(loc='lower center',bbox_to_anchor=(0.5,1),ncol=5,columnspacing=0,markerscale=3,handlelength=0.7,handletextpad=0.0,borderpad=0,edgecolor="white")
        fig.text(0.43,0.01,"Time (hour)")
        fig.text(0.01,0.35,"EWL UPD (cycle)",rotation="vertical")
        fig.savefig(save_file_name,dpi=300)


def draw_ewl_epoch(data_ewl,sat_list,save_file_name):
    col = 2
    row = math.ceil(len(sat_list)/(col*6))
    # using sharex and shrey
    with plt.style.context(['science','no-latex','scatter','grid']):
        # figsize(8,8)
        fig,ax_list= plt.subplots(row,col,sharex=True,sharey=True,figsize=(col*4,row*4))
        fig.subplots_adjust(wspace=0)
        for r_i in range(row):
            for c_i in range(col):
                i = r_i*col+c_i
                if (i >= len(sat_list)):
                    continue
                print(i)
                if row == 1:
                    ax = ax_list[c_i]
                else:
                    ax = ax_list[r_i,c_i]
                for sat in sat_list[i*6:(i+1)*6]:
                    if data_ewl.get(sat,None) is None:
                        continue
                    nx,ny = pointlist2xy(data_ewl[sat])
                    ax.plot(nx,ny,marker='o',ms=1,label=sat)
                ax.set_xlim([0,24])
                ax.set_ylim([-1.2,1.2])
                ax.set_xticks(np.linspace(4,24,6))
                ax.set_yticks(np.linspace(-1.2,1.2,7))
                ax.legend(loc='best',ncol=3,columnspacing=0)
                ax.autoscale(tight=True)
        #fig.text(0.45,0.03,"Time(h)")
        #fig.text(0,0.45,"PIFCB(m)",rotation="vertical")
        fig.savefig(save_file_name,dpi=300)

def get_std(data_ewl):
    sat_list=[]
    std_list=[]
    for k,v in data_ewl.items():
        nx,ny = pointlist2xy(v)
        sat_list.append(k)
        std_list.append(np.std(ny))
    return sat_list,std_list

def draw_ewl_std(data_ewl,save_file_name):
    # using sharex and shrey
    with plt.style.context(['science','no-latex','grid']):
        matplotlib.rc('font',family='sans-serif',size=10)
        # figsize(8,8)
        fig,ax= plt.subplots(1,1,figsize=(5.07,1.6))
        #fig.subplots_adjust(wspace=0,hspace=0.5)
        # No use
        nx,ny = get_std(data_ewl[0])
        ax.bar(range(1,len(nx)+1),ny,label="Without IFCB")
        nx1,ny1 = get_std(data_ewl[1])
        ax.bar(range(1+len(nx),len(nx)+len(nx1)+1),ny1,label="With IFCB")

        ax.set_xlim(0,len(nx)+len(nx1)+1)
        ax.set_xticks(range(1,len(nx+nx1)+1))
        ax.set_xticklabels(nx+nx1,rotation=-90)
        ax.set_ylim(0,0.2)
        ax.set_yticks(np.linspace(0,0.2,3))
        ax.legend(ncol=1,borderpad=0.2,handletextpad=0.4,handlelength=2.0,labelspacing=0.2,loc='upper right')

        fig.text(0.5,0.5,f"Averaged STD (blue):{np.mean(ny):0.3f}")
        fig.text(0.5,0.4,f"Averaged STD (green):{np.mean(ny1):0.3f}")
        ax.set_ylabel("STD (cycle)")

        fig.savefig(save_file_name,dpi=300)
    

if __name__=="__main__":
    #draw_ewl()
    for i in range(len(sat_list_II)):
        if sat_list_II[i] == "G25":
            sat_list_II.pop(i)
            break
    ewl_epoch_data_use = read_ewl_epoch("../upd_ewl_2021001_G_epoch_useifcb")
    #draw_ewl_epoch(ewl_epoch_data_use,sat_list_II,"ewl_epoch_use_2021001.jpg")
    ewl_epoch_data_nouse = read_ewl_epoch("../upd_ewl_2021001_G_epoch_nouseifcb")
    #draw_ewl_epoch(ewl_epoch_data_nouse,sat_list_II,"ewl_epoch_nouse_2021001.jpg") 
    draw_ewl_epoch_compare([ewl_epoch_data_nouse,ewl_epoch_data_use],sat_list_II,"ewl_epoch_compare_newspace.jpg")

    #print(get_std(ewl_epoch_data_use))
    #print(get_std(ewl_epoch_data_nouse))
    #draw_ewl_std([ewl_epoch_data_nouse,ewl_epoch_data_use],"ewl_epoch_compare_std_newlabel.jpg")

    #draw_ewl_epoch_std([ewl_epoch_data_nouse,ewl_epoch_data_use],sat_list_II,"ewl_epoch_compare_std.jpg")
    



