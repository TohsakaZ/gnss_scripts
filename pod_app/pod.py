#-*- coding-f:utf-8 -*-

import os
import logging
import time
from utils.config import data_config
from utils.gnss_time import gnss_time
import configparser #读取ini配置文件
import xml.etree.ElementTree as et #读取xml文件
from utils.file_operation import read_sitelist,read_snxfile,copyfile,movefile,uncompressfile
from utils.gnss_file import dcb_file,snx_file,slr_file,sp3_file,nav_file,obs_file
from utils.merge_3d import merge_3d_nav,merge_3d_obs

logging.basicConfig(level=logging.INFO)

#get config_info from pod_config.ini
def read_config(config_file):
    if not os.path.exists(config_file):
        logging.error("Don't give " + config_file)
        exit(1)
    dir={'sys':'','log':'','bin_great':'','project':''}
    info={'satsys':'','time_length':'','AC':'','amb':''}

    conf=configparser.ConfigParser()
    conf.read(config_file)
    sys=conf.get("project","sys")
    dir['sys']=sys
    bin_great=conf.get("project","bin_great")
    dir['bin_great']=bin_great
    project=conf.get("project","project")
    dir['project']=project
    if not os.path.exists(dir['project']):
        os.mkdir(dir['project'])

    log=conf.get("data","log_dir")
    dir['log']=log

    time_length=int(conf.get("start","time_length"))
    info['time_length']=time_length
    satsys=conf.get("start","satsys")
    info['satsys']=satsys
    AC=conf.get("start","AC")
    info['AC']=AC
    amb=conf.get("start","ambmode")
    info['amb']=amb

    return dir,info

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
        self.dcb_dir = config.dcb_dir(self.t)
        self.snx_dir = config.snx_dir(self.t)
        self.obs_dir = config.obs_dir(self.t)
        self.sp3_dir = config.sp3_dir(self.t)
        self.slr_dir = f"{config.slr_dir()}/{self.t.month()}"
        self.obs_3d_dir = f'{self.obs_dir[:-8]}3d/{self.t.year():04}/{self.t.doy():03}'

        #project
        self.work_dir = f"{dir['project']}/{self.t.year():04}{self.t.doy():03}"
        self.sys_dir = dir['sys']
        self.bin_dir = dir['bin_great']
        self.log_dir =f"{dir['log']}/{self.t.year():04}/{self.t.doy():03}"

        #other information
        self.satsys = info['satsys']
        self.time_length = info['time_length']
        self.ac = info['AC']
        self.amb_mode=info['amb']
        self.syschar,self.syslist=sat_sys(self.satsys)
        self.site_list=read_sitelist(self.sys_dir+'/site_list')

        self.gnss_files={"dcb":"",
                         #"dcb_premon":"",
                         "nav":"",
                         "nav_pre":"",
                         "nav_post1":"",
                         "nav_post2":"",
                         "nav_post3":"",
                         "snx":"",
                         #"snx_premon":"",
                         "sp3":"",
                         "sp3_pre":"",
                         "sp3_post1":"",
                         "sp3_post2":"",
                         "sp3_post3":"",
                         "obs":"",
                         "slr":""}

    #all files needed
    def get_all_file(self):
        time_preday = self.t - 1
        time_post1day = self.t + 1
        time_post2day = self.t + 2
        time_post3day = self.t + 3
        time_premon = self.t - 31
        if self.syschar=='G':
            sp3_ac='igs'
        else:
            sp3_ac='gbm'
        sp3_ac='gbm'
        self.gnss_files = {
            "dcb": dcb_file(time_premon, self.config),
            #"dcb": dcb_file(self.t, self.config),
            "nav": nav_file(self.t,self.config),
            "nav_pre":nav_file(time_preday,self.config),
            "nav_post1":nav_file(time_post1day,self.config),
            "nav_post2":nav_file(time_post2day,self.config),
            "nav_post3":nav_file(time_post3day,self.config),
            "snx": snx_file(time_premon, self.config),
            #"snx": snx_file(self.t, self.config),
            "sp3": sp3_file(self.t,self.config,sp3_ac,self.time_length),
            "sp3_pre": sp3_file(time_preday,self.config,sp3_ac,self.time_length),
            "sp3_post1": sp3_file(time_post1day,self.config,sp3_ac,self.time_length),
            "sp3_post2": sp3_file(time_post2day,self.config,sp3_ac,self.time_length),
            "sp3_post3": sp3_file(time_post3day,self.config,sp3_ac,self.time_length),
            "obs":obs_file(self.t,self.site_list,self.config,self.time_length),
            "slr":slr_file(self.t,self.config)}

    def copy_sys_file(self):
        sysFiles = [f for f in os.listdir(self.sys_dir)]
        for f in sysFiles:
            copyfile(self.sys_dir + '/' + f, f, True)
        logging.info("copy system files has finished")

    def copy_snx_file(self):
        copyfile(self.gnss_files['snx'].save_dir[0]+'/'+self.gnss_files['snx'].src_files[0],self.gnss_files['snx'].src_files[0])
        logging.info("copy snx files has finished")

    def copy_dcb_file(self):
        for i in range(0,3):
            copyfile(self.gnss_files['dcb'].save_dir[0]+'/'+self.gnss_files['dcb'].src_files[i],self.gnss_files['dcb'].src_files[i])
        logging.info("copy dcb files has finished")

    def copy_sp3_file(self):
        if self.pod_type=="daily":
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
        logging.info("copy sp3 files has finished")

    def copy_nav_file(self):
        if self.pod_type=="daily":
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
        logging.info("copy nav files has finished")

    def copy_obs_file(self):
        #class beg_time:
        #    year=self.t.year()
        #    doy=self.t.doy()
        #    yr=self.t.str_yr()
        obs_Dir=f'{self.work_dir}/{self.t.doy():03}'
        if not os.path.exists(obs_Dir):
            os.makedirs(obs_Dir)
        if self.time_length==1:
            obsFiles = [f for f in os.listdir(self.obs_dir)]
        else:
            #merge_3d_obs(beg_time,self.site_list,self.obs_dir,self.obs_3d_dir)
            obsFiles = [f for f in os.listdir(self.obs_3d_dir)]
        for f in obsFiles:
            if self.time_length==1:
                if os.path.splitext(f)[1]==f'.{self.t.str_yr()}o':
                    copyfile(self.obs_dir + '/' + f, obs_Dir+'/'+f)
            else:
                if os.path.splitext(f)[1]==f'.{self.t.str_yr()}o':
                    copyfile(self.obs_3d_dir + '/' + f, obs_Dir+'/'+f)

        #self.gnss_files['obs'].init_filename(self.config)
        #self.gnss_files['obs'].get_download_list(self.t)
        #for i in range(len(self.gnss_files['obs'].src_files)):
         #   temp.append(f'{self.site_list[i]}{self.t.doy():03}0.{self.t.str_yr():02}o')
          #  #copyfile(self.gnss_files['obs'].save_dir[0]+'/'+temp[i],temp[i])
        #self.gnss_files['obs'].copy2dstdir(self.work_dir+f'/{self.t.doy():03}')
        logging.info("copy obs files has finished")

    def copy_log_file(self):
        logdir=self.work_dir+'/log'
        log_tbdir=self.work_dir+'/log_tb'
        if not os.path.exists(logdir):
            os.makedirs(logdir)
        if not os.path.exists(log_tbdir):
            os.makedirs(log_tbdir)
        if not os.path.exists(self.log_dir):
            logging.error("Don't give " + self.log_dir)
            exit(1)
        logFiles = [f for f in os.listdir(self.log_dir)]
        for f in logFiles:
            if os.path.splitext(f)[1]=='.log':
                copyfile(self.log_dir + '/' + f, logdir+'/'+f)
                copyfile(self.log_dir + '/' + f, log_tbdir+'/'+f)
        logging.info("copy log files has finished")

    def copy_slr_file(self):
        slr_File=[]
        for i in range(len(self.syslist)):
                if self.syslist[i] =='GAL':
                    for j in range(26):
                        slr_File.append(self.gnss_files['slr'].src_files[j])
                elif self.syslist[i]=='BDS':
                    for k in range(34,39):
                        slr_File.append(self.gnss_files['slr'].src_files[k])           
        for m in range(len(slr_File)):
            copyfile(self.slr_dir+'/'+slr_File[m],slr_File[m])
        logging.info("copy slr files has finished")

    def prepare_data(self):
        self.get_all_file()
        self.copy_sys_file()
        self.copy_dcb_file()
        self.copy_nav_file()
        self.copy_snx_file()
        self.copy_obs_file()
        self.copy_log_file()
        #self.copy_slr_file()
        #self.copy_sp3_file()
        logging.info("prepare data has finished")

    def edit_xml(self,fname):
        if not os.path.exists(fname):
            logging.error("Don't give " + fname)
            exit(1)
        self.get_all_file()
        tree = et.parse(fname)
        root = tree.getroot()
        gnss_t=self.t+self.time_length-1
        if fname!="editres_1.xml" and fname!="editres_2.xml" and fname!="gnut-slr.xml":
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
            inputs=root.find('inputs')
            rinexn=inputs.find('rinexn')
            rinexn.text='\n'
            if self.pod_type=="daily":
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
            if self.pod_type=="daily":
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
            obs_Dir=f'{self.work_dir}/{self.t.doy():03}'
            obsFiles = [f for f in os.listdir(obs_Dir)]
            sites=[]
            for f in obsFiles:
                if os.path.splitext(f)[1]==f'.{self.t.str_yr()}o':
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
                rinexo.text+=f'{self.work_dir}/{self.t.doy():03}/{obsFiles[i]}\n'
                
            dcb = inputs.find('biabern')
            dcb.text = f"\n{self.gnss_files['dcb'].src_files[0]}\n{self.gnss_files['dcb'].src_files[1]}\n{self.gnss_files['dcb'].src_files[2]}\n"
            sinex=inputs.find('sinex')
            sinex.text='\n'+self.gnss_files['snx'].src_files[0]+'\n'

            outputs=root.find('outputs')
            ambcon = outputs.find('ambcon')
            ambcon.text=f'\nambcon_{self.t.year():04}{self.t.doy():03}\n'

        elif fname=="pod.xml" or fname=="pod_1.xml" or fname=="pod_fix.xml":
            obs_Dir=f'{self.work_dir}/{self.t.doy():03}'
            obsFiles = [f for f in os.listdir(obs_Dir)]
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
                rinexo.text+=f'{self.work_dir}/{self.t.doy():03}/{obsFiles[i]}\n'

            if fname=="pod.xml":
                rinexn=inputs.find('rinexn')
                rinexn.text='\n'
                if self.pod_type=="daily":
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
            else:
                rinexc=inputs.find('rinexc')
                rinexc.text='\n'
                rinexc.text=f'\nclk_{self.t.year():04}{self.t.doy():03}\nrec_{self.t.year():04}{self.t.doy():03}\n'

            ics=inputs.find('ics')
            ics.text=f'\nics_{self.t.year():04}{self.t.doy():03}\n'
            sinex=inputs.find('sinex')
            sinex.text='\n'+self.gnss_files['snx'].src_files[0]+'\n'
            dcb = inputs.find('biabern')
            dcb.text = f"\n{self.gnss_files['dcb'].src_files[0]}\n{self.gnss_files['dcb'].src_files[1]}\n{self.gnss_files['dcb'].src_files[2]}\n"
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
            if self.pod_type=="daily":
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


        if fname=="editres_1.xml" or fname=="editres_2.xml":
            inputs=root.find('inputs')
            ambflag=inputs.find('ambflag')
            ambflag.text='\n'
            logFiles = [f for f in os.listdir(self.work_dir+'/log')]
            for f in logFiles:
                ambflag.text+='./log_tb/'+f+'\n'

        if fname=="gnut-slr.xml":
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

            slr_File = [f for f in os.listdir(self.slr_dir)]
            for f in slr_File:
                if os.path.splitext(f)[1]=='.npt':
                    npt.text+=f+'\n'

            orb=inputs.find('orb')
            orb.text=f" orb_{self.t.year():04}{self.t.doy():03} "

        tree.write(fname)

        logging.info("edit" +fname+" has finished")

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
        #self.edit_xml("gnut-slr.xml")
        #self.edit_xml("orbdif.xml")
        logging.info("edit all xml files has finished")

    def run_great(self,cmd,fname):
        great_time_beg=time.time()
        result = os.system(cmd)
        print(result)
        if result == 0:
            logging.info(f'run {fname} is OK!')
        else:
            logging.error(f'run {fname} is failed!')
            exit(1)
        great_time_end=time.time()
        great_dur=great_time_end-great_time_beg
        print ("Running ",fname," has used ",great_dur,"s")

    def run_pod_float(self):
        self.run_great(self.cmd.cmd_preedit(),"preedit")
        self.run_great(self.cmd.cmd_oi(),"oi")
        self.run_great(self.cmd.cmd_orbfit(),"orbfit")

        self.run_great(self.cmd.cmd_oi(),"oi(the first loop)")
        self.run_great(self.cmd.cmd_pod(),"podlsq (the first loop)")
        self.back_up_file(1)
        self.run_great(self.cmd.cmd_editres_1(),"editres(the first loop)")
        
        self.run_great(self.cmd.cmd_oi(),"oi(the second loop)")
        self.run_great(self.cmd.cmd_pod_1(),"podlsq (the second loop)")
        self.back_up_file(2)
        self.run_great(self.cmd.cmd_editres_2(),"editres (the second loop)")
        
        self.run_great(self.cmd.cmd_oi(),"oi (the third loop)")
        self.run_great(self.cmd.cmd_pod_1(),"podlsq (the third loop)")

        self.run_great(self.cmd.cmd_oi(),"oi")
        self.dif_orb()
        #self.run_great(self.cmd.cmd_orbdif(),"orbdif")
        self.back_up_file(3)

    def run_pod_fix(self):
        self.run_pod_float()

        self.run_great(self.cmd.cmd_ambfix(),"ambfix")
        self.run_great(self.cmd.cmd_pod_fix(),"podlsq_fix")
        self.run_great(self.cmd.cmd_oi(),"oi")
        self.dif_orb()
        #self.run_great(self.cmd.cmd_orbdif(),"orbdif")
        self.back_up_file(4)

    def run_slr(self):
        pass

    def clear_data(self,path):
        if os.path.exists(path):
            backup_files = [f for f in os.listdir(path)]
            for f in backup_files:
                os.remove(path + '/'+f )

    def clear_work_data(self,removeall=False):
        if removeall:
            os.system(f"rm -rf {self.work_dir}/* ")
            logging.info("clear the work_dir")
            return

    def back_up_file(self,loop):
        backup_dir=self.work_dir+'/backup'
        if not os.path.exists(backup_dir):
            os.makedirs(backup_dir)
        ics_backup=[]
        clk_backup=[]
        rec_backup=[]
        orb_backup=[]
        recover_backup=[]
        orbdif_backup=[]
        ics_backup.append(f'ics_{self.t.year():04}{self.t.doy():03}')
        clk_backup.append(f'clk_{self.t.year():04}{self.t.doy():03}')
        rec_backup.append(f'rec_{self.t.year():04}{self.t.doy():03}')
        orb_backup.append(f'orb_{self.t.year():04}{self.t.doy():03}')
        recover_backup.append('recover')
        orbdif_backup.append('orbdif')

        copyfile(ics_backup[0],f'{backup_dir}/ics_{loop}')
        copyfile(clk_backup[0],f'{backup_dir}/clk_{loop}')
        copyfile(rec_backup[0],f'{backup_dir}/rec_{loop}')
        copyfile(recover_backup[0],f'{backup_dir}/recover_{loop}')
        if loop == 3:
            copyfile(orb_backup[0],f'{backup_dir}/orb_float')
            copyfile(orbdif_backup[0],f'{backup_dir}/orbdif_float')
        if loop == 4:
            copyfile(orb_backup[0],f'{backup_dir}/orb_fix')
            copyfile(orbdif_backup[0],f'{backup_dir}/orbdif_fix')

    def dif_orb(self):
        sp3=[]
        if self.time_length==1:
            sp3.append(self.gnss_files['sp3_pre'].save_dir[0]+'/'+self.gnss_files['sp3_pre'].src_files[0])
            sp3.append(self.gnss_files['sp3'].save_dir[0]+'/'+self.gnss_files['sp3'].src_files[0])
            sp3.append(self.gnss_files['sp3_post1'].save_dir[0]+'/'+self.gnss_files['sp3_post1'].src_files[0])
            if os.path.exists(sp3[0]) and os.path.exists(sp3[1]) and os.path.exists(sp3[2]):
                self.copy_sp3_file()
                self.edit_xml("orbdif.xml")
                self.run_great(self.cmd.cmd_orbdif(),"orbdif")
                logging.info("Orbdif finished")
            else:
                logging.info("No enough sp3 files, skip the orbdif")
        else:
            sp3.append(self.gnss_files['sp3_pre'].save_dir[0]+'/'+self.gnss_files['sp3_pre'].src_files[0])
            sp3.append(self.gnss_files['sp3'].save_dir[0]+'/'+self.gnss_files['sp3'].src_files[0])
            sp3.append(self.gnss_files['sp3_post1'].save_dir[0]+'/'+self.gnss_files['sp3_post1'].src_files[0])
            sp3.append(self.gnss_files['sp3_post2'].save_dir[0]+'/'+self.gnss_files['sp3_post2'].src_files[0])
            sp3.append(self.gnss_files['sp3_post3'].save_dir[0]+'/'+self.gnss_files['sp3_post3'].src_files[0])
            if os.path.exists(sp3[0]) and os.path.exists(sp3[1]) and os.path.exists(sp3[2]) and os.path.exists(sp3[3]) and os.path.exists(sp3[4]):
                self.copy_sp3_file()
                self.edit_xml("orbdif.xml")
                self.run_great(self.cmd.cmd_orbdif(),"orbdif")
                copyfile('orbdif',f"{self.work_dir}/backup/orbdif_fix")
                logging.info("Orbdif finished")
            else:
                logging.info("No enough sp3 files, skip the orbdif")

    def dif_slr(self):
        pass
    
    def upload_orb(self):
        pass

if __name__ == "__main__":
    pass

