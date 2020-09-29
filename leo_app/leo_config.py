#-*- coding-f:utf-8 -*-

import os
import logging
import configparser
from utils.gnss_time import gnss_time
from utils.config import data_config

logging.basicConfig(level=logging.INFO)

class leo_config():
    def __init__(self,time,config):
        self.t=time
        self.config=config

        #project
        self.sys_dir=''
        self.bin_panda=''
        self.bin_pod=''
        self.project=''
        self.work_dir=''
        self.script_dir=''

        #data
        self.att_dir=''
        self.log_dir=''
        self.nav_dir = config.nav_dir(self.t)
        self.clk_dir = config.clk_dir(self.t)
        self.dcb_dir = config.dcb_dir(self.t)
        #self.dcb_dir = config.dcb_dir(self.t-31)
        self.obs_dir = ''
        self.sp3_dir = config.sp3_dir(self.t)
        self.leosp3_dir = ''
        self.obs_3d_dir = ''

        #other information
        self.satsys='G'
        self.leosys=''
        self.time_length=''
        self.AC=''
        self.amb=''

    def read_upd_cf(self,config_file):
        if not os.path.exists(config_file):
            logging.error("Don't give " + config_file)
            exit(1)
        conf=configparser.ConfigParser()
        conf.read(config_file)

        sys=conf.get("project","sys")
        self.sys_dir=sys
        bin_panda=conf.get("project","bin_panda")
        self.bin_panda=bin_panda
        bin_pod=conf.get("project","bin_pod")
        self.bin_pod=bin_pod
        project=conf.get("project","project")
        self.project=project
        self.work_dir=f"{self.project}/{self.t.year():04}{self.t.doy():03}"
        if not os.path.exists(self.work_dir):
            os.makedirs(self.work_dir)
        script_dir=conf.get("project","script_dir")
        self.script_dir=script_dir
        log=conf.get("project","log_dir")
        self.log_dir=log

        obs=conf.get("data","leoobs_dir")
        self.obs_dir=f"{obs}/{self.t.year():04}/{self.t.doy():03}"
        self.obs_3d_dir=f'{self.obs_dir}/3d'
        att=conf.get("data","leoatt_dir")
        self.att_dir=att
        leosp3=conf.get("data","leosp3_dir")
        self.leosp3_dir=leosp3

        time_length=int(conf.get("start","time_length"))
        self.time_length=time_length
        satsys=conf.get("start","satsys")
        self.satsys=satsys
        leosys=conf.get("start","leosys")
        self.leosys=leosys
        AC=conf.get("start","AC")
        self.AC=AC
        amb=conf.get("start","ambmode")
        self.amb=amb

def read_config(config_file,t):
    if not os.path.exists(config_file):
        logging.error("Don't give " + config_file)
        exit(1)
    config_info={'clk':'',
                 'nav':'',
                 'dcb':'',
                 'sp3':'',
                 'leoobs':'',
                 'leosp3':'',
                 'leoatt':'',
                 'leosys_path':'',
                 'bin_pod':'',
                 'bin_panda':'',
                 'project':'',
                 'product':'',
                 'log':'',
                 'script_dir':'',
                 'tmp_save_dir':'',
                 'AC':'',
                 'time_length':'',
                 'leosat':''}
    conf=configparser.ConfigParser()
    conf.read(config_file)
    #clk file
    clk=conf.get("data","clk_dir")
    config_info['clk']=f"{clk}/{t.year():04}/{t.doy():03}"
    if not os.path.exists(f"{config_info['clk']}/3d"):
        os.makedirs(f"{config_info['clk']}/3d")
    #dcb file
    dcb=conf.get("data","dcb_dir")
    config_info['dcb']=f"{dcb}/{t.year():04}/{t.month():02}"
    if not os.path.exists(config_info['dcb']):
        os.makedirs(config_info['dcb'])
    #nav file
    nav=conf.get("data","nav_dir")
    config_info['nav']=f"{nav}/{t.year():04}/{t.doy():03}"
    if not os.path.exists(f"{config_info['nav']}/3d"):
        os.makedirs(f"{config_info['nav']}/3d")
    #sp3 file
    sp3=conf.get("data","sp3_dir")
    config_info['sp3']=f"{sp3}/{t.year():04}/{t.doy():03}"
    if not os.path.exists(config_info['sp3']):
        os.makedirs(config_info['sp3'])
    #leo obs file
    leoobs=conf.get("data","leoobs_dir")
    config_info['leoobs']=f"{leoobs}/{t.year():04}/{t.doy():03}"
    if not os.path.exists(f"{config_info['leoobs']}/3d"):
        os.makedirs(f"{config_info['leoobs']}/3d")
    #leo sp3 file
    leosp3=conf.get("data","leosp3_dir")
    config_info['leosp3']=f"{leosp3}/{t.year():04}/{t.doy():03}"
    if not os.path.exists(config_info['leosp3']):
        os.makedirs(config_info['leosp3'])  
    #leo att file
    leoatt=conf.get("data","leoatt_dir")
    config_info['leoatt']=f"{leoatt}/{t.year():04}/{t.doy():03}"
    if not os.path.exists(f"{config_info['leoatt']}/3d"):
        os.makedirs(f"{config_info['leoatt']}/3d")
    #leo sat
    leosat=conf.get("start","leosys")
    config_info['leosat']=leosat
    #site_file=conf.get("data","site_list")
    #config_info['site_list']=site_file
    #project
    project=conf.get("project","project")
    config_info['project']=project
    #product
    product=conf.get("project","product")
    config_info['product']=product
    #leo sys dir
    leosys_path=conf.get("project","sys")
    config_info['leosys_path']=leosys_path
    #bin_pod
    bin_pod=conf.get("project","bin_pod")
    config_info['bin_pod']=bin_pod
    #bin_panda
    bin_panda=conf.get("project","bin_panda")
    config_info['bin_panda']=bin_panda
    #script dir
    script_dir=conf.get("project","script_dir")
    config_info['script_dir']=script_dir
    #data temporary save dir
    tmp_save_dir=conf.get("project","tmp_save_dir")
    config_info['tmp_save_dir']=tmp_save_dir
    #log dir
    log=conf.get("project","log_dir")
    config_info['log']=log
    #AC
    ac=conf.get("start","AC")
    config_info['AC']=ac
    #time length
    time_length=conf.get("start","time_length")
    config_info['time_length']=time_length
    return config_info

if __name__ == "__main__":
    fname='/home/wangqingyun/project/iGMAS/leo_sysdata/leo_config_cs.ini'
    t=gnss_time(2020,70)
    config=data_config(fname)
    LEO_Config=leo_config(t,config)
    LEO_Config.read_upd_cf(fname)
    #print (LEO_Config.work_dir)
    cf="/home/wangqingyun/project/iGMAS/leo_sysdata/leo_config_cs.ini"
    t_com=gnss_time(2020,1)
    info_com=read_config(cf,t_com)
    print (info_com['product'])
    print (info_com['project'])