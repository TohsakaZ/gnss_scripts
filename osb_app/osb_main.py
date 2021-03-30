#-*- coding:utf-8 -*-

import os
import logging
from utils.config import data_config
from utils.gnss_time import gnss_time
from utils.transport import upload
from utils.gnss_file import ion_file
from datetime import datetime

log_dir = "/home/iGMAS/log/osb/"
ion_dir= "/home/iGMAS/project/osb_scheduler/ION"

logger = logging.getLogger("main.obs_main")

def osb_main(t,length=1):
    path = os.path.dirname(os.path.realpath(__file__))
    os.chdir(path)
    command = f"./OSB {t.str_year()} {t.str_doy()} {length} > {log_dir}/osb_{t.str_yeardoy()}_stdout.log 2>&1"
    logger.info(command)
    os.system(command)
    product_list = [ [t+i,f"SGG{(t+i).gwk()}{(t+i).gwkd()}.BIA"] for i in range(length)]
    logger.info("upload osb product")
    os.chdir("/home/iGMAS/gnss_product/osb/DCB/")
    for time,product_name in product_list: 
        if os.path.exists(product_name):
            os.system(f"tar -zcvf {product_name}.tar.gz {product_name}")
            upload([f"{product_name}.tar.gz"],"172.18.120.0","zhenghongjie","zhenghongjie",f"/data/iGMAS/gnss_product/products/osb/{time.gwk()}/")

def download_ion_daily():
    gmt = datetime.now()
    t = gnss_time(gmt.year,gmt.month,gmt.day)
    if (t.gwkd() not in [1,3,5]):
        return
    config=data_config("")
    config.data_info = {
        "ion_dir":ion_dir
    }
    ionf = ion_file(t-30,config,time_length=30) 
    ionf.download()

def osb_daily():
    gmt= datetime.now()
    t = gnss_time(gmt.year,gmt.month,gmt.day)
    t = t-14
    osb_main(t,1)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    osb_main(gnss_time(2020,284),7)
