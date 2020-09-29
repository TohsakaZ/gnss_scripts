#-*- coding-f:utf-8 -*-

import os
import time
import logging
import time
import configparser
from utils.gnss_time import gnss_time
from utils.config import data_config
from pod_app.pod import gnss_pod
from pod_app.pod_config import read_config
from pod_app.cmd_great import cmd
from pod_app.pod_tool import pod_tool
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.jobstores.memory import MemoryJobStore
from apscheduler.executors.pool import ProcessPoolExecutor
from apscheduler.events import EVENT_JOB_ERROR

logger = logging.getLogger("main.pod_process")

dir,info=read_config()

def clear_cache(control=25):
    project=dir['project']

    #delete project of 25 days earlier
    strr=' -exec rm -rf {} \;'
    os.system(f"find {project} -maxdepth 1 -type d -mtime +{control}  -name '*'  {strr}")

def run_pod_scheduler():
    gmt = time.gmtime()
    temp=gnss_time(gmt.tm_year,gmt.tm_yday)
    control=1
    t=temp-control

    pod_tool(t.year(),t.doy(),1,'scheduler')
    run_compare()
    
    clear_cache()

def run_compare(control=16):
    gmt = time.gmtime()
    temp=gnss_time(gmt.tm_year,gmt.tm_yday)
    t=temp-control+1

    logger.info(f"Begin orbdif of {(t+1).year()} {(t+1).doy()}......")
    config_file=f"{dir['sys']}/pod_config_cs.ini"
    cf=data_config(config_file)
    command=cmd(config_file)

    pod=gnss_pod(t,cf,command,dir,info,'tool')
    if os.path.exists(pod.work_dir):
        os.chdir(pod.work_dir)
        pod.dif_orb(4)

def error_listener(event):
    if (event.exception):
        logger.error("Pod Error! Please Check!")

## TODO:change MemoryJobStore to configJobStore
jobstores ={
    'default': MemoryJobStore()
}

## Here Use the Process not thread
excutors = {
    'default':ProcessPoolExecutor()
}

def scheduler_main():
    scheduler = BlockingScheduler(jobstores=jobstores,excutors=excutors)
    scheduler.add_job(run_pod_scheduler,id='pod_scheduler',trigger='cron',hour='13',minute='30',max_instances=3)
    try:
        scheduler.add_listener(error_listener,EVENT_JOB_ERROR)
        scheduler.start()
    except KeyboardInterrupt:
        print("KeyboardInterrupt!!Error!!!")
        exit()

if __name__ == "__main__":
    pass
