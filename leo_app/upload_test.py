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
        dir1="/home/iGMAS/gnss_product/leo/orbfit/"+str(year)+"/"+cdoy2
        os.chdir(dir1)
        sat_list=['swarm-a','swarm-b','swarm-c']
        for sat in sat_list:
            slr_file="slr_"+str(year)+cdoy2+"_"+sat
            orbfit_file="orbfit_"+str(year)+cdoy2+"_"+sat
            slrhq_file="slr_"+str(year)+cdoy2+"_"+sat+"_hq"
            # overlap_file="overlap_"+str(year)+cdoy2+"_"+sat
            # src_f1=[slr_file,orbfit_file,overlap_file]
            src_f1=[slr_file,orbfit_file,slrhq_file]
            username="zhenghongjie"
            password=username
            dst="/data/iGMAS/gnss_product/leo_orbit/"+str(year)+"/"
            upload(src_f1,"172.18.120.0",username,password,dst)
        dir3="/home/iGMAS/gnss_product/leo/orbfit/"+str(year)+"/"+cdoy
        os.chdir(dir3)
        for sat in sat_list:
            overlap_file="overlap_"+str(year)+cdoy+"_"+sat
            src_f3=[overlap_file]
            username="zhenghongjie"
            password=username
            dst="/data/iGMAS/gnss_product/leo_orbit/"+str(year)+"/"
            upload(src_f3,"172.18.120.0",username,password,dst)
        dir2="/home/iGMAS/gnss_product/leo/orbit/"+str(year)+"/"+cdoy2
        os.chdir(dir2)
        orbfile1="SGGSWAA"+str(year)+cdoy2+"0.sp3.gz"
        orbfile2="SGGSWAB"+str(year)+cdoy2+"0.sp3.gz"
        orbfile3="SGGSWAC"+str(year)+cdoy2+"0.sp3.gz"
        # orbfile4="SGGGRAC"+str(year)+cdoy2+"0.SP3.gz"
        # orbfile5="SGGGRAD"+str(year)+cdoy2+"0.SP3.gz"
        src_f2=[orbfile1,orbfile2,orbfile3]
        username="zhenghongjie"
        password=username
        dst="/data/iGMAS/gnss_product/products/leo_orbit/"+str(year)+"/"+cdoy2+"/"
        upload(src_f2,"172.18.120.0",username,password,dst)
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