#!/home/zhenghongjie/software/python3/bin/python3
#-*- coding:utf-8 -*=


import os
import logging 
import logging.config
import configparser
from sys import argv
from functools import partial

from .data import download_eop_daily, update_eop

from utils.config import data_config 
from utils.gnss_time import gnss_time 
from utils.file_operation import read_sitelist
from utils import gnss_file


dict_config = {
        "version":1,
        "formatters":
        {
            "brief": {
                "format":'%(asctime)s %(levelname)8s %(message)s'
            }
        },
        "handlers":
        {
            "console": {
                "class":"logging.StreamHandler",
                "level": "INFO",
                "formatter": "brief",
                "stream":"ext://sys.stdout"
            },
            "file": {
                "class":"logging.FileHandler",
                "level":"INFO",
                "formatter": "brief",
                "filename":"download.log"
            }
        },
        'loggers': {
            'root': {
                'handlers': ['file', 'console'],  # 这里把上面定义的两个handler都加上，即log数据既写入文件又打印到屏幕
                'level': 'INFO',
            },
        },
    }


def get_download_obj(download_type,time,time_length,config,items):
    if download_type == "download_obs":
        site_list_file = items.get("site_list_file","site_list")
        ac = items.get("ac","mgex")
        is_hour=items.get("is_hour","false")
        if is_hour[0] == "T" or is_hour[0]=="t":
            is_hour=True
        else:
            is_hour=False
        site_list = read_sitelist(site_list_file)
        return  gnss_file.obs_file(time,site_list,config,ac,time_length,is_hour)
    elif download_type == "download_nav":
        return  gnss_file.nav_file(time,config,time_length)
    elif download_type == "download_sp3":
        AC = items.get("ac","igs")
        sp3_file =  gnss_file.sp3_file(time,config,AC=AC,time_length=time_length)
        return sp3_file
        
    elif download_type == "download_clk":
        AC = items.get("ac","igs")
        interval =  int(items.get("interval","30"))
        clk_file =  gnss_file.clk_file(time,config,AC=AC,time_length=time_length,Interval=interval)
        clk_file.src_files[0] = f"{clk_file.AC.lower()}{clk_file.t.gwk():4}{clk_file.t.gwkd()}.clk"
        return clk_file

    elif download_type == "download_dcb":
        return  gnss_file.dcb_file(time,config,time_length=time_length)
    elif download_type == "download_dcb_triple":
        return  gnss_file.dcb_triple_file(time,config,time_length=time_length)

    elif download_type == "download_snx":
        return gnss_file.snx_file(time, config, time_length=time_length, AC=items.get("ac", "igs"))

    elif download_type == "download_slr":
        return gnss_file.slr_file(time,config,time_length=time_length)
    else :
        return None

def main(config_file):

    #logging.config.dictConfig(dict_config)
    logging.basicConfig(
        level=logging.INFO,
        format="[%(asctime)s  %(levelname)-8.8s  %(name)-24.24s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    if not os.path.exists(config_file):
        logging.error(f"Currecnt Working Dir don't exist the configfile : {config_file}")
        return

    cfg = data_config(configfile=config_file)

    cf = configparser.ConfigParser()
    cf.read(config_file)

    downloads = []
    for section in cf.sections():
        items = cf[section]
        if section == "download_eop":
            if not items.get("year", "").strip():
                continue
            downloads.append(partial(
                update_eop, items.getint("year"), items.getint("nyear"), cfg,
            ))
            continue
        if section == "download_eop_daily":
            downloads.append(partial(download_eop_daily, cfg))
            continue
        if not items.get("time_beg",""):
            continue

        time_beg = items["time_beg"].split()
        t = gnss_time(*time_beg)
        time_hour = items.get("time_hour",None)
        if time_hour is not None:
            try:
                time_hour = int(time_hour)
                t.set_hour(time_hour)
            except ValueError as e:
                print("Time hour value is Wrong",time_hour) 

        time_length = int(items.get("time_length",1))

        gnss_obj = get_download_obj(section, t, time_length, cfg, items)
        downloads.append(partial(gnss_obj.download, thread_num=cfg.thread_num()))

    succeeded = True
    for download in downloads:
        if download() is False:
            succeeded = False
    return succeeded


        
def test_same():
    logging.config.dictConfig(dict_config)
    cfg = data_config("test.ini")
    cfg.data_info["dcb_dir"] = 'test'
    cfg.data_info["snx_dir"] = "test"
    t = gnss_time(2019,100)
    obj = gnss_file.snx_file(t,cfg,50)

    print(len(obj.src_files))

if __name__ == "__main__":
    #main()
    test_same()