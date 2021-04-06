#-*- coding:utf-8 -*-

import sys
import os
import copy
import logging
from utils.file_operation import copyfile
from .upd_main import gnss_upd


class gnss_ifcb(gnss_upd):

    def ifcb_main(self):
        self.prepare_data(clear_old=False)
        self.run_tb(tb_type="12")
        self.run_tb(tb_type="13")
        self.write_ifcb_xmlfile()
        self.run_ifcb()
        copyfile(self.config.work_dir()+"/"+self.ifcb_outfile,self.config.pdu_dir(self.t)+"/"+self.ifcb_outfile)


class ifcb_ctl_pool:
    def __init__(self,cfg):
        self.config = cfg
        self.logger = logging.getLogger("ifcb_control")
        sh = logging.StreamHandler(sys.stdout)
        sh.setLevel(logging.INFO)
        sh.setFormatter(logging.Formatter(fmt="%(asctime)s - %(levelname)s: %(message)s "))
        self.logger.addHandler(sh)

    def start(self):
        self.all_works=[]
        for i in range(self.config.time_length()):
            t = self.config.time_beg()+i
            set_ifcb_log_config(t,self.config.log_dir(t))
            ifcb_cfg = copy.copy(self.config)
            self.logger.info(f"ifcb {t.str_yeardoy()} running...")
            gnss_ifcb(t,ifcb_cfg,orb_AC="cod",ambupd_parallel=ifcb_cfg.parallel_num()).ifcb_main()
            self.logger.info(f"ifcb {t.str_yeardoy()} finish!") 

def set_ifcb_log_config(t,log_dir):
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    log_file = log_dir+f"/ifcb_{t.str_yeardoy()}.log"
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

        
