#-*- coding-f:utf-8 -*-

import os
import time
import logging
from utils.gnss_time import gnss_time
from utils.file_operation import create_dir
from leo_app.leo_tool import leo_tool
from leo_app.leo_config import read_config
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.jobstores.memory import MemoryJobStore
from apscheduler.executors.pool import ProcessPoolExecutor
from apscheduler.events import EVENT_JOB_ERROR
from leo_app.upload_test import upload_main

cf='/home/iGMAS/Scripts/templates/leo_sysdata/leo_config_cs.ini'

def clear_cache(control=15):
    t=gnss_time(2020,1)
    info=read_config(cf,t)
    project=info['project']
    data=info['tmp_save_dir']

    #delete data of 15 days earlier
    strr=' -exec rm -rf {} \;'
    os.system(f"find {data} -maxdepth 1 -type f -mtime +{control} -name '*' {strr}")
    #delete project of 15 days earlier
    os.system(f"find {project} -maxdepth 1 -type d -mtime +{control}  -name '*'  {strr}")

def run_scheduler(control=30):
    gmt = time.gmtime()
    temp = gnss_time(gmt.tm_year,gmt.tm_yday)
    t = temp-control
    try:
        os.system(f"csh /home/iGMAS/Scripts/leo_app/scripts/sh_30h_great {t.year()} {t.doy()-1} 21 1 swaa 108000")
    except:
        print("swarm-a error")
    try:
        os.system(f"csh /home/iGMAS/Scripts/leo_app/scripts/sh_30h_great {t.year()} {t.doy()-1} 21 1 swab 108000")
    except:
        print("swarm-b error")
    try:
        os.system(f"csh /home/iGMAS/Scripts/leo_app/scripts/sh_30h_great {t.year()} {t.doy()-1} 21 1 swac 108000")
    except:
        print("swarm-c error")
    try:
        os.system(f"csh /home/iGMAS/Scripts/leo_app/scripts/sh_30h_great {t.year()} {t.doy()-1} 21 1 grac 108000")
    except:
        print("grace-c error")
    try:
        os.system(f"csh /home/iGMAS/Scripts/leo_app/scripts/sh_30h_great {t.year()} {t.doy()-1} 21 1 grad 108000")
    except:
        print("grace-d error")
    # leo_tool(2020,162,30)
    clear_cache()

def error_listener(event):
    if (event.exception):
        logging.error("LEO Error! Please Check!")

## TODO:change MemoryJobStore to configJobStore
jobstores ={
    'default': MemoryJobStore()
}

## Here Use the Process not thread
excutors = {
    'default':ProcessPoolExecutor()
}

def scheduler_main():
    ## Setting Logger
    logger = logging.getLogger("scheduler")
    logger.setLevel(logging.DEBUG)
    fh = logging.FileHandler(f"/home/iGMAS/log/leo/scheduler_leo.log",mode="a")
    fh.setLevel(logging.INFO)
    fh.setFormatter(logging.Formatter(fmt="%(asctime)s - %(name)s - %(levelname)s %(message)s"))
    logger.addHandler(fh)
    # Setting apscheuler logger
    logging.getLogger("apscheduler").setLevel(logging.DEBUG)
    logging.getLogger("apscheduler").addHandler(fh)


    scheduler = BlockingScheduler(jobstores=jobstores,excutors=excutors)
    scheduler.add_job(run_scheduler,id='leopod_scheduler',trigger='cron',hour='6',minute='20',max_instances=3)
    try:
        scheduler.add_listener(error_listener,EVENT_JOB_ERROR)
        scheduler.start()
    except KeyboardInterrupt:
        print("KeyboardInterrupt!!Error!!!")
        exit()

if __name__ == "__main__":
    pass
