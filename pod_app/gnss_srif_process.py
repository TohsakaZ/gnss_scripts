import os
import pod_app.pod_config as cfg
import pod_app.pod_xml as podxml
from utils.run import run
import pod_app.pod_command as cmd


def srif_gnss_process():

    cfg.GlobalPodCfg.create_all_project_dir()

    work_dir = cfg.GlobalPodCfg.work_dir()

    os.chdir(work_dir)

    # Main process
    process_xml = f"{cfg.GlobalPodCfg.xml_dir()}/podflt.xml"
    podxml.generate_xml("pod.xml", process_xml, cfg.GlobalPodCfg)

    podxml.edit_srifpod(process_xml)

    run(cmd.cmd_general("great_podlsq",process_xml,["brdm"]),f"{cfg.GlobalPodCfg.log_dir()}/great_podlsq.std_out",log_info=True)

def srif_combine_process():

    cfg.GlobalPodCfg.create_all_project_dir()

    work_dir = cfg.GlobalPodCfg.work_dir()

    os.chdir(work_dir)

    # Main process
    process_xml = f"{cfg.GlobalPodCfg.xml_dir()}/podflt.xml"
    podxml.generate_xml("pod.xml", process_xml, cfg.GlobalPodCfg)

    podxml.edit_srifpod_combine(process_xml)

    run(cmd.cmd_general("great_podlsq",process_xml,["brdm"]),f"{cfg.GlobalPodCfg.log_dir()}/great_podlsq.std_out",log_info=True)