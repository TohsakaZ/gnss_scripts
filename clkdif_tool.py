#-*- coding:utf-8 -*-

import os
from utils.gnss_time import gnss_time
from pod_app import pod_xml,pod_config

def clkdif(beg_day,work_dir,cfg):
    os.chdir(work_dir)
    os.system(f"cp {cfg.sys_dir()}/clkdif.xml {work_dir}/clkdif.xml")
    
    pod_xml.edit_clkdif(beg_day,"clkdif.xml","cod",f"clk_{beg_day.str_yeardoy()}_epo")

    os.system(f"{cfg.bin_dir()}/great_clkdif -x clkdif.xml > clkdif_{beg_day.str_yeardoy()}.log")

if __name__=="__main__":
    cnt_dir = os.getcwd()

    for sys in ("G","E","C","R"):
        os.chdir(cnt_dir)
        "config"
        cfg = pod_config.podConfig(f"../config/pod_SRIF_{sys}_test.ini")
        pod_config.GlobalPodCfg=cfg

        "time"
        beg_day = gnss_time(2023,300)
        beg_day.set_hour(0)

        end_day = gnss_time(2023,301)
        end_day.set_hour(24)
    
        "define direcotry or filepath"
        work_dir = f"/cache/zhenghongjie/project/pod_SRIF_{sys}_site125_thread16_ambALL_sampling300_solver_openblas/2023300_noise11_QcOpti3"

        "clkdif"
        clkdif(beg_day,work_dir,cfg)