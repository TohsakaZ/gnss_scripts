#-*- coding:utf-8 -*-

import math
import os
import numpy as np
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import scienceplots
from cartopy.mpl.ticker import LongitudeFormatter, LatitudeFormatter
from utils import xyz2blh,read_sitelist,read_snx_refcrd
import pandas as pd
import scienceplots
import utils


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

def merge_label(lon,lat,factor):
    int_lon = math.floor(lon/factor)
    int_lat = math.floor(lat/factor)
    return f"{int_lon}_{int_lat}"


def merge_sites_loc(sites1,sites2=None,factor=1.0):
    sites1.loc[:,'label']="1"
    if sites2 is not None:
        sites2.loc[:,'label']="2"
        sites_merge = pd.concat([sites1,sites2],ignore_index=True)
    else:
        sites_merge = sites1
    sites_merge = sites_merge.drop_duplicates(subset=["name"])
    sites_merge_sort = sites_merge.sort_values(by=["lon","lat"])
     
    table={}
    for idx in sites_merge_sort.index:
        name = sites_merge_sort.loc[idx,'name']
        lon = sites_merge_sort.loc[idx,'lon']
        lat = sites_merge_sort.loc[idx,'lat']
        label = merge_label(lon,lat,factor)
        if table.get(label,None):
            #print(type(sites_merge_sort.loc[sites_merge_sort['name']==table[label]]))
            if sites_merge_sort.loc[sites_merge_sort['name']==table[label]].iloc[0,-1]=="1":
                continue
            else:
               table[label]=name 
        else:
            table[label]=name
    sites_results=pd.DataFrame()
    for k,v in table.items():
        sites_results = pd.concat([sites_results,sites_merge.loc[sites_merge['name']==v]],ignore_index=True)

    print("merge rows",len(sites_results.index))
    utils.write_sitelist(list(sites_results.loc[:,'name']),"site_list_merge")
    return sites_results.loc[sites_results['label']=="1"],sites_results.loc[sites_results['label']=="2"]
        


def draw_sites_map(img_dir,read_func,factor):

    with plt.style.context(['science','no-latex','grid']):
        fig = plt.figure(figsize=(6.45,4.5))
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
        ax.set_xticklabels(["180°W","120°W","60°W","0°","60°E","120°E","180°E"],fontsize=10,fontfamily="sans-serif")
        ax.set_yticklabels(["90°S","60°S","30°S","0°","30°N","60°N","90°N"],fontsize=10,fontfamily="sans-serif")
        cwd = os.getcwd()
        #site_list = read_sitelist("/home/zhenghongjie/work/pod_sysdata/site_list_srif_110")
        #site_list = read_sitelist("site_list_bds3")
        #sites_loc2=read_func("site_list_bd3_filter") 
        #sites_loc2=read_func("site_list_snx_crd") 
        sites_loc=read_func("/home/zhenghongjie/work/pod_sysdata/site_list_srif_merge_90_snx") 
        #sites_loc=read_func("/home/zhenghongjie/work/pod_sysdata/site_list_srif_110")
        #sites_loc=read_func("/home/zhenghongjie/work/pod_sysdata/site_list_srif_merge_125")
        #sites_loc,sites_loc2 = merge_sites_loc(sites_loc, sites_loc2, factor) 
        os.chdir(cwd)
        #print(sites_loc)
        #print(sites_loc2)
        #print(sites_loc)
        ax.plot(sites_loc['lon'], sites_loc['lat'], 'o', color='blue', ms=3, 
                label = 'SITES', transform=ccrs.PlateCarree())
        #ax.plot(sites_loc2['lon'], sites_loc2['lat'], 'o', color='blue', ms=3, 
        #        label = 'SITES new', transform=ccrs.PlateCarree())
        ax.legend(loc=(0.99,0.01))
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
                    break
    
    return pd.DataFrame(sites_loc)
            
def read_site_loc_ppp(filename,snx_file="/home/zhenghongjie/work/gnss_data/snx/2021/igs21P2168.snx"):
    site_list = read_sitelist(filename)
    #print("Totol site list num: ",len(site_list))
    #site_list.remove("HKWS")
    #site_list.append("SAVO")
    snx_crd = read_snx_refcrd(site_list,snx_file)
    #with open(site_list_fname,"r") as myfile:
    #    for line in myfile:
    #        site_list.append(line.split()[0].upper())
    #return site_list
    sites_loc = []
    for site in site_list:
        if not snx_crd.get(site,None):
            print(site," Not Found.")
            continue
        blh = xyz2blh(*snx_crd[site])
        sites_loc.append({
            "name": site.upper(),
            "lon": blh[1] / math.pi * 180.0,
            "lat": blh[0] / math.pi * 180.0
        })
    #with open("../site_list_srif_snx","w") as myfile:
    #    for site in sites_loc:
    #        site = site["name"].lower()
    #        myfile.write(f" {site}\n")
    return pd.DataFrame(sites_loc)
 

if __name__ == "__main__":
    #site_list = read_site_list("/home/zhenghongjie/work/upd_sysdata/site_list_ifcb")
    #sites_loc=read_site_loc_ppp("site_list_bds3") 
    #sites_loc2=read_site_loc_ppp("/home/zhenghongjie/work/pod_sysdata/site_list_srif_110")

    #merge_sites_loc(sites_loc,sites_loc2)
    #site_list1 = read_sitelist("/home/zhenghongjie/work/pod_sysdata/site_list_srif_110")
    #site_list2 = read_sitelist("site_list_bds3")
    #site_list3 = []
    #for site in site_list2:
    #    if site not in site_list1:
    #        site_list3.append(site)
    #draw_sites_map("site_list_merge_all_4.jpg",read_site_loc_ppp, 1) 
    draw_sites_map("temp_draw_result/site_list_test.jpg",read_site_loc_ppp, 7) 
    #draw_sites_map("site_list_ifcb.jpg",read_site_loc) 
    #print(read_site_loc())
