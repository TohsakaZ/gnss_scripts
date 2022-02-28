from fnmatch import fnmatch
import os
import math
import logging
import xml.etree.ElementTree as et
import concurrent.futures
import pod_app.pod_config as cfg
import pod_app.pod_command as cmd
from concurrent.futures import ThreadPoolExecutor
from pod_app.quality_control import filter_pod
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

def great_tb(t,tb_file,sites,max_thread=4):

    log_dir = cfg.GlobalPodCfg.logtb_dir(t)

    create_dir(log_dir)
    
    cmdd=[]
    split_num = math.ceil(len(sites)/ max_thread)
    for i in range(max_thread):
        if i*split_num >= len(sites):
            break 
        copyfile(tb_file,tb_file[:-4]+f"_{i}.xml")
        edit_turboedit(tb_file[:-4]+f"_{i}.xml",t,sites[i*split_num:(i+1)*split_num],i)
        cmdd.append(cmd.cmd_turboedit(tb_file=f"{tb_file[:-4]}",max_thread=int(i)))

    os.chdir(log_dir)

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

def edit_turboedit(fname,t,sites,thread_num=0):
    if not os.path.exists(fname):
        logger.error(f"Don't give {fname}")
        exit(1)
    log_dir =cfg.GlobalPodCfg.logtb_dir(t)
    time_length=cfg.GlobalPodCfg.time_length()
    grt_xml = great_xml(fname)
    grt_xml.set_gen_beg(t)
    grt_xml.set_gen_end(t+time_length-1)
    grt_xml.set_gen_sys()
    grt_xml.set_gen_rec(sites)

    grt_xml.set_input_rno_by_site(cfg.GlobalPodCfg.obs_dir,sites,t,time_length)
    grt_xml.set_input_nav(nav_file(t,cfg.GlobalPodCfg,time_length))

    grt_xml.set_output_ambflagdir(log_dir)
    grt_xml.set_output_applog(f"great_turboedit.app.log_{thread_num}")

    grt_xml.write(fname)

def edit_tb_files(t,obs_dir,tb_file,max_thread=4):
    obsFiles = [f for f in os.listdir(obs_dir) if os.path.splitext(f)[1]==f'.{t.str_yr()}o']
    sites=[]
    for f in obsFiles:
        sites.append(f[0:4].upper())
    temp=[]
    for i in range(max_thread):
        temp.append(f"{tb_file[:-4]}_{i}.xml")
        os.system(f"cp {tb_file} {temp[i]}")
        tree = et.parse(temp[i])
        root = tree.getroot()
        gen = root.find('gen')
        rec=gen.find('rec')
        rec.text='\n'
        inputs = root.find('inputs')
        rno = inputs.find('rinexo')
        rno.text='\n'
        outputs = root.find('outputs')
        log=outputs.find('log')

    for i in range(30):
        if i%15==0:
            rec.text+='\n'
        rec.text+=sites[i]+' '
        rno.text+='		'+obs_dir+'/'+obsFiles[i]+'\n'
    log.text=f"great_turboedit.app.log_{0}"
    tree.write(temp[0])
    rec.text='\n'
    rno.text='\n'
    log.text='\n'
    for i in range(30,60):
        if i%15==0:
            rec.text+='\n'
        rec.text+=sites[i]+' '
        rno.text+='		'+obs_dir+'/'+obsFiles[i]+'\n'
    log.text=f"great_turboedit.app.log_{1}"
    tree.write(temp[1])
    rec.text='\n'
    rno.text='\n'
    log.text='\n'
    for i in range(60,90):
        if i%15==0:
            rec.text+='\n'
        rec.text+=sites[i]+' '
        rno.text+='		'+obs_dir+'/'+obsFiles[i]+'\n'
    log.text=f"great_turboedit.app.log_{2}"
    tree.write(temp[2])
    rec.text='\n'
    rno.text='\n'
    log.text='\n'
    if len(obsFiles) >= 90:
        for i in range(90,len(obsFiles)):
            if i%15==0:
                rec.text+='\n'
            rec.text+=sites[i]+' '
            rno.text+='		'+obs_dir+'/'+obsFiles[i]+'\n'
    log.text=f"great_turboedit.app.log_{3}"
    tree.write(temp[3]) 

def tb_main(t,tb_file,site_list):
    logger.info("Begin Turboedit...")

    log_dir = cfg.GlobalPodCfg.logtb_dir(t)

    sites_no_log = []
    for site in site_list:
        if not os.path.exists(os.path.join(log_dir,get_obsfilename(site,t)+".log")):
            sites_no_log.append(site)
     
    if not sites_no_log: 
        logger.info("Already have all log files!")
        return

    ##TODO:change max_thread number by config file
    tb_thread = cfg.GlobalPodCfg.tb_thread()
    great_tb(t,tb_file,sites_no_log,max_thread=tb_thread)

    FP=filter_pod(t)
    FP.filter_log(sites_no_log,max_thread=tb_thread)
    # 1 day can delete obs files of bad log
    if cfg.GlobalPodCfg.time_length() == 1:
        FP.filter_obs(sites_no_log)
    return

if __name__ == "__main__":
    pass
