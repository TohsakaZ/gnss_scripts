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

logger = logging.getLogger("main.ultra_pod_prepare")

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
        
class Prepare_data():
    def __init__(self,utc,igu_cf):
        self.t=utc.t
        self.hour=utc.hour
        self.t=self.t-1
        self.thread=10

        data,proj,config=igu_cf.read_config()
        self.sys_dir=proj['sys_dir']
        self.bin_pod=proj['bin_pod']
        self.sys_dir=proj['sys_dir']
        self.obs_dir=data['obs_dir']
        self.nav_dir=data['nav_dir']
        self.mixnav=data['mixnav']
        self.mixobs=data['mixobs']
        self.zipnav=data['zipnav']
        self.zipobs=data['zipobs']
        
    def rm_nav_I(self,navFile):
        os.system(f"sed -i '/I0/,+7d' {navFile}")
        os.system(f"sed -i '/I1/,+7d' {navFile}")
        os.system(f"sed -i '/I2/,+7d' {navFile}")
        logger.info(f"Remove I of {navFile}.")

    def trimcor_obs(self):
        FP=filter_pod(self.t,'',self.obs_dir,'')
        FP.get_rinex_version()

        if os.path.exists(self.obs_dir):
            logger.info(f"Begin trimcor of {self.t.year()} {self.t.doy()}......")
            os.chdir(self.obs_dir)
            obsFiles = [f for f in os.listdir(self.obs_dir) if os.path.isfile(f) and os.path.splitext(f)[1]==f'.{self.t.str_yr()}o']
            #glo_id(obsFiles[0],sys_path=self.sys_dir)
            self.rm_nav_I(f"{self.nav_dir}/brdm{self.t.doy():03}0.{self.t.str_yr()}p")    
            copyfile(f"{self.sys_dir}/sat_parameters_new",f"{self.obs_dir}/sat_parameters_new", True)
            copyfile(f"{self.sys_dir}/file_table",f"{self.obs_dir}/file_table",True)
            copyfile(f"{self.nav_dir}/brdm{self.t.doy():03}0.{self.t.str_yr()}p",f"{self.obs_dir}/brdm{self.t.doy():03}0.{self.t.str_yr()}p",True)
            
            if not os.path.exists(f'{self.obs_dir}/brdm{self.t.doy():03}0.{self.t.str_yr()}p'):
                logger.error ('No nav file for trimcor!')
                exit(1)

            for i in range(len(obsFiles)):
                if not os.path.exists(f'{self.obs_dir}/{obsFiles[i]}.orig'):
                    res=os.system(f'{self.bin_pod}/trimcor {self.obs_dir}/{obsFiles[i]} -rnxn {self.obs_dir}/brdm{self.t.doy():03}0.{self.t.str_yr()}p')
                    if res != 0:
                        os.remove(self.obs_dir+'/'+obsFiles[i]+'.orig')
                else:
                    logger.info (f'{obsFiles[i]}.orig already exists skip it.')
        else:
            logger.info(f'No obs of {self.t.year():04} {self.t.doy():03}, skip this day.')

    def merge_nav(self,time_length=24):
        #unzip nav files
        #gnss_t=self.t+1
        #get_all_navzip(self.zipnav,f'{self.nav_dir}/navlist_zip')
        #split_file(f'{self.nav_dir}/navlist_zip',10)
        #cmd_unzip_nav=f"csh /home/iGMAS/project/pod_ultra/work02/sh_unzip_nav {gnss_t.year()} {gnss_t.doy()} {self.zipnav}/{gnss_t.year()}/{gnss_t.doy()}/{self.hour}/site {self.mixnav}/"
        #os.system(cmd_unzip_nav)

        cp_unzip_nav(self.t+1,f'{self.zipnav}/{(self.t+1).year():04}/{(self.t+1).doy():03}',self.mixnav,dst_time=False)

        get_all(self.mixnav,f'{self.nav_dir}/navlist')
        cmd_merge_nav=f"{self.bin_pod}/check_rnxnav -listfile {self.nav_dir}/navlist -time {self.t.year()} {self.t.doy()} {self.hour} {time_length} -ver 3.03 -out {self.nav_dir}/brdm{self.t.doy():03}0.{self.t.str_yr()}p > {self.nav_dir}/check_rnxnav.log"
        os.system(cmd_merge_nav)

    def merge_obs(self):
        if not os.path.exists(self.obs_dir):
            os.makedirs(self.obs_dir)

        site_list=cp_convert_obs(utc,f'{self.sys_dir}/site_list',f'{self.zipobs}/{(self.t+1).year():04}/{(self.t+1).doy():03}',self.mixobs,dst_time=False)

        #site_list=read_sitelist(f'{self.sys_dir}/site_list')
        all_obshour=[]
        input_list=[]
        output=[]
        letter_list=string.ascii_lowercase
        gnss_t=self.t+1
        for i in range(len(site_list)):
            inpFile=''
            for j in range(self.hour,24):
                inpFile+=f"{self.mixobs}/{site_list[i]}{self.t.doy():03}{letter_list[j]}.{self.t.str_yr()}o "
            if self.hour != 0:
                for k in range(self.hour):
                    inpFile+=f"{self.mixobs}/{site_list[i]}{gnss_t.doy():03}{letter_list[k]}.{self.t.str_yr()}o "
            input_list.append(inpFile)
            output.append(f"{site_list[i]}{self.t.doy():03}.{self.t.str_yr()}o")
        
        cmd_merge_obs=[]
        for inp in input_list:
            cmd_merge_obs.append(f"{self.bin_pod}/gfzrnx -vo 3 -finp {inp} -fout {self.obs_dir}/{output[i]} -f -q -prn G01-32,E01-36,C01-37,R01-26")
        return cmd_merge_obs

    def merge_obs_multi(self):
        cmd_merge_obs=self.merge_obs()
        new_list=bisector_list(cmd_merge_obs,self.thread)
        cmdd=[]

        with ThreadPoolExecutor(max_workers=10) as pool:    
            all_works=[pool.submit(os.system,new_list[i]) for i in range(self.thread)]
            normal_end = True
            for future in concurrent.futures.as_completed(all_works):
                try:
                    res = future.result()
                except Exception as e:
                    normal_end = False
                    logger.exception("Merge obs Thread Process fail! ")
    
        if  normal_end==False:
            raise RuntimeError("Some merge obs Thread Fail! Checkt the Log File!")

    def merge_obs_perl(self,time_length=24):
        if not os.path.exists(self.obs_dir):
            os.makedirs(self.obs_dir)
        os.system(f"csh /home/iGMAS/project/pod_ultra/work02/sh_merge {self.t.year()} {self.t.doy()} {self.hour} {time_length} {self.mixobs} {self.obs_dir}")
        #print (f"csh /home/iGMAS/project/pod_ultra/work02/sh_merge {self.t.year()} {self.t.doy()} {self.hour} {time_length} {self.mixobs} {self.obs_dir}")

    def prepare_perl(self):
        cmd_unzip = f"csh /home/iGMAS/project/pod_ultra/work02/sh_cp_convert {self.t.year()} {self.t.doy()} {self.hour} {self.zipobs} {self.mixobs}/"
        self.merge_obs_perl()
        self.merge_nav()
        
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
    prep=Prepare_data(utc,igu_cf)
    prep.merge_nav()
    prep.merge_obs_multi()
    #prep.merge_obs_perl()
    prep.trimcor_obs()
    tb_main(utc)

