#-*- coding:utf-8 -*-

import os
import logging
from utils.gnss_time import gnss_time
from utils.transport import upload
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
    product_list = [ [t+i,f"WHU{(t+i).gwk()}{(t+i).gwkd()}.BIA"] for i in range(length)]
    logger.info("upload osb product")
    os.chdir("/home/iGMAS/gnss_product/osb/DCB/")
    for time,product_name in product_list: 
        os.system(f"tar -zcvf {product_name}.tar.gz {product_name}")
        upload([f"{product_name}.tar.gz"],"172.18.120.0","zhenghongjie","zhenghongjie",f"/data/iGMAS/gnss_product/products/osb/{time.gwk()}/")

def download_ion():
    gmt = datetime.now()
    os.chdir(ion_dir)
    os.system(f"wget ftp://ftp.aiub.unibe.ch/CODE/{gmt.year}/*.ION.Z")

def osb_daily():
    gmt= datetime.now()
    t = gnss_time(gmt.year,gmt.month,gmt.day)
    t = t-14
    osb_main(t,1)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    #osb_main(gnss_time(2020,245),38) 
    download_ion()