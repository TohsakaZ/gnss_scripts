#-*- coding-f:utf-8 -*-

import os
import time
import logging
from .gnss_time import gnss_time

def update_poleut1(work_dir,bin_eop,year,update_type='daily'):
    os.chdir(work_dir)
    os.system("rm ./finals2000A*")    
    if not os.path.exists('leap_seconds'):
        logging.error("No leap_seconds file, please check!")
        exit(1)
    
    if update_type == 'daily':
        gmt = time.gmtime()
        os.system("wget ftp://ftp.iers.org/products/eop/rapid/daily/finals2000A.daily")
        os.system(f"{bin_eop}/conveop finals2000A.daily -inp poleut1 -out poleut11 -year {gmt.tm_year}")
    else:
        os.system("wget ftp://ftp.iers.org/products/eop/rapid/standard/finals2000A.data")
        os.system(f"{bin_eop}/conveop finals2000A.data -inp poleut1 -out poleut11 -year {year}")
    

    