#-*- coding-f:utf-8 -*-

import os
import logging
import time
import configparser #读取ini配置文件
from utils.config import data_config
from utils.gnss_time import gnss_time

logging.basicConfig(level=logging.INFO)

sys_path="/home/iGMAS/igu_sysdata"

def get_ac(ac):
    aclist = []
    if 'wum' or 'wuh' in ac:
        aclist.append('wum')
    if 'gbm' or 'gfz' in ac:
        aclist.append('gbm')
    if 'cod' in ac:
        aclist.append('cod')
    return aclist

class igu_config():
    def __init__(self, *args):
        try:
            args = [tar for tar in args]
        except Exception as e:
            raise ValueError("Input arugments error!")

        if len(args) == 3:
            self.t=args[0]
            self.hour=args[1]
            self.config_file=args[2]
        elif len(args) == 2:
            self.t=args[0]
            self.hour=args[1]
            self.config_file=f"{sys_path}/igu_config_cs.ini"
        elif len(args) == 1:
            self.t=args[0].t
            self.hour=args[0].hour
            self.config_file=f"{sys_path}/igu_config_cs.ini"
        else:
            raise ValueError("Wrong input number, input arguments should less than 3!")

    def read_config(self):
        if not os.path.exists(self.config_file):
            logging.error("Don't give " + self.config_file)
            exit(1)

        data={'nav_dir':'','obs_dir':'','dcb_dir':'','snx_dir':'','slr_dir':'','sp3_dir':'','log_dir':'',
        'mixnav':'','mixobs':'','zipnav':'','zipobs':''}
        proj={'sys_dir':'','bin_great':'','bin_pod':'','pro_dir':'','pdu_dir':'','jour_dir':'','AC':''}

        config=data_config(self.config_file)

        conf=configparser.ConfigParser()
        conf.read(self.config_file)

        data['mixnav'] = conf.get('data','mix_nav_dir')
        data['mixobs'] = conf.get('data','mix_obs_dir')
        data['zipnav'] = conf.get('data','zip_nav_dir')
        data['zipobs'] = conf.get('data','zip_obs_dir')
        data['dcb_dir'] = config.dcb_dir(self.t-31)
        data['snx_dir'] = config.snx_dir(self.t-31)
        data['sp3_dir'] = config.sp3_dir(self.t)
        data['slr_dir'] = config.slr_dir()

        proj['sys_dir']=conf.get("project","sys")
        proj['bin_great']=conf.get("project","bin_great")
        proj['bin_pod']=conf.get("project","bin_pod")    
        proj['jour_dir']=f"{conf.get('project','journal_dir')}/{self.t.year():04}{self.t.doy():03}/{self.hour:02}"
        proj['AC']=get_ac(conf.get("project","AC"))

        project=conf.get("project","project")
        pdu=conf.get("project",'pdu_dir')
        proj['pro_dir']=f"{project}/{self.t.year():04}{self.t.doy():03}/work{self.hour:02}"
        proj['pdu_dir']=f"{pdu}/{self.t.year():04}/{self.t.doy():03}/work{self.hour:02}"
        data['nav_dir'] = proj['pro_dir']
        data['obs_dir'] = f"{proj['pro_dir']}/obs"
        data['log_dir'] = f"{proj['pro_dir']}/log"

        if not os.path.exists(proj['pro_dir']):
            os.makedirs(proj['pro_dir'])
        if not os.path.exists(proj['pdu_dir']):
            os.makedirs(proj['pdu_dir'])
        if not os.path.exists(proj['jour_dir']):
            os.makedirs(proj['jour_dir'])
        return data,proj,config

if __name__ == "__main__":
    pass
