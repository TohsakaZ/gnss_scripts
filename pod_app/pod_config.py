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
    if 'wum' in ac or 'whu' in ac:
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
    def beg_hour(self):
        return int(self.project_info.get("beg_hour",0))

    @decorator_config
    def end_hour(self):
        return int(self.project_info.get("end_hour",0))

    @decorator_config
    def interval(self):
        return int(self.project_info["interval"])

    @decorator_config
    def rec_leo(self):
        return self.project_info["rec_leo"]

    @decorator_config
    def leo_kinematic(self):
        return self.project_info["leo_kinematic"] == "true"

    @decorator_config
    def leo_sp3(self):
        leo_dir = self.project_info["leo_sp3"]
        return [ os.path.join(leo_dir,f) for f in os.listdir(leo_dir) if os.path.isfile(os.path.join(leo_dir,f))] 

    @decorator_config
    def leo_ics(self):
        return jinja2.Template(self.project_info["leo_ics"]).render(cfg=GlobalPodCfg)

    @decorator_config
    def gnss_ics(self):
        return jinja2.Template(self.project_info.get("gnss_ics","")).render(cfg=GlobalPodCfg)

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
        return self.project_info["read_ofile_mode"]

    @decorator_config
    def fix_dd_mode(self):
        return self.project_info.get("fix_dd_mode","ALL")

    @decorator_config
    def min_common_time(self):
        return self.cf["ambiguity"]["min_common_time"]  

    @decorator_config
    def num_thread(self):
        return int(self.project_info.get("num_thread",1))

    @decorator_config
    def tb_thread(self):
        return int(self.project_info.get("tb_thread",4))

    @decorator_config
    def float_iter_num(self):
        return int(self.project_info.get("float_iter_num",3))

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

    def gnss_sys_dir(self):
        return self.project_info.get("gnss_sys_dir", "").strip()

    @decorator_config
    def work_dir(self):
        return jinja2.Template(self.project_info["work_dir"]).render(cfg=GlobalPodCfg)

    @decorator_config
    def bin_dir(self):
        return self.project_info["bin_great"]

    @decorator_config
    def pdu_dir(self):
        return jinja2.Template(self.project_info["pdu_dir"]).render(cfg=GlobalPodCfg)

    @decorator_config
    def log_dir(self):
        return jinja2.Template(self.project_info["journal_dir"]).render(cfg=GlobalPodCfg)

    @decorator_config
    def xml_dir(self):
        return jinja2.Template(self.project_info["xml_dir"]).render(cfg=GlobalPodCfg)

    @decorator_config
    def logtb_dir(self):
        return jinja2.Template(self.project_info["logtb_dir"]).render(cfg=GlobalPodCfg)

    @decorator_config
    def convergence_time(self):
        return int(self.cf["orbdif"]["convergence_time"])

    @decorator_config
    def only_convergence(self):
        return self.cf["orbdif"]["only_convergence"] == "true"

    @decorator_config
    def trans(self):
        return self.cf["orbdif"]["trans"]

    @decorator_config
    def rm_limit(self):
        return self.cf["orbdif"]["rm_limit"]

    @decorator_config
    def compare_vel(self):
        return self.cf["orbdif"]["compare_vel"]

    @decorator_config
    def excsat(self):
        return self.cf["orbdif"]["excsat"]

    @decorator_config
    def orb_file(self):
        value = jinja2.Template(self.cf["orbdif"]["orb_file"]).render(cfg=GlobalPodCfg)
        if os.path.isfile(value):
            return [value]
        elif os.path.exists(value):
            return [ f for f in os.listdir(value) if os.path.isfile(os.path.join(value,f))]
        else:
            raise KeyError("orb_file key value error, key value is: ",value)

    @decorator_config
    def sp3_file(self):
        value = jinja2.Template(self.cf["orbdif"].get("sp3_file","")).render(cfg=GlobalPodCfg)
        if os.path.isfile(value):
            return [value]
        else:
            if os.path.exists(value):
                return [ f for f in os.listdir(value) if os.path.isfile(os.path.join(value,f))]
            else:
                multi_f = value.split()
                for item in multi_f:
                    if not os.path.isfile(item):
                        return []
                return multi_f

    @decorator_config
    def sp3_ac(self):
        return self.cf["orbdif"]["sp3_ac"]

    @decorator_config
    def orbdif_satsys(self):
        return self.cf["orbdif"]["sat_sys"]

    @decorator_config
    def orbdif_output_file(self):
        return self.cf["orbdif"]["dif_file"]

    @decorator_config
    def sp3orb_sat_sys(self):
        return self.cf["sp3orb"]["sat_sys"]

    @decorator_config
    def sp3orb_sp3_file(self):
        value = jinja2.Template(self.cf["sp3orb"].get("sp3_file","")).render(cfg=GlobalPodCfg)
        if os.path.isfile(value):
            return [value]
        elif os.path.isdir(value):
            return [ f for f in os.listdir(value) if os.path.isfile(os.path.join(value,f))]
        else:
            multi_f = value.split()
            for item in multi_f:
                if not os.path.isfile(item):
                    return []
            return multi_f

    @decorator_config
    def sp3orb_sp3_ac(self):
        return self.cf["sp3orb"]["sp3_ac"]

    @decorator_config
    def clkdif_sat_sys(self):
        return self.cf["clkdif"]["sat_sys"]

    @decorator_config
    def clkdif_ref_sat(self):
        return self.cf["clkdif"]["ref_sat"]

    @decorator_config
    def clkdif_clk_file(self):
        return jinja2.Template(self.cf["clkdif"]["clk_file"]).render(cfg=GlobalPodCfg)

    @decorator_config
    def clkdif_ref_file(self):
        value = jinja2.Template(self.cf["clkdif"].get("ref_file","")).render(cfg=GlobalPodCfg)
        if os.path.isfile(value):
            return [value]
        elif os.path.exists(value):
            return [ f for f in os.listdir(value) if os.path.isfile(os.path.join(value,f))]
        else:
            return []

    @decorator_config
    def clkdif_ref_ac(self):
        return self.cf["clkdif"]["ref_ac"]

    @decorator_config
    def clkdif_convergence_time(self):
        return int(self.cf["clkdif"]["convergence_time"])


    @decorator_config
    def baseline_use_leo(self):
        return self.cf["ambiguity"]["baseline_use_leo"]

    @ decorator_config
    def create_all_project_dir(self):
        os.makedirs(self.work_dir(),exist_ok=True)
        os.makedirs(self.xml_dir(),exist_ok=True)
        os.makedirs(self.pdu_dir(),exist_ok=True)
        os.makedirs(self.log_dir(),exist_ok=True)

def initGlobalPodConfig(configFile):
   global GlobalPodCfg 
   GlobalPodCfg = podConfig(configFile)
