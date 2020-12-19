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
    '''delete project of 25 days earlier'''
    gmt = time.gmtime()
    temp = gnss_time(gmt.tm_year,gmt.tm_yday)
    t = temp - control
    project = f"{dir['project']}/{t.year():04}{t.doy():03}"
    os.system(f"rm -rf {project}")
    logger.info(f"clear cache of {project}!")

def run_pod_scheduler(config_file):
    gmt = time.gmtime()
    temp = gnss_time(gmt.tm_year,gmt.tm_yday)
    t = temp - 1

    pod_tool(t.year(),t.doy(),1,'scheduler',config_file)  
    clear_cache()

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

def scheduler_main(config_file):
    scheduler = BlockingScheduler(jobstores=jobstores,excutors=excutors)
    scheduler.add_job(run_pod_scheduler,args=[config_file,],id='pod_scheduler',trigger='cron',hour='13',minute='30',max_instances=3)
    try:
        scheduler.add_listener(error_listener,EVENT_JOB_ERROR)
        scheduler.start()
    except KeyboardInterrupt:
        print("KeyboardInterrupt!!Error!!!")
        exit()

if __name__ == "__main__":
    pass
