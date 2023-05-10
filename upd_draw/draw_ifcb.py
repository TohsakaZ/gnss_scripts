#-*-coding:utf-8-*-

import math
import numpy as np
import matplotlib
import matplotlib.pyplot as plt

plt.style.use("science")

# BLOCK II-F
sat_list_II = ["G01","G03","G06","G08","G09","G10","G24","G25","G26","G27","G30","G32"]
# BLOCK III-A
sat_list_III = ["G04","G14","G18","G23"]

sat_list_GEO =["C01","C02","C03","C04","C05"]
sat_list_IGSO =["C06","C07","C08","C09","C10","C13","C16"]
sat_list_MEO2 = ["C11","C12","C14"]
sat_list_MEO3 = ["C"+str(i) for i in range(19,61)]

def sod2hms(sod):
    h=int(sod/3600.0)
    m=int((sod-h*3600.0)/60.0)
    s=sod-h*3600-m*60
    return h,m,s

def pointlist2xy(pl):
    xl=[]
    yl=[]
    for x,y in pl:
        xl.append(x)
        yl.append(y)
    return np.array(xl),np.array(yl)

def get_ifcb_data(filename,doy,data):
    with open(filename,"r") as myfile:
        epoch_time = 0
        for line in myfile:
            if line[0] in ("%","x"):
                continue
            line = line[:-1]
            line = line.split()
            if len(line)<3:
                continue
            if line[0] == "EPOCH-TIME":
                epoch_time = doy + float(line[2]) / 3600.0 / 24.0
                #epoch_time = float(line[2]) / 3600.0 
                continue
            sat = line[0]
            value = float(line[1])
            sat_data = data.setdefault(sat,[])
            sat_data.append([epoch_time,value])
    return data

def draw_ifcb_bds(data_ifcb,sat_type_list,save_file_name):
    #sat_list = [ sat for sat in data_ifcb.keys() if sat[0] == "C" and len(data_ifcb[sat]) > 2000 ]
    col = 4 
    row = 3
    # using sharex and shrey
    with plt.style.context(['science','no-latex','scatter','grid']):
        matplotlib.rc('font',family='sans-serif',size=10)
        # figsize(8,8)
        fig,ax_list= plt.subplots(row,col,sharex=True,sharey=True,figsize=(5.07,4.5))
        fig.subplots_adjust(wspace=0,hspace=0.9)
        ## BDS-2
        sat_type = ["GEO","IGSO","MEO"]
        for i,title in enumerate(sat_type):
            ax = ax_list[0,i]   
            for sat in sat_type_list[i]:
                if data_ifcb[0].get(sat,None) is None:
                    continue
                nx,ny = pointlist2xy(data_ifcb[0][sat])
                ax.plot(nx,ny,marker='o',ms=0.7,label=sat)
            ax.autoscale(tight=True)
            ax.set_xlim([1,8])
            ax.set_ylim([-0.15,0.15])
            ax.set_xticks(np.linspace(2,6,3))
            ax.set_yticks(np.linspace(-0.1,0.1,3))
            ax.legend(ncol=3,edgecolor="white",columnspacing=0,borderpad=0,handletextpad=0,handlelength=0.5,loc='upper center',bbox_to_anchor=(0.5,1.8),markerscale=4.0,fontsize=9)

        ## BDS-3
        for k  in range(2):
            for i in range(4):
                ax = ax_list[1+k,i]
                for sat in sat_type_list[-1][i*7:(i+1)*7]:
                    if data_ifcb[1].get(sat,None) is None:
                        continue
                    nx,ny = pointlist2xy(data_ifcb[1+k][sat])
                    ax.plot(nx,ny,marker='o',ms=0.5,label=sat)
                ax.autoscale(tight=True)
                ax.set_xlim([1,8])
                ax.set_ylim([-0.15,0.15])
                ax.set_xticks(np.linspace(2,6,3))
                ax.set_yticks(np.linspace(-0.1,0.1,3))
                ax.legend(ncol=3,edgecolor="white",columnspacing=0,borderpad=0.0,handletextpad=0.0,handlelength=0.5,loc='lower center',bbox_to_anchor=(0.5,1),markerscale=4.0,fontsize=9)

        fig.text(0.42,0.03,"DOY of 2021")
        ax_list[1,0].set_ylabel("PIFCB (m)")
        #fig.text(0.1,0.4,"PIFCB(m)",rotation="vertical")
        fig.savefig(save_file_name,dpi=300)
    


def draw_ifcb_gal(data_ifcb,save_file_name):
    sat_list = [ sat for sat in data_ifcb.keys() if sat[0] == "E" ]
    col = 2 
    row = math.ceil(len(sat_list)/(col*7))
    # using sharex and shrey
    with plt.style.context(['science','no-latex','scatter','grid']):
        matplotlib.rc('font',family='sans-serif',size=10)
        # figsize(8,8)
        fig,ax_list= plt.subplots(row,col,sharex=True,sharey=True,figsize=(5.07,3.2))
        fig.subplots_adjust(wspace=0,hspace=0.5)
        for r_i in range(row):
            ax_list[r_i,0].set_ylabel("PIFCB (m)")
            for c_i in range(col):
                i = r_i*col+c_i
                if (i >= len(sat_list)):
                    continue
                print(i)
                ax = ax_list[r_i,c_i]
                for sat in sat_list[i*7:(i+1)*7]:
                    if data_ifcb.get(sat,None) is None:
                        continue
                    nx,ny = pointlist2xy(data_ifcb[sat])
                    ax.plot(nx,ny,marker='o',ms=0.5,label=sat)
                ax.autoscale(tight=True)
                ax.set_xlim([1,8])
                ax.set_ylim([-0.1,0.1])
                ax.set_xticks(np.linspace(2,6,3))
                ax.set_yticks(np.linspace(-0.05,0.05,3))
                ylabel_list = [ str(i) for i in np.linspace(-0.05,0.05,3)]
                ylabel_list[1] = "0"
                ax.set_yticklabels(ylabel_list)
                ax.legend(ncol=4,edgecolor="white",columnspacing=0.1,borderpad=0.1,handletextpad=0.1,handlelength=0.7,loc='lower center',bbox_to_anchor=(0.5,1),markerscale=4.0)
        
        fig.text(0.42,0,"DOY of 2021")
        #fig.text(0.02,0.45,"PIFCB (m)",rotation="vertical")
        #fig.text(0.1,0.4,"PIFCB(m)",rotation="vertical")
        fig.savefig(save_file_name,dpi=300)
    

def draw_ifcb_std_GE(data_ifcb,save_file_name):
    # using sharex and shrey
    with plt.style.context(['science','no-latex','grid']):
        matplotlib.rc('font',family='sans-serif',size=10)
        # figsize(8,8)
        row = 2
        col = 1
        fig,ax= plt.subplots(row,col,figsize=(5.07,3.2))
        fig.subplots_adjust(wspace=0,hspace=0.5)
        sys_list=["G","E","C"] 
        # GPS BLOCK II
        nx = []
        ny = []
        for k,v in data_ifcb.items():
            if k not in sat_list_II:
                continue
            nx.append(k)
            ny.append(rms(pointlist2xy(v)[1])*100)
        ax[0].bar(range(1,len(ny)+1),ny,label="GPS BLOCK II")
        # GPS BLOCK III
        nx = []
        ny = []
        for k,v in data_ifcb.items():
            if k not in sat_list_III:
                continue
            nx.append(k)
            ny.append(rms(pointlist2xy(v)[1])*100)
        ax[0].bar(range(len(sat_list_II)+1,len(ny)+len(sat_list_II)+1),ny,label="GPS BLOCK III",color="red")
        ax[0].set_xticks(range(1,len(sat_list_II+sat_list_III)+1))
        ax[0].set_xticklabels(sat_list_II+sat_list_III,rotation=-90)
        ax[0].set_ylim(0,6)
        ax[0].set_yticks(np.linspace(0,6,4))
        ax[0].legend()

        # GAL
        nx = []
        ny = []
        for k,v in data_ifcb.items():
            if k[0] != "E":
                continue
            rms_value = rms(pointlist2xy(v)[1])*100
            if rms_value == 0:
                continue
            nx.append(k)
            ny.append(rms_value)
        ax[1].bar(range(1,len(nx)+1),ny,label="Galileo")
        ax[1].set_xticks(range(1,len(nx)+1))
        ax[1].set_xticklabels(nx,rotation=-90)
        ax[1].set_ylim(0,6)
        ax[1].set_yticks(np.linspace(0,6,4))
        ax[1].legend()

        fig.text(0.05,0.4,"RMS (cm)",rotation="vertical")
        fig.savefig(save_file_name,dpi=300)

def draw_ifcb_std_BDS(data_ifcb,save_file_name):
    # using sharex and shrey
    with plt.style.context(['science','no-latex','grid']):
        matplotlib.rc('font',family='sans-serif',size=10)
        # figsize(8,8)
        row = 3
        col = 1
        fig,ax= plt.subplots(row,col,figsize=(5.07,4.8))
        fig.subplots_adjust(wspace=0,hspace=0.5)
        sys_list=["G","E","C"] 
        # BDS GEO
        nx = []
        ny = []
        for k,v in data_ifcb[0].items():
            if k not in sat_list_GEO:
                continue
            nx.append(k)
            ny.append(rms(pointlist2xy(v)[1])*100)
        ax[0].bar(range(1,len(sat_list_GEO)+1),ny,label="BDS-2 GEO")
        # BDS IGSO
        nx = []
        ny = []
        for k,v in data_ifcb[0].items():
            if k not in sat_list_IGSO:
                continue
            nx.append(k)
            ny.append(rms(pointlist2xy(v)[1])*100)
        ax[0].bar(range(len(sat_list_GEO)+1,len(sat_list_GEO+sat_list_IGSO)+1),ny,label="BDS-2 IGSO",color="red")
        # BDS MEO
        nx = []
        ny = []
        for k,v in data_ifcb[0].items():
            if k not in sat_list_MEO2:
                continue
            nx.append(k)
            ny.append(rms(pointlist2xy(v)[1])*100)
        ax[0].bar(range(len(sat_list_GEO+sat_list_IGSO)+1,len(sat_list_GEO+sat_list_IGSO)+len(ny)+1),ny,label="BDS-2 MEO",color="orange")
        ax[0].set_xlim(0,len(sat_list_GEO+sat_list_IGSO+sat_list_MEO2)+1)
        ax[0].set_xticks(range(1,len(sat_list_GEO+sat_list_IGSO+sat_list_MEO2)+1))
        ax[0].set_xticklabels(sat_list_GEO+sat_list_IGSO+sat_list_MEO2,rotation=-90)
        ax[0].set_ylim(0,6)
        ax[0].set_yticks(np.linspace(0,6,4))
        ax[0].legend(ncol=1,borderpad=0.2,handletextpad=0.4,handlelength=2.0,labelspacing=0.2,loc='upper right')

        # BDS-3 156
        nx = []
        ny = []
        for k,v in data_ifcb[1].items():
            #if k[0] != "E":
            #    continue
            rms_value = rms(pointlist2xy(v)[1])*100
            if rms_value == 0:
                continue
            nx.append(k)
            ny.append(rms_value)
        ax[1].bar(range(1,len(nx)+1),ny,label="BDS-3")
        ax[1].set_xticks(range(1,len(nx)+1))
        ax[1].set_xticklabels(nx,rotation=-90)
        ax[1].set_ylim(0,6)
        ax[1].set_yticks(np.linspace(0,6,4))
        ax[1].legend(ncol=1,borderpad=0.2,handletextpad=0.4,handlelength=2.0,labelspacing=0.2,loc='upper right')

        # BDS-3 256
        nx = []
        ny = []
        for k,v in data_ifcb[2].items():
            #if k[0] != "E":
            #    continue
            rms_value = rms(pointlist2xy(v)[1])*100
            if rms_value == 0:
                continue
            nx.append(k)
            ny.append(rms_value)
        ax[2].bar(range(1,len(nx)+1),ny,label="BDS-3")
        ax[2].set_xticks(range(1,len(nx)+1))
        ax[2].set_xticklabels(nx,rotation=-90)
        ax[2].set_ylim(0,6)
        ax[2].set_yticks(np.linspace(0,6,4))
        ax[2].legend(ncol=1,borderpad=0.2,handletextpad=0.4,handlelength=2.0,labelspacing=0.2,loc='upper right')

        #fig.text(0.05,0.4,"RMS (cm)",rotation="vertical")
        ax[1].set_ylabel("RMS (cm)")
        fig.savefig(save_file_name,dpi=300)


def draw_ifcb(data_ifcb,sat_list,save_file_name):
    col = 4
    row = math.ceil(len(sat_list)/col)
    # using sharex and shrey
    with plt.style.context(['science','no-latex','scatter','grid']):
        matplotlib.rc('font',family='sans-serif',size=10)
        # figsize(8,8)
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
                if r_i < 3:
                    ax.plot(nx,ny,marker='o',ms=0.5,label=sat_list[i])
                else:
                    ax.plot(nx,ny,marker='o',ms=0.5,label=sat_list[i],color="red")
                ax.autoscale(tight=True)
                ax.set_xlim([1,8])
                ax.set_ylim([-0.15,0.15])
                ax.set_xticks(np.linspace(2,6,3))
                ax.set_yticks(np.linspace(-0.1,0.1,3))
                ax.legend(borderpad=0.2,handletextpad=0.4,handlelength=1.0,loc='lower left',markerscale=4.0)
        fig.text(0.45,0.03,"DOY of 2021")
        fig.text(0.02,0.45,"PIFCB (m)",rotation="vertical")
        fig.savefig(save_file_name,dpi=300)

def rms(nx):
    sum =0.0
    for num in nx:
        sum += num**2
    return math.sqrt(sum/len(nx))
    

if __name__=="__main__":
    ifcb_data = {}
    ifcb_data_bds3_256 = {}
    ifcb_data_bds3_156 = {}

    for doy in range(1,8):
        get_ifcb_data(f"../ifcb_opensoure_v3_2021{doy:03}_C276",doy,ifcb_data)
        get_ifcb_data(f"../ifcb_opensoure_v3_2021{doy:03}_C256",doy,ifcb_data_bds3_256)
        get_ifcb_data(f"../ifcb_opensoure_v3_2021{doy:03}_C156",doy,ifcb_data_bds3_156)
        #get_ifcb_data(f"../ifcb_2021{doy:03}_GCE",doy,ifcb_data)
        #get_ifcb_data(f"../ifcb_2021{doy:03}_C256",doy,ifcb_data_bds3_256)
        #get_ifcb_data(f"../ifcb_2021{doy:03}_C156",doy,ifcb_data_bds3_156)
    #print(ifcb_data_bds3_256)
    #draw_ifcb(ifcb_data,sat_list_II+sat_list_III,f"ifcb_results_GPS_opensource_v3.jpg")
    #draw_ifcb_std_GE(ifcb_data,"ifcb_std_GE_newlabel_v3.jpg")
    #draw_ifcb_gal(ifcb_data,"ifcb_results_GAL_opensource_v3.jpg")
    #draw_ifcb(ifcb_data,sat_list_II+sat_list_III,f"ifcb_results_GPS.jpg")
    #draw_ifcb_gal(ifcb_data,"ifcb_results_GAL.jpg")
    #draw_ifcb_std_GE(ifcb_data,"ifcb_std_GE.jpg")
    
    #draw_ifcb(ifcb_data,sat_list_III,f"ifcb_result_BLOCK_III_A.jpg")
    #draw_ifcb_gal(ifcb_data,"ifcb_result_f1072a_GAL.jpg")
    draw_ifcb_bds([ifcb_data,ifcb_data_bds3_156,ifcb_data_bds3_256],[sat_list_GEO,sat_list_IGSO,sat_list_MEO2,sat_list_MEO3],"ifcb_results_BDS_opensource_v3.jpg")
    draw_ifcb_std_BDS([ifcb_data,ifcb_data_bds3_156,ifcb_data_bds3_256],"ifcb_std_BDS_newlabel_v3.jpg")
    #draw_ifcb_bds([ifcb_data,ifcb_data_bds3_156,ifcb_data_bds3_256],[sat_list_GEO,sat_list_IGSO,sat_list_MEO2,sat_list_MEO3],"ifcb_results_BDS.jpg")
    #draw_ifcb_std_BDS([ifcb_data,ifcb_data_bds3_156,ifcb_data_bds3_256],"ifcb_std_BDS.jpg")

