from fnmatch import fnmatch
import os
import math
import logging
import xml.etree.ElementTree as et
import concurrent.futures
from concurrent.futures import ThreadPoolExecutor
from utils.run import run
from utils.gnss_file import nav_file,get_obsfilename
from utils.file_operation import create_dir,copyfile
from utils.xml_parse import great_xml

logger = logging.getLogger("main.pod_process")


def sat_sys(sys):
    syschar = ''
    syslist = []

    if 'G' in sys:
        syschar += 'G'
        syslist.append('GPS')
    if 'R' in sys:
        syschar += 'R'
        syslist.append('GLO')
    if 'E' in sys:
        syschar += 'E'
        syslist.append('GAL')
    if 'C' in sys:
        syschar += 'C'
        syslist.append('BDS')
    return syschar, syslist

def great_tb(cfg,t,tb_file,sites,log_dir,max_thread=4):

    def cmd_turboedit(tb_file,max_thread=-1):
        if max_thread == -1:
            cmd_turboedit=f"{cfg.bin_dir()}/great_turboedit -x turboedit12.xml"
        else:
            cmd_turboedit=f"{cfg.bin_dir()}/great_turboedit -x {tb_file}_{max_thread}.xml"
        return cmd_turboedit


    create_dir(log_dir)
    
    cmdd=[]
    split_num = math.ceil(len(sites)/ max_thread)
    for i in range(max_thread):
        if i*split_num >= len(sites):
            break 
        copyfile(tb_file,tb_file[:-4]+f"_{i}.xml")
        edit_turboedit(tb_file[:-4]+f"_{i}.xml",cfg,t,sites[i*split_num:(i+1)*split_num],log_dir,i)
        cmdd.append(cmd_turboedit(tb_file=f"{tb_file[:-4]}",max_thread=int(i)))


    with ThreadPoolExecutor(max_workers=max_thread) as pool:    
        all_works=[pool.submit(run,cmdd[i],log_info=True) for i in range(len(cmdd))]
        normal_end = True
        for future in concurrent.futures.as_completed(all_works):
            try:
                res = future.result()
            except Exception as e:
                normal_end = False
                logger.exception("Great log Thread Process fail! ")
                
    if  normal_end==False:
        raise RuntimeError("Some tb Thread Fail! Checkt the Log File!")
    
    logFiles=[f for f in os.listdir(log_dir) if os.path.splitext(f)[1] == '.log13']

    for f in logFiles:
        os.system (f"mv {f} {f[:-2]}")

def edit_turboedit(fname,cfg,t,sites,log_dir,thread_num=0):
    if not os.path.exists(fname):
        logger.error(f"Don't give {fname}")
        exit(1)
    #time_length=cfg.time_length()
    # Setting default tb length is one Day
    time_length = 1
    grt_xml = great_xml(fname)
    grt_xml.set_gen_beg(t)
    grt_xml.set_gen_end(t+time_length-1,end_hour=7,end_minute=0)
    grt_xml.set_gen_sys()
    grt_xml.set_gen_interval(cfg.interval())
    grt_xml.set_gen_rec(sites)

    grt_xml.set_input_rno_by_sitedir(cfg.obs_dir,sites,t,time_length)
    grt_xml.set_input_nav(nav_file(t,cfg,time_length))

    grt_xml.set_output_ambflagdir(log_dir)
    grt_xml.set_output_applog(f"great_turboedit.app.log_{thread_num}")

    grt_xml.write(fname)

def tb_main(cfg,t,tb_file,site_list,log_dir="log_tb",tb_thread=4):
    logger.info("Begin Turboedit...")

    sites_log = []
    sites_no_log = []
    for site in site_list:
        if not os.path.exists(os.path.join(log_dir,get_obsfilename(site,t)+".log")):
            sites_no_log.append(site)
        else:
            sites_log.append(site)
     
    if not sites_no_log: 
        logger.info("Already have all log files!")
        return

    great_tb(cfg,t,tb_file,sites_no_log,log_dir,max_thread=tb_thread)

    for site in sites_no_log:
        if os.path.exists(os.path.join(log_dir,get_obsfilename(site,t)+".log")):
            sites_log.append(site)

    return sites_log

if __name__ == "__main__":
    pass
