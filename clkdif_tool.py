#-*- coding:utf-8 -*-

import os
import logging
from utils.run import run
from utils.gnss_time import gnss_time
from pod_app import pod_xml,pod_config
from pod_app import pod_command

def clkdif(beg_day,work_dir,cfg,ref_clk):

    cnt_dir = os.getcwd()

    os.chdir(work_dir)
    os.system(f"cp {cfg.sys_dir()}/clkdif.xml {work_dir}/clkdif.xml")

    pod_xml.edit_clkdif(beg_day,"clkdif.xml",300,ref_clk,ac="cod",
                        input_clk_file=f"clk_{beg_day.str_yeardoy()}_epo",
                        output_clk_file=f"clkdif_{(beg_day+1).str_yeardoy()}_G01_1_clk_init_before")

    #os.system(f"{cfg.bin_dir()}/great_clkdif -x clkdif.xml > clkdif_{beg_day.str_yeardoy()}.log")
    run(pod_command.cmd_general("great_clkdif","clkdif.xml"),log_info=True)

    os.chdir(cnt_dir)

if __name__=="__main__":

    logging.basicConfig(level=logging.INFO) 

    #for sys in ("G","E","C","R"):
    for sys,ref_clk in zip(("G","E","C","R"),("G01","E02","C21","R01")):
        #"config"
        cfg = pod_config.podConfig(f"../config/pod_SRIF_{sys}_test.ini")
        pod_config.GlobalPodCfg=cfg

        #"time"
        beg_day = gnss_time(2023,300)
        beg_day.set_hour(0)

        #"define direcotry or filepath"
        #work_dir = f"/cache/zhenghongjie/project/pod_SRIF_{sys}_site125_thread16_ambALL_sampling300_solver_openblas/2023300_noise11_QcOpti3"
        #work_dir = f"/home/zhenghongjie/work/project/pod_SRIF_{sys}_site125_thread12_ambnone_sampling300_solver_openblas_clk_init_before/2023300_noise11_QcOpti3"
        work_dir = f"/home/zhenghongjie/work/project/pod_SRIF_{sys}_site125_thread12_ambALL_sampling300_solver_openblas/2023300_noise11_QcOpti3"

        #"clkdif"
        clkdif(beg_day,work_dir,cfg,ref_clk)
