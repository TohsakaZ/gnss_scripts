#-*- coding-f:utf-8 -*-

import os
import logging
import time
from utils.gnss_time import gnss_time
from utils.config import data_config
from pod_app.pod import gnss_pod,read_config
from pod_app.cmd_great import cmd
from pod_app.panda_log import panda_tb

logging.basicConfig(level=logging.INFO)

def pod_daily(year,doy_beg,count,pod_type):

    t=gnss_time(year,doy_beg)
    config_file='/home/qywang3/project/iGMAS/pod_sysdata/pod_config_cs.ini'
    dir,info=read_config(config_file)
    config=data_config(config_file)
    command=cmd(config_file)
    for i in range (count):
        time_start=time.time()
        logging.info(f"process the {i+1}st day")
        
        if i==0:
            t.add(0)
        else:
            t.add(1)

        pod=gnss_pod(t,config,command,dir,info,pod_type)
        
        #check if log exists
        if not os.path.exists(pod.log_dir):
            panda_tb(t.year(),t.doy(),count,pod_type)

        if not os.path.exists(pod.work_dir):
            os.mkdir(pod.work_dir)
        os.chdir(pod.work_dir)

        pod.clear_work_data(True)
        pod.prepare_data()

        pod.edit_all_xml()
        if pod.amb_mode=='0':
            pod.run_pod_float()
        else:
            pod.run_pod_fix()

    time_finish=time.time()
    time_process=time_finish-time_start
    print ("Processing uesd ",time_process,"s")

if __name__ == "__main__":
    #pod_daily(2018,8,1,'scheduler')
    pass



