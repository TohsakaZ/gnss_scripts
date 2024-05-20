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

def clkdif_inputclk(beg_day,length,work_dir,cfg,ref_clk,input_clk_list,clkdif_output):
    cnt_dir = os.getcwd()

    os.makedirs(work_dir,exist_ok=True)
    os.chdir(work_dir)
    os.system(f"cp {cfg.sys_dir()}/clkdif.xml {work_dir}/clkdif.xml")
    cfg.project_info["time_length"]=f"{length}"
    pod_xml.edit_clkdif(beg_day,"clkdif.xml",300,ref_clk,ac="cod",
                        input_clk_file=" ".join(input_clk_list),
                        output_clk_file=clkdif_output)

    #os.system(f"{cfg.bin_dir()}/great_clkdif -x clkdif.xml > clkdif_{beg_day.str_yeardoy()}.log")
    run(pod_command.cmd_general("great_clkdif","clkdif.xml"),log_info=True)

    os.chdir(cnt_dir)

if __name__=="__main__":

    logging.basicConfig(level=logging.INFO) 

    #for sys in ("G","E","C","R"):
    for doy in range(210,224):
        #for sys,ref_clk in zip(("G","E","C","R"),("G01","E02","C21","R01")):
        for sys,ref_clk in zip(("R",),("R01",)):
            #"config"
            cfg = pod_config.podConfig(f"../config/pod_SRIF_{sys}_test.ini")
            pod_config.GlobalPodCfg=cfg

            #"time"
            beg_day = gnss_time(2021,doy)
            beg_day.set_hour(0)

            #"define direcotry or filepath"
            #work_dir = f"/cache/zhenghongjie/project/pod_SRIF_{sys}_site125_thread16_ambALL_sampling300_solver_openblas/2023300_noise11_QcOpti3"
            #work_dir = f"/home/zhenghongjie/work/project/pod_SRIF_{sys}_site125_thread12_ambnone_sampling300_solver_openblas_clk_init_before/2023300_noise11_QcOpti3"
            #work_dir = f"/home/zhenghongjie/work/project/pod_SRIF_{sys}_site125_thread12_ambALL_sampling300_solver_openblas/2023300_noise11_QcOpti3"
            work_dir =f"/home/zhenghongjie/work/project/clkdif/SRIF_PBW_{sys}"

            #"clkdif"
            marker="PBW_5"
            if sys in ("G","R"):
                marker="ECOM2"
            length=2
            clkfile_list = [f"/home/zhenghongjie/sgg1_cache/project/pod_SRIF_{sys}_{marker}/grt{(beg_day+i).gwk()}{(beg_day+i).gwkd()}.clk" for i in range(0,length)]
            print(clkfile_list)
            clkdif_inputclk(beg_day,length,work_dir,cfg,ref_clk,clkfile_list,f"clkdif_{beg_day.str_yeardoy()}_length_{length}")
