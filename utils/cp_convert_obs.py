#-*- coding:utf-8 -*-

import os 
import sys
import getopt
import re
import logging
import threading
from concurrent.futures import ThreadPoolExecutor,wait,ALL_COMPLETED
from cmd import * 
from sys import argv

from .config import gnss_config
#from pod import * 

logger = logging.getLogger("main.cp_convert_obs")


def usage():
    print("usage python cp_convert_obs.py -y <year> -d <doy> -l <list> --src <src> --dst <dst> --cfg <configfile>")

def GetOptions():
    try:
        opts,args = getopt.getopt(argv[1:],"y:d:l:",["src=","dst=","cfg="])
    except getopt.GetoptError:
        usage()
        sys.exit(2)

    year = 0
    doy  = 0
    site_list = ""
    src = ""
    dst = ""
    config = ""
    print(opts)
    for opt,arg in opts:
        if opt == "-y":
            year = int(arg)
        elif opt == "-d":
            doy = int(arg)
        elif opt == "-l":
            site_list = arg
        elif opt == "--src":
            src = arg
        elif opt == "--dst":
            dst = arg
        elif config == "--cfg":
            config = arg

    if (year == 0 or doy ==0 or site_list == ""):
        usage()
        sys.exit(2) 

    if (not os.path.exists(src)):
        print (src + " is not exit!!")
        sys.exit(2)

    return year,doy,site_list,src,dst,config


def get_obsfile(obsfile,dst_path,src_path):
    """
    """
    if not os.path.exists(src_path):
        logger.error(f"obs zip file path {src_path} is not exists!")
        return False
    logger.debug(f"get obs file info: obsfile {obsfile} dst_path {dst_path} src_path {src_path}")
    #files = [ f for f in os.listdir(src_path) if os.path.isfile(f) ]
    files = [ f for f in os.listdir(src_path)  ]
    for zip_file in files:
        if (zip_file.lower()).find(obsfile[0:4]) != -1:
            #run(f"cp {src_path}/{zip_file} {dst_path}/")  
            if not copyfile(f"{src_path}/{zip_file}", f"{dst_path}/{zip_file}"):
                continue

            try:
                run(f"gzip -d {dst_path}/{zip_file}",log_info=False)
            except RuntimeError as e:
                logger.error(f"uncompress {zip_file} fail!")
                removefile(f"{dst_path}/{zip_file}")
                continue

            crx_file = re.match("\w+\.\w+",zip_file).group()
            try:
                run(f"/home/software/GNSS_software/bin/crx2rnx {dst_path}/{crx_file}",log_info=False)	
            except RuntimeError as e:
                logger.error(f"crx2rnx {crx_file} fail!")
                removefile(f"{dst_path}/{crx_file}")
                continue

            ## delete cnx zip file
            removefile(f"{dst_path}/{crx_file}")

            if (len(zip_file) > 20):
                long_rnx_name = crx_file[:-4]+".rnx"
                movefile(f"{dst_path}/{long_rnx_name}",f"{dst_path}/{obsfile}")
                #run(f"mv {dst_path}/{long_rnx_name} {dst_path}/{obsfile}")

            return True

    return False

def cp_obs(sites,t,dst_path,obs_mgex_path,obs_igs_path):

    for site in reversed(sites):
        lower_site = site.lower()
        dst_file = f"{lower_site}{t.doy:03}0.{t.yr:02}o"

        logger.info(f"Get obsfile:{dst_file}")

        # alreay have the obsfile
        if os.path.exists(f"{dst_path}/{dst_file}"):
            logger.info(f"{dst_file} is already in in {dst_file}")
            continue
               
        # find in mgex directory
        if get_obsfile(dst_file,dst_path,obs_mgex_path):
            continue


        # find in igs directory 
        if get_obsfile(dst_file,dst_path,obs_igs_path):
            continue

        # Don't find in the directory
        logger.warning(f"Cant' find the {dst_file} in the mgex or igs directory!!")
        sites.remove(site)


def cp_convert_obs(time,site_list,src,dst,dst_time=True):

    t = time

    if not os.path.exists(src):
        logger.error(f"{src} obs path is not exist!")
        return [] 
    
    obs_mgex_path = f"{src}/mgex"
    obs_igs_path = f"{src}/igs"

    if dst_time:
        dst_path = f"{dst}/{t.year}/{t.doy:03}/"
    else:
        dst_path = dst
    if not os.path.exists(dst_path) :
        os.makedirs(dst_path)

    #clear the o file before Need???
    try:
        #run(f"rm {dst_path}/*{t.yr:02}o*")
        #run(f"rm {dst_path}/*")
        pass
    except RuntimeError:
        pass 


    sites = read_sitelist(site_list)

    list_sites = [ [site] for site in sites ]
    with ThreadPoolExecutor(max_workers=25) as pool:
        all_works = [pool.submit(cp_obs,templist,t,dst_path,obs_mgex_path,obs_igs_path) for templist in list_sites]
        wait(all_works,return_when=ALL_COMPLETED)

    new_sites = [ site[0] for site in list_sites if site]
    return new_sites


if __name__ == "__main__":
    pass
