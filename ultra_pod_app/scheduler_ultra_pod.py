#-*- coding-f:utf-8 -*-

import os
import time
import logging
import time
import configparser
from ultra_pod_app.prepare_data import utc_time
from utils.gnss_time import gnss_time
from ultra_pod_app.ultra_pod import gnss_igu
from ultra_pod_app.ultra_pod_config import igu_config
from ultra_pod_app.ultra_pod_tool import igu_main
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.jobstores.memory import MemoryJobStore
from apscheduler.executors.pool import ProcessPoolExecutor
from apscheduler.events import EVENT_JOB_ERROR

logger = logging.getLogger("main.pod_process")

def clear_cache(control=25):
    #delete project of 25 days earlier
    igu_cf=igu_config()
    data,proj,config=igu_cf.read_config()
    project=proj['pro_dir']
    strr=' -exec rm -rf {} \;'
    os.system(f"find {project} -maxdepth 1 -type d -mtime +{control}  -name '*'  {strr}")

def copy_overlap(control=16):
    gmt = time.gmtime()
    t=gnss_time(gmt.tm_year,gmt.tm_yday)-control+1
    hour=int(gmt.tm_hour/2)*2
    utc_pre=(t,hour)
    sat_list=['GC','GE','GR']
    for satsys in sat_list:
        igu=gnss_igu(utc_pre,satsys)
        if os.path.exists(igu.work_dir):
            logger.info(f"Run scheduler: orbdif of {utc_pre.t.year()} {utc_pre.t.doy()} {utc_pre.hour}......")
            igu.overlap(4)
        else:
            logger.info(f"Run scheduler: no overlap file of {utc_pre.t.year()} {utc_pre.t.doy()} {utc_pre.hour}!")

def ultra_pod_scheduler():
    igu_main()
    #copy_overlap()
    clear_cache()

def error_listener(event):
    if (event.exception):
        logger.error("Ultra-pod Error! Please Check!")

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
    scheduler.add_job(ultra_pod_scheduler,'interval', id='ultra_pod_scheduler',start_date='2020-10-16 10:35:00',hours=2,max_instances=3)
    #scheduler.add_job(ultra_pod_scheduler,'interval', id='ultra_pod_scheduler',hours=2)
    try:
        scheduler.add_listener(error_listener,EVENT_JOB_ERROR)
        scheduler.start()
    except KeyboardInterrupt:
        print("KeyboardInterrupt!!Error!!!")
        exit()

if __name__ == "__main__":
    pass
