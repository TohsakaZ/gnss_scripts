#-*- coding:utf-8 -*-

import math
import os
import numpy as np
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
from cartopy.mpl.ticker import LongitudeFormatter, LatitudeFormatter
from utils import xyz2blh
from draw_ppp_enu import read_sitelist,read_snx_refcrd
import pandas as pd

def get_sites_loc(sites_list):
    sites_loc=[]
    with open("sites_loc.txt", "r") as myfile:
        for line in myfile:
            line = line.split()
            if line[0] in sites_list:
                sites_loc.append({
                    "name": line[0],
                    "lon": float(line[1]) + float(line[2]) / 60.0+ float(line[3]) / 3600.0,
                    "lat": float(line[4]) + float(line[5]) / 60.0+ float(line[6]) / 3600.0
                })
                site_list.remove(line[0])
    return pd.DataFrame(sites_loc)

    

def draw_sites_map(img_dir,read_func):

    with plt.style.context(['science','no-latex','grid']):
        fig = plt.figure(figsize=(3.3, 4))
        ax = fig.add_subplot(1, 1, 1, projection=ccrs.PlateCarree())
        ax.set_global()
        #ax.stock_img()
        ax.coastlines()
        ax.gridlines()
        lon_formatter = LongitudeFormatter(zero_direction_label=False)
        lat_formatter = LatitudeFormatter()
        ax.xaxis.set_major_formatter(lon_formatter)
        ax.yaxis.set_major_formatter(lat_formatter)
        ax.set_xticks([-180, -120, -60, 0, 60, 120, 180], crs=ccrs.PlateCarree())
        ax.set_yticks([-90, -60, -30, 0, 30, 60, 90], crs=ccrs.PlateCarree())
        ax.set_xticklabels(["180°W","120°W","60°W","0°","60°E","120°E","180°E"],fontsize=9,fontfamily="sans-serif")
        ax.set_yticklabels(["90°S","60°S","30°S","0°","30°N","60°N","90°N"],fontsize=9,fontfamily="sans-serif")
        cwd = os.getcwd()
        sites_loc=read_func() 
        os.chdir(cwd)
        #print(sites_loc)
        ax.plot(sites_loc['lon'], sites_loc['lat'], '^', color='red', ms=3, 
                label = 'SITES', transform=ccrs.PlateCarree())
        #ax.legend(loc=(0.92,0.01))
        #fig.savefig()
        print("save",img_dir)
        fig.savefig(img_dir,dpi=600)

def read_site_loc():
    site_list = []
    #with open(site_list_fname,"r") as myfile:
    #    for line in myfile:
    #        site_list.append(line.split()[0].upper())
    #return site_list
    os.chdir("/home/zhenghongjie/work/project/ifcb/2021001/upd_G")
    site_list_f = [f for  f in os.listdir("./") if f[-3:] == "21o"]
    sites_loc = []
    for f in site_list_f :
        with open(f,"r") as myfile:
            for line in myfile:
                if line.find("APPROX POSITION XYZ") !=-1:
                    line = line.split()
                    blh = xyz2blh(float(line[0]),float(line[1]),float(line[2]))
                    sites_loc.append({
                        "name": f[:4].upper(),
                        "lon": blh[1] / math.pi * 180.0,
                        "lat": blh[0] / math.pi * 180.0
                    })
                    if sites_loc[-1]["lon"] < 180 and sites_loc[-1]["lon"] > 120:
                        print(sites_loc[-1])
                    break
    
    return pd.DataFrame(sites_loc)
            
def read_site_loc_ppp():
    site_list = read_sitelist("/home/zhenghongjie/work/upd_sysdata/site_list_ppp")
    site_list += read_sitelist("/home/zhenghongjie/work/upd_sysdata/site_list_ppp_new")
    site_list.remove("HKWS")
    site_list.remove("LMMF") 
    site_list.remove("FFMJ") 
    #site_list.append("SAVO")
    snx_crd = read_snx_refcrd(site_list,"/home/zhenghongjie/work/gnss_data/snx/2021/igs21P2139.snx")
    #with open(site_list_fname,"r") as myfile:
    #    for line in myfile:
    #        site_list.append(line.split()[0].upper())
    #return site_list
    sites_loc = []
    for site in site_list:
        if snx_crd.get(site) is None:
            continue
        blh = xyz2blh(*snx_crd[site])
        sites_loc.append({
            "name": site.upper(),
            "lon": blh[1] / math.pi * 180.0,
            "lat": blh[0] / math.pi * 180.0
        })

    return pd.DataFrame(sites_loc)
 

if __name__ == "__main__":
    #site_list = read_site_list("/home/zhenghongjie/work/upd_sysdata/site_list_ifcb")
    draw_sites_map("site_list_ppp_20sites.jpg",read_site_loc_ppp) 
    #draw_sites_map("site_list_ifcb_with name.jpg",read_site_loc) 
    #sites_loc = read_site_loc_ppp()
    #print(sites_loc) 
    #print(read_site_loc())
