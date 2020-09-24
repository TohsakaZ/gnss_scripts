#-*- coding-f:utf-8 -*-

import time
from datetime import datetime
from datetime import timedelta
import logging
import logging.config
from utils import *
from config import gnss_config
from pod import rapid_pod_main
from send_email import send_error_email 
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.jobstores.memory import MemoryJobStore
from apscheduler.executors.pool import ProcessPoolExecutor
from apscheduler.events import EVENT_JOB_ERROR

log_configfile = "/home/zhenghongjie/iGMAS/Scripts/scheduler_pod_log.ini"
gnss_configfile = "/home/zhenghongjie/iGMAS/Scripts/rapid_pod_data.ini"
gnsslog_configfile = "/home/zhenghongjie/iGMAS/Scripts/rapid_pod_log.ini"
logging.config.fileConfig(log_configfile)
logger = logging.getLogger("main")

def delete_old_project(days=3):

    os.chdir("/home/zhenghongjie/iGMAS/project")
    orb_projects = [ f for f in os.listdir("./") if os.path.isdir(f) and f.find("pod_3d_daily")!=-1 ]
    for pro in orb_projects:
        change_t = datetime.fromtimestamp(os.path.getctime(pro))
        dt = datetime.now() - change_t 
        if dt.days > days:
            run(f"rm -rf {pro}")
    os.chdir("/home/zhenghongjie/iGMAS/log")
    orb_logs = [ f for f in os.listdir("./") if os.path.isfile(f) and f.find("rapid_pod_daily") !=-1 ]
    for logf in orb_logs:
        change_t = datetime.fromtimestamp(os.path.getctime(logf))
        dt = datetime.now() - change_t
        if dt.days > days:
            run(f"rm -f {logf}")

def upload_yuanyongqiang_prod(limit_day=10):
    src_dir = "/home/yuanyongqiang/projects/orb_igr/quality"
    dst_dir = "/data/iGMAS/gnss_product/orb_3d/quality"

    os.chdir(src_dir)
    prd_dir = [ d for d in os.listdir("./") if os.path.isdir(d)]
    for prd in prd_dir:
        os.chdir(src_dir+"/"+prd)
        update_files = [ f for f in os.listdir("./") if os.path.isfile(f) and (datetime.now() - datetime.fromtimestamp(os.path.getctime(f))).days <= limit_day]
        upload(update_files,"172.16.2.2","zhenghongjie","zhenghongjie",dst_dir+"/"+prd)
    

def upload_orb_quality_file(t):

    os.chdir("/home/zhenghongjie/iGMAS/gnss_product/orb_3d/quality")
    overlap_1day = f"overlap_{t.yeardoy}_1days_fixg"
    overlap_2day = f"overlap_{t.yeardoy}_2days_fixg"
    slr = f"slr_{t.yeardoy}"
    upload([overlap_1day,overlap_2day,slr],"172.16.2.2","zhenghongjie","zhenghongjie","/data/iGMAS/gnss_product/orb_3d/quality/")

def run_pod():
    delete_old_project(days=3)
    gmt = time.gmtime()
    time_length = 1 
    t = GNSS_time()
    #t.set_ydoy(gmt.tm_year,gmt.tm_yday-3)
    t.set_ydoy(gmt.tm_year,gmt.tm_yday-time_length)
    #rapid_pod_main(t,gnss_configfile,time_args=3,satsys="GCERJ")    
    os.system(f"sed -i 's/pod_3d_daily.*$/pod_3d_daily_{t.yeardoy}/' {gnss_configfile}")
    os.system(f"sed -i 's/rapid_pod_daily.*\.log/rapid_pod_daily_{t.yeardoy}\.log/' {gnsslog_configfile}")
    logger.info(f"pod command is python3 /home/zhenghongjie/iGMAS/Scripts/main.py -g {gnss_configfile} -l {gnsslog_configfile} --year {t.year} --doy {t.doy} --time_args {time_length} --satsys GCREJ")
    #os.system(f"python3 /home/zhenghongjie/iGMAS/Scripts/main.py -g {gnss_configfile} -l {gnsslog_configfile} --year {t.year} --doy {t.doy} --time_args 3 --satsys GCREJ")
    os.system(f"python3 /home/zhenghongjie/iGMAS/Scripts/main.py -g {gnss_configfile} -l {gnsslog_configfile} --year {t.year} --doy {t.doy} --time_args {time_length} --satsys GCREJ")
    upload_orb_quality_file(t)


def error_listener(event):
    if (event.exception):
        send_error_email("Pod Error! Please Check!")


## TODO:change MemoryJobStore to configJobStore
jobstores ={
    'default': MemoryJobStore()
}

## Here Use the Process not thread
excutors = {
    'default':ProcessPoolExecutor()
}

scheduler = BlockingScheduler(jobstores=jobstores,excutors=excutors)
scheduler.add_job(run_pod,id='rapid_pod',trigger='cron',hour='20',minute='00',max_instances=3)
scheduler.add_job(upload_yuanyongqiang_prod,id='updload_new',trigger='cron',hour='03,12,20',minute='00')


if __name__ == "__main__":
    try:
        scheduler._logger = logger
        scheduler.add_listener(error_listener,EVENT_JOB_ERROR)
        scheduler.start()
    except KeyboardInterrupt:
        print("KeyboardInterrupt!!Error!!!")
        exit()


