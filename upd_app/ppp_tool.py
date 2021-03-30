#!/home/zhenghongjie/software/python3/bin/python3
#-*- coding:utf-8 -*-

import os
import math
import logging
import configparser
import xml.etree.ElementTree as et
import download
import config 
import utils
from concurrent.futures import ThreadPoolExecutor,ALL_COMPLETED,wait
from sys import argv


logger = logging.getLogger("gnss_ppp")


## DEFINE THE SYS FILE INDEX
SYS_ATX= "atx"
SYS_BLQ= "oceanload"
SYS_DE = "jpl_de405"
SYS_POLEUT1= "poleut1"
SYS_LEAPSECOND = "leapsecond"
SYS_SITE_LIST = "site_list"
SYS_XMLFILE = "ppp_default_xml"


class gnss_ppp():

    def __init__(self,t,gnss_config):
        self.t=t
        self.config = gnss_config
        self.satsys = self.config.satsys()
        self.mode = self.config.mode() 
        self.AC = self.config.AC() 
        try:
            self.site_list = utils.read_sitelist(self.config.site_list_file())
        except Exception as e:
            logger.warning(str(e))
            logger.warning(f"Can't get the site list from file:{self.config.site_list_file()}")
            self.site_list = []

        self.loc_workdir = self.config.work_dir()+f"great_ppplsq_{t.yeardoy}_{self.satsys}_{self.mode}"
        self.loc_sysdir = "./"
        self.loc_gnssdir = "./gnss"
        self.loc_obsdir = "./obs"
        self.loc_logtbdir = "./log_tb"
        self.src_logtbdir = self.config.log_tb_dir(self.t) 

        if not os.path.exists(self.loc_workdir):
            os.makedirs(self.loc_workdir)

        time_pre = utils.GNSS_time()
        time_pre.set_ydoy(self.t.year,self.t.doy-1)
        time_post = utils.GNSS_time()
        time_post.set_ydoy(self.t.year,self.t.doy+1)
    
        time_premon = utils.GNSS_time()
        time_premon.set_ydoy(self.t.year,self.t.doy-40)

        self.gnss_files = {
            "nav": download.nav_file(self.t,self.config),
            "dcb": download.dcb_triple_file(self.t, self.config),
            "snx": download.snx_file(time_premon, self.config),
            "sp3": download.sp3_file(self.t, self.config, AC=self.AC),
            "sp3_pre": download.sp3_file(time_pre, self.config, AC=self.AC),
            "sp3_post": download.sp3_file(time_post, self.config, AC=self.AC),
            "clk": download.clk_file(self.t, self.config, AC=self.AC),
        }
        self.gnss_files["nav"].address =[self.gnss_files["nav"].address[-1]]
        self.gnss_files["nav"].src_files=[self.gnss_files["nav"].src_files[-1]]
        self.gnss_files["nav"].zip_files=[self.gnss_files["nav"].zip_files[-1]]
        

        self.sys_files = {
            SYS_SITE_LIST:self.config.site_list_file(),
            SYS_XMLFILE:"ppp.xml",
            SYS_ATX:"igs_absolute_08.atx",
            SYS_BLQ:"oceanload",
            SYS_DE:"jpleph_de405",
            SYS_POLEUT1:"poleut1",
            SYS_LEAPSECOND:"leap_seconds",
        }

    @utils.process_logger_decorator(logger,"Gnerate Multi ppp xml file")
    def gen_mutli_xmlfile(self,file_num=1,file_name_list=None):
        """
        return: [list] xmlfile name list
        """
        if not file_name_list or (file_name_list and len(file_name_list) != file_num) :
            file_name_list = [ f"ppplsq_{i:02}.xml" for i in range(file_num)]

        squeue_num = math.ceil(len(self.site_list) / file_num)
        for i,xmlfile in zip(range(file_num),file_name_list):
            sites = self.site_list[i*squeue_num:(i+1)*squeue_num]
            if sites:
                self.__gen_single_xmlfile(sites,xmlfile)
                
                

        return file_name_list 

    def set_logtb_dir(self,logtb_src_dir):
        self.src_logtbdir = logtb_src_dir

    def __gen_single_xmlfile(self,site_list,xmlfilename):

        ## gen part in xml

        ## in/out file part in xml

        ## strategy part in xml
        os.chdir(self.loc_workdir)

        ### Change xml file
        tree = et.parse(self.loc_sysdir+"/"+self.sys_files[SYS_XMLFILE])
        root = tree.getroot()

        gen = root.find("gen")
        beg = gen.find("beg")
        end = gen.find("end")
        beg.text = f"{self.t.year}-{self.t.month:02}-{self.t.day:02} 01:00:00"
        end.text =  f"{self.t.year}-{self.t.month:02}-{self.t.day:02} 23:55:00"
        sys = gen.find("sys")
        # Here join gps for better ppp 
        sys.text = " ".join([ utils.sat_system(sys) for sys in self.satsys]) + " GPS"
        rec = gen.find("rec")
        rec.text = ""
        #crd = gen.find("crd")
        sites_crd = utils.read_snxfile(self.loc_gnssdir+"/"+self.gnss_files["snx"].src_files[0],site_list) 

        inputs = root.find("inputs")
        rinexo = inputs.find("rinexo")
        rinexo.text = ""
        rinexc = inputs.find("rinexc")
        rinexc.text = self.loc_gnssdir+"/"+self.gnss_files["clk"].src_files[0]
        rinexn = inputs.find("rinexn")
        rinexn.text = self.loc_gnssdir+"/"+self.gnss_files["nav"].src_files[-1]

        rinex_sp3 = inputs.find("sp3")
        #rinex_sp3.text = f" {self.gnss_files["sp3"].src_files[0]} {self.gnss_files["sp3_pre"].src_files[0]} {self.gnss_files["sp3_post"].src_files[0]} "                      
        sp3 = self.gnss_files["sp3"]
        sp3_pre = self.gnss_files["sp3_pre"]
        sp3_post = self.gnss_files["sp3_post"]
        rinex_sp3.text = f" {self.loc_gnssdir}/{sp3.src_files[0]} {self.loc_gnssdir}/{sp3_pre.src_files[0]} {self.loc_gnssdir}/{sp3_post.src_files[0] } "

        rinex_snx = inputs.find("sinex")
        rinex_snx.text = self.loc_gnssdir+"/"+self.gnss_files["snx"].src_files[0]

        biabern = inputs.find("biabern")
        biabern.text = ""
        for dcb_f in self.gnss_files["dcb"].src_files:
            biabern.text += f" {self.loc_gnssdir}/{dcb_f} "
 

        parameters = root.find("parameters")
        receiver = root.find("receiver")
        receiver.clear()
        count = 0
        for i,site in enumerate(site_list):
            new_site_par = et.Element("STA",{"sigCLK":"9000","sigZTD":"0.201","sigPOS":"100_100_100"})
            new_site_par.set("ID",site.upper())
            new_site_par.tail = "\n"
            parameters.append(new_site_par)

            if sites_crd.get(site):
                new_site_receiver = et.Element("rec",{"id":site.upper(),"X":str(sites_crd[site][0]),"Y":str(sites_crd[site][1]),"Z":str(sites_crd[site][2])})
                new_site_receiver.tail = "\n"
                receiver.append(new_site_receiver)

            rec.text += f" {site.upper()} "
            rinexo.text += f" {self.loc_obsdir}/{site.lower()}{self.t.doy:03}0.{self.t.yr}o " 
            if  (count+1) % 5 == 0:
                rec.text += "\n"
                rinexo.text += "\n"
            count +=1

        outputs = root.find("outputs")
        outputs.set("verb","1")
        log = outputs.find("log")
        log.text = f" LOGRT_{xmlfilename}.log "
        ppp = outputs.find("ppp")
        ppp.text = f" $(rec)_{self.satsys}_{self.mode}.ppp"
        enu = outputs.find("enu")
        enu.text = f" $(rec)_{self.satsys}_{self.mode}.enu"


        if self.mode == "AR":
            ambiguity = root.find("ambiguity")
            fix_mode = ambiguity.find("fix_mode")
            fix_mode.text = " SEARCH "

            upd_file = inputs.find("upd")
            upd_file.text = f" {self.config.upd_dir()}/upd_wl_{self.t.yeardoy}_GECJ "
            upd_file.text += f" {self.config.upd_dir()}/upd_nl_{self.t.yeardoy}_GECJ "
            
        tree.write(xmlfilename)


    @utils.process_logger_decorator(logger,"Prepare PPP process data")
    def _copy_data(self):
        ## for test
        self._copy_sysfile()

        self._copy_gnssfile()

        self._copy_obsfile()
       
    @utils.process_logger_decorator(logger,"copy default xmfile and sysfile")
    def _copy_sysfile(self):
        ## copy default xmlfile and sysfile 
        os.chdir(self.loc_workdir)
        if not os.path.exists(self.loc_sysdir):
            os.makedirs(self.loc_sysdir)
        for kind,sys_f in self.sys_files.items():
            if not utils.copyfile(self.config.sys_dir()+f"/{sys_f}",self.loc_sysdir+f"/{sys_f}",overwrite=True):
                raise RuntimeError(f"Can't get this kind :{kind} sys file : {sys_f}")


    @utils.process_logger_decorator(logger,"copy gnss files")
    def _copy_gnssfile(self):
        ## copy gnssfile 
        os.chdir(self.loc_workdir)
        if not os.path.exists(self.loc_gnssdir):
            os.makedirs(self.loc_gnssdir)
        for gnss_type in self.gnss_files.keys():
            if not self.gnss_files[gnss_type].copy2dstdir(self.loc_gnssdir):
                if gnss_type != "sp3_post":
                    raise RuntimeError(f"Can't Get the GNSS data! {gnss_type}:{self.gnss_files[gnss_type].src_files[0]}")
 
 
    @utils.process_logger_decorator(logger,"copy obs and log tb files")
    def _copy_obsfile(self):
        os.chdir(self.loc_workdir)
        if not os.path.exists(self.loc_obsdir):
            os.makedirs(self.loc_obsdir)
        if not os.path.exists(self.loc_logtbdir):
            os.makedirs(self.loc_logtbdir)

        self.site_list = utils.read_sitelist(self.loc_sysdir+"/"+self.sys_files[SYS_SITE_LIST])
        self.obs_files = [ utils.get_obsfilename_from_sitename(self.t,site_name) for site_name in self.site_list]
        for obs_f in self.obs_files:
            utils.copyfile(self.config.obs_dir(self.t)+"/"+obs_f,self.loc_obsdir+"/"+obs_f)

        self.logtb_files = [ obs_f+".log" for obs_f in self.obs_files ]
        if self.src_logtbdir:
            for tb_f in self.logtb_files:
                utils.copyfile(self.src_logtbdir+"/"+tb_f,self.loc_logtbdir+"/"+tb_f)
        else:
            ## TODO: for tb
            logger.error("No log tb dir!!!")
            exit(1)

    @utils.process_logger_decorator(logger,"Multi run ppp lsq")
    def _mutil_run_ppp(self):
        with ThreadPoolExecutor(max_workers=6) as pool:
            #all_works = [ pool.submit(utils.run,f"{self.config.bin_dir()}/great_ppplsq -x {xmlfile}",logfile = f"{xmlfile}_stdout.log")for xmlfile in self.xml_files ]
            all_works = [ pool.submit(os.system,f"srun {self.config.bin_dir()}/great_ppplsq -x {xmlfile} > {xmlfile}_stdout.log 2>&1 ")for xmlfile in self.xml_files ]
            wait(all_works,return_when=ALL_COMPLETED)


    @utils.process_logger_decorator(logger,"PPP Processing")
    def process(self,parallel_num=1):

        self._copy_data()

        self.xml_files = self.gen_mutli_xmlfile(parallel_num)

        self._mutil_run_ppp()

def getOptions():

    return {}

def main():

    config_file = "test.ini"
    if len(argv) > 1:
        config_file = argv[1]
    logging.basicConfig(level=logging.INFO)

    if not os.path.exists(config_file):
        logging.error(f"Currecnt Working Dir don't exist the configfile : {config_file}")
        return

    cfg = config.gnss_config(config_file)

    t = cfg.time_beg()
    time_length = cfg.time_length()
    site_list = cfg.site_list_file()
    print(site_list)
    for i in range(time_length):
        time = utils.GNSS_time()
        time.set_ydoy(t.year,t.doy+i)
        ppp = gnss_ppp(time,cfg)
        
        ppp.sys_files[SYS_DE] = "jpleph_de405_great"
        ppp.sys_files[SYS_POLEUT1] = "poleut_great"
        #ppp.gen_mutli_xmlfile(1)
        ppp.process(parallel_num=6)


if __name__ == "__main__":
    main()
