#-*- coding-f:utf-8 -*-

import os
import time
import datetime
import logging
import time
from ultra_pod_app.igu_tool import igu_main
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.jobstores.memory import MemoryJobStore
from apscheduler.executors.pool import ProcessPoolExecutor
from apscheduler.events import EVENT_JOB_ERROR

logger = logging.getLogger("main.igu_process")

def ultra_pod_scheduler():
    igu_main(2021,1,0,'/home/iGMAS/igu_sysdata/igu_config.ini','scheduler')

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
    #scheduler.add_job(ultra_pod_scheduler,'interval', id='ultra_pod_scheduler',start_date='2020-11-02 16:35:00',hours=2,max_instances=3)
    scheduler.add_job(ultra_pod_scheduler,'interval', id='ultra_pod_scheduler',hours=2,max_instances=4,next_run_time=datetime.datetime.now()+datetime.timedelta(hours = 0.1))
    try:
        scheduler.add_listener(error_listener,EVENT_JOB_ERROR)
        scheduler.start()
    except KeyboardInterrupt:
        print("KeyboardInterrupt!!Error!!!")
        exit()

if __name__ == "__main__":
    pass
