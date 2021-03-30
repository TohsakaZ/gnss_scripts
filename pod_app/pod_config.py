#-*- coding-f:utf-8 -*-

import os
import logging
import configparser #读取ini配置文件

logger = logging.getLogger("main.pod_process")

sys_path='/home/iGMAS/pod_sysdata'


def get_ac(ac):
    aclist = []
    if 'gbm' or 'gfz' in ac:
        aclist.append('gbm')
    if 'cod' in ac:
        aclist.append('cod')
    if 'wum' or 'wuh' in ac:
        aclist.append('wum')
    return aclist

'''read config file'''
def read_config():
    from .import config_file
    if not os.path.exists(config_file):
        logger.error(f"Missing configure file:{config_file}",)
        exit(1)

    dir={'sys':'','bin_great':'','bin_pod':'','project':'','pdu':'',
         'nav':'','obs':'','log':'','journal':''}
    info={'satsys':'','time_length':'','ac_list':'','amb':''}

    conf=configparser.ConfigParser()
    conf.read(config_file)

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
    info['ac_list']=get_ac(AC)
    amb=conf.get("start","ambmode")
    info['amb']=amb
    info["num_thread"]=int(conf.get("start","num_thread"))
    info["cmb_equ_multi_thread"]=conf.get("start","cmb_equ_multi_thread")
    info["matrix_remove"]=conf.get("start","matrix_remove")

    dir['project']=f'{project}'
    dir['pdu']=f'{pdu}'
    return dir,info

if __name__ == "__main__":
    dir,info=read_config()
    print (dir,info)
