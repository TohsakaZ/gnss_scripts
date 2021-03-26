#-*- coding-f:utf-8 -*-

import os
import logging
import configparser

logging.basicConfig(level=logging.INFO)

def leo_trans(leoname):
    leo_short = ['swa' + x for x in 'abc']
    leo_short.extend(['gra' + x for x in 'abcd'])
    leo_short.extend(['jas' + x for x in '23'])
    leo_short.extend(['fy3' + x for x in 'cd'])
    leo_short.extend(['met' + x for x in 'abc'])
    leo_short.extend(['se' + x for x in ['1a', '1b', '2a', '2b', '3a', '3b']])
    leo_short.append('tesx')
    leo_short.append('tadx')

    leo_long = ['swarm-' + x for x in 'abc']
    leo_long.extend(['grace-' + x for x in 'abcd']) 
    leo_long.extend(['jason-' + x for x in '23'] ) 
    leo_long.extend(['fy-3' + x for x in 'cd'])  
    leo_long.extend(['metop-' + x for x in 'abc'])
    leo_long.extend(['sentinel-' + x for x in ['1a', '1b', '2a', '2b', '3a', '3b']])
    leo_long.append('terrasar-x')
    leo_long.append('tandem-x')

    leo_slr = ['swarm'+ x for x in 'abc']
    leo_slr.extend(['grace' + x for x in 'ab']) 
    leo_slr.extend(['gracefo1','gracefo2']) 
    leo_slr.extend(['jason' + x for x in '23'] ) 
    leo_slr.extend(['fy3' + x for x in 'cd'])  
    leo_slr.extend(['metop' + x for x in 'abc'])
    leo_slr.extend(['sentinel' + x for x in ['1a', '1b', '2a', '2b', '3a', '3b']])
    leo_slr.append('terrasarx')
    leo_slr.append('tandemx')

    if leo_short.count(leoname)!=0:
        return leo_long[leo_short.index(leoname)], leo_slr[leo_short.index(leoname)]
    else:
        return 'Wrong', 'Wrong'

def set_leo_log(t,sat,log_dir):

    log_file = f"{log_dir}/leo_{t.str_yeardoy()}_{sat}.log"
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

class leo_config():
    def __init__(self,configfile,sat):
        self.configfile = configfile
        self.sat = sat
        self.cf = configparser.ConfigParser()
        self.cf.read(self.configfile)

        if self.cf.sections():
            if 'project' in self.cf.sections() and 'data' in self.cf.sections():
                self.project = self.cf["project"]
                self.data_info = self.cf["data"]
            else:
                logger.error("Not complete section in config file!")
                exit()
    
    def satshort(self):
        return self.sat

    def satlong(self,sat=''):
        if not sat:
            leolong, leoslr = leo_trans(self.sat)
            return leolong
        else:
            leolong, leoslr = leo_trans(sat)
            return leolong
    
    def satslr(self,sat=''):
        if not sat:
            leolong, leoslr = leo_trans(self.sat)
            return leoslr
        else:
            leolong, leoslr = leo_trans(sat)
            return leoslr

    def amb_mode(self):
        if self.project['ambmode'] == 'False':
            return False
        else:
            return True
    
    def upd(self):
        if self.project['upd'] == 'False':
            return False
        else:
            return True
    
    def satsys(self):
        return self.project['satsys']
    
    def sys_dir(self):
        return self.project['sys']

    def great_dir(self):
        return self.project['great']

    def pod_dir(self):
        return self.project["pod_tool"]

    def work_dir(self,t):
        return self.project["project"]+f"/{t.str_year()}/{t.str_doy()}/{self.satlong()}"
    
    def pdu_dir(self,t):
        return self.project["product"]+f"/{t.str_year()}/{t.str_doy()}/{self.satlong()}"
    
    def journal_dir(self,t):
        return self.project["journal"]+f"/{t.str_year()}/{t.str_doy()}"

    def ac(self):
        return self.project["AC"].lower()

    def nav_dir(self,t):
        return self.data_info["nav_dir"]+f"/{t.str_year()}/{t.str_doy()}"

    def obs_dir(self,t):
        return self.data_info["obs_dir"]+f"/{t.str_year()}/{t.str_doy()}"

    def leosp3(self,t):
        return self.data_info["leosp3_dir"]+f"/{t.str_year()}/{t.str_doy()}"

    def leoobs(self,t):
        return self.data_info["leoobs_dir"]+f"/{t.str_year()}/{t.str_doy()}"

    def leoatt(self,t):
        return self.data_info["leoatt_dir"]+f"/{t.str_year()}/{t.str_doy()}"
    
    def leoslr(self,t):
        return self.data_info["leoslr_dir"]+f"/{t.str_year()}/{t.str_month()}"
    
    def clk_dir(self,t):
        return self.data_info["clk_dir"]+f"/{t.str_year()}/{t.str_doy()}"

    def dcb_dir(self,t):
        return self.data_info["dcb_dir"]+f"/{t.str_year()}/{t.str_month()}"

    def sp3_dir(self,t):
        return self.data_info["sp3_dir"]+f"/{t.str_year()}/{t.str_doy()}"

    def bia_dir(self,t):
        return self.data_info["bia_dir"]+f"/{t.str_year()}/{t.str_doy()}"
    
    def tmp_save_dir(self):
        return self.data_info["tmp_save_dir"]
        
if __name__ == "__main__":
    pass