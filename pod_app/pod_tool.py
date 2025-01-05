#-*- coding-f:utf-8 -*-

import os
import logging
import time
import pod_app.pod_config as cfg
from pod_app.pod_config import initGlobalPodConfig
from pod_app.gnss_pod_process import gnss_pod
from pod_app.leo_process import srif_leo_process,ics_gen_process
from pod_app.gnss_srif_process import srif_gnss_process,srif_combine_process
from pod_app.orbdif_tool import orbdif_process,clkdif_process
from pod_app.pod_log import set_pod_log

from utils.gnss_time import gnss_time
from utils.config import data_config
from utils.file_operation import copyfile,removefile
from utils.transport import upload

logger = logging.getLogger(__name__)

def clear_work_data(work_dir,removeall=False):
    if removeall:
        logger.info("Clear the work_dir......")
        if os.path.exists(work_dir):
            os.system(f"rm -rf {work_dir}/* ")
        return
    
def pod_tool(config_file,pod_type,clear_flag):
    if not os.path.exists(config_file):
        logger.error(f"missing configure file:{config_file}",)
        exit(1)

    # init pod_config
    initGlobalPodConfig(config_file)
    set_pod_log()

    # begin project
    sys_list = cfg.GlobalPodCfg.sat_sys().split(" ")
    for sys in sys_list:
        cfg.GlobalPodCfg.project_info["satsys"]=sys
        if pod_type=="srif_leo":
            srif_leo_process()
        elif pod_type == "srif":
            srif_gnss_process()
        elif pod_type == "srif_combine":
            srif_combine_process()
        elif pod_type == "orbdif":
            orbdif_process()
        elif pod_type == "sp3orb":
            ics_gen_process() 
        elif pod_type == "clkdif":
            clkdif_process() 
        else:
            pod = gnss_pod(pod_type,pod_type,clear_flag)
            pod.main_process()

    #if pod_type == 'scheduler':
    #    run_compare(t,'orb')
    #    run_compare(t,'clk')
    #    upload_main(t)
    

def run_compare(t,prod_type):
    '''run orbdif of 15 days earlier'''    
    '''run clkdif of 2 days eralier'''

    if prod_type == 'orb':
        control = 16
    elif prod_type == 'clk':
        control = 14
    
    t = t - control + 1

    logger.info(f"Begin {prod_type}dif of {t.year()} {t.doy()}......")
    config_file = f"{dir['sys']}/pod_config_cs.ini"
    cf = data_config(config_file)
    command = cmd(config_file)
    pod = gnss_pod(t,cf,command,dir,info,'tool')

    if os.path.exists(pod.work_dir):
        os.chdir(pod.work_dir)
        if prod_type == 'orb':
            pod.dif_orb()
        elif prod_type == 'clk':
            pod.dif_clk(intv=30)
            pod.dif_clk(intv=300)
    else:
        logger.inf(f"No project of {t.year()} {t.doy()}!")

def upload_main(t):
    host = "172.18.120.0"
    username = "zhenghongjie"
    password = "zhenghongjie"
    
    pdu = []
    slr = []
    
    pdu_dir = f"{dir['pdu']}/{t.year():04}/{t.doy():03}"
    os.chdir(pdu_dir)

    ### upload orb, clk_300s and clk_30s
    pdu.append(f"GRT0MGXRAP_{t.year():04}{t.doy():03}0000_01D_05M_ORB.SP3.gz")
    pdu.append(f"GRT0MGXRAP_{t.year():04}{t.doy():03}0000_01D_05M_CLK.CLK.gz")
    pdu.append(f"GRT0MGXRAP_{t.year():04}{t.doy():03}0000_01D_30S_CLK.CLK.gz")
    ### zip orb and sp3 files
    os.system(f"zip GRT0MGXRAP_{t.year():04}{t.doy():03}0000_01D_05M_ORB.SP3.gz GRT0MGXRAP_{t.year():04}{t.doy():03}0000_01D_05M_ORB.SP3")
    os.system(f"zip GRT0MGXRAP_{t.year():04}{t.doy():03}0000_01D_05M_CLK.CLK.gz GRT0MGXRAP_{t.year():04}{t.doy():03}0000_01D_05M_CLK.CLK")
    os.system(f"zip GRT0MGXRAP_{t.year():04}{t.doy():03}0000_01D_30S_CLK.CLK.gz GRT0MGXRAP_{t.year():04}{t.doy():03}0000_01D_30S_CLK.CLK")
    dst_dir = f"/data/iGMAS/gnss_product/products/gnss_orbit/rapid/{t.gwk()}"
    upload(pdu,host,username,password,dst_dir)
    logger.info(f"Upload orb and clk of {t.year()}-{t.doy()} finished!")

    ### upload slr
    slr.append(f"slr_{t.year():04}{t.doy():03}")
    dst_dir = "/data/iGMAS/gnss_product/orb_rapid/quality/slr"
    upload(slr,host,username,password,dst_dir)
    logger.info(f"Upload slr of {t.year()}-{t.doy()} finished!")

    t_pre = t - 16 + 1
    pdu_dir_pre = f"{dir['pdu']}/{t_pre.year():04}/{t_pre.doy():03}"
    os.chdir(pdu_dir_pre)

    ### upload orbdif files of 16 days earlier
    overlap = ["orbdif_cod","orbdif_gbm","orbdif_wum"]
    ACs = ['code','gfz','wum']
    dif = [f"orbcpr_{t_pre.year():04}{t_pre.doy():03}_fixg"]

    for i in range(len(ACs)):
        dst_dir = f'/data/iGMAS/gnss_product/orb_rapid/quality/{ACs[i]}'
        copyfile(overlap[i],dif[0])
        upload(dif,host,username,password,dst_dir) 
        removefile(dif[0])
    logger.info(f"Upload orbdif of {t_pre.year()}-{t_pre.doy()} finished!")

if __name__ == "__main__":
    pass



