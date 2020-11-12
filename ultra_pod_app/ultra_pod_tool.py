#-*- coding-f:utf-8 -*-

import os
import time
import logging
import concurrent.futures
from concurrent.futures import ProcessPoolExecutor,wait,ALL_COMPLETED
from utils.gnss_time import gnss_time
from utils.file_operation import removefile
from ultra_pod_app.ultra_pod_config import igu_config
from ultra_pod_app.ultra_pod import gnss_igu
from ultra_pod_app.tb_log import tb_main
from ultra_pod_app.prepare_data import utc_time,prepare_navobs

logger = logging.getLogger("main.ultra_pod_process")

def set_pod_log(utc,jour_dir,satsys):
    if not os.path.exists(jour_dir):
        os.makedirs(jour_dir)

    log_file = f"{jour_dir}/ultrapod_{utc.t.year():04}{utc.t.doy():03}_{utc.hour:02}_{satsys}.log"
    main_logger = logging.getLogger("main")
    main_logger.setLevel(logging.DEBUG)
    main_logger.handlers.clear()

    brief_formatter = logging.Formatter(fmt="%(asctime)s %(levelname)8s %(message)s")
    simple_formatter = logging.Formatter(fmt="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
    detail_formatter = logging.Formatter(fmt="%(asctime)s - %(levelname)7s [%(name)s -%(filename)s - %(lineno)d - %(funcName)s] %(message)s")

    debugfile_handler = logging.FileHandler(log_file+"_debug",mode="w")
    debugfile_handler.setLevel(logging.DEBUG)
    debugfile_handler.setFormatter(detail_formatter)

    infofile_handler = logging.FileHandler(log_file+"_info",mode="w")
    infofile_handler.setLevel(logging.INFO)
    infofile_handler.setFormatter(brief_formatter)

    errorfile_handler = logging.FileHandler(log_file+"_error",mode="w")
    errorfile_handler.setLevel(logging.ERROR)
    errorfile_handler.setFormatter(detail_formatter)

    main_logger.addHandler(debugfile_handler)
    main_logger.addHandler(infofile_handler)
    main_logger.addHandler(errorfile_handler)

def clear_data(path):
    if os.path.exists(path):
        os.system(f"rm -rf {path}/* ")
        logger.info("Clear the work_dir......")

def igu_tool(utc,satsys):
    time_start=time.time()
    igu_cf=igu_config(utc)
    data,proj,config=igu_cf.read_config()
    set_pod_log(utc,proj['jour_dir'],satsys)
    logger.info(f"Process ultra pod of {satsys} for {utc.t.year():04} {utc.t.doy():03} {utc.hour}h......")

    igu=gnss_igu(utc,satsys)
    clear_data(igu.work_dir)
    os.chdir(igu.work_dir)
    igu.copy_file()
    igu.edit_all()
    igu.run_igu()
    
    time_end=time.time()
    dur=time_end-time_start
    logger.info(f"Ultra pod finished, processing during {dur}s!")

def clear_cache(utc,control=25):
    '''delete project of 25 days earlier'''
    igu_cf=igu_config(utc)
    data,proj,config=igu_cf.read_config()
    project=proj['pro_dir']
    strr=' -exec rm -rf {} \;'
    os.system(f"find {project} -maxdepth 1 -type d -mtime +{control}  -name '*'  {strr}")

def copy_overlap(utc,control=16):
    t=utc.t-control+1
    utc_pre=utc_time(t,utc.hour)
    igu=gnss_igu(utc_pre,'')

    try:
        igu.overlap(4)
    except:
        ogger.info(f"Run scheduler: orbdif of {utc_pre.t.year()} {utc_pre.t.doy()} {utc_pre.hour} finished!")
    else:
        logger.info(f"Run scheduler: no {igu.work_dir}!")

    #if os.path.exists(f"/home/iGMAS/project/pod_ultra/{utc_pre.t.year():04}{utc_pre.t.doy():03}/work{utc_pre.hour:02}"):
    #    igu=gnss_igu(utc_pre,'')
    #    logger.info(f"Run scheduler: orbdif of {utc_pre.t.year()} {utc_pre.t.doy()} {utc_pre.hour}......")
    #    igu.overlap(4)
    #else:
    #    logger.info(f"Run scheduler: no overlap file of {utc_pre.t.year()} {utc_pre.t.doy()} {utc_pre.hour}!")

def igu_main():
    #t = gnss_time(2020,313)
    #hour = 4
    #utc = utc_time(t,hour)
        
    utc=utc_time()
    prepare_navobs(utc)

    sat_list=['GC','GE','GR']
    max_thread=len(sat_list)
    
    with ProcessPoolExecutor(max_workers=3) as pool:    
        all_works=[pool.submit(igu_tool,utc,sat_list[i]) for i in range(max_thread)]
        normal_end = True
        for future in concurrent.futures.as_completed(all_works):
            try:
                res = future.result()
            except Exception as e:
                normal_end = False
                logger.exception("Great ultra-pod Thread Process fail! ")
    
    if  normal_end==False:
        raise RuntimeError("Some ultra-pod Thread Fail! Checkt the Log File!")
     
    igu=gnss_igu(utc,'')
    igu.generate_pdu()
    copy_overlap(utc)
    clear_cache(utc)
    logger.info("Generate product finished!")

if __name__ == "__main__":
    pass