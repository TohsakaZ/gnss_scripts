#-*- coding:utf-8 -*-

import math
import numpy as np
import matplotlib
import matplotlib.pyplot as plt
from draw_ifcb import sat_list_II,sat_list_III,pointlist2xy,get_ifcb_data

CLIGHT =2.99792458e+8 

def time2meter(v):
    return v * CLIGHT

def read_clk_data(filename):
    sat_data={}
    with open(filename,"r") as myfile:
        for line in myfile:
            if line[:2] != "AS":
                continue
            line = line.split()
            if len(line) < 10:
                continue
            sat = line[1]
            hour = float(line[5])
            minute = float(line[6])
            sec = float(line[7])
            value = float(line[9])
            seconds = int(hour*3600.0+minute*60.0+sec)
            sat_data.setdefault(sat,{})[seconds] = value
    return sat_data

def clk_diff(data_13,data_12):
    ifcb_data = {}
    sat_list = data_13.keys()
    for sat in sat_list:
        if not data_12.get(sat,None):
            continue
        ifcb_sat = ifcb_data.setdefault(sat,[])
        for epoch in data_13[sat].keys():
            if not data_12[sat].get(epoch,None):
                continue
            ifcb_sat.append([epoch / 3600.0,time2meter(data_13[sat][epoch]-data_12[sat][epoch])])
        mean = np.mean(np.array(ifcb_sat),axis=0)[1]
        for item in ifcb_sat:
            item[1] -= mean
    return ifcb_data

def  ifcb_diff(ifcb_orig,ifcb_clk):
    sats1 = set(ifcb_orig.keys())
    sats2 = set(ifcb_clk.keys())
    sats = sats1 & sats2
    for sat in ifcb_clk.keys():
        sats.add(sat)
    diff = {}
    for sat in sats:
        orig_data = ifcb_orig[sat]
        clk_data = ifcb_clk[sat]
        diff_data = diff.setdefault(sat,[])
        idx1 = 0
        idx2 = 0
        while  idx1 < len(orig_data) and idx2 < len(clk_data):
            while idx1 <len(orig_data) and orig_data[idx1][0] < clk_data[idx2][0] :
                idx1 += 1
            if idx1 >= len(orig_data):
                break
            if orig_data[idx1][0] == clk_data[idx2][0]:
                diff_data.append([orig_data[idx1][0],clk_data[idx2][1]-orig_data[idx1][1]])
                idx1 += 1
                idx2 += 1
            else:
               idx2+=1 
            n = np.array(diff_data)
        mean = n.mean(0)[1]
        print(sat,mean)
        #for item in diff_data:
        #    item[1] -= mean
        filter_data = []
        before_item = diff_data[0][1]
        for item in diff_data:
            if abs(item[1] - before_item) > 0.02:
                continue
            filter_data.append(item)
            before_item = item[1]
        diff[sat] = filter_data
    return diff

    
def rms(nx):
    sum =0.0
    for num in nx:
        sum += num**2
    return math.sqrt(sum/len(nx))    


def draw_clkdiff_ifcb(data_ifcb,sat_list,save_file_name):
    col = 4
    row = math.ceil(len(sat_list)/col)
    # using sharex and shrey
    with plt.style.context(['science','no-latex','scatter','grid']):
        # figsize(8,8)
        matplotlib.rc('font',family='sans-serif',size=10)
        fig,ax_list= plt.subplots(row,col,sharex=True,sharey=True,figsize=(5.07,4.5))
        fig.subplots_adjust(wspace=0,hspace=0)
        for r_i in range(row):
            for c_i in range(col):
                i = r_i*col+c_i
                if (i >= len(sat_list)):
                    continue
                print(i)
                ax = ax_list[r_i,c_i]
                if data_ifcb.get(sat_list[i],None) is None:
                    continue
                nx,ny = pointlist2xy(data_ifcb[sat_list[i]])
                ax.plot(nx,ny,marker='o',ms=2,label=sat_list[i])
                print(sat_list[i],rms(ny)*100)
                ax.autoscale(tight=True)
                ax.set_xlim([0,24])
                ax.set_ylim([-0.1,0.1])
                ax.set_xticks(np.linspace(8,24,3))
                ax.set_yticks(np.linspace(-0.05,0.05,3))
                ylabel_list = [str(int(i)) for i in np.linspace(-5,5,3)]
                ylabel_list[1] = "0"
                ax.set_yticklabels(ylabel_list)
                ax.text(3,-0.08,f"RMS:{rms(ny)*100:.1f}cm")
                ax.legend(borderpad=0.2,handletextpad=0.4,handlelength=1.0,loc='upper right')
        #fig.text(0.45,0.03,"Time(h)")
        #fig.text(0,0.45,"PIFCB(m)",rotation="vertical")
        fig.text(0.45,0.03,"Time (hour)")
        fig.text(0.04,0.40,"Difference (cm)",rotation="vertical")
        fig.savefig(save_file_name,dpi=300)

def draw_diff_data_G01(doy):
    data_13 = read_clk_data(f"../clk_2021{doy:03}_E01_15")
    data_12 = read_clk_data(f"../clk_2021{doy:03}_E01_12")


    clkd_diff_ifcb_data = clk_diff(data_13,data_12)

    draw_clkdiff_ifcb(clkd_diff_ifcb_data,sat_list_II,"ifcb_clkdiff_G01_BLOCK_II_2021{doy:03}.jpg")
    #draw_clkdiff_ifcb(clkd_diff_ifcb_data,sat_list_III,"ifcb_clkdiff_E01_BLOCK_III.jpg")

    ifcb_data = {}
    ifcb_data = get_ifcb_data("../ifcb_2021001_GCE",1,ifcb_data)
    # remove G01 base constriant
    for k in ifcb_data.keys():
        if k[0] != 'G' or k == 'G01':
            continue
        for idx,item in enumerate(ifcb_data[k]):
            item[1]-=ifcb_data['G01'][idx][1]
    draw_clkdiff_ifcb(ifcb_data,sat_list_II,"ifcb_BLOCK_II_2021001.jpg")

    diff_data = ifcb_diff(ifcb_data,clkd_diff_ifcb_data)
    draw_clkdiff_ifcb(diff_data,sat_list_II,"ifcb_diff_clk_orig_E01.jpg")

   
            
if __name__=="__main__":
    data_13 = read_clk_data("../clk_2021010_E01_15")
    data_12 = read_clk_data("../clk_2021010_E01_12")


    clkd_diff_ifcb_data = clk_diff(data_13,data_12)

    #draw_clkdiff_ifcb(clkd_diff_ifcb_data,sat_list_II+sat_list_III,"ifcb_clkdiff_E01_ALL.jpg")
    #exit(0)
    #draw_clkdiff_ifcb(clkd_diff_ifcb_data,sat_list_II,"ifcb_clkdiff_E01_BLOCK_II.jpg")
    #draw_clkdiff_ifcb(clkd_diff_ifcb_data,sat_list_III,"ifcb_clkdiff_E01_BLOCK_III.jpg")

    ifcb_data = {}
    ifcb_data = get_ifcb_data("../ifcb_2021010_GCE",1,ifcb_data)
    # remove G01 base constriant
    #for k in ifcb_data.keys():
    #    if k[0] != 'G' or k == 'G01':
    #        continue
    #    for idx,item in enumerate(ifcb_data[k]):
    #        item[1]-=ifcb_data['G01'][idx][1]
    #draw_clkdiff_ifcb(ifcb_data,sat_list_II,"ifcb_BLOCK_II_2021001.jpg")

    diff_data = ifcb_diff(ifcb_data,clkd_diff_ifcb_data)
    draw_clkdiff_ifcb(diff_data,sat_list_II+sat_list_III,"ifcb_diff_clk_orig_E01_newyaxis.jpg")
