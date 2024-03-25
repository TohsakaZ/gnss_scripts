#-*- coding:utf-8 -*-

import os
import logging
from utils.run import run 
from utils.gnss_time import gnss_time
from pod_app import pod_xml,pod_config
from pod_app import pod_command

def orbdif(beg_day,work_dir,cfg):
    cnt_dir = os.getcwd()

    os.chdir(work_dir)

    os.system(f"cp {cfg.sys_dir()}/gns_pod.xml {work_dir}/orbdif.xml")
    
    pod_xml.edit_base_xml("orbdif.xml")
    
    for ac in ("cod",):

        pod_xml.edit_orbdif(beg_day,"orbdif.xml",ac,is_series=False)

        run(pod_command.cmd_general(f"great_orbdif","orbdif.xml"),log_info=True)

    os.chdir(cnt_dir)

if __name__=="__main__":

    logging.basicConfig(level=logging.INFO)

    sys = "G"

    "config"
    cfg = pod_config.podConfig(f"../config/pod_SRIF_{sys}_test.ini")
    pod_config.GlobalPodCfg=cfg

    "time"
    beg_day = gnss_time(2023,300)
    beg_day.set_hour(0)
   
    "define direcotry or filepath"
    #work_dir = f"/cache/zhenghongjie/project/pod_SRIF_{sys}_site125_thread16_ambALL_sampling300_solver_openblas/2023300_noise11_QcOpti3"
    work_dir = f"/home/zhenghongjie/work/project/pod_SRIF_{sys}_site125_thread8_ambALL_sampling300_solver_openblas/2023300_noise11_QcOpti3"

    "orbdif"
    orbdif(beg_day,work_dir,cfg)
