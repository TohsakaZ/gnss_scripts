#-*- coding-f:utf-8 -*-

import os
import logging
import time
import configparser #读取ini配置文件
from utils.config import data_config

logging.basicConfig(level=logging.INFO)

sys_path="/home/wangqingyun/workfs/igu_sysdata"

def read_config(t,config_file=f'{sys_path}/igu_config_cs.ini'):
    if not os.path.exists(config_file):
        logging.error("Don't give " + config_file)
        exit(1)
    
    data={'nav_dir':'','obs_dir':'','clk_dir':'','dcb_dir':'','snx_dir':'','slr_dir':'','sp3_dir':'','log_dir':''}
    proj={'sys':'','bin_great':'','bin_pod':'','project':'','pdu':'','journal':'','satsys':'','AC':''}
    
    config=data_config(config_file)

    conf=configparser.ConfigParser()
    conf.read(config_file)

    data['nav_dir'] = config.nav_dir(t)
    data['dcb_dir'] = config.dcb_dir(t)
    data['snx_dir'] = config.snx_dir(t)
    data['obs_dir'] = config.obs_dir(t)
    data['sp3_dir'] = config.sp3_dir(t)
    data['slr_dir'] = config.slr_dir()



    sys=conf.get("project","sys")
    dir['sys']=sys
    bin_great=conf.get("project","bin_great")
    dir['bin_great']=bin_great
    bin_pod=conf.get("project","bin_pod")
    dir['bin_pod']=bin_pod
    project=conf.get("project","project")
    journal=conf.get("project","journal_dir")
    dir['journal']=journal
    
    pdu=conf.get("project",'pdu_dir')

    log=conf.get("data","log_dir")
    dir['log']=log
    nav=conf.get("data","nav_dir")
    dir['nav']=nav
    obs=conf.get("data","obs_dir")
    dir['obs']=obs

    time_length=int(conf.get("start","time_length"))
    info['time_length']=time_length
    satsys=conf.get("start","satsys")
    info['satsys']=satsys
    AC=conf.get("start","AC")
    info['AC']=AC
    amb=conf.get("start","ambmode")
    info['amb']=amb

    dir['project']=f'{project}/{satsys}'
    dir['pdu']=f'{pdu}/{satsys}'

    if not os.path.exists(dir['project']):
        os.mkdir(dir['project'])
    if not os.path.exists(dir['pdu']):
        os.mkdir(dir['pdu'])
    return dir,info

if __name__ == "__main__":
    dir,info=read_config()
    print (dir,info)
