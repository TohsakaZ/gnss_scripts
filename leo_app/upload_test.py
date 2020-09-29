#-*- coding-f:utf-8 -*-

import os
import logging
import argparse
import configparser
from utils.gnss_time import gnss_time
from leo_app.cmd_leo import cmd_leo
from utils.config import data_config
from utils.transport import upload
from leo_app.leo import gnss_leo
from leo_app.leo_config import leo_config,read_config
from leo_app.download_leo import download_main

def upload_main(year,doy_beg,count):
    t=gnss_time(year,doy_beg)
    #set_leo_log(t)

    command=cmd_leo()
    # config=data_config(config_file)
    # config=data_config(config_list[sat])
    for i in range(count):
        cdoy='%03d' % (doy_beg+i)
        cdoy1='%03d' % (doy_beg+i-1)
        cdoy2='%03d' % (doy_beg+i+1)
        dir1="/home/zhenghongjie/iGMAS/gnss_product/leo/"+str(year)
        os.chdir(dir1)
        sat_list=['swarm-a','swarm-b','swarm-c','grace-c','grace-d']
        for sat in sat_list:
            slr_file="slr_"+str(year)+cdoy+"_"+sat
            orbfit_file="orbfit_"+str(year)+cdoy+"_"+sat
            overlap_file="overlap_"+str(year)+cdoy1+"_"+sat
            src_f1=[slr_file,orbfit_file,overlap_file]
            username="zhenghongjie"
            password=username
            dst="/data/iGMAS/gnss_product/leo_orbit/"+str(year)+"/"
            upload(src_f1,"172.16.2.2",username,password,dst)
        
        dir2="/home/zhenghongjie/iGMAS/gnss_product/leo/leo_orbit/"+str(year)+"/"+cdoy2
        os.chdir(dir2)
        orbfile1="SGGSWAA"+str(year)+cdoy2+"0.SP3.gz"
        orbfile2="SGGSWAB"+str(year)+cdoy2+"0.SP3.gz"
        orbfile3="SGGSWAC"+str(year)+cdoy2+"0.SP3.gz"
        orbfile4="SGGGRAC"+str(year)+cdoy2+"0.SP3.gz"
        orbfile5="SGGGRAD"+str(year)+cdoy2+"0.SP3.gz"
        src_f2=[orbfile1,orbfile2,orbfile3,orbfile4,orbfile5]
        username="zhenghongjie"
        password=username
        dst="/data/iGMAS/gnss_product/products/leo_orbit/"+str(year)+"/"+cdoy2+"/"
        upload(src_f2,"172.16.2.2",username,password,dst)
        print(orbfile1)
        print(slr_file)
    # except:
        # logger.error(f"process the {i+count}th day of {sat} error")
        # continue
            
            
if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument("year",help="year",type=int)
    parser.add_argument("doy",help="doy",type=int)
    parser.add_argument("count",help="days calculate",type=int)
    
    args = parser.parse_args()

    year=args.year
    doy=args.doy
    count=args.count
    
    upload_main(year,doy,count)