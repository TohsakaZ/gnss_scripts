#-*- coding-f:utf-8 -*-

import os
import sys
import subprocess as sub
import time as T
import logging 
import logging.config
from utils import *
from check_filter import *
from config import gnss_config
from download import snx_file 
from download import dcb_file
from download import nav_file
from cmd import cmd_panda_pod
from cp_convert_obs import cp_convert_obs
from cp_unzip_nav import cp_unzip_nav
from merge_3d import *
from send_email import send_pod_report

### project directory
current_dir = os.getcwd()

logger = logging.getLogger("main.pod")


### data directory
class gnss_pod():

    def __init__(self,time,cmd,config):
        self.t = time
        self.cmd = cmd
        self.config = config

        #project
        self.work_dir = config.work_dir()
        if not os.path.exists(self.work_dir):
            os.makedirs(self.work_dir)
        self.sys_dir = config.sys_dir()
        #self.bin_dir = config.bin_dir()
        self.pdu_dir = config.pdu_dir()
        
        # data
        self.nav_dir = config.nav_dir(time)
        self.dcb_dir = config.dcb_dir(time)
        self.snx_dir = config.snx_dir(time)
        self.obs_dir = config.obs_dir(time)

        #  flag
        # control the snx file download way
        self.snx_file = "ftp"
       # 
        self.sysids = "GCE"
        self.time_args = 1 
        self.set_timeargs(self.time_args)
    
    def set_timeargs(self,args):
        """
        args:compute day num
        """
        self.time_args = args
        self.time_session = self.time_args * 86400
        if self.time_args == 3:
            self.overlap2day_file = f"{self.pdu_dir}/quality/overlap_{self.t.yeardoy}_2days_fixg"
            self.overlap1day_file = f"{self.pdu_dir}/quality/overlap_{self.t.yeardoy}_1days_fixg"
            self.loc_obs_dirname = "3d"
        else:
            self.overlap2day_file = f"{self.pdu_dir}/quality/overlap_{self.t.yeardoy}_dbd_fixg"
            self.loc_obs_dirname = "daily"
 
    def set_satsys(self,sys):
        """
        sys:sat system:G R E C J
        """
        self.sysids = sys
        
    def copy_gnssfiles(self,gnssfile):
        pass

    def copy_snx_data(self):

        logger.info("Copy snx data")

        snx = snx_file(self.t,self.config) 
        pre_mon=GNSS_time()
        pre_mon.set_ymd(self.t.year,self.t.month-1,self.t.day)
        pre_snx = snx_file(pre_mon,self.config)
        logger.info("Begin download snx file ")
        if not pre_snx.donwload():
            raise RuntimeError("download snx file fail!")
        for pre_f,now_f in zip(pre_snx.src_files,snx.src_files):
            if copyfile(f"{pre_snx.save_dir}/{pre_f}",f"{self.work_dir}/{now_f}"):
                self.snx_file = now_f


    def copy_dcb_data(self):

        logger.info("Copy dcb data")

        dcb = dcb_file(self.t,self.config)
        pre_mon=GNSS_time()
        pre_mon.set_ymd(self.t.year,self.t.month-1,self.t.day)
        pre_dcb = dcb_file(pre_mon,self.config)
        # Prepare dcb file(Use premonth file as now month file)
        logger.info("Begin download dcb file ")
        if not pre_dcb.donwload():
            raise RuntimeError("download dcb file fail!") 
        for pre_f,now_f in zip(pre_dcb.src_files,dcb.src_files):
            copyfile(f"{pre_dcb.save_dir}/{pre_f}",f"{self.work_dir}/{now_f}")


    def copy_nav_data(self):

        logger.info("Copy nav data")
        time = GNSS_time()
        brdmsites=[]
        brdmbrdms=[]
        for i in range(self.time_args):
            time.set_ydoy(self.t.year,self.t.doy+i)

            # Copy all sites nav data
            cp_unzip_nav(time,self.config.nav_dir(time),self.work_dir+"/nav")
            # Merge all sites nav data
            nav_path = self.work_dir+f"/nav/{time.year}/{time.doy}"
            nav_files = [f for f in os.listdir(nav_path) if os.path.isfile(nav_path+f"/{f}")]
            cmd_now = cmd_panda_pod(self.config.bin_dir(),time)
            os.chdir(self.work_dir)
            with open("navlist","w") as myfile:
                for f in nav_files:
                    myfile.write(f"{nav_path}/{f}\n")
            brdmsite_file = f"brdmsite_{i+1:02}"
            brdmsites.append(brdmsite_file)
            if not os.path.exists(f"{self.work_dir}/{brdmsite_file}"):
                removefile(f"{self.work_dir}/{brdmsite_file}")
            try:
                run(cmd_now.cmd_check_rnxnav(self.work_dir+"/navlist",self.work_dir+f"/{brdmsite_file}"),"check_nav.log")
            except RuntimeError:
                logger.error(f"merge brdm site nav file:{brdmsite_file} Fail!")

            # Copy brdm file 
            brdmnav_zip = f"brdm{time.doy:03}0.{time.yr:02}p.Z"
            copyfile(self.config.nav_dir(time)+f"/all/{brdmnav_zip}",nav_path+"/"+brdmnav_zip)
            uncompressfile(f"{nav_path}/{brdmnav_zip}")
            # Merge brdm file
            nav_files = [f for f in os.listdir(nav_path) if os.path.isfile(nav_path+"/"+f) and f[:4] == "brdm"]
            with open("brdlist","w") as myfile:
                for f in nav_files:
                    myfile.write(f"{nav_path}/{f}\n")
            brdmbrdm_file = f"brdmbrdm_{i+1:02}"
            brdmbrdms.append(brdmbrdm_file)
            if not os.path.exists(f"{self.work_dir}/{brdmbrdm_file}"):
                removefile(f"{self.work_dir}/{brdmbrdm_file}")
            try:
                run(cmd_now.cmd_check_rnxnav(self.work_dir+"/brdlist",self.work_dir+f"/{brdmbrdm_file}"),"check_nav.log") 
            except RuntimeError:
                logger.error(f"merge brdm brdm nav file:{brdmbrdm_file} Fail!")
                
        ## Merge the nav data
        brdmnav_file = f"brdm{self.t.doy:03}0.{self.t.yr:02}p"
        if self.time_args == 3:
            if not merge_3d_nav(self.work_dir,brdmsites,brdmnav_file):
                if not merge_3d_nav(self.work_dir,brdmbrdms,brdmnav_file):
                    raise RuntimeError("Merge brdm file fail!")
        else:
            os.chdir(self.work_dir)
            if os.path.exists(brdmsites[0]):
                copyfile(brdmsites[0],brdmnav_file,overwrite=True)
            elif os.path.exists(brdmbrdms[0]):
                copyfile(brdmbrdms[0],brdmnav_file)
            else:
                raise RuntimeError("Have no brdm file!!")

        return 

    def copy_obs_data(self):
        # Prepare Obs file
        logger.info("Copy Obs data")
        time = GNSS_time() 
        for i in range(self.time_args):
            time.set_ydoy(self.t.year,self.t.doy+i)
            new_sites = cp_convert_obs(time,self.work_dir+"/site_list",self.config.obs_dir(time),self.work_dir+"/daily")
            if (len(new_sites)<60):
                logger.error(f"Not Enough Sites!Only get {len(new_sites)} site")
                raise RuntimeError

        if self.time_args == 3:
            #merge 3d obs file 
            merge_3d_obs(self.t,self.work_dir+"/site_list",self.work_dir+"/daily",self.work_dir+"/3d")

       

    def prepare_data(self):

        ## clear old data in project dir 
        logger.info("Begin clear old project data!")
        self.clear_work_data(removeall=True)
        
        self.copy_sys_data()
        self.copy_dcb_data()
        self.copy_snx_data()

        self.copy_nav_data()
        self.copy_obs_data()

        logger.info("Finish Prepare data!")
        return


    def process_pre(self):
        """
        presrif tb oi orbfit
        """
        os.chdir(self.work_dir)
        logger.info(f"Current work directory is:{os.getcwd()}")
        #run(self.cmd.cmd_prepare(snx=self.snx_file,sysids=self.sysids,session=self.time_session),"tmp/prepare_log",ipnode="ipnode03",repeat_Maxiter=3)
        ## TEST presrif Bug
        #os.system("srun -w ipnode03 "+self.cmd.cmd_prepare(snx=self.snx_file,sysids=self.sysids,session=self.time_session)+" > tmp/prepare_log")
        os.system("srun  "+self.cmd.cmd_prepare(snx=self.snx_file,sysids=self.sysids,session=self.time_session)+" > tmp/prepare_log")
        run(self.cmd.cmd_oi(),"tmp/oi_log_1",ipnode="ipnode03")
        #run(self.cmd.cmd_orbfit(),"tmp/orbfit_log_1")
        run(self.cmd.cmd_orbfit(),"brdfit_org_1.txt",ipnode="ipnode03")
        run(self.cmd.cmd_oi(),"tmp/oi_log_2",ipnode="ipnode03")



    def process_data(self,max_iter=3,ambcon=True):

        os.chdir(self.work_dir)
        # for tmp comment file 
        if (not os.path.exists("tmp")):
            os.system("mkdir tmp")

        #PRE FIRST
        self.process_pre()

        # Chck nav file
        brdmnav_file = f"brdm{self.t.doy:03}0.{self.t.yr:02}p"
        filter_brd("brdfit_org_1.txt","cf",brdmnav_file,self.work_dir)

        # PRE AGAIN
        self.process_pre()

        os.chdir(self.work_dir)
        if (not os.path.exists("log")):
            os.system("mkdir log")
        if (not os.path.exists("log_tb")):
            os.system("mkdir log_tb")
        #run("sed -i '/orig/,+2d' sh_tb_*")
        sh_tbfiles = [f for f in os.listdir(self.work_dir) if f.find("sh_tb_") != -1]
        for sh_tb_file in sh_tbfiles:
            text = []
            with open(sh_tb_file,"r") as myfile:
                for templine in myfile:
                    templine = templine.replace("-time","-namb 6  -time",-1)
                    text.append(templine)
            with open(sh_tb_file,"w") as myfile:
                myfile.writelines(text)
        run("chmod 777 sh_tb")
        run("csh sh_tb",ipnode="ipnode03")

        ## Check log file
        run(f"cp {self.work_dir}/log/* {self.work_dir}/log_tb/")
        filter_log(self.t,self.work_dir+f"/{self.loc_obs_dirname}/{self.t.year}/{self.t.doy:03}",self.work_dir+"/site_list")

        error_occured = True
        while error_occured:
            self.process_pre()
            run(self.cmd.cmd_lsq(),"tmp/lsq_log_"+"0",timeout=24*60*60,ipnode="ipnode03")
            run(self.cmd.cmd_oi(),"tmp/oi_log_"+"0",ipnode="ipnode03")
            run(self.cmd.cmd_extclk(type="AS"),"tmp/extclk_log_sat_"+"0")
            run(self.cmd.cmd_extclk(type="AR"),"tmp/extclk_log_rec_"+"0")
            #run(self.cmd.cmd_posedit(threshold=80),"tmp/edtres_log_"+"0")
            os.system(self.cmd.cmd_posedit(threshold=80)+" > tmp/edtres_log_0")
            error_occured = filter_res(self.cmd.res_file,self.work_dir+"/tmp/edtres_log_"+"0",self.work_dir+"/site_list",self.work_dir+"/cf")

        ### float solve 
        for i in range(1,3):
            run(self.cmd.cmd_lsq(),"tmp/lsq_log_"+str(i),timeout=24*60*60,ipnode="ipnode03")
            run(self.cmd.cmd_oi(),"tmp/oi_log_"+str(i+2),ipnode="ipnode03")
            run(self.cmd.cmd_extclk(type="AS"),"tmp/extclk_log_sat_"+str(i))
            run(self.cmd.cmd_extclk(type="AR"),"tmp/extclk_log_rec_"+str(i))
            if (i==1):
                #threshold First 80 Second 40
                #run(self.cmd.cmd_posedit(threshold=40),"tmp/edtres_log_"+str(i))
                os.system(self.cmd.cmd_posedit(threshold=40)+" > tmp/edtres_log_"+str(i))
        run(self.cmd.cmd_orb2sp3(),"tmp/orb2sp3_float")

        self.save_orb_data("float")

        ### fix solve 
        if ambcon:
            run(self.cmd.ambfix(),"tmp/amb_fix_log",ipnode="ipnode03")
            run(self.cmd.cmd_lsq(amb_type=True),"tmp/lsq_log_ambcon",timeout=24*60*60,ipnode="ipnode03")
            run(self.cmd.cmd_oi(),"tmp/oi_log_"+str(max_iter+3),ipnode="ipnode03")
            run(self.cmd.cmd_extclk(type="AS"),"tmp/extclk_log_sat_"+str(3))
            run(self.cmd.cmd_extclk(type="AR"),"tmp/extclk_log_rec_"+str(3))
            run(self.cmd.cmd_orb2sp3(),"tmp/orb2sp3_fix")

            self.save_orb_data("fix")

        ### 
        ## Add Comparsion
        ## SLR  Comparsion
        run(self.cmd.cmd_slr(),f"tmp/slromc_log")
        copyfile(f"{self.work_dir}/_slr",f"{self.pdu_dir}/quality/slr_{self.t.yeardoy}")


        ## orbfit
        ## overlap two day 
        if self.time_args ==3:
            time_1day = GNSS_time()
            time_1day.set_ydoy(self.t.year,self.t.doy-1)
            cmd_1day = cmd_panda_pod(self.cmd.bin,time_1day) 
            run(self.cmd.cmd_orbfit(precision_analysis=True,sp3file=self.pdu_dir+"/"+cmd_1day.sggsp3_fixfile),self.overlap2day_file)

            ## overlap one day
            time_2day = GNSS_time()
            time_2day.set_ydoy(self.t.year,self.t.doy-2)
            cmd_2day = cmd_panda_pod(self.cmd.bin,time_2day)
            run(self.cmd.cmd_orbfit(precision_analysis=True,sp3file=self.pdu_dir+"/"+cmd_2day.sggsp3_fixfile),self.overlap1day_file)
        else:

            time_1day = GNSS_time()
            time_1day.set_ydoy(self.t.year,self.t.doy-1)
            cmd_1day = cmd_panda_pod(self.cmd.bin,time_1day) 
            run(self.cmd.cmd_orbfit(precision_analysis=True,sp3file=self.pdu_dir+"/"+cmd_1day.sggsp3_fixfile),self.overlap2day_file)

           


        ## SLR  Comparsion
        #run(self.cmd.cmd_slr(),f"tmp/slromc_log")
        #copyfile(f"{self.work_dir}/_slr",f"{self.pdu_dir}/quality/slr_{self.t.yeardoy}")




    def save_orb_data(self, suffix):
        
        save_files = []
        save_files.append(self.cmd.clk_file)
        save_files.append(self.cmd.par_file)
        save_files.append(self.cmd.orb_file)
        save_files.append(self.cmd.sggsp3_file)
        #save_files.append(self.cmd.orbfit_file)

        for f in save_files:
            suffix_f = f+"_"+suffix
            copyfile(f"{self.work_dir}/{f}",f"{self.work_dir}/{suffix_f}")
            copyfile(f"{self.work_dir}/{suffix_f}",f"{self.pdu_dir}/{suffix_f}")

    def copy_sys_data(self):
        ## copy all sys data
        #run(f"cp {self.config.sys_dir()}/* {self.config.work_dir()}")
        run(f"cp {self.sys_dir}/* {self.work_dir}")

        ## replace filetable text 
        os.chdir(self.work_dir)

        movefile(f"{self.work_dir}/file_table_supp",f"{self.work_dir}/file_table")


        run(f"sed -i 's/obs/{self.loc_obs_dirname}/' file_table")
        run(f"sed -i 's/3d/{self.loc_obs_dirname}/' file_table")
        return
    

    def clear_work_data(self,removeall=False):
        workdir = self.config.work_dir() 
        
        ###
        if removeall:
            os.system(f"rm -rf {workdir}/* ")
            return
        
        files = [f  for f in os.listdir(workdir) if os.path.isfile(workdir+"/"+f)]
        rmfiles = []
        match_list=[]
        match_list.append(".*\.sp3")
        match_list.append("^brd_orig\.txt$")
        match_list.append("..*\.DCB")
        match_list.append(".*.snx")
        match_list.append("brd.*\..*p.*")
        match_list.append("brd.*\..*n.*")
        match_list.append("brd.*\..*g.*")
        
        match_list.append("c_sh_tb_.*")
        match_list.append("sh_tb_.*")
        match_list.append("sh_tb")
        match_list.append("sh_orbfit")

        match_list.append("ambinp_.*")
        match_list.append("ambcon_.*")

        match_list.append("cf_.*")
        match_list.append("cf")

        match_list.append("clk_.*")
        match_list.append("rec_.*")
        match_list.append("res_.*")
        match_list.append("ics_.*")
        match_list.append("orb_.*")
        match_list.append("par_.*")
        match_list.append("yaw_.*")

        match_list.append("sum_.*")

        match_list.append("cf")
        match_list.append("site_list")
        
        logger.debug(str(files))

        for f in files:
            for pattern in match_list:
                logger.debug(f"re match info pattern {pattern} file {f}")
                if re.search(pattern,f):
                    rmfiles.append(f)
                    removefile(f"{workdir}/{f}") 
                    break
    
        
    def save_data(self):
        pass
        
def rapid_pod_main(t,gnss_configfile,time_args=3,satsys="GCREJ"):

    #Read GNSS config file
    logger.info("Read gnss config file!")
    cfg = gnss_config(gnss_configfile) 
    logger.info("Finish read gnss config file!")

    #set time
    cmd = cmd_panda_pod(cfg.bin_dir(),t)
    proc = gnss_pod(t,cmd,cfg)

    proc.set_satsys(satsys)
    proc.set_timeargs(time_args)

    #Prepare data
    logger.info("Begin prepare data")
    proc.prepare_data()
    logger.info("Finish prepare data")

    #Process data
    logger.info(f"Begin process {t.year} {t.doy:03} data")
    proc.process_data(max_iter=3,ambcon=True)
    logger.info(f"Finish process {t.year} {t.doy:03} data")

    logger.info("Send email")
    send_pod_report(proc.t,proc.overlap2day_file,proc.overlap1day_file)



def pod_test():
    logging.config.fileConfig("igr_log.ini")
    cfg = gnss_config("igr_test.ini")

    t = GNSS_time()
    t.set_ydoy(2019,210)
    cmd = cmd_panda_pod(cfg.bin_dir(),t)

    proc = gnss_pod(t,cmd,cfg)
    proc.set_timeargs(3)
    proc.set_satsys("GRECJ")

    #proc.prepare_data()

    proc.copy_snx_data()
    proc.process_data()
    #os.chdir(proc.work_dir)
    #error_occured = filter_res(proc.cmd.res_file,proc.work_dir+"/tmp/edtres_log_"+"0",proc.work_dir+"/site_list",proc.work_dir+"/cf")
    #print(error_occured)
    
    #filter_log(proc.t,proc.work_dir+f"/3d/{proc.t.year}/{proc.t.doy:03}",proc.work_dir+"/site_list")

if __name__ == "__main__":
    pod_test()

