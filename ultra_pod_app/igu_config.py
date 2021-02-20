#-*- coding-f:utf-8 -*-

import os
import logging
import configparser 

logging.basicConfig(level=logging.INFO)

def get_ac(ac):
    aclist = []
    if 'wum' or 'wuh' in ac:
        aclist.append('wum')
    if 'gbm' or 'gfz' in ac:
        aclist.append('gbm')
    if 'cod' in ac:
        aclist.append('cod')
    return aclist

def get_satlist(sys):
    syslist = []

    if 'G' in sys:
        syslist.append('GPS')
    if 'R' in sys:
        syslist.append('GLO')
    if 'E' in sys:
        syslist.append('GAL')
    if 'C' in sys:
        syslist.append('BDS')
    return syslist
    
class igu_config():
    def __init__(self, *args):
        try:
            args = [tar for tar in args]
        except Exception as e:
            raise ValueError("Input arugments error!")

        if len(args) == 1:
            self.configfile = args[0]
        elif len(args) == 0:
            self.configfile = f"/home/iGMAS/igu_sysdata/igu_config.ini"
        else:
            raise ValueError("Wrong input number, input arguments should less than 2!")

        self.cf = configparser.ConfigParser()
        self.cf.read(self.configfile)
            
        if self.cf.sections():
            if 'project' in self.cf.sections() and 'data' in self.cf.sections():
                self.project = self.cf["project"]
                self.data_info = self.cf["data"]
            else:
                logger.error("Not complete section in config file!")
                exit()

    def sys_dir(self):
        return self.project["sys"]
    
    def work_dir(self,t):
        return self.project["project"]+f"/{t.str_year()}/{t.str_doy()}/work{t.str_hour()}"
    
    def great_dir(self):
        return self.project["bin_great"]

    def pod_dir(self):
        return self.project["bin_pod"]

    def pdu_dir(self,t):
        return self.project["pdu_dir"]+f"/{t.str_year()}/{t.str_doy()}/{t.str_hour()}"
    
    def journal_dir(self,t):
        return self.project["journal_dir"]+f"/{t.str_year()}/{t.str_doy()}/{t.str_hour()}"

    def ac_list(self):
        return get_ac(self.project["AC"])

    def nav_dir(self,t):
        return self.data_info["nav_dir"]+f"/{t.str_year()}/{t.str_doy()}/work{t.str_hour()}"

    def obs_dir(self,t):
        return self.data_info["obs_dir"]+f"/{t.str_year()}/{t.str_doy()}/work{t.str_hour()}/obs"

    def mixnav(self,t):
        return self.data_info["nav_dir"]+f"/{t.str_year()}/{t.str_doy()}/work{t.str_hour()}/nav"

    def mixobs(self,t):
        return self.data_info["obs_dir"]+f"/{t.str_year()}/{t.str_doy()}/work{t.str_hour()}/obs"

    def zipobs(self):
        return self.data_info["zip_obs_dir"]

    def zipnav(self):
        return self.data_info["zip_nav_dir"]
    
    def clk_dir(self,t):
        return self.data_info["clk_dir"]+f"/{t.str_year()}/{t.str_doy()}"

    def dcb_dir(self,t):
        return self.data_info["dcb_dir"]+f"/{t.str_year()}/{t.str_month()}"

    def snx_dir(self,t):
        return self.data_info["snx_dir"]+f"/{t.str_year()}"

    def slr_dir(self):
        return self.data_info["slr_dir"]

    def sp3_dir(self,t):
        return self.data_info["sp3_dir"]+f"/{t.str_year()}/{t.str_doy()}"

    def log_dir(self,t):
        return self.data_info["log_dir"]+f"/{t.str_year()}/{t.str_doy()}/work{t.str_hour()}/log"

    def eop_dir(self):
        return self.data_info["eop_dir"]

    def eop_daily_dir(self):
        return self.data_info["eop_daily_dir"]

    def eop_sys_dir(self):
        return self.data_info["eop_sys_dir"]

    def conveop_bindir(self):
        return self.data_info["conveop_bindir"]
    
if __name__ == "__main__":
    pass
