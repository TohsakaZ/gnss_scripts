#-*- coding-f:utf-8 -*-

import os
import time
import logging
import xml.etree.ElementTree as et
from pod_app.filter import filter_pod
from ultra_pod_app.igu_config import igu_config,get_satlist
from ultra_pod_app.igu_command import igu_cmd
from ultra_pod_app.igu_turboedit import tb_main
from utils.run import run
from utils.gnss_time import gnss_time,utc_time
from utils.file_operation import read_sitelist,copyfile,removefile,create_dir,movefile
from utils.gnss_file import dcb_file,snx_file,slr_file,sp3_file,nav_file,obs_file
from utils.monitor import monitor_main

logger = logging.getLogger("main.igu_process")

def get_time_nav(fname,satsys,hour):
    if hour == 0:
        hour = 24
    
    tar_sys = []
    bds=['C06','C07','C08']
    gal=['E01','E02','E03']
    glo=['R02','R03','R04']

    sat_line1=[]
    sat_line2=[]
    sat_line3=[]

    if 'C' in satsys:
        tar_sys=bds
    elif 'E' in satsys:
        tar_sys=gal
    elif 'R' in satsys:
        tar_sys=glo
    elif satsys == '':
        if hour == 0:
            real_hour = 23
        else: 
            real_hour = hour -1
        return real_hour

    with open(fname,'r') as f:
        for line in f.readlines():
            if tar_sys[0] in line:
                sat_line1.append(line.strip())
            if tar_sys[1] in line:
                sat_line2.append(line.strip())
            if tar_sys[2] in line:
                sat_line3.append(line.strip())
    
    if len(sat_line1) != 0:
        real_hour1=int(sat_line1[len(sat_line1)-1][15:17])+int(sat_line1[len(sat_line1)-1][18:20])/60.0
    else:
        real_hour1=1000
    if len(sat_line2) != 0:
        real_hour2=int(sat_line2[len(sat_line2)-1][15:17])+int(sat_line2[len(sat_line2)-1][18:20])/60.0
    else:
        real_hour2=1000
    if len(sat_line3) != 0:
        real_hour3=int(sat_line3[len(sat_line3)-1][15:17])+int(sat_line3[len(sat_line3)-1][18:20])/60.0
    else:
        real_hour3=1000

    real_hour=min([real_hour1,real_hour2,real_hour3])
    if hour-real_hour < 2 and 'R' not in satsys:
        real_hour=int(hour-1)
    elif hour-real_hour <= 1:
        real_hour=int(hour-1)
    elif hour-real_hour == 24:
        real_hour=int(hour-1)
    else:
        real_hour=int(real_hour)
    return real_hour

def checkfile(fname,is_exit=True):
    if not os.path.exists(fname):
        logger.error(f"Don't give {fname}")
        if is_exit:
            exit()

class gnss_igu():
    def __init__(self,utc,satsys,config,cmd): 
        '''
        must input: utc, config, cmd, satsys
        '''
        self.utc = utc                           #time for today
        self.t = utc - 1                         #time for yesterday
        self.hour = self.utc.hour()
        
        self.config = config
        self.satsys = satsys                     # GE、 GR、 GC
        self.cmd = cmd

        '''data information'''
        self.obs_dir = self.config.obs_dir(self.utc)
        self.nav_dir = self.config.nav_dir(self.utc)
        self.log_dir = self.config.log_dir(self.utc)
        self.sp3_dir = self.config.sp3_dir(self.utc)
        self.snx_dir = self.config.snx_dir(self.utc)
        self.dcb_dir = self.config.dcb_dir(self.utc)
        self.slr_dir = self.config.slr_dir()

        '''project information'''
        self.sys_dir = self.config.sys_dir()
        self.aclist = self.config.ac_list()
        self.bin_pod = self.config.pod_dir()
        
        self.syslist = get_satlist(self.satsys)
        self.site_list = read_sitelist(f"{self.sys_dir}/site_list")

        self.work_dir = self.config.work_dir(self.utc) + '/' + self.satsys
        self.pdu_dir = self.config.pdu_dir(self.utc)
        self.applog_dir = self.work_dir + '/applog'
        self.xml_dir = self.work_dir + '/xml'   
        self.log_tbdir = self.work_dir + '/log_tb'
        self.slrdir = self.work_dir + '/slr'
        self.result_dir = self.work_dir + '/result'

        self.gnss_files = {
            "dcb": dcb_file(self.t - 31, self.config),
            "nav": nav_file(self.t, self.config),
            "snx": snx_file(self.t - 14, self.config),
            "snx_pre": snx_file(self.t - 31, config),
            "sp3": sp3_file(self.t-1, self.config, 'gbm', 2),
            "slr": slr_file(self.t, config)}
        
        #self.end_hour=get_time_nav(f"{self.nav_dir}/{self.gnss_files['nav'].src_files[2]}",self.satsys,self.hour)
        if self.hour == 0:
            self.end_hour = 23
        else:
            self.end_hour = self.hour - 1
        #logger.info(f"Process length from {self.hour} to {self.end_hour+1}!")

    def copy_log_file(self):
        logFiles = [f for f in os.listdir(self.log_dir) if os.path.splitext(f)[1]=='.log']
        for f in logFiles:
            copyfile(self.log_dir + '/' + f, self.log_tbdir + '/' + f) 
        logger.info("Copy log files has finished!")  

    def copy_slr_file(self):
        slr_File = []

        for j in range(26):
            slr_File.append(self.gnss_files['slr'].src_files[j])
        for k in range(34,39):
            slr_File.append(self.gnss_files['slr'].src_files[k])
                   
        for m in range(len(slr_File)):
            copyfile(self.slr_dir + '/' + slr_File[m],self.slrdir + '/' + slr_File[m])
        logger.info("Copy slr files has finished!")
    
    def edit_slr(self,fname):
        checkfile(fname)

        tree = et.parse(fname)
        root = tree.getroot()
        gen = root.find('gen')
        beg = gen.find('beg')
        beg.text = f'{self.t.year()}-{self.t.month():02}-{self.t.day():02} {self.hour:02}:00:00'
        end = gen.find('end')
        if self.hour == 0:
            end.text = f'{self.t.year()}-{self.t.month():02}-{self.t.day():02} 23:55:00'
        else:
            end.text = f'{self.utc.year()}-{self.utc.month():02}-{self.utc.day():02} {(self.hour-1):02}:55:00'
        sys = gen.find('sys')
        sys.text=' GAL BDS '
        #for i in range(0,len(self.syslist)):
        #    if self.syslist[i] =='GAL' or self.syslist[i]=='BDS':
        #        sys.text+=self.syslist[i]+' '

        inputs = root.find('inputs')
        npt = inputs.find('NPT')
        npt.text='\n'
        slrFiles = [f for f in os.listdir(self.work_dir+'/slr')]
        for f in slrFiles:
            if os.path.splitext(f)[1]=='.npt':
                npt.text+=f"{self.work_dir}/slr/{f}\n"
        lra=inputs.find('LRA')
        lra.text=f" {self.sys_dir}/LRA_corr.txt  "
        slrf=inputs.find('SLRF')
        slrf.text=f" {self.sys_dir}/slrf2008 "
        jpl=inputs.find('DE')
        jpl.text=f" {self.sys_dir}/jpleph_de405_win "
        blq=inputs.find('blq')
        blq.text=f" {self.sys_dir}/oceanload "
        erp=inputs.find('poleut1')
        erp.text=f" {self.sys_dir}/poleut1 "
        atx=inputs.find('atx')
        atx.text=f" {self.sys_dir}/igs_absolute_14.atx "
    
        orb=inputs.find('orb')
        orb.text=f" orb_{self.t.year():04}{self.t.doy():03} "
        ics=inputs.find('ics')
        ics.text=f" ics_{self.t.year():04}{self.t.doy():03} "
        outputs = root.find('outputs')
        result = outputs.find('RESULT')
        result.text = f" slr_{self.t.year():04}{self.t.doy():03} "
        slrLog = outputs.find('slr')
        slrLog.text = f" great_slr.app_log "
        tree.write(fname)
        logger.info(f"Edit slr has finished!")

    def edit_orbsp3(self,fname):
        checkfile(fname)

        tree = et.parse(fname)
        root = tree.getroot()
        
        gen = root.find('gen')
        beg = gen.find('beg')
        beg.text = f'{self.t.year()}-{self.t.month():02}-{self.t.day():02} {self.hour:02}:00:00'
        end = gen.find('end')
        if self.hour == 0:
            end.text = f'{self.t.year()}-{self.t.month():02}-{self.t.day():02} 23:55:00'
        else:
            end.text = f'{self.utc.year()}-{self.utc.month():02}-{self.utc.day():02} {(self.hour-1):02}:55:00'
        sys = gen.find('sys')
        sys.text = ' GPS GAL GLO BDS '
        #for i in range(0,len(self.syslist)):
        #    sys.text+=self.syslist[i]+' '
        inputs=root.find('inputs')
        orb=inputs.find('orb')
        orb.text=f' orb_{self.t.year():04}{self.t.doy():03} '
        erp=inputs.find('poleut1')
        erp.text=f" {self.sys_dir}/poleut1 "
        
        outputs=root.find('outputs')
        sp3=outputs.find('sp3')
        sp3.text=f" GRT0MGXULA_{self.utc.year():04}{self.utc.doy():03}{self.hour:02}00_01D_05M_ORB.SP3 "
        tree.write(fname)
        logger.info(f"Edit orbsp3 has finished!")
           
    def quality_control(self,FP,filter_type):
        '''
        :FP: class filter
        :type: brd or res
        '''
        res_ref = []
        res = []
        for i in range(8):
            res_ref.append('nan')
            res.append('nan')
        
        if filter_type == 'res':
            re_count = 1
            res[0],res[1],res[2],res[3],res[4],res[5],res[6],res[7] = FP.filter_res(re_count)
            copyfile(f'{self.work_dir}/recover',f'{self.result_dir}/recover_0')
            while res != res_ref:
                logger.info(f"Re_process the {re_count} time for quality control!")
                copyfile(f'{self.result_dir}/ics_0', f'{self.work_dir}/ics_{self.t.year():04}{self.t.doy():03}')
                copyfile(f'{self.result_dir}/orb_0', f'{self.work_dir}/orb_{self.t.year():04}{self.t.doy():03}')
                removefile(f'{self.result_dir}/clk_{self.t.year():04}{self.t.doy():03}')
                removefile(f'{self.result_dir}/rec_{self.t.year():04}{self.t.doy():03}')
                removefile(f'{self.result_dir}/recover')

                self.run_great(f"{self.xml_dir}/gns_pod.xml","podlsq")
                res[0],res[1],res[2],res[3],res[4],res[5],res[6],res[7] = FP.filter_res(re_count)
                copyfile(f'{self.work_dir}/recover',f'{self.result_dir}/recover_qc{re_count}')
                re_count = re_count + 1
            else:
                logger.info("No satellite and station to delete!")
        elif filter_type == 'brd':
            bad_orbfit = FP.filter_brd()
            copyfile(f'{self.work_dir}/orbfit{self.t.year():04}{self.t.doy():03}',f'{self.result_dir}/orbfit_0')
            re_count = 1
            if len(bad_orbfit) != 0:
                self.run_great(f"{self.xml_dir}/gns_pod.xml","preedit")
                self.run_great(f"{self.xml_dir}/gns_pod.xml","oi")
                self.run_great(f"{self.xml_dir}/gns_pod.xml",'orbfit')
    
    def run_great(self,xmlfile,process,para=''):
        if process != 'podlsq':
            run(self.cmd.cmd_gnspod(xmlfile,process,para))
        else:
            res = os.system(self.cmd.cmd_gnspod(xmlfile,process,para))
            if res != 0:
                logger.info(f'{process} error, exit!')
                exit()

        logger.info(f'Run {process} normal end!')

    def run_igu(self):
        os.chdir(self.work_dir)

        FP = filter_pod(self.utc -1 ,self.log_dir, self.obs_dir, self.work_dir, self.hour, self.end_hour)

        logger.info("---------------------Prepare---------------------")
        self.run_great(f"{self.xml_dir}/gns_pod.xml","preedit")
        self.run_great(f"{self.xml_dir}/gns_pod.xml","oi")
        self.run_great(f"{self.xml_dir}/gns_pod.xml",'orbfit')
        self.quality_control(FP,'brd')
        self.run_great(f"{self.xml_dir}/gns_pod.xml","oi")
        self.backup_prodoc(0)

        logger.info("--------------------Podlsq 1st-------------------")
        self.run_great(f"{self.xml_dir}/gns_pod.xml","podlsq","brdm")
        self.quality_control(FP,'res')
        self.run_great(f"{self.xml_dir}/gns_pod.xml","editres")
        self.run_great(f"{self.xml_dir}/gns_pod.xml","oi")
        self.backup_prodoc(1)
    
        logger.info("--------------------Podlsq 2nd-------------------")
        self.run_great(f"{self.xml_dir}/gns_pod.xml","podlsq")
        self.edit_gnspod('editres',f'{self.xml_dir}/gns_pod.xml',2)
        self.run_great(f"{self.xml_dir}/gns_pod.xml","editres")
        self.run_great(f"{self.xml_dir}/gns_pod.xml","oi")
        self.backup_prodoc(2)
        
        logger.info("--------------------Podlsq 3rd-------------------")
        self.run_great(f"{self.xml_dir}/gns_pod.xml","podlsq")
        self.run_great(f"{self.xml_dir}/gns_pod.xml","oi")
        self.backup_prodoc(3)
        
        logger.info("--------------------Pod Ambfix-------------------")
        self.edit_gnspod('ambfix',f'{self.xml_dir}/gns_pod.xml')
        self.run_great(f"{self.xml_dir}/gns_pod.xml","ambfixDd")
        self.edit_gnspod('',f'{self.xml_dir}/gns_pod.xml')
        self.run_great(f"{self.xml_dir}/gns_pod.xml","podlsq","ambfix")
        self.run_great(f"{self.xml_dir}/gns_pod.xml","oi")
        self.backup_prodoc(4)
        
    def orb_overlap(self):
        os.chdir(self.work_dir)
        
        ### overlap rms (observed)
        self.run_great(f"{self.xml_dir}/gns_pod.xml","orbdif")
        movefile(f"{self.work_dir}/orbdif{self.t.str_yeardoy()}",f"{self.work_dir}/overlap_{self.t.str_yeardoy()}_{self.t.str_hour()}_observed")
        copyfile(f"{self.work_dir}/overlap_{self.t.str_yeardoy()}_{self.t.str_hour()}_observed",f"{self.pdu_dir}/overlap_{self.t.str_yeardoy()}_{self.t.str_hour()}_observed")

        ### overlap rms (predict)
        #tree = et.parse(f"{self.xml_dir}/gns_pod.xml")
        #root = tree.getroot()
        #gen = root.find('gen')
        #beg = gen.find('beg')
        #beg.text = f'{self.utc.year()}-{self.utc.month():02}-{self.utc.day():02} {self.hour:02}:00:00'
        #end = gen.find('end')
        #end.text = f'{self.utc.year()}-{self.utc.month():02}-{self.utc.day():02} {self.hour:02}:20:00' 
        #tree.write(f"{self.xml_dir}/gns_pod.xml")
        #self.run_great(f"{self.xml_dir}/gns_pod.xml","orbdif")
        #movefile(f"{self.work_dir}/orbdif{self.t.str_yeardoy()}",f"{self.work_dir}/overlap_{self.t.str_yeardoy()}_{self.t.str_hour()}_predict")
        #copyfile(f"{self.work_dir}/overlap_{self.t.str_yeardoy()}_{self.t.str_hour()}_predict",f"{self.pdu_dir}/overlap_{self.t.str_yeardoy()}_{self.t.str_hour()}_predict")
 
    def backup_prodoc(self,loop):
        applogFiles=['great_preedit.app_log','great_oi.app_log','great_orbfit.app_log','great_orbdif.app_log',
        'great_podlsq.app_log','great_editres.app_log','great_ambfixDd.app_log','orbsp3.log','great_slr.app_log']

        if loop == 0:
            movefile(applogFiles[0], self.applog_dir + '/' + applogFiles[0])
            movefile(applogFiles[1], self.applog_dir + '/' + applogFiles[1])
            movefile(applogFiles[2], self.applog_dir + '/' + applogFiles[2])
        else:
            movefile(applogFiles[1], self.applog_dir + '/' + f"{applogFiles[1]}{loop}")
            movefile(applogFiles[4], self.applog_dir + '/' + f"{applogFiles[4]}{loop}")
            if loop != 4 and loop != 3:
                movefile(applogFiles[5], self.applog_dir + '/' + f"{applogFiles[5]}{loop}")
            if loop == 4:
                movefile(applogFiles[6], self.applog_dir + '/' + applogFiles[6])
                        
        '''copy processing files to backup dir'''
        copyfile(f'ics_{self.t.year():04}{self.t.doy():03}', self.result_dir + '/' + f'ics_{loop}')
        copyfile(f'orb_{self.t.year():04}{self.t.doy():03}', self.result_dir + '/' + f'orb_{loop}')
        if loop != 0:
            copyfile(f'clk_{self.t.year():04}{self.t.doy():03}', self.result_dir + '/' + f'clk_{loop}')
            copyfile(f'rec_{self.t.year():04}{self.t.doy():03}', self.result_dir + '/' + f'rec_{loop}')
            copyfile(f'recover', self.result_dir + '/' + f'recover_{loop}')

    def generate_pdu(self):
        logger.info("-------------------Merge Product-----------------")
        '''merge three ics file'''
        os.chdir(self.work_dir)
        create_dir(self.slrdir)
        self.copy_slr_file()

        inpFile = {f'{self.work_dir}/GC/ics_{self.t.year():04}{self.t.doy():03}':'C',
        f'{self.work_dir}/GE/ics_{self.t.year():04}{self.t.doy():03}':'GE',
        f'{self.work_dir}/GR/ics_{self.t.year():04}{self.t.doy():03}':'R'}

        merge_ics(inpFile,f'{self.work_dir}/ics_{self.t.year():04}{self.t.doy():03}')
        if os.path.exists(self.gnss_files['snx'].src_files[0]):
            snxFile = f"{self.gnss_files['snx'].save_dir[0]}/{self.gnss_files['snx'].src_files[0]}"
        else:
            snxFile = f"{self.gnss_files['snx_pre'].save_dir[0]}/{self.gnss_files['snx_pre'].src_files[0]}"
        monitor_main(self.utc,f'ics_{self.t.str_yeardoy()}',self.obs_dir,snxFile,self.site_list,'',self.work_dir,allSite=90)

        '''run oi and orb2sp3 and slr'''
        copyfile(self.sys_dir+'/xml/gns_pod.xml',f'{self.xml_dir}/gns_pod.xml')
        copyfile(self.sys_dir+'/xml/orbsp3.xml',f'{self.xml_dir}/orbsp3.xml')
        copyfile(self.sys_dir+'/xml/slr.xml',f'{self.xml_dir}/slr.xml')
        self.edit_slr(f'{self.xml_dir}/slr.xml')
        self.edit_orbsp3(f'{self.xml_dir}/orbsp3.xml')
        self.edit_gnspod('',f'{self.xml_dir}/gns_pod.xml')

        self.run_great(f"{self.xml_dir}/gns_pod.xml","oi")
        run(self.cmd.cmd_orbsp3(f"{self.xml_dir}/orbsp3.xml"),log_info=True)
        if self.hour == 0:
            run(self.cmd.cmd_slr(f"{self.xml_dir}/slr.xml"),log_info=True)

        logger.info("-------------------Copy Product------------------")
        if self.hour == 0:
            copyfile(f"{self.work_dir}/slr_{self.t.str_yeardoy()}",f"{self.pdu_dir}/slr_{self.t.str_yeardoy()}")
        copyfile(f"{self.work_dir}/GRT0MGXULA_{self.utc.str_yeardoyhour()}00_01D_05M_ORB.SP3",f"{self.pdu_dir}/GRT0MGXULA_{self.utc.str_yeardoyhour()}00_01D_05M_ORB.SP3")        
        copyfile(f"{self.work_dir}/statistic_{self.utc.str_yeardoy()}",f"{self.pdu_dir}/statistic_{self.utc.str_yeardoy()}")        

    def edit_gnspod(self,process,cfname,loop=0):
        checkfile(cfname)
        
        tree = et.parse(cfname)
        root = tree.getroot()

        gen = root.find('gen')
        beg = gen.find('beg')
        beg.text = f'{self.t.year()}-{self.t.month():02}-{self.t.day():02} {self.hour:02}:00:00'
        end = gen.find('end')
        if self.hour == 0:
            end.text = f'{self.t.year()}-{self.t.month():02}-{self.t.day():02} 23:55:00'
        else:
            end.text = f'{self.utc.year()}-{self.utc.month():02}-{self.utc.day():02} {(self.hour-1):02}:55:00'
        sys = gen.find('sys')
        if 'clock' in process or 'repair' in process or self.satsys == '':
            sys.text = ' GPS GAL GLO BDS '
        else:
            sys.text=' '
            for i in range(0,len(self.syslist)):
                sys.text+=self.syslist[i]+' '
        
        obsFiles = [f for f in os.listdir(self.obs_dir) if os.path.splitext(f)[1]==f'.{self.t.str_yr()}o']
        sites = []
        for f in obsFiles:
            sites.append(f[0:4].upper())
        rec = gen.find('rec')
        rec.text = '\n'
        for i,site in enumerate(sites):
            rec.text+= site+" "
            if (i+1)%15 == 0:
                rec.text+='\n'
        
        inteval = gen.find('int')
        if 'ambfix' in process or 'clockrepair' in process:
            inteval.text = ' 30 '
        else:
            inteval.text = ' 300 '
        editres = root.find('editres') 
        jump_elisp = editres.find('jump_elisp')            
        bad_elisp = editres.find('bad_elisp')
        if 'editres' in process and loop == 2:
            jump_elisp.text = ' 40 '
            bad_elisp.text = ' 40 '
        else:
            jump_elisp.text = ' 80 '
            bad_elisp.text = ' 80 '

        outputs = root.find('outputs')
        ics = outputs.find('ics')
        ics.text = f' ics_{self.t.str_yeardoy()} '
        satclk = outputs.find('cas')
        satclk.text = f' clk_{self.t.str_yeardoy()} '
        recclk = outputs.find('car')
        recclk.text = f' rec_{self.t.str_yeardoy()} '
        recover = outputs.find('rcv')
        recover.text = ' recover '
        orb = outputs.find('orb')
        orb.text = f' orb_{self.t.str_yeardoy()} '
        con = outputs.find('con')
        con.text = f' grt{self.t.str_yeardoy()}.con '
        dif = outputs.find('dif')
        dif.text = f' orbdif{self.t.str_yeardoy()} '
        obs_dir = outputs.find('obs_dir')
        obs_dir.text  = f" {self.obs_dir} "

        inputs = root.find('inputs')
        jpl = inputs.find('jpl')
        jpl.text = f"{self.sys_dir}/jpleph_de405_win"
        sat_par = inputs.find('sat')
        sat_par.text = f"{self.sys_dir}/sat_parameters_new"
        atx = inputs.find('atx')
        atx.text = f"{self.sys_dir}/igs_absolute_14.atx"
        REC = inputs.find('rec')
        REC.text = f"{self.sys_dir}/RECEIVER.txt"
        egm = inputs.find('egm')
        egm.text  =f"{self.sys_dir}/EGM"
        lep = inputs.find('lep')
        lep.text = f"{self.sys_dir}/leap_seconds"
        otd = inputs.find('otd')
        otd.text = f"{self.sys_dir}/ocean_tide"
        blq = inputs.find('blq')
        blq.text = f"{self.sys_dir}/oceanload"
        erp = inputs.find('erp')
        erp.text = f"{self.sys_dir}/poleut1"
        rnn = inputs.find('rnn')
        rnn.text = ' '
        rnn.text=f" {self.nav_dir}/{self.gnss_files['nav'].src_files[2]} "
        sp3 = inputs.find('sp3')
        sp3.text = f" {self.gnss_files['sp3'].save_dir[0]}/{self.gnss_files['sp3'].src_files[0]} {self.gnss_files['sp3'].save_dir[1]}/{self.gnss_files['sp3'].src_files[1]} "
        ics = inputs.find('ics')
        ics.text = f' ics_{self.t.str_yeardoy()} '
        satclk = inputs.find('cas')
        satclk.text = f' clk_{self.t.str_yeardoy()} '
        recclk = inputs.find('car')
        recclk.text = f' rec_{self.t.str_yeardoy()} '
        recover = inputs.find('rcv')
        recover.text = ' recover '
        orb = inputs.find('orb')
        orb.text = f' orb_{self.t.str_yeardoy()} '
        con = inputs.find('con')
        con.text = f' grt{self.t.str_yeardoy()}.con '
        snx=inputs.find('snx')
        if os.path.exists(self.gnss_files['snx'].src_files[0]):
            snx.text = f" {self.gnss_files['snx'].save_dir[0]}/{self.gnss_files['snx'].src_files[0]} "
        else:
            snx.text = f" {self.gnss_files['snx_pre'].save_dir[0]}/{self.gnss_files['snx_pre'].src_files[0]} "
        dcb = inputs.find('dcb')
        dcb.text = '  '
        dcb.text = f" {self.gnss_files['dcb'].save_dir[0]}/{self.gnss_files['dcb'].src_files[0]} {self.gnss_files['dcb'].save_dir[0]}/{self.gnss_files['dcb'].src_files[1]} {self.gnss_files['dcb'].save_dir[0]}/{self.gnss_files['dcb'].src_files[2]} "
        rno = inputs.find('rno')
        rno.text = '\n'
        for i in range(len(obsFiles)):
            rno.text+=f'{self.obs_dir}/{obsFiles[i]}\n'
        ambflag = inputs.find('flg')
        ambflag.text = '\n'
        if 'clockrepair' in process or self.satsys == '':
            pass
        else:
            logFiles = [f for f in os.listdir(self.log_tbdir)]
            for f in logFiles:
                ambflag.text+='./log_tb/'+f+'\n'

        tree.write(cfname)
        logger.info(f"Edit gns_pod has finished!")

    def pod_prepare(self):
        logger.info("-----------------Prepare Project-----------------")
        create_dir(self.xml_dir)
        create_dir(self.log_tbdir)
        create_dir(self.applog_dir)
        create_dir(self.result_dir)

        os.chdir(self.work_dir)
        
        self.copy_log_file()
        copyfile(self.sys_dir+'/xml/gns_pod.xml',f'{self.xml_dir}/gns_pod.xml')
        self.edit_gnspod('',f'{self.xml_dir}/gns_pod.xml')
        logger.info("Prepare data has finished!")
    
def get_ics_info(inpfile,satsys):
    info = []
    sat =[]
    lines = []
    if not os.path.exists(inpfile):
        logger.error (f'Not exists {inpfile}, skip this file!')
        return 
    else:
        with open(inpfile,'r') as f:
            Lines = f.readlines()
            for line in Lines:
                lines.append(line.strip())
            
            '''get sat prn, time'''
            for line in lines:
                if '%PRN' in line:
                    for i in range(10):
                        if not '+' in line[11+i*4:14+i*4] and len(line[11+i*4:14+i*4]) != 0:
                            if satsys in ['GC','C','GR','R']:
                                if not 'G' in line[11+i*4:14+i*4]:
                                    sat.append(line[11+i*4:14+i*4])
                            else:
                                sat.append(line[11+i*4:14+i*4])
            
                if '%Time' in line:
                    info_time = line.strip()

            '''get pos and velocity'''
            if satsys == 'GC' or satsys == 'C':
                info_beg = lines.index(f'{sat[0]}                 BDS                GNS')
                info_end = lines.index(f'{sat[len(sat)-1]}                 BDS                GNS')+13
                info = lines[info_beg:info_end]
            elif satsys == 'GR' or satsys == 'R':
                info_beg = lines.index(f'{sat[0]}                 GLO                GNS') 
                info_end = lines.index(f'{sat[len(sat)-1]}                 GLO                GNS')+13
                info = lines[info_beg:info_end]
            else:
                info_beg = lines.index('## End Of Header') 
                info_end = lines.index('END of FILE')
                info = lines[info_beg+1:info_end]
        return sat,info_time,info

def merge_ics(inpFile,outFile):
    '''
    inpFile: is a dictionary, example: inputFiles = {file0 : C, file1 : GE, files : R}
    outFile: is a file
    '''
    info = []
    sat = []
    for inp,satsys in inpFile.items():
        if not os.path.exists(inp):
            print (f'Not exists {inp}, skip this file!')
        else:
            SAT,info_time,INFO = get_ics_info(inp,satsys)
            for ss in SAT:
                sat.append(ss)
            for line in INFO:
                info.append(line+'\n')
        
    sat_text =''
    for i in range(len(sat)):
        if i%10 == 0:
            sat_text+='%PRN			  = '
        sat_text+=f'{sat[i]} '
        if (i+1)%10 == 0 or (i+1) == len(sat):
            sat_text+='++\n'

    f = open(outFile,'w+') 
    f.write('## Header Of Initial Control State Of Satellite\n')
    f.write(f'%Satellite        = GNS  M  CEGR   {len(sat)}\n')
    f.write(sat_text)
    f.write(f'{info_time}\n## End Of Header\n')
    f.writelines(info)
    f.write('END of FILE\n')

if __name__ == "__main__":
    pass
