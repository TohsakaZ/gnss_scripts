
import os
import logging
import time
import linecache
from leo_app.leo_config import leo_config
from utils.gnss_time import gnss_time
from leo_app.cmd_leo import cmd_leo
import xml.etree.ElementTree as et #读取xml文件
from utils.config import data_config
from utils.gnss_file import dcb_file,clk_file,sp3_file,nav_file,obs_file
from utils.file_operation import read_sitelist,copyfile,movefile,uncompressfile

logger = logging.getLogger("main.leo_process")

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
    
def get_rec(leosys):
    leosys_list=["swarm-a","swarm-b","swarm-c",'grace-a',"grace-b","grace-c","grace-d"]
    rec=[]
    if leosys_list[0] in leosys:
        rec.append("swaa")
    if leosys_list[1] in leosys:
        rec.append("swab")
    if leosys_list[2] in leosys:
        rec.append("swac")
    if leosys_list[3] in leosys:
        rec.append("graa")
    if leosys_list[4] in leosys:
        rec.append("grab")
    if leosys_list[5] in leosys:
        rec.append("grac")
    if leosys_list[6] in leosys:
        rec.append("grad")
    return rec

def edit_att(fname,leosys):
    os.system(f"cp {fname} {fname}_great")

    line3 = linecache.getline(fname,3)
    str=line3.split('  ',5)
    info=[]
    print(str)
    for i in range(len(str)):
        info.append(str[i].strip())

    line_new=[]
    line_new.append('%% Header of attitude data for LEO satellite\n')
    line_new.append(f'% Satellite     {leosys.upper()}\n')
    line_new.append(f"% Start time   {info[2]}   {info[3]}\n")
    line_new.append(f"% End time     {info[4]}   {info[5]}\n")
    line_new.append('% Time interval 1.0\n')
    line_new.append('%% End of Header\n')
    os.system(f"sed '1,3d' {fname} > {fname}_great")
    for i in range(len(line_new)):
        os.system(f"sed  -i '{i+1}i\{line_new[i]}' {fname}_great")
    return 0

def edit_obs(fname):
    os.system(f"sed -i 's/GRAALEOANNTE    NONE                    ANT/GRAALEOANNTE                            ANT/' {fname}")
    os.system(f"sed -i 's/GRABLEOANNTE    NONE                    ANT/GRABLEOANNTE                            ANT/' {fname}")
    os.system(f"sed -i 's/GRACLEOANNTE    NONE                    ANT/GRACLEOANNTE                            ANT/' {fname}")
    os.system(f"sed -i 's/GRADLEOANNTE    NONE                    ANT/GRADLEOANNTE                            ANT/' {fname}")
    return 0

def trimcor(obs_file,nav_file,bin_panda):
    os.system(f"sed -i '/R0/,+3d' {nav_file}")
    os.system(f"sed -i '/R1/,+3d' {nav_file}")
    os.system(f"sed -i '/R1/,+3d' {nav_file}")
    os.system(f"sed -i '/R2/,+3d' {nav_file}")
    os.system(f"sed -i '/I0/,+7d' {nav_file}")
    os.system(f"sed -i '/I1/,+7d' {nav_file}")

    obs_orig=obs_file+'.orig'
    if not os.path.exists(obs_orig):
        result=os.system(f'{bin_panda}/trimcor {obs_file} -rnxn {nav_file} > trimcor.log')
        if result != 0:
            logger.info("This obs is invalid!")
            exit(1)
        else:
            logger.info("Trimed successfully.")
    return 0

class gnss_leo():
    def __init__(self,time,config,cmd,LEO):
        self.t=time
        self.config=config
        self.command=cmd
        self.LEO=LEO

        #project
        self.sys_dir=self.LEO.sys_dir
        self.bin_panda=self.LEO.bin_panda
        self.project=self.LEO.project
        self.bin_script=self.LEO.script_dir
        #self.work_dir=self.LEO.work_dir

        #data
        self.att_dir = self.LEO.att_dir
        self.clk_dir = self.LEO.clk_dir
        self.leolog_dir=self.LEO.log_dir
        self.nav_dir = self.LEO.nav_dir
        self.dcb_dir = self.LEO.dcb_dir
        self.obs_dir = self.LEO.obs_dir
        self.sp3_dir = self.LEO.sp3_dir
        self.leosp3_dir = self.LEO.leosp3_dir
        self.obs_3d_dir = self.LEO.obs_3d_dir

        #other information
        self.satsys=self.LEO.satsys
        self.leosys=self.LEO.leosys
        self.time_length=self.LEO.time_length
        self.AC=self.LEO.AC
        self.amb=self.LEO.amb

        self.syschar,self.syslist=sat_sys(self.satsys)
        self.rec=get_rec(self.leosys)

        self.work_dir=f"{self.LEO.work_dir}/{self.LEO.leosys}"
        if not os.path.exists(self.work_dir):
            os.makedirs(self.work_dir)
            
        #files used
        t_premon=self.t-31
        self.leo_files={"sp3":sp3_file(self.t,self.config,self.AC),
                        "sp3_pre":sp3_file(self.t-1,self.config,self.AC),
                        "sp3_post1":sp3_file(self.t+1,self.config,self.AC),
                        "sp3_post2":sp3_file(self.t+2,self.config,self.AC),
                        "sp3_post3":sp3_file(self.t+3,self.config,self.AC),
                        "dcb":dcb_file(t_premon,self.config),
                        "nav":nav_file(self.t,self.config),
                        "nav_pre":"",
                        "nav_post1":"",
                        "nav_post2":"",
                        "nav_post3":"",
                        "clk":clk_file(self.t,self.config,self.AC)}

    def copy_sysfile(self):
        sys_file=[f for f in os.listdir(self.sys_dir) if os.path.isfile(self.sys_dir+'/'+f)]
        for f in sys_file:
            copyfile(self.sys_dir+'/'+f,f)
        with open('site_list', 'w') as f:
            for i in range(len(self.rec)):
                f.write(f" {self.rec[i]}\n")
                f.close()
        logger.info("copy sys_files finished!")

    def copy_gnss_nav(self):
        brdm=[]
        save_dir=[]
        brdm.append(self.leo_files['nav'].src_files[2])
        save_dir.append(self.nav_dir)
        save_dir.append(f"{self.nav_dir}/3d")

        if self.time_length==0:
            #print (save_dir[0]+'/'+brdm[0],brdm[0])
            copyfile(save_dir[0]+'/'+brdm[0],brdm[0])
            os.system(f"sed -i '/I0/,+7d' {brdm[0]}")
            os.system(f"sed -i '/I1/,+7d' {brdm[0]}")
            os.system(f"sed -i '/I2/,+7d' {brdm[0]}")
        else:
            #print (save_dir[1]+'/'+brdm[0],brdm[0])
            copyfile(save_dir[1]+'/'+brdm[0],brdm[0])
            os.system(f"sed -i '/I0/,+7d' {brdm[0]}")
            os.system(f"sed -i '/I1/,+7d' {brdm[0]}")
            os.system(f"sed -i '/I2/,+7d' {brdm[0]}")
        logger.info("copy brdm file finshed!")
        return brdm

    def copy_gnss_sp3(self):
        sp3_nav=[]
        #sp3_nav.append(self.leo_files['sp3_pre'].src_files[0])
        sp3_nav.append(self.leo_files['sp3'].src_files[0])
        sp3_nav.append(self.leo_files['sp3_post1'].src_files[0])
        sp3_nav.append(self.leo_files['sp3_post2'].src_files[0])
        #if self.time_length==3:
         #   sp3_nav.append(self.leo_files['sp3_post2'].src_files[0])
          #  sp3_nav.append(self.leo_files['sp3_post3'].src_files[0])

        #copyfile(self.leo_files['sp3_pre'].save_dir[0]+'/'+sp3_nav[0],sp3_nav[0])
        copyfile(self.leo_files['sp3'].save_dir[0]+'/'+sp3_nav[0],sp3_nav[0])
        copyfile(self.leo_files['sp3_post1'].save_dir[0]+'/'+sp3_nav[1],sp3_nav[1])
        copyfile(self.leo_files['sp3_post2'].save_dir[0]+'/'+sp3_nav[2],sp3_nav[2])
        #if self.time_length==3:
         #   copyfile(self.leo_files['sp3_post2'].save_dir[0]+'/'+sp3_nav[3],sp3_nav[3])
          #  copyfile(self.leo_files['sp3_post3'].save_dir[0]+'/'+sp3_nav[4],sp3_nav[4])
        logger.info("copy sp3_gnss finished!")
        return sp3_nav

    def copy_clk(self):
        if self.time_length==0:
            save_dir=self.clk_dir
            clk_file=f'{self.AC}{self.t.gwk()}{self.t.gwkd()}.clk'
        else:
            save_dir=self.clk_dir+'/3d'
            clk_file=f'{self.AC}{self.t.gwk()}{self.t.gwkd()}.clk_3day'
        copyfile(save_dir+'/'+clk_file,clk_file)
        logger.info("copy clk file finished")
        
    def copy_leo_sp3(self):
        sp3_leo=[]
        save_dir=[]
        t_pre=self.t-1
        t_post1=self.t+1
        t_post2=self.t+2
        t_post3=self.t+3

        save_dir.append(f'{self.leosp3_dir}/{self.t.year():04}/{self.t.doy():03}')
        save_dir.append(f'{self.leosp3_dir}/{t_post1.year():04}/{t_post1.doy():03}')
        save_dir.append(f'{self.leosp3_dir}/{t_post2.year():04}/{t_post2.doy():03}')

        sp3_leo.append(f'{self.rec[0]}{self.t.doy():03}0.sp3')
        sp3_leo.append(f'{self.rec[0]}{t_post1.doy():03}0.sp3')
        sp3_leo.append(f'{self.rec[0]}{t_post2.doy():03}0.sp3')

        os.system(f"sed -i 's#+    1        0#+    1   202  0#' {save_dir[0]}/{sp3_leo[0]}")
        os.system(f"sed -i 's#+    1        0#+    1   202  0#' {save_dir[1]}/{sp3_leo[1]}")
        os.system(f"sed -i 's#+    1        0#+    1   202  0#' {save_dir[2]}/{sp3_leo[2]}")
        copyfile(save_dir[0]+'/'+sp3_leo[0],sp3_leo[0])
        if self.time_length==3 or self.time_length==1:
            copyfile(save_dir[1]+'/'+sp3_leo[1],sp3_leo[1])
            copyfile(save_dir[2]+'/'+sp3_leo[2],sp3_leo[2])
        logger.info("copy sp3_leo finished")
        return sp3_leo

    def copy_att(self):
        att=[]
        save_dir=[]
        att.append(f'att_{self.t.str_yr()}{self.t.doy():03}_{self.leosys}')
        att.append(f'att_{self.t.str_yr()}{self.t.doy():03}_{self.leosys}_great')
        save_dir.append(f"{self.att_dir}/{self.t.year():04}/{self.t.doy():03}")
        save_dir.append(f"{self.att_dir}/{self.t.year():04}/{self.t.doy():03}/3d")

        for i in range(len(self.rec)):
            if self.time_length==0 and os.path.exists(save_dir[0]+'/3d/'+att[0]):
                copyfile(save_dir[0]+'/'+att[0],att[0])
                edit_att(att[0],self.leosys)
                logger.info("copy att file finished!")
            elif os.path.exists(save_dir[0]+'/3d/'+att[0]):
                copyfile(save_dir[1]+'/'+att[0],att[0])
                edit_att(att[0],self.leosys)
                logger.info("copy att file finished!")
            else:
                logger.info("WARNING:no att file")
        

    def copy_dcb(self):
        dcb=[]
        dcb.append(self.leo_files['dcb'].src_files[0])
        dcb.append(self.leo_files['dcb'].src_files[1])
        dcb.append(self.leo_files['dcb'].src_files[2])
        copyfile(self.leo_files['dcb'].save_dir[0]+'/'+dcb[0],dcb[0])
        copyfile(self.leo_files['dcb'].save_dir[0]+'/'+dcb[1],dcb[1])
        copyfile(self.leo_files['dcb'].save_dir[0]+'/'+dcb[2],dcb[2])
        logger.info("copy dcb files finished")
        return dcb

    def copy_leo_obs(self):
        obs_leo=[]
        save_dir=[]
        save_dir.append(f"{self.obs_dir}")
        save_dir.append(f"{self.obs_dir}/3d")
        for i in range(len(self.rec)):
            obs_leo.append(f"{self.rec[i]}{self.t.doy():03}0.{self.t.str_yr()}o")
            if self.time_length==0:
                copyfile(save_dir[0]+'/'+obs_leo[i],obs_leo[i])
                trimcor(obs_leo[i],self.leo_files['nav'].src_files[2],self.bin_panda)
                edit_obs(obs_leo[i])
            else:
                copyfile(save_dir[1]+'/'+obs_leo[i],obs_leo[i])
                trimcor(obs_leo[i],self.leo_files['nav'].src_files[2],self.bin_panda)
                edit_obs(obs_leo[i])
        logger.info("copy obs files finished!")

    def copy_all_file(self):
        self.copy_sysfile()
        self.copy_gnss_nav()
        self.copy_gnss_sp3()
        self.copy_leo_sp3()
        # self.copy_att()
        self.copy_clk()
        self.copy_dcb()
        self.copy_leo_obs()
        logger.info("copy all files finished!")

    def run_leo(self,cmd,fname):
        result = os.system(cmd)
        if result == 0:
            logger.info(f'run {fname} is OK!')
        else:
            logger.error(f'run {fname} is failed!')
            #exit(1)

    def run_greatpart(self):
        #edit xml
        #run kinematic
        #run dynamic
        pass

    def run_pandapart(self):   
        if not os.path.exists(f"{self.work_dir}/tmp"):
            os.makedirs(f"{self.work_dir}/tmp")
        if not os.path.exists(f"{self.work_dir}/save_panda"):
            os.makedirs(f"{self.work_dir}/save_panda")
        os.system("rm -f att*")
        # presrif
        self.run_leo(self.command.cmd_presrif(self.t),"presrif")
        os.system("sed -i '/G04/d' cf_net")
        os.system(f"sed -i 's/{self.rec[0].upper()}         G.*/& {self.leosys.upper()}/g' cf_net")
        os.system("rm P1P2*.DCB")
        # sp3orb
        self.run_leo(self.command.cmd_sp3orb_p(self.t),"sp3orb_panda")
        os.system(f"mv orb_{self.t.year():04}{self.t.doy():03}_gns orb_{self.t.year():04}{self.t.doy():03}_gps")
        os.system(f"csh {self.bin_panda}/sh_cf_net")

        # Gspp
        for i in range(len(self.rec)):
            obs_leo=f"{self.rec[i]}{self.t.doy():03}0.{self.t.str_yr()}o"
            self.run_leo(self.command.cmd_Gspp(obs_leo,self.t),"Gspp")
        pos=f'{self.rec[0]}{self.t.doy():03}0.{self.t.str_yr()}o.pos'

        # extkin
        self.run_leo(self.command.cmd_extkin(pos),"extkin")
        kin=f"kin_{self.t.year():04}{self.t.doy():03}_{self.leosys}"
        os.system(f"sed -i 's/\%c .*/\%c L {self.leosys.upper()}/g' {kin}")  

        # tb
        if not os.path.exists('log'):
            os.makedirs('log')
        os.system("rm -f log/*.log")    
        os.system(f"sed -i 's/-short 300/-short 300 -namb 100 -kin {kin}/' sh_tb_01")
        os.system("sed -i 's/turboedit_kkz/turboedit/g' sh_tb_01")
        if(self.rec[0][:-1] == 'jas'):
            os.system('sed -i "s/-check_pc no/-check_pc yes 10000/" sh_tb_01')
        os.system("chmod 777 sh_tb")
        # temp=f"{self.bin_panda}/turboedit"
        # os.system(f"sed -i 's#turboedit {self.rec[0]}#{self.bin_panda}/turboedit {self.rec[0]}#g' sh_tb_01")
        
        if not os.path.exists('log_save'):
            os.makedirs('log_save')
        if not os.path.exists('log_tb'):
            os.makedirs('log_tb')
        os.system("rm -f log_save/*.log")
        os.system("rm -f log_tb/*.log")   
        os.system("csh sh_tb")
        os.system("cp log/*.log log_tb")
        os.system("cp log/*.log log_save")

        # Kinematic orbit determination
        if os.path.exists(f"rec_{self.t.year():04}{self.t.doy():03}"):
            os.system(f"mv rec_{self.t.year():04}{self.t.doy():03} rec_{self.t.year():04}{self.t.doy():03}_pre")
        self.run_leo(self.command.cmd_lsq_p(),"lsq_panda")
        self.run_leo(self.command.cmd_extclk(self.t),"extclk")
        self.run_leo(self.command.cmd_extkin2(self.leosys,self.t,1),"extkin_K")

        self.run_leo(self.command.cmd_lsq_p(),"lsq_panda")
        self.run_leo(self.command.cmd_extclk(self.t),"extclk")
        self.run_leo(self.command.cmd_extkin2(self.leosys,self.t,2),"extkin_K")

        self.run_leo(self.command.cmd_lsq_p(),"lsq_panda")
        self.run_leo(self.command.cmd_extkin2(self.leosys,self.t,3),"extkin_K")
        self.run_leo(self.command.cmd_extclk(self.t),"extclk")

        os.system(f'cp rec_{self.t.year():04}{self.t.doy():03} rec_{self.t.year():04}{self.t.doy():03}_save')
 
        # Dynamic orbit determination
        os.system("sed -i 's/K1 CLK/D  CLK/' cf_net")
        os.system("sed -i 's/Observation interval.*/Observation interval      =  10.0      ! seconds/g' cf_net")
        if self.time_length==3 or self.time_length==1:
            os.system(f"cp {self.AC}{self.t.gwk()}{self.t.gwkd()}.clk_3day clk_{self.t.year():04}{self.t.doy():03}")
        else:
            os.system(f"cp {self.AC}{self.t.gwk()}{self.t.gwkd()}.clk clk_{self.t.year():04}{self.t.doy():04}")

        if os.path.exists('temp_line'):
            os.system("rm temp_line")
        self.run_leo(self.command.cmd_findkin(self.work_dir,kin),"findkin")
        if os.path.exists('temp_line'):
            tmp_line = linecache.getline('temp_line',1)
            tmp_str = tmp_line.split(' ',5)
        os.system("rm temp_line")
        sod=int(tmp_str[0])
        tmp_day=int(tmp_str[1])
        tmp_hour=int(tmp_str[2])
        tmp_min=int(tmp_str[3])
        tmp_sec=int(tmp_str[4])
        t_tmp=gnss_time(self.t.year(),self.t.doy()+tmp_day)
        if self.time_length==3:
            # This is for processing 70 hours data.
            seslen=237600
            seslen=seslen-sod-3600
            os.system(f"sed -i 's#session length =.*#session length = {self.t.year():04}  {t_tmp.month():02}  {t_tmp.day():02} {tmp_hour}  33  {seslen} [GPST] ! year mo dd hh mi session_length(sec)#g' cf_net")
        elif self.time_length==1:
            # This is for processing 30 hours data.
            seslen=108000
            os.system(f"sed -i 's#session length =.*#session length = {self.t.year():04}  {t_tmp.month():02}  {t_tmp.day():02} 21  0  {seslen} [GPST] ! year mo dd hh mi session_length(sec)#g' cf_net")
        else:
            # This is for processing 24 hours data.
            pass
    
        os.system("cp cf_net cf_orbdif")
        self.run_leo(self.command.cmd_jday(tmp_day,self.t.year()),"jday")
        os.system(f'{self.bin_panda}/jday {self.t.doy()+1} {self.t.year()} > Julian')
        Jday=linecache.getline('Julian',1)
        tmp_month2=Jday[0:2]
        tmp_date2=Jday[2:4]
        t_post=self.t+1
        os.system(f"sed -i 's#session length =.*#session length = {t_post.year():04}  {t_post.month():02}  {t_post.day():02}  0 0  86400 [GPST] ! year mo dd hh mi session_length(sec)#g' cf_orbdif")
        os.system("rm Julian")

        os.system(f'cp {self.bin_script}/leo_app/sh_dynamic sh_dynamic')
        os.system(f"sed -i 's#grace-c#{self.leosys}#g' sh_dynamic")
        os.system(f"sed -i 's#2019222#{self.t.year():04}{self.t.doy():03}#g' sh_dynamic")
        os.system(f"sed -i 's#grac223#{self.rec[0]}{self.t.doy()+1:03}#g' sh_dynamic")
        
        logger.info("Begin dynamic......")
        os.system(f"bash sh_dynamic {self.bin_panda}")
        # print (self.command.cmd_orbsp3(self.t))
        # self.run_leo(self.command.cmd_orbsp3(self.t),"orb2sp3")
        # os.system(f'cp {self.bin_script}/leo_app/rd_pod_leo.sh rd_pod_leo.sh')
        # os.system(f'cp {self.bin_script}/leo_app/leo_names leo_names')
        # os.system(f"bash rd_pod_leo.sh {self.t.year()} {self.t.doy()} 1 {self.leosys} grm 30")
        logger.info("orbit determination finished!")
        os.system(f'cp {self.bin_script}/leo_app/sh_sp3orb sh_sp3orb')
        os.system(f"csh sh_sp3orb {self.t.year()} {self.t.doy()} 1 /home/iGMAS/project/leo {self.leosys}")
        logger.info("leo orbit product copy completed")
        os.system(f'cp {self.bin_script}/leo_app/sh_slromc sh_slromc')
        os.system(f"csh sh_slromc {self.t.year()} {self.t.doy()} 1 /home/iGMAS/project/leo {self.leosys}")
        os.system(f'cp {self.bin_script}/leo_app/sh_overlap sh_overlap')
        os.system(f"csh sh_overlap {self.t.year()} {self.t.doy()} 1 /home/iGMAS/project/leo D {self.leosys}")
        
if __name__ == "__main__":
    t=gnss_time(2019,241)
    fname='/home/iGMAS/Scripts/templates/leo_sysdata/leo_config_cs.ini'
    command=cmd_leo()
    config=data_config('/home/iGMAS/Scripts/templates/leo_sysdata/leo_config_cs.ini')
    LEO=leo_config(t,config)
    LEO.read_upd_cf(fname)
    leo=gnss_leo(t,config,command,LEO)
    if not os.path.exists(leo.work_dir):
        os.makedirs(leo.work_dir)
    os.chdir(leo.work_dir)
    #leo.copy_sysfile()
    leo.copy_all_file()
    #leo.edit_all_xml()
    leo.run_pandapart()
    #leo.run_greatpart()
    #pass
