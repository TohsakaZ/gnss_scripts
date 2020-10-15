import os
import time
import logging
import xml.etree.ElementTree as et
import argparse
import concurrent.futures
from concurrent.futures import ThreadPoolExecutor
from utils.gnss_time import gnss_time
from ultra_pod_app.command import cmd
from ultra_pod_app.ultra_pod_config import igu_config
from pod_app.filter import filter_pod

logger = logging.getLogger("main.pod_process")

class great_tb():
    def __init__(self, *args): 
        try:
            args = [tar for tar in args]
        except Exception as e:
            raise ValueError("Input arugments error!")

        if len(args) == 2:
            self.t=args[0].t
            self.hour=args[0].hour
            self.config=args[1]
            self.command=cmd(args[0])
        elif len(args) == 1:
            self.t=args[0].t
            self.hour=args[0].hour
            self.config=igu_config(args[0])
            self.command=cmd(args[0])
        else:
            raise ValueError("Wrong input number, input arguments should not more than 4!") 

        data,proj,config=self.config.read_config()

        self.max_thread=3
        self.config_file=f"{proj['sys_dir']}/igu_config_cs.ini"
        self.tb_file=f"{proj['sys_dir']}/xml/turboedit12.xml"
        self.log_dir=data['log_dir']
        self.nav_dir=data['nav_dir']
        self.obs_dir=data['obs_dir']

    def edit_turboedit(self,fname):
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
        sys.text=' GPS BDS GAL GLO '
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

    def edit_tb_files(self):
        obsFiles = [f for f in os.listdir(self.obs_dir) if os.path.splitext(f)[1]==f'.{self.t.str_yr()}o']
        sites=[]
        for f in obsFiles:
            sites.append(f[0:4].upper())
        temp=[]
        for i in range(self.max_thread):
            temp.append(f"{self.tb_file[:-4]}_{i}.xml")
            os.system(f"cp {self.tb_file} {temp[i]}")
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

    def run_tb(self):
        self.edit_turboedit(self.tb_file)
        self.edit_tb_files()

        if not os.path.exists(self.log_dir):
            os.makedirs(self.log_dir)
        os.chdir(self.log_dir)

        cmdd=[]
        for i in range(self.max_thread):
            cmdd.append(self.command.cmd_turboedit(self.tb_file,thread=int(i)))
        with ThreadPoolExecutor(max_workers=4) as pool:    
            all_works=[pool.submit(os.system,cmdd[i]) for i in range(self.max_thread)]
            normal_end = True
            for future in concurrent.futures.as_completed(all_works):
                try:
                    res = future.result()
                except Exception as e:
                    normal_end = False
                    logger.exception("Great log Thread Process fail! ")

        if  normal_end==False:
            raise RuntimeError("Some tb Thread Fail! Checkt the Log File!")

        logFiles=[f for f in os.listdir(self.log_dir) if os.path.splitext(f)[1] == '.log13']
        for f in logFiles:
            os.system (f"mv {f} {f[:-2]}")

def tb_main(utc):
    TB=great_tb(utc)
    FP=filter_pod(TB.t,TB.log_dir,TB.obs_dir,'')

    if os.path.exists(TB.log_dir):
        if not os.path.getsize(TB.log_dir):
            os.system(f"rm -r {TB.log_dir}")
        else:
            logFiles = [f for f in os.listdir(TB.log_dir) if os.path.splitext(f)[1]=='.log']
            if len(logFiles)<70:
                logger.error(f"No enough log files, turboedit by great!")
                os.system(f"rm -r {TB.log_dir}")
                TB.run_tb()
            else:
                logger.info(f"Enough log files, skip turboedit!")
    else:
        logger.info(f"No log files, turboedit by great!")
        TB.run_tb()
    
    FP.filter_log(pod_pro='great',max_thread=3)
    FP.filter_obs()

if __name__ == "__main__":
    pass
