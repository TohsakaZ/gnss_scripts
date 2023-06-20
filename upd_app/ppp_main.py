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
        return jinja2.Template(super().work_dir()).render(t=gnsst)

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
    def ifcb_zero(self):
        if self.project_info.get("ifcb_zero","False") == "True":
            return True
    
    def use_ultra_sp3(self):
        if self.project_info.get("use_ultra_sp3","False") == "True":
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
        if self.project_info.get("lite_tb","False")=="True":
            return True
        else:
            return False

    @decorator_config
    def use_rt_clk(self):
        if self.project_info.get("use_rt_clk","False") == "True":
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
        if not os.path.exists(self.config.work_dir()):
            os.makedirs(self.config.work_dir())

       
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
            "snx": snx_file(time_premon, self.config),
            "sp3": sp3_file(self.t, self.config, AC=self.AC),
            "sp3_pre": sp3_file(time_pre, self.config, AC=self.AC),
            "sp3_post": sp3_file(time_post, self.config, AC=self.AC),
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

        ## copy sys data
        sys_files = [f for f in os.listdir(self.config.sys_dir()) ]
        for f in sys_files:
            copyfile(self.config.sys_dir()+"/"+f,self.config.work_dir()+"/"+f)

        # choose the right site list file
        movefile(self.config.work_dir()+"/"+self.config.site_list_filename(),self.config.work_dir()+"/site_list",exist_ignore=False)

        #if "R" in self.satsys :
        #    movefile(self.config.work_dir()+"/"+"site_list_TRIMBLE",self.config.work_dir()+"/"+"site_list")


    @process_logger_decorator(logger,"Prepare PPP data")
    def prepare_data(self):
        
        #copy gnssfiles
        for gnss_type in self.gnss_files.keys():
            try:
                self.gnss_files[gnss_type].copy2dstdir(self.config.work_dir())
            except Exception as e:
                if gnss_type != "sp3_post":
                    error_info = f"Can't Get the GNSS data! {gnss_type}:{self.gnss_files[gnss_type].src_files[0]}"
                    if gnss_type.find("sp3") != -1 or gnss_type.find("clk") != -1:
                        raise upd_eph_error(error_info)
                    else:
                        raise RuntimeError(error_info) from e
                else:
                    continue

        # copy upd files
        if "fix" in self.ppp_type:
            for upd_f in self.upd_files:
                copyfile(self.config.upd_dir()+f"/{upd_f}",self.config.work_dir()+f"/{upd_f}",exist_ignore=False)

        # copy ifcb files
        if "triple" in self.ppp_type:
            copyfile(self.config.upd_dir()+f"/{self.ifcb_file}",self.config.work_dir()+f"/{self.ifcb_file}",exist_ignore=False)

        # copy sys files
        self.copy_sysfile()
        
        #read site_list
        self.sites = read_sitelist(self.config.work_dir()+"/site_list")

        # copy obs and log files
        self.all_obsfiles = obs_file(self.t,self.sites,self.config,hour=True)
        #self.sites = all_obsfiles.copy2dstdir(self.config.work_dir())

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
        tree = et.parse(f"{self.ppp_type}.xml")
        root = tree.getroot()

        gen = root.find("gen")
        beg = gen.find("beg")
        end = gen.find("end")
        beg.text = f"{self.t.str_year()}-{self.t.str_month()}-{self.t.str_day()} 00:00:00"
        end.text =  f"{self.t.str_year()}-{self.t.str_month()}-{self.t.str_day()} 06:00:00"
        interval = gen.find("int")
        interval.text = str(self.config.interval())
        
        sys = gen.find("sys")

        sys.text = " ".join([ sat_system(sys) for sys in self.sys]) 
        rec = gen.find("rec")
        rec.text = ""
        #crd = gen.find("crd")
        sites_crd = read_snxfile(self.gnss_files["snx"].src_files[0],site_list) 


        inputs = root.find("inputs")
        if "fix" in self.ppp_type:
            upd = inputs.find("upd")
            upd.text = " ".join(self.upd_files)
        rinexo = inputs.find("rinexo")
        rinexo.text = ""
        rinexc = inputs.find("rinexc")
        rinexc.text = self.gnss_files["clk"].src_files[0]
        if self.rt_clk:
            rinexc.text = self.rt_clk
        rinexn = inputs.find("rinexn")
        rinexn.text = self.gnss_files["nav"].src_files[-1]

        rinex_sp3 = inputs.find("sp3")
        #rinex_sp3.text = f" {self.gnss_files["sp3"].src_files[0]} {self.gnss_files["sp3_pre"].src_files[0]} {self.gnss_files["sp3_post"].src_files[0]} "                      
        sp3 = self.gnss_files["sp3"]
        sp3_pre = self.gnss_files["sp3_pre"]
        sp3_post = self.gnss_files["sp3_post"]
        rinex_sp3.text = f" {sp3.src_files[0]} {sp3_pre.src_files[0]} {sp3_post.src_files[0] } "

        if self.config.use_ultra_sp3():
            ultra_list = merge_ultra_func(self.config.work_dir(),self.config,self.t,1,"wum_ultra")
            rinex_sp3.text =" ".join(ultra_list)
        
        if self.config.use_rt_sp3():
            rinex_sp3.text = self.config.use_rt_sp3()
        if self.config.use_rt_orb():
            rinex_sp3.text = ""
            srif_orb =inputs.find("orb")
            srif_orb.text= self.config.use_rt_orb()
        
        if self.config.use_rt_clkfile():
            rinexc.text = self.config.use_rt_clkfile()

        turboedit = root.find("turboedit")
        if self.config.lite_tb():
            turboedit.attrib["lite_mode"]="true"
        else:
            turboedit.attrib["lite_mode"]="false"
            

        rinex_snx = inputs.find("sinex")
        rinex_snx.text = self.gnss_files["snx"].src_files[0]

        biabern = inputs.find("biabern")
        biabern.text = ""
        for dcb_f in self.gnss_files["dcb"].src_files:
            biabern.text += f" {dcb_f} "

        if "triple" in self.ppp_type:
            ifcb = inputs.find("ifcb")
            ifcb.text = self.ifcb_file
            biabern.text += f" {self.gnss_files['dcb_triple'].src_files[0] } "
            

        receivers = root.find("receiver")
        receivers.text = "\n"
        receivers.clear()
        parameters = root.find("parameters")
        parameters.text = "\n"
        parameters.clear()
        count = 0
        site_ofile_table = {}
        file_list = os.listdir(self.config.obs_dir(self.t))
        for f in file_list:
            if f[-1]=="o" or f[-3:]=="rnx":
                site_ofile_table.setdefault(f[:4].upper(),[]).append(f)
            site_ofile_table.setdefault(f[:4].upper(),[]).append(f)
        for i,site in enumerate(site_list):
            if site_ofile_table.get(site.upper(),None) is None:
                logger.info(f"Can't find site {site} observation files")
                continue
            new_site_par = et.Element("STA",{"sigCLK":"9000","sigZTD":"0.201","sigPOS":"100_100_100","sigTropPd":"0.015"})
            new_site_par.set("ID",site.upper())
            new_site_par.tail = "\n"
            parameters.append(new_site_par)

            if sites_crd.get(site):
                new_rec = et.Element("rec")
                new_rec.set("id",site.upper())
                new_rec.set("X",str(sites_crd[site][0])) 
                new_rec.set("Y",str(sites_crd[site][1])) 
                new_rec.set("Z",str(sites_crd[site][2])) 
                new_rec.tail="\n"
                receivers.append(new_rec)

            rec.text += f" {site.upper()} "
            #rinexo.text += f" {site.lower()}{self.t.str_doy()}0.{self.t.str_yr()}o " 
            rinexo.text +=f" {' '.join([ os.path.join(self.config.obs_dir(self.t),item) for item in site_ofile_table[site.upper()]])} "
            if  (count+1) % 5 == 0:
                rec.text += "\n"
                rinexo.text += "\n"
            count +=1

        process = root.find("process")
        #TODO: its information should be setted from ini file
        process.attrib["sysbias_model"]="AUTO+WHIT"

        outputs = root.find("outputs")
        zero_tail = ""
        if ifcb_zero:
            zero_tail = "_zero"
        log = outputs.find("log")
        log.text = f" LOGRT_{outfile_name}.log "
        ppp = outputs.find("ppp")
        ppp.text = f" $(rec)_{self.t.str_yeardoy()}_{self.sys}_{self.ppp_type}.ppp{zero_tail}"
        enu= outputs.find("enu")
        enu.text = f" $(rec)_{self.t.str_yeardoy()}_{self.sys}_{self.ppp_type}.enu{zero_tail} "
        flt= outputs.find("flt")
        flt.text = f" $(rec)_{self.t.str_yeardoy()}_{self.sys}_{self.ppp_type}.flt{zero_tail}"
        recover = outputs.find("recover")
        recover.text = f" $(rec)_{self.t.str_yeardoy()}_{self.sys}_{self.ppp_type}.res{zero_tail}"



        tree.write(outfile_name)





    def run_ppp(self):
                
        os.chdir(self.config.work_dir()) 
 
        thread_list = []
        with ThreadPoolExecutor(max_workers=self.ppp_num) as pool:
            cmd_list  = [f"{self.config.bin_dir()}/great_ppplsq -x ppp_{i+1:02}.xml > ppp_{i+1:02}_stdout.log 2>&1" for i in range(self.ppp_num)]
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

