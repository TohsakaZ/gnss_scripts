#-*- coding-f:utf-8 -*-

import os
import time
from datetime import datetime
import logging
import time
import configparser
from utils.run import run
from utils.gnss_time import gnss_time
from utils.config import data_config
from pod_app.pod import gnss_pod,read_config
from pod_app.cmd_great import cmd
from pod_app.panda_log import panda_tb
from pod_app.pod_daily import pod_daily
from pod_app.igu_pdu_cpr import igu_pdu_compare,igu_pdu_slr
from pod_app.igu_config import igu_config
from utils.file_operation import read_sitelist,create_dir
from utils.gnss_file import dcb_file,snx_file,slr_file,sp3_file,nav_file,obs_file
from utils.transport import upload
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.jobstores.memory import MemoryJobStore
from apscheduler.executors.pool import ProcessPoolExecutor
from apscheduler.events import EVENT_JOB_ERROR

logging.basicConfig(level=logging.INFO)

def run_download(time):
    fname='/home/qywang3/project/iGMAS/pod_sysdatadownload_cs.ini'
    if not os.path.exists(fname):
        logging.error("Don't give " + fname)
        exit(1)

    logging.info(f"Begin download data of {time.year()} {time.month()} {time.day()}")

    t_pre=time-1
    t_premon=time-40

    conf=configparser.ConfigParser()
    conf.read(fname)

    conf.set("download_obs","time_beg",f"{time.year()} {time.doy()}")
    conf.set("download_obs","time_length","1")

    conf.set("download_nav","time_beg",f"{t_pre.year()} {t_pre.doy()}")
    conf.set("download_nav","time_length","2")

    conf.set("download_sp3","time_beg",f"{t_pre.year()} {t_pre.doy()}")
    conf.set("download_sp3","time_length","2")

    conf.set("download_snx","time_beg",f"{t_premon.year()} {t_premon.doy()}")
    conf.set("download_snx","time_length","1")

    conf.set("download_dcb","time_beg",f"{t_premon.year()} {t_premon.doy()}")
    conf.set("download_dcb","time_length","1")

    conf.write(open(fname, "w"))

    command="python /home/qywang3/workfs/iGMAS/Scripts/manage_download.py /home/qywang3/project/iGMAS/pod_sysdata/download_cs.ini"
    print (command)

    #os.system("ssh xfe")
    #os.system("source /home/qywang3/project/iGMAS/Scripts/venv/bin/activate")
    #os.system(command)
    #os.system("exit")
    logging.info("download finished")

class check_file():
    def __init__(self,t,config):
        self.t=t
        self.t_pre=self.t-1
        self.t_premon=self.t-31
        self.config=config
        self.site_list=read_sitelist('/home/qywang3/project/iGMAS/pod_sysdata/site_list')

        self.gnss_files={"nav":"",
                         "nav_pre":"",
                         "sp3":"",
                         "sp3_pre":"",
                         "dcb":"",
                         "snx":"",
                         "obs":""}

        self.gnss_files['nav']=nav_file(self.t,self.config)
        self.gnss_files['nav_pre']=nav_file(self.t_pre,self.config)
        self.gnss_files['sp3']=sp3_file(self.t,self.config,'gbm',1)
        self.gnss_files['sp3_pre']=sp3_file(self.t_pre,self.config,'gbm',1)
        self.gnss_files['snx']=snx_file(self.t_premon,self.config)
        self.gnss_files['dcb']=dcb_file(self.t_premon,self.config)
        self.gnss_files['obs']=obs_file(self.t,self.site_list,self.config,1)

        self.nav_dir = config.nav_dir(self.t)
        self.nav_pre_dir = config.nav_dir(self.t_pre)
        self.dcb_dir = config.dcb_dir(self.t_premon)
        self.snx_dir = config.snx_dir(self.t_premon)
        self.obs_dir = config.obs_dir(self.t)
        self.sp3_dir = config.sp3_dir(self.t)
        self.sp3_pre_dir = config.sp3_dir(self.t_premon)
    
    def check_obs(self):
        count=0
        files = [f for f in os.listdir(self.obs_dir)]
        for f in files:
            if os.path.splitext(f)[1]==f'.{self.t.str_yr()}o':
                count+=1
        if count > 60 :
            logging.info("Enough obs files")
        else:
            logging.error("Not enough obs files")
            exit(1)

    def check_nav(self):
        nav=[]
        nav.append(self.nav_dir+'/'+self.gnss_files['nav'].src_files[2])
        nav.append(self.nav_pre_dir+'/'+self.gnss_files['nav_pre'].src_files[2])
        if os.path.exists(nav[0]) and os.path.exists(nav[1]):
            logging.info("nav and nav_pre exist")
        else:
            logging.error("lack nav file")
            exit(1)
    
    def check_sp3(self):
        sp3=[]
        sp3.append(self.sp3_dir+'/'+self.gnss_files['sp3'].src_files[0])
        sp3.append(self.sp3_pre_dir+'/'+self.gnss_files['sp3_pre'].src_files[0])
        if os.path.exists(sp3[0]) and os.path.exists(sp3[1]):
            logging.info("sp3 and sp3_pre exist")
        else:
            logging.error("lack sp3 file")
            exit(1)

    def check_dcb(self):
        dcb=[]
        dcb.append(self.dcb_dir+'/'+self.gnss_files['dcb'].src_files[0])
        dcb.append(self.dcb_dir+'/'+self.gnss_files['dcb'].src_files[1])
        dcb.append(self.dcb_dir+'/'+self.gnss_files['dcb'].src_files[2])
        if os.path.exists(dcb[0]) and os.path.exists(dcb[1]) and os.path.exists(dcb[2]):
            logging.info("dcb exists")
        else:
            logging.error("lack dcb file")
            exit(1)

    def check_snx(self):
        if os.path.exists(self.snx_dir+'/'+self.gnss_files['snx'].src_files[0]):
            logging.info("snx exists")
        else:
            logging.error("lack snx file")
            exit(1)

def run_check():
    gmt=time.gmtime()
    t=gnss_time(gmt.tm_year,gmt.tm_yday-1)
    
    logging.info(f"check {t.year()} {t.month()} {t.day()}")
    config=data_config('/home/qywang3/project/iGMAS/pod_sysdata/pod_config_cs.ini')
    
    check=check_file(t,config)
    check.check_obs()
    check.check_nav()
    check.check_dcb()
    check.check_snx()
    #check.check_sp3()

def run_tblog(time):
    logging.info(f"Begin tb of {time.year()} {time.month()} {time.day()}")
    command=f"srun -c 4 python /home/qywang3/workfs/iGMAS/Scripts/pod_app/panda_log.py {time.year()} {time.doy()} 1 scheduler"
    print (command)
    os.system(command)
    logging.info("tb finished")

def run_pod(time):
    logging.info(f"Begin process data of {time.year()} {time.month()} {time.day()}")
    pod_daily(time.year(),time.doy(),1,'scheduler')
    logging.info("pod finished")

def run_scheduler():
    gmt = time.gmtime()
    temp=gnss_time(gmt.tm_year,gmt.tm_yday)
    control=1
    t=temp-control
    #run_download(t)
    run_check()
    run_tblog(t)
    run_pod(t)
    run_compare()
    run_delete()

def run_compare():
    #run orbdif of 14 days before
    gmt = time.gmtime()
    temp=nss_time(gmt.tm_year,gmt.tm_yday)
    control=7
    t=temp-control

    logging.info(f"Begin orbdif of {t.year()} {t.doy()}")

    config_file='/home/qywang3/project/iGMAS/pod_sysdata/pod_config_cs.ini'
    dir,info=read_config(config_file)
    cf=data_config(config_file)
    command=cmd(config_file)

    pod=gnss_pod(time,cf,command,dir,info,'daily')
    os.chdir(pod.work_dir)
    
    pod.dif_orb()

def run_upload():
    pass

def copy_product():
    gmt = time.gmtime()
    temp=nss_time(gmt.tm_year,gmt.tm_yday)
    control=7
    t=temp-control
    pro_dir=f"/home/qywang3/project/iGMAS/gnss_product/pod/{t.year():04}{t.doy():03}"
    src_dir=f"/home/qywang3/project/iGMAS/project/{t.year():04}{t.doy():03}/backup"
    if os.path.exists(src_dir):
        os.system(f"cp -r {src_dir} {pro_dir}")

def run_delete():
    #delete projects of two weeks before
    gmt=time.gmtime()
    temp=gnss_time(gmt.tm_year,gmt.tm_yday)
    control=14
    t_2week=temp-control
    dir=f"/home/qywang3/project/iGMAS/project/{t_2week.year():04}{t_2week.doy():03}"
    if os.path.exists(dir):
        os.system(f"rm -r {dir}")
        logging.info(f"delete project: {t_2week.year():04}{t_2week.doy():03}")

def error_listener(event):
    if (event.exception):
        logging.error("Pod Error! Please Check!")

## TODO:change MemoryJobStore to configJobStore
jobstores ={
    'default': MemoryJobStore()
}

## Here Use the Process not thread
excutors = {
    'default':ProcessPoolExecutor()
}

def run_igu():
    gmt=time.gmtime()
    t=gnss_time(gmt.tm_year,gmt.tm_yday)
    os.chdir("/home/zhenghongjie/iGMAS/Scripts/orb_igu")
    os.system(f"perl ./pod_ultra_proc.pl > /home/zhenghongjie/iGMAS/log/orb_igu/pod_ultra_proc_{t.str_year()}{t.str_doy()}_{gmt.tm_hour}H.log")

def run_igr():
    gmt=time.gmtime()
    t=gnss_time(gmt.tm_year,gmt.tm_yday)
    os.chdir("/home/zhenghongjie/iGMAS/Scripts/orb_igr")
    os.system(f"perl ./pod_rapid_proc.pl  2>&1 > /home/zhenghongjie/iGMAS/log/orb_igr/pod_rapid_proc_{t.str_year()}{t.str_doy()}.log")
    #run("perl ./pod_ultra_proc.pl",log_info=True)

def compare_igu(cfg):
    gmt = time.gmtime()
    t0=gnss_time(gmt.tm_year,gmt.tm_yday)
    os.system("cp -r /home/zhenghongjie/iGMAS/gnss_data/SLR /home/zhenghongjie/iGMAS/project/")
    for i in range(1,20):
        t=t0-i
        igu_pdu_compare(t, cfg)
        igu_pdu_slr(t,cfg)

def upload_igu_product(cfg):
    gmt = time.gmtime()
    t0 = gnss_time(gmt.tm_year, gmt.tm_yday)

    for i in range(4):
        t = t0-i*7
        dst_dir = f"/data/iGMAS/gnss_product/orb_igu/{t.gwk()}"
        #upload product
        if not os.path.exists(cfg.pdu_dir(t)):
            continue
        os.chdir(cfg.pdu_dir(t))
        update_files = [f for f in os.listdir("./") if os.path.isfile(f) and (datetime.now() - datetime.fromtimestamp(os.path.getctime(f))).days <= 30]
        upload(update_files,"172.16.2.2","zhenghongjie","zhenghongjie",dst_dir)

        #upload quality
        if os.path.exists("./quality"):
            os.chdir("./quality")
            update_files = [f for f in os.listdir("./") if os.path.isfile(f) and (datetime.now() - datetime.fromtimestamp(os.path.getctime(f))).days <= 30]
            upload(update_files,"172.16.2.2","zhenghongjie","zhenghongjie",dst_dir+"/quality")

def scheduler_igu_upload():
    igu_config_dir = "/home/zhenghongjie/iGMAS/config/scheduler_igu.ini"
    scheduler = BlockingScheduler(jobstores=jobstores,excutors=excutors)
    scheduler.add_job(upload_igu_product,args=[igu_config(igu_config_dir)],id='scheduler_igu_upload',trigger='cron',minute="30",misfire_grace_time=120,max_instances=4)

    fh=logging.FileHandler("/home/zhenghongjie/iGMAS/log/orb_igu/scheduler_igu_upload.log",mode="a")
    fh.setLevel(logging.INFO)
    fh.setFormatter(logging.Formatter(fmt="%(asctime)s - %(name)s - %(levelname)s %(message)s"))
    # Setting apscheuler logger
    logging.getLogger("apscheduler").setLevel(logging.DEBUG)
    logging.getLogger("apscheduler").addHandler(fh)

    logging.getLogger("main").setLevel(logging.DEBUG)
    logging.getLogger("main").addHandler(fh)
 
    scheduler.add_listener(error_listener,EVENT_JOB_ERROR)
    scheduler.start()



def scheduler_igu_compare():
    igu_config_dir = "/home/zhenghongjie/iGMAS/config/scheduler_igu.ini"
    scheduler = BlockingScheduler(jobstores=jobstores,excutors=excutors)
    scheduler.add_job(compare_igu,args=[igu_config(igu_config_dir)],id='scheduler_igu_compare',trigger='cron',hour="15",minute="20")

    fh=logging.FileHandler("/home/zhenghongjie/iGMAS/log/orb_igu/scheduler_igu_cpr.log",mode="a")
    fh.setLevel(logging.INFO)
    fh.setFormatter(logging.Formatter(fmt="%(asctime)s - %(name)s - %(levelname)s %(message)s"))
    # Setting apscheuler logger
    logging.getLogger("apscheduler").setLevel(logging.DEBUG)
    logging.getLogger("apscheduler").addHandler(fh)

    logging.getLogger("main").setLevel(logging.DEBUG)
    logging.getLogger("main").addHandler(fh)
 
    scheduler.add_listener(error_listener,EVENT_JOB_ERROR)
    scheduler.start()

def scheduler_igu():
    scheduler = BlockingScheduler(jobstores=jobstores,excutors=excutors)
    hour_list = [ str(i) for i in range(24) if i % 2 ==0] 
    hour_list = ",".join(hour_list)
    scheduler.add_job(run_igu,id='scheduler_igu',trigger='cron',hour=hour_list,minute="25",max_instances=2)

    scheduler_log_dir = "/home/zhenghongjie/iGMAS/log/orb_igu"
    create_dir(scheduler_log_dir)
    fh = logging.FileHandler(f"{scheduler_log_dir}/scheduler_igu.log",mode="a")
    fh.setLevel(logging.INFO)
    fh.setFormatter(logging.Formatter(fmt="%(asctime)s - %(name)s - %(levelname)s %(message)s"))
    # Setting apscheuler logger
    logging.getLogger("apscheduler").setLevel(logging.DEBUG)
    logging.getLogger("apscheduler").addHandler(fh)
    # settting Main logger 
    logging.getLogger("main").setLevel(logging.DEBUG)
    logging.getLogger("main").addHandler(fh)
    scheduler.add_listener(error_listener,EVENT_JOB_ERROR)
    scheduler.start()
    
def scheduler_igr():
    scheduler = BlockingScheduler(jobstores=jobstores,excutors=excutors)
    scheduler.add_job(run_igr,id='scheduler_igr',trigger='cron',hour="12",max_instances=2)

    scheduler_log_dir = "/home/zhenghongjie/iGMAS/log/orb_igr"
    create_dir(scheduler_log_dir)
    fh = logging.FileHandler(f"{scheduler_log_dir}/scheduler_igr.log",mode="a")
    fh.setLevel(logging.INFO)
    fh.setFormatter(logging.Formatter(fmt="%(asctime)s - %(name)s - %(levelname)s %(message)s"))
    # Setting apscheuler logger
    logging.getLogger("apscheduler").setLevel(logging.DEBUG)
    logging.getLogger("apscheduler").addHandler(fh)
    # settting Main logger 
    logging.getLogger("main").setLevel(logging.DEBUG)
    logging.getLogger("main").addHandler(fh)
    scheduler.add_listener(error_listener,EVENT_JOB_ERROR)
    scheduler.start()



def scheduler_main():
    scheduler = BlockingScheduler(jobstores=jobstores,excutors=excutors)
    scheduler.add_job(run_scheduler,id='pod_scheduler',trigger='cron',hour='20',minute='15',max_instances=3)
    #scheduler.add_job(run_compare,id='orbdif',trigger='cron',hour='21',minute='40',max_instances=3)
    try:
        scheduler.add_listener(error_listener,EVENT_JOB_ERROR)
        scheduler.start()
    except KeyboardInterrupt:
        print("KeyboardInterrupt!!Error!!!")
        exit()

if __name__ == "__main__":
    #pass
    #scheduler_igu()
    #scheduler_igu_compare()
    #scheduler_igu_upload()
    igu_config_dir = "/home/zhenghongjie/iGMAS/config/scheduler_igu.ini"
    upload_igu_product(igu_config(igu_config_dir))
    #run_igu()
    #scheduler_igu()
    
