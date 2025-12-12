#-*- coding-f:Utf-8t -*-

import logging

logger = logging.getLogger("main.data")

import os
import time 

from utils.config import data_config
from utils.decorator import process_logger_decorator
from utils.run import run
from utils.gnss_time import gnss_time,mjd2ymd
from utils.file_operation import copyfile,movefile
from utils.gnss_file import snx_file,dcb_file,slr_file,obs_file,nav_file
from utils.transport import http_download
from utils import CDDIS_HTTP_DOMAIN




def merge_eop(old_eopfile, new_eopfile, output_eopfile):

    hd_pattern = "% Start&End%Interval"
    new_begin = 0
    new_end = 0
    old_begin = 0
    old_end = 0
    output_begin = 0
    output_end = 0

    # read new file time info
    with open(new_eopfile, "r") as myfile:
        for templine in myfile:
            if templine.find(hd_pattern) != -1:
                new_begin = templine[26:26+5]
                new_end = templine[34:34+5]
                output_end = new_end
                break

    with open(new_eopfile, "r") as neweop, open(old_eopfile, "r") as oldeop, open(output_eopfile, "w") as output:

        # Write Firstly old file
        for templine in oldeop:
            # Header line
            if templine[0] != " ":
                if templine.find(hd_pattern) != -1:
                    old_begin = templine[26:26+5]
                    old_end = templine[34:34+5]
                    output_begin = old_begin
                    output.write(f"% Start&End%Interval =    {output_begin}   {output_end}   1.00\n")
                else:
                    if templine[0] != "-":
                        output.write(templine)
            # record line
            else:
                time = int(templine[1:6])
                if (time < int(new_begin)):
                    output.write(templine)

        for templine in neweop:
            if templine[0] == " " and int(templine[1:6]) >= int(new_begin):
                output.write(templine)

        output.write("-pole&ut1\n")

@process_logger_decorator(logger,"Update Eop daily")
def update_eop_daily(t, config):
    os.chdir(config.eop_daily_dir())
    os.system("rm ./finals2000A*")

    #copyfile(config.eop_sys_dir()+"/leap_seconds","./leap_seconds",overwrite=True,exist_ignore=False)
    #system("wget ftp://ftp.iers.org/products/eop/rapid/standard/finals2000A.data")
    #run("wget ftp://ftp.iers.org/products/eop/rapid/daily/finals2000A.daily",log_info=True)
    run("wget ftp://igs.gnsswhu.cn/pub/iers/finals2000A.daily",log_info=True)
    
    finaleop = "poleut1_daily"
    run(f"/{config.conveop_bindir()}/conveop finals2000A.daily -inp poleut1_old -out {finaleop} -year {t.str_year()}",log_info=True)

@process_logger_decorator(logger,"Update Eop")
def update_eop(year,nyear,config):
    ### Get the finals2000A
    os.chdir(config.eop_dir())
    #run("rm ./*")
    #os.system("rm ./finals2000A*")
    #copyfile(config.eop_sys_dir()+"/leap_seconds","./leap_seconds",overwrite=True,exist_ignore=False)
    #copyfile(config.eop_sys_dir()+"/poleut1","./poleut1",overwrite=True,exist_ignore=False)

    #os.system("rm finals2000A.data*")    
    #http_download(CDDIS_HTTP_DOMAIN,"/products/iers/","finals2000A.data",os.getcwd())
    #run("wget ftp://ftp.iers.org/products/eop/rapid/standard/finals2000A.data",log_info=True,timeout=5*60)
    run('curl -c .urs_cookies -b .urs_cookies -n -L "https://cddis.nasa.gov/archive/products/iers/finals2000A.data" -O',log_info=True,timeout=5*60) 

    ### Merge old and new file
    #nyear = 1
    #if t.doy() > 360:
    #    nyear = 2

    old_eopfile = ""
    new_downeopfile = ""
    new_eopfile = ""
    for i in range(nyear):
        new_downeopfile = f"poleut1_{year+i}"
        new_eopfile = f"poleut1_new"

        ### Convert finals2000A to poleut1
        run(f"{config.conveop_bindir()}/conveop finals2000A.data -inp poleut1_old -out {new_downeopfile} -year {year+i}",repeat_Maxiter=3)

        if i > 0:
            merge_eop(old_eopfile,new_downeopfile,new_eopfile)
        else:
            copyfile(new_downeopfile,new_eopfile)

        copyfile(new_eopfile,"poleut1_bak")
        
        old_eopfile = "poleut1_bak"

    ### replace poleut1 file
    #os.chdir(config.eop_dir())
    #movefile("poleut1","poleut1_old",exist_ignore=False)
    #movefile(new_eopfile,"poleut1",exist_ignore=False)

    ### Copy new poleut1 to sysfile
    #copyfile("poleut1",config.eop_sys_dir()+"/"+"poleut1",overwrite=True,exist_ignore=False)
    #copyfile("poleut1","/home/zhenghongjie/iGMAS/upd_sysdata/poleut1",overwrite=True,exist_ignore=False)
    
def sort_ftpdown_files(t,config):
    """
    sort the gnssfiles download by ftp
    """
    # Check the directory
    if not os.path.exists(config.obs_dir(t)+"/igs"):
        os.makedirs(config.obs_dir(t)+"/igs")
    if not os.path.exists(config.obs_dir(t)+"/mgex"):
        os.makedirs(config.obs_dir(t)+"/mgex")
    if not os.path.exists(config.nav_dir(t)+"/all"):
        os.makedirs(config.nav_dir(t)+"/all")
    if not os.path.exists(config.nav_dir(t)+"/site"):
        os.makedirs(config.nav_dir(t)+"/site")

    match_list={}
    match_list[f"{t.yeardoy}0000_01D_30S_MO.crx.gz"] = "mgexobs"
    match_list[f"{t.doy:03}0.{t.yr}d.Z"] = "igsobs"
    match_list[f"{t.yeardoy}0000_01D_MN.rnx.gz"] = "nav"
    match_list[f"{t.doy:03}0.{t.yr}p.Z"] = "nav"
    match_list[f"{t.yeardoy}0000_01D_GN.rnx.gz"] = "nav"
    match_list[f"{t.doy:03}0.{t.yr}n.Z"] = "nav"
    match_list[f"{t.yeardoy}0000_01D_RN.rnx.gz"] = "nav"
    match_list[f"{t.doy:03}0.{t.yr}g.Z"] = "nav"
    match_list[f"{t.yeardoy}0000_01D_EN.rnx.gz"] = "nav"
    match_list[f"{t.doy:03}0.{t.yr}l.Z"] = "nav"
    match_list[f"{t.doy:03}0.{t.yr}e.Z"] = "nav"
    match_list[f"{t.yeardoy}0000_01D_CN.rnx.gz"] = "nav"
    match_list[f"{t.doy:03}0.{t.yr}f.Z"] = "nav"
    match_list[f"{t.yeardoy}0000_01D_JN.rnx.gz"] = "nav"
    match_list[f"{t.doy:03}0.{t.yr}q.Z"] = "nav"
    match_list[f"{t.yeardoy}0000_01D_SN.rnx.gz"] = "nav"
    match_list[f"{t.doy:03}0.{t.yr}h.Z"] = "nav"
    match_list[f"{t.yeardoy}0000_01D_IN.rnx.gz"] = "nav"
    match_list[f"{t.doy:03}0.{t.yr}i.Z"] = "nav"

    os.chdir(config.ftpdownload_dir())
    files = [ f for f in os.listdir(config.ftpdownload_dir()) if os.path.isfile(f)]

    for f in files:
        for key in match_list.keys():
            if f.find(key) != -1:
                save_dir = ""
                if match_list[key] == "mgexobs":
                    save_dir =config.obs_dir(t)+"/mgex"
                if match_list[key] == "igsobs":
                    save_dir = config.obs_dir(t)+"/igs"
                if match_list[key] == "nav":
                    if f.find("BRDC") != -1 or f.find("brdc") != -1 or f.find("brdm") != -1:
                        save_dir = config.nav_dir(t)+"/all"
                    else:
                        save_dir = config.nav_dir(t)+"/site"
                copyfile(f,save_dir+"/"+f)
                break


def gnssdata_download_main(t,config):

    logger.info("Begin download gnss data!")

    pre_t = GNSS_time()
    pre_t.set_ymd(t.year,t.month-1,t.day)
    pre2_t = GNSS_time()
    pre2_t.set_ymd(t.year,t.month-2,t.day)
    
    snx = snx_file(t,config)
    pre_snx = snx_file(pre_t,config)
    pre2_snx = snx_file(pre2_t,config)
    if not pre_snx.download():
        pre2_snx.download()

    dcb = dcb_file(t, config)
    pre_dcb = dcb_file(pre_t,config)
    pre2_dcb = dcb_file(pre2_t,config)
    if not pre_dcb.download():
        pre2_dcb.download()

    pre_t = GNSS_time()
    for i in range(3):
        pre_t.set_ydoy(t.year,t.doy-2+i)
        slr = slr_file(pre_t,config)
        slr.download(overwrite=True)
    
    if t.gwkd == 0:
        update_eop(t,config)

    logger.info("Download gnss data:Normal End!")

def test_main():


    logging.basicConfig(level=logging.INFO)
    gmt = time.gmtime()
    t = GNSS_time()
    t.set_ydoy(gmt.tm_year, gmt.tm_yday-1)
    config = gnss_config(configfile="igr_download.ini")
    gnssdata_download_main(t,config)


def test_update_eop():
    logging.basicConfig(level=logging.INFO)
    gmt = time.gmtime()
    t= gnss_time(2023, 12,6)
    cfg = data_config(configfile="../config/download_srif.ini")
    update_eop(t,cfg)
    #for i in range(23):
    #    update_eop(t,cfg)
    #    t.add(7)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    # MAIN
    #test_main()
    #test_update_eop()
    #print(gnss_time(59223).str_ymd())
    #print(gnss_time(2023,52).gwk())
    print(gnss_time(2025,8,27).doy())
    print(gnss_time(2025,8,28).doy())
    #print(gnss_time(2021,210).str_ymd())
    #print(gnss_time(2021,214).str_ymd())
    #print(gnss_time(2021,1).mjd)
    #print(gnss_time(2024,1).mjd)
    #print(mjd2ymd(60258))
    #cfg = data_config(configfile="../config/download_srif.ini")
    #update_eop(2025,1,cfg)
    #update_eop_daily(gnss_time(2024,4,13),cfg)
