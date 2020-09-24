import os
import logging
import xml.etree.ElementTree as et
import argparse
import concurrent.futures
from concurrent.futures import ThreadPoolExecutor
from utils.gnss_time import gnss_time
from pod_app.pod import sat_sys,read_config
from utils.gnss_file import dcb_file,snx_file,clk_file,sp3_file,nav_file,obs_file
from utils.config import data_config

logging.basicConfig(level=logging.INFO)

class tb():
    def __init__(self,fname,time,config,pod_type):
        self.t=time
        self.config=config
        self.fname=fname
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
        #self.log_dir='/home/qywang3/project/iGMAS/gnss_data/log/2019/004'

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
        #self.gnss_files['obs']
        

    def edit_xml(self):
        self.get_all_files()
        if not os.path.exists(self.fname):
            logging.error("Don't give " + self.fname)
            exit(1)
        gnss_t=self.t+self.time_length-1
        tree = et.parse(self.fname)
        root = tree.getroot()

        gen = root.find('gen')
        beg = gen.find('beg')
        beg.text = f'{self.t.year()}-{self.t.month():02}-{self.t.day():02} 00:00:00'
        end = gen.find('end')
        end.text = f'{gnss_t.year()}-{gnss_t.month():02}-{gnss_t.day():02} 23:55:00'
        sys = gen.find('sys')
        sys.text=' '
        for i in range(0,len(self.syslist)):
            sys.text+=self.syslist[i]+' '
        print (sys.text)
        obsFiles = [f for f in os.listdir(self.obs_dir)]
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
        #print (rec.text)

        inputs=root.find('inputs')
        rnn=inputs.find('rnn')

        rnn.text='\n'
        if self.pod_type=='scheduler':
            if self.satsys=='G':
                rnn.text+='		'+self.nav_pre_dir+'/'+self.gnss_files['nav_pre'].src_files[0]+'\n'
                rnn.text+='		'+self.nav_dir+'/'+self.gnss_files['nav'].src_files[0]+'\n'
            else:
                rnn.text+='		'+self.nav_pre_dir+'/'+self.gnss_files['nav_pre'].src_files[2]+'\n'
                rnn.text+='		'+self.nav_dir+'/'+self.gnss_files['nav'].src_files[2]+'\n'
        else:
            if self.satsys=='G':
                rnn.text+='		'+self.nav_pre_dir+'/'+self.gnss_files['nav_pre'].src_files[0]+'\n'
                rnn.text+='		'+self.nav_dir+'/'+self.gnss_files['nav'].src_files[0]+'\n'
                rnn.text+='		'+self.nav_post_dir+'/'+self.gnss_files['nav_post'].src_files[0]+'\n'
            else:
                rnn.text+='		'+self.nav_pre_dir+'/'+self.gnss_files['nav_pre'].src_files[2]+'\n'
                rnn.text+='		'+self.nav_dir+'/'+self.gnss_files['nav'].src_files[2]+'\n'
                rnn.text+='		'+self.nav_post_dir+'/'+self.gnss_files['nav_post'].src_files[2]+'\n'
        print (rnn.text)

        snx=inputs.find('snx')
        snx.text=' '+self.snx_dir+'/'+self.gnss_files['snx'].src_files[0]+' '
        print (snx.text)

        tree.write(self.fname)

    def edit_rno(self):
        for i in range(self.max_thread):
            temp=f"{self.fname[:-4]}{i}.xml"
            os.system(f"cp {self.fname} {temp}")
            #print (temp)
            if not os.path.exists(temp):
                logging.error("Don't give " + temp)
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
            if self.satsys=='G':
                nav.append(self.nav_pre_dir+'/'+self.gnss_files['nav_pre'].src_files[0])
                nav.append(self.nav_dir+'/'+self.gnss_files['nav'].src_files[0])
            else:
                nav.append(self.nav_pre_dir+'/'+self.gnss_files['nav_pre'].src_files[2])
                nav.append(self.nav_dir+'/'+self.gnss_files['nav'].src_files[2])
        else:
            if self.satsys=='G':
                nav.append(self.nav_pre_dir+'/'+self.gnss_files['nav_pre'].src_files[0])
                nav.append(self.nav_dir+'/'+self.gnss_files['nav'].src_files[0])
                nav.append(self.nav_post_dir+'/'+self.gnss_files['nav_post'].src_files[0])
            else:
                nav.append(self.nav_pre_dir+'/'+self.gnss_files['nav_pre'].src_files[2])
                nav.append(self.nav_dir+'/'+self.gnss_files['nav'].src_files[2])
                nav.append(self.nav_post_dir+'/'+self.gnss_files['nav_post'].src_files[2])
        for i in range(len(nav)):
            os.system(f"sed -i '/I0/,+7d' {nav[i]}")
            os.system(f"sed -i '/I1/,+7d' {nav[i]}")
            logging.info(f"remove I of {nav[i]}")
        #os.system(f"sed -i '/I0/,+7d' {nav2}")
        #os.system(f"sed -i '/I1/,+7d' {nav2}")
        #logging.info(f"remove I of {nav2}")
        #os.system(f"sed -i '/I0/,+7d' {nav3}")
        #os.system(f"sed -i '/I1/,+7d' {nav3}")
        #logging.info(f"remove I of {nav3}")

    def run_tb(self):
        log_Dir='/home/qywang3/project/iGMAS/gnss_data/log'
        tbedit_dir='/home/qywang3/project/iGMAS/software/pod/tb_bin/Bin/great_tbedit'
        tb_dir='/home/qywang3/project/iGMAS/software/pod/tb_bin/turboedit'
        cmd_tb=[]
        all_works=[]
        for i in range(self.max_thread):
            cmd_tb.append(f"{tbedit_dir} -bin {tb_dir} -x {self.fname[:-4]}{i}.xml -sys {self.satsys} -snx -dir {log_Dir} -L12")
            print (cmd_tb[i])
        #os.system(cmd_tb)
        with ThreadPoolExecutor(max_workers=4) as pool:    
            all_works=[pool.submit(os.system(cmd_tb[i])) for i in range(self.max_thread)]
            normal_end = True
            for future in concurrent.futures.as_completed(all_works):
                try:
                    res = future.result()
                except Exception as e:
                    normal_end = False
                    logging.exception("Log Thread Process fail! ")
                    
        if  normal_end==False:
            raise RuntimeError("Some tb Thread Fail! Checkt the Log File!")

def panda_tb(year,doy,count,pod_type):
    t=gnss_time(year,doy)
    fname='/home/qywang3/project/iGMAS/pod_sysdata/pod_config_cs.ini'
    tb_file='/home/qywang3/project/iGMAS/pod_sysdata/gns_pod.xml'
    config=data_config(fname)
    for i in range(count):
        if i==0:
            t.add(0)
        else:
            t.add(1)
        logging.info (f"process the {t.doy()} day")
        tb_log=tb(tb_file,t,config,pod_type)
        tb_log.prepare(fname)
        tb_log.get_all_files()
        tb_log.edit_xml()
        tb_log.edit_rno()
        tb_log.rm_nav_I()
        tb_log.run_tb()

    return 0

if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument("year",help="year",type=int)
    parser.add_argument("doy",help="doy",type=int)
    parser.add_argument("count",help="days calculate",type=int)
    parser.add_argument("pod_type",choices=['scheduler','daily'],help="make the pod application type")
    args = parser.parse_args()

    year=args.year
    doy=args.doy
    count=args.count
    pod_type=args.pod_type

    panda_tb(year,doy,count,pod_type)
    #pass
