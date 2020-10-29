#-*- coding:utf-8 -*-


import os
import copy
import time
from datetime import timedelta,datetime
import logging
import logging.config
import traceback

from utils.run import run
from utils.file_operation import create_dir
from utils.send_email import send_error_email,send_upd_report
from utils.gnss_time import gnss_time
from utils.transport import upload
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.jobstores.memory import MemoryJobStore
from apscheduler.executors.pool import ProcessPoolExecutor
from apscheduler.events import EVENT_JOB_ERROR

from osb_app.osb_main import osb_daily,download_ion_daily

def error_listener(event):
    if (event.exception):
        send_error_email("OSB Error! Please Check!\n Error Info:"+str(event.exception))

jobstores ={
    'default': MemoryJobStore()
}

## Here Use the Process not thread
excutors = {
    'default':ProcessPoolExecutor()
}


def scheduler_main():        
    scheduler_log_dir = "/home/iGMAS/log/osb"
    ## Setting Logger
    logger = logging.getLogger("scheduler")
    logger.setLevel(logging.DEBUG)
    create_dir(scheduler_log_dir)
    fh = logging.FileHandler(f"{scheduler_log_dir}/scheduler_osb.log",mode="a")
    fh.setLevel(logging.INFO)
    fh.setFormatter(logging.Formatter(fmt="%(asctime)s - %(name)s - %(levelname)s %(message)s"))
    logger.addHandler(fh)
    # Setting apscheuler logger
    logging.getLogger("apscheduler").setLevel(logging.DEBUG)
    logging.getLogger("apscheduler").addHandler(fh)

    logging.getLogger("main").setLevel(logging.INFO)
    logging.getLogger("main").addHandler(fh)

    #Setting scheduler
    scheduler = BlockingScheduler(jobstores=jobstores,excutors=excutors)
    scheduler.add_job(osb_daily,id='osb',trigger='cron',hour='18',minute='00')
    scheduler.add_job(download_ion_daily,id='download_ion',trigger='cron',hour='8',minute='00')
    scheduler.add_listener(error_listener,EVENT_JOB_ERROR)
    scheduler.start()


if __name__ == "__main__":
    pass
