import os
import logging
import time
import configparser
import argparse
import concurrent.futures
from concurrent.futures import ThreadPoolExecutor,wait,ALL_COMPLETED
from utils.gnss_time import gnss_time
from utils.config import data_config
from pod_app.pod_config import read_config
from utils.gnss_file import dcb_file,snx_file,clk_file,sp3_file,nav_file,obs_file,slr_file
from utils.file_operation import read_sitelist,copyfile,uncompressfile
from pod_app.filter import filter_pod

logger = logging.getLogger("main")

dir,info=read_config()

def set_download_log(t):
    log_dir=f"{dir['journal']}/{t.year():04}{t.doy():03}"
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)

    log_file = f"{log_dir}/rapid_{t.year():04}{t.doy():03}_download.log"
    main_logger = logging.getLogger("main")
    main_logger.setLevel(logging.DEBUG)
    main_logger.handlers.clear()

    brief_formatter = logging.Formatter(fmt="%(asctime)s %(levelname)8s %(message)s")
    simple_formatter = logging.Formatter(fmt="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
    detail_formatter = logging.Formatter(fmt="%(asctime)s - %(levelname)7s [%(name)s -%(filename)s - %(lineno)d - %(funcName)s] %(message)s")

    debugfile_handler = logging.FileHandler(log_file+"_debug",mode="w")
    debugfile_handler.setLevel(logging.DEBUG)
    debugfile_handler.setFormatter(detail_formatter)

    infofile_handler = logging.FileHandler(log_file+"_info",mode="w")
    infofile_handler.setLevel(logging.INFO)
    infofile_handler.setFormatter(brief_formatter)

    errorfile_handler = logging.FileHandler(log_file+"_error",mode="w")
    errorfile_handler.setLevel(logging.ERROR)
    errorfile_handler.setFormatter(detail_formatter)

    main_logger.addHandler(debugfile_handler)
    main_logger.addHandler(infofile_handler)
    main_logger.addHandler(errorfile_handler)

class check_file():
    def __init__(self,t,config):
        self.t=t
        self.t_pre=self.t-1
        self.t_premon=self.t-31
        self.config=config
        self.site_list=read_sitelist(f"{dir['sys']}/site_list")

        self.gnss_files={"nav":"",
                         "nav_pre":"",
                         "sp3":"",
                         "sp3_pre":"",
                         "dcb":"",
                         "snx":"",
                         "obs":"",
                         "slr":""}

        self.gnss_files['nav']=nav_file(self.t,self.config)
        self.gnss_files['nav_pre']=nav_file(self.t_pre,self.config)
        self.gnss_files['sp3']=sp3_file(self.t,self.config,'cod',1)
        self.gnss_files['sp3_pre']=sp3_file(self.t_pre,self.config,'cod',1)
        self.gnss_files['snx']=snx_file(self.t-31,self.config)
        self.gnss_files['dcb']=dcb_file(self.t_premon,self.config)
        self.gnss_files['obs']=obs_file(self.t,self.site_list,self.config,1)
        self.gnss_files['slr']=slr_file(self.t,self.config)

        self.nav_dir = config.nav_dir(self.t)
        self.nav_pre_dir = config.nav_dir(self.t_pre)
        self.dcb_dir = config.dcb_dir(self.t_premon)
        self.snx_dir = config.snx_dir(self.t-31)
        self.obs_dir = config.obs_dir(self.t)
        self.sp3_dir = config.sp3_dir(self.t)
        self.sp3_pre_dir = config.sp3_dir(self.t_premon)
        self.slr_dir = config.slr_dir()
    
    def check_obs(self):
        count=0
        files = [f for f in os.listdir(self.obs_dir)]
        for f in files:
            if os.path.splitext(f)[1]==f'.{self.t.str_yr()}o':
                count+=1
        if count > 60 :
            logger.info(f"Enough obs files for {self.t.year()} {self.t.doy()}, {count} sites!")
        else:
            logger.error(f"Not enough obs files for {self.t.year()} {self.t.doy()}!")
            exit(1)

    def check_nav(self):
        nav=[]
        nav.append(self.nav_dir+'/'+self.gnss_files['nav'].src_files[2])
        nav.append(self.nav_pre_dir+'/'+self.gnss_files['nav_pre'].src_files[2])
        if os.path.exists(nav[0]) and os.path.exists(nav[1]):
            logger.info(f"Nav and nav_pre exist for {self.t.year()} {self.t.doy()}!")
        else:
            logger.error(f"Lack nav file for {self.t.year()} {self.t.doy()}!")
            exit(1)
    
    def check_sp3(self):
        sp3=[]
        sp3.append(self.sp3_dir+'/'+self.gnss_files['sp3'].src_files[0])
        sp3.append(self.sp3_pre_dir+'/'+self.gnss_files['sp3_pre'].src_files[0])
        if os.path.exists(sp3[0]) and os.path.exists(sp3[1]):
            logger.info(f"Sp3 and sp3_pre exist for {self.t.year()} {self.t.doy()}!")
        else:
            logger.error(f"Lack sp3 file for {self.t.year()} {self.t.doy()}!")
            #exit(1)

    def check_dcb(self):
        dcb=[]
        dcb.append(self.dcb_dir+'/'+self.gnss_files['dcb'].src_files[0])
        dcb.append(self.dcb_dir+'/'+self.gnss_files['dcb'].src_files[1])
        dcb.append(self.dcb_dir+'/'+self.gnss_files['dcb'].src_files[2])
        if os.path.exists(dcb[0]) and os.path.exists(dcb[1]) and os.path.exists(dcb[2]):
            logger.info(f"DCB exists for {self.t_premon.year()} {self.t_premon.month()}!")
        else:
            logger.error(f"Lack dcb file for {self.t_premon.year()} {self.t_premon.month()}!")
            #exit(1)

    def check_snx(self):
        if os.path.exists(self.snx_dir+'/'+self.gnss_files['snx'].src_files[0]):
            logger.info(f"Snx exists for {self.t.year()} {self.t.month()}!")
        else:
            logger.error(f"Lack snx file for {self.t.year()} {self.t.month()}!")
            #exit(1)

    def check_slr(self):
        pass
        if os.path.exists(self.slr_dir+'/'+self.gnss_files['slr'].src_files[0]):
            logger.info(f"Slr exists for {self.t.year()} {self.t.month()}!")
        else:
            logger.error(f"Lack slr file for {self.t.year()} {self.t.month()}!")

def run_check(t,count):
    for i in range(count):
        if i != 0:
            t.add(1)
        logger.info(f"Begin check {t.year()} {t.doy()}......")
        config=data_config(f"{dir['sys']}/pod_config_cs.ini")
        
        check=check_file(t,config)
        check.check_obs()
        check.check_nav()
        check.check_dcb()
        check.check_snx()
        check.check_sp3()

def glo_id(obs_file,sys_path=dir['sys']):
    out_file=f"{sys_path}/GLO_ID"
    cmd=f"grep -oP 'R10.*R11'  {obs_file} > {out_file}"
    os.system(cmd)
    with open(out_file, 'r') as f1:
        list1 = f1.readlines()
        for i in range(0, len(list1)):
            list1[i] = list1[i].strip('\n')
        id = list1[0].split( )
    os.remove(out_file)

    #edit sat_parameters_new
    if id[1]=='-7':
        os.system(f"sed -i 's#R723                 R10                  2020038:00000 0000000:00000 2007-065C  1415.00   0.250  -5#R723                 R10                  2020038:00000 0000000:00000 2007-065C  1415.00   0.250  -7#g' {sys_path}/sat_parameters_new")
        os.system(f"sed -i 's#R10                  R723                 2020038:00000 0000000:00000 2007-065C  1415.00   0.250  -5#R10                  R723                 2020038:00000 0000000:00000 2007-065C  1415.00   0.250  -7#g' {sys_path}/sat_parameters_new")
    elif id[1]=='-5':
        os.system(f"sed -i 's#R723                 R10                  2020038:00000 0000000:00000 2007-065C  1415.00   0.250  -7#R723                 R10                  2020038:00000 0000000:00000 2007-065C  1415.00   0.250  -5#g' {sys_path}/sat_parameters_new")
        os.system(f"sed -i 's#R10                  R723                 2020038:00000 0000000:00000 2007-065C  1415.00   0.250  -7#R10                  R723                 2020038:00000 0000000:00000 2007-065C  1415.00   0.250  -5#g' {sys_path}/sat_parameters_new")
    logger.info(f"ID of glonass is {id[1]}, edit sat_parameters_new finished!")

def trimcor_obs(year,doy):
    t=gnss_time(year,doy)
    trimcor_path=dir['bin_pod']
    
    FP=filter_pod(t,dir)
    #FP.get_rinex_version()

    osb_dir=f"{dir['obs']}/{t.year():04}/{t.doy():03}"
    nav_dir=f"{dir['nav']}/{t.year():04}/{t.doy():03}"
    if os.path.exists(osb_dir):
        logger.info(f"Begin trimcor of {t.year()} {t.doy()}......")
        os.chdir(osb_dir)
        
        obsFiles = [f for f in os.listdir(osb_dir) if os.path.isfile(osb_dir+'/'+f) and os.path.splitext(f)[1]==f'.{t.str_yr()}o']
        #glo_id(obsFiles[0])

        copyfile(f"{dir['sys']}/sat_parameters_new","sat_parameters_new", True)
        copyfile(f"{dir['sys']}/file_table","file_table",True)
        copyfile(f"{nav_dir}/brdm{t.doy():03}0.{t.str_yr()}p",f"brdm{t.doy():03}0.{t.str_yr()}p",True)
        os.system(f"sed -i '/I0/,+7d' brdm{t.doy():03}0.{t.str_yr()}p")
        os.system(f"sed -i '/I1/,+7d' brdm{t.doy():03}0.{t.str_yr()}p")
        os.system(f"sed -i '/I2/,+7d' brdm{t.doy():03}0.{t.str_yr()}p") 
        os.system(f"sed -i '/R25/,+3d' brdm{t.doy():03}0.{t.str_yr()}p") 
        os.system(f"sed -i '/R26/,+3d' brdm{t.doy():03}0.{t.str_yr()}p")        
        if not os.path.exists(f'brdm{t.doy():03}0.{t.str_yr()}p'):
            logger.error ('No nav file for trimcor!')
            exit(1)
        
        cmd_trimcor_obs=[]
        for i in range(len(obsFiles)):
            if not os.path.exists(f'{obsFiles[i]}.orig'):
                cmd_trimcor_obs.append(f'{trimcor_path}/trimcor {obsFiles[i]} -rnxn brdm{t.doy():03}0.{t.str_yr()}p')
            else:
                logger.info (f'{obsFiles[i]}.orig already exists skip it.')
        return cmd_trimcor_obs
    else:
        logger.info(f'No obs of {t.year():04} {t.doy():03}, skip this day.')

def multi_cmd(cmd_list):        
    for i in range(len(cmd_list)):
        res = os.system(cmd_list[i])
        if res != 0:
            logger.error(f"{cmd_list[i]} failed, please check!")

def trimcor_multi(year,doy):
    cmd_trimcor_obs=trimcor_obs(year,doy)
    new_list=list_of_groups(cmd_trimcor_obs,2)

    thread=len(new_list)
    if thread != 0 :
        with ThreadPoolExecutor(max_workers=thread) as pool:    
            all_works=[pool.submit(multi_cmd,new_list[i]) for i in range(thread)]
            wait(all_works,return_when=ALL_COMPLETED)
    else:
        logger.info('No need to trimcor!')

def ftpdowns_main(t,obs_dir):
    '''mainly for download obs files'''
    if os.path.exists(obs_dir):
        obsFiles=[f for f in os.listdir(obs_dir)]
    else:
        obsFiles=[]
    if not os.path.exists(obs_dir) or len(obsFiles) <= 80:
        os.chdir(dir['bin_pod']+'/ftpdowns')
        if os.path.exists('cfg/FtpDaily.conf') and os.path.exists('cfg/FtpDailySour.conf'):
            os.system(f"sed -i 's#^Time = .*#Time = {t.year():04}-{t.month():02}-{t.day():02}-01#' cfg/FtpDaily.conf")
            os.chdir('bin')
            logger.info(f"Begin download obs data of {t.year():04}-{t.month():02}-{t.day():02}......")
            os.system('./FtpDaily')
            logger.info("Download finished, begin sort......")
        else:
            logger.info("Lack config file, can't start ftpdown!")
            exit(1)
    else:
        logger.info(f"Enough obs files, skip download!")

def download_main(year,doy,pod_type):
    if pod_type == 'tool':
        t=gnss_time(year,doy)
    elif pod_type == 'scheduler':
        gmt = time.gmtime()
        control = 1
        t = gnss_time(gmt.tm_year,gmt.tm_yday-control)

    t_pre = t - 1
    t_post = t + 1
    t_preweek = t - 16

    set_download_log(t)
    config = data_config(f"{dir['sys']}/pod_config_cs.ini")
    site_list = read_sitelist(f"{dir['sys']}/site_list")
    obs_dir = config.obs_dir(t)

    gnss_files={"nav":"",
                "nav_pre":"",
                "nav_post":"",
                "sp3":"",
                "sp3_pre":"",
                "sp3_post":"",
                "sp3_early":"",
                "dcb":"",
                "snx":"",
                "obs":"",
                "slr":"",
                "clk":""}

    gnss_files['nav']=nav_file(t,config)
    gnss_files['nav_pre']=nav_file(t_pre,config)
    gnss_files['nav_post']=nav_file(t_post,config)
    gnss_files['snx']=snx_file(t-31,config,time_length=31)
    gnss_files['dcb']=dcb_file(t-31,config)
    gnss_files['obs']=obs_file(t,site_list,config,source="mgex")
    gnss_files['slr']=slr_file(t,config)
    
    logger.info(f"Begin download data of {t.year()}-{t.month()}-{t.day()}......")
    if pod_type == 'tool':
        if os.path.exists(obs_dir):
            obsFiles = [f for f in os.listdir(obs_dir) if os.path.isfile(obs_dir + '/' + f) and os.path.splitext(f)[1]==f'.{t.str_yr()}o']
            if len(obsFiles) < 85:
                gnss_files['obs'].download(thread_num=10)
            else:
                logger.info('Enough obs files, skip download!')
        else:
            gnss_files['obs'].download(thread_num=10)
    else:
        gnss_files['obs'].download(thread_num=10)
    gnss_files['nav'].download()
    gnss_files['nav_pre'].download()
    gnss_files['snx'].download()
    gnss_files['dcb'].download()
    gnss_files['slr'].download(overwrite=True)

    #'''download obs by ftpdown'''
    #ftpdowns_main(t,obs_dir)
    #'''unzip & rename & crx2rnx obs files'''
    #if os.path.exists(obs_dir):
    #    obsFiles=[f for f in os.listdir(obs_dir) if os.path.splitext(f)[1]==f'.{t.str_yr()}o']
    #else:
    #    obsFiles=[]
    #
    #if not os.path.exists(obs_dir) or len(obsFiles) <= 80:
    #    zipFiles=[f for f in os.listdir(obs_dir) if os.path.splitext(f)[1]=='.gz']
    #    for crx in zipFiles:
    #        if not crx[0:4].lower() in site_list:
    #            os.remove(obs_dir+'/'+crx)
    #    os.chdir(obs_dir)
    #
    #    zipFiles=[f for f in os.listdir(obs_dir) if os.path.splitext(f)[1]=='.gz']
    #
    #    new_list=list_of_groups(zipFiles,2)
    #    thread=len(new_list)
    #    if not thread == 0:
    #        with ThreadPoolExecutor(max_workers=thread) as pool:    
    #            all_works=[pool.submit(crx2rnx,obs_dir,new_list[i]) for i in range(thread)]
    #            normal_end = True
    #            for future in concurrent.futures.as_completed(all_works):
    #                try:
    #                    res = future.result()
    #                except Exception as e:
    #                    normal_end = False
    #                    logger.exception("Crx2rnx obs Thread Process fail! ")
    #
    #        #if  normal_end==False:
    #        #    raise RuntimeError("Some crx2rnx obs Thread Fail! Checkt the Log File!")
    #
    #    orgFiles=[f for f in os.listdir(obs_dir) if os.path.splitext(f)[1]==f'.{t.str_yr()}d']
    #    for org in orgFiles:
    #        os.remove(obs_dir+'/'+org)
    #else:
    #    logger.info(f"Enough obs files, skip crx2rnx!")
    '''trimcor obs files'''
    trimcor_multi(t.year(),t.doy())

    for sp3_ac in info['ac_list']:
        logger.info(f"Begin download sp3 files of {t.year()} {t.doy()} from {sp3_ac}......")
        gnss_files['clk_pre'] = clk_file(t - 13,config,'cod',2)
        gnss_files['clk'] = clk_file(t,config,'cod',2)
        gnss_files['sp3'] = sp3_file(t,config,sp3_ac,1)
        gnss_files['sp3_pre'] = sp3_file(t_pre,config,sp3_ac,1)
        gnss_files['sp3_post'] = sp3_file(t_post,config,sp3_ac,1)
        gnss_files['sp3_early'] = sp3_file(t_preweek,config,sp3_ac,3)
        if pod_type == 'tool':
            gnss_files['nav_post'].download()
            gnss_files['sp3'].download()
            gnss_files['sp3_pre'].download()
            gnss_files['sp3_post'].download()
            gnss_files['clk'].download()
        if pod_type == 'scheduler':
            gnss_files['sp3_early'].download()
            gnss_files['clk_pre'].download()

    logger.info("Download data finished!")

def crx2rnx(obs_dir,zip_list):
    for zipobs in zip_list:
        uncompressfile(f"{obs_dir}/{zipobs}",delete_zip=True)
        crx=f"{zipobs[:-7]}.crx"
        os.system(f"mv {crx} {crx[0:4].lower()}{crx[16:19]}0.{crx[14:16]}d")
        os.system(f"{dir['bin_pod']}/crx2rnx -f {crx[0:4].lower()}{crx[16:19]}0.{crx[14:16]}d")
    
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

if __name__ == "__main__":
    pass

