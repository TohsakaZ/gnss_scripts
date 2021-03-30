#-*- coding-f:utf-8 -*-

import os
import time
import logging
import string
import concurrent.futures
from concurrent.futures import ThreadPoolExecutor,wait,ALL_COMPLETED
from ultra_pod_app.igu_turboedit import tb_main
from ultra_pod_app.igu_command import igu_cmd
from utils.run import run
from utils.gnss_file import dcb_file,snx_file,sp3_file,slr_file
from utils.download_hour import download_hour_main,ftpdowns_main,curldowns_main
from utils.file_operation import copyfile,read_sitelist,create_dir,removefile
from download_app.data import update_eop,update_eop_daily

logger = logging.getLogger("main.ultra_pod_prepare")

def set_pod_log(log_file):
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

def rm_nav_I(navFile):
    os.system(f"sed -i '/I0/,+7d' {navFile}")
    os.system(f"sed -i '/I1/,+7d' {navFile}")
    os.system(f"sed -i '/I2/,+7d' {navFile}")
    os.system(f"sed -i '/R25/,+3d' {navFile}") 
    os.system(f"sed -i '/R26/,+3d' {navFile}")

class igu_prepare():
    def __init__(self,utc,igu_config):
        self.utc = utc                           #time for today
        self.t = utc - 1                         #time for yesterday
        self.thread = 10

        self.config = igu_config
        self.sys_dir = self.config.sys_dir()
        self.ac_list = self.config.ac_list()
        self.bin_pod = self.config.pod_dir()

        self.work_dir = self.config.work_dir(self.utc)
        self.obs_dir = self.config.obs_dir(self.utc)
        self.nav_dir = self.config.nav_dir(self.utc)
        self.log_dir = self.config.log_dir(self.utc)
        self.mixnav = self.config.mixnav(self.utc)
        self.zipnav = self.config.zipnav()
        self.zipobs = self.config.zipobs()
        self.xml_dir = self.work_dir + '/xml'

    def download_main(self):
        gnss_files={"sp3":"",
            "dcb": dcb_file(self.t - 30, self.config),
            "snx": snx_file(self.t - 30, self.config),
            "slr": slr_file(self.t - 1, self.config)}

        if int(self.t.hour()) == 0:
            logger.info(f"Begin download snx dcb slr files of {self.utc.str_ymd()}......")
            gnss_files['snx'].download()
            gnss_files['dcb'].download()
            gnss_files['slr'].download(overwrite=True)
            for sp3_ac in self.ac_list:
                logger.info(f"Begin download sp3 files of {(self.t-15).str_ymd()} from {sp3_ac}......")
                gnss_files['sp3'] = sp3_file(self.t-15, self.config, sp3_ac, 3)
                gnss_files['sp3'].download()
            update_poleut(self.t,self.config)
        
        '''download obs and nav files'''
        '''download by ftp'''
        logger.info(f"Begin download hour obs and nav files from {self.utc.sub().sub().str_ymdh()}h to {self.utc.str_ymdh()}h......")
        ftpdowns_main(self.utc.sub().sub(),self.zipobs,self.zipnav,self.bin_pod)
        ftpdowns_main(self.utc.sub(),self.zipobs,self.zipnav,self.bin_pod)
        #'''download by curl'''
        #curldowns_main(self.utc.sub().sub(),self.zipobs,'obs')
        #curldowns_main(self.utc.sub().sub(),self.zipnav,'nav')
        #curldowns_main(self.utc.sub(),self.zipobs,'obs')
        #curldowns_main(self.utc.sub(),self.zipnav,'nav')
        #'''download by http'''
        #try:
        #    download_hour_main(self.utc.sub().sub(),'obs',self.zipobs,self.sys_dir+'/site_list',self.bin_pod,self.thread)
        #    download_hour_main(self.utc.sub().sub(),'nav',self.zipnav,'','',self.thread)
        #    download_hour_main(self.utc.sub(),'obs',self.zipobs,self.sys_dir+'/site_list',self.bin_pod,self.thread)
        #    download_hour_main(self.utc.sub(),'nav',self.zipnav,'','',self.thread)
        #except:
        #    logger.info('Download error! Try download again!')
        #    download_hour_main(self.utc.sub().sub(),'obs',self.zipobs,self.sys_dir+'/site_list',self.bin_pod,self.thread)
        #    download_hour_main(self.utc.sub().sub(),'nav',self.zipnav,'','',self.thread)
        #    download_hour_main(self.utc.sub(),'obs',self.zipobs,self.sys_dir+'/site_list',self.bin_pod,self.thread)
        #    download_hour_main(self.utc.sub(),'nav',self.zipnav,'','',self.thread)
        #else:
        #    pass

        #removefile(f'{self.zipobs}/.urs_cookies')
        #removefile(f'{self.zipnav}/.urs_cookies')

    def copy2mix(self,clear=False):
        '''mainly for copy nav file'''
        os.system(f"cp {self.zipnav}/*{self.utc.str_yeardoy()}*_MN.rnx {self.mixnav}")
        os.system(f"cp {self.zipnav}/*{self.t.str_yeardoy()}*_MN.rnx {self.mixnav}")
        
        ### clear old nav and obs hour files
        if clear:
            if self.utc.hour() == 0:
                os.system(f"rm -rf {self.zipnav}/*{(self.t-4).str_year()}{(self.t-2).str_doy()}*")
                os.system(f"rm -rf {self.zipobs}/*{(self.t-4).str_doy()}*")

    def trimcor_obs(self):
        navFile = f'brdm{self.t.doy():03}0.{self.t.str_yr()}p'
        if os.path.exists(self.obs_dir):
            obsFiles = [f for f in os.listdir(self.obs_dir) if os.path.splitext(f)[1]==f'.{self.t.str_yr()}o']

            rm_nav_I(f"{self.nav_dir}/{navFile}")    
            copyfile(f"{self.sys_dir}/sat_parameters_new",f"{self.obs_dir}/sat_parameters_new")
            copyfile(f"{self.sys_dir}/file_table",f"{self.obs_dir}/file_table")
            copyfile(f"{self.nav_dir}/{navFile}",f"{self.obs_dir}/{navFile}")
            
            if not os.path.exists(f'{self.obs_dir}/{navFile}'):
                logger.error ('No nav file for trimcor!')
                exit()
            
            cmd_trimcor_obs = []
            for i in range(len(obsFiles)):
                if not os.path.exists(f'{self.obs_dir}/{obsFiles[i]}.orig'):
                    cmd_trimcor_obs.append(f'{self.bin_pod}/trimcor {self.obs_dir}/{obsFiles[i]} -rnxn {self.obs_dir}/{navFile}')
                else:
                    logger.info (f'{obsFiles[i]}.orig already exists, skip trimcor!')
            return cmd_trimcor_obs
        else:
            logger.info(f'No obs of {self.t.year():04} {self.t.doy():03}, skip this day!')

    def merge_nav(self,time_length=24):  
        os.chdir(self.nav_dir)

        navFile = f'brdm{self.t.doy():03}0.{self.t.str_yr()}p'
        cmd_merge_nav = f"{self.bin_pod}/check_rnxnav -listfile {self.nav_dir}/navlist -time {self.t.year()} {self.t.doy()} {self.t.hour()} {time_length} -ver 3.03 -out {self.nav_dir}/{navFile} > {self.work_dir}/check_rnxnav.log"
        get_all(self.mixnav,f'{self.nav_dir}/navlist')

        if not os.path.exists(f"{self.nav_dir}/{navFile}"):
            logger.info("Begin merge nav file......")
            try:
                run(cmd_merge_nav)
            except:
                logger.error("Merge brdm failed, try to excute again!")
                get_all(self.mixnav,f'{self.nav_dir}/navlist')
                run(cmd_merge_nav)
            else:
                logger.info("Merge brdm success!")
                os.system(f"rm -rf {self.mixnav}")
        else:
            logger.info(f"{navFile} already exists, skip merge!")

    def merge_obs(self):
        site_list = read_sitelist(f'{self.sys_dir}/site_list')
        all_obshour = []
        input_list = []
        output = []
        letter_list = string.ascii_lowercase

        for i in range(len(site_list)):
            count = 0
            inpFile = ''
            for j in range(self.t.hour(),24): 
                tempfile = f"{self.zipobs}/{site_list[i]}{self.t.str_doy()}{letter_list[j]}.{self.t.str_yr()}o"
                if os.path.exists(tempfile):
                    count = count+1
                    inpFile+=f"{tempfile} "
            if self.utc.hour != 0:
                for k in range(self.utc.hour()):
                    tempfile=f"{self.zipobs}/{site_list[i]}{self.utc.doy():03}{letter_list[k]}.{self.utc.str_yr()}o"
                    if os.path.exists(tempfile):
                        count = count+1
                        inpFile+=f"{tempfile} "
            if count >= 12:
                input_list.append(inpFile)
                output.append(f"{site_list[i]}{self.t.str_doy()}0.{self.t.str_yr()}o")
        
        cmd_merge_obs=[]
        for i in range(len(input_list)):
            if not os.path.exists(f"{self.obs_dir}/{output[i]}"):
                cmd_merge_obs.append(f"{self.bin_pod}/gfzrnx -vo 3 -finp {input_list[i]} -fout {self.obs_dir}/{output[i]} -f -q -prn G01-32,E01-36,C01-37,R01-24")
            else:
                logger.info(f"{output[i]} already exists, skip merge!")
        return cmd_merge_obs

    def merge_obs_multi(self):
        '''
        1. merge obs by multi thread
        2. trimcor obs by multi thread
        '''
        os.chdir(self.obs_dir)
        logger.info("Begin merge obs file......")
        cmd_merge_obs = self.merge_obs()
        execute_multi(cmd_merge_obs,self.thread)

        logger.info("Begin trimcor obs file......")
        cmd_trimcor_obs = self.trimcor_obs()
        execute_multi(cmd_trimcor_obs,self.thread)

    def prepare_navobs(self):
        log_file = f"{self.config.journal_dir(self.utc)}/igu_{self.utc.str_yeardoy()}_{self.utc.str_hour()}_prepare.log"
        set_pod_log(log_file)

        create_dir(self.nav_dir)
        create_dir(self.obs_dir)
        create_dir(self.mixnav)
        create_dir(self.zipnav)
        create_dir(self.zipobs)
        create_dir(self.log_dir)
        create_dir(self.xml_dir)

        logger.info("-------------------Prepare Data------------------")
        os.chdir(self.work_dir)
        self.download_main()
        self.copy2mix(clear=True)
        self.merge_nav()
        self.merge_obs_multi()

        os.chdir(self.log_dir)
        command = igu_cmd(self.config.great_dir())
        tb_main(self.utc,self.config,command,self.xml_dir+'/turboedit12.xml')
        
def get_all(obj_dir,outfile):
    path_list = []
    paths = [f for f in os.listdir(obj_dir)]
    for i in paths:
        com_path = os.path.join(obj_dir,i)
        if os.path.isfile(com_path):
            path_list.append(com_path)  

    with open(outfile, 'w') as f:
        for obs in path_list:
            f.write(f'{obs}\n')

def multi_cmd(cmd_list):        
    for i in range(len(cmd_list)):
        run(cmd_list[i])

def execute_multi(cmd_list,thread):
    '''execute command by multi thread'''

    if len(cmd_list) > thread:
        new_list = list_of_groups(cmd_list,int(len(cmd_list)/thread))
        thread = min(len(new_list),thread)
        with ThreadPoolExecutor(max_workers=thread) as pool:    
            all_works = [pool.submit(multi_cmd,new_list[i]) for i in range(thread)]
            wait(all_works,return_when=ALL_COMPLETED)
    elif len(cmd_list) < thread and len(cmd_list) > 0:
        for cmd in cmd_list:
            os.system(cmd)
    else:
        logger.info("No process to execute!")
    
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

def update_poleut(t,config,daily=False):
    '''update poleut1'''
    os.chdir(config.eop_dir())
    update_eop(t,config)
    copyfile(config.eop_dir()+'/poleut1',config.sys_dir()+'/poleut1')
    copyfile(config.eop_dir()+'/poleut1','/home/iGMAS/pod_sysdata/poleut1')
    if daily:
        update_eop_daily(t,config)  
        