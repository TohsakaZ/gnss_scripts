#-*- coding-f:utf-8 -*-

import os
import logging
import argparse
import configparser
from utils.gnss_time import gnss_time
from leo_app.cmd_leo import cmd_leo
from utils.config import data_config
from leo_app.leo import gnss_leo
from leo_app.leo_config import leo_config,read_config
from leo_app.download_leo import download_main

logger = logging.getLogger("main")
config_file='/home/zhenghongjie/iGMAS/leo_sysdata/leo_config_cs.ini'
config_list={'swarm-a':'/home/zhenghongjie/iGMAS/leo_sysdata/leo_config_cs_swaa.ini',
             'swarm-b':'/home/zhenghongjie/iGMAS/leo_sysdata/leo_config_cs_swab.ini',
             'swarm-c':'/home/zhenghongjie/iGMAS/leo_sysdata/leo_config_cs_swac.ini',
             'grace-c':'/home/zhenghongjie/iGMAS/leo_sysdata/leo_config_cs_grac.ini',
             'grace-d':'/home/zhenghongjie/iGMAS/leo_sysdata/leo_config_cs_grad.ini'}

def copy_product(t,sat):
    # info=read_config(config_file,t)
    info=read_config(config_list[sat],t)
    leosys=info['leosat'].split()
    src_dir=f"{info['project']}/{t.year():04}{t.doy():03}"
    des_dir=f"{info['product']}/{t.year():04}{t.doy():03}"
    if not os.path.exists(des_dir):
        os.makedirs(des_dir)
    
    for sat in leosys:
        os.system(f"cp -r {src_dir}/{sat}/orb_{t.year():04}{t.doy():03}_{sat} {des_dir}")
        os.system(f"cp -r {src_dir}/{sat}/orb_{t.year():04}{t.doy():03}_{sat}_sgg {des_dir}")
        os.system(f"cp -r {src_dir}/{sat}/save_panda/orbfit_a2 {des_dir}/orbfit_{t.year():04}{t.doy():03}_{sat}")

def leo_main(year,doy_beg,count,sat):
    t=gnss_time(year,doy_beg)
    #set_leo_log(t)

    command=cmd_leo()
    # config=data_config(config_file)
    config=data_config(config_list[sat])
    for i in range(count):
        logger.info(f"process the {i+1}th day of {sat}......")
        if i==0:
            t.add(0)
        else:
            t.add(1)
        LEO_Config=leo_config(t,config)
        # LEO_Config.read_upd_cf(config_file)
        LEO_Config.read_upd_cf(config_list[sat])

        leo=gnss_leo(t,config,command,LEO_Config)
        if os.path.exists(leo.work_dir):
            os.system(f"rm -r {leo.work_dir}")
        if not os.path.exists(leo.work_dir):
            os.makedirs(leo.work_dir)
        os.chdir(leo.work_dir)
        try:
            leo.copy_all_file()
            leo.run_pandapart()
            copy_product(t,sat)
            os.system(f"csh /home/zhenghongjie/iGMAS/project/leo/sh_slromc {year} {doy_beg} 1 /home/zhenghongjie/iGMAS/project/leo {sat}")
            os.system(f"csh /home/zhenghongjie/iGMAS/project/leo/sh_overlap_orbfit {year} {doy_beg-1} 1 /home/zhenghongjie/iGMAS/project/leo D {sat}")
            os.system(f"csh /home/zhenghongjie/iGMAS/project/leo/sh_orbit {year} {doy_beg} 1 /home/zhenghongjie/iGMAS/project/leo {sat}")
        except:
            logger.error(f"process the {i+count}th day of {sat} error")
            continue

def leo_tool(year,doy,count,sat):
    t=gnss_time(year,doy)
    
    # info=read_config(config_file,t)
    info=read_config(config_list[sat],t)
    leosys=info['leosat'].split()

    download_main(year,doy,count+2,'tool')

    conf=configparser.ConfigParser()
    # conf.read(config_file)
    conf.read(config_list[sat])

    # for sat in leosys:
    try:
        # conf.set("start","leosys",sat)
        # conf.write(open(config_file, "w"))
        set_leo_log(t,sat)
        logger.info(f'Processing {sat}......')
        leo_main(year,doy,count,sat)
    except:
        print(sat,":some error happens, maybe lack of att file")
        # continue
    
    conf.set("start","leosys",'swarm-a swarm-b swarm-c grace-c grace-d')
    # conf.set("start","leosys",'grace-d')
    conf.write(open(config_file, "w"))

def set_leo_log(t,sat):
    # info=read_config(config_file,t)
    info=read_config(config_list[sat],t)
    log_dir=f"{info['log']}/{t.year():04}{t.doy():03}"
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)

    log_file = f"{log_dir}/leo_{t.year():04}{t.doy():03}_{info['leosat']}.log"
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

if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument("year",help="year",type=int)
    parser.add_argument("doy",help="doy",type=int)
    parser.add_argument("count",help="days calculate",type=int)
    parser.add_argument("sat",help="type of satellite")
    
    args = parser.parse_args()

    year=args.year
    doy=args.doy
    count=args.count
    sat=args.sat
    
    leo_tool(year,doy,count,sat)
