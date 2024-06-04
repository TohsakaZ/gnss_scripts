import os
import pod_app.pod_config as cfg
import pod_app.pod_xml as podxml
from utils.run import run
import pod_app.pod_command as cmd
from utils.file_operation import copyfile

def srif_leo_process():
        
    
    cfg.GlobalPodCfg.create_all_project_dir()

    t = cfg.GlobalPodCfg.beg_day()
    work_dir = cfg.GlobalPodCfg.work_dir()
    xml_dir = cfg.GlobalPodCfg.xml_dir()

    os.chdir(work_dir)
    xml_file =os.path.join(xml_dir,"podflt_leo.xml")

    # Generate xml configure file
    copyfile(cfg.GlobalPodCfg.sys_dir()+"/pod.xml",xml_file)
    podxml.edit_srifpod_leo(xml_file)

    # Run
    run(cmd.cmd_general("great_podlsq",xml_file),log_info=True,logfile=f"{cfg.GlobalPodCfg.log_dir()}/great_podlsq.stdout") 

def ics_gen_process():

    cfg.GlobalPodCfg.create_all_project_dir()

    os.chdir(cfg.GlobalPodCfg.work_dir())

    xml_file = os.path.join(cfg.GlobalPodCfg.xml_dir(),"sp3orb.xml")
    copyfile(cfg.GlobalPodCfg.sys_dir()+"/sp3orb.xml",xml_file)

    podxml.edit_sp3orb(xml_file)

    run(cmd.cmd_general("great_sp3orb",xml_file),log_info=True,logfile=f"{cfg.GlobalPodCfg.log_dir()}/great_sp3orb.stdout")

