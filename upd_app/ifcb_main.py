#-*- coding:utf-8 -*-

import sys
import os
import copy
import logging
import concurrent.futures
from concurrent.futures import ThreadPoolExecutor
from utils.file_operation import copyfile,create_dir,movefile
import utils.xml_parse as uxl
from utils.run import run
from .upd_main import gnss_upd,sat_system


class gnss_ifcb(gnss_upd):

    def write_clk_xmlfile(self,xmlfile_name,freq1,freq2,freq2gal,site_num=None):
        if not site_num:
            site_num = len(self.sites)
        grt_xml = uxl.great_xml(xmlfile_name) 
        grt_xml.set_gen_beg(self.t)
        grt_xml.set_gen_end(self.t)
        grt_xml.set_gen_sys(["GPS","GAL"])
        grt_xml.set_gen_interval(300)
        grt_xml.set_gen_rec(self.sites[:site_num])

        grt_xml.set_input_rno_by_site("",self.sites[:site_num],self.t)
        grt_xml.set_input_nav(self.gnss_files["nav"])
        grt_xml.set_input_sp3(self.gnss_files["sp3"])
        #grt_xml.set_input_dcb(self.gnss_files["dcb"])
        grt_xml.set_input_snx(self.gnss_files["snx"])
        grt_xml.set_node_text(["inputs","biabern"]," ".join(self.gnss_files["dcb"].get_abspath_filelist()))

        grt_xml.set_process_cmb_equ_multi_thread(self.config.cmb_equ_multi_thread())
        grt_xml.set_process_matrix_remove(self.config.matrix_remove())
        grt_xml.set_process_num_thread(self.config.num_threads())
        grt_xml.set_process_lsq_mode(self.config.lsq_mode())

        grt_xml.set_node_attribute(["turboedit"],"lite_mode",self.config.realtime_tb())

        grt_xml.set_node_text(["outputs","satclk"],f"clk_{self.t.str_yeardoy()}_E01_{freq1}{freq2}")
        grt_xml.set_node_text(["outputs","recclk"],f"rec_{self.t.str_yeardoy()}_{freq1}{freq2}")
        grt_xml.set_node_text(["outputs","recover"],f"res_{self.t.str_yeardoy()}_{freq1}{freq2}")

        grt_xml.set_node_text(["gps","band"],f"{freq1} {freq2}")
        grt_xml.set_node_text(["gal","band"],f"{freq1} {freq2gal}")

        grt_xml.write()

    def edit_turboedit_xml(self,sites,xmlfile_name,bds_band=[2,7,6]):
        grt_xml = uxl.great_xml(xmlfile_name);
        grt_xml.set_gen_beg(self.t)
        grt_xml.set_gen_end(self.t)
        grt_xml.set_gen_sys([ sat_system(sys) for sys in  self.config.satsys()])

        grt_xml.set_input_rno_by_site("./",sites,self.t)
        grt_xml.set_input_nav(self.gnss_files["nav"])

        grt_xml.set_node_text(["bds","band"]," ".join(bds_band))

        log_tb_dir = self.config.work_dir()+"/log_tb"
        create_dir(log_tb_dir)
        left_sites=[]
        for site_name in sites:
            if os.path.exists(log_tb_dir+f"/{site_name.lower()}{self.t.str_yeardoy()}0.{self.t.str_yr()}o.log"):
                continue
            left_sites.append(site_name)
        grt_xml.set_gen_rec(left_sites)
        grt_xml.set_output_ambflagdir(log_tb_dir)
        grt_xml.set_output_applog("great_turboedit.app_log_"+xmlfile_name)

        grt_xml.write()

    def great_tb(self):
        os.chdir(self.config.work_dir())
        cmdd = []
        site_num = len(self.sites)
        site_num = int(site_num / self.ambupd_parallel)
        for i in range(self.ambupd_parallel):
            if i!= (self.ambupd_parallel-1):
                cur_sites = self.sites[i*site_num:(i+1)*site_num]
            else:
                cur_sites = self.sites[i*site_num:]
            xmlfile_name= f"tb.xml_{i}"
            copyfile("tb.xml",xmlfile_name)
            self.edit_turboedit_xml(cur_sites,xmlfile_name,self.config.bds_band())
            cmdd.append(f"{self.config.bin_dir()}/great_turboedit -x {xmlfile_name}")
        with ThreadPoolExecutor(max_workers=self.ambupd_parallel) as pool:    
            all_works=[pool.submit(run,cmdd[i],log_info=True) for i in range(len(cmdd))]
            for future in concurrent.futures.as_completed(all_works):
                try:
                    res = future.result()
                except Exception as e:
                    logger.exception("Great log Thread Process fail! ")
                
    def run_clk(self):
        cmd = f"{self.config.bin_dir()}/great_pcelsq -x pcelsq.xml > pcelsq_stout.log 2>&1"
        run(cmd,log_info=True)

    def clk_main(self):
        self.prepare_data(clear_old=False)
        #self.great_tb()
        # run clk
        self.write_clk_xmlfile("pcelsq.xml",1,2,5)
        self.run_clk()
        os.chdir(self.config.work_dir())
        logfiles=[]
        logfiles_bak=[]
        for site in self.sites:
            logfile = f"./log_tb/{site.lower()}{self.t.str_doy()}0.{self.t.str_yr()}o.log"
            logfiles.append(logfile) 
            logfile_bak = f"./log_tb_bak/{site.lower()}{self.t.str_doy()}0.{self.t.str_yr()}o.log13"
            logfiles_bak.append(logfile_bak)

        movefile("./log_tb","./log_tb_bak")
        create_dir("./log_tb") 
        for f1,f2 in zip(logfiles_bak,logfiles) :
            copyfile(f1,f2)
        self.write_clk_xmlfile("pcelsq.xml",1,5,7)
        self.run_clk()
        run("rm -rf ./log_tb")
        movefile("./log_tb_bak","./log_tb")
        
       

    def ifcb_main(self):
        self.prepare_data(clear_old=False)
        #self.great_tb()
        self.ifcb_outfile = f"ifcb_opensoure_v3_{self.t.str_yeardoy()}_"+"".join(self.config.satsys())+"".join(self.config.bds_band())
        self.write_ifcb_xmlfile()
        self.run_ifcb(bin_name="GREAT-IFCB")
        copyfile(self.config.work_dir()+"/"+self.ifcb_outfile,self.config.pdu_dir(self.t)+"/"+self.ifcb_outfile)
        
        # run ewl
        #self.write_ewlxmlfile(True)
        #self.run_ewl()
        #copyfile(self.config.work_dir()+"/"+self.ewl_outfile,self.config.pdu_dir(self.t)+"/"+self.ewl_outfile)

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
        
