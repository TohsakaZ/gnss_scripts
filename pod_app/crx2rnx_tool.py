import os
import logging
from pod_app.cmd_great import cmd
import sys
import argparse
import configparser

logging.basicConfig(level=logging.INFO)

class info():
    def __init__(self,year,doy,cmd):
        self.year=year
        self.doy=doy
        self.obs_dir=f"/home/qywang3/project/iGMAS/gnss_data/obs/{self.year:04}/{self.doy:03}"
        self.yr=self.year-int(self.year/1000)*1000
        self.cmd=cmd

    def run(self):
        obs_Files = [f for f in os.listdir(self.obs_dir)]
        for f in obs_Files:
            if os.path.splitext(f)[1]==f'.{self.yr}d':
                obs_path=self.obs_dir+'/'+f
                crx_cmd=self.cmd.cmd_crx2rnx(obs_path)
                dest_file=obs_path[:-1]+'o'
                #print (dest_file)
                if not os.path.exists(dest_file):
                    logging.info(crx_cmd)
                    os.system(crx_cmd)

def d2o(year,doy,count):
    sys.path.append("/home/qywang3/workfs/iGMAS/Scripts")
    fname='/home/qywang3/project/iGMAS/pod_sysdata/pod_config_cs.ini'
    command=cmd(fname)

    for i in range(count):
        INFO=info(year,doy+i,command)
        INFO.run()

def config_download(year,doy,time_length):
    fname='/home/qywang3/project/iGMAS/pod_sysdata/download_cs.ini'
    if not os.path.exists(fname):
        logging.error("Don't give " + fname)
        exit(1)
    gmt = time.gmtime()
    time_length = 1
    t=gnss_time(gmt.tm_year,gmt.tm_yday)
    t_pre=t-1
    t_premon=t-40

    conf=configparser.ConfigParser()
    conf.read(fname)

    conf.set("download_obs","time_beg",f"{t.year()} {t.doy()}")
    conf.set("download_obs","time_length","1")

    conf.set("download_nav","time_beg",f"{t_pre.year()} {t_pre.doy()}")
    conf.set("download_obs","time_length","2")

    conf.set("download_sp3","time_beg",f"{t_pre.year()} {t_pre.doy()}")
    conf.set("download_sp3","time_length","2")

    conf.set("download_snx","time_beg",f"{t_premon.year()} {t_premon.doy()}")
    conf.set("download_snx","time_length","1")

    conf.set("download_dcb","time_beg",f"{t_premon.year()} {t_premon.doy()}")
    conf.set("download_dcb","time_length","1")

    conf.write(open(fname, "w"))

    command=cmd.cmd_download()
    print (command)



if __name__ == "__main__":
    #parser = argparse.ArgumentParser()

    #parser.add_argument("year",help="year",type=int)
    #parser.add_argument("doy",help="doy",type=int)
    #parser.add_argument("count",help="days need to convert",type=int)
    #args = parser.parse_args()

    #year=args.year
    #doy=args.doy
    #count=args.count

    #d2o(year,doy,count)
    config_download()

