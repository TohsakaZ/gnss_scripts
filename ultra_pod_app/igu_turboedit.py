import os
import time
import logging
import xml.etree.ElementTree as et
import argparse
import concurrent.futures
from concurrent.futures import ThreadPoolExecutor
from utils.run import run
from pod_app.filter import filter_pod
from utils.file_operation import copyfile

logger = logging.getLogger("main.pod_process")

class great_tb():
    def __init__(self,utc,config,cmd): 
        '''
        must input: utc, cmd, config
        '''
        self.config = config
        self.command = cmd
        self.utc = utc

        self.max_thread = 3
        
        self.log_dir = self.config.log_dir(self.utc)
        self.nav_dir = self.config.nav_dir(self.utc)
        self.obs_dir = self.config.obs_dir(self.utc)
        self.sys_dir = self.config.sys_dir()

    def edit_turboedit(self,fname):
        copyfile(f"{self.sys_dir}/xml/turboedit12.xml",fname)
        
        tree = et.parse(fname)
        root = tree.getroot()
        gnss_t = self.utc - 1

        gen = root.find('gen')
        beg = gen.find('beg')
        beg.text = f'{gnss_t.year()}-{gnss_t.str_month()}-{gnss_t.str_day()} {gnss_t.str_hour()}:00:00'
        end = gen.find('end')
        if self.utc.hour() == 0:
            end.text = f'{gnss_t.year()}-{gnss_t.str_month()}-{gnss_t.str_day()} 23:55:00'
        else:
            end.text = f'{self.utc.year()}-{self.utc.month():02}-{self.utc.day():02} {(self.utc.hour()-1):02}:55:00'
        print (beg.text,end.text)
        sys = gen.find('sys')
        sys.text=' GPS BDS GAL GLO '
        obsFiles = [f for f in os.listdir(self.obs_dir) if os.path.splitext(f)[1]==f'.{self.utc.str_yr()}o']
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

        inputs = root.find('inputs')
        rno = inputs.find('rinexo')
        rno.text='\n'
        for i in range(len(obsFiles)):
            rno.text+=f'{self.obs_dir}/{obsFiles[i]}\n'

        rinexn=inputs.find('rinexn')
        rinexn.text='\n'
        rinexn.text+=f"{self.nav_dir}/brdm{gnss_t.doy():03}0.{gnss_t.str_yr()}p\n"

        outputs=root.find('outputs')
        ambflag=outputs.find('ambflag_dir')
        ambflag.text=f"  {self.log_dir}   "

        tree.write(fname)

    def edit_tb_files(self,fname):
        obsFiles = [f for f in os.listdir(self.obs_dir) if os.path.splitext(f)[1]==f'.{self.utc.str_yr()}o']
        sites=[]
        for f in obsFiles:
            sites.append(f[0:4].upper())
        temp=[]
        for i in range(self.max_thread):
            temp.append(f"{fname[:-4]}_{i}.xml")
            copyfile(fname,temp[i])
            tree = et.parse(temp[i])
            root = tree.getroot()
            gen = root.find('gen')
            rec=gen.find('rec')
            rec.text='\n'
            inputs = root.find('inputs')
            rno = inputs.find('rinexo')
            rno.text='\n'
            outputs = root.find('outputs')
            log=outputs.find('log')

        for i in range(30):
            if i%15==0:
                rec.text+='\n'
            rec.text+=sites[i]+' '
            rno.text+='		'+self.obs_dir+'/'+obsFiles[i]+'\n'
        log.text=f"great_turboedit.app.log_{0}"
        tree.write(temp[0])
        rec.text='\n'
        rno.text='\n'
        log.text='\n'
        for i in range(30,60):
            if i%15==0:
                rec.text+='\n'
            rec.text+=sites[i]+' '
            rno.text+='		'+self.obs_dir+'/'+obsFiles[i]+'\n'
        log.text=f"great_turboedit.app.log_{1}"
        tree.write(temp[1])
        rec.text='\n'
        rno.text='\n'
        log.text='\n'
        for i in range(60,len(obsFiles)):
            if i%15==0:
                rec.text+='\n'
            rec.text+=sites[i]+' '
            rno.text+='		'+self.obs_dir+'/'+obsFiles[i]+'\n'
        log.text=f"great_turboedit.app.log_{2}"
        tree.write(temp[2])
        #rec.text='\n'
        #rno.text='\n'
        #log.text='\n'
        #if len(obsFiles) >= 90:
        #    for i in range(90,len(obsFiles)):
        #        if i%15==0:
        #            rec.text+='\n'
        #        rec.text+=sites[i]+' '
        #        rno.text+='		'+self.obs_dir+'/'+obsFiles[i]+'\n'
        #log.text=f"great_turboedit.app.log_{3}"
        #tree.write(temp[3]) 

    def run_tb(self,fname):
        self.edit_turboedit(fname)
        self.edit_tb_files(fname)

        if not os.path.exists(self.log_dir):
            os.makedirs(self.log_dir)

        cmdd=[]
        for i in range(self.max_thread):
            cmdd.append(self.command.cmd_turboedit(f"{fname[:-4]}_{i}.xml"))

        with ThreadPoolExecutor(max_workers=4) as pool:    
            all_works = [pool.submit(run,cmdd[i],log_info=True) for i in range(self.max_thread)]
            normal_end = True
            for future in concurrent.futures.as_completed(all_works):
                try:
                    res = future.result()
                except Exception as e:
                    normal_end = False
                    logger.exception("Great log Thread Process fail! ")

        if  normal_end==False:
            raise RuntimeError("Some tb Thread Fail! Checkt the Log File!")

def tb_main(utc,config,cmd,fname):
    TB = great_tb(utc,config,cmd)
    FP = filter_pod(TB.utc,TB.log_dir,TB.obs_dir,'')

    if os.path.exists(TB.log_dir):
        logFiles = [f for f in os.listdir(TB.log_dir) if os.path.splitext(f)[1]=='.log']
        if len(logFiles) < 70:
            logger.info(f"No enough log files, turboedit by great!")
            TB.run_tb(fname)
        else:
            logger.info(f"Enough log files, skip turboedit!")
    else:
        logger.info(f"No log files, turboedit by great!")
        TB.run_tb(fname)
    
    FP.filter_log(pod_pro='great',max_thread=3)
    FP.filter_obs()

if __name__ == "__main__":
    pass
