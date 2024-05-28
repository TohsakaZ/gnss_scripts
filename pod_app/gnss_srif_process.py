import os
import pod_app.pod_config as cfg
import pod_app.pod_xml as podxml
from utils.run import run
import pod_app.pod_command as cmd
from utils.file_operation import copyfile


def srif_gnss_process():

    beg_t = cfg.GlobalPodCfg.beg_day()
    work_dir = cfg.GlobalPodCfg.work_dir(beg_t)
    
    os.makedirs(work_dir,exist_ok=True)
    os.chdir(work_dir)
    

    # Main process
    process_xml = "podflt.xml"
    copyfile(cfg.GlobalPodCfg.sys_dir()+"/pod.xml",f"./{process_xml}")

    podxml.edit_srifpod(process_xml)

    print(cmd.cmd_general("great_podlsq",process_xml,["brdm"]))
    run(cmd.cmd_general("great_podlsq",process_xml,["brdm"]),"debug.log",log_info=True)