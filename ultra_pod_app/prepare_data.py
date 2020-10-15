#-*- coding-f:utf-8 -*-

import os
import time
import logging
import string
import concurrent.futures
from concurrent.futures import ThreadPoolExecutor
from utils.gnss_time import gnss_time
from utils.cp_unzip_nav import cp_unzip_nav
from utils.cp_convert_obs import cp_convert_obs
from ultra_pod_app.ultra_pod_config import igu_config
from utils.file_operation import copyfile,read_sitelist
from ultra_pod_app.tb_log import tb_main
from pod_app.filter import filter_pod
from pod_app.download_gnss import glo_id
from utils.gnss_file import dcb_file,snx_file,sp3_file,slr_file

logger = logging.getLogger("main.ultra_pod_prepare")

def set_pod_log(utc,jour_dir):
    if not os.path.exists(jour_dir):
        os.makedirs(jour_dir)

    log_file = f"{jour_dir}/ultrapod_{utc.t.year():04}{utc.t.doy():03}_{utc.hour:02}_prepare.log"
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

class utc_time():
    def __init__(self, *args): 
        try:
            args = [tar for tar in args]
        except Exception as e:
            raise ValueError("Input arugments error!")

        if len(args) == 0:
            gmt = time.gmtime()
            self.t=gnss_time(gmt.tm_year,gmt.tm_yday) 
            self.hour=int(gmt.tm_hour/2)*2
        elif len(args) == 1:
            self.t=args[0]
            self.hour=int(gmt.tm_hour/2)*2
        elif len(args) == 2:
            self.t=args[0]
            self.hour=args[1]
        else:
            raise ValueError("Wrong input number, input arguments should not more than 2!") 
    
def hour_sub(t,hour):    
    #only for subtract 1 hour       
    if hour == 0:
        hour = 23
        t=t-1
    else:
        hour=hour-1
    uct_sub=utc_time(t,hour)
    return uct_sub

def hour_add(t,hour):
    #only for add 1 hour      
    if hour == 23:
        hour = 0
        t=t+1
    else:
        hour = hour+1
    uct_add=utc_time(t,hour)
    return uct_add

def rm_nav_I(navFile):
    os.system(f"sed -i '/I0/,+7d' {navFile}")
    os.system(f"sed -i '/I1/,+7d' {navFile}")
    os.system(f"sed -i '/I2/,+7d' {navFile}")
    logger.info(f"Remove I of {navFile}.")      

class Prepare_data():
    def __init__(self,utc,igu_cf):
        self.t=utc.t-1
        self.hour=utc.hour
        self.thread=10

        data,proj,config=igu_cf.read_config()
        self.config=config
        self.sys_dir=proj['sys_dir']
        self.ac_list=proj['AC']
        self.bin_pod=proj['bin_pod']
        self.sys_dir=proj['sys_dir']
        self.obs_dir=data['obs_dir']
        self.nav_dir=data['nav_dir']
        self.mixnav=data['mixnav']
        self.mixobs=data['mixobs']
        self.zipnav=data['zipnav']
        self.zipobs=data['zipobs']
        
    def download_other(self):
        gnss_files={"sp3":"",
            "dcb":"",
            "snx":"",
            "slr":""}

        gnss_files['snx']=snx_file(self.t-31,self.config)
        gnss_files['dcb']=dcb_file(self.t-31,self.config)
        gnss_files['slr']=slr_file(self.t,self.config)

        logger.info(f"Begin download SNX & DCB & SLR data of {self.t.year()}-{self.t.month():02}-{self.t.day():02}......")
        #if self.hour == 0:
        gnss_files['snx'].download()
        gnss_files['dcb'].download()
        if self.hour == 0:
            gnss_files['slr'].download(overwrite=True)

        for sp3_ac in self.ac_list:
            logger.info(f"Begin download sp3 files of {self.t.year()}-{self.t.month():02}-{self.t.day():02} from {sp3_ac}......")
            gnss_files['sp3']=sp3_file(self.t-16,self.config,sp3_ac,3)
            if self.hour == 0:
                gnss_files['sp3'].download()

    def trimcor_obs(self):
        FP=filter_pod(self.t,'',self.obs_dir,'')
        FP.get_rinex_version()

        if os.path.exists(self.obs_dir):
            logger.info(f"Begin trimcor of {self.t.year()} {self.t.doy()}......")
            os.chdir(self.obs_dir)
            obsFiles = [f for f in os.listdir(self.obs_dir) if os.path.isfile(f) and os.path.splitext(f)[1]==f'.{self.t.str_yr()}o']
            #glo_id(obsFiles[0],sys_path=self.sys_dir)
            rm_nav_I(f"{self.nav_dir}/brdm{self.t.doy():03}0.{self.t.str_yr()}p")    
            copyfile(f"{self.sys_dir}/sat_parameters_new",f"{self.obs_dir}/sat_parameters_new", True)
            copyfile(f"{self.sys_dir}/file_table",f"{self.obs_dir}/file_table",True)
            copyfile(f"{self.nav_dir}/brdm{self.t.doy():03}0.{self.t.str_yr()}p",f"{self.obs_dir}/brdm{self.t.doy():03}0.{self.t.str_yr()}p",True)
            
            if not os.path.exists(f'{self.obs_dir}/brdm{self.t.doy():03}0.{self.t.str_yr()}p'):
                logger.error ('No nav file for trimcor!')
                exit(1)
            
            cmd_trimcor_obs=[]
            for i in range(len(obsFiles)):
                if not os.path.exists(f'{self.obs_dir}/{obsFiles[i]}.orig'):
                    cmd_trimcor_obs.append(f'{self.bin_pod}/trimcor {self.obs_dir}/{obsFiles[i]} -rnxn {self.obs_dir}/brdm{self.t.doy():03}0.{self.t.str_yr()}p')
                else:
                    logger.info (f'{obsFiles[i]}.orig already exists, skip it.')
            logger.info(f"This hour has {len(cmd_trimcor_obs)} sites!")
            return cmd_trimcor_obs
        else:
            logger.info(f'No obs of {self.t.year():04} {self.t.doy():03}, skip this day.')

    def trimcor_multi(self):
        cmd_trimcor_obs=self.trimcor_obs()
        new_list=bisector_list(cmd_trimcor_obs,self.thread)

        if len(new_list) == self.thread:
            with ThreadPoolExecutor(max_workers=10) as pool:    
                all_works=[pool.submit(self.multi_cmd,new_list[i]) for i in range(self.thread)]
                normal_end = True
                for future in concurrent.futures.as_completed(all_works):
                    try:
                        res = future.result()
                    except Exception as e:
                        normal_end = False
                        logger.exception("Trimcor obs Thread Process fail! ")

            if  normal_end==False:
                raise RuntimeError("Some trimcor obs Thread Fail! Checkt the Log File!")

    def merge_nav(self,time_length=24):
        utc = hour_sub(self.t+1,self.hour)
        #cp_unzip_nav(utc.t,f'{self.zipnav}/{utc.t.year():04}/{utc.t.doy():03}/{utc.hour:02}',self.mixnav,dst_time=False)
        get_all(self.mixnav,f'{self.nav_dir}/navlist')
        if not os.path.exists(f"{self.nav_dir}/brdm{self.t.doy():03}0.{self.t.str_yr()}p"):
            logger.info("No nav file, begin merge nav......")
            cmd_merge_nav=f"{self.bin_pod}/check_rnxnav -listfile {self.nav_dir}/navlist -time {self.t.year()} {self.t.doy()} {self.hour} {time_length} -ver 3.03 -out {self.nav_dir}/brdm{self.t.doy():03}0.{self.t.str_yr()}p > {self.nav_dir}/check_rnxnav.log"
            os.system(cmd_merge_nav)
        else:
            logger.info(f"{self.nav_dir}/brdm{self.t.doy():03}0.{self.t.str_yr()}p already exists, skip merge!")

    def merge_obs(self):
        if not os.path.exists(self.obs_dir):
            os.makedirs(self.obs_dir)

        utc = hour_sub(self.t+1,self.hour)
        #site_list=cp_convert_obs(utc,f'{self.sys_dir}/site_list',f'{self.zipobs}/{utc.t.year():04}/{utc.t.doy():03}/{utc.hour:02}',self.mixobs,dst_time=False)

        site_list=read_sitelist(f'{self.sys_dir}/site_list')
        all_obshour=[]
        input_list=[]
        output=[]
        letter_list=string.ascii_lowercase
        gnss_t=self.t+1

        for i in range(len(site_list)):
            count=0
            inpFile=''
            for j in range(self.hour,24): 
                tempfile=f"{self.mixobs}/{site_list[i]}{self.t.doy():03}{letter_list[j]}.{self.t.str_yr()}o"
                if os.path.exists(tempfile):
                    count=count+1
                    inpFile+=f"{tempfile} "
            if self.hour != 0:
                for k in range(self.hour):
                    tempfile=f"{self.mixobs}/{site_list[i]}{gnss_t.doy():03}{letter_list[k]}.{self.t.str_yr()}o"
                    if os.path.exists(tempfile):
                        count=count+1
                        inpFile+=f"{tempfile} "
            if count >= 12:
                input_list.append(inpFile)
                output.append(f"{site_list[i]}{self.t.doy():03}0.{self.t.str_yr()}o")
        
        cmd_merge_obs=[]
        for i in range(len(input_list)):
            if not os.path.exists(f"{self.obs_dir}/{output[i]}"):
                cmd_merge_obs.append(f"{self.bin_pod}/gfzrnx -vo 3 -finp {input_list[i]} -fout {self.obs_dir}/{output[i]} -f -q -prn G01-32,E01-36,C01-37,R01-26")
            else:
                logger.info(f"{output[i]} already exists, skip this site!")
        logger.info(f"This hour has {len(cmd_merge_obs)} sites!")
        return cmd_merge_obs

    def multi_cmd(self,cmd_list):        
        for i in range(len(cmd_list)):
            res=os.system(cmd_list[i])
            if res != 0:
                logger.error(f"{cmd_list[i]} failed, please check!")

    def merge_obs_multi(self):
        cmd_merge_obs=self.merge_obs()
        new_list=bisector_list(cmd_merge_obs,self.thread)

        if len(new_list) == self.thread:
            with ThreadPoolExecutor(max_workers=10) as pool:    
                all_works=[pool.submit(self.multi_cmd,new_list[i]) for i in range(self.thread)]
                normal_end = True
                for future in concurrent.futures.as_completed(all_works):
                    try:
                        res = future.result()
                    except Exception as e:
                        normal_end = False
                        logger.exception("Merge obs Thread Process fail! ")

            if  normal_end==False:
                raise RuntimeError("Some merge obs Thread Fail! Checkt the Log File!")
        
def get_all(path,outfile):
    path_list = []
    paths = os.listdir(path) 
    for i in paths:
        com_path = os.path.join(path,i)
        if os.path.isdir(com_path):
            get_all(com_path) 
        elif os.path.isfile(com_path):
            path_list.append(com_path)  

    with open(outfile, 'w') as f:
        for obs in path_list:
            f.write(f'{obs}\n')
    
def get_all_navzip(path,outfile):
    path_list = []
    paths = os.listdir(path) 
    for i in paths:
        com_path = os.path.join(path,i)
        if os.path.isdir(com_path):
            get_all(com_path) 
        elif os.path.isfile(com_path) and '01H_MN.rnx.gz' in str(com_path):
            path_list.append(com_path)  

    with open(outfile, 'w') as f:
        for navzip in path_list:
            f.write(f'{navzip}\n')

def split_file(fname,number): 
    if 'site' in fname and 'list' in fname:
        site_list=read_sitelist(fname)
    else:
        site_list=[]
        with open(fname,'r') as f:
            site_list = f.readlines()         
        for i in range(len(site_list)):
            site_list[i]=site_list[i].strip()
             
    new_list=bisector_list(site_list,number)
    for i in range(number):
        outfile=f'{fname}_{i:02}'
        with open(outfile, 'w') as f:
            for navzip in new_list[i]:
                f.write(f'{navzip}\n')

def bisector_list(tabulation:list,num:int):
    new_list = []

    '''列表长度大于等于份数'''
    if len(tabulation)>=num:
        '''remainder:列表长度除以份数，取余'''
        remainder = len(tabulation)%num
        if remainder == 0:
            '''merchant:列表长度除以分数'''
            merchant = int(len(tabulation) / num)
            '''将列表平均拆分'''
            for i in range(1,num+1):
                if i == 1:
                    new_list.append(tabulation[:merchant])
                else:
                    new_list.append(tabulation[(i-1)*merchant:i*merchant])
            return new_list
        else:
            '''merchant：列表长度除以分数 取商'''
            merchant = int(len(tabulation)//num)
            '''remainder:列表长度除以份数，取余'''
            remainder = int(len(tabulation) % num)
            '''将列表平均拆分'''
            for i in range(1, num + 1):
                if i == 1:
                    new_list.append(tabulation[:merchant])
                else:
                    new_list.append(tabulation[(i - 1) * merchant:i * merchant])
                    '''将剩余数据的添加前面列表中'''
                    if int(len(tabulation)-i*merchant)<=merchant:
                        for j in tabulation[-remainder:]:
                            new_list[tabulation[-remainder:].index(j)].append(j)
            return new_list
    else:
        '''如果列表长度小于份数'''
        for i in range(1, len(tabulation) + 1):
            tabulation_subset = []
            tabulation_subset.append(tabulation[i - 1])
            new_list.append(tabulation_subset)
        return new_list

def prepare_navobs(utc):
    igu_cf=igu_config(utc)
    data,proj,config=igu_cf.read_config()
    set_pod_log(utc,proj['jour_dir'])
    prep=Prepare_data(utc,igu_cf)
    prep.download_other()
    prep.merge_nav()
    prep.merge_obs_multi()
    prep.trimcor_multi()
    #tb_main(utc)