#-*- coding-f:utf-8 -*-

import os
import time
import logging
import concurrent.futures
from concurrent.futures import ProcessPoolExecutor,wait,ALL_COMPLETED
from utils.gnss_time import utc_time
from utils.file_operation import removefile,create_dir
from utils.transport import upload
from ultra_pod_app.igu_config import igu_config
from ultra_pod_app.igu_main import gnss_igu
from ultra_pod_app.igu_command import igu_cmd
from ultra_pod_app.igu_prepare import igu_prepare,set_pod_log

logger = logging.getLogger("main.igu_process")

def clear_data(path):
    if os.path.exists(path):
        os.system(f"rm -rf {path}/* ")
        logger.info(f"Clear the work_dir of {path}......")

def igu_tool(t,satsys,config,cmd):
    '''
    t: is utc_time
    satsys: GE/GC/GR
    '''
    time_start = time.time()
    igu = gnss_igu(t,satsys,config,cmd)

    log_file = f"{config.journal_dir(t)}/igu_{t.str_yeardoy()}_{t.str_hour()}_{satsys}.log"
    set_pod_log(log_file)
    logger.info(f"Process ultra pod of {satsys}......")
    
    #clear_data(igu.work_dir)
    igu.pod_prepare()
    igu.run_igu()
    
    time_end = time.time()
    dur = time_end-time_start
    logger.info(f"igu main process of {satsys} used {dur}s!")

def clear_cache(utc,config,control=25):
    '''delete project of 15 days earlier'''
    t = utc - control 
    path = config.work_dir(t)
    clear_data(path)
    logger.info(f"clear cache of {path}!")

def overlap(utc,config,cmd,control=16,igu_type='tool'):
    if igu_type == 'scheduler':
        t = utc - control + 1
    else:
        t = utc
    igu = gnss_igu(t,'',config,cmd)
    igu.orb_overlap()
    logger.info(f"Orbdif of {t.str_ymdh()}h finished!")    
    
def igu_main(year,doy,hour,cfname,igu_type='tool'):      
    if igu_type == 'tool' or igu_type == 'prepare':
        t = utc_time(year,doy,hour)
    else:
        year = time.gmtime().tm_year
        doy = time.gmtime().tm_yday
        hour = int(time.gmtime().tm_hour/2)*2
        t = utc_time(year,doy,hour) 
    
    logger.info(f'Ultra pod process for {t.str_ymdh()}h......')
    config = igu_config(cfname)
    cmd = igu_cmd(config.great_dir())

    '''for prepare'''
    create_dir(config.journal_dir(t))
    create_dir(config.pdu_dir(t))
    igu_prep = igu_prepare(t,config)
    igu_prep.prepare_navobs()
    
    if igu_type == 'prepare':
        pass
    else:
        sat_list = ['GC','GE','GR']
        max_thread = len(sat_list)

        with ProcessPoolExecutor(max_workers=max_thread) as pool:    
            all_works = [pool.submit(igu_tool,t,sat_list[i],config,cmd) for i in range(max_thread)]
            for future in concurrent.futures.as_completed(all_works):
                try:
                    res = future.result()
                except Exception as e:
                    normal_end = False
                    logger.exception("Great ultra-pod Thread Process fail! ")

        '''generate product'''
        igu = gnss_igu(t,'',config,cmd)
        igu.generate_pdu()
        logger.info("Generate product finished!")
        
        overlap(t,config,cmd)

        if igu_type == 'scheduler':
            upload_main(t,cfname)
            clear_cache(t,config)
    logger.info(f"igu main process of {igu_type} finished!")

def upload_main(t,cfname):
    host = "172.18.120.0"
    username = "zhenghongjie"
    password = "zhenghongjie"
    
    config = igu_config(cfname)
    pdu_dir = config.pdu_dir(t)
    os.chdir(pdu_dir)

    '''upload orb'''
    pdu = [f"GRT0MGXULA_{t.str_yeardoyhour()}00_01D_05M_ORB.SP3.gz"]
    os.system(f"zip GRT0MGXULA_{t.str_yeardoyhour()}00_01D_05M_ORB.SP3.gz GRT0MGXULA_{t.str_yeardoyhour()}00_01D_05M_ORB.SP3")
    dst_dir = f"/data/iGMAS/gnss_product/products/gnss_orbit/ultra/{t.gwk()}"
    #upload(pdu,host,username,password,dst_dir)
    logger.info(f"Upload orb of {t.str_ymdh()} finished!")

    '''upload slr'''
    slr = [f"slr_{t.str_yeardoy()}"]
    dst_dir = f'/data/iGMAS/gnss_product/orb_igu/{t.gwk()}/quality'
    if int(t.hour()) == 0: 
        #upload(slr,host,username,password,dst_dir)
        logger.info(f"Upload slr of {t.str_ymdh()} finished!")

    '''upload orbdif files of 16 days earlier'''
    t_pre = t - 16 + 1
    pdu_dir_pre  = config.pdu_dir(t_pre)
    dst_dir = f'/data/iGMAS/gnss_product/orb_igu/{t.gwk()}/quality'
    dif = [f"overlap_{t_pre.str_yeardoy()}_{t_pre.str_hour()}_observed",f"overlap_{t_pre.str_yeardoy()}_{t_pre.str_hour()}_predict"]
    if os.path.exists(pdu_dir_pre):
        os.chdir(pdu_dir_pre)
        for f in dif:
            #upload(dif,host,username,password,dst_dir) 
            pass
        logger.info(f"Upload orbdif of {t_pre.str_ymdh()} finished!")

if __name__ == "__main__":
    pass