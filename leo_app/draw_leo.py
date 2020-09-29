import os
import linecache
import matplotlib.pyplot as plt
from utils.gnss_time import gnss_time
import numpy as np
import seaborn as sns
import argparse

src_dir='/home/qywang3/project/iGMAS/project/leo/'  
save_dir='/home/qywang3/project/iGMAS/gnss_product/leopod/grace-c'

def draw_rms(year,doy_beg,count,leosys): 
    des_dir=f"{save_dir}/{leosys}"
    os.chdir(src_dir)
    t=gnss_time(year,doy_beg)
    rms_panda=[]
    rms_great=[]
    if os.path.exists(f'rms_panda_{year:04}_{doy_beg:03}-{doy_beg+count-1:03}'):
        os.system(f"rm 'rms_panda_{year:04}_{doy_beg:03}-{doy_beg+count-1:03}'")
    if os.path.exists(f'rms_great_{year:04}_{doy_beg:03}-{doy_beg+count-1:03}'):
        os.system(f"rm 'rms_great_{year:04}_{doy_beg:03}-{doy_beg+count-1:03}'")
    for i in range(count):
        if i != 0:
            t.add(1)
        src_file_panda=f"{src_dir}/{t.year():04}{t.doy():03}/save_panda/orbfit_F_{t.year():04}{t.doy():03}_3.log"
        src_file_great=f"{src_dir}/{t.year():04}{t.doy():03}/save_great/orbdif_3"      
        if os.path.exists(src_file_panda):
            os.system(f"tail -n 1 {src_file_panda} >> rms_panda_{year:04}_{doy_beg:03}-{doy_beg+count-1:03}")      
            os.system(f"sed -i 's#RMS#{t.year():04}  {t.doy():03}  #' rms_panda_{year:04}_{doy_beg:03}-{doy_beg+count-1:03}")
        if os.path.exists(src_file_great):
            os.system(f"tail -n 1 {src_file_great} >> rms_great_{year:04}_{doy_beg:03}-{doy_beg+count-1:03}")
            os.system(f"sed -i 's#RMS#{t.year():04}  {t.doy():03}  #' rms_great_{year:04}_{doy_beg:03}-{doy_beg+count-1:03}")

    os.system(f"cp rms_panda_{year:04}_{doy_beg:03}-{doy_beg+count-1:03} {des_dir}")
    os.system(f"cp rms_great_{year:04}_{doy_beg:03}-{doy_beg+count-1:03} {des_dir}")

def copy2product(year,doy,count,leosys):
    des_dir=f"{save_dir}/{leosys}"
    t=gnss_time(year,doy)
    for i in range(count):
        if i != 0:
            t.add(1)
        if not os.path.exists(f"{des_dir}/{t.year():04}{t.doy():03}"):
            os.makedirs(f"{des_dir}/{t.year():04}{t.doy():03}")
        if not os.path.exists(f"{des_dir}/{t.year():04}{t.doy():03}"):
            os.makedirs(f"{des_dir}/{t.year():04}{t.doy():03}")
        os.system(f"cp -r {src_dir}/{t.year():04}{t.doy():03}/save_panda {des_dir}/{t.year():04}{t.doy():03}/panda")
        os.system(f"cp -r {src_dir}/{t.year():04}{t.doy():03}/save_great {des_dir}/{t.year():04}{t.doy():03}/great")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument("year",help="year",type=int)
    parser.add_argument("doy",help="doy",type=int)
    parser.add_argument("count",help="days calculate",type=int)
    parser.add_argument("leosys",help="grace-c or grace-d",type=str)
    
    args = parser.parse_args()

    year=args.year
    doy=args.doy
    count=args.count
    leosys=args.leosys
    
    if not os.path.exists(save_dir):
        os.makedirs(save_dir)
    draw_rms(year,doy,count,leosys)
    copy2product(year,doy,count,leosys)