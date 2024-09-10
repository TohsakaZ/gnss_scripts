#-*- coding:utf-8 -*- 

import time
import math
import copy
import logging
import jinja2
import os
from concurrent.futures import ThreadPoolExecutor
import xml.etree.ElementTree as et
from functools import partial

from .upd_main import gnss_upd,sat_system
from .upd_config import upd_config
from utils.turboedit import tb_main
from utils.rt_clk import clk_main
from utils.run import run
from utils.gnss_file import *
from utils.file_operation import copyfile,movefile,read_sitelist,run_tb,read_snxfile
from utils.config import basic_project_config
from utils.config import decorator_config
from utils.gnss_time import gnss_time
from utils.merge_ultra import merge_ultra_func
from utils.decorator import process_logger_decorator
from utils.xml_parse import great_xml


logger = logging.getLogger("main.ppp_main")


class ppp_config(basic_project_config):

    @decorator_config
    def time_beg(self):
        time_args = self.project_info["time_beg"].split()
        return gnss_time(*time_args)

    @decorator_config
    def time_length(self):
        time_length = int(self.project_info.get("time_length",1))
        return time_length

    @decorator_config
    def interval(self):
        interval = int(self.project_info.get("interval",30))
        return interval

    @decorator_config
    def srun_option(self):
        use_srun =  self.project_info.get("srun_option","false")
        if use_srun == "true":
            return True
        else:
            return False

    @decorator_config
    def work_dir(self,gnsst):
        return jinja2.Template(self.project_info["work_dir"]).render(t=gnsst)

    @decorator_config
    def satsys(self):
        return self.project_info["satsys"].split()

    @decorator_config
    def ppp_type(self):
        return self.project_info["ppp_type"].split()

    @decorator_config
    def sys_dir(self):
        return self.project_info["sys_dir"]

    @decorator_config
    def tb_bindir(self):
        return self.project_info["tb_bindir"]

    @decorator_config
    def bin_dir(self):
        return self.project_info["bin_dir"]

    @decorator_config
    def pdu_dir(self,gnss_t):
        return jinja2.Template(self.project_info["pdu_dir"]).render(t=gnss_t)

    @decorator_config
    def log_dir(self,gnss_t):
        return jinja2.Template(self.project_info["journal_dir"]).render(t=gnss_t)

    @decorator_config
    def ifcb_zero(self):
        if self.project_info.get("ifcb_zero","False").upper() == "True":
            return True
    
    def use_ultra_sp3(self):
        if self.project_info.get("use_ultra_sp3","False").upper() == "True":
            return True
        else:
            return False
 
    @decorator_config
    def use_rt_sp3(self):
        return self.project_info.get("use_rt_sp3","")

    @decorator_config
    def use_rt_orb(self):
        return self.project_info.get("use_rt_orb","")

    @decorator_config
    def use_rt_clkfile(self):
        return self.project_info.get("use_rt_clkfile","")

    @decorator_config
    def lite_tb(self):
        if self.project_info.get("lite_tb","False").upper()=="TRUE":
            return True
        else:
            return False

    @decorator_config
    def use_rt_clk(self):
        if self.project_info.get("use_rt_clk","False").upper() == "TRUE":
            return True
        else:
            return False
   
    @decorator_config
    def ac(self):
        return self.project_info.get("ac","cod")

    @decorator_config
    def upd_dir(self):
        return self.data_info["upd_dir"]

    @decorator_config
    def site_list_filename(self):
        return self.project_info.get("site_list_filename","site_list")
        
        
    @decorator_config
    def parallel_num(self):
        return int(self.project_info.get("parallel_num",1))

    @ decorator_config
    def create_all_project_dir(self,gnss_t):
        pass
        #os.makedirs(self.work_dir(gnss_t),exist_ok=True)
        #os.makedirs(self.pdu_dir(gnss_t),exist_ok=True)
        #os.makedirs(self.log_dir(gnss_t),exist_ok=True)

class gnss_ppp:

    def __init__(self,config,time,sys,ppp_type,tb_dir,orb_AC,rt_clk=""):
        self.config = copy.copy(config)
        self.t = time
        self.sys = sys
        self.ppp_type = ppp_type
        self.tb_dir = tb_dir

        self.set_AC(orb_AC)

        self.rt_clk = rt_clk

        self.ipnode=""
        self.upd_files = []

        if "fix" in ppp_type:
            self.upd_files = [f"upd_wl_{time.str_yeardoy()}",f"upd_nl_{time.str_yeardoy()}"]
        #for s in self.sys:
        #    if s == "R":
        #        s = "R_TRIMBLE"
        #    self.upd_files.append(f"upd_wl_{time.str_yeardoy()}_{s}")
        #    self.upd_files.append(f"upd_nl_{time.str_yeardoy()}_{s}")
        
        if "triple" in ppp_type:
            if "fix" in ppp_type:
                self.upd_files.append(f"upd_ewl_{time.str_yeardoy()}")
            self.ifcb_file= f"ifcb_{time.str_yeardoy()}_GCE"

        #self.config.project_info["work_dir"]+=f"/{sys}_{ppp_type}"
        work_dir = self.config.work_dir(self.t)+f"/{sys}_{ppp_type}"
        def work_dir_func():
            return work_dir
        self.config.work_dir = work_dir_func

        os.makedirs(work_dir,exist_ok=True)
        os.makedirs(work_dir+"/result",exist_ok=True)
        os.makedirs(work_dir+"/logger",exist_ok=True)

       
    def set_AC(self,ac):
        self.AC = ac
        if self.AC in ["igr","igs"] and self.satsys != "G":
            self.AC = "cod"


        time_pre = self.t-1
        time_post = self.t+1
   
        time_premon = self.t - 40

        self.gnss_files = {
            "dcb": dcb_triple_file(self.t, self.config),
            "nav": nav_file(self.t,self.config),
            "snx": snx_file(self.t, self.config),
            "sp3": sp3_file(self.t-1 , self.config, AC=self.AC,time_length=3),
            "clk": clk_file(self.t, self.config, AC=self.AC),
        } 

        if "triple" in self.ppp_type:
            self.gnss_files["dcb_triple"] = dcb_triple_file(self.t,self.config)

        gmt = time.gmtime()
        time_now = gnss_time(gmt.tm_year,gmt.tm_yday)
        if (time_now.mjd - self.t.mjd) > 40:
            self.gnss_files["dcb"] = dcb_triple_file(self.t,self.config)
            self.gnss_files["snx"] = snx_file(self.t,self.config)



    @process_logger_decorator(logger,"Clear Old Project data")
    def clear_data(self):
        os.system(f"rm -rf {self.config.work_dir()}/*")


    @process_logger_decorator(logger,"Copy system data")
    def copy_sysfile(self):

        # choose the right site list file
        copyfile(self.config.site_list_filename(),self.config.work_dir()+"/site_list",exist_ignore=False)

        copyfile(self.config.sys_dir()+"/"+f"{self.ppp_type}.xml",self.config.work_dir()+"/"+f"{self.ppp_type}.xml")

        #if "R" in self.satsys :
        #    movefile(self.config.work_dir()+"/"+"site_list_TRIMBLE",self.config.work_dir()+"/"+"site_list")


    @process_logger_decorator(logger,"Prepare PPP data")
    def prepare_data(self):
        
        # copy sys files
        self.copy_sysfile()
        
        #read site_list
        self.sites = read_sitelist(self.config.work_dir()+"/site_list")

        # copy obs log files
        if not self.config.lite_tb():
            os.chdir(self.config.work_dir())
            if not os.path.exists("./log_tb"):
                os.makedirs("./log_tb")
            for log_f in [f for f in os.listdir(self.tb_dir) if os.path.isfile(self.tb_dir+"/"+f)]:
                copyfile(self.tb_dir+f"/{log_f}",self.config.work_dir()+f"/log_tb/{log_f}")

            #check log file
            sites_log = []
            for site in self.sites:
                if os.path.exists(os.path.join(self.config.work_dir(),"log_tb",get_obsfilename(site,self.t)+".log")):
                    sites_log.append(site)
                else:
                    logger.info(f"Remove {site.upper()} for no log file")
            self.sites = sites_log

    @process_logger_decorator(logger,"write PPP xmlfile")
    def write_xmlfile(self,ifcb_zero=False):
        self.ppp_num = 0
        seq_len = math.floor(len(self.sites) / float(self.config.parallel_num()))
        rest_num = len(self.sites) - seq_len*self.config.parallel_num()
        for i  in range(self.config.parallel_num()):
            site_list = self.sites[i*seq_len:(i+1)*seq_len]
            if i < rest_num:
                site_list.append(self.sites[seq_len*self.config.parallel_num()+i])
            if len(site_list) == 0:
                break
            self.__write_one_xmlfile(site_list,f"ppp_{i+1:02}.xml",ifcb_zero)
            self.ppp_num+=1
       

    def __write_one_xmlfile(self,site_list,outfile_name,ifcb_zero=False):

        os.chdir(self.config.work_dir())

        ### Change xml file
        grt_xml = great_xml(f"{self.ppp_type}.xml")

        #crd = gen.find("crd")
        sites_crd = read_snxfile(" ".join(self.gnss_files["snx"].get_abspath_filelist()),site_list)

        # Generaal node
        grt_xml.set_gen_beg(self.t)
        grt_xml.set_gen_end(self.t)
        grt_xml.set_gen_interval(self.config.interval())
        grt_xml.set_gen_sys([sat_system(sys) for sys in self.sys])

        if "fix" in self.ppp_type:
            grt_xml.set_node_text(["inputs","upd"]," ".join(self.upd_files))

        # Inputs node
        grt_xml.set_input_clk(self.gnss_files["clk"])
        if self.rt_clk:
            grt_xml.set_node_text(["inputs","cas"],self.rt_clk)
        if self.config.use_rt_clkfile():
            grt_xml.set_node_text(["inputs","cas"],self.config.use_rt_clkfile())

        grt_xml.set_input_nav(self.gnss_files["nav"])

        grt_xml.set_input_sp3(self.gnss_files["sp3"])

        if self.config.use_ultra_sp3():
            ultra_list = merge_ultra_func(self.config.work_dir(),self.config,self.t,1,"wum_ultra")
            grt_xml.set_node_text(["inputs","sp3"]," ".join(ultra_list))

        if self.config.use_rt_sp3():
            grt_xml.set_node_text(["inputs","sp3"],self.config.use_rt_sp3())

        if self.config.use_rt_orb():
            grt_xml.set_node_text(["inputs","sp3"],"")
            grt_xml.set_node_text(["inputs","orb"],self.config.use_rt_orb())

        grt_xml.set_input_snx(self.gnss_files["snx"])
        grt_xml.set_input_dcb(self.gnss_files["dcb"])
        if "triple" in self.ppp_type:
            grt_xml.set_node_text(["inputs","ifcb"],self.ifcb_file)
            grt_xml.set_input_dcb(self.gnss_files["dcb_triple"])
        

        # Turboedit node
        if self.config.lite_tb():
            grt_xml.set_node_attribute(["turboedit"],"lite_mode","true")
        else:
            grt_xml.set_node_attribute(["turboedit"],"lite_mode","false")
            
        # Receiver and obs and paramters
        grt_xml.set_input_rno_by_site(self.config.obs_dir,site_list,self.t)
        grt_xml.set_gen_rec(site_list)
        for i,site in enumerate(site_list):

            grt_xml.add_node(["parameters","STA"],
                             {"ID": site.upper(),"sigCLK":"9000","sigZTD":"0.201","sigPOS":"100_100_100","sigTropPd":"0.015"},"")

            if sites_crd.get(site):
                grt_xml.add_node(["receiver","rec"],
                                 {"id": site.upper(),"X":str(sites_crd[site][0]),"Y":str(sites_crd[site][1]),"Z":str(sites_crd[site][2])},"")

        #TODO: its information should be setted from ini file
        grt_xml.set_node_attribute(["process",],"sysbias_model","AUTO+WHIT")

        # Outputs node 
        zero_tail = ""
        if ifcb_zero:
            zero_tail = "_zero"
        grt_xml.set_output_applog(f"logger/LOGRT_{outfile_name}.log ")
        grt_xml.set_node_text(["outputs","ppp"],f"result/$(rec)_{self.t.str_yeardoy()}_{self.sys}_{self.ppp_type}.ppp{zero_tail}")
        grt_xml.set_node_text(["outputs","enu"],f"result/$(rec)_{self.t.str_yeardoy()}_{self.sys}_{self.ppp_type}.enu{zero_tail}")
        grt_xml.set_node_text(["outputs","flt"],f"result/$(rec)_{self.t.str_yeardoy()}_{self.sys}_{self.ppp_type}.flt{zero_tail}")
        grt_xml.set_node_text(["outputs","recover"],f"result/$(rec)_{self.t.str_yeardoy()}_{self.sys}_{self.ppp_type}.res{zero_tail}")


        grt_xml.write(outfile_name)





    def run_ppp(self):
                
        os.chdir(self.config.work_dir()) 
 
        thread_list = []
        with ThreadPoolExecutor(max_workers=self.ppp_num) as pool:
            cmd_list  = [f"{self.config.bin_dir()}/great_ppplsq -x ppp_{i+1:02}.xml > {self.config.work_dir()}/logger/ppp_{i+1:02}.std_out 2>&1" for i in range(self.ppp_num)]
            #all_works = [pool.submit(run,cmd_list[i],ipnode = self.ipnode,log_info=True) for i in range(self.ppp_num)]
            all_works = [pool.submit(os.system,cmd_list[i]) for i in range(self.ppp_num)]

            normal_end = True
            for future in concurrent.futures.as_completed(all_works):
                try:
                    res = future.result()
                except Exception as e:
                    normal_end = False
                    logger.exception(f"PPP Thread Process fail! ")

        if not normal_end:
            #logger.error("Some PPP Thread Fail! Checkt the Log File!")
            raise RuntimeError("Some PPP Thread Fail! Checkt the Log File!")
                
    @process_logger_decorator(logger,"Convert ifcb to zero")
    def convert_ifcb(self,orig_f,new_f):
        line_list=[]
        with open(orig_f,"r") as myfile:
            for line in myfile:
                if len(line.split()) == 4:
                    line = line[:16]+" 0.000"+line[22:]
                line_list.append(line)
        with open(new_f,"w") as myfile:
            myfile.writelines(line_list)


    @process_logger_decorator(logger,"PPP Main Process")
    def main_process(self):

        #self.clear_data()

        self.prepare_data()

        self.write_xmlfile()

        self.run_ppp()
        
        if "triple" in self.ppp_type and self.config.ifcb_zero():
            copyfile(self.ifcb_file,self.ifcb_file+"_bak")
            self.write_xmlfile(ifcb_zero=True)
            self.convert_ifcb(self.ifcb_file+"_bak",self.ifcb_file)
            self.run_ppp()

    

class ppp_ctl_pool:

    def __init__(self,config):
        self.config = config
        self.logger = logger
        self.logger.setLevel(logging.INFO)

    def run_ifcb(self, t):
        ifcb_dir = self.config.work_dir(t) + "ifcb_dir"
        if not os.path.exists(ifcb_dir):
            os.makedirs(ifcb_dir)


        def work_dir_func(gnsst):
            return ifcb_dir
        def EWL():
            return True
        upd_cfg = upd_config(self.config.configfile)
        upd_cfg.work_dir =work_dir_func
        upd_cfg.EWL_option = EWL
        upd = gnss_upd(t,upd_cfg,orb_AC=self.config.ac(),site_list=self.config.site_list_filename(),ambupd_parallel=self.config.parallel_num())
        upd.prepare_data(sites_num=1)
        upd.run_tb("12")
        upd.run_tb("13")
        upd.write_ifcb_xmlfile()
        upd.run_ifcb()
        copyfile(ifcb_dir+"/"+upd.ifcb_outfile,self.config.upd_dir()+"/"+upd.ifcb_outfile)

    def run_clk(self,t,sys):
        clk_work_dir = os.path.join(self.config.work_dir(t),"rt_clk_dir")
        sites = read_sitelist("/home/zhenghongjie/work/pod_sysdata/site_list_srif_merge_125")
        return clk_main(t,clk_work_dir,sys,self.config,sites)

    def run_tb(self,t):
        tb_work_dir = os.path.join(self.config.work_dir(t),"tb_dir")
        if not os.path.exists(tb_work_dir):
            os.makedirs(tb_work_dir)

        for f in os.listdir(self.config.sys_dir()):
            copyfile(self.config.sys_dir()+f"/{f}",tb_work_dir+f"/{f}")

        nav_f = nav_file(t,self.config)
        nav_f.copy2dstdir(tb_work_dir)
        os.chdir(tb_work_dir)
        brdmfile = f"brdm{t.str_doy()}0.{t.str_yr()}p"
        os.system(f"sed -i '/I0/,+7d' {brdmfile}")
        os.system(f"sed -i '/I1/,+7d' {brdmfile}")

        sites = read_sitelist(tb_work_dir+"/"+self.config.site_list_filename())
        #obsfiles = obs_file(t,sites,self.config)
        #sites = obsfiles.copy2dstdir(tb_work_dir)
        logger.info(f"sites num :{len(sites)}")

        tb_main(self.config,t,"turboedit12.xml",sites,"log_tb",self.config.parallel_num())

        #run_tb(t,tb_work_dir,self.config.tb_bindir(),sites,"12","log_tb",self.config.parallel_num())
        #run_tb(t,tb_work_dir,self.config.tb_bindir(),sites,"13","log_tb",self.config.parallel_num())

    def start(self):

        sys_list = self.config.satsys()
        type_list = self.config.ppp_type()
        for i in range(self.config.time_length()):
            t = self.config.time_beg() + i

            rt_clk =""
            # add tb work
            if not self.config.lite_tb():
               self.logger.info("Runing tb and ifcb "+t.str_yeardoy())
               self.run_tb(t)

            if self.config.use_rt_clk():
                self.logger.info("Runing rt clk"+t.str_yeardoy())
                rt_clk = self.run_clk(t,sys_list[0])

            #self.run_ifcb(t)
            
            # add ppp work
            for sys in sys_list:
                for ppp_type in type_list:
                    cfg = copy.copy(self.config)
                    ppp = gnss_ppp(cfg,t,sys,ppp_type,cfg.work_dir(t)+"/tb_dir/log_tb",self.config.ac(),rt_clk)
                    try:
                        ppp_info = "PPP "+ppp_type+" " +sys
                        self.logger.info("Begin "+ppp_info)
                        ppp.main_process()
                    except Exception as e:
                        self.logger.info(f"PPP {t.str_yeardoy()} fail!")
                        raise 
                    self.logger.info(ppp_info+" : Normal End")
                        #continue

