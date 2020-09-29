#-*- coding-f:utf-8 -*-

import os
import ftplib
import shutil
import argparse
import configparser
import logging
import time
from utils.gnss_time import gnss_time
from utils.file_operation import read_sitelist
from utils.config import data_config
from leo_app.leo_config import read_config
from leo_app.leo import get_rec

logger = logging.getLogger("main")
cddis='cddis.gsfc.nasa.gov'
cf='/home/zhenghongjie/iGMAS/leo_sysdata/leo_config_cs.ini'
t_com=gnss_time(2020,1)
info_com=read_config(cf,t_com)

def set_download_log(t):
    info=read_config(cf,t)
    log_dir=f"{info['log']}/{t.year():04}{t.doy():03}"
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)

    log_file = f"{log_dir}/leo_{t.year():04}{t.doy():03}_download.log"
    main_logger = logging.getLogger("main")
    main_logger.setLevel(logging.DEBUG)
    main_logger.handlers.clear()

    brief_formatter = logging.Formatter(fmt="%(asctime)s %(levelname)8s %(message)s")
    simple_formatter = logging.Formatter(fmt="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
    detail_formatter = logging.Formatter(fmt="%(asctime)s - %(levelname)7s [%(name)s -%(filename)s - %(lineno)d - %(funcName)s] %(message)s")

    debugfile_handler = logging.FileHandler(log_file+"_debug",mode="w")
    debugfile_handler.setLevel(logging.DEBUG)
    debugfile_handler.setFormatter(detail_formatter)

    infofile_handler = logging.FileHandler(log_file+"_info",mode="w")
    infofile_handler.setLevel(logging.INFO)
    infofile_handler.setFormatter(brief_formatter)

    errorfile_handler = logging.FileHandler(log_file+"_error",mode="w")
    errorfile_handler.setLevel(logging.ERROR)
    errorfile_handler.setFormatter(detail_formatter)

    main_logger.addHandler(debugfile_handler)
    main_logger.addHandler(infofile_handler)
    main_logger.addHandler(errorfile_handler)

def gnss_download(year,doy,count):
    #Edit download config file
    t=gnss_time(year,doy)
    t_premonth=t-31
    info=read_config(cf,t)
    fname=f"{info_com['leosys_path']}/download_gnss.ini"

    conf=configparser.ConfigParser()
    conf.read(fname)
    
    conf.set("data","clk_dir",info['clk'][:-9])
    conf.set("data","nav_dir",info['nav'][:-9])
    conf.set("data","dcb_dir",info['dcb'][:-9])
    conf.set("data","sp3_dir",info['sp3'][:-8])

    conf.set("download_clk","time_beg",f"{t.year()} {t.doy()}")
    conf.set("download_clk","time_length",f"{count}")
    conf.set("download_nav","time_beg",f"{t.year()} {t.doy()}")
    conf.set("download_nav","time_length",f"{count}")
    conf.set("download_sp3","time_beg",f"{t.year()} {t.doy()}")
    conf.set("download_sp3","time_length",f"{count}")
    conf.set("download_dcb","time_beg",f"{t_premonth.year()} {t_premonth.doy()}")
    #conf.set("download_dcb","time_beg",f"{t.year()} {t.doy()}")
    conf.set("download_dcb","time_length",f"{count}")
    conf.write(open(fname, "w"))

    #Download gnss sp3, nav, dcb, clk
    os.system(f"/home/zhenghongjie/iGMAS/Scripts/igmas_virtual_py/bin/python {info_com['script_dir']}/manage_download.py {fname}")
    for i in range(count):
        if i != 0:
            t.add(1)
        os.system(f"cp {info_com['nav'][:-8]}/{t.year():04}/{t.doy():03}/brdm{t.doy():03}0.{t.str_yr()}p brdm{t.doy():03}0.{t.str_yr()}p")
        os.system(f"cp {info_com['clk'][:-8]}/{t.year():04}/{t.doy():03}/grm{t.gwk()}{t.gwkd()}.clk grm{t.gwk()}{t.gwkd()}.clk")

def download_swarm(year,doy,count):
    os.system(f"{info_com['bin_pod']}/sh_download_swarm {year:04} {doy:03} {count} {info_com['tmp_save_dir']} A GPS")
    os.system(f"{info_com['bin_pod']}/sh_download_swarm {year:04} {doy:03} {count} {info_com['tmp_save_dir']} A NAV")
    os.system(f"{info_com['bin_pod']}/sh_download_swarm {year:04} {doy:03} {count} {info_com['tmp_save_dir']} A ATT")
    
    os.system(f"{info_com['bin_pod']}/sh_download_swarm {year:04} {doy:03} {count} {info_com['tmp_save_dir']} B GPS")
    os.system(f"{info_com['bin_pod']}/sh_download_swarm {year:04} {doy:03} {count} {info_com['tmp_save_dir']} B NAV")
    os.system(f"{info_com['bin_pod']}/sh_download_swarm {year:04} {doy:03} {count} {info_com['tmp_save_dir']} B ATT")
    
    os.system(f"{info_com['bin_pod']}/sh_download_swarm {year:04} {doy:03} {count} {info_com['tmp_save_dir']} C GPS")
    os.system(f"{info_com['bin_pod']}/sh_download_swarm {year:04} {doy:03} {count} {info_com['tmp_save_dir']} C NAV")
    os.system(f"{info_com['bin_pod']}/sh_download_swarm {year:04} {doy:03} {count} {info_com['tmp_save_dir']} C ATT")

def download_leo(year,doy,count):
    t=gnss_time(year,doy)
    rec=get_rec(info_com['leosat'])

    if 'grac' in rec or 'grad' in rec:
        logger.info("Download leoatt leoobs leosp3 for grace-fo......")
        os.system(f"csh {info_com['bin_pod']}/sh_download_grace {year:04} {doy:03} {count} {info_com['tmp_save_dir']}")
        for i in range(count):
            if i != 0:
                t.add(1)
            info=read_config(cf,t)
            os.system(f"cp att_{t.str_yr()}{t.doy():03}_grace-c {info['leoatt']}")
            os.system(f"cp att_{t.str_yr()}{t.doy():03}_grace-d {info['leoatt']}")

            os.system(f"cp grac{t.doy():03}0.{t.str_yr()}o {info['leoobs']}")
            os.system(f"cp grad{t.doy():03}0.{t.str_yr()}o {info['leoobs']}")

            os.system(f"cp grac{t.doy():03}0.sp3 {info['leosp3']}")
            os.system(f"cp grad{t.doy():03}0.sp3 {info['leosp3']}")

    if 'swaa' in rec or 'swab' in rec or 'swac' in rec:
        logger.info("Download leoatt leoobs leosp3 for swarm-a swarm-b swarm-c......")
        for i in range(count-2):
            download_swarm(year,doy,count)
        t=gnss_time(year,doy)
        for i in range(count):
            if i != 0:
                t.add(1)
            info=read_config(cf,t)
            os.system(f"cp att_{t.str_yr()}{t.doy():03}_swarm-a {info['leoatt']}")
            os.system(f"cp att_{t.str_yr()}{t.doy():03}_swarm-b {info['leoatt']}")
            os.system(f"cp att_{t.str_yr()}{t.doy():03}_swarm-c {info['leoatt']}")
            
            os.system(f"cp swaa{t.doy():03}0.{t.str_yr()}o {info['leoobs']}")
            os.system(f"cp swab{t.doy():03}0.{t.str_yr()}o {info['leoobs']}")
            os.system(f"cp swac{t.doy():03}0.{t.str_yr()}o {info['leoobs']}")
            
            os.system(f"cp swaa{t.doy():03}0.sp3 {info['leosp3']}")
            os.system(f"cp swab{t.doy():03}0.sp3 {info['leosp3']}")
            os.system(f"cp swac{t.doy():03}0.sp3 {info['leosp3']}")
        
def combine_3d(year,doy,count):
    t=gnss_time(year,doy)
    leosys=info_com['leosat']
    rec=get_rec(leosys)
    leosat=leosys.split()

    for i in range(count-2):
        if i != 0:
            t.add(1)
        info=read_config(cf,t)
        #combine leo att
        for sat in leosat:
            logger.info(f"Combining leoatt of {sat}......")
            os.system(f"{info['bin_pod']}/sh_combine_att {t.year():04} {t.doy()} 1 {info['tmp_save_dir']} {info['leoatt']}/3d {sat}")
            print (f"{info['bin_pod']}/sh_combine_att {t.year():04} {t.doy()} 1 {info['tmp_save_dir']} {info['leoatt']}/3d {sat}")
        #combine leo clk
        logger.info(f"Combining clk......")
        os.system(f"{info['bin_pod']}/sh_combine_clk {t.year():04} {t.doy()} 1 {info['tmp_save_dir']} cod")
        os.system(f"cp {info['tmp_save_dir']}/cod{t.gwk()}{t.gwkd()}.clk_3day {info['clk']}/3d/cod{t.gwk()}{t.gwkd()}.clk_3day")
        #combine leo nav
        logger.info(f"Combining brdm......")
        os.system(f"{info['bin_pod']}/sh_combine_nav {t.year():04} {t.doy():03} 1 {info['tmp_save_dir']}")
        os.system(f"cp {info['tmp_save_dir']}/3day/brdm{t.doy():03}0.{t.str_yr()}p {info['nav']}/3d/brdm{t.doy():03}0.{t.str_yr()}p")
        #combine leo obs
        for sat in rec:
            logger.info(f"Combining leoobs of {sat}......")
            os.system(f"{info['bin_pod']}/sh_combine_obs {t.year():04} {t.doy():03} 1 {info['tmp_save_dir']} {info['leoobs']}/3d {sat}")

def download_main(year,doy,count,download_type):
    os.chdir(info_com['tmp_save_dir'])
    if download_type == 'tool':
        t=gnss_time(year,doy)
        set_download_log(t)
        logger.info("Begin Download......")
        gnss_download(year,doy,count)
        logger.info("Download dcb clk nav sp3 Files Finished!")
        download_leo(year,doy,count)
        logger.info("Download leoatt leoobs leosp3 Files Finished!")
        combine_3d(year,doy,count)
        logger.info("Combine nav att clk obs Finished!")
        for i in range(count-2):
            if i != 0:
                t.add(1)
            check_all(t.year(),t.doy(),3)
    else:
        gmt = time.gmtime()
        control=30
        t=gnss_time(gmt.tm_year,gmt.tm_yday-control)
        set_download_log(t)
        logger.info("Begin Download......")
        gnss_download(t.year(),t.doy(),1)
        logger.info("Download dcb clk nav sp3 Files Finished!")
        download_leo(t.year(),t.doy(),1)
        logger.info("Download leoatt leoobs leosp3 Files Finished!")
        combine_3d(t.year(),t.doy(),1)
        logger.info("Combine nav att clk obs Finished!")
        check_all(t.year(),t.doy(),3)

def check_download(year,doy,file_class,time_length):
    t=gnss_time(year,doy)
    t_post1=t+1
    t_post2=t+2
    t_premon=t-31
    info=read_config(cf,t)
    info_post1=read_config(cf,t_post1)
    info_post2=read_config(cf,t_post2)
    
    leosys=info['leosat']
    rec=get_rec(leosys)
    leosat=leosys.split()
    
    if file_class == 'leoobs':
        if time_length == 3 or time_length==1:
            for sat in rec:
                if not os.path.exists(f"{info['leoobs']}/3d/{sat}{t.doy():03}0.{t.str_yr()}o"):
                    logger.error(f"No leo obs file for {sat} of {t.year():04} {t.doy():03}")
                    return 1
                else:
                    return 0
        else:
            for sat in rec:
                if not os.path.exists(f"{info['leoobs']}/{sat}{t.doy():03}0.{t.str_yr()}o"):
                    logger.error(f"No leo obs file for {sat} of {t.year():04} {t.doy():03}")
    elif file_class == 'leoatt':
        if time_length == 3 or time_length==1:
            for sat in leosat:
                if not os.path.exists(f"{info['leoatt']}/3d/att_{t.str_yr()}{t.doy():03}_{sat}"):
                    logger.error(f"No leo att file for {sat} of {t.year():04} {t.doy():03}")
                    return 1
                else:
                    return 0
        else:
            if not os.path.exists(f"{info['leoatt']}/att_{t.str_yr()}{t.doy():03}_{sat}"):
                logger.error(f"No leo att file for {sat} of {t.year():04} {t.doy():03}")
    elif file_class == 'leosp3':
        for sat in rec:
            if not os.path.exists(f"{info['leosp3']}/{sat}{t.doy():03}0.sp3"):
                logger.error(f"No leo sp3 file for {sat} of {t.year():04} {t.doy():03}")
            if not os.path.exists(f"{info_post1['leosp3']}/{sat}{t_post1.doy():03}0.sp3"):
                logger.error(f"No leo sp3 file for {sat} of {t_post1.year():04} {t_post1.doy():03}")
            if not os.path.exists(f"{info_post2['leosp3']}/{sat}{t_post2.doy():03}0.sp3"):
                logger.error(f"No leo sp3 file for {sat} of {t_post2.year():04} {t_post2.doy():03}")
    elif file_class == 'nav':
        if time_length == 3 or time_length==1:
            if not os.path.exists(f"{info['nav']}/3d/brdm{t.doy():03}0.{t.str_yr()}p"):
                logger.error(f"No nav file for {t.year():04} {t.doy():03}")
        else:
            if not os.path.exists(f"{info['nav']}/3d/brdm{t.doy():03}0.{t.str_yr()}o"):
                logger.error(f"No nav file for {t.year():04} {t.doy():03}")
    elif file_class == 'dcb':
        if not os.path.exists(f"{info['dcb']}/P1C1{t_premon.str_yr()}{t_premon.month():02}.DCB") or not os.path.exists(f"{info['dcb']}/P1P2{t_premon.str_yr()}{t_premon.month():02}.DCB") or not os.path.exists(f"{info['dcb']}/P2C2{t_premon.str_yr()}{t_premon.month():02}.DCB"):
                logger.error(f"No dcb file for {t_premon.year():04} {t_premon.doy():03}")
    elif file_class == 'clk':
        if time_length == 3 or time_length==1:
            if not os.path.exists(f"{info['clk']}/3d/{info['AC']}{t.gwk()}{t.gwkd()}.clk_3day"):
                logger.error(f"No clk file for {t.year():04} {t.doy():03}")
        else:
            if not os.path.exists(f"{info['clk']}/{info['AC']}{t.gwk()}{t.gwkd()}.clk"):
                logger.error(f"No clk file for {t.year():04} {t.doy():03}")
    elif file_class == 'sp3':
        if not os.path.exists(f"{info['sp3']}/{info['AC']}{t.gwk()}{t.gwkd()}.sp3"):
            logger.error(f"No sp3 file for {t.year():04} {t.doy():03}")
        if not os.path.exists(f"{info_post1['sp3']}/{info['AC']}{t_post1.gwk()}{t_post1.gwkd()}.sp3"):
            logger.error(f"No sp3 file for {t_post1.year():04} {t_post1.doy():03}")
        if not os.path.exists(f"{info_post2['sp3']}/{info['AC']}{t_post2.gwk()}{t_post2.gwkd()}.sp3"):
            logger.error(f"No sp3 file for {t_post2.year():04} {t_post2.doy():03}")

def check_all(year,doy,time_length):
    logger.info (f"check files of {year} {doy}......")
    check_download(year,doy,'leoobs',time_length)
    check_download(year,doy,'leoatt',time_length)
    check_download(year,doy,'leosp3',time_length)
    check_download(year,doy,'nav',time_length)
    check_download(year,doy,'sp3',time_length)
    check_download(year,doy,'clk',time_length)
    check_download(year,doy,'dcb',time_length)
    logger.info (f"check files finished!") 

if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument("year",help="year",type=int)
    parser.add_argument("doy",help="doy",type=int)
    parser.add_argument("count",help="days calculate",type=int)
    
    args = parser.parse_args()

    year=args.year
    doy=args.doy
    count=args.count

    download_main(year,doy,count+2,'tool')