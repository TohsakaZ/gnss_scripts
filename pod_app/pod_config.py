#-*- coding-f:utf-8 -*-

import os
import logging
import configparser

import jinja2 #读取ini配置文件
from utils.config import decorator_config,basic_project_config
from utils.gnss_time import gnss_time

GlobalPodCfg = None

def get_ac(ac):
    aclist = []
    if 'gbm' in ac or 'gfz' in ac:
        aclist.append('gbm')
    if 'cod' in ac:
        aclist.append('cod')
    if 'wum' in ac or 'wuh' in ac:
        aclist.append('wum')
    return aclist


class podConfig(basic_project_config):

    @decorator_config
    def beg_day(self):
        return gnss_time(*self.project_info.get("beg_day").split(" "))

    @decorator_config
    def time_length(self):
        return int(self.project_info.get("time_length",1))

    @decorator_config
    def end_hour(self):
        return int(self.project_info.get("end_hour",24))

    @decorator_config
    def interval(self):
        return int(self.project_info["interval"])

    @decorator_config
    def rec_leo(self):
        return self.project_info["rec_leo"]

    @decorator_config
    def leo_files(self):
        leo_dir = self.project_info["leo_dir"]
        return [ os.path.join(leo_dir,f) for f in os.listdir(leo_dir) if os.path.isfile(os.path.join(leo_dir,f))]

    @decorator_config
    def leo_sp3(self):
        leo_dir = self.project_info["leo_sp3"]
        return [ os.path.join(leo_dir,f) for f in os.listdir(leo_dir) if os.path.isfile(os.path.join(leo_dir,f))] 

    @decorator_config
    def leo_ics(self):
        return self.project_info["leo_ics"]

    @decorator_config
    def update_orb_interval(self):
        return int(self.project_info.get("update_orb_interval",300))


    @decorator_config
    def sat_sys(self):
        return self.project_info.get("satsys","G")

    @decorator_config
    def ac_list(self):
        return get_ac(self.project_info["AC"])

    @decorator_config
    def amb_mode(self):
        return int(self.project_info.get("ambmode",1))

    @decorator_config
    def read_ofile_mode(self):
        return int(self.project_info.get("read_ofile_mode",0))

    def qr_solver(self):
        return self.project_info.get("qr_solver","eigen")

    @decorator_config
    def rndwk_sat_vel(self):
        return self.project_info.get("rndwk_sat_vel","1.0E-11")

    @decorator_config
    def rndwk_ecom(self):
        return self.project_info.get("rndwk_ecom","2.0E-6")

    @decorator_config
    def eclipse_ratio(self):
        return self.project_info.get("eclipse_ratio","1.0")

    @decorator_config
    def max_detect_ratio(self):
        return self.project_info.get("max_detect_ratio","0.001")

    @decorator_config
    def fix_dd_mode(self):
        return self.project_info.get("fix_dd_mode","ALL")

    @decorator_config
    def lite_tb(self):
        option = self.project_info.get("lite_tb","false")
        if "t" in option or "T" in option:
            return "true"
        else:
            return "false"

    @decorator_config
    def flt_qc(self):
        option = self.project_info.get("flt_qc","true")
        if "t" in option or "T" in option:
            return "true"
        else:
            return "false"
   
    @decorator_config
    def num_thread(self):
        return int(self.project_info.get("num_thread",1))

    @decorator_config
    def tb_thread(self):
        return int(self.project_info.get("tb_thread",4))

    @decorator_config
    def cmb_equ_multi_thread(self):
        option = self.project_info.get("cmb_equ_multi_thread","false")
        if "t" in option or "T" in option:
            return "true"
        else:
            return "false"

    @decorator_config
    def matrix_remove(self):
        option = self.project_info.get("matrix_remove","false")
        if "t" in option or "T" in option:
            return "true"
        else:
            return "false" 

    @decorator_config
    def site_list_file(self):
        return self.project_info.get("site_list","site_list")

    @decorator_config
    def sys_dir(self):
        return self.project_info["sys"]

    @decorator_config
    def work_dir(self,gnss_t):
        return jinja2.Template(self.project_info["project"]).render(t=gnss_t,cfg=GlobalPodCfg)

    @decorator_config
    def bin_dir(self):
        return self.project_info["bin_great"]

    @decorator_config
    def pdu_dir(self,gnss_t):
        return jinja2.Template(self.project_info["pdu_dir"]).render(t=gnss_t,cfg=GlobalPodCfg)

    @decorator_config
    def log_dir(self,gnss_t):
        return jinja2.Template(self.project_info["journal_dir"]).render(t=gnss_t,cfg=GlobalPodCfg)


def initGlobalPodConfig(configFile):
   global GlobalPodCfg 
   GlobalPodCfg = podConfig(configFile)
