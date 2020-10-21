#-*- coding-f:utf-8 -*-

import os
import copy
import time
from datetime import timedelta,datetime
import logging
import logging.config
import traceback

from .upd_config import upd_config
from .upd_control import upd_ctl_pool
from utils.run import run
from utils.file_operation import create_dir
from utils.send_email import send_error_email,send_upd_report
from utils.gnss_time import gnss_time
from utils.transport import upload
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.jobstores.memory import MemoryJobStore
from apscheduler.executors.pool import ProcessPoolExecutor
from apscheduler.events import EVENT_JOB_ERROR

configfile_dir = "/home/iGMAS/config/"
scheduler_log_dir = "/home/iGMAS/log/upd_scheduler/"


def delete_old_project(upd_cfg,logger,days=5):
    os.chdir("/home/iGMAS/project/upd_scheduler/")
    orb_projects = [ f for f in os.listdir("./") if os.path.isdir(f) and f.find("upd")!=-1 ]
    for pro in orb_projects:
        change_t = datetime.fromtimestamp(os.path.getctime(pro))
        dt = datetime.now() - change_t 
        if dt.days > days:
            try:
                run(f"rm -rf {pro}",log_info=True)
            except RuntimeError as e:
                logger.error(f"Remove {pro} Fail!")
                continue
                

def run_upd(cfg,logger):
    try:
        #delete_old_project()
        gmt = time.gmtime()
        t = gnss_time(gmt.tm_year,gmt.tm_yday)
        t = t - 14
        #test
        #t = gnss_time(2019,205)
        cfg.project_info["time_beg"] = t.str_year() + " " + t.str_doy()
        t = cfg.time_beg()
        
        pool = upd_ctl_pool(cfg)
        pool.logger = logger
        pool.start()
        pool.merge_pdu()
        logger.info("begin Upload upd product")
        upload_upd(t,cfg,2)
        logger.info("Upload Finish!")
        #pool.send_report()

    except Exception as e:
        logger.error(str(e),exc_info=True,stack_info=True)
        raise e

def upload_upd(t,cfg,limit_day,limit_ctime=2):
    t0 = copy.deepcopy(t)
    for i in range(limit_day+2):
        t = t0-i
        if not os.path.exists(cfg.pdu_dir(t)):
            continue
        os.chdir(cfg.pdu_dir(t))
        update_files = [f for f in os.listdir("./") if os.path.isfile(f) and ("GREC" in f or "GEC" in  f) and (datetime.now() - datetime.fromtimestamp(os.path.getctime(f))).days <= limit_ctime]
        dst_dir=f"/data/iGMAS/gnss_product/upd/{t.str_year()}/{t.str_doy()}"
        upload(update_files,"172.18.120.0","zhenghongjie","zhenghongjie",dst_dir)


def error_listener(event):
    if (event.exception):
        send_error_email("UPD Error! Please Check!\n Error Info:"+str(event.exception))


## TODO:change MemoryJobStore to configJobStore
jobstores ={
    'default': MemoryJobStore()
}

## Here Use the Process not thread
excutors = {
    'default':ProcessPoolExecutor()
}


def scheduler_main():
    try:
        upd_configfile = f"{configfile_dir}/scheduler_upd.ini"
        cfg = upd_config(upd_configfile)

        ## Setting Logger
        logger = logging.getLogger("scheduler")
        logger.setLevel(logging.DEBUG)
        create_dir(scheduler_log_dir)
        fh = logging.FileHandler(f"{scheduler_log_dir}/scheduler_upd.log",mode="a")
        fh.setLevel(logging.INFO)
        fh.setFormatter(logging.Formatter(fmt="%(asctime)s - %(name)s - %(levelname)s %(message)s"))
        logger.addHandler(fh)
        # Setting apscheuler logger
        logging.getLogger("apscheduler").setLevel(logging.DEBUG)
        logging.getLogger("apscheduler").addHandler(fh)

        #Setting scheduler
        scheduler = BlockingScheduler(jobstores=jobstores,excutors=excutors)
        scheduler.add_job(run_upd,args=[cfg,logger],id='upd',trigger='cron',hour='12',minute='00')
        scheduler.add_job(delete_old_project,args=[cfg,5],id='clear_old_proj',trigger='cron',hour='10')
        scheduler.add_listener(error_listener,EVENT_JOB_ERROR)
        scheduler.start()
    except KeyboardInterrupt:
        print("KeyboardInterrupt!!Error!!!")
        exit()


def test_delete_old_pro():
    logging.basicConfig(level=logging.INFO)
    upd_configfile = f"{configfile_dir}/scheduler_upd.ini"
    cfg = upd_config(upd_configfile)
    logger = logging.getLogger("scheduler")
    delete_old_project(cfg,logger,days=10)


def test_scheduler_upd():
    logging.basicConfig(level=logging.INFO)
    upd_configfile = f"{configfile_dir}/scheduler_upd.ini"
    cfg = upd_config(upd_configfile)
    logger = logging.getLogger("scheduler")
    logger.setLevel(logging.INFO)
    run_upd(cfg,logger)
    


if __name__ == "__main__":
    #test_delete_old_pro()
    #test_scheduler_upd()
    #scheduler_main()
    logging.basicConfig(level=logging.INFO)
    upd_configfile = f"{configfile_dir}/scheduler_upd.ini"
    cfg = upd_config(upd_configfile)
    """
    gmt = time.gmtime()
    t = gnss_time(gmt.tm_year,gmt.tm_yday)
    t = t - 14
    cfg.project_info["time_beg"] = t.str_year() + " " + t.str_doy()
    """
    t = cfg.time_beg()
    upload_upd(gnss_time(2020,273),cfg,1,30)
    pass

