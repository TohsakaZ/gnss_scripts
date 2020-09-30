#-*- coding-f:utf-8 -*-

import os
import logging
import time
import configparser #读取ini配置文件
from utils.config import data_config
from utils.gnss_time import gnss_time

logging.basicConfig(level=logging.INFO)

sys_path="/home/wangqingyun/workfs/igu_sysdata"

        
class igu_config():
    def __init__(self, *args):
        try:
            args = [tar for tar in args]
        except Exception as e:
            raise ValueError("Input arugments error!")
        self.t=''
        self.config_file=''

        if len(args) == 2:
            self.t=args[0]
            self.config_file=args[1]
        elif len(args) == 1:
            self.t=args[0]
            self.config_file=f"{sys_path}/igu_config_cs.ini"
        elif len(args) == 0:
            gmt = time.gmtime()
            self.t=gnss_time(gmt.tm_year,gmt.tm_yday)
            self.config_file=f"{sys_path}/igu_config_cs.ini"
        else:
            raise ValueError("Wrong input number, input arguments should less than 3!")

    def read_config(self):
        if not os.path.exists(config_file):
            logging.error("Don't give " + config_file)
            exit(1)

        data={'nav_dir':'','obs_dir':'','dcb_dir':'','snx_dir':'','slr_dir':'','sp3_dir':'','log_dir':''}
        proj={'sys_dir':'','bin_great':'','bin_pod':'','pro_dir':'','pdu_dir':'','jour_dir':'','satsys':'','AC':''}

        config=data_config(config_file)

        conf=configparser.ConfigParser()
        conf.read(config_file)

        data['nav_dir'] = config.nav_dir(t)
        data['dcb_dir'] = config.dcb_dir(t)
        data['snx_dir'] = config.snx_dir(t)
        data['obs_dir'] = config.obs_dir(t)
        data['sp3_dir'] = config.sp3_dir(t)
        data['slr_dir'] = config.slr_dir()
        data['log_dir'] = conf.get("data","log_dir")



        proj['sys_dir']=conf.get("project","sys")
        proj['bin_great']=conf.get("project","bin_great")
       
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
