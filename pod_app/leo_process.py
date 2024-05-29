import os
import pod_app.pod_config as cfg
import pod_app.pod_xml as podxml
from utils.run import run
import pod_app.pod_command as cmd
from utils.file_operation import copyfile

def srif_leo_process():
        

    t = cfg.GlobalPodCfg.beg_day()
    work_dir = cfg.GlobalPodCfg.work_dir(t)
    xml_dir = work_dir+"/xml"
    os.makedirs(work_dir,exist_ok=True)
    os.makedirs(xml_dir,exist_ok=True)

    os.chdir(work_dir)
    xml_file =os.path.join(xml_dir,"podflt_leo.xml")

    # Generate xml configure file
    copyfile(cfg.GlobalPodCfg.sys_dir()+"/pod.xml",xml_file)
    podxml.edit_srifpod_leo(xml_file)

    # Run
    run(cmd.cmd_general("great_podlsq",xml_file),log_info=True,logfile="podflt.log") 

    # orbdif
    #orbdif_xml_file = "orbdif.xml"
    #copyfile(cfg.GlobalPodCfg.sys_dir()+"/orbdif.xml",cfg.GlobalPodCfg.work_dir(t)+f"/{orbdif_xml_file}")
    #podxml.edit_orbdif_leo(orbdif_xml_file)
    #run(cmd.cmd_general("great_orbdif",orbdif_xml_file),log_info=True,logfile="orbdif.log")