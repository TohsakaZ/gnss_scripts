#-*- coding-f:utf-8 -*-

import os
import logging
import time
import configparser
import argparse
from utils.gnss_time import gnss_time
from utils.config import data_config
from pod_app.pod import gnss_pod
from pod_app.cmd_great import cmd
from pod_app.panda_log import tb_main
from pod_app.pod_config import read_config
from pod_app.download_gnss import download_main
from utils.file_operation import copyfile
from utils.transport import upload

logger = logging.getLogger("main")

dir,info=read_config()

def set_pod_log(t):
    log_dir=f"{dir['journal']}/{t.year():04}{t.doy():03}"
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)

    log_file = f"{log_dir}/pod_{t.year():04}{t.doy():03}_{info['satsys']}.log"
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

def pod_tool(year,doy_beg,count,pod_type,is_preare=False):
    t=gnss_time(year,doy_beg)
    config_file=f"{dir['sys']}/pod_config_cs.ini"
    config=data_config(config_file)
    command=cmd(config_file)

    for i in range (count):
        time_start=time.time()
        
        if i==0:
            t.add(0)
        else:
            t.add(1)

        download_main(t.year(),t.doy(),pod_type)
        set_pod_log(t)
        logger.info(f"Processing the {i+1}st day, {t.year()} {t.doy()}......")
        tb_main(t.year(),t.doy(),pod_type)
        pod=gnss_pod(t,config,command,dir,info,pod_type)

        if not os.path.exists(pod.work_dir):
            os.makedirs(pod.work_dir)
        os.chdir(pod.work_dir)

        pod.clear_work_data(True)
        pod.prepare_data()

        pod.edit_all_xml()
        if is_preare:
            pod.run_great(pod.cmd.cmd_preedit(),"preedit")
            pod.run_great(pod.cmd.cmd_oi(),"oi")
            pod.run_great(pod.cmd.cmd_orbfit(),"orbfit")
            pod.edit_pod()
            pod.run_great(pod.cmd.cmd_oi(),"oi")
            continue
        if pod.amb_mode=='0':
            pod.run_pod_float()
        else:
            pod.run_pod_fix()
        
        run_compare(t,pod_type)
        copy_product(t,pod_type)
    time_finish=time.time()
    time_process=time_finish-time_start
    logger.info(f"Pod process finished, processing uesd {time_process}s.")

def run_compare(t,pod_type,control=16):
    '''run orbdif for project of 15 days earlier'''
    t=t-control+1

    logger.info(f"Begin orbdif of {t.year()} {t.doy()}......")
    config_file=f"{dir['sys']}/pod_config_cs.ini"
    cf=data_config(config_file)
    command=cmd(config_file)
    pod=gnss_pod(t,cf,command,dir,info,'tool')

    if os.path.exists(pod.work_dir):
        os.chdir(pod.work_dir)
        pod.dif_orb(4)

def copy_product(t,pod_type,control=16):   
    '''copy orb product'''
    t_pre=t-control+1

    pdu_dir=f"{dir['pdu']}/{t.year():04}{t.doy():03}"
    src_dir=f"{dir['project']}/{t.year():04}{t.doy():03}/backup"
    pdu_dir2=f"{dir['pdu']}/{t_pre.year():04}{t_pre.doy():03}"
    src_dir2=f"{dir['project']}/{t_pre.year():04}{t_pre.doy():03}/backup"

    if not os.path.exists(pdu_dir):
        os.makedirs(pdu_dir)
    if not os.path.exists(pdu_dir2):
        os.makedirs(pdu_dir2)
    
    if os.path.exists(src_dir):
        copyfile(f"{src_dir[:-7]}/slr_{t.year():04}{t.doy():03}",f"{pdu_dir}/slr_{t.year():04}{t.doy():03}")
        copyfile(f"{src_dir[:-7]}/GRT0MGXRAP_{t.year():04}{t.doy():03}0000_01D_05M_ORB.SP3",f"{pdu_dir}/GRT0MGXRAP_{t.year():04}{t.doy():03}0000_01D_05M_ORB.SP3")
        if pod_type == 'tool':
            copyfile(f"{src_dir}/orbdif_wum",f"{pdu_dir}/orbdif_wum")
            copyfile(f"{src_dir}/orbdif_gbm",f"{pdu_dir}/orbdif_gbm")
            copyfile(f"{src_dir}/orbdif_cod",f"{pdu_dir}/orbdif_cod")
        else:
            copyfile(f"{src_dir2}/orbdif_wum",f"{pdu_dir2}/orbdif_wum")   
            copyfile(f"{src_dir2}/orbdif_gbm",f"{pdu_dir2}/orbdif_gbm")
            copyfile(f"{src_dir2}/orbdif_cod",f"{pdu_dir2}/orbdif_cod") 

def upload_test(year,doy):
    t=gnss_time(year,doy)
    t_pre=t-16

    host = "172.18.120.0"
    username = "zhenghongjie"
    password = "zhenghongjie"
    pdu=[]
    slr=[]
    overlap=[]

    pdu_dir=f"{dir['pdu']}/{t.year():04}{t.doy():03}"
    pdu_dir2=f"{dir['pdu']}/{t_pre.year():04}{t_pre.doy():03}"
    dst_dir=f"http://172.18.120.0/products/download/directory/products/gnss_orbit/rapid/{t.gwk()}"

    pdu.append(f"{pdu_dir}/GRT0MGXRAP_{t.year():04}{t.doy():03}0000_01D_05M_ORB.SP3")
    slr.append(f"{pdu_dir}/slr_{t.year():04}{t.doy():03}")
    overlap.append(f"{pdu_dir}/orbdif_cod")
    overlap.append(f"{pdu_dir}/orbdif_wum")
    overlap.append(f"{pdu_dir}/orbdif_gbm")
    overlap.append(f"{pdu_dir2}/orbdif_wum")
    overlap.append(f"{pdu_dir2}/orbdif_cod")
    overlap.append(f"{pdu_dir2}/orbdif_gbm")

    upload(pdu,host,username,password,dst_dir)

if __name__ == "__main__":
    pass



