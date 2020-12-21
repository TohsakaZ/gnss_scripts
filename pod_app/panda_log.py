import os
import math
import logging
import xml.etree.ElementTree as et
import argparse
import concurrent.futures
from concurrent.futures import ThreadPoolExecutor
from pod_app.cmd_great import cmd
from pod_app.pod_config import read_config
from pod_app.filter import filter_pod
from utils.run import run
from utils.gnss_file import snx_file,clk_file,sp3_file,nav_file,obs_file,get_obsfilename
from utils.config import data_config
from utils.gnss_time import gnss_time
from utils.file_operation import create_dir,copyfile

logger = logging.getLogger("main.pod_process")

dir,info=read_config()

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

class Panda_tb():
    def __init__(self,fname,time,config,pod_type):
        self.t=time
        self.config=config
        self.fname=f'{fname[:-4]}{self.t.year():04}{self.t.doy():03}.xml'
        self.satsys=''
        self.syschar=''
        self.syslist=[]
        self.time_length=1
        self.pod_type=pod_type
        self.max_thread=4

        self.nav_dir = config.nav_dir(self.t)
        self.snx_dir = ''
        self.obs_dir = config.obs_dir(self.t)
        self.nav_pre_dir=''
        self.nav_post_dir=''

        self.syschar,self.syslist=sat_sys(self.satsys)

        self.gnss_files={"nav":"",
                         "nav_pre":"",
                         "nav_post":"",
                         "snx":"",
                         "obs":""}

    def prepare(self,pod_config):
        dir,info=read_config(pod_config)
        self.satsys=info['satsys']
        self.syschar,self.syslist=sat_sys(self.satsys)
        self.time_length=info['time_length']
        self.log_dir=f"{dir['log']}/{self.t.year():04}/{self.t.doy():03}"

    def get_all_files(self):
        t_pre=self.t-1
        t_post=self.t+1
        t_premon=self.t-31

        self.nav_pre_dir=self.config.nav_dir(t_pre)
        self.nav_post_dir=self.config.nav_dir(t_post)
        self.snx_dir=self.config.snx_dir(t_premon)
        self.gnss_files['nav']=nav_file(self.t,self.config)
        self.gnss_files['nav_pre']=nav_file(t_pre,self.config)
        self.gnss_files['nav_post']=nav_file(t_post,self.config)
        self.gnss_files['snx']=snx_file(t_premon, self.config)

    def edit_xml(self):
        tb_file=f"{dir['sys']}/tb/gns_pod.xml"
        self.get_all_files()
        if not os.path.exists(tb_file):
            logger.error("Don't give " + tb_file)
            exit(1)
        else:
            os.system(f'cp {tb_file} {self.fname}')
        gnss_t=self.t+self.time_length-1
        tree = et.parse(self.fname)
        root = tree.getroot()

        gen = root.find('gen')
        beg = gen.find('beg')
        beg.text = f'{self.t.year()}-{self.t.month():02}-{self.t.day():02} 00:00:00'
        end = gen.find('end')
        end.text = f'{gnss_t.year()}-{gnss_t.month():02}-{gnss_t.day():02} 23:55:00'
        sys = gen.find('sys')
        sys.text=' GPS GAL GLO BDS '

        obsFiles = [f for f in os.listdir(self.obs_dir) if os.path.splitext(f)[1]==f'.{self.t.str_yr()}o']
        obs_File=[]
        sites=[]
        for f in obsFiles:
            obs_File.append(f)
            sites.append(f[0:4].upper())
        rec=gen.find('rec')
        rec.text='\n'
        rec.text+='		'
        for i,site in enumerate(sites):
            rec.text+=site+" "
            if (i+1)%20==0:
                rec.text+='\n'
                rec.text+='		'
        rec.text+='\n'

        inputs=root.find('inputs')
        rnn=inputs.find('rnn')

        rnn.text='\n'
        if self.pod_type=='scheduler':
            #if self.satsys=='G':
            #    rnn.text+='		'+self.nav_pre_dir+'/'+self.gnss_files['nav_pre'].src_files[0]+'\n'
            #    rnn.text+='		'+self.nav_dir+'/'+self.gnss_files['nav'].src_files[0]+'\n'
            #else:
            rnn.text+='		'+self.nav_pre_dir+'/'+self.gnss_files['nav_pre'].src_files[2]+'\n'
            rnn.text+='		'+self.nav_dir+'/'+self.gnss_files['nav'].src_files[2]+'\n'
        else:
            #if self.satsys=='G':
            #    rnn.text+='		'+self.nav_pre_dir+'/'+self.gnss_files['nav_pre'].src_files[0]+'\n'
            #    rnn.text+='		'+self.nav_dir+'/'+self.gnss_files['nav'].src_files[0]+'\n'
            #    rnn.text+='		'+self.nav_post_dir+'/'+self.gnss_files['nav_post'].src_files[0]+'\n'
            #else:
            rnn.text+='		'+self.nav_pre_dir+'/'+self.gnss_files['nav_pre'].src_files[2]+'\n'
            rnn.text+='		'+self.nav_dir+'/'+self.gnss_files['nav'].src_files[2]+'\n'
            rnn.text+='		'+self.nav_post_dir+'/'+self.gnss_files['nav_post'].src_files[2]+'\n'

        snx=inputs.find('snx')
        snx.text=' '+self.snx_dir+'/'+self.gnss_files['snx'].src_files[0]+' '
        #print (snx.text)

        tree.write(self.fname)

    def edit_rno(self):
        for i in range(self.max_thread):
            temp=f"{self.fname[:-4]}{i}.xml"
            os.system(f"cp {self.fname} {temp}")
            #print (temp)
            if not os.path.exists(temp):
                logger.error("Don't give " + temp)
                exit(1)
            tree = et.parse(temp)
            root = tree.getroot()

            inputs = root.find('inputs')
            rno = inputs.find('rno')
            rno.text='\n'

            files = [f for f in os.listdir(self.obs_dir)]
            obs_num=int(len(files)/self.max_thread)+1
            if i != self.max_thread-1:
                for j in range(i*obs_num,(i+1)*obs_num):
                    if os.path.splitext(files[j])[1]==f'.{self.t.str_yr()}o':
                        rno.text+='		'+self.obs_dir+'/'+files[j]+'\n'
            else:
                for k in range(i*obs_num,len(files)):
                    if os.path.splitext(files[k])[1]==f'.{self.t.str_yr()}o':
                        rno.text+='		'+self.obs_dir+'/'+files[k]+'\n'

            tree.write(temp)

    def rm_nav_I(self):
        self.get_all_files()
        nav=[]
        if self.pod_type=='scheduler':
            nav.append(self.nav_pre_dir+'/'+self.gnss_files['nav_pre'].src_files[2])
            nav.append(self.nav_dir+'/'+self.gnss_files['nav'].src_files[2])
        else:
            nav.append(self.nav_pre_dir+'/'+self.gnss_files['nav_pre'].src_files[2])
            nav.append(self.nav_dir+'/'+self.gnss_files['nav'].src_files[2])
            nav.append(self.nav_post_dir+'/'+self.gnss_files['nav_post'].src_files[2])
        for i in range(len(nav)):
            os.system(f"sed -i '/I0/,+7d' {nav[i]}")
            os.system(f"sed -i '/I1/,+7d' {nav[i]}")
            os.system(f"sed -i '/I2/,+7d' {nav[i]}")
            logger.info(f"Remove I of {nav[i]}")

    def run_tb(self):
        cmd_tb=[]
        all_works=[]
        tb_dir=f"{dir['bin_pod']}/tb_bin/turboedit13"
        tbedit_dir=f"{dir['bin_pod']}/tb_bin/Bin/great_tbedit"
        for i in range(self.max_thread):
            cmd_tb.append(f"{tbedit_dir} -bin {tb_dir} -x {self.fname[:-4]}{i}.xml -sys GERC -snx -dir {dir['log']} -L12")

        with ThreadPoolExecutor(max_workers=4) as pool:    
            all_works=[pool.submit(os.system,cmd_tb[i]) for i in range(self.max_thread)]
            normal_end = True
            for future in concurrent.futures.as_completed(all_works):
                try:
                    res = future.result()
                except Exception as e:
                    normal_end = False
                    logger.exception("Log Thread Process fail! ")
                    
        if  normal_end==False:
            raise RuntimeError("Some tb Thread Fail! Checkt the Log File!")

def panda_tb(year,doy,pod_type):
    tb_file=f"{dir['sys']}/tb/gns_pod.xml"
    config_file=f"{dir['sys']}/pod_config_cs.ini"
    t=gnss_time(year,doy)
    config=data_config(config_file)
    
    tb_log=Panda_tb(tb_file,t,config,pod_type)
    tb_log.prepare(config_file)
    tb_log.get_all_files()
    tb_log.edit_xml()
    tb_log.edit_rno()
    tb_log.rm_nav_I()
    tb_log.run_tb()

def great_tb(t,tb_file,sites,command,max_thread=4):
    #t=gnss_time(year,doy)
    #config_file = f"{dir['sys']}/pod_config_cs.ini"
    #config = data_config(config_file)
    #obs_dir = config.obs_dir(t)
    log_dir = f"{dir['log']}/{t.year():04}/{t.doy():03}"
    #os.system(f"cp {dir['sys']}/turboedit12.xml {tb_file}")

    #edit_tb_files(t,obs_dir,tb_file)
    create_dir(log_dir)
    
    cmdd=[]
    split_num = math.ceil(len(sites)/ max_thread)
    for i in range(max_thread):
        if i*split_num >= len(sites):
            break 
        copyfile(tb_file,tb_file[:-4]+f"_{i}.xml")
        edit_turboedit(tb_file[:-4]+f"_{i}.xml",t,sites[i*split_num:(i+1)*split_num],i)
        cmdd.append(command.cmd_turboedit(tb_file=f"{tb_file[:-4]}",max_thread=int(i)))
    os.chdir(log_dir)
    with ThreadPoolExecutor(max_workers=max_thread) as pool:    
        all_works=[pool.submit(run,cmdd[i],log_info=True) for i in range(len(cmdd))]
        normal_end = True
        for future in concurrent.futures.as_completed(all_works):
            try:
                res = future.result()
            except Exception as e:
                normal_end = False
                logger.exception("Great log Thread Process fail! ")
                
    if  normal_end==False:
        raise RuntimeError("Some tb Thread Fail! Checkt the Log File!")
    
    logFiles=[f for f in os.listdir(log_dir) if os.path.splitext(f)[1] == '.log13']
    for f in logFiles:
        os.system (f"mv {f} {f[:-2]}")

def edit_turboedit(fname,t,sites,thread_num=0):
    if not os.path.exists(fname):
        logger.error(f"Don't give {fname}")
        exit(1)
    log_dir =f"{dir['log']}/{t.year():04}/{t.doy():03}"
    nav_dir =f"{dir['nav']}/{t.year():04}/{t.doy():03}"
    obs_dir =f"{dir['obs']}/{t.year():04}/{t.doy():03}"
    time_length=info['time_length']

    tree = et.parse(fname)
    root = tree.getroot()
    gnss_t=t+time_length-1
    
    gen = root.find('gen')
    beg = gen.find('beg')
    beg.text = f'{t.year()}-{t.month():02}-{t.day():02} 00:00:00'
    end = gen.find('end')
    end.text = f'{gnss_t.year()}-{gnss_t.month():02}-{gnss_t.day():02} 23:55:00'
    sys = gen.find('sys')
    sys.text=' GPS BDS GAL GLO '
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
    for i in range(time_length):
        for site in sites:
            nowt = t+i
            if not os.path.exists(log_dir+"/"+get_obsfilename(site,t)+".log"):
                rno.text+=f' {obs_dir}/{get_obsfilename(site,t)}\n'

    rinexn=inputs.find('rinexn')
    rinexn.text='\n'
    rinexn.text+=f"{nav_dir}/brdm{t.doy():03}0.{t.str_yr()}p\n"

    outputs=root.find('outputs')
    ambflag=outputs.find('ambflag_dir')
    log=outputs.find("log")
    log.text= f"great_turboedit.app.log_{thread_num}"
    ambflag.text=f"  {log_dir}   "

    tree.write(fname)

def edit_tb_files(t,obs_dir,tb_file,max_thread=4):
    obsFiles = [f for f in os.listdir(obs_dir) if os.path.splitext(f)[1]==f'.{t.str_yr()}o']
    sites=[]
    for f in obsFiles:
        sites.append(f[0:4].upper())
    temp=[]
    for i in range(max_thread):
        temp.append(f"{tb_file[:-4]}_{i}.xml")
        os.system(f"cp {tb_file} {temp[i]}")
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
        rno.text+='		'+obs_dir+'/'+obsFiles[i]+'\n'
    log.text=f"great_turboedit.app.log_{0}"
    tree.write(temp[0])
    rec.text='\n'
    rno.text='\n'
    log.text='\n'
    for i in range(30,60):
        if i%15==0:
            rec.text+='\n'
        rec.text+=sites[i]+' '
        rno.text+='		'+obs_dir+'/'+obsFiles[i]+'\n'
    log.text=f"great_turboedit.app.log_{1}"
    tree.write(temp[1])
    rec.text='\n'
    rno.text='\n'
    log.text='\n'
    for i in range(60,90):
        if i%15==0:
            rec.text+='\n'
        rec.text+=sites[i]+' '
        rno.text+='		'+obs_dir+'/'+obsFiles[i]+'\n'
    log.text=f"great_turboedit.app.log_{2}"
    tree.write(temp[2])
    rec.text='\n'
    rno.text='\n'
    log.text='\n'
    if len(obsFiles) >= 90:
        for i in range(90,len(obsFiles)):
            if i%15==0:
                rec.text+='\n'
            rec.text+=sites[i]+' '
            rno.text+='		'+obs_dir+'/'+obsFiles[i]+'\n'
    log.text=f"great_turboedit.app.log_{3}"
    tree.write(temp[3]) 

def tb_main(t,pod_type,tb_file,site_list,command):
    logger.info("Begin Turboedit...")

    log_dir=f"{dir['log']}/{t.year():04}/{t.doy():03}"  
    obs_dir=f"{dir['obs']}/{t.str_year()}/{t.str_doy()}"
    FP=filter_pod(t,dir)

    sites_no_log = []
    for site in site_list:
        if os.path.exists(obs_dir+"/"+get_obsfilename(site,t)) and not os.path.exists(log_dir+"/"+get_obsfilename(site,t)+".log"):
            sites_no_log.append(site)
     
    if not sites_no_log: 
        logger.info("Already have all log files!")
        return

    ##TODO:change max_thread number by config file
    great_tb(t,tb_file,sites_no_log,command,max_thread=4)
    FP.filter_log(sites_no_log,pod_pro='great',max_thread=4)
    FP.filter_obs(sites_no_log)
    return

    if os.path.exists(log_dir):
        logFiles = [f for f in os.listdir(log_dir) if os.path.splitext(f)[1]=='.log']
        if len(logFiles)<70:
            logger.info(f"No enough log files, turboedit by panda!")
            panda_tb(year,doy,pod_type)
            FP.filter_log(pod_pro='panda',max_thread=1)
    else:
        logger.info(f"No enough log files, turboedit by panda!")
        panda_tb(year,doy,pod_type)
        FP.filter_log(pod_pro='panda',max_thread=1)
    
    logFiles = [f for f in os.listdir(log_dir) if os.path.splitext(f)[1]=='.log']
    if len(logFiles) < 70:
        logger.error(f"Log files not satisfy quality, please check your obs files!")
        exit(1)
    
    FP.filter_obs()

if __name__ == "__main__":
    pass
