#-*- coding-f:utf-8 -*-

import os
import time
import logging
from utils.gnss_time import gnss_time
from leo_app.leo_tool import leo_tool
from leo_app.leo_config import leo_config
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.jobstores.memory import MemoryJobStore
from apscheduler.executors.pool import ProcessPoolExecutor
from apscheduler.events import EVENT_JOB_ERROR

def clear_cache(t,cfname,control=16):
    '''
    1. delete data of 15 days earlier
    2. delete project of 15 days earlier
    '''
    gnsst = t - control + 1
    config = leo_config(cfname,'')

    strr=' -exec rm -rf {} \;'
    os.system(f"find {config.tmp_save_dir()} -maxdepth 1 -type f -mtime +{control} -name '*' {strr}")
    os.system(f"find {config.work_dir(gnsst)} -maxdepth 1 -type d -mtime +{control}  -name '*'  {strr}")

def run_scheduler():
    '''
    run 30 days before
    clear cache
    '''
    control = 31
    cfname = '/home/iGMAS/leo_sysdata/leo_config_cs.ini'
    gmt = time.gmtime()
    temp = gnss_time(gmt.tm_year,gmt.tm_yday)
    t = temp - control + 1
    leo_tool(t.year(),t.doy(),1,cfname)
    clear_cache(temp,cfname)
    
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
    scheduler = BlockingScheduler(jobstores=jobstores,excutors=excutors)
    scheduler.add_job(run_scheduler,id='leo_scheduler',trigger='cron',hour='14',minute='30',max_instances=3)
    try:
        scheduler.add_listener(error_listener,EVENT_JOB_ERROR)
        scheduler.start()
    except KeyboardInterrupt:
        print("KeyboardInterrupt!!Error!!!")
        exit()

if __name__ == "__main__":
    pass
