#-*- coding:utf-8 -*- 
# mainly for prase config file

import os
import logging
import configparser
import unittest
import jinja2
from functools import wraps

from .gnss_time import gnss_time

logger = logging.getLogger("main.config")

def decorator_config(func):
    @wraps(func)
    def new_func(*args, **kwargs):
        try:
            return func(*args,**kwargs)
        except KeyError as e:
            raise KeyError(f"Missing {str(e)} in Config file!") from e

    return new_func
    
class data_config:

    @decorator_config
    def __init__(self,configfile):
        self.cf = configparser.ConfigParser()
        self.cf.read(configfile)
        self.configfile = os.getcwd()+"/"+configfile
        if self.cf.sections():
            self.data_info = self.cf["data"]
        else:
            logger.warning("Missing [data] section in config file!")
            self.data_info = {}

    @decorator_config
    def crx2rnx_bindir(self):
        return self.data_info["crx2rnx_bindir"]

    @decorator_config
    def eop_sys_dir(self):
        return self.data_info["eop_sys_dir"]

    @decorator_config
    def eop_daily_dir(self):
        return self.data_info["eop_daily_dir"]

    @decorator_config
    def conveop_bindir(self):
        return self.data_info["conveop_bindir"]

    def thread_num(self):
        return int(dict(self.data_info).setdefault("thread_num",5))
    
    @decorator_config
    def sp3_dir(self,time):
        return self.data_info["sp3_dir"]+f"/{time.str_year()}/{time.str_doy()}"

    @decorator_config
    def clk_dir(self,time):
        return self.data_info["clk_dir"]+f"/{time.str_year()}/{time.str_doy()}"

    @decorator_config
    def obs_dir(self,time):
        return self.data_info["obs_dir"]+f"/{time.str_year()}/{time.str_doy()}"

    @decorator_config
    def nav_dir(self,time):
        return self.data_info["nav_dir"]+f"/{time.str_year()}/{time.str_doy()}"

    @decorator_config
    def dcb_dir(self,time):
        return self.data_info["dcb_dir"]+f"/{time.str_year()}/{time.str_month()}"

    @decorator_config
    def ion_dir(self,time):
        return self.data_info["ion_dir"]+f"/{time.str_year()}/"


    @decorator_config
    def snx_dir(self,time):
        return self.data_info["snx_dir"]+f"/{time.str_year()}"

    @decorator_config
    def slr_dir(self):
        return self.data_info["slr_dir"]

    @decorator_config
    def eop_dir(self):
        return self.data_info["eop_dir"]

    @decorator_config
    def upd_dir(self):
        return self.data_info["upd_dir"]

    @decorator_config
    def logtb_dir(self,t):
        return os.path.join(self.data_info["logtb_dir"],t.str_year(),t.str_doy())

    


class basic_project_config(data_config):

    @decorator_config
    def __init__(self,configfile):
        super().__init__(configfile)
        self.project_info = self.cf["project"]

    @decorator_config
    def work_dir(self):
        return self.project_info["work_dir"]
    
class gnss_config:

    def __init__(self,configfile=""):
        self.project_info = {}
        self.data_info = {}
        if configfile != "":
            cf = configparser.ConfigParser()
            cf.read(configfile)

            if cf.has_section("project"):
                self.project_info = dict(cf.items("project"))
            else:
                self.project_info = dict()
            if cf.has_section("data"):
                self.data_info = dict(cf.items("data"))
            else:
                self.data_info = dict()


    def ftpbin_dir(self):
        if not self.project_info.get("ftpbin_dir") or self.project_info["ftpbin_dir"] == "":
            logger.error(f"ftpbin_dir is empty in config file:{self.configfile}")
            raise RuntimeError("Config file is Wrong!")
        return self.project_info["ftpbin_dir"]

    def ftpdownload_dir(self):
        if not self.project_info.get("ftpdownload_dir") or self.project_info["ftpdownload_dir"] == "":
            logger.error(f"ftpdownload_dir is empyt in config file:{self.configfile}")
            raise RuntimeError("Config file is Wrong!")
        return self.project_info["ftpdownload_dir"]

    def time_beg(self):
        try:
            time_beg = self.project_info["time_beg"]
        except KeyError as e:
            logger.error(str(e))
            logger.error("Can't get the time_beg from config file!! Check the config file!!!")
            exit(1)
        time_beg = time_beg.split() 
        if len(time_beg) == 2:
            return(gnss_time(time_beg[0],time_beg[1]))
        elif len(time_beg) ==3 :
            return(gnss_time(time_beg[0],time_beg[1],time_beg[2]))

    def time_length(self):
        return int(self.project_info.setdefault("time_length","1"))

    def satsys(self):
        return self.project_info.setdefault("satsys","G")

    def mode(self):
        return self.project_info.setdefault("mode","F")

    def AC(self):
        return self.project_info.setdefault("ac","cod")

    def site_list_file(self):
        return self.project_info.setdefault("site_list_file","site_list")
    
    def bin_dir(self):
        if not self.project_info.get("bin_dir"):
            logger.warning("bin_dir is none! use default: /home/zhenghongjie/bin")
        return (self.project_info.setdefault("bin_dir","/home/zhenghongjie/bin"))

    def log_tb_dir(self,t):
        if not self.project_info.get("log_tb_dir"):
            logger.warning("log_tb_dir is none!")
            return None
        else:
            return self.project_info["log_tb_dir"]+f"/{t.yeardoy}_G_F/log"

    def work_dir(self):
        if not self.project_info.get("work_dir","") :
            logger.error("work_dir is none! Please check config file!")
            raise KeyError
        return (self.project_info["work_dir"])

    def pdu_dir(self):
        if not self.project_info.get("product_dir", ""):
            logger.warning("product_dir is none! Use work dir as product dir!")
            return self.work_dir()
        
        return (self.project_info["product_dir"])

    def sys_dir(self):
        if not self.project_info.get("sys_dir"):
            logger.warning("sys_dir is none! use default: /home/zhenghongjie/sys_data")
        return (self.project_info.setdefault("sys_dir","/home/zhenghongjie/sys_data"))

 
class TestConfig(unittest.TestCase):

    def test_data_config(self):
        
        self.assertRaises(KeyError)

    def test_basic_project_config(self):
        pass

if __name__ == "__main__":
    pass
    #main_test()
    #unittest.main()
    #config = configparser.ConfigParser()
