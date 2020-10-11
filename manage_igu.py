#-*- coding-f:utf-8 -*-

import os
import sys
import time
import argparse
from utils.gnss_time import gnss_time
from ultra_pod_app.ultra_pod_config import igu_config
from ultra_pod_app.ultra_pod import gnss_igu
from ultra_pod_app.ultra_pod_tool import igu_tool,igu_main
from ultra_pod_app.prepare_data import prepare_navobs,utc_time
from ultra_pod_app.tb_log import tb_main
from ultra_pod_app.scheduler_ultra_pod import scheduler_main
from utils.cp_unzip_nav import cp_unzip_nav
from utils.cp_convert_obs import cp_convert_obs,get_obsfile,unzip_cp_obs
        

class gnss_t():
    def __init__(self,gnss_time):
        self.year=gnss_time. year()
        self.doy=gnss_time.doy()
        self.yr=gnss_time.str_yr()

if __name__ == "__main__":
    #update_poleut1('/home/wangqingyun/workfs/igu_sysdata','/home/iGMAS/software/PANDA/bin_wjq',2020,'tool')
    #update_main('/home/wangqingyun/workfs/igu_sysdata','/home/iGMAS/software/PANDA/bin_wjq',2020,'tool')
    #merge_poleut1('/home/wangqingyun/workfs/igu_sysdata/poleut1','/home/wangqingyun/workfs/igu_sysdata/poleut11','/home/wangqingyun/workfs/igu_sysdata/poletu2')

    igu_main()
    #igu_cf=igu_config(utc)
    #data,proj,config=igu_cf.read_config()
    #print (data,proj)

    #tb_main()

    
    #igu=gnss_igu(2020,252,0)
    #os.chdir(igu.work_dir)
    #igu.edit_gnspod(0)
    #igu.prepare_file()
    #igu_tool()
    #scheduler_main()
    #utc=utc_time()
    #print (utc.year())
    #prepare_navobs()
    #cp_unzip_nav(t,'/home/iGMAS/project/pod_ultra/2020283/work06/','/home/iGMAS/project/pod_ultra/2020283/work06/mixnav',dst_time=False)
    #new_sites=cp_convert_obs(utc,'/home/iGMAS/project/pod_ultra/2020283/work06/site_list','/home/iGMAS/project/pod_ultra/2020283/work06/','/home/iGMAS/project/pod_ultra/2020283/work06/mixobs',dst_time=False)
    #print (len(new_sites))
    #unzip_cp_obs(utc,'/home/iGMAS/project/pod_ultra/2020283/work06/site_list','/home/iGMAS/project/pod_ultra/2020283/work06/mgex','/home/iGMAS/project/pod_ultra/2020283/work06/mixobs')
    #get_obsfile('zimm2830.20p','/home/iGMAS/project/pod_ultra/2020283/work06/mixobs','/home/iGMAS/project/pod_ultra/2020283/work06/mgex')

    