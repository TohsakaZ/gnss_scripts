#-*- coding-f:utf-8 -*-

import os
import time
import logging
import xml.etree.ElementTree as et #读取xml文件
from pod_app.filter import filter_pod
from utils.gnss_time import gnss_time
from ultra_pod_app.ultra_pod_config import igu_config
from ultra_pod_app.command import cmd
from ultra_pod_app.prepare_data import utc_time
from utils.file_operation import read_sitelist,copyfile,removefile
from utils.gnss_file import dcb_file,snx_file,slr_file,sp3_file,nav_file,obs_file

logger = logging.getLogger("main.ultra_pod_process")

def get_satlist(sys):
    syslist = []

    if 'G' in sys:
        syslist.append('GPS')
    if 'R' in sys:
        syslist.append('GLO')
    if 'E' in sys:
        syslist.append('GAL')
    if 'C' in sys:
        syslist.append('BDS')
    return syslist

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

class gnss_igu():
    def __init__(self, *args): 
        try:
            args = [tar for tar in args]
        except Exception as e:
            raise ValueError("Input arugments error!")

        if len(args) == 3:
            self.t=args[0].t
            self.hour=args[0].hour
            self.config=args[1]
            self.satsys=args[2]
            self.cmd=cmd(args[0])
        elif len(args) == 2:
            self.t=args[0].t
            self.hour=args[0].hour
            self.satsys=args[1]
            self.config=igu_config(args[0])
            self.cmd=cmd(args[0])
        else:
            raise ValueError("Wrong input number, input arguments should be 2 or 3!") 

        data,proj,config=self.config.read_config()
        '''data information'''
        self.nav_dir=proj['pro_dir']
        self.obs_dir=f"{proj['pro_dir']}/obs"
        self.log_dir=f"{proj['pro_dir']}/log"
        self.sp3_dir=data['sp3_dir']
        self.snx_dir=data['snx_dir']
        self.slr_dir=data['slr_dir']
        self.dcb_dir=data['dcb_dir']
        '''project information'''
        self.bin_pod=proj['bin_pod']
        self.sys_dir=proj['sys_dir']
        self.aclist=proj['AC']
        self.syslist=get_satlist(self.satsys)
        self.site_list=read_sitelist(f"{self.sys_dir}/site_list")

        self.work_dir=f"{proj['pro_dir']}/{self.satsys}"
        #self.pdu_dir=f"{proj['pdu_dir']}/{self.satsys}"
        self.pdu_dir=proj['pdu_dir']
        if not os.path.exists(self.work_dir):
            os.makedirs(self.work_dir)
        #self.jour_dir = proj['jour_dir']
        #if not os.path.exists(self.jour_dir):
        #    os.makedirs(self.jour_dir)

        self.gnss_files = {
            "dcb": dcb_file(self.t - 32, config),
            "dcb_pre": dcb_file(self.t -40, config),
            "nav": nav_file(self.t,config),
            "nav_pre":nav_file(self.t - 1,config),
            "snx": snx_file(self.t - 32, config),
            "snx_pre": snx_file(self.t - 40, config),
            "sp3":[],
            "sp3_pre":[],
            "obs":obs_file(self.t,self.site_list,config,1),
            "slr":slr_file(self.t,config)}
        for sp3_ac in self.aclist:
            self.gnss_files['sp3'].append(sp3_file(self.t,config,sp3_ac,1))
            self.gnss_files['sp3_pre'].append(sp3_file(self.t-1,config,sp3_ac,1))
        
        #self.end_hour=get_time_nav(f"{self.nav_dir}/{self.gnss_files['nav_pre'].src_files[2]}",self.satsys,self.hour)
        if self.hour == 0:
            self.end_hour = 23
        else:
            self.end_hour = self.hour - 1
        logger.info(f"Process length from {self.hour} to {self.end_hour+1}!")

    def copy_sys_file(self):
        if not os.path.exists(f"{self.work_dir}/xml"):
            os.makedirs(f"{self.work_dir}/xml")
        '''update poleut1 file'''
        #update_main(self.sys_dir,self.bin_pod,self.t.year,'daily')
        sysFiles = [f for f in os.listdir(self.sys_dir+'/xml') if os.path.splitext(self.sys_dir+'/xml/'+f)[1]=='.xml']
        for f in sysFiles:
            copyfile(self.sys_dir + '/xml/' + f, self.work_dir + '/xml/' + f, True)
        #copyfile(f"{self.sys_dir}/xml/gns_pod_{self.t.year():04}{self.t.doy():03}_{self.hour:02}.xml",f"gns_pod_{self.t.year():04}{self.t.doy():03}_{self.hour:02}.xml")
        logger.info("Copy system files has finished!")

    def copy_log_file(self):
        log_tbdir=self.work_dir+'/log_tb'
        if not os.path.exists(log_tbdir):
            os.makedirs(log_tbdir)

        logFiles = [f for f in os.listdir(self.log_dir) if os.path.splitext(f)[1]=='.log']
        for f in logFiles:
            copyfile(self.log_dir + '/' + f, log_tbdir+'/'+f) 
        logger.info("Copy log files has finished!")  

    def copy_slr_file(self):
        slr_File=[]
        if not os.path.exists(f'{self.work_dir}/slr'):
            os.makedirs(f'{self.work_dir}/slr')
        for j in range(26):
            slr_File.append(self.gnss_files['slr'].src_files[j])
        for k in range(34,39):
            slr_File.append(self.gnss_files['slr'].src_files[k])

        #for i in range(len(self.syslist)):
        #        if self.syslist[i] =='GAL':
        #            for j in range(26):
        #                slr_File.append(self.gnss_files['slr'].src_files[j])
        #        elif self.syslist[i]=='BDS':
        #            for k in range(34,39):
        #                slr_File.append(self.gnss_files['slr'].src_files[k])
                   
        for m in range(len(slr_File)):
            copyfile(self.slr_dir+'/'+slr_File[m],f'{self.work_dir}/slr/{slr_File[m]}')
        logger.info("Copy slr files has finished!")

    def copy_file(self):
        self.copy_sys_file()
        self.copy_log_file()
        logger.info("Prepare data has finished!")

    def edit_preedit(self,fname):
        if not os.path.exists(fname):
            logger.error(f"Don't give {fname}")
            exit(1)

        tree = et.parse(fname)
        root = tree.getroot()
        gnss_t=self.t-1
            
        gen = root.find('gen')
        beg = gen.find('beg')
        beg.text = f'{gnss_t.year()}-{gnss_t.month():02}-{gnss_t.day():02} {self.hour:02}:00:00'
        end = gen.find('end')
        if self.hour == 0:
            end.text = f'{gnss_t.year()}-{gnss_t.month():02}-{gnss_t.day():02} 23:55:00'
        else:
            end.text = f'{self.t.year()}-{self.t.month():02}-{self.t.day():02} {(self.hour-1):02}:55:00'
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
        rec.text+='\n'

        inputs=root.find('inputs')
        poleut1=inputs.find('poleut1')
        poleut1.text=f" {self.sys_dir}/poleut1 "
        rinexn=inputs.find('rinexn')
        rinexn.text=f" {self.nav_dir}/{self.gnss_files['nav_pre'].src_files[2]} "
        #rinexn.text=f" {self.nav_dir}/{self.gnss_files['nav'].src_files[2]} "
        snx=inputs.find('snx')
        if os.path.exists(self.gnss_files['snx'].save_dir[0]+'/'+self.gnss_files['snx'].src_files[0]):
            snx.text= f" {self.gnss_files['snx'].save_dir[0]}/{self.gnss_files['snx'].src_files[0]} "
        else:
            snx.text= f" {self.gnss_files['snx_pre'].save_dir[0]}/{self.gnss_files['snx_pre'].src_files[0]} "
        rinexo=inputs.find('rno')
        rinexo.text='\n'
        for i in range(len(obsFiles)):
            rinexo.text+=f'{self.obs_dir}/{obsFiles[i]}\n'
            
        outputs=root.find('outputs')
        ics=outputs.find('ics')
        ics.text=f'  {self.work_dir}/ics_{gnss_t.year():04}{gnss_t.doy():03}  '
        tree.write(fname)
        logger.info(f"Edit {fname} has finished!")

    def edit_oi(self,fname):
        if not os.path.exists(fname):
            logger.error(f"Don't give {fname}")
            exit(1)

        tree = et.parse(fname)
        root = tree.getroot()
        gnss_t=self.t-1

        gen = root.find('gen')
        beg = gen.find('beg')
        beg.text = f'{gnss_t.year()}-{gnss_t.month():02}-{gnss_t.day():02} {self.hour:02}:00:00'
        end = gen.find('end')
        if self.hour == 0:
            end.text = f'{gnss_t.year()}-{gnss_t.month():02}-{gnss_t.day():02} 23:55:00'
        else:
            end.text = f'{self.t.year()}-{self.t.month():02}-{self.t.day():02} {(self.hour-1):02}:55:00'
        sys = gen.find('sys')
        sys.text=' '
        for i in range(0,len(self.syslist)):
            sys.text+=self.syslist[i]+' '

        inputs=root.find('inputs')
        ics=inputs.find('ics')
        ics.text=f' ics_{gnss_t.year():04}{gnss_t.doy():03} '
        jpl=inputs.find('de')
        jpl.text=f" {self.sys_dir}/jpleph_de405_win "
        sat_par=inputs.find('satpars')
        sat_par.text=f" {self.sys_dir}/sat_parameters_new "
        egm=inputs.find('egm')
        egm.text=f" {self.sys_dir}/EGM "
        lep=inputs.find('leapsecond')
        lep.text=f" {self.sys_dir}/leap_seconds "
        otd=inputs.find('oceantide')
        otd.text=f" {self.sys_dir}/ocean_tide "
        blq=inputs.find('blq')
        blq.text=f" {self.sys_dir}/oceanload "
        erp=inputs.find('poleut1')
        erp.text=f" {self.sys_dir}/poleut1 "

        outputs=root.find('outputs')
        orb=outputs.find('orb')
        orb.text=f' orb_{gnss_t.year():04}{gnss_t.doy():03} '
        tree.write(fname)
        logger.info(f"Edit {fname} has finished!")

    def edit_orbfit(self,fname):
        if not os.path.exists(fname):
            logger.error(f"Don't give {fname}")
            exit(1)

        tree = et.parse(fname)
        root = tree.getroot()
        gnss_t=self.t-1

        gen = root.find('gen')
        beg = gen.find('beg')
        beg.text = f'{gnss_t.year()}-{gnss_t.month():02}-{gnss_t.day():02} {self.hour:02}:00:00'
        end = gen.find('end')
        if self.hour == 0:
            end.text = f'{gnss_t.year()}-{gnss_t.month():02}-{gnss_t.day():02} {self.end_hour:02}:55:00'
        else:
            end.text = f'{self.t.year()}-{self.t.month():02}-{self.t.day():02} {self.end_hour:02}:55:00'
        sys = gen.find('sys')
        sys.text=' '
        for i in range(0,len(self.syslist)):
            sys.text+=self.syslist[i]+' '

        inputs=root.find('inputs')
        poleut1=inputs.find('poleut1')
        poleut1.text=f" {self.sys_dir}/poleut1 "
        rinexn=inputs.find('rinexn')
        rinexn.text=f" {self.nav_dir}/{self.gnss_files['nav_pre'].src_files[2]} "
        #rinexn.text+=f" {self.gnss_files['nav'].save_dir[0]}/{self.gnss_files['nav'].src_files[2]}\n"
        
        ics=inputs.find('ics')
        ics.text=f' {self.work_dir}/ics_{gnss_t.year():04}{gnss_t.doy():03} '
        orb=inputs.find('orb')
        orb.text=f' {self.work_dir}/orb_{gnss_t.year():04}{gnss_t.doy():03} '

        outputs=root.find('outputs')
        ics=outputs.find('ics')
        ics.text=f' {self.work_dir}/ics_{gnss_t.year():04}{gnss_t.doy():03} '

        tree.write(fname)
        logger.info(f"Edit {fname} has finished!")

    def edit_orbdif(self,fname):
        if not os.path.exists(fname):
            logger.error(f"Don't give {fname}")
            exit(1)

        tree = et.parse(fname)
        root = tree.getroot()
        gnss_t=self.t-1

        gen = root.find('gen')
        beg = gen.find('beg')
        beg.text = f'{gnss_t.year()}-{gnss_t.month():02}-{gnss_t.day():02} {self.hour:02}:00:00'
        end = gen.find('end')
        if self.hour == 0:
            end.text = f'{gnss_t.year()}-{gnss_t.month():02}-{gnss_t.day():02} 23:55:00'
        else:
            end.text = f'{self.t.year()}-{self.t.month():02}-{self.t.day():02} {(self.hour-1):02}:55:00' 
        sys = gen.find('sys')
        sys.text=' '
        for i in range(0,len(self.syslist)):
            sys.text+=self.syslist[i]+' '

        inputs=root.find('inputs')
        orb=inputs.find('orb')
        orb.text=f' orb_{gnss_t.year():04}{gnss_t.doy():03} '
        sp3=inputs.find('sp3')
        sp3.text='\n'
        sp3.text+=f"{self.gnss_files['sp3_pre'][0].save_dir[0]}/{self.gnss_files['sp3_pre'][0].src_files[0]}\n"
        sp3.text+=f"{self.gnss_files['sp3'][0].save_dir[0]}/{self.gnss_files['sp3'][0].src_files[0]}"
        erp=inputs.find('poleut1')
        erp.text=f" {self.sys_dir}/poleut1 "
        tree.write(fname)
        logger.info(f"Edit {fname} has finished!")        

    def edit_pod(self,fname):
        if not os.path.exists(fname):
            logger.error(f"Don't give {fname}")
            exit(1)

        tree = et.parse(fname)
        root = tree.getroot()
        gnss_t=self.t-1

        gen = root.find('gen')
        beg = gen.find('beg')
        beg.text = f'{gnss_t.year()}-{gnss_t.month():02}-{gnss_t.day():02} {self.hour:02}:00:00'
        end = gen.find('end')
        if self.hour == 0:
            end.text = f'{gnss_t.year()}-{gnss_t.month():02}-{gnss_t.day():02} 23:55:00'
        else:
            end.text = f'{self.t.year()}-{self.t.month():02}-{self.t.day():02} {(self.hour-1):02}:55:00'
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
        rec.text+='\n'
        inputs=root.find('inputs')
        rinexo=inputs.find('rinexo')
        rinexo.text='\n'
        for i in range(len(obsFiles)):
            rinexo.text+=f'{self.obs_dir}/{obsFiles[i]}\n'

        jpl=inputs.find('de')
        jpl.text=f" {self.sys_dir}/jpleph_de405_win "
        sat_par=inputs.find('satpars')
        sat_par.text=f" {self.sys_dir}/sat_parameters_new "
        blq=inputs.find('blq')
        blq.text=f" {self.sys_dir}/oceanload "
        erp=inputs.find('poleut1')
        erp.text=f" {self.sys_dir}/poleut1 "
        atx=inputs.find('atx')
        atx.text=f" {self.sys_dir}/igs_absolute_14.atx "

        if "pod.xml" in fname:
            rinexn=inputs.find('rinexn')
            rinexn.text=f" {self.nav_dir}/{self.gnss_files['nav_pre'].src_files[2]} "
            #rinexn.text+=f"{self.gnss_files['nav'].save_dir[0]}/{self.gnss_files['nav'].src_files[2]}\n"
        if "pod_1.xml" in fname or "pod_fix.xml" in fname:
            rinexc=inputs.find('rinexc')
            rinexc.text='\n'
            rinexc.text=f'\n{self.work_dir}/clk_{gnss_t.year():04}{gnss_t.doy():03}\n{self.work_dir}/rec_{gnss_t.year():04}{gnss_t.doy():03}\n'
        if "pod_fix.xml" in fname:
            ambcon=inputs.find('ambcon')
            ambcon.text=f' {self.work_dir}/ambcon_{gnss_t.year():04}{gnss_t.doy():03} '
        
        ics=inputs.find('ics')
        ics.text=f' {self.work_dir}/ics_{gnss_t.year():04}{gnss_t.doy():03} '

        sinex=inputs.find('sinex')
        if os.path.exists(self.gnss_files['snx'].save_dir[0]+'/'+self.gnss_files['snx'].src_files[0]):
            sinex.text= f" {self.gnss_files['snx'].save_dir[0]}/{self.gnss_files['snx'].src_files[0]} "
        else:
            sinex.text= f" {self.gnss_files['snx_pre'].save_dir[0]}/{self.gnss_files['snx_pre'].src_files[0]} "
        dcb = inputs.find('biabern')
        dcb.text='\n'
        dcbFiles = [f for f in os.listdir(self.gnss_files['dcb'].save_dir[0])]
        if len(dcbFiles) == 3:
            for i in range(3):
                dcb.text+=f"{self.gnss_files['dcb'].save_dir[0]}/{self.gnss_files['dcb'].src_files[i]}\n"
        else:
            for i in range(3):
                dcb.text+=f"{self.gnss_files['dcb_pre'].save_dir[0]}/{self.gnss_files['dcb_pre'].src_files[i]}\n"
        orb=inputs.find('orb')
        orb.text=f' {self.work_dir}/orb_{gnss_t.year():04}{gnss_t.doy():03} '

        outputs=root.find('outputs')
        ics=outputs.find('ics')
        ics.text=f' {self.work_dir}/ics_{gnss_t.year():04}{gnss_t.doy():03} '
        satclk=outputs.find('satclk')
        satclk.text=f' {self.work_dir}/clk_{gnss_t.year():04}{gnss_t.doy():03} '
        recclk=outputs.find('recclk')
        recclk.text=f' {self.work_dir}/rec_{gnss_t.year():04}{gnss_t.doy():03} '
        recover=outputs.find('recover')
        recover.text=f" {self.work_dir}/recover "
        tree.write(fname)
        logger.info(f"Edit {fname} has finished!")

    def edit_ambfix(self,fname):
        if not os.path.exists(fname):
            logger.error(f"Don't give {fname}")
            exit(1)

        gnss_t=self.t-1
        tree = et.parse(fname)
        root = tree.getroot()
        gen = root.find('gen')
        beg = gen.find('beg')
        beg.text = f'{gnss_t.year()}-{gnss_t.month():02}-{gnss_t.day():02} {self.hour:02}:00:00'
        end = gen.find('end')
        if self.hour == 0:
            end.text = f'{gnss_t.year()}-{gnss_t.month():02}-{gnss_t.day():02} 23:55:00'
        else:
            end.text = f'{self.t.year()}-{self.t.month():02}-{self.t.day():02} {(self.hour-1):02}:55:00'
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
        rec.text+='\n'
        inputs=root.find('inputs')
        rinexo=inputs.find('rinexo')
        rinexo.text='\n'
        for i in range(len(obsFiles)):
            rinexo.text+=f'{self.obs_dir}/{obsFiles[i]}\n'
            
        dcb = inputs.find('biabern')
        dcb.text='\n'
        dcbFiles = [f for f in os.listdir(self.gnss_files['dcb'].save_dir[0])]
        if len(dcbFiles) == 3:
            for i in range(3):
                dcb.text+=f"{self.gnss_files['dcb'].save_dir[0]}/{self.gnss_files['dcb'].src_files[i]}\n"
        else:
            for i in range(3):
                dcb.text+=f"{self.gnss_files['dcb_pre'].save_dir[0]}/{self.gnss_files['dcb_pre'].src_files[i]}\n"
        sinex=inputs.find('sinex')
        if os.path.exists(self.gnss_files['snx'].save_dir[0]+'/'+self.gnss_files['snx'].src_files[0]):
            sinex.text= f" {self.gnss_files['snx'].save_dir[0]}/{self.gnss_files['snx'].src_files[0]} "
        else:
            sinex.text= f" {self.gnss_files['snx_pre'].save_dir[0]}/{self.gnss_files['snx_pre'].src_files[0]} "
        blq=inputs.find('blq')
        blq.text=f" {self.sys_dir}/oceanload "
        recover=inputs.find('recover')
        recover.text=f" {self.work_dir}/recover "

        outputs=root.find('outputs')
        ambcon = outputs.find('ambcon')
        ambcon.text=f' {self.work_dir}/ambcon_{gnss_t.year():04}{gnss_t.doy():03} '
        tree.write(fname)
        logger.info(f"Edit {fname} has finished!")

    def edit_slr(self,fname):
        if not os.path.exists(fname):
            logger.error(f"Don't give {fname}")
            exit(1)

        gnss_t=self.t-1
        tree = et.parse(fname)
        root = tree.getroot()
        gen = root.find('gen')
        beg = gen.find('beg')
        beg.text = f'{gnss_t.year()}-{gnss_t.month():02}-{gnss_t.day():02} {self.hour:02}:00:00'
        end = gen.find('end')
        if self.hour == 0:
            end.text = f'{gnss_t.year()}-{gnss_t.month():02}-{gnss_t.day():02} 23:55:00'
        else:
            end.text = f'{self.t.year()}-{self.t.month():02}-{self.t.day():02} {(self.hour-1):02}:55:00'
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
        orb.text=f" orb_{gnss_t.year():04}{gnss_t.doy():03} "
        ics=inputs.find('ics')
        ics.text=f" ics_{gnss_t.year():04}{gnss_t.doy():03} "
        outputs = root.find('outputs')
        result = outputs.find('RESULT')
        result.text = f" slr_{gnss_t.year():04}{gnss_t.doy():03} "
        slrLog = outputs.find('slr')
        slrLog.text = f" great-slr.log "
        tree.write(fname)
        logger.info(f"Edit {fname} has finished!")

    def edit_editres(self,fname):
        if not os.path.exists(fname):
            logger.error(f"Don't give {fname}")
            exit(1)

        tree = et.parse(fname)
        root = tree.getroot()
        inputs=root.find('inputs')
        ambflag=inputs.find('ambflag')
        ambflag.text='\n'
        logFiles = [f for f in os.listdir(self.work_dir+'/log_tb')]
        for f in logFiles:
            ambflag.text+=f"{self.work_dir}/log_tb/{f}\n"
        recover=inputs.find('recover')
        recover.text=f"{self.work_dir}/recover"
        tree.write(fname)
        logger.info(f"Edit {fname} has finished!")

    def edit_orbsp3(self,fname):
        if not os.path.exists(fname):
            logger.error(f"Edit_file orbsp3: Don't give {fname}")
            exit(1)

        tree = et.parse(fname)
        root = tree.getroot()
        gnss_t=self.t-1
        gen = root.find('gen')
        beg = gen.find('beg')
        beg.text = f'{gnss_t.year()}-{gnss_t.month():02}-{gnss_t.day():02} {self.hour:02}:00:00'
        end = gen.find('end')
        if self.hour == 0:
            end.text = f'{gnss_t.year()}-{gnss_t.month():02}-{gnss_t.day():02} 23:55:00'
        else:
            end.text = f'{self.t.year()}-{self.t.month():02}-{self.t.day():02} {(self.hour-1):02}:55:00'
        sys = gen.find('sys')
        sys.text=' '
        for i in range(0,len(self.syslist)):
            sys.text+=self.syslist[i]+' '
        inputs=root.find('inputs')
        orb=inputs.find('orb')
        orb.text=f' orb_{gnss_t.year():04}{gnss_t.doy():03} '
        erp=inputs.find('poleut1')
        erp.text=f" {self.sys_dir}/poleut1 "
        
        outputs=root.find('outputs')
        sp3=outputs.find('sp3')
        sp3.text=f" GRT0MGXRAP_{self.t.year():04}{self.t.doy():03}{self.hour:02}00_01D_05M_ORB.SP3 "
        tree.write(fname)
        logger.info(f"Edit {fname} has finished!")

    def edit_pod_rec(self):
        strr=''
        with open(f'{self.work_dir}/xml/preedit.xml','r') as foo:
            for line in foo.readlines():
                if 'rec id' in line:
                    strr+=f"{line.strip()}\n"

        fname=[f'{self.work_dir}/xml/pod.xml',f'{self.work_dir}/xml/pod_1.xml',f'{self.work_dir}/xml/pod_fix.xml']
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
      
    def edit_all(self):
        self.edit_preedit(f'{self.work_dir}/xml/preedit.xml')
        self.edit_oi(f'{self.work_dir}/xml/oi.xml')
        self.edit_orbfit(f'{self.work_dir}/xml/orbfit.xml')
        self.edit_orbdif(f'{self.work_dir}/xml/orbdif.xml')
        self.edit_pod(f'{self.work_dir}/xml/pod.xml')
        self.edit_pod(f'{self.work_dir}/xml/pod_1.xml')
        self.edit_pod(f'{self.work_dir}/xml/pod_fix.xml')
        self.edit_editres(f'{self.work_dir}/xml/editres_1.xml')
        self.edit_editres(f'{self.work_dir}/xml/editres_2.xml')
        self.edit_ambfix(f'{self.work_dir}/xml/ambfix.xml')
        #self.edit_slr(f'{self.work_dir}/xml/slr.xml')
        self.edit_orbsp3(f'{self.work_dir}/xml/orbsp3.xml')
        logger.info("Edit all xml files finished!")

    def run_great(self,cmd,sys_name):
        great_time_beg=time.time()
        result = os.system(cmd)
        if result == 0:
            logger.info(f'Run {sys_name} is normal end!')
        else:
            logger.error(f'Run {sys_name} is failed!')
            if 'slr' in sys_name or 'orbdif' in sys_name:
                pass
            else:
                exit(1)
        great_time_end=time.time()
        great_dur=great_time_end-great_time_beg
        logger.info (f"Running {sys_name} has used {great_dur}s.")
    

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
            copyfile(f'{self.work_dir}/recover',f'{self.work_dir}/backup/recover_0')
            while res != res_ref:
                logger.info(f"re_process the {re_count} time for quality control!")
                gnss_t = self.t - 1
                copyfile(f'{self.work_dir}/backup/ics_0',f'{self.work_dir}/ics_{gnss_t.year():04}{gnss_t.doy():03}')
                copyfile(f'{self.work_dir}/backup/orb_0',f'{self.work_dir}/orb_{gnss_t.year():04}{gnss_t.doy():03}')
                removefile(f'{self.work_dir}/clk_{gnss_t.year():04}{gnss_t.doy():03}')
                removefile(f'{self.work_dir}/rec_{gnss_t.year():04}{gnss_t.doy():03}')
                removefile(f'{self.work_dir}/recover')

                self.run_great(self.cmd.cmd_pod(f"{self.work_dir}/xml/pod.xml"),"podlsq for quality control")
                res[0],res[1],res[2],res[3],res[4],res[5],res[6],res[7] = FP.filter_res(re_count)
                copyfile('recover',f'backup/recover_qc{re_count}')
                re_count = re_count + 1
            else:
                logger.info("No satellite and station to delete!")
        elif filter_type == 'brd':
            bad_orbfit = FP.filter_brd()
            re_count = 1
            if len(bad_orbfit) != 0:
                self.run_great(self.cmd.cmd_preedit(f"{self.work_dir}/xml/preedit.xml"),"preedit")
                self.run_great(self.cmd.cmd_oi(f"{self.work_dir}/xml/oi.xml"),"oi")
                self.run_great(self.cmd.cmd_orbfit(f"{self.work_dir}/xml/orbfit.xml"),"orbfit")
    
    def run_igu(self):
        FP=filter_pod(self.t-1,self.log_dir,self.obs_dir,self.work_dir,self.hour,self.end_hour)

        self.run_great(self.cmd.cmd_preedit(f"{self.work_dir}/xml/preedit.xml"),"preedit")
        self.run_great(self.cmd.cmd_oi(f"{self.work_dir}/xml/oi.xml"),"oi")
        self.run_great(self.cmd.cmd_orbfit(f"{self.work_dir}/xml/orbfit.xml"),"orbfit")
        self.edit_pod_rec()
        #FP.filter_brd()
        self.quality_control(FP,'brd')
        self.run_great(self.cmd.cmd_oi(f"{self.work_dir}/xml/oi.xml"),"oi")
        self.backup_prodoc(0)
        
        self.run_great(self.cmd.cmd_pod(f"{self.work_dir}/xml/pod.xml"),"podlsq (the first loop)")
        self.quality_control(FP,'res')
        self.run_great(self.cmd.cmd_editres(f"{self.work_dir}/xml/editres_1.xml"),"editres (the first loop)")
        self.run_great(self.cmd.cmd_oi(f"{self.work_dir}/xml/oi.xml"),"oi (the first loop)")
        #self.run_great(self.cmd.cmd_orbdif(f"{self.work_dir}/xml/orbdif.xml"),"orbdif")
        self.backup_prodoc(1)
        #FP.filter_res(1)
        
        self.run_great(self.cmd.cmd_pod_1(f"{self.work_dir}/xml/pod_1.xml"),"podlsq (the second loop)")
        self.run_great(self.cmd.cmd_editres(f"{self.work_dir}/xml/editres_2.xml"),"editres (the second loop)")
        self.run_great(self.cmd.cmd_oi(f"{self.work_dir}/xml/oi.xml"),"oi(the second loop)")
        #self.run_great(self.cmd.cmd_orbdif(f"{self.work_dir}/xml/orbdif.xml"),"orbdif")
        self.backup_prodoc(2)
        #FP.filter_res(2)
        
        self.run_great(self.cmd.cmd_pod_1(f"{self.work_dir}/xml/pod_1.xml"),"podlsq (the third loop)")
        self.run_great(self.cmd.cmd_oi(f"{self.work_dir}/xml/oi.xml"),"oi (the third loop)")
        #self.run_great(self.cmd.cmd_orbdif(f"{self.work_dir}/xml/orbdif.xml"),"orbdif")
        self.backup_prodoc(3)
        #FP.filter_res(3)
        
        self.run_great(self.cmd.cmd_ambfix(f"{self.work_dir}/xml/ambfix.xml"),"ambfix")
        self.run_great(self.cmd.cmd_pod_fix(f"{self.work_dir}/xml/pod_fix.xml"),"podlsq_fix")
        self.run_great(self.cmd.cmd_oi(f"{self.work_dir}/xml/oi.xml"),"oi")
        #self.run_great(self.cmd.cmd_orbdif(f"{self.work_dir}/xml/orbdif.xml"),"orbdif")
        #self.run_great(self.cmd.cmd_orbsp3(f"{self.work_dir}/xml/orbsp3.xml"),"orb2sp3")
        #if 'E' in self.satsys or 'C' in self.satsys:
        #    if self.hour == 0:
        #        self.run_great(self.cmd.cmd_slr(f"{self.work_dir}/xml/slr.xml"),"slr")
        self.backup_prodoc(4)
        
    def overlap(self,loop):
        os.chdir(self.work_dir)

        self.run_great(self.cmd.cmd_orbdif(f"{self.work_dir}/orbdif.xml"),"orbdif")
        copyfile(f"{self.work_dir}/orbdif_{self.aclist[0]}",f"{self.pdu_dir}/orbdif_{self.aclist[0]}")
        
        #if loop == 4:
        #    ### overlap rms (observed)
        #    for i in range(1,len(self.aclist)):
        #        os.system(f"sed -i 's#{self.aclist[i-1]}#{self.aclist[i]}#g' {self.work_dir}/orbdif.xml")
        #        os.system(f"sed -i 's#<orbdif>.*</orbdif>#<orbdif> orbdif_{self.aclist[i]} </orbdif>#' {self.work_dir}/orbdif.xml")
        #        self.run_great(self.cmd.cmd_orbdif(f"{self.work_dir}/orbdif.xml"),f"orbdif of {self.aclist[i]}")
        #        copyfile(f"{self.work_dir}/orbdif_{self.aclist[i]}",f"{self.pdu_dir}/orbdif_{self.aclist[i]}")
        if loop == 4:
            ### overlap rms (predict)
            tree = et.parse('orbdif.xml')
            root = tree.getroot()
            gen = root.find('gen')
            beg = gen.find('beg')
            beg.text = f'{self.t.year()}-{self.t.month():02}-{self.t.day():02} {self.end_hour:02}:00:00'
            end = gen.find('end')
            end.text = f'{self.t.year()}-{self.t.month():02}-{self.t.day():02} {self.end_hour:02}:20:00' 
            outputs = root.find('outputs')
            orbdif = outputs.find('orbdif')
            orbdif.text = 'orbdif_predict'
            self.run_great(self.cmd.cmd_orbdif(f"{self.work_dir}/orbdif.xml"),"orbdif")
            copyfile(f"{self.work_dir}/orbdif_predict",f"{self.pdu_dir}/orbdif_predict")
 
    def backup_prodoc(self,loop):
        logfile_dir=self.work_dir+'/INFO'
        if not os.path.exists(logfile_dir):
            os.makedirs(logfile_dir)
        backup_dir=self.work_dir+'/backup'
        if not os.path.exists(backup_dir):
            os.makedirs(backup_dir)

        applogFiles=['great_preedit.app_log','great_oi.app_log','great_orbfit.app_log','great_orbdif.app_log',
        'great_podlsq.app_log','great_editres.app_log','great_ambfixDd.app_log','orbsp3.log','slr.log']
        if loop==0:
            os.system(f"mv {self.work_dir}/{applogFiles[0]} {logfile_dir}")
            os.system(f"mv {self.work_dir}/{applogFiles[1]} {logfile_dir}")
            os.system(f"mv {self.work_dir}/{applogFiles[2]} {logfile_dir}")
        else:
            os.system(f"mv {self.work_dir}/{applogFiles[1]} {logfile_dir}/{applogFiles[1]}{loop}")
            os.system(f"mv {self.work_dir}/{applogFiles[4]} {logfile_dir}/{applogFiles[4]}{loop}")
            os.system(f"mv {self.work_dir}/{applogFiles[5]} {logfile_dir}/{applogFiles[5]}{loop}")
            if loop == 4:
                os.system(f"mv {self.work_dir}/{applogFiles[6]} {logfile_dir}")
                os.system(f"mv {self.work_dir}/{applogFiles[7]} {logfile_dir}")
                os.system(f"mv {self.work_dir}/{applogFiles[8]} {logfile_dir}")
                os.system(f"mv {self.work_dir}/{applogFiles[3]} {logfile_dir}")
        gnss_t=self.t-1
        copyfile(f'{self.work_dir}/ics_{gnss_t.year():04}{gnss_t.doy():03}',f'{backup_dir}/ics_{loop}')
        copyfile(f'{self.work_dir}/orb_{gnss_t.year():04}{gnss_t.doy():03}',f'{backup_dir}/orb_{loop}')
        copyfile(f'{self.work_dir}/clk_{gnss_t.year():04}{gnss_t.doy():03}',f'{backup_dir}/clk_{loop}')
        copyfile(f'{self.work_dir}/rec_{gnss_t.year():04}{gnss_t.doy():03}',f'{backup_dir}/rec_{loop}')
        copyfile(f'{self.work_dir}/recover',f'{backup_dir}/recover_{loop}')
        if loop == 3:
            copyfile(f'{self.work_dir}/orb_{gnss_t.year():04}{gnss_t.doy():03}',f'{backup_dir}/orb_float')
        elif loop == 4:
            copyfile(f'{self.work_dir}/orb_{gnss_t.year():04}{gnss_t.doy():03}',f'{backup_dir}/orb_fix')

    def generate_pdu(self):
        os.chdir(self.work_dir)
        '''merge three ics file'''
        gnss_t=self.t-1
        inpFile = {f'{self.work_dir}/GC/ics_{gnss_t.year():04}{gnss_t.doy():03}':'C',
        f'{self.work_dir}/GE/ics_{gnss_t.year():04}{gnss_t.doy():03}':'GE',
        f'{self.work_dir}/GR/ics_{gnss_t.year():04}{gnss_t.doy():03}':'R'}
        merge_ics(inpFile,f'{self.work_dir}/ics_{gnss_t.year():04}{gnss_t.doy():03}')

        '''edit oi.xml orbsp3.xml slr.xml'''
        files = ['oi.xml','orbsp3.xml','slr.xml','orbdif.xml']
        for f in files:
            copyfile(f'GC/xml/{f}',f)
            tree = et.parse(f)
            root = tree.getroot()
            gen = root.find('gen')
            sys = gen.find('sys')
            if f == 'slr.xml':
                sys.text = ' GAL BDS '
            else:
                sys.text = ' GPS GAL BDS GLO '
            tree.write(f)

        '''run oi and orb2sp3 and slr'''
        self.run_great(self.cmd.cmd_oi(f"{self.work_dir}/oi.xml"),"oi")
        self.run_great(self.cmd.cmd_orbsp3(f"{self.work_dir}/orbsp3.xml"),"orb2sp3")
        if self.hour == 0:
            self.copy_slr_file()
            self.edit_slr(f'{self.work_dir}/slr.xml')
            self.run_great(self.cmd.cmd_slr(f"{self.work_dir}/slr.xml"),"slr")
        
        '''copy orb and slr products to pdu_dir'''
        self.copy_product()

    def copy_product(self):
        if not os.path.exists(self.pdu_dir):
            os.makedirs(self.pdu_dir)
        gnss_t=self.t-1
        if self.hour == 0:
            copyfile(f"{self.work_dir}/slr_{gnss_t.year():04}{gnss_t.doy():03}",f"{self.pdu_dir}/slr_{gnss_t.year():04}{gnss_t.doy():03}")
        copyfile(f"{self.work_dir}/GRT0MGXRAP_{self.t.year():04}{self.t.doy():03}{self.hour:02}00_01D_05M_ORB.SP3",f"{self.pdu_dir}/GRT0MGXRAP_{self.t.year():04}{self.t.doy():03}{self.hour:02}00_01D_05M_ORB.SP3")

def get_ics_info(inpfile,satsys):
    info = []
    sat =[]
    lines = []
    if not os.path.exists(inpfile):
        print (f'Not exists {inpfile}, skip this file!')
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
