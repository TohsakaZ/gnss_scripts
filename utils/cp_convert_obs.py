#-*- coding:utf-8 -*-

import os 
import sys
import getopt
import re
import string
import logging
import threading
from utils.file_operation import read_sitelist,copyfile,removefile,movefile
from utils.run import run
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
    
    files = [ f for f in os.listdir(src_path) if os.path.isfile(src_path+'/'+f)]
    for zip_file in files:
        if obsfile[0:4] in zip_file.lower():
            copyfile(f"{src_path}/{zip_file}", f"{dst_path}/{zip_file}")
 
            try:
                run(f"gzip -d {dst_path}/{zip_file}",log_info=False)
            except RuntimeError as e:
                logger.error(f"uncompress {zip_file} fail!")
                removefile(f"{dst_path}/{zip_file}")
                continue
            crx_file = re.match("\w+\.\w+",zip_file).group()
            
            try:
                run(f"/home/iGMAS/software/pod/bin/crx2rnx {dst_path}/{crx_file}",log_info=False)	
            except RuntimeError as e:
                logger.error(f"crx2rnx {crx_file} fail!")
                removefile(f"{dst_path}/{crx_file}")
                continue

            # delete cnx zip file
            removefile(f"{dst_path}/{crx_file}")

            if (len(zip_file) > 20):
                long_rnx_name = crx_file[:-4]+".rnx"
                movefile(f"{dst_path}/{long_rnx_name}",f"{dst_path}/{obsfile}")
                #run(f"mv {dst_path}/{long_rnx_name} {dst_path}/{obsfile}")

            return True

    return False

def cp_obs(sites,utc,dst_path,obs_mgex_path,obs_igs_path):
    letter_list=string.ascii_lowercase
    letter_id=letter_list[utc.hour]

    for site in reversed(sites):
        lower_site = site.lower()
        dst_file = f"{lower_site}{utc.t.doy():03}{letter_id}.{utc.t.str_yr()}o"
        print (f"Get obsfile:{dst_file}")

        logger.info(f"Get obsfile:{dst_file}")

        # alreay have the obsfile
        if os.path.exists(f"{dst_path}/{dst_file}"):
            logger.info(f"{dst_file} is already in in {dst_file}")
            continue
               
        # find in mgex directory
        if get_obsfile(dst_file,dst_path,obs_mgex_path):
            continue


        # find in igs directory 
        #if get_obsfile(dst_file,dst_path,obs_igs_path):
        #    continue

        # Don't find in the directory
        logger.warning(f"Cant' find the {dst_file} in the mgex or igs directory!!")
        sites.remove(site)


def cp_convert_obs(utc,site_list,src,dst,dst_time=True):

    if not os.path.exists(src):
        logger.error(f"{src} obs path is not exist!")
        return [] 
    
    obs_mgex_path = f"{src}/mgex"
    obs_igs_path = f"{src}/igs"

    if dst_time:
        dst_path = f"{dst}/{utc.t.year()}/{utc.t.doy():03}/"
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
        all_works = [pool.submit(cp_obs,templist,utc,dst_path,obs_mgex_path,obs_igs_path) for templist in list_sites]
        wait(all_works,return_when=ALL_COMPLETED)

    new_sites = [ site[0] for site in list_sites if site]
    return new_sites

def unzip_cp_obs(utc,site_list,src_path,dst_path):
    if not os.path.exists(src_path):
        logger.error(f"Obs zip file path {src_path} is not exists!")
        exit(1)
    if not os.path.exists(dst_path):
        os.makedirs(dst_path)

    letter_list=string.ascii_lowercase
    letter_id=letter_list[utc.hour]
    obsFile=[]

    mgex_obsFile=[f for f in os.listdir(src_path) if os.path.isfile(src_path+'/'+f)]
    site_list=read_sitelist(site_list)
    for site in site_list:
        obsFile.append(f"{site.lower()}{utc.t.doy():03}{letter_id}.{utc.t.str_yr()}o")

    for zip_file in mgex_obsFile:
        if zip_file.lower()[0:4] in site_list:
            copyfile(f"{src_path}/{zip_file}", f"{dst_path}/{zip_file}")
            try:
                run(f"gzip -d {dst_path}/{zip_file}",log_info=False)
            except RuntimeError as e:
                logger.error(f"uncompress {zip_file} fail!")
                removefile(f"{dst_path}/{zip_file}")
                continue
            os.system(f'/home/iGMAS/software/pod/bin/crx2rnx {dst_path}/{zip_file[:-3]}')
            

if __name__ == "__main__":
    pass
