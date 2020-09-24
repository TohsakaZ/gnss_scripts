#-*- coding-f:utf-8 -*-


import os
import logging
import threading
from utils.file_operation import read_sitelist,removefile
from utils.gnss_time import gnss_time
from pod_app.pod import read_config
from utils.file_operation import read_sitelist,removefile
from utils.run import run

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("merge_3d")

def merge_3d_obs(beg_time,site_list,obs_dir,obs_3d_dir,prn="G01-32,E01-36,J01-07,C01-37,R01-26"):
    """
    usage: used to merge 3 days obs file 
    return :site_list
    """

    t = beg_time
    dir1 = obs_dir+f"/{t.year}/{t.doy:03}"
    dir2 = obs_dir+f"/{t.year}/{t.doy+1:03}"
    dir3 = obs_dir+f"/{t.year}/{t.doy+2:03}"

    output_3d = obs_3d_dir+f"/{t.year}/{t.doy:03}"
    if not os.path.exists(output_3d):
        os.makedirs(output_3d)


    sites = read_sitelist(site_list)
    new_site_list = []
    for site in sites:
        site_name = site.lower()
        logger.debug(site_name)

        files =[ ]
        files.append( f"{dir1}/{site_name}{t.doy:03}0.{t.yr:02}o")
        files.append(f"{dir2}/{site_name}{t.doy+1:03}0.{t.yr:02}o")
        files.append(f"{dir3}/{site_name}{t.doy+2:03}0.{t.yr:02}o")
        
        files = [ f for f in files if os.path.exists(f)]
        file_input = " ".join(files)
        file_output = f"{output_3d}/{site_name}{t.doy:03}0.{t.yr:02}o"
        if os.path.exists(file_output):
            continue
        
        if len(files)>1:
            cmd_merge = f"/home/qywang3/project/iGMAS/software/pod/gfzrnx -vo 3 -finp {file_input} -fout {file_output} -f -q -prn {prn}"
            try:
                run(cmd_merge,ipnode="ipnode03")
                #run(cmd_merge)
            except RuntimeError:
                logger.error(f"merge 3d obs of {site_name} site fail!")
                removefile(file_output)
                continue
            new_site_list.append(site_name)

    return 

class beg_time():
    def __init__(self,time):
        self.t=time
        self.year=self.t.year()
        self.doy=self.t.doy()
        self.yr=self.year-int(self.year/1000)*1000

class merge_info():
    def __init__(self,cf):
        self.site_list=''
        self.obs_dir='/home/qywang3/project/iGMAS/gnss_data/obs'
        self.obs_3d_dir='/home/qywang3/project/iGMAS/gnss_data/obs/3d'
        self.cf=cf
    def get_info(self):
        dir,info=read_config(self.cf)
        self.site_list=f"{dir['sys']}/site_list"

def manage_merge(year,doy,count):
    
    cf_name='/home/qywang3/project/iGMAS/pod_sysdata/pod_config_cs.ini'
    time=gnss_time(year,doy)
    info =merge_info(cf_name)
    info.get_info()
    for i in range(count):
        if i==0:
            time.add(0)
        else:
            time.add(1)
        logging.info(f"merge {time.doy()} {time.doy()+1} {time.doy()+2} obs files")
        bt=beg_time(time)
        merge_3d_obs(bt,info.site_list,info.obs_dir,info.obs_3d_dir)

if __name__ == "__main__":
    manage_merge(2018,9,1)








