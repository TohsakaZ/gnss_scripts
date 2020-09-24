#-*- coding:utf-8 -*-

import os
import logging
import logging.config
import concurrent.futures
import copy
from concurrent.futures import ThreadPoolExecutor

import jinja2
from .upd_config import upd_config
from .upd_main import gnss_upd,merge_updnl,merge_updwl



# UPD CONTROL pool
class upd_ctl_pool:
 
    def __init__(self, upd_cfg):
        self.config = upd_cfg
        self.finish = {}
        self.fail = {}
        self.logger = logging.getLogger("upd_control")
        self.logger.setLevel(logging.INFO)
    
    def start(self):
        self.all_works = []
        self.merge_works=[]
        ## Get all works
        for i in range(self.config.time_length()):
            t = self.config.time_beg() + i 
            upd_cfg = copy.copy(self.config)
            self.merge_works.append([])
            for sys in upd_cfg.satsys():
                self.all_works.append(gnss_upd(t, upd_cfg, sys, upd_cfg.ac(), "site_list_" + sys, upd_cfg.parallel_num()))
                if "R" not in sys or sys=="R_TRIMBLE":
                    self.merge_works[-1].append(self.all_works[-1])
                
        for task in self.all_works:
            # format logging module
            set_upd_log_config(task,upd_cfg.log_dir(task.t))
            task_info = " ".join([task.t.str_year(),task.t.str_doy(),task.satsys])
            try:
                self.logger.info(task_info+" Running...")
                task.main_process()
            except Exception as e:
                self.logger.info(task_info+" Fail!")
                self.fail.setdefault(task.t.mjd,[]).append(task)
                continue
            self.finish.setdefault(task.t.mjd,[]).append(task)
            self.logger.info(task_info+"Success!")
   
    def upload_pdu():
        pass

    def merge_pdu(self):
        for items in self.merge_works:
            os.chdir(self.config.pdu_dir(items[0].t))
            if self.config.WL_option():
                wl_list = [item.wl_outfile for item in items]
                merge_updwl(wl_list,f"upd_wl_{items[0].t.str_yeardoy()}_GREC")

            if self.config.NL_option():
                nl_list = [item.nl_outfile for item in items]
                merge_updnl(nl_list,f"upd_nl_{items[0].t.str_yeardoy()}_GREC")

            if self.config.EWL_option():
                ewl_list = [item.ewl_outfile for item in items]
                merge_updwl(ewl_list,f"upd_ewl_{items[0].t.str_yeardoy()}_GEC")
    def send_report():
        pass

    def get_report(self):
        str_info = f"ALL UPD Task Begin from {self.config.time_beg().str_yeardoy()}  time_lgenth: {self.config.time_length()} \n"
        str_info += f"ALL Task num is {len(self.all_works)} \n"
        str_info += f"Finish Num is {len(self.finish)}\n"
        str_info += F"Fail Num is {len(self.fail)}\n"
        return str_info

def set_upd_log_config(upd_obj,log_dir):
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    log_file = log_dir+f"/upd_{upd_obj.t.str_yeardoy()}_{upd_obj.satsys}.log"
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

  

