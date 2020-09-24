#-*- coding-f:utf-8 -*-

import math
import matplotlib.pyplot as plt
import numpy as np

BDS_GEO = [ f"C{i:02}" for i in range(1,6)]
BDS_IGSO = [ f"C{i:02}" for i in range(6,11)]
BDS_IGSO.append("C13")
BDS_MEO = [f"C{i:02}" for i in range(19,38)]
BDS_MEO.extend(["C11","C12","C14","C16"])

def resize(number):
    if (number < -0.5):
        number+=1
    elif (number > 0.5):
        number -=1
    
    return number

def normal_resize(number):
    if (number < -0.3):
        number += 1
    elif (number>0.3):
        number -=1

    return number

def read_wldata_oneday(filename):
    mapsat_wl = {}
    with open(filename) as wlfile:
        for i in wlfile:
            if i[0] != " ":
                continue
            temp = i.split()
            sat = temp[0]
            value = float(temp[1])
            if value == 0.0:
                continue
            mapsat_wl[sat] = value
    
    return mapsat_wl

def read_wldata_ndays(filelist, doylist,satsys="G"):
    """
    read the wide-lane data from n days 
    """
    

    data = {}

    # read all file
    for f,doy in zip(filelist,doylist):
        wldata = read_wldata_oneday(f)
        if (len(wldata) == 0):
            continue
        for sat in wldata.keys():
            #if sat in data:
            if sat[0] in satsys:
                data.setdefault(sat,{})[doy] = wldata[sat]
                #data[sat][doy] = wldata[sat]
    if len(data) == 0:
        raise RuntimeError(f"Can't read system:{satsys} upd wl data from filelist")
    for sat in data.keys():
        for doy in doylist:
            data[sat].setdefault(doy,0.0)

    for sat in data.keys():
        ref_value = None
        for doy in doylist:
            if data[sat][doy] == 0.0:
                continue
            if not ref_value:
                ref_value = data[sat][doy]

            data[sat][doy] = ref_value + resize(data[sat][doy]-ref_value)

    # nomallize
    if satsys == "C":
        ref_sat = "C20"
        # for no beidou3 data
        ref_sat = list(data.keys())[0]
        for sat in data.keys():
            if sat == ref_sat:
                continue
            for doy in doylist:
                data[sat][doy] -= data[ref_sat][doy]
                data[sat][doy] = resize(data[sat][doy])

        data.pop(ref_sat)

        for sat in data.keys():
            ref_value = None
            for doy in doylist:
                if data[sat][doy] == 0.0:
                    continue
                if not ref_value:
                    ref_value = data[sat][doy]

                data[sat][doy] = ref_value + resize(data[sat][doy]-ref_value)

    return data 



def read_nldata(filename,satsys="G"):
    with open(filename) as nlfile:
        hour = 0.0
        mapnl = {}
        for i in nlfile:
            temp = i.split()
            if temp[0] == "EPOCH-TIME":
                hour = float(temp[2])/3600.0
                continue
            if (i[0] != " "):
                continue
            sat = temp[0]
            if sat[0] not in satsys:
                continue
            sat_data = mapnl.setdefault(sat,{})
            sat_data[hour]=(float(temp[1]))
    
    if len(mapnl) == 0   :
        raise RuntimeError(f"Cant't read system:{satsys} upd data from file:{filename}")
        
    ##  diff ref sat value
    #ref_sat = f"{satsys}02"
    ref_sat = list(mapnl.keys())[0]
    #mapnl[ref_sat]
    for sat in mapnl.keys():
        if sat != ref_sat:
            #ref_value = list(mapnl[sat].values())[0]
            ref_value =0.0
            for hour in mapnl[sat].keys():
                ref_sat_value = mapnl[ref_sat].setdefault(hour,0.0)
                mapnl[sat][hour] -= ref_sat_value
                #mapnl[sat][hour] = ref_value + normal_resize(mapnl[sat][hour]-ref_value)
                mapnl[sat][hour] = ref_value + resize(mapnl[sat][hour]-ref_value)
                ref_value = mapnl[sat][hour]
            
    mapnl.pop(ref_sat)
    return mapnl
            


def draw_8sat(sat_list,allsat_value):
    color = ["b","g","r","c","m","y","k","#FFA500"]
    style = ["o","v","^","<",">","s","*","d"]

    doy_list = list(allsat_value[sat_list[0]].keys())
    for i in range(len(sat_list)):
        value = [ allsat_value[sat_list[i]][doy] for doy in sorted(allsat_value[sat_list[i]].keys())]
        #value = list(allsat_value[sat_list[i]].values())
        x = list(sorted(allsat_value[sat_list[i]].keys()))
        plt.plot(x, value, color=color[i],lw=2.5 ,marker=style[i], label=sat_list[i])
        #plt.plot(x,value,color=color[i], marker ='-.')

    plt.xlabel("Day of Year", fontsize=13)
    plt.ylabel("WL UPD(Cycle)", fontsize=13)
    plt.ylim(-0.6,0.6)
    plt.xlim(doy_list[0]-1,doy_list[-1]+5)
    #plt.xticks(x,[str(i) for i in x],fontsize=13)
    plt.yticks(np.arange(-0.6,0.6,0.2),fontsize=13)
    plt.legend(loc="upper right")


def draw_wl_ndays(wldata,doylist,save_dir="wl_temp.png"):

    sat_list = list(wldata.keys())
    ## draw row * col pictures in one png
    count = 8 
    col = 2 
    row =  math.ceil(len(sat_list) / float(col) / float(count))

    plt.figure(figsize=(16,8),dpi=100)
    for i in range(row * col):
        sats = [sat_list[i] for i in range(i*count,(i+1)*count) if i < len(sat_list)]
        if not sats:
            break
        plt.subplot(row, col, i + 1)
        draw_8sat(sats,wldata)
    
    plt.savefig(save_dir,dpi=120)
    #plt.show()


    
 

def compute_wl():
    mapwl_allday= {}
    for i in range(14, 20):
        filename = "upd_wl_20190" + str(i) + "_GEC"
        mapwl_1day =read_wldata_oneday(filename)
        for sat in mapwl_1day:
            sat_wldata = mapwl_allday.setdefault(sat, [])
            sat_wldata.append(mapwl_1day[sat])

    
    sat_sys = "E"
    Max_std = ["",0.0]
    Max_diff = ["",0.0]
    with open("wl_data_"+sat_sys+".txt", "w") as myfile:
        myfile.write("Sat name  Max-Min STD \n")

        sat_list = list(mapwl_allday.keys())

        for sat in sat_list:
            if sat[0] != sat_sys:
                continue
            diff = max(mapwl_allday[sat]) - min(mapwl_allday[sat])
            std = np.std(mapwl_allday[sat],ddof=1)
            if (diff > Max_diff[1]):
                Max_diff[0] = sat
                Max_diff[1] = diff
            if (std > Max_std[1]):
                Max_std[0] = sat 
                Max_std[1] = std
            myfile.write(sat + " " + "{0:.4f}".format(diff) +" "+"{0:.4f}".format(std)+"\n")

        myfile.write("Max diff:"+ Max_diff[0]+"\n")
        myfile.write("Max std:" + Max_std[0]+"\n")
        
def compute_nl():
    #get data
    mapnl = read_nldata("upd_nl_2019014_GEC")
    
    sat_list = mapnl.keys()
    sat_sys = "G"
    sat_list = [sat for sat in sat_list if sat[0] == sat_sys]
    sat_list = sorted(sat_list)

    Max_diff= ["",0.0]
    Max_std = ["",0.0]
    list_std = [ ]
    with open("nl_data_"+".txt","w") as nlfile:
        nlfile.write("Sat_name Max-Min std\n")
        for sat in sat_list:
            if (sat in ("G26")):
                continue
            value = list(mapnl[sat].values())
            diff = max(value) - min(value)
            std = np.std(value,ddof=1)
            list_std.append(std)

            if (diff > Max_diff[1]):
                Max_diff[0] = sat
                Max_diff[1] = diff
            if (std > Max_std[1]):
                Max_std[0] = sat
                Max_std[1] = std

            nlfile.write(sat+" "+"{0:.4f}".format(diff)+" "+"{0:.4f}".format(std)+"\n")
        nlfile.write("Max diff:"+Max_diff[0]+"\n")
        nlfile.write("Max std:"+Max_std[0]+"\n")
        nlfile.write("mean std:"+"{0:.4f}".format(np.std(list_std,ddof=1)))

        




def draw_8sat_nl(sat_list,allnl):

    color = ["b","g","r","c","m","y","k","#FFA500"]
    for i in range(len(sat_list)):
        sat_data = allnl[sat_list[i]]
        x = list(sat_data.keys())
        y = [sat_data[i] for i in x]
        plt.plot(x,y,color=color[i],lw=3,label=sat_list[i])
    

    plt.xlim(0,32)
    plt.ylim(-0.8,0.8)
    plt.yticks(np.arange(-0.8,1.0,0.2),fontsize=13)

    plt.xlabel("Time(Hours)",fontsize=13)
    plt.ylabel("NL UPD(Cycles)",fontsize=13)

    plt.legend(loc = "upper right")
    plt.grid()


    

def draw_nl(nldata,save_dir="nl_temp.png"):


    sat_list = list(nldata.keys())

    split_count = 8
    col = 2 
    row = math.ceil(float(len(sat_list)) / float(split_count) / 2.0)
    plt.subplot(111)
    plt.figure(figsize=(12,6),dpi=120)

    for i in range(row*col):
        sats = sat_list[i*split_count:(i+1)*split_count]
        if len(sats) == 0:
            break
        plt.subplot(row,col,i+1)
        draw_8sat_nl(sats,nldata)

    plt.savefig(save_dir,dpi=120)


if __name__ == "__main__":
    #draw_wl_7days()
    #compute_wl()
    #draw_nl()
    compute_nl()
