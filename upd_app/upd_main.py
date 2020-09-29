#-*- coding-f -*-

import sys
import os
import re
import math
import logging
import copy
import time
import threading
import concurrent.futures
from concurrent.futures import ThreadPoolExecutor
from functools import wraps,partial
import xml.etree.ElementTree as et

from .import draw_UPD
from .upd_config import upd_config
from utils.gnss_time import gnss_time
from utils.run import run
from utils.transport import upload
from utils.config import gnss_config
from utils.send_email import send_upd_report
from utils.gnss_file import dcb_triple_file,dcb_file,snx_file,clk_file,sp3_file,nav_file,obs_file
from utils.file_operation import read_sitelist,read_snxfile,copyfile,movefile
from utils.decorator import process_logger_decorator


logger = logging.getLogger("main.upd_main")

def sat_system(sys):
    """
    convert sys to system
    """
    system = "GPS"
    if (sys == "G"):
        system = "GPS"
    elif (sys == "E"):
        system = "GAL"
    elif (sys == "R" or "R" in sys):
        system = "GLO"
    elif (sys == "C"):
        system = "BDS"

    return system

def merge_updwl(filelist,outputfile):
    filelist = [f for f in filelist if os.path.exists(f)]
    if len(filelist) ==0:
        return
    with open(outputfile,"w") as myfile:
        myfile.write("% UPD generated using upd_WL\n")

        for  f in filelist:
            if not os.path.exists(f):
                continue
            with open(f,"r") as readfile:
                for line in readfile:
                    if line[0] != " ":
                        continue
                    myfile.write(line)

        myfile.write("EOF")
    

def merge_updnl(filelist,outputfile):
    filelist = [f for f in filelist if os.path.exists(f)]
    if len(filelist) ==0:
        return

    with open(outputfile,"w") as myfile:
        myfile.write("% UPD generated using upd_NL\n")

        record={}
        for f in filelist:
            if not os.path.exists(f):
                continue
            with open(f,"r") as readfile:
                mjd = 0
                sec = 0.0
                for line in readfile:
                    if line[0] != " ":
                        continue
                    if line.split()[0] == "EPOCH-TIME":
                        mjd = int(line.split()[1])
                        sec = float(line.split()[2])
                        record.setdefault(mjd,{}).setdefault(sec,[])
                        continue
                    record[mjd][sec].append(line)

        for mjd in record.keys():
            for sec in record[mjd].keys():
                myfile.write(f" EPOCH-TIME{mjd:>8}{sec:>10.1f}\n")
                for rec in record[mjd][sec]:
                    myfile.write(rec)

        myfile.write("EOF")

class upd_eph_error(Exception):
    pass

def upd_error_decorator(func):
    
    @wraps(func)
    def repeat_process(upd_obj,*ks,**kws):
        AC_order = ["cod","cod_rap","gbm"]
        if upd_obj.AC in AC_order:
            AC_order.remove(upd_obj.AC)
        AC_order.insert(0,upd_obj.AC)
        while (AC_order):
            try:
                upd_obj.set_AC(AC_order[0])
                func(upd_obj,*ks,**kws)
                break
            except upd_eph_error as e:
                AC_order.remove(AC_order[0])
                continue
        if not AC_order:
            raise upd_eph_error("Can't get the eph(sp3 or clk) data!")

    return repeat_process


class gnss_upd():

    def __init__(self,time,config,sys="G",orb_AC="igr",site_list="site_list",ambupd_parallel = 1):
        self.t = time
        self.config = copy.copy(config)
        self.site_list_filename = site_list

        self.ipnode = ""
        if self.config.srun_option():
            self.ipnode = "ipnode01"
    
        self.tb_xmlfile = "turboedit.xml"

        self.nl_outfile = f"upd_nl_{time.str_yeardoy()}_{sys}"
        self.wl_outfile = f"upd_wl_{time.str_yeardoy()}_{sys}"

        self.wl_xmlfile = "upd_WL.xml"
        self.nl_xmlfile= "upd_NL.xml"

        self.wl_png = ""
        self.nl_png = ""


        if self.config.EWL_option():
            self.ifcb_xmlfile = "ifcb.xml"
            self.ifcb_outfile = f"ifcb_{time.str_yeardoy()}"

            self.ewl_xmlfile = "upd_EWL.xml"
            self.ewl_outfile= f"upd_ewl_{time.str_yeardoy()}_{sys}"

        self.set_ambupd_parallel(ambupd_parallel)
        if sys[0] != "R" and len(sys) > 1 :
            raise RuntimeError("sys parameter accept one system")
        self.satsys = sys 
        self.set_AC(orb_AC)
        self.bin_dir = self.config.bin_dir()
        # Check dir
        work_dir = self.config.work_dir(self.t)+f"/upd_{self.satsys}"
        def my_work_dir():
            return work_dir
        self.config.work_dir = my_work_dir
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
            "dcb": dcb_file(time_premon, self.config),
            "nav": nav_file(self.t,self.config),
            "snx": snx_file(time_premon, self.config),
            "sp3": sp3_file(self.t, self.config, AC=self.AC),
            "sp3_pre": sp3_file(time_pre, self.config, AC=self.AC),
            "sp3_post": sp3_file(time_post, self.config, AC=self.AC),
            "clk": clk_file(self.t, self.config, AC=self.AC,Interval=self.config.clk_interval()),
        } 
        if self.config.EWL_option():
            self.gnss_files["dcb"]=dcb_triple_file(time_premon, self.config)

        gmt = time.gmtime()
        time_now = gnss_time(gmt.tm_year,gmt.tm_yday)
        if (time_now.mjd - self.t.mjd) > 40:
            self.gnss_files["dcb"] = dcb_file(self.t,self.config)
            if self.config.EWL_option():
                self.gnss_files["dcb"]=dcb_triple_file(self.t, self.config)
            self.gnss_files["snx"] = snx_file(self.t,self.config)


    def set_ambupd_parallel(self,num):
        self.ambupd_parallel = num
        self.ambupd_xmlfile = [f"upd_{i:02}.xml" for i in range(1,self.ambupd_parallel+1)]
 


    def copy_sysfile(self):

        ## copy sys data
        sys_files = [f for f in os.listdir(self.config.sys_dir()) ]
        for f in sys_files:
            copyfile(self.config.sys_dir()+"/"+f,self.config.work_dir()+"/"+f)

        # choose the right site list file
        movefile(self.config.work_dir()+"/"+self.site_list_filename,self.config.work_dir()+"/site_list",exist_ignore=False)

        #if "R" in self.satsys :
        #    movefile(self.config.work_dir()+"/"+"site_list_TRIMBLE",self.config.work_dir()+"/"+"site_list")

    def write_xmlfile(self):
        logger.info("Copy sys data...")
        self.copy_sysfile()
        os.chdir(self.config.work_dir())
        self.sites = read_sitelist("site_list")

        self.gnss_files["snx"].copy2dstdir(self.config.work_dir())

        self.write_wlupd_xml()
        self.write_nlupd_xml()
        self.write_ambupd_xml()

       
    @process_logger_decorator(logger,"Prepare Data")
    def prepare_data(self,sites_num=10):
        
        ## Clear old data
        logger.info("Clear old data...")
        os.system(f"rm -rf {self.config.work_dir()}/*")

        logger.info("Copy other gnss data...")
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


        logger.info("Copy sys data...")
        self.copy_sysfile()
        os.chdir(self.config.work_dir())
        self.sites = read_sitelist("site_list")


        logger.info("Copy obs && log data...")
        all_obsfiles = obs_file(self.t,self.sites,self.config)
        self.sites = all_obsfiles.copy2dstdir(self.config.work_dir())
        #self.copy_obsfiles()
        #self.sites = [site for site in self.sites if os.path.exists(f"{self.log_dir}/{site.lower()}{self.t.str_doy()}0.{self.t.str_yr()}o.log")]
        logger.info(f"sites num is :{len(self.sites)}")
        if len(self.sites) < sites_num:
            raise RuntimeError(f"Sites num is {len(self.sites)} Not Enough !")

        #prepare for panda tb file
        os.chdir(self.config.work_dir())
        brdmfile = f"brdm{self.t.str_doy()}0.{self.t.str_yr()}p"
        os.system(f"sed -i '/I0/,+7d' {brdmfile}")
        os.system(f"sed -i '/I1/,+7d' {brdmfile}")

        if not os.path.exists("./log_tb"):
            os.makedirs("./log_tb")

    @process_logger_decorator(logger,"Write tb xml")
    def write_tb_xml(self):
        """
        satsys: G or C or R or E
        """
        os.chdir(self.config.work_dir()) 
       
        ## change xml file
        tree = et.parse(self.tb_xmlfile)
        root = tree.getroot()

        gen = root.find("gen")
        beg = gen.find("beg")
        end = gen.find("end")
        sys = gen.find("sys")
        beg.text = f"{self.t.str_year()}-{self.t.str_month()}-{self.t.str_day()} 00:00:00"
        end.text =  f"{self.t.str_year()}-{self.t.str_month()}-{self.t.str_day()} 23:55:30"
        #sys.text = " ".join([ sat_system(sys) for sys in self.satsys])
        sys.text = sat_system(self.satsys) 
        rec = gen.find("rec")
        rec.text = ""
        
        inputs = root.find("inputs")
        rinexn = inputs.find("rinexn")
        rinexn.text = self.gnss_files["nav"].src_files[-1]
        rinexo = inputs.find("rinexo")
        rinexo.text = ""
        rinex_snx = inputs.find("sinex")
        rinex_snx.text = self.gnss_files["snx"].src_files[0]

        for i,site in enumerate(self.sites):
            rec.text+= f" {site.upper()} "
            rinexo.text += f" {site.lower()}{self.t.str_doy()}0.{self.t.str_yr()}o "
            if (i+1) % 10 ==0:
                rec.text +="\n"
                rinexo.text += "\n"


    @process_logger_decorator(logger,"Write WL xml")
    def write_wlupd_xml(self):
        """
        satsys: G or C or R or E
        """
        os.chdir(self.config.work_dir()) 
       
        ## change xml file
        if self.config.obs_comb()=="IF":
            tree = et.parse("upd_WL_IF.xml")
        if self.config.obs_comb()=="UDUC":
            tree = et.parse("upd_UDUC.xml")
        root = tree.getroot()

        gen = root.find("gen")
        beg = gen.find("beg")
        end = gen.find("end")
        sys = gen.find("sys")
        beg.text = f"{self.t.str_year()}-{self.t.str_month()}-{self.t.str_day()} 00:00:00"
        end.text =  f"{self.t.str_year()}-{self.t.str_month()}-{self.t.str_day()} 23:55:30"
        #sys.text = " ".join([ sat_system(sys) for sys in self.satsys])
        sys.text = sat_system(self.satsys) 
        rec = gen.find("rec")
        rec.text = ""
        
        if self.config.obs_comb()=="IF":
            inputs = root.find("inputs")
            rinexn = inputs.find("rinexn")
            rinexn.text = self.gnss_files["nav"].src_files[-1]
            rinexo = inputs.find("rinexo")
            ambflag = inputs.find("ambflag")
            rinexo.text = ""
            ambflag.text =""
            for i,site in enumerate(self.sites):
                rec.text+= f" {site.upper()} "
                rinexo.text += f" {site.lower()}{self.t.str_doy()}0.{self.t.str_yr()}o "
                ambflag.text += f" ./log_tb/{site.lower()}{self.t.str_doy()}0.{self.t.str_yr()}o.log "
                if (i+1) % 5 ==0:
                    rec.text +="\n"
                    rinexo.text += "\n"
                    ambflag.text += "\n"

            biabern = inputs.find("biabern")
            biabern.text = ""
            for dcb_f in self.gnss_files["dcb"].src_files:
                biabern.text += f" {dcb_f} "

        if self.config.obs_comb()=="UDUC":
            inputs = root.find("inputs")
            rinexn = inputs.find("rinexn")
            rinexn.text = self.gnss_files["nav"].src_files[-1]
            ambupd = inputs.find("ambupd")
            ambupd.text = ""

            for i,site in enumerate(self.sites):
                rec.text += f" {site.upper()} "
                ambupd.text += f" {site.upper()}_ambupd_{self.t.str_year()}{self.t.str_doy()} "

                if (i+1) % 5== 0:
                    ambupd.text += '\n'
                    rec.text += '\n'

            ambiguity=root.find("ambiguity")
            upd=ambiguity.find("upd")
            upd.text="WL"

        outputs = root.find("outputs")
        upd_output = outputs.find("upd")
        upd_output.text =self.wl_outfile

        tree.write(self.wl_xmlfile)

    def __write_one_ambupd_xml(self,site_list,xmlfile):

        os.chdir(self.config.work_dir())

        ### Change xml file
        tree = et.parse("upd.xml")
        root = tree.getroot()

        gen = root.find("gen")
        beg = gen.find("beg")
        end = gen.find("end")
        beg.text = f"{self.t.str_year()}-{self.t.str_month()}-{self.t.str_day()} 00:00:00"
        end.text =  f"{self.t.str_year()}-{self.t.str_month()}-{self.t.str_day()} 23:55:30"
        sys = gen.find("sys")
        # Here join gps for better ppp 
        #sys.text = " ".join([ sat_system(sys) for sys in self.satsys]) + " GPS"
        sys.text = sat_system(self.satsys) + " GPS"
        rec = gen.find("rec")
        rec.text = ""
        #crd = gen.find("crd")
        sites_crd = read_snxfile(self.gnss_files["snx"].src_files[0],site_list) 

        inputs = root.find("inputs")
        rinexo = inputs.find("rinexo")
        rinexo.text = ""
        rinexc = inputs.find("rinexc")
        rinexc.text = self.gnss_files["clk"].src_files[0]
        rinexn = inputs.find("rinexn")
        rinexn.text = self.gnss_files["nav"].src_files[-1]

        rinex_sp3 = inputs.find("sp3")
        #rinex_sp3.text = f" {self.gnss_files["sp3"].src_files[0]} {self.gnss_files["sp3_pre"].src_files[0]} {self.gnss_files["sp3_post"].src_files[0]} "                      
        sp3 = self.gnss_files["sp3"]
        sp3_pre = self.gnss_files["sp3_pre"]
        sp3_post = self.gnss_files["sp3_post"]
        rinex_sp3.text = f" {sp3.src_files[0]} {sp3_pre.src_files[0]} {sp3_post.src_files[0] } "

        rinex_snx = inputs.find("sinex")
        rinex_snx.text = self.gnss_files["snx"].src_files[0]

        biabern = inputs.find("biabern")
        biabern.text = ""
        for dcb_f in self.gnss_files["dcb"].src_files:
            biabern.text += f" {dcb_f} "
 

        receivers = root.find("receiver")
        receivers.text = "\n"
        receivers.clear()
        parameters = root.find("parameters")
        parameters.text = "\n"
        parameters.clear()
        process = root.find("process")
        if self.config.EWL_option():
            process.set("frequency","3")
            ifcb = inputs.find("ifcb")
            ifcb.text = self.ifcb_outfile
        if self.config.obs_comb()=="UDUC":
            process.set("obs_combination","RAW_ALL")

        count = 0
        for i,site in enumerate(site_list):
            new_site_par = et.Element("STA",{"sigCLK":"9000","sigZTD":"0.201","sigPOS":"100_100_100","sigTropPd":"0.015","sigSION":"9000"})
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
            rinexo.text += f" {site.lower()}{self.t.str_doy()}0.{self.t.str_yr()}o " 
            if  (count+1) % 5 == 0:
                rec.text += "\n"
                rinexo.text += "\n"
            count +=1

        outputs = root.find("outputs")
        outputs.set("verb","1")
        log = outputs.find("log")
        log.text = f" LOGRT_{xmlfile}.log "

        tree.write(xmlfile)



    @process_logger_decorator(logger,"Write Ambupd xml")
    def write_ambupd_xml(self):
        seq_len = math.ceil(len(self.sites) / float(self.ambupd_parallel))
        for i  in range(self.ambupd_parallel):
            site_list = self.sites[i*seq_len:(i+1)*seq_len]
            self.__write_one_ambupd_xml(site_list,self.ambupd_xmlfile[i])
        
        
    @process_logger_decorator(logger,"Write NL xml")
    def write_nlupd_xml(self):

        os.chdir(self.config.work_dir())

        ## Change UPD_NL xml file
        if self.config.obs_comb()=="IF":
            tree = et.parse("upd_NL_IF.xml")
        if self.config.obs_comb()=="UDUC":
            tree = et.parse("upd_UDUC.xml")
        root = tree.getroot()

        gen = root.find("gen")
        beg = gen.find("beg")
        end = gen.find("end")
        sys = gen.find("sys")
        #sys.text = " ".join([ sat_system(sys) for sys in self.satsys])
        sys.text = sat_system(self.satsys)
        beg.text = f"{self.t.str_year()}-{self.t.str_month()}-{self.t.str_day()} 00:00:00"
        end.text =  f"{self.t.str_year()}-{self.t.str_month()}-{self.t.str_day()} 23:55:30"
        rec = gen.find("rec")
        rec.text = ""

        inputs = root.find("inputs")
        rinexn = inputs.find("rinexn")
        rinexn.text = self.gnss_files["nav"].src_files[-1]
        ambupd = inputs.find("ambupd")
        ambupd.text = ""
        upd = inputs.find("upd")
        upd.text = self.wl_outfile
        
        for i,site in enumerate(self.sites):
            ambupd.text += f" {site.upper()}_ambupd_{self.t.str_year()}{self.t.str_doy()} "
            rec.text += f" {site.upper()} "

            if (i+1) % 5== 0:
                ambupd.text += '\n'
                rec.text += '\n'

        if self.config.obs_comb()=="UDUC":
            ambiguity=root.find("ambiguity")
            upd=ambiguity.find("upd")
            upd.text="NL"

        outputs = root.find("outputs")
        upd_output = outputs.find("upd")
        upd_output.text = self.nl_outfile

        tree.write(self.nl_xmlfile)

    @process_logger_decorator(logger,"Write IFCB XML file")
    def write_ifcb_xmlfile(self):
        os.chdir(self.config.work_dir())

        tree = et.parse(self.ifcb_xmlfile)
        root = tree.getroot()
        
        gen = root.find("gen")
        beg = gen.find("beg")
        beg.text = f"{self.t.str_year()}-{self.t.str_month()}-{self.t.str_day()} 00:00:00"
        end = gen.find("end")
        end.text = f"{self.t.str_year()}-{self.t.str_month()}-{self.t.str_day()} 23:55:00"

        inputs = root.find("inputs")
        rinexn = inputs.find("rinexn")
        rinexn.text = self.gnss_files["nav"].src_files[-1]
        biabern = inputs.find("biabern")
        biabern.text = " ".join(self.gnss_files["dcb"].src_files)

        outputs = root.find("outputs").find("upd")
        outputs.text = self.ifcb_outfile

        # site cycle for rec;log;log13;obsfile
        rec = gen.find("rec")
        rec.text = ""
        rinexo = inputs.find("rinexo")
        rinexo.text = ""
        ambflag = inputs.find("ambflag")
        ambflag.text =""
        ambflag13 = inputs.find("ambflag13")
        ambflag13.text = ""
        for i,site in enumerate(self.sites):
            site = site.lower()
            rec.text += f" {site.upper()} "
            obsfile = f"{site}{self.t.str_doy()}0.{self.t.str_yr()}o"
            rinexo.text+=f" {obsfile} "
            ambflag.text += f" ./log_tb/{obsfile}.log "
            ambflag13.text += f" ./log_tb/{obsfile}.log13 "

            if (i+1) % 10 == 0:
                rec.text+="\n"
                rinexo.text+="\n"
                ambflag.text+="\n"
                ambflag13.text+="\n"

        tree.write(self.ifcb_xmlfile)

    @process_logger_decorator(logger,"Write EWL XML file")
    def write_ewlxmlfile(self):
        if self.config.obs_comb()=="IF":
            tree = et.parse("upd_EWL_IF.xml")
        if self.config.obs_comb()=="UDUC":
            tree = et.parse("upd_UDUC.xml")
        root = tree.getroot()
        
        gen = root.find("gen")
        beg = gen.find("beg")
        end = gen.find("end")
        sys = gen.find("sys")
        #sys.text = " ".join([ sat_system(sys) for sys in self.satsys])
        sys.text = sat_system(self.satsys)
        beg.text = f"{self.t.str_year()}-{self.t.str_month()}-{self.t.str_day()} 00:00:00"
        end.text =  f"{self.t.str_year()}-{self.t.str_month()}-{self.t.str_day()} 23:55:30"
        rec = gen.find("rec")
        rec.text = ""

        if self.config.obs_comb()=="IF":

            inputs = root.find("inputs")
            rinexn = inputs.find("rinexn")
            rinexn.text = self.gnss_files["nav"].src_files[-1]
            biabern = inputs.find("biabern")
            biabern.text = " ".join(self.gnss_files["dcb"].src_files)
            ifcb = inputs.find("ifcb")
            ifcb.text = self.ifcb_outfile

            # site cycle for rec;log;log13;obsfile
            rinexo = inputs.find("rinexo")
            rinexo.text = ""
            ambflag = inputs.find("ambflag")
            ambflag.text =""
            ambflag13 = inputs.find("ambflag13")
            ambflag13.text = ""
            for i,site in enumerate(self.sites):
                site = site.lower()
                rec.text += f" {site.upper()} "
                obsfile = f"{site}{self.t.str_doy()}0.{self.t.str_yr()}o"
                rinexo.text+=f" {obsfile} "
                ambflag.text += f" ./log_tb/{obsfile}.log "
                ambflag13.text += f" ./log_tb/{obsfile}.log13 "

                if (i+1) % 10 == 0:
                    rec.text+="\n"
                    rinexo.text+="\n"
                    ambflag.text+="\n"
                    ambflag13.text+="\n"


        if self.config.obs_comb()=="UDUC":
            inputs = root.find("inputs")
            rinexn = inputs.find("rinexn")
            rinexn.text = self.gnss_files["nav"].src_files[-1]
            """
            ifcb = inputs.find("ifcb")
            ifcb.text = self.ifcb_outfile
            """

            # site cycle for rec;ambupd
            ambupd = inputs.find("ambupd")
            ambupd.text = ""
            for i,site in enumerate(self.sites):
                rec.text += f" {site.upper()} "
                ambupd.text += f" {site.upper()}_ambupd_{self.t.str_year()}{self.t.str_doy()} "

                if (i+1) % 5== 0:
                    ambupd.text += '\n'
                    rec.text += '\n'

            ambiguity=root.find("ambiguity")
            upd=ambiguity.find("upd")
            upd.text="EWL"

        outputs = root.find("outputs").find("upd")
        outputs.text = self.ewl_outfile

        tree.write(self.ewl_xmlfile)

       
    @process_logger_decorator(logger,"Back up")
    def back_up(self,backup_alldir=False):
        if not os.path.exists(self.config.pdu_dir(self.t)):
            os.makedirs(self.config.pdu_dir(self.t))
        copyfile(self.config.work_dir()+"/"+self.wl_outfile,self.config.pdu_dir(self.t)+"/"+self.wl_outfile,True)
        copyfile(self.config.work_dir()+"/"+self.nl_outfile,self.config.pdu_dir(self.t)+"/"+self.nl_outfile,True)
        if self.config.EWL_option() and "R" not in self.satsys:
            copyfile(self.config.work_dir()+"/"+self.ifcb_outfile,self.config.pdu_dir(self.t)+"/"+self.ifcb_outfile,True)
            copyfile(self.config.work_dir()+"/"+self.ewl_outfile,self.config.pdu_dir(self.t)+"/"+self.ewl_outfile,True)
            
        if backup_alldir:
            logger.info("Back up all dir")
            os.system(f"cp -r {self.config.work_dir()} {self.config.work_dir()}_{self.t.str_yeardoy()}")


    @process_logger_decorator(logger,"Draw WL data")
    def draw_wl(self):

        os.chdir(self.config.pdu_dir(self.t))
        if not os.path.exists("draw"):
            os.makedirs("./draw")
        
        max_days = 30
        doylist = [] 
        filelist = []
        for i in range(max_days):
            time = self.t - i
            #upd_before = gnss_upd(time,self.config,self.satsys)
            upd_before = f"upd_wl_{time.str_yeardoy()}"
            if not os.path.exists(upd_before.wl_outfile):
                break
            doylist.insert(0,time.doy())
            filelist.insert(0,upd_before.wl_outfile)

        #print(doylist)
        #print(filelist)
        wldata = draw_UPD.read_wldata_ndays(filelist,doylist,satsys=self.satsys)
        #print(wldata)
        self.upd_wl_png = self.config.pdu_dir(self.t)+f"/draw/upd_wl_{self.t.str_yeardoy()}_{len(doylist)}days_{self.satsys}.png"
        draw_UPD.draw_wl_ndays(wldata,doylist,save_dir=self.upd_wl_png)

        logger.info(f"Save png to: {self.upd_wl_png}")




    @process_logger_decorator(logger,"Draw NL data")
    def draw_nl(self):

        os.chdir(self.config.pdu_dir(self.t))
        if not os.path.exists(self.config.pdu_dir(self.t) + "/draw"):
            os.makedirs(self.config.pdu_dir(self.t)+"/draw")

        nldata = draw_UPD.read_nldata(self.nl_outfile,satsys=self.satsys)
        self.upd_nl_png = self.config.pdu_dir(self.t)+f"/draw/{self.nl_outfile}.png"
        draw_UPD.draw_nl(nldata,self.upd_nl_png)

        logger.info(f"Save png to:{self.upd_nl_png}")


    @process_logger_decorator(logger,"Process WL data")
    def run_wl(self):
        os.chdir(self.config.work_dir()) 
        #run(f"srun -w ipnode04 {self.bin_dir}/great_upd -x {self.wl_xmlfile}")
        run(f"{self.bin_dir}/great_updlsq -x {self.wl_xmlfile} > upd_wl_stdout.log 2>&1",log_info=True,ipnode=self.ipnode)

    @process_logger_decorator(logger,"Process EWL data")
    def run_ewl(self):
        os.chdir(self.config.work_dir())
        run(f"{self.bin_dir}/great_updlsq -x {self.ewl_xmlfile} > upd_ewl_stdout.log 2>&1",log_info=True,ipnode=self.ipnode)

    @process_logger_decorator(logger,"Process tb data")
    def run_tb(self,tb_type="12"):

        if tb_type != "13":
            tb_type = ""


        os.chdir(self.config.work_dir())
        ## generate tb13
        with ThreadPoolExecutor(max_workers=self.ambupd_parallel) as pool:
            all_works=[]
            for site in self.sites:
                site = site.lower()
                obsfile = f"{site}{self.t.str_doy()}0.{self.t.str_yr()}o"
                command = f"{self.config.tb_bindir()}/turboedit{tb_type}  {obsfile} "
                command += f" -time {self.t.mjd} 0 86130 -intv 30.0 -sys GREC -rnxn {self.gnss_files['nav'].src_files[-1]}"
                command += f" -short 300  -elev 7.0  -xyz  0.0  0.0  0.0 -check_lc no -check_lwlg yes 4 -check_pc yes "
                command += f" -log log_tb/{obsfile}.log{tb_type}"
                def get_tb_sitename(command,site):
                    run(command,logfile=f"log_tb/{obsfile}_log{tb_type}",ipnode=self.ipnode)
                    return site
                all_works.append(pool.submit(get_tb_sitename,command,site))
                #all_works.append(pool.submit(run,command,logfile=f"log_tb/{obsfile}_log{tb_type}",ipnode=self.ipnode))
            
            futures = concurrent.futures.as_completed(all_works)
            for future in futures:
                try:
                    rec = future.result()
                    logger.info(f"{rec} tb success!")
                except Exception as e:
                    logger.info(f"tb fail!",exc_info=True,stack_info=True)
                    continue



    @process_logger_decorator(logger,"get tb log and log13")
    def run_tb_all(self):
        os.chdir(self.config.work_dir())
        ## run tb12 and tb13   
        thread_list = []
        with ThreadPoolExecutor(max_workers=self.ambupd_parallel) as pool:
            cmd_list  = [f"{self.bin_dir}/great_turboedit -x {self.ambupd_xmlfile[i]} > {self.ambupd_xmlfile[i]}_tb_stdout.log 2>&1" for i in range(self.ambupd_parallel)]
            all_works = [pool.submit(run,cmd_list[i],ipnode = self.ipnode,log_info=True) for i in range(self.ambupd_parallel)]

            normal_end = True
            for future in concurrent.futures.as_completed(all_works):
                try:
                    res = future.result()
                except Exception as e:
                    normal_end = False
                    logger.exception(f"tb Thread Process fail! ")

        if not normal_end:
            raise RuntimeError("Some tb Thread Fail! Check the Log File!")


    def run_ifcb(self):
        os.chdir(self.config.work_dir())
        ## run ifcb   
        run(f"{self.bin_dir}/great_updlsq -x {self.ifcb_xmlfile}",log_info=True,ipnode=self.ipnode)


    @process_logger_decorator(logger,"Process Ambupd data")
    def run_ambupd(self):

        
        os.chdir(self.config.work_dir()) 
 
        thread_list = []
        with ThreadPoolExecutor(max_workers=self.ambupd_parallel) as pool:
            cmd_list  = [f"{self.bin_dir}/great_ppplsq -x {self.ambupd_xmlfile[i]} > {self.ambupd_xmlfile[i]}_stdout.log 2>&1" for i in range(self.ambupd_parallel)]
            all_works = [pool.submit(run,cmd_list[i],ipnode = self.ipnode,log_info=True) for i in range(self.ambupd_parallel)]

            normal_end = True
            for future in concurrent.futures.as_completed(all_works):
                try:
                    res = future.result()
                except Exception as e:
                    normal_end = False
                    logger.exception(f"Ambupd Thread Process fail! ")

        if not normal_end:
            raise RuntimeError("Some Ambupd Thread Fail! Checkt the Log File!")
                
       

    @process_logger_decorator(logger,"Process NL data")
    def run_nl(self):

        os.chdir(self.config.work_dir()) 
        #run(f"srun -w ipnode04 {self.bin_dir}/great_upd -x {self.nl_xmlfile}")
        #run(f"{self.bin_dir}/great_updlsq -x {self.nl_xmlfile}",log_info=True,ipnode=self.ipnode,timeout=30*60)
        logger.info(f"{self.bin_dir}/great_updlsq -x {self.nl_xmlfile}")
        os.system(f"{self.bin_dir}/great_updlsq -x {self.nl_xmlfile} > upd_nl_stdout.log 2>&1")




    @process_logger_decorator(logger,"UPD Main Process")
    @upd_error_decorator
    def main_process(self):
 
        logger.info(f"Begin Processing upd {self.satsys} data: {self.t.str_year()} {self.t.str_doy()}")

        ## DATA
        
        self.prepare_data()
        #os.chdir(self.config.work_dir())
        if self.config.obs_comb()=="IF":
            if self.config.WL_option():
                
                self.write_wlupd_xml()
                self.run_tb(tb_type="12")
                self.run_wl()
                
                if self.config.NL_option():
                    self.write_ambupd_xml()
                    self.run_ambupd()

                    self.write_nlupd_xml()
                    self.run_nl()

            if self.config.EWL_option() and "R" not in self.satsys:
                if not self.config.WL_option():
                    self.run_tb(tb_type="12")
                self.run_tb(tb_type="13")

                self.write_ifcb_xmlfile()
                self.run_ifcb()

                self.write_ewlxmlfile()
                self.run_ewl()
        
        
        if self.config.obs_comb()=="UDUC":
            
            self.write_ambupd_xml()
            self.run_tb_all()

            if self.config.EWL_option() and "R" not in self.satsys: 
                self.write_ifcb_xmlfile()
                self.run_ifcb()

            self.run_ambupd()
            
            if self.config.EWL_option() and "R" not in self.satsys:
                
                self.write_ewlxmlfile()
                self.run_ewl()

            if self.config.WL_option():

                self.write_wlupd_xml()
                self.run_wl()

                if self.config.NL_option():
                    self.write_nlupd_xml()
                    self.run_nl()

        self.back_up()

        ## DRAW TODO:change struct
        #if self.config.WL_option():
        #    self.draw_wl()

        #    if self.config.NL_option():
        #        self.draw_nl()

        ## Back up
        logger.info("Processing Upd Data :Normal End!")

def test_EWL():
    logging.basicConfig(level=logging.INFO)
    upd_cfg =upd_config("test.ini")
    upd_test = gnss_upd(upd_cfg.time_beg(),upd_cfg,upd_cfg.satsys(),upd_cfg.ac(),site_list="site_list_GREC",ambupd_parallel=13)
    upd_test.prepare_data()

    upd_test.write_wlupd_xml()
    upd_test.write_nlupd_xml()
    upd_test.write_ambupd_xml()
    upd_test.run_tb(tb_type="12")
    upd_test.run_wl()
    upd_test.run_ambupd()
    upd_test.run_nl()

    return
    upd_test.write_ifcb_xmlfile()
    upd_test.write_ewlxmlfile()
    upd_test.run_tb(tb_type="13")
    upd_test.run_ifcb()
    upd_test.run_ewl()
    upd_test.back_up()

if __name__ == "__main__":
    test_EWL()
    pass
