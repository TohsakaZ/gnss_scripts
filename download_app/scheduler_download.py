#-*- coding-f:utf-8 -*-

import os
import time
import datetime
import logging
import logging.config
from .data import update_eop,update_eop_daily
from utils.run import run
from utils.gnss_time import gnss_time
from utils.config import data_config
from utils.file_operation import create_dir
from utils.gnss_file import dcb_file,slr_file,snx_file,sp3_file
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.jobstores.memory import MemoryJobStore
from apscheduler.executors.pool import ProcessPoolExecutor
from apscheduler.events import EVENT_JOB_ERROR

log_configfile = "/home/zhenghongjie/iGMAS/config/download_log.ini"
gnss_configfile = "/home/zhenghongjie/iGMAS/config/download_data.ini"

## TODO:complete send email to know
def error_listener(event):
    if (event.exception):
        print("send error email")


## TODO:change MemoryJobStore to configJobStore
jobstores ={
    'default': MemoryJobStore()
}

## Here Use the Process not thread
excutors = {
    'default':ProcessPoolExecutor()
}


def run_download_daily(cfg):
    """
    mainly update DCB SNX EOP SLR SP3(WHU GBM COD)
    """
    gmt = time.gmtime()
    t = gnss_time(gmt.tm_year,gmt.tm_yday-1)
    # update DCB file
    dcb_pre1 = dcb_file(t-30,cfg)
    dcb_pre2 = dcb_file(t-60,cfg)
    dcb_pre1.download()
    dcb_pre2.download()

    # update SNX file
    for i in range(1, 8):
        snx_pre = snx_file(t - 7 * i,cfg)
        snx_pre.download()

    t_pre = t-20
    whu_sp3 = sp3_file(t_pre,cfg,AC="wum",time_length=20)
    whu_sp3.download()
    gfz_sp3 = sp3_file(t_pre,cfg,AC="gbm",time_length=20)
    gfz_sp3.download()
    cod_sp3 = sp3_file(t_pre,cfg,AC="cod",time_length=20)
    cod_sp3.download()


    # update SLR file
    for i in range(2):
        slr = slr_file(t-i*30,cfg)
        slr.download(overwrite=True)

    # update EOP daily file
    update_eop_daily(t,cfg)

    # update EOP file
    if t.gwkd() == 0:
        update_eop(t,cfg)

def run_ftpdownload():
    ftpdownload_dir="/home/zhenghongjie/iGMAS/software/ftpdowns/bin"
    os.chdir(ftpdownload_dir)
    run("./FtpHourly > /home/zhenghongjie/iGMAS/log/pod_ultra_data.log 2>&1",timeout=20*60)
    #os.system("./FtpHourly > /home/zhenghongjie/iGMAS/log/pod_ultra_data.log 2>&1")
    ftpdir = "/home/zhenghongjie/iGMAS/Scripts/orb_igu"
    os.chdir(ftpdir)
    os.system("perl ./pod_ultra_data.pl")

def run_ftpdownload_daily():
    ftpdir = "/home/zhenghongjie/iGMAS/Scripts/orb_igr"
    os.chdir(ftpdir)
    os.system("perl ./pod_rapid_data.pl")


def scheduler_ftpdowns_daily():
    scheduler = BlockingScheduler(jobstores=jobstores,excutors=excutors)
    scheduler.add_job(run_ftpdownload_daily,id='ftpdownload_daily',trigger='cron',hour='6,8',max_instances=2)
    scheduler_log_dir = "/home/zhenghongjie/iGMAS/log/download/"
    create_dir(scheduler_log_dir)
    fh = logging.FileHandler(f"{scheduler_log_dir}/scheduler_ftpdowns_daily.log",mode="a")
    fh.setLevel(logging.INFO)
    fh.setFormatter(logging.Formatter(fmt="%(asctime)s - %(name)s - %(levelname)s %(message)s"))
    # Setting apscheuler logger
    logging.getLogger("apscheduler").setLevel(logging.DEBUG)
    logging.getLogger("apscheduler").addHandler(fh)
    scheduler.add_listener(error_listener,EVENT_JOB_ERROR)
    scheduler.start()

def scheduler_ftpdowns():
    
    scheduler = BlockingScheduler(jobstores=jobstores,excutors=excutors)
    scheduler.add_job(run_ftpdownload,id='ftpdownload',trigger='cron',minute='10,40',max_instances=2)
    scheduler_log_dir = "/home/zhenghongjie/iGMAS/log/download/"
    create_dir(scheduler_log_dir)
    fh = logging.FileHandler(f"{scheduler_log_dir}/scheduler_ftpdowns_hour.log",mode="a")
    fh.setLevel(logging.INFO)
    fh.setFormatter(logging.Formatter(fmt="%(asctime)s - %(name)s - %(levelname)s %(message)s"))
    # Setting apscheuler logger
    logging.getLogger("apscheduler").setLevel(logging.DEBUG)
    logging.getLogger("apscheduler").addHandler(fh)
    scheduler.add_listener(error_listener,EVENT_JOB_ERROR)
    scheduler.start()

def scheduler_update_daily(configfile):
    if not os.path.exists(configfile):
        print(f"{configfile} is not exist! Check file directory!!")
        exit(1)
    cfg = data_config(configfile)

    scheduler = BlockingScheduler(jobstores=jobstores,excutors=excutors)
    scheduler.add_job(run_download_daily,args=[cfg],id='update_daily',trigger='cron',hour="10")
    scheduler_log_dir = "/home/zhenghongjie/iGMAS/log/download/"
    create_dir(scheduler_log_dir)
    fh = logging.FileHandler(f"{scheduler_log_dir}/scheduler_daily.log",mode="a")
    fh.setLevel(logging.INFO)
    fh.setFormatter(logging.Formatter(fmt="%(asctime)s - %(name)s - %(levelname)s %(message)s"))
    # Setting apscheuler logger
    logging.getLogger("apscheduler").setLevel(logging.DEBUG)
    logging.getLogger("apscheduler").addHandler(fh)
    # Settging main logger
    logging.getLogger("main").setLevel(logging.DEBUG)
    logging.getLogger("main").addHandler(fh)
    scheduler.add_listener(error_listener,EVENT_JOB_ERROR)
    scheduler.start()


 
if __name__ == "__main__":
    #scheduler_ftpdowns()
    logging.basicConfig(level=logging.INFO)
    cfg = data_config("../config/scheduler_download.ini")
    run_ftpdownload()
    #run_download_daily(cfg)
    #scheduler_update_daily()
    #scheduler_ftpdowns_daily()

