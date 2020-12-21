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
from utils.file_operation import copyfile,create_dir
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

    brief_formatter = logging.Formatter(fmt="%(asctime)s -- [%(levelname)s] -- %(message)s")
    simple_formatter = logging.Formatter(fmt="%(asctime)s -- %(name)s -- [%(levelname)s] - %(message)s")
    detail_formatter = logging.Formatter(fmt="%(asctime)s -- %(levelname)s -- [%(name)s -%(filename)s - %(lineno)d - %(funcName)s] %(message)s")

    debugfile_handler = logging.FileHandler(log_file+"_debug",mode="w")
    debugfile_handler.setLevel(logging.DEBUG)
    debugfile_handler.setFormatter(detail_formatter)

    infofile_handler = logging.FileHandler(log_file+"_info",mode="w")
    infofile_handler.setLevel(logging.INFO)
    infofile_handler.setFormatter(brief_formatter)

    errorfile_handler = logging.FileHandler(log_file+"_error",mode="w")
    errorfile_handler.setLevel(logging.ERROR)
    errorfile_handler.setFormatter(detail_formatter)
 
    stream_handler = logging.StreamHandler()
    stream_handler.setLevel(logging.INFO)
    stream_handler.setFormatter(brief_formatter)

    main_logger.addHandler(debugfile_handler)
    main_logger.addHandler(infofile_handler)
    main_logger.addHandler(errorfile_handler)
    main_logger.addHandler(stream_handler)

def clear_work_data(work_dir,removeall=False):
    if removeall:
        logger.info("Clear the work_dir......")
        if os.path.exists(work_dir):
            os.system(f"rm -rf {work_dir}/* ")
        return
    
def pod_tool(year,doy_beg,count,pod_type,config_file,is_preare=False):
    if not os.path.exists(config_file):
        logger.error(f"missing configure file:{config_file}",)
        exit(1)

    t_beg=gnss_time(year,doy_beg)
    config=data_config(config_file)
    command=cmd()

    time_start=time.time()
    for i in range (count):
        t=t_beg+i;
        #download_main(t.year(),t.doy(),pod_type,config)
        set_pod_log(t)
        logger.info(f"Processing the {i+1}st day, {t.str_year()} {t.str_doy()}......")

        pod = gnss_pod(t,config,command,dir,info,pod_type)
        clear_work_data(pod.work_dir,True)

        '''new version process '''
        pod.pod_download()
        pod.pod_prepare()
        if is_preare:
            continue
        pod.pod_main()  
        #pod.pod_prepare_tmp()
        continue

        '''trimcor obs files'''
        trimcor_multi(t.year(),t.doy())
        tb_main(t.year(),t.doy(),pod_type,f'{pod.work_dir}/turboedit12.xml')
        os.chdir(pod.work_dir)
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
        
        run_compare(t,'orb')
        run_compare(t,'clk')
        upload_main(t)
        
    time_finish=time.time()
    time_process=time_finish-time_start
    logger.info(f"Pod process finished, processing uesd {time_process:.3f}s.")
    

def run_compare(t,prod_type):
    '''run orbdif of 15 days earlier'''    
    '''run clkdif of 2 days eralier'''

    if prod_type == 'orb':
        control = 16
    elif prod_type == 'clk':
        control = 3
    
    t = t - control + 1

    logger.info(f"Begin {prod_type}dif of {t.year()} {t.doy()}......")
    config_file = f"{dir['sys']}/pod_config_cs.ini"
    cf = data_config(config_file)
    command = cmd(config_file)
    pod = gnss_pod(t,cf,command,dir,info,'tool')

    if os.path.exists(pod.work_dir):
        os.chdir(pod.work_dir)
        if prod_type == 'orb':
            pod.dif_orb()
        elif prod_type == 'clk':
            pod.dif_clk()
    else:
        logger.inf(f"No project of {t.year()} {t.doy()}!")

def upload_main(t):
    host = "172.18.120.0"
    username = "zhenghongjie"
    password = "zhenghongjie"
    
    pdu = []
    slr = []
    overlap_code = []
    overlap_gfz = []
    overlap_wum = []
    
    pdu_dir = f"{dir['pdu']}/{t.year():04}/{t.doy():03}"
    os.chdir(pdu_dir)

    ### upload orb and clk
    pdu.append(f"GRT0MGXRAP_{t.year():04}{t.doy():03}0000_01D_05M_ORB.SP3.gz")
    pdu.append(f"GRT0MGXRAP_{t.year():04}{t.doy():03}0000_01D_05M_CLK.CLK.gz")
    ### zip orb and sp3 files
    os.system(f"zip GRT0MGXRAP_{t.year():04}{t.doy():03}0000_01D_05M_ORB.SP3.gz GRT0MGXRAP_{t.year():04}{t.doy():03}0000_01D_05M_ORB.SP3")
    os.system(f"zip GRT0MGXRAP_{t.year():04}{t.doy():03}0000_01D_05M_CLK.CLK.gz GRT0MGXRAP_{t.year():04}{t.doy():03}0000_01D_05M_CLK.CLK")
    dst_dir = f"/data/iGMAS/gnss_product/products/gnss_orbit/rapid/{t.gwk()}"
    upload(pdu,host,username,password,dst_dir)
    logger.info(f"Upload orb and clk of {t.year()}-{t.doy()} finished!")

    ### upload slr
    slr.append(f"slr_{t.year():04}{t.doy():03}")
    dst_dir = "/data/iGMAS/gnss_product/orb_rapid/quality/slr"
    upload(slr,host,username,password,dst_dir)
    logger.info(f"Upload slr of {t.year()}-{t.doy()} finished!")

    t_pre = t - 16 + 1
    pdu_dir_pre = f"{dir['pdu']}/{t_pre.year():04}/{t_pre.doy():03}"
    os.chdir(pdu_dir_pre)

    ### upload orbdif files of 16 days earlier
    overlap = ["orbdif_cod","orbdif_gbm","orbdif_wum"]
    ACs = ['code','gfz','wum']
    dif = [f"orbcpr_{t_pre.year():04}{t_pre.doy():03}_fixg"]

    for i in range(len(ACs)):
        dst_dir = f'/data/iGMAS/gnss_product/orb_rapid/quality/{ACs[i]}'
        os.system(f"cp {overlap[i]} {dif[0]}")
        upload(dif,host,username,password,dst_dir) 
        if os.path.exists(dif[0]):
            os.remove(dif[0])
    logger.info(f"Upload orbdif of {t_pre.year()}-{t_pre.doy()} finished!")

if __name__ == "__main__":
    pass



