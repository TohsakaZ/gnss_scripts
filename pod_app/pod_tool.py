#-*- coding:utf-8 -*-

from config import * 
from pod import *

import logging
import logging.config
import configparser 
import getopt
import traceback
from sys import argv


logger = logging.getLogger("main")

def usage():
    print("python(3) main.py -g <gnss-configfile> -l <log-configfile> --year <year> --doy <doy> --count <count_day> --time_args <1 or 3> --satsys <satsys:G>")
    exit(1)

def getOptions():
    gnss_configfile = ""
    log_configfile = ""
    year=0
    doy =0
    count = 1
    time_args = 3
    satsys = "GRECJ"

    opts,args = getopt.getopt(argv[1:],"g:l:",["year=","doy=","count=","time_args=","satsys="])

    for option,value in opts:
        if option in ('-g'):
            gnss_configfile = value
        elif option in ('-l'):
            log_configfile = value
        elif option in ("--year"):
            year = int(value)
        elif option in ("--doy"):
            doy = int(value)
        elif option in ("--time_args"):
            time_args = int(value)
        elif option in ("--satsys"):
            satsys = str(value)
        elif option in ("--count"):
            if (int(value) > 1):
                count = int(value)

    if (gnss_configfile == "" or log_configfile == "" or year ==0 or doy == 0):
        print("Arguments is Wrong! ")
        usage()

    return gnss_configfile,log_configfile,year,doy,count,time_args,satsys
#
#def rapid_pod_main(t,gnss_configfile):
#
#    #Read GNSS config file
#    logger.info("Read gnss config file!")
#    cfg = gnss_config(gnss_configfile) 
#    logger.info("Finish read gnss config file!")
#
#    #set time
#    cmd = cmd_panda_pod(cfg.bin_dir(),t)
#    proc = gnss_pod(t,cmd,cfg)
#
#    #Prepare data
#    logger.info("Begin prepare data")
#    proc.prepare_data()
#    logger.info("Finish prepare data")
#
#    #Process data
#    logger.info(f"Begin process {t.year} {t.doy:03} data")
#    proc.process_data(max_iter=3,ambcon=True)
#    logger.info(f"Finish process {t.year} {t.doy:03} data")



if __name__ == "__main__":
    current_dir = os.getcwd()

    gnss_configfile,log_configfile,year,doy,count,time_args,satsys = getOptions()
    #Setup log file
    logging.config.fileConfig(log_configfile)

    t = GNSS_time()

    for it in range(count):
        #t.set_ydoy(2019,120+it)
        os.chdir(current_dir)
        t.set_ydoy(year,doy+it)
        try:
            rapid_pod_main(t,gnss_configfile,time_args=time_args,satsys=satsys)
        except Exception:
            logger.error(traceback.format_exc())
            logger.error(f"Process {t.year} {t.doy:03} pod data fail! Please Check!",exc_info=True)
            continue
