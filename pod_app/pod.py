#-*- coding-f:utf-8 -*-

import os
import logging
import time
from utils.config import data_config
from utils.gnss_time import gnss_time
import configparser #读取ini配置文件
import xml.etree.ElementTree as et #读取xml文件
from pod_app.filter import filter_pod
import concurrent.futures
from concurrent.futures import ThreadPoolExecutor
from utils.file_operation import read_sitelist,copyfile,removefile,uncompressfile
from utils.gnss_file import dcb_file,snx_file,slr_file,sp3_file,nav_file,obs_file,clk_file
from utils.merge_3d import merge_3d_nav,merge_3d_obs

logger = logging.getLogger("main.pod_process")

def sat_sys(sys):
    syschar = ''
    syslist = []

    if 'G' in sys:
        syschar += 'G'
        syslist.append('GPS')
    if 'R' in sys:
        syschar += 'R'
        syslist.append('GLO')
    if 'E' in sys:
        syschar += 'E'
        syslist.append('GAL')
    if 'C' in sys:
        syschar += 'C'
        syslist.append('BDS')
    return syschar, syslist

class gnss_pod():
    def __init__(self,time,config,cmd,dir,info,pod_type):
        self.t=time
        self.config=config
        self.cmd=cmd
        self.pod_type=pod_type

        #data
        self.nav_dir = config.nav_dir(self.t)
        self.dcb_dir = config.dcb_dir(self.t-31)
        self.snx_dir = config.snx_dir(self.t-31)
        self.obs_dir = config.obs_dir(self.t)
        self.sp3_dir = config.sp3_dir(self.t)
        self.slr_dir = config.slr_dir()
        self.obs_3d_dir = f'{self.obs_dir[:-8]}3d/{self.t.year():04}/{self.t.doy():03}'

        #project
        self.sys_dir = dir['sys']
        self.bin_dir = dir['bin_great']
        self.log_dir =f"{dir['log']}/{self.t.year():04}/{self.t.doy():03}"

        #other information
        self.satsys = info['satsys']
        self.time_length = info['time_length']
        self.ac = info['ac_list']
        self.amb_mode=info['amb']
        self.syschar,self.syslist=sat_sys(self.satsys)
        self.site_list=read_sitelist(self.sys_dir+'/site_list')
        self.work_dir = f"{dir['project']}/{self.t.year():04}{self.t.doy():03}"
        self.pdu_dir=f"{dir['pdu']}/{self.t.year():04}{self.t.doy():03}"
        if not os.path.exists(self.pdu_dir):
            os.makedirs(self.pdu_dir)
        if not os.path.exists(self.work_dir):
            os.makedirs(self.work_dir)

        self.gnss_files = {
            "dcb": dcb_file(self.t - 31, self.config),
            "dcb_pre": dcb_file(self.t - 40, self.config),
            "clk": clk_file(self.t,self.config,'gbm'),
            "nav": nav_file(self.t,self.config),
            "nav_pre":nav_file(self.t - 1,self.config),
            "nav_post1":nav_file(self.t + 1,self.config),
            "nav_post2":nav_file(self.t + 2,self.config),
            "nav_post3":nav_file(self.t + 3,self.config),
            "snx": snx_file(self.t - 31, self.config),
            "snx_pre": snx_file(self.t - 38, self.config),
            "sp3": sp3_file(self.t,self.config,self.ac[0],self.time_length),
            "sp3_pre": sp3_file(self.t - 1,self.config,self.ac[0],self.time_length),
            "sp3_post1": sp3_file(self.t + 1,self.config,self.ac[0],self.time_length),
            "sp3_post2": sp3_file(self.t + 2,self.config,self.ac[0],self.time_length),
            "sp3_post3": sp3_file(self.t + 3,self.config,self.ac[0],self.time_length),
            "obs":obs_file(self.t,self.site_list,self.config,self.time_length),
            "slr":slr_file(self.t,self.config)}

    def copy_sys_file(self):
        sysFiles = [f for f in os.listdir(self.sys_dir) if os.path.isfile(self.sys_dir+'/'+f)]
        for f in sysFiles:
            copyfile(self.sys_dir + '/' + f, f, True)
        logger.info("Copy system files has finished!")

    def copy_snx_file(self):
        if os.path.exists(f"{self.gnss_files['snx'].save_dir[0]}/{self.gnss_files['snx'].src_files[0]}"):
            copyfile(self.gnss_files['snx'].save_dir[0]+'/'+self.gnss_files['snx'].src_files[0],self.gnss_files['snx'].src_files[0])
        else:
            copyfile(f"{self.gnss_files['snx_pre'].save_dir[0]}/{self.gnss_files['snx_pre'].src_files[0]}",self.gnss_files['snx_pre'].src_files[0])
        logger.info("Copy snx files has finished!")

    def copy_dcb_file(self):
        dcbFiles = [f for f in os.listdir(self.gnss_files['dcb'].save_dir[0])]
        if len(dcbFiles) == 3:
            for i in range(3):
                copyfile(self.gnss_files['dcb'].save_dir[0]+'/'+self.gnss_files['dcb'].src_files[i],self.gnss_files['dcb'].src_files[i])
        else:
            for i in range(3):
                copyfile(self.gnss_files['dcb_pre'].save_dir[0]+'/'+self.gnss_files['dcb_pre'].src_files[i],self.gnss_files['dcb_pre'].src_files[i])
        logger.info("Copy dcb files has finished!")

    def copy_sp3_file(self):
        time_preday=self.t-1
        time_post1day=self.t+1
        for ac in self.ac:
            self.gnss_files['sp3_pre']=sp3_file(time_preday,self.config,ac,self.time_length)
            self.gnss_files['sp3']=sp3_file(self.t,self.config,ac,self.time_length)
            self.gnss_files['sp3_post1']=sp3_file(time_post1day,self.config,ac,self.time_length)
            if self.pod_type=="tool":
                if self.time_length==1:
                    copyfile (self.gnss_files['sp3_pre'].save_dir[0]+'/'+self.gnss_files['sp3_pre'].src_files[0],self.gnss_files['sp3_pre'].src_files[0])
                    copyfile (self.gnss_files['sp3'].save_dir[0]+'/'+self.gnss_files['sp3'].src_files[0],self.gnss_files['sp3'].src_files[0])
                    copyfile (self.gnss_files['sp3_post1'].save_dir[0]+'/'+self.gnss_files['sp3_post1'].src_files[0],self.gnss_files['sp3_post1'].src_files[0])
                else:
                    copyfile (self.gnss_files['sp3_pre'].save_dir[0]+'/'+self.gnss_files['sp3_pre'].src_files[0],self.gnss_files['sp3_pre'].src_files[0])
                    copyfile (self.gnss_files['sp3'].save_dir[0]+'/'+self.gnss_files['sp3'].src_files[0],self.gnss_files['sp3'].src_files[0])
                    copyfile (self.gnss_files['sp3_post1'].save_dir[0]+'/'+self.gnss_files['sp3_post1'].src_files[0],self.gnss_files['sp3_post1'].src_files[0])
                    copyfile (self.gnss_files['sp3_post2'].save_dir[0]+'/'+self.gnss_files['sp3_post2'].src_files[0],self.gnss_files['sp3_post2'].src_files[0])
                    copyfile (self.gnss_files['sp3_post3'].save_dir[0]+'/'+self.gnss_files['sp3_post3'].src_files[0],self.gnss_files['sp3_post3'].src_files[0])
            else:
                copyfile (self.gnss_files['sp3_pre'].save_dir[0]+'/'+self.gnss_files['sp3_pre'].src_files[0],self.gnss_files['sp3_pre'].src_files[0])
                copyfile (self.gnss_files['sp3'].save_dir[0]+'/'+self.gnss_files['sp3'].src_files[0],self.gnss_files['sp3'].src_files[0])
        logger.info("Copy sp3 files has finished!")

    def copy_nav_file(self):
        if self.pod_type=="tool":
            if self.time_length==1:
                copyfile (self.gnss_files['nav_pre'].save_dir[0]+'/'+self.gnss_files['nav_pre'].src_files[2],self.gnss_files['nav_pre'].src_files[2])
                copyfile (self.gnss_files['nav'].save_dir[0]+'/'+self.gnss_files['nav'].src_files[2],self.gnss_files['nav'].src_files[2])
                copyfile (self.gnss_files['nav_post1'].save_dir[0]+'/'+self.gnss_files['nav_post1'].src_files[2],self.gnss_files['nav_post1'].src_files[2])
            else:
                copyfile (self.gnss_files['nav_pre'].save_dir[0]+'/'+self.gnss_files['nav_pre'].src_files[2],self.gnss_files['nav_pre'].src_files[2])
                copyfile (self.gnss_files['nav'].save_dir[0]+'/'+self.gnss_files['nav'].src_files[2],self.gnss_files['nav'].src_files[2])
                copyfile (self.gnss_files['nav_post1'].save_dir[0]+'/'+self.gnss_files['nav_post1'].src_files[2],self.gnss_files['nav_post1'].src_files[2])
                copyfile (self.gnss_files['nav_post2'].save_dir[0]+'/'+self.gnss_files['nav_post2'].src_files[2],self.gnss_files['nav_post2'].src_files[2])
                copyfile (self.gnss_files['nav_post3'].save_dir[0]+'/'+self.gnss_files['nav_post3'].src_files[2],self.gnss_files['nav_post3'].src_files[2])
        else:
            copyfile (self.gnss_files['nav_pre'].save_dir[0]+'/'+self.gnss_files['nav_pre'].src_files[2],self.gnss_files['nav_pre'].src_files[2])
            copyfile (self.gnss_files['nav'].save_dir[0]+'/'+self.gnss_files['nav'].src_files[2],self.gnss_files['nav'].src_files[2])
        logger.info("Copy nav files has finished!")

    def copy_obs_file(self):
        obs_Dir=f'{self.work_dir}/{self.t.doy():03}'
        if not os.path.exists(obs_Dir):
            os.makedirs(obs_Dir)
        if self.time_length==1:
            obsFiles = [f for f in os.listdir(self.obs_dir) if os.path.splitext(f)[1]==f'.{self.t.str_yr()}o']
        else:
            #merge_3d_obs(beg_time,self.site_list,self.obs_dir,self.obs_3d_dir)
            obsFiles = [f for f in os.listdir(self.obs_3d_dir) if os.path.splitext(f)[1]==f'.{self.t.str_yr()}o']
        for f in obsFiles:
            if self.time_length==1:
                if os.path.splitext(f)[1]==f'.{self.t.str_yr()}o':
                    copyfile(self.obs_dir + '/' + f, obs_Dir+'/'+f)
            else:
                if os.path.splitext(f)[1]==f'.{self.t.str_yr()}o':
                    copyfile(self.obs_3d_dir + '/' + f, obs_Dir+'/'+f)
        logger.info("Copy obs files has finished!")

    def copy_log_file(self):
        log_tbdir=self.work_dir+'/log_tb'
        if not os.path.exists(log_tbdir):
            os.makedirs(log_tbdir)

        logFiles = [f for f in os.listdir(self.log_dir) if os.path.splitext(f)[1]=='.log']
        for f in logFiles:
            copyfile(self.log_dir + '/' + f, log_tbdir+'/'+f)
        os.system("cp -r log_tb log")     
        logger.info("Copy log files has finished")  

    def copy_slr_file(self):
        slr_File=[]
        if not os.path.exists('slr'):
            os.makedirs('slr')
        for i in range(len(self.syslist)):
                if self.syslist[i] =='GAL':
                    for j in range(26):
                        slr_File.append(self.gnss_files['slr'].src_files[j])
                elif self.syslist[i]=='BDS':
                    for k in range(34,39):
                        slr_File.append(self.gnss_files['slr'].src_files[k])
                   
        for m in range(len(slr_File)):
            copyfile(self.slr_dir+'/'+slr_File[m],f'slr/{slr_File[m]}')
        logger.info("Copy slr files has finished")

    def prepare_data(self):
        self.copy_sys_file()
        self.copy_dcb_file()
        self.copy_nav_file()
        self.copy_snx_file()
        self.copy_log_file()
        #self.copy_obs_file()
        self.copy_slr_file()
        self.copy_sp3_file()
        logger.info("Prepare data has finished!")

    def edit_xml(self,fname):
        if not os.path.exists(fname):
            logger.error(f"Don't give {fname}")
            exit(1)
        tree = et.parse(fname)
        root = tree.getroot()
        gnss_t=self.t+self.time_length-1
        if fname!="editres_1.xml" and fname!="editres_2.xml" and fname!="great-slr.xml":
            gen = root.find('gen')
            beg = gen.find('beg')
            beg.text = f'{self.t.year()}-{self.t.month():02}-{self.t.day():02} 00:00:00'
            end = gen.find('end')
            end.text = f'{gnss_t.year()}-{gnss_t.month():02}-{gnss_t.day():02} 23:55:00'
            sys = gen.find('sys')
            sys.text=' '
            for i in range(0,len(self.syslist)):
                sys.text+=self.syslist[i]+' '

        if fname=="preedit.xml":
            obsFiles = [f for f in os.listdir(self.obs_dir) if os.path.splitext(f)[1]==f'.{self.t.str_yr()}o']
            sites=[]
            for f in obsFiles:
                sites.append(f[0:4].upper())
            rec=gen.find('rec')
            rec.text='\n'
            for i,site in enumerate(sites):
                rec.text+=site+" "
                if (i+1)%15==0:
                    rec.text+='\n'
            rec.text+='\n'

            inputs=root.find('inputs')
            rinexn=inputs.find('rinexn')
            rinexn.text='\n'
            if self.pod_type=="tool":
                if self.time_length==3:
                    rinexn.text+=self.gnss_files['nav_pre'].src_files[2]+'\n'
                    rinexn.text+=self.gnss_files['nav'].src_files[2]+'\n'
                    rinexn.text+=self.gnss_files['nav_post1'].src_files[2]+'\n'
                    rinexn.text+=self.gnss_files['nav_post2'].src_files[2]+'\n'
                    rinexn.text+=self.gnss_files['nav_post3'].src_files[2]+'\n'
                else:
                    if os.path.exists(self.gnss_files['nav_post1'].src_files[2]):
                        rinexn.text+=self.gnss_files['nav_pre'].src_files[2]+'\n'
                        rinexn.text+=self.gnss_files['nav'].src_files[2]+'\n'
                        rinexn.text+=self.gnss_files['nav_post1'].src_files[2]+'\n'
                    else:
                        rinexn.text+=self.gnss_files['nav_pre'].src_files[2]+'\n'
                        rinexn.text+=self.gnss_files['nav'].src_files[2]+'\n'
            else:
                rinexn.text+=self.gnss_files['nav_pre'].src_files[2]+'\n'
                rinexn.text+=self.gnss_files['nav'].src_files[2]+'\n'
            snx=inputs.find('snx')
            if os.path.exists(self.gnss_files['snx'].src_files[0]):
                snx.text=f" {self.gnss_files['snx'].src_files[0]} "
            else:
                snx.text= f" {self.gnss_files['snx_pre'].src_files[0]} "
            rinexo=inputs.find('rno')
            rinexo.text='\n'
            for i in range(len(obsFiles)):
                rinexo.text+=f'{self.obs_dir}/{obsFiles[i]}\n'
                
            outputs=root.find('outputs')
            ics=outputs.find('ics')
            ics.text=f'\nics_{self.t.year():04}{self.t.doy():03}\n'

        elif fname=="oi.xml":
            inputs=root.find('inputs')
            ics=inputs.find('ics')
            ics.text=f'\nics_{self.t.year():04}{self.t.doy():03}\n'

            outputs=root.find('outputs')
            orb=outputs.find('orb')
            orb.text=f'\norb_{self.t.year():04}{self.t.doy():03}\n'

        elif fname=="orbfit.xml":
            inputs=root.find('inputs')
            rinexn=inputs.find('rinexn')
            rinexn.text='\n'
            if self.pod_type=="tool":
                if self.time_length==3:
                    rinexn.text+=self.gnss_files['nav_pre'].src_files[2]+'\n'
                    rinexn.text+=self.gnss_files['nav'].src_files[2]+'\n'
                    rinexn.text+=self.gnss_files['nav_post1'].src_files[2]+'\n'
                    rinexn.text+=self.gnss_files['nav_post2'].src_files[2]+'\n'
                    rinexn.text+=self.gnss_files['nav_post3'].src_files[2]+'\n'
                else:
                    if os.path.exists(self.gnss_files['nav_post1'].src_files[2]):
                        rinexn.text+=self.gnss_files['nav_pre'].src_files[2]+'\n'
                        rinexn.text+=self.gnss_files['nav'].src_files[2]+'\n'
                        rinexn.text+=self.gnss_files['nav_post1'].src_files[2]+'\n'
                    else:
                        rinexn.text+=self.gnss_files['nav_pre'].src_files[2]+'\n'
                        rinexn.text+=self.gnss_files['nav'].src_files[2]+'\n'
            else:
                rinexn.text+=self.gnss_files['nav_pre'].src_files[2]+'\n'
                rinexn.text+=self.gnss_files['nav'].src_files[2]+'\n'
                
            ics=inputs.find('ics')
            ics.text=f'\nics_{self.t.year():04}{self.t.doy():03}\n'
            orb=inputs.find('orb')
            orb.text=f'\norb_{self.t.year():04}{self.t.doy():03}\n'

            outputs=root.find('outputs')
            ics=outputs.find('ics')
            ics.text=f'\nics_{self.t.year():04}{self.t.doy():03}\n'

        elif fname =="ambfix.xml":
            obsFiles = [f for f in os.listdir(self.obs_dir) if os.path.splitext(f)[1]==f'.{self.t.str_yr()}o']
            sites=[]
            for f in obsFiles:
                sites.append(f[0:4].upper())

            sys.text=' '
            for i in range(0,len(self.syslist)):
                sys.text+=self.syslist[i]+' '
            rec=gen.find('rec')
            rec.text='\n'
            for i,site in enumerate(sites):
                rec.text+=site+" "
                if (i+1)%15==0:
                    rec.text+='\n'
            rec.text+='\n'

            inputs=root.find('inputs')
            rinexo=inputs.find('rinexo')
            rinexo.text='\n'

            for i in range(len(obsFiles)):
                rinexo.text+=f'{self.obs_dir}/{obsFiles[i]}\n'
                
            dcb = inputs.find('biabern')
            if os.path.exists(self.gnss_files['dcb'].src_files[0]) and os.path.exists(self.gnss_files['dcb'].src_files[1]) and os.path.exists(self.gnss_files['dcb'].src_files[2]):
                dcb.text = f"\n{self.gnss_files['dcb'].src_files[0]}\n{self.gnss_files['dcb'].src_files[1]}\n{self.gnss_files['dcb'].src_files[2]}\n"
            else:
                dcb.text = f"\n{self.gnss_files['dcb_pre'].src_files[0]}\n{self.gnss_files['dcb_pre'].src_files[1]}\n{self.gnss_files['dcb_pre'].src_files[2]}\n"
            sinex=inputs.find('sinex')
            if os.path.exists(self.gnss_files['snx'].src_files[0]):
                sinex.text=f" {self.gnss_files['snx'].src_files[0]} "
            else:
                sinex.text= f" {self.gnss_files['snx_pre'].src_files[0]} "

            outputs=root.find('outputs')
            ambcon = outputs.find('ambcon')
            ambcon.text=f'\nambcon_{self.t.year():04}{self.t.doy():03}\n'

        elif fname=="pod.xml" or fname=="pod_1.xml" or fname=="pod_fix.xml":
            obsFiles = [f for f in os.listdir(self.obs_dir) if os.path.splitext(f)[1]==f'.{self.t.str_yr()}o']
            sites=[]
            for f in obsFiles:
                sites.append(f[0:4].upper())

            sys.text=' '
            for i in range(0,len(self.syslist)):
                sys.text+=self.syslist[i]+' '
            rec=gen.find('rec')
            rec.text='\n'
            for i,site in enumerate(sites):
                rec.text+=site+" "
                if (i+1)%15==0:
                    rec.text+='\n'
            rec.text+='\n'

            inputs=root.find('inputs')
            rinexo=inputs.find('rinexo')
            rinexo.text='\n'

            for i in range(len(obsFiles)):
                rinexo.text+=f'{self.obs_dir}/{obsFiles[i]}\n'

            if fname=="pod.xml":
                rinexn=inputs.find('rinexn')
                rinexn.text='\n'
                if self.pod_type=="tool":
                    if self.time_length==3:
                        rinexn.text+=self.gnss_files['nav_pre'].src_files[2]+'\n'
                        rinexn.text+=self.gnss_files['nav'].src_files[2]+'\n'
                        rinexn.text+=self.gnss_files['nav_post1'].src_files[2]+'\n'
                        rinexn.text+=self.gnss_files['nav_post2'].src_files[2]+'\n'
                        rinexn.text+=self.gnss_files['nav_post3'].src_files[2]+'\n'
                    else:
                        if os.path.exists(self.gnss_files['nav_post1'].src_files[2]):
                            rinexn.text+=self.gnss_files['nav_pre'].src_files[2]+'\n'
                            rinexn.text+=self.gnss_files['nav'].src_files[2]+'\n'
                            rinexn.text+=self.gnss_files['nav_post1'].src_files[2]+'\n'
                        else:
                            rinexn.text+=self.gnss_files['nav_pre'].src_files[2]+'\n'
                            rinexn.text+=self.gnss_files['nav'].src_files[2]+'\n'
                else:
                    rinexn.text+=self.gnss_files['nav_pre'].src_files[2]+'\n'
                    rinexn.text+=self.gnss_files['nav'].src_files[2]+'\n'

            if fname=="pod_1.xml" or fname=="pod_fix.xml":
                rinexc=inputs.find('rinexc')
                rinexc.text='\n'
                rinexc.text=f'\nclk_{self.t.year():04}{self.t.doy():03}\nrec_{self.t.year():04}{self.t.doy():03}\n'

            ics=inputs.find('ics')
            ics.text=f'\nics_{self.t.year():04}{self.t.doy():03}\n'
            sinex=inputs.find('sinex')
            if os.path.exists(self.gnss_files['snx'].src_files[0]):
                sinex.text=f" {self.gnss_files['snx'].src_files[0]} "
            else:
                sinex.text= f" {self.gnss_files['snx_pre'].src_files[0]} "
            dcb = inputs.find('biabern')
            if os.path.exists(self.gnss_files['dcb'].src_files[0]) and os.path.exists(self.gnss_files['dcb'].src_files[1]) and os.path.exists(self.gnss_files['dcb'].src_files[2]):
                dcb.text = f"\n{self.gnss_files['dcb'].src_files[0]}\n{self.gnss_files['dcb'].src_files[1]}\n{self.gnss_files['dcb'].src_files[2]}\n"
            else:
                dcb.text = f"\n{self.gnss_files['dcb_pre'].src_files[0]}\n{self.gnss_files['dcb_pre'].src_files[1]}\n{self.gnss_files['dcb_pre'].src_files[2]}\n"
            orb=inputs.find('orb')
            orb.text=f'\norb_{self.t.year():04}{self.t.doy():03}\n'
            if fname=="pod_fix.xml":
                ambcon=inputs.find('ambcon')
                ambcon.text=f'\nambcon_{self.t.year():04}{self.t.doy():03}\n'

            outputs=root.find('outputs')
            ics=outputs.find('ics')
            ics.text=f'\nics_{self.t.year():04}{self.t.doy():03}\n'
            satclk=outputs.find('satclk')
            satclk.text=f'clk_{self.t.year():04}{self.t.doy():03}'
            recclk=outputs.find('recclk')
            recclk.text=f'rec_{self.t.year():04}{self.t.doy():03}'

        elif fname=="orbdif.xml":
            inputs=root.find('inputs')
            orb=inputs.find('orb')
            orb.text=f'\norb_{self.t.year():04}{self.t.doy():03}\n'
            sp3=inputs.find('sp3')
            sp3.text='\n'
            if self.pod_type=="tool":
                if self.time_length==3:
                    sp3.text+=self.gnss_files['sp3_pre'].src_files[0]+'\n'
                    sp3.text+=self.gnss_files['sp3'].src_files[0]+'\n'
                    sp3.text+=self.gnss_files['sp3_post1'].src_files[0]+'\n'
                    sp3.text+=self.gnss_files['sp3_post2'].src_files[0]+'\n'
                    sp3.text+=self.gnss_files['sp3_post3'].src_files[0]+'\n'
                else:
                    sp3.text+=self.gnss_files['sp3_pre'].src_files[0]+'\n'
                    sp3.text+=self.gnss_files['sp3'].src_files[0]+'\n'
                    sp3.text+=self.gnss_files['sp3_post1'].src_files[0]+'\n'
            else:
                sp3.text+=self.gnss_files['sp3_pre'].src_files[0]+'\n'
                sp3.text+=self.gnss_files['sp3'].src_files[0]+'\n'

        elif fname=="orbsp3.xml":
            inputs=root.find('inputs')
            orb=inputs.find('orb')
            orb.text=f'\norb_{self.t.year():04}{self.t.doy():03}\n'
            outputs=root.find('outputs')
            sp3=outputs.find('sp3')
            sp3.text=f"GRT0MGXRAP_{self.t.year():04}{self.t.doy():03}0000_01D_05M_ORB.SP3"

        if fname=="editres_1.xml" or fname=="editres_2.xml":
            inputs=root.find('inputs')
            ambflag=inputs.find('ambflag')
            ambflag.text='\n'
            logFiles = [f for f in os.listdir(self.work_dir+'/log')]
            for f in logFiles:
                ambflag.text+='./log_tb/'+f+'\n'

        if fname=="great-slr.xml":
            gen = root.find('gen')
            beg = gen.find('beg')
            beg.text = f'{self.t.year()}-{self.t.month():02}-{self.t.day():02} 00:00:00'
            end = gen.find('end')
            end.text = f'{gnss_t.year()}-{gnss_t.month():02}-{gnss_t.day():02} 23:55:00'
            sys = gen.find('sys')
            sys.text=' '
            for i in range(0,len(self.syslist)):
                if self.syslist[i] =='GAL' or self.syslist[i]=='BDS':
                    sys.text+=self.syslist[i]+' '

            inputs = root.find('inputs')
            npt = inputs.find('NPT')
            npt.text='\n'
            slrFiles = [f for f in os.listdir(self.work_dir+'/slr')]
            for f in slrFiles:
                if os.path.splitext(f)[1]=='.npt':
                    npt.text+='./slr/'+f+'\n'

            orb=inputs.find('orb')
            orb.text=f" orb_{self.t.year():04}{self.t.doy():03} "
            ics=inputs.find('ics')
            ics.text=f" ics_{self.t.year():04}{self.t.doy():03} "

            outputs = root.find('outputs')
            result = outputs.find('RESULT')
            result.text = f" slr_{self.t.year():04}{self.t.doy():03} "

        tree.write(fname)

        logger.info(f"Edit {fname} has finished!")

    def edit_all_xml(self):
        self.edit_xml("preedit.xml")
        self.edit_xml("oi.xml")
        self.edit_xml("orbfit.xml")
        self.edit_xml("pod.xml")
        self.edit_xml("pod_1.xml")
        self.edit_xml("editres_1.xml")
        self.edit_xml("editres_2.xml")
        self.edit_xml("pod_fix.xml")
        self.edit_xml("ambfix.xml")
        self.edit_xml("great-slr.xml")
        self.edit_xml("orbdif.xml")
        self.edit_xml("orbsp3.xml")
        '''this is for generate 30s clk product'''
        self.edit_pce("pce.xml")
        self.edit_clkdif('clkdif.xml')
        logger.info("Edit all xml files has finished")

    def run_great(self,cmd,fname):
        great_time_beg=time.time()
        result = os.system(cmd)
        if result == 0:
            logger.info(f'Run {fname} is OK!')
        else:
            logger.error(f'Run {fname} is failed!')
            if 'slr' in fname or 'orbdif' in fname:
                pass
            else:
                exit(1)
        great_time_end=time.time()
        great_dur=great_time_end-great_time_beg
        logger.info (f"Running {fname} has used {great_dur}s")

    def quality_control(self,FP,filter_type):
        '''
        :FP: class filter
        :type: brd or res
        '''
        if filter_type == 'res':
            re_count = 1
            res_ref = ['nan','nan','nan','nan','nan','nan','nan','nan']
            res = ['nan','nan','nan','nan','nan','nan','nan','nan']
            res[0],res[1],res[2],res[3],res[4],res[5],res[6],res[7] = FP.filter_res(re_count)
            copyfile('recover','backup/recover_0')
            #while res != res_ref and re_count <= 4:
            while res != res_ref:
                logger.info(f"re_process the {re_count} time for quality control!")
                copyfile('backup/orb_0',f"orb_{self.t.year():04}{self.t.doy():03}")
                copyfile('backup/ics_0',f"ics_{self.t.year():04}{self.t.doy():03}")
                removefile(f"clk_{self.t.year():04}{self.t.doy():03}")
                removefile(f"rec_{self.t.year():04}{self.t.doy():03}")
                removefile("recover")
                #self.run_great(self.cmd.cmd_preedit(),"preedit")
                #self.run_great(self.cmd.cmd_oi(),"oi")
                #self.run_great(self.cmd.cmd_orbfit(),"orbfit")
                #self.run_great(self.cmd.cmd_oi(),"oi")
                self.run_great(self.cmd.cmd_pod(),f"podlsq for quality control")
                res[0],res[1],res[2],res[3],res[4],res[5],res[6],res[7] = FP.filter_res(re_count)
                copyfile('recover',f'backup/recover_qc{re_count}')
                re_count = re_count + 1
            else:
                logger.info("No satellite and station to delete!")
        elif filter_type == 'brd':
            bad_orbfit = FP.filter_brd()
            re_count = 1
            if len(bad_orbfit) != 0:
                #while len(bad_orbfit) != 0 and re_count < 3:
                #logger.info(f"re_process the {re_count} time for quality control!")
                self.run_great(self.cmd.cmd_preedit(),"preedit")
                self.run_great(self.cmd.cmd_oi(),"oi")
                self.run_great(self.cmd.cmd_orbfit(),"orbfit")
                #bad_orbfit = FP.filter_brd()
                #re_count = re_count + 1

    def run_pod_float(self):
        FP=filter_pod(self.t,self.log_dir,self.obs_dir,self.work_dir)

        self.run_great(self.cmd.cmd_preedit(),"preedit")
        self.run_great(self.cmd.cmd_oi(),"oi")
        self.run_great(self.cmd.cmd_orbfit(),"orbfit")
        self.edit_pod()
        '''quality control for orbfit'''
        self.quality_control(FP,'brd')
        self.run_great(self.cmd.cmd_oi(),"oi")
        self.backup_applog()

        self.run_great(self.cmd.cmd_pod(),"podlsq (the first loop)")
        '''quality control for res'''
        self.quality_control(FP,'res')
        self.run_great(self.cmd.cmd_editres_1(),"editres (the first loop)")
        self.run_great(self.cmd.cmd_oi(),"oi (the first loop)")
        if self.pod_type == 'tool':
            self.run_great(self.cmd.cmd_orbdif(),"orbdif")
        self.backup_applog(1)
        #FP.delete_bad_sat(1)
        
        self.run_great(self.cmd.cmd_pod_1(),"podlsq (the second loop)")
        #FP.filter_res(2)
        self.run_great(self.cmd.cmd_editres_2(),"editres (the second loop)")
        self.run_great(self.cmd.cmd_oi(),"oi(the second loop)")
        if self.pod_type == 'tool':
            self.run_great(self.cmd.cmd_orbdif(),"orbdif")
        self.backup_applog(2)
        #FP.delete_bad_sat(2)
        
        self.run_great(self.cmd.cmd_pod_1(),"podlsq (the third loop)")
        #FP.filter_res(3)
        self.run_great(self.cmd.cmd_oi(),"oi (the third loop)")
        if self.pod_type == 'tool':
            self.run_great(self.cmd.cmd_orbdif(),"orbdif")
        self.backup_applog(3)
        #FP.delete_bad_sat(3)
        
    def run_pod_fix(self):
        self.run_pod_float()

        self.run_great(self.cmd.cmd_ambfix(),"ambfix")
        self.run_great(self.cmd.cmd_pod_fix(),"podlsq_fix")
        self.run_great(self.cmd.cmd_oi(),"oi")

        self.run_great(self.cmd.cmd_orbsp3(),"orb2sp3")
        if 'E' in self.satsys or 'C' in self.satsys:
            self.run_great(self.cmd.cmd_slr(),"slr")
        if self.pod_type == 'tool':
            self.dif_orb(4)
        self.backup_applog(4)
        '''generate clk file'''
        self.run_great(self.cmd.cmd_pcelsq(),"pcelsq")
        os.system('mv clk-lsq.log INFO')
        copyfile(f"clk_{self.t.year():04}{self.t.doy():03}",f"{self.pdu_dir}/GRT0MGXRAP_{self.t.year():04}{self.t.doy():03}0000_01D_05M_CLK.CLK")
        if self.pod_type == 'tool':
            self.dif_clk()

    def clear_work_data(self,removeall=False):
        if removeall:
            os.system(f"rm -rf {self.work_dir}/* ")
            logger.info("Clear the work_dir......")
            return

    def backup_applog(self,loop=0):
        backup_dir=self.work_dir+'/backup'       
        if not os.path.exists(backup_dir):
            os.makedirs(backup_dir)

        logfile_dir=self.work_dir+'/INFO'
        if not os.path.exists(logfile_dir):
            os.makedirs(logfile_dir)

        applogFiles=['great_preedit.app_log','great_oi.app_log','great_orbfit.app_log','great_orbdif.app_log',
        'great_podlsq.app_log','great_editres.app_log','great_ambfixDd.app_log','great_orbsp3.app_log','slr.log','clk-lsq.log']
        if loop==0:
            os.system(f"mv {applogFiles[0]} {logfile_dir}")
            os.system(f"mv {applogFiles[1]} {logfile_dir}")
            os.system(f"mv {applogFiles[2]} {logfile_dir}")
        else:
            os.system(f"mv {applogFiles[1]} {logfile_dir}/{applogFiles[1]}{loop}")
            os.system(f"mv {applogFiles[3]} {logfile_dir}/{applogFiles[3]}{loop}")
            os.system(f"mv {applogFiles[4]} {logfile_dir}/{applogFiles[4]}{loop}")
            os.system(f"mv {applogFiles[5]} {logfile_dir}/{applogFiles[5]}{loop}")
            if loop == 4:
                os.system(f"mv {applogFiles[6]} {logfile_dir}")
                os.system(f"mv {applogFiles[7]} {logfile_dir}")
                os.system(f"mv {applogFiles[8]} {logfile_dir}")
        
        '''copy processing files to backup dir'''
        copyfile(f'ics_{self.t.year():04}{self.t.doy():03}',f'{backup_dir}/ics_{loop}')
        copyfile(f'orb_{self.t.year():04}{self.t.doy():03}',f'{backup_dir}/orb_{loop}')
        copyfile(f'clk_{self.t.year():04}{self.t.doy():03}',f'{backup_dir}/clk_{loop}')
        copyfile(f'rec_{self.t.year():04}{self.t.doy():03}',f'{backup_dir}/rec_{loop}')
        copyfile('orbdif',f'{backup_dir}/orbdif_{loop}')
        copyfile(f'recover',f'{backup_dir}/recover_{loop}')
        if loop == 3:
            copyfile(f'orb_{self.t.year():04}{self.t.doy():03}',f'{backup_dir}/orb_float')
            copyfile('orbdif',f'{backup_dir}/orbdif_float')
        elif loop == 4:
            copyfile(f'orb_{self.t.year():04}{self.t.doy():03}',f'{backup_dir}/orb_fix')
            copyfile(f"slr_{self.t.year():04}{self.t.doy():03}",f"{backup_dir}/slr_{self.t.year():04}{self.t.doy():03}")
            copyfile(f"GRT0MGXRAP_{self.t.year():04}{self.t.doy():03}0000_01D_05M_ORB.SP3",f"{backup_dir}/GRT0MGXRAP_{self.t.year():04}{self.t.doy():03}0000_01D_05M_ORB.SP3")
            '''copy slr and sp3 to pdu_dir'''
            copyfile(f"{backup_dir}/slr_{self.t.year():04}{self.t.doy():03}",f"{self.pdu_dir}/slr_{self.t.year():04}{self.t.doy():03}")
            copyfile(f"{backup_dir}/GRT0MGXRAP_{self.t.year():04}{self.t.doy():03}0000_01D_05M_ORB.SP3",f"{self.pdu_dir}/GRT0MGXRAP_{self.t.year():04}{self.t.doy():03}0000_01D_05M_ORB.SP3")

    def dif_orb(self,loop):
        backup_dir=self.work_dir+'/backup'       
        if not os.path.exists(backup_dir):
            os.makedirs(backup_dir)

        '''edit orbdif.xml'''
        if loop == 4:
            for sp3_ac in self.ac:
                t_pre=self.t-1
                t_post=self.t+1
                tree = et.parse('orbdif.xml')
                root = tree.getroot()
                inputs = root.find('inputs')
                sp3 = inputs.find('sp3')
                sp3.text = '\n'
                sp3.text+= f"{self.gnss_files['sp3_pre'].save_dir[0]}/{sp3_ac}{t_pre.gwk()}{t_pre.gwkd()}.sp3\n"
                sp3.text+= f"{self.gnss_files['sp3'].save_dir[0]}/{sp3_ac}{self.t.gwk()}{self.t.gwkd()}.sp3\n"
                sp3.text+= f"{self.gnss_files['sp3_post1'].save_dir[0]}/{sp3_ac}{t_post.gwk()}{t_post.gwkd()}.sp3"
                outputs = root.find('outputs')
                orbdif = outputs.find('orbdif')
                orbdif.text = f"orbdif_{sp3_ac}"
                tree.write('orbdif.xml')
                
                self.run_great(self.cmd.cmd_orbdif(),f"orbdif of {sp3_ac}")
                copyfile(f'orbdif_{sp3_ac}',f'{backup_dir}/orbdif_{sp3_ac}')
                '''copy orbdif to pdu_dir'''
                copyfile(f"{backup_dir}/orbdif_{sp3_ac}",f"{self.pdu_dir}/orbdif_{sp3_ac}")

    def edit_pod(self):
        strr=''
        with open('preedit.xml','r') as foo:
            for line in foo.readlines():
                if 'rec id' in line:
                    strr+=f"{line.strip()}\n"

        fname=['pod.xml','pod_1.xml','pod_fix.xml']
        for f in fname:
            tree = et.parse(f)
            root = tree.getroot()
            receiver=root.find('receiver')
            receiver.text=' \n'
            receiver.text+=strr
            tree.write(f)
            os.system(f"sed -i 's#&gt;#>#g' {f} ")
            os.system(f"sed -i 's#&lt;#<#g' {f} ")
            logger.info(f"Add receiver info to {f} finished!")
        self.edit_antenna('pce.xml')

    def edit_antenna(self,fname):
        '''get antenna and receiver info from IGS_network file'''
        site2 = read_sitelist(self.sys_dir+'/site_list')
        site = []
        for ss in site2:
            site.append(ss.upper())

        ant = []
        rec = []
        ant_info = []
        sites = []
        with open(self.sys_dir+'/IGS_network') as f:
            lines = f.readlines()
            for line in lines:
                if line.strip()[0:4] in site:
                    sites.append(line.strip()[0:4])
                    info = (line.strip()).split(' ')
                    if len(info) == 6: 
                        rec.append(f"{info[1]} {info[2]} {info[3]}")
                        ant_info.append(f'ant="{info[4]:<16}{info[5]}" rec="{info[1]} {info[2]} {info[3]}"')
                        ant.append(f"{info[4]}      info{5}")
                    if len(info) == 5:
                        rec.append(f"{info[1]} {info[2]}")
                        ant.append(f"{info[3]}      {info[4]}")
                        ant_info.append(f'ant="{info[3]:<16}{info[4]}" rec="{info[1]} {info[2]}"')

        '''get receiver info from preedit.xml'''
        strr = ''
        with open('preedit.xml','r') as foo:
            for line in foo.readlines():
                if 'rec id' in line:
                    strr+=f"{line.strip()}\n"
        f = open('igs_xyz','w+')
        f.write(strr)

        res = []
        with open('igs_xyz') as f:
            lines = f.readlines()
            for line in lines:
                if line.strip()[9:13] in sites:
                    res.append(f"{line.strip()[:-3]} {ant_info[sites.index(line.strip()[9:13])]}/>")
                else:
                    res.append(f'{line.strip()[:-3]} ant="UNKNOWN" rec="UNKNOWN"/>')
        receiver_info = ''
        for rr in res:
            receiver_info+=rr+'\n'

        '''write to pce.xml'''
        tree = et.parse(fname)
        root = tree.getroot()
        receiver = root.find('receiver')
        receiver.text = '\n' + receiver_info
        tree.write('pce.xml')        
        os.system(f"sed -i 's#&gt;#>#g' {fname}")
        os.system(f"sed -i 's#&lt;#<#g' {fname}")
        os.remove('igs_xyz')
        logger.info(f"Add receiver info to {fname} finished!")

    def edit_pce(self,fname):
        if not os.path.exists(fname):
            logger.error(f"Don't give {fname}")
            exit(1)
        
        tree = et.parse(fname)
        root = tree.getroot()
        gnss_t=self.t+self.time_length-1

        gen = root.find('gen')
        beg = gen.find('beg')
        beg.text = f'{self.t.year()}-{self.t.month():02}-{self.t.day():02} 00:00:00'
        end = gen.find('end')
        end.text = f'{gnss_t.year()}-{gnss_t.month():02}-{gnss_t.day():02} 23:55:00'
        sys = gen.find('sys')
        sys.text=' '
        for i in range(0,len(self.syslist)):
            sys.text+=self.syslist[i]+' '

        obsFiles = [f for f in os.listdir(self.obs_dir) if os.path.splitext(f)[1]==f'.{self.t.str_yr()}o']
        sites=[]
        for f in obsFiles:
            sites.append(f[0:4].upper())
        rec=gen.find('rec')
        rec.text='\n'
        for i,site in enumerate(sites):
            rec.text+=site+" "
            if (i+1)%15==0:
                rec.text+='\n'
        
        inputs = root.find('inputs')
        dcb=inputs.find('biabern')
        dcb.text=' '
        if os.path.exists(self.gnss_files['dcb'].src_files[0]) and os.path.exists(self.gnss_files['dcb'].src_files[1]) and os.path.exists(self.gnss_files['dcb'].src_files[2]):
            dcb.text = f"\n{self.gnss_files['dcb'].src_files[0]}\n{self.gnss_files['dcb'].src_files[1]}\n{self.gnss_files['dcb'].src_files[2]}\n"
        else:
            dcb.text = f"\n{self.gnss_files['dcb_pre'].src_files[0]}\n{self.gnss_files['dcb_pre'].src_files[1]}\n{self.gnss_files['dcb_pre'].src_files[2]}\n"
        rno=inputs.find('rinexo')
        rno.text='\n'
        for i in range(len(obsFiles)):
            rno.text+=f'{self.obs_dir}/{obsFiles[i]}\n'
        rnn=inputs.find('rinexn')
        rnn.text = '\n'
        if self.pod_type=="tool":
            if self.time_length==1:
                rnn.text+= self.gnss_files['nav_pre'].src_files[2]+'\n'
                rnn.text+= self.gnss_files['nav'].src_files[2]+'\n'
                rnn.text+= self.gnss_files['nav_post1'].src_files[2]
            else:
                rnn.text+= self.gnss_files['nav_pre'].src_files[2]+'\n'
                rnn.text+= self.gnss_files['nav'].src_files[2]+'\n'
                rnn.text+= self.gnss_files['nav_post1'].src_files[2]+'\n'
                rnn.text+= self.gnss_files['nav_post2'].src_files[2]+'\n'
                rnn.text+= self.gnss_files['nav_post3'].src_files[2]
        else:
            rnn.text+= self.gnss_files['nav_pre'].src_files[2]+'\n'
            rnn.text+= self.gnss_files['nav'].src_files[2]+'\n'
        sp3=inputs.find('sp3')
        sp3.text = '\n'
        if self.pod_type=="tool":
            if self.time_length==1:
                sp3.text+= f" {self.pdu_dir[:-8]}/{(self.t-1).year():04}{(self.t-1).doy():03}/GRT0MGXRAP_{(self.t-1).year():04}{(self.t-1).doy():03}0000_01D_05M_ORB.SP3\n"
                sp3.text+= f" GRT0MGXRAP_{self.t.year():04}{self.t.doy():03}0000_01D_05M_ORB.SP3\n" 
                sp3.text+= f" {self.pdu_dir[:-8]}/{(self.t+1).year():04}{(self.t+1).doy():03}/GRT0MGXRAP_{(self.t+1).year():04}{(self.t+1).doy():03}0000_01D_05M_ORB.SP3 "
        else:
            sp3.text+= f" {self.pdu_dir[:-8]}/{(self.t-1).year():04}{(self.t-1).doy():03}/GRT0MGXRAP_{(self.t-1).year():04}{(self.t-1).doy():03}0000_01D_05M_ORB.SP3\n"
            sp3.text+= f" GRT0MGXRAP_{self.t.year():04}{self.t.doy():03}0000_01D_05M_ORB.SP3 "
        blq=inputs.find('blq')
        blq.text="oceanload"
        erp=inputs.find('poleut1')
        erp.text="poleut1"
        sat_par=inputs.find('satpars')
        sat_par.text="sat_parameters_new"
        jpl=inputs.find('de')
        jpl.text="jpleph_de405_win"
        atx=inputs.find('atx')
        atx.text="igs_absolute_14.atx"
        snx=inputs.find('sinex')
        if os.path.exists(self.gnss_files['snx'].src_files[0]):
            snx.text=f" {self.gnss_files['snx'].src_files[0]} "
        else:
            snx.text= f" {self.gnss_files['snx_pre'].src_files[0]} "

        tree.write(fname)
        '''change reference clk to YEL2 when there is no obs and log for ALGO'''
        ref_clk = 'YEL2'
        #if not os.path.exists(f'ALGO{self.t.doy():03}0.{self.t.str_yr()}o') or not os.path.exists(f'ALGO{self.t.doy():03}0.{self.t.str_yr()}o.log'):
        #    ref_str = 'ref_clk="ALGO"'
        #    os.system(f"sed -i 's#ALGO#ref_clk="YEL2"#' ")
        logger.info(f"Edit {fname} has finished!")

    def edit_clkdif(self,fname):
        if not os.path.exists(fname):
            logger.error(f"Don't give {fname}")
            exit(1)
        
        tree = et.parse(fname)
        root = tree.getroot()
        gnss_t=self.t+self.time_length-1

        gen = root.find('gen')
        beg = gen.find('beg')
        beg.text = f'{self.t.year()}-{self.t.month():02}-{self.t.day():02} 00:00:00'
        end = gen.find('end')
        end.text = f'{gnss_t.year()}-{gnss_t.month():02}-{gnss_t.day():02} 23:55:00'
        sys = gen.find('sys')
        sys.text=' '
        for i in range(0,len(self.syslist)):
            sys.text+=self.syslist[i]+' '

        inputs = root.find('inputs')
        clk_inp = inputs.find('rinexc_prd')    
        clk_inp.text = f" clk_{self.t.year():04}{self.t.doy():03} "
        clk_ref = inputs.find('rinexc_ref')    
        clk_ref.text = self.gnss_files['clk'].save_dir[0]+'/'+self.gnss_files['clk'].src_files[0]

        tree.write(fname)
        logger.info(f"Edit {fname} has finished!")        

    def dif_clk(self):
        '''clkdif to get the precision'''
        self.run_great(self.cmd.cmd_clkdif(),"clkdif")
        os.system('mv great_clkdif.app_log INFO')
        '''copy clkdif to pdu_dir'''
        copyfile(f"clkdif_{self.t.year():04}{self.t.doy():03}",f"{self.pdu_dir}/clkdif_{self.t.year():04}{self.t.doy():03}")
        
if __name__ == "__main__":
    pass