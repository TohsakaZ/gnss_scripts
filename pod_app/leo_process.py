import os
import pod_app.pod_config as cfg
import pod_app.pod_xml as podxml
from utils.run import run
import pod_app.pod_command as cmd
from utils.file_operation import copyfile

def srif_leo_process():
        

    t = cfg.GlobalPodCfg.beg_day()
    os.chdir(cfg.GlobalPodCfg.work_dir(t))
    xml_file = "podflt_leo.xml"

    # Generate xml configure file
    copyfile(cfg.GlobalPodCfg.sys_dir()+"/pod.xml",cfg.GlobalPodCfg.work_dir(t)+f"/{xml_file}")
    podxml.edit_srifpod_leo(xml_file)

    # Run
    run(cmd.cmd_general("great_podlsq",xml_file),log_info=True,logfile="debug.log") 

    # orbdif
    orbdif_xml_file = "orbdif.xml"
    copyfile(cfg.GlobalPodCfg.sys_dir()+"/orbdif.xml",cfg.GlobalPodCfg.work_dir(t)+f"/{orbdif_xml_file}")
    podxml.edit_orbdif_leo(orbdif_xml_file)
    run(cmd.cmd_general("great_orbdif",orbdif_xml_file),log_info=True,logfile="orbdif.log")

