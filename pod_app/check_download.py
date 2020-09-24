import os
import time
import logging
from utils.gnss_time import gnss_time
from utils.config import data_config
from utils.gnss_file import dcb_file,snx_file,clk_file,sp3_file,nav_file,obs_file
from utils.file_operation import read_sitelist

logging.basicConfig(level=logging.INFO)

class check_file():
    def __init__(self,t,config):
        self.t=t
        self.t_pre=self.t-1
        self.t_premon=self.t-31
        self.config=config
        self.site_list=read_sitelist('/home/qywang3/project/iGMAS/pod_sysdata/site_list')

        self.gnss_files={"nav":"",
                         "nav_pre":"",
                         "sp3":"",
                         "sp3_pre":"",
                         "dcb":"",
                         "snx":"",
                         "obs":""}

        self.gnss_files['nav']=nav_file(self.t,self.config)
        self.gnss_files['nav_pre']=nav_file(self.t_pre,self.config)
        self.gnss_files['sp3']=sp3_file(self.t,self.config,'gbm',1)
        self.gnss_files['sp3_pre']=sp3_file(self.t_pre,self.config,'gbm',1)
        self.gnss_files['snx']=snx_file(self.t_premon,self.config)
        self.gnss_files['dcb']=dcb_file(self.t_premon,self.config)
        self.gnss_files['obs']=obs_file(self.t,self.site_list,self.config,1)

        self.nav_dir = config.nav_dir(self.t)
        self.nav_pre_dir = config.nav_dir(self.t_pre)
        self.dcb_dir = config.dcb_dir(self.t_premon)
        self.snx_dir = config.snx_dir(self.t_premon)
        self.obs_dir = config.obs_dir(self.t)
        self.sp3_dir = config.sp3_dir(self.t)
        self.sp3_pre_dir = config.sp3_dir(self.t_premon)
    
    def check_obs(self):
        count=0
        files = [f for f in os.listdir(self.obs_dir)]
        for f in files:
            if os.path.splitext(f)[1]==f'.{self.t.str_yr()}o':
                count+=1
        if count > 60 :
            logging.info("Enough obs files")
        else:
            logging.error("Not enough obs files")
            exit(1)

    def check_nav(self):
        nav=[]
        nav.append(self.nav_dir+'/'+self.gnss_files['nav'].src_files[2])
        nav.append(self.nav_pre_dir+'/'+self.gnss_files['nav_pre'].src_files[2])
        if os.path.exists(nav[0]) and os.path.exists(nav[1]):
            logging.info("nav and nav_pre exist")
        else:
            logging.error("lack nav file")
            exit(1)
    
    def check_sp3(self):
        sp3=[]
        sp3.append(self.sp3_dir+'/'+self.gnss_files['sp3'].src_files[0])
        sp3.append(self.sp3_pre_dir+'/'+self.gnss_files['sp3_pre'].src_files[0])
        if os.path.exists(sp3[0]) and os.path.exists(sp3[1]):
            logging.info("sp3 and sp3_pre exist")
        else:
            logging.error("lack sp3 file")
            exit(1)

    def check_dcb(self):
        dcb=[]
        dcb.append(self.dcb_dir+'/'+self.gnss_files['dcb'].src_files[0])
        dcb.append(self.dcb_dir+'/'+self.gnss_files['dcb'].src_files[1])
        dcb.append(self.dcb_dir+'/'+self.gnss_files['dcb'].src_files[2])
        if os.path.exists(dcb[0]) and os.path.exists(dcb[1]) and os.path.exists(dcb[2]):
            logging.info("dcb exists")
        else:
            logging.error("lack dcb file")
            exit(1)

    def check_snx(self):
        if os.path.exists(self.snx_dir+'/'+self.gnss_files['snx'].src_files[0]):
            logging.info("snx exists")
        else:
            logging.error("lack snx file")
            exit(1)

def run_check():
    gmt=time.gmtime()
    t=gnss_time(gmt.tm_year,gmt.tm_yday-1)
    
    logging.info(f"check {t.year()} {t.month()} {t.day()}")
    config=data_config('/home/qywang3/project/iGMAS/pod_sysdata/pod_config_cs.ini')
    
    check=check_file(t,config)
    check.check_obs()
    check.check_nav()
    check.check_dcb()
    check.check_snx()
    check.check_sp3()

    
if __name__ == "__main__":
    run_check()