#-*- coding:utf-8 -*-

import os
from utils.gnss_time import gnss_time
from pod_app import pod_xml,pod_config

def clkdif(beg_day,work_dir,cfg):
    os.chdir(work_dir)
    os.system(f"cp {cfg.sys_dir()}/clkdif.xml {work_dir}/clkdif.xml")
    
    pod_xml.edit_clkdif(beg_day,"clkdif.xml","cod",f"clk_{beg_day.str_yeardoy()}")

    #os.system(f"{cfg.bin_dir()}/great_clkdif -x clkdif.xml > clkdif_{beg_day.str_yeardoy()}.log")

if __name__=="__main__":
    "config"
    cfg = pod_config.podConfig("../config/pod_SRIF_G_noise_test.ini")
    pod_config.GlobalPodCfg=cfg

    "time"
    beg_day = gnss_time(2023,300)
    beg_day.set_hour(0)

    end_day = gnss_time(2023,301)
    end_day.set_hour(24)
    
    "define direcotry or filepath"
    work_dir = "/cache/zhenghongjie/project/pod_SRIF_G_site125_thread16_ambALL_sampling300_solver_openblas/2023300_noise11_QcOpti3"

    "clkdif"
    clkdif(beg_day,end_day,work_dir)