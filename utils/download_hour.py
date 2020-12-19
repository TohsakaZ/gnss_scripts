#-*- coding:utf-8 -*-

import os
import sys
import glob
import string
import logging
import requests
from utils.file_operation import read_sitelist,copyfile,uncompressfile
import concurrent.futures
from concurrent.futures import ThreadPoolExecutor,wait,ALL_COMPLETED

logger = logging.getLogger("main.download_hour")
http_domain = "https://cddis.nasa.gov/archive/gnss/data/hourly"

def get_download_file_hour(utc,siteFile,saveDir,fileType):
    '''only for download hour obs files'''
    '''get download list from site_list_file or download all hour obs files'''

    remote_path = f"{http_domain}/{utc.t.year():04}/{utc.t.doy():03}/{utc.hour:02}"
    if fileType == 'obs':
        mode = "*MO.crx.gz"
        fileList = get_file_from_http(utc,mode)
        sites = [f[0:4].lower() for f in fileList]
        if siteFile != '':
            siteList = read_sitelist(siteFile)
            hour_obs_list = []
            for site in sites:
                if site in siteList:
                    hour_obs_list.append(fileList[sites.index(site)])
        else:
            hour_obs_list = []
            hour_obs_list = fileList

        letter_list=string.ascii_lowercase
        cmd_download = []
        for obs in hour_obs_list:       
            if os.path.exists(f"{saveDir}/{obs}") or os.path.exists(f"{saveDir}/{obs.lower()[0:4]}{utc.t.doy():03}{letter_list[utc.hour]}.{utc.t.str_yr()}o"):
                logger.info(f'Already have {obs}!')
            else:
                cmd_download.append(f"curl -c .urs_cookies -b .urs_cookies -n -L '{remote_path}/{obs}' -O")

    elif fileType == 'nav':
        #mode = "*N.rnx.gz"
        mode = "*MN.rnx.gz"
        fileList = get_file_from_http(utc,mode)
        cmd_download = []
        for nav in fileList:
            if os.path.exists(f"{saveDir}/{nav}") or os.path.exists(f"{saveDir}/{nav[:-3]}"):
                logger.info(f'Already have {nav}!')
            else:
                cmd_download.append(f"curl -c .urs_cookies -b .urs_cookies -n -L '{remote_path}/{nav}' -O")

    return cmd_download

def get_file_from_http(utc,mode):
    try:
        url = f'{http_domain}/{utc.t.year():04}/{utc.t.doy():03}/{utc.hour:02}/{mode}?list'
        r = requests.get(url)
        r.raise_for_status()
    except requests.HTTPError as e:
        logger.error(e)
        return{}
    else:
        file_list = [ item.split()[0].strip() for item in r.text.split("\n") if item and "#" not in item] 
        return file_list

def crx2rnx(utc,obsDir,binCrx2rnx):
    '''
    1. umcompress files
    2. crx2rnx .d 2 .o
    3. delete zip or .d files
    '''
    zipFiles = [f for f in os.listdir(obsDir) if 'gz' in f and f"{utc.t.year():04}{utc.t.doy():03}{utc.hour:02}" in f]
    letter_list=string.ascii_lowercase
    for zipobs in zipFiles:
        uncompressfile(f"{obsDir}/{zipobs}",delete_zip=True)
        crx=f"{zipobs[:-7]}.crx"
        os.system(f"mv {crx} {crx[0:4].lower()}{crx[16:19]}{letter_list[utc.hour]}.{crx[14:16]}d")
        os.system(f"{binCrx2rnx}/crx2rnx -f {crx[0:4].lower()}{crx[16:19]}{letter_list[utc.hour]}.{crx[14:16]}d")
        os.remove(f"{crx[0:4].lower()}{crx[16:19]}{letter_list[utc.hour]}.{crx[14:16]}d")


def download_hour_main(utc,fileType,saveDir,siteFile,binCrx2rnx,thread=5):
    if not os.path.exists(saveDir):
        os.makedirs(saveDir)
    os.chdir(saveDir)
    logger.info (f"Begin download {fileType} of {utc.t.year():04}-{utc.t.month():02}-{utc.t.day():02} at {utc.hour:02} hour")

    if fileType == 'obs': 
        cmd_download = get_download_file_hour(utc,siteFile,saveDir,fileType)
        execute_multi(cmd_download,thread)
        crx2rnx(utc,saveDir,binCrx2rnx)

    elif fileType == 'nav':
        cmd_download = get_download_file_hour(utc,siteFile,saveDir,fileType)
        execute_multi(cmd_download,thread)
        zipFiles = [f for f in os.listdir(saveDir) if 'gz' in f and f"{utc.t.year():04}{utc.t.doy():03}{utc.hour:02}" in f]
        for zipnav in zipFiles:
            uncompressfile(f"{saveDir}/{zipnav}",delete_zip=True)
    clear_cache(saveDir)
        
def clear_cache(saveDir,control = 2):
    '''only save files of now to 48 hours earlier'''

    strr=' -exec rm -rf {} \;'
    os.system(f"find {saveDir} -maxdepth 1 -type d -mtime +{control}  -name '*'  {strr}")

def list_of_groups(list_info, per_list_len):
    '''
    :param list_info:   列表
    :param per_list_len:  每个小列表的长度
    :return:
    '''
    list_of_group = zip(*(iter(list_info),) *per_list_len) 
    end_list = [list(i) for i in list_of_group] # i is a tuple
    count = len(list_info) % per_list_len
    end_list.append(list_info[-count:]) if count !=0 else end_list
    return end_list

def multi_cmd(cmd_list):        
    for i in range(len(cmd_list)):
        res=os.system(cmd_list[i])
        if res != 0:
            logger.error(f"{cmd_list[i]} failed, please check!")

def execute_multi(cmd_list,thread):
    '''execute command by multi thread'''

    if len(cmd_list) > thread:
        new_list = list_of_groups(cmd_list,int(len(cmd_list)/thread))
        thread = min(len(new_list),thread)
        with ThreadPoolExecutor(max_workers=thread) as pool:    
            all_works=[pool.submit(multi_cmd,new_list[i]) for i in range(thread)]
            wait(all_works,return_when=ALL_COMPLETED)
    elif len(cmd_list) < thread and len(cmd_list) > 0:
        for cmd in cmd_list:
            os.system(cmd)
    else:
        logger.info("No process to execute!")

def ftpdowns_main(utc,obs_dir):
    '''mainly for download obs and nav files when curl download is failed'''
    os.chdir('/home/iGMAS/software/pod/ftpdowns')

    if os.path.exists('cfg/FtpHourly.conf') and os.path.exists('cfg/FtpHourlySour.conf'):
        os.system(f"sed -i 's#^Time = .*#Time = {utc.t.year():04}-{utc.t.month():02}-{utc.t.day():02}-{utc.hour:02}#' cfg/FtpHourly.conf")
        os.chdir('bin')
        logger.info(f"Begin download obs data of {utc.t.year():04}-{utc.t.month():02}-{utc.t.day():02}-{utc.hour:02}......")
        os.system('./FtpHourly')
        logger.info("Download finished, begin sort......")
    else:
        logger.info("Lack config file, can't start ftpdown!")
        exit(1)