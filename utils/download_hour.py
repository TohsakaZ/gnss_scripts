#-*- coding:utf-8 -*-

import os
import sys
import glob
import string
import logging
import requests
from utils.file_operation import read_sitelist,copyfile,uncompressfile,removefile
import concurrent.futures
from concurrent.futures import ThreadPoolExecutor,wait,ALL_COMPLETED

logger = logging.getLogger("main.download_hour")
http_domain = "https://cddis.nasa.gov/archive/gnss/data/hourly"

def get_download_file_hour(utc,siteFile,saveDir,fileType):
    '''only for download hour obs files'''
    '''get download list from site_list_file or download all hour obs files'''

    remote_path = f"{http_domain}/{utc.str_year()}/{utc.str_doy()}/{utc.str_hour()}"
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
            if os.path.exists(f"{saveDir}/{obs}") or os.path.exists(f"{saveDir}/{obs.lower()[0:4]}{utc.str_doy()}{letter_list[utc.hour()]}.{utc.str_yr()}o"):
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
        url = f'{http_domain}/{utc.str_year()}/{utc.str_doy()}/{utc.str_hour()}/{mode}?list'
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
    os.chdir(obsDir)
    zipFiles = [f for f in os.listdir(obsDir) if 'gz' in f and f"{utc.str_yeardoy()}{utc.str_hour()}" in f]
    letter_list=string.ascii_lowercase
    for zipobs in zipFiles:
        uncompressfile(f"{obsDir}/{zipobs}",delete_zip=True)
        crx=f"{zipobs[:-7]}.crx"
        os.system(f"mv {crx} {crx[0:4].lower()}{crx[16:19]}{letter_list[utc.hour()]}.{crx[14:16]}d")
        os.system(f"{binCrx2rnx}/crx2rnx -f {crx[0:4].lower()}{crx[16:19]}{letter_list[utc.hour()]}.{crx[14:16]}d")
        removefile(f"{crx[0:4].lower()}{crx[16:19]}{letter_list[utc.hour()]}.{crx[14:16]}d")

def download_hour_main(utc,fileType,saveDir,siteFile,binCrx2rnx,thread=5):
    if not os.path.exists(saveDir):
        os.makedirs(saveDir)
    os.chdir(saveDir)
    logger.info (f"Begin download {fileType} of {utc.str_ymd()} at {utc.str_hour()} hour")

    if fileType == 'obs': 
        cmd_download = get_download_file_hour(utc,siteFile,saveDir,fileType)
        execute_multi(cmd_download,thread)
        crx2rnx(utc,saveDir,binCrx2rnx)

    elif fileType == 'nav':
        cmd_download = get_download_file_hour(utc,siteFile,saveDir,fileType)
        execute_multi(cmd_download,thread)
        zipFiles = [f for f in os.listdir(saveDir) if 'gz' in f and f"{utc.str_yeardoy()}{utc.str_hour()}" in f]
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

def ftpdowns_main(utc,obs_dir,nav_dir,binCrx2rnx):
    '''mainly for download obs and nav files when curl download is failed'''
    os.chdir('/home/iGMAS/software/pod/ftpdowns')
    os.system('rm /home/iGMAS/software/pod/ftpdowns/dat/hourly/*')
    line = []
    with open('cfg/FtpHourlySour.conf','w+') as f:
        line.append('# FTP sources for FtpHourly\n# france station\n')
        line.append(f"ftp://igs.ensg.ign.fr/pub/igs/data/campaign/mgex/hourly/rinex3/[yyyy]/[ddd]/*{utc.str_yeardoyhour()}*MO.crx.gz*; sftp://zhenghongjie:zhenghongjie@172.16.2.101/{obs_dir}\n")
        line.append(f"ftp://igs.ensg.ign.fr/pub/igs/data/campaign/mgex/hourly/rinex3/[yyyy]/[ddd]/*{utc.str_yeardoyhour()}*MN.rnx.gz*; sftp://zhenghongjie:zhenghongjie@172.16.2.101/{nav_dir}\n")
        line.append(f"ftp://igs.ensg.ign.fr/pub/igs/data/hourly/[yyyy]/[ddd]/*{utc.str_yeardoyhour()}*MO.crx.gz*; sftp://zhenghongjie:zhenghongjie@172.16.2.101/{obs_dir}\n")
        line.append(f"ftp://igs.ensg.ign.fr/pub/igs/data/hourly/[yyyy]/[ddd]/*{utc.str_yeardoyhour()}*MN.rnx.gz*; sftp://zhenghongjie:zhenghongjie@172.16.2.101/{nav_dir}\n")
        line.append('# WHU\n')
        line.append(f"ftp://igs.gnsswhu.cn/pub/gps/data/hourly/[yyyy]/[ddd]/[hh]/*MO.crx.gz*; sftp://zhenghongjie:zhenghongjie@172.16.2.101{obs_dir}\n")
        line.append(f"ftp://igs.gnsswhu.cn/pub/gps/data/hourly/[yyyy]/[ddd]/[hh]/*MN.rnx.gz*; sftp://zhenghongjie:zhenghongjie@172.16.2.101{nav_dir}\n")
        line.append('## kai\n')
        line.append(f"ftp://nfs.kasi.re.kr/gps/data/hourly/[yyyy]/[ddd]/[hh]/*MO.crx.gz*; sftp://zhenghongjie:zhenghongjie@172.16.2.101{obs_dir}\n")
        line.append(f"ftp://nfs.kasi.re.kr/gps/data/hourly/[yyyy]/[ddd]/[hh]/*MN.rnx.gz*; sftp://zhenghongjie:zhenghongjie@172.16.2.101{nav_dir}")
        f.writelines(line)
    try:
        for i in range(1):
            os.chdir('/home/iGMAS/software/pod/ftpdowns')
            if os.path.exists('cfg/FtpHourly.conf') and os.path.exists('cfg/FtpHourlySour.conf'):
                os.system(f"sed -i 's#^Time = .*#Time = {utc.str_ymd()}-{utc.str_hour()}#' cfg/FtpHourly.conf")
                os.system(f"sed -i 's#")
                os.chdir('bin')
                logger.info(f"Begin download obs and nav data of {utc.str_ymd()}-{utc.str_hour()}......")
                os.system('./FtpHourly')
                logger.info("Download finished, begin sort......")
            else:
                logger.info("Lack config file, can't start ftpdown!")
                exit(1)   
    except:
        logger.error('Download error!')
    else:
        pass     
    
    '''crx2rnx obs files'''
    crx2rnx(utc,obs_dir,binCrx2rnx)
    '''unzip rnx files'''
    zipFiles = [f for f in os.listdir(nav_dir) if 'gz' in f and f"{utc.str_yeardoy()}{utc.str_hour()}" in f]
    for zipnav in zipFiles:
        try:
            uncompressfile(f"{nav_dir}/{zipnav}",delete_zip=True)
        except:
            pass

def curldowns_main(t,saveDir,fileType):
    os.chdir('/home/yuanyongqiang/iGMAS/pod_ultra/scripts')
    cmd = f'perl curl_gnss.pl -year {t.year()} -doy {t.doy()} -hour {t.hour()} -nth 10 -save {saveDir} -{fileType} hourly'
    os.system(cmd)
    removefile('.urs_cookies')
    if fileType == 'obs':
        '''crx2rnx obs files'''
        crx2rnx(utc,obs_dir,binCrx2rnx)
    if fileType == 'nav':
        '''unzip rnx files'''
        zipFiles = [f for f in os.listdir(nav_dir) if 'gz' in f and f"{utc.str_yeardoy()}{utc.str_hour()}" in f]
        for zipnav in zipFiles:
            uncompressfile(f"{nav_dir}/{zipnav}",delete_zip=True)