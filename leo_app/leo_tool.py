#-*- coding-f:utf-8 -*-

import os
import logging
from utils.gnss_time import gnss_time
from utils.gnss_file import leo_file
from leo_app.leo import leo_pod
from leo_app.leo_config import leo_config,set_leo_log
from leo_app.leo_cmd import leo_cmd
from leo_app.leo_download import prepare_main
import concurrent.futures
from concurrent.futures import ProcessPoolExecutor,wait,ALL_COMPLETED

logger = logging.getLogger("main")

def leo_main(t,cfname,sat,prepare=False): 
    '''
    1. prepare work project
    2. edit xml files
    3. run float or fix
    4. copy to pdu dir
    5. upload results
    '''
    
    config = leo_config(cfname,sat)
    set_leo_log(t,sat,config.journal_dir(t))
    logger.info(f"Process {t.str_ymd()} of {sat}......")
    cmd = leo_cmd(config.great_dir())
    leo = leo_pod(t,sat,config,cmd)
    if prepare:
        leo.prepare_data()
        leo.edit_all_xml()
        os.chdir(leo.work_dir)
    else:
        leo.run_pod_float()
        if config.ambmode:
            leo.run_pod_fix()
        leo.copy2pdu()
        leo.upload_main()

def leo_tool(year,doy,count,cfname):
    '''
    1. download files
    2. run
    '''
    sat_list = ['swaa','swab','swac','grac','grad']
    t = gnss_time(year,doy)
    
    ## for download
    prepare_main(t,cfname,3)

    max_thread = len(sat_list)
    with ProcessPoolExecutor(max_workers=max_thread) as pool:    
        all_works = [pool.submit(leo_main,t,cfname,sat_list[i],prepare) for i in range(max_thread)]
        for future in concurrent.futures.as_completed(all_works):
            try:
                res = future.result()
            except Exception as e:
                normal_end = False
                logger.exception("Great leo-pod Thread Process fail! ")

if __name__ == "__main__":
    pass