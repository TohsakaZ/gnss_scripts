#-*- coding:utf-8 -*-
# using for running the SRIF POD

import os 
import pod_app.pod_config as cfg
import pod_app.pod_xml as podxml
import pod_app.pod_command as cmd
import logging
from utils.run import run
from utils.gnss_time import gnss_time
from utils.file_operation import read_sitelist
from pod_app.pod_log import set_pod_log
from utils.xml_parse import great_xml,grt_sp3_rap_name,grt_orbdif_name

logger = logging.getLogger("main.pod_srif")

def pod_srif(year,doy_beg,count,config_file):
    #logging.basicConfig(level=logging.INFO)
    if not os.path.exists(config_file):
        logger.error(f"missing configure file:{config_file}",)
        exit(1)
    cfg.initGlobalPodConfig(config_file)

    t_beg=gnss_time(year,doy_beg)
    for i in range (count):
        t=t_beg+i
        set_pod_log(t)
        logger.info(f"processing {t.str_yeardoy()}")
        os.chdir(cfg.GlobalPodCfg.work_dir(t))

        site_list = read_sitelist(cfg.GlobalPodCfg.sys_dir()+"/site_list_srif_110")
        podxml.edit_srifpod(t,site_list,"xml/gns_pod.xml")
        os.system("cp xml/gns_pod.xml xml/gns_oi.xml")
        podxml.edit_orbdif(t, "xml/gns_oi.xml")
        
        # run pod_float orbdif
        run(cmd.cmd_general("great_podlsq","xml/gns_pod.xml",["brdm"]),log_info=True)
        os.system(f"cp orb_{t.str_yeardoy()} orb_{t.str_yeardoy()}_float")
        run(cmd.cmd_general("great_orbdif", "xml/gns_oi.xml"),log_info=True)
        os.system(f"cp {grt_orbdif_name(t,'cod')} {grt_orbdif_name(t,'cod')}_float")
        # run pod_fix orbdif
        run(cmd.cmd_general("great_podlsq","xml/gns_pod.xml",["brdm","ambfix"]),log_info=True)
        os.system(f"cp orb_{t.str_yeardoy()} orb_{t.str_yeardoy()}_fix")
        run(cmd.cmd_general("great_orbdif", "xml/gns_oi.xml"),log_info=True)
        os.system(f"cp {grt_orbdif_name(t,'cod')} {grt_orbdif_name(t,'cod')}_fix")


def erase_large_sats(orbdif_name):
    pass
 