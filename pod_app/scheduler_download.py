#-*- coding-f:utf-8 -*-

import os
import time
import logging
import time
import configparser
from utils.gnss_time import gnss_time
from utils.config import data_config
from pod_app.pod import gnss_pod,read_config
from pod_app.cmd_great import cmd
from pod_app.panda_log import panda_tb
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.jobstores.memory import MemoryJobStore
from apscheduler.executors.pool import ProcessPoolExecutor
from apscheduler.events import EVENT_JOB_ERROR

logging.basicConfig(level=logging.INFO)

def run_download():
    fname='/home/qywang3/project/iGMAS/pod_sysdata/download_cs.ini'
    if not os.path.exists(fname):
        logging.error("Don't give " + fname)
        exit(1)

    gmt = time.gmtime()
    control=1
    t=gnss_time(gmt.tm_year,gmt.tm_yday-control)

    logging.info(f"Begin download data of {t.year()} {t.month()} {t.day()}")

    t_pre=t-1
    t_premon=t-31
    t_preweek=t-7

    conf=configparser.ConfigParser()
    conf.read(fname)

    conf.set("download_obs","time_beg",f"{t.year()} {t.doy()}")
    conf.set("download_obs","time_length","1")

    conf.set("download_nav","time_beg",f"{t_pre.year()} {t_pre.doy()}")
    conf.set("download_nav","time_length","2")

    conf.set("download_sp3","time_beg",f"{t_preweek.year()} {t_preweek.doy()}")
    conf.set("download_sp3","time_length","3")

    conf.set("download_snx","time_beg",f"{t_premon.year()} {t_premon.doy()}")
    conf.set("download_snx","time_length","1")

    conf.set("download_dcb","time_beg",f"{t_premon.year()} {t_premon.doy()}")
    conf.set("download_dcb","time_length","1")

    conf.write(open(fname, "w"))

    command="python /home/qywang3/workfs/iGMAS/Scripts/manage_download.py /home/qywang3/project/iGMAS/pod_sysdata/download_cs.ini"
    print (command)

    #os.system("ssh -tt xfe")
    #os.system("source /home/qywang3/project/iGMAS/Scripts/venv/bin/activate")
    os.system(command)
    #os.system("exit")
    logging.info("download finished")

def error_listener(event):
    if (event.exception):
        logging.error("Download Error! Please Check!")

## TODO:change MemoryJobStore to configJobStore
jobstores ={
    'default': MemoryJobStore()
}

## Here Use the Process not thread
excutors = {
    'default':ProcessPoolExecutor()
}

scheduler = BlockingScheduler(jobstores=jobstores,excutors=excutors)
scheduler.add_job(run_download,id='download_scheduler',trigger='cron',hour='20',minute='00',max_instances=3)

if __name__ == "__main__":
    #run_download()
    try:
        scheduler.add_listener(error_listener,EVENT_JOB_ERROR)
        scheduler.start()
    except KeyboardInterrupt:
        print("KeyboardInterrupt!!Error!!!")
        exit()