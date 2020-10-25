#-*- coding-f:utf-8 -*-
import os
from leo_app.leo_config import read_config
from utils.gnss_time import gnss_time

cf='/home/iGMAS/Scripts/templates/leo_sysdata/leo_config_cs.ini'
t_com=gnss_time(2020,1)
info_com=read_config(cf,t_com)

def get_rec(leosys):
    leosys_list=["swarm-a","swarm-b","swarm-c",'grace-a',"grace-b","grace-c","grace-d"]
    rec=''
    if leosys==leosys_list[0]:
        rec="swaa"
    elif leosys==leosys_list[1]:
        rec="swab"
    elif leosys==leosys_list[2]:
        rec="swac"
    elif leosys==leosys_list[3]:
        rec="graa"
    elif leosys==leosys_list[4]:
        rec="grab"
    elif leosys==leosys_list[5]:
        rec="grac"
    elif leosys==leosys_list[6]:
        rec="grad"
    return rec

class cmd_leo():
    def __init__(self):
        self.bin_panda=info_com['bin_panda']
        self.time_length=int(info_com['time_length'])
        self.ac=info_com['AC']
        self.leosat=info_com['leosat']
        self.rec=get_rec(self.leosat)

    def cmd_presrif(self,t):
        if self.time_length==3:
            cmd_presrif=f"{self.bin_panda}/presrif cf -time {t.year():04} {t.doy()} 0 30 252000 -intv 10 -list site_list -rnxo -copy -sysids G -orb fin grm -clk fin grm -tb -bin {self.bin_panda}/ > tmp/c_presrif"
        elif self.time_length==1:
            cmd_presrif=f"{self.bin_panda}/presrif cf -time {t.year():04} {t.doy()} 20 0 115200 -intv 10 -list site_list -rnxo -copy -sysids G -orb fin grm -clk fin grm -tb -bin {self.bin_panda}/ > tmp/c_presrif"
        else:
            #This is for processing 24 hours.
            cmd_presrif=""
        return cmd_presrif

    def cmd_sp3orb_p(self,t):
        t_post1=t+1
        t_post2=t+2
        # if self.time_length==3 or self.time_length==1:
        cmd_sp3orb_p=f"{self.bin_panda}/sp3orb {self.ac}{t.gwk()}{t.gwkd()}.sp3 {self.ac}{t_post1.gwk()}{t_post1.gwkd()}.sp3 {self.ac}{t_post2.gwk()}{t_post2.gwkd()}.sp3 -ctrl cf_net > tmp/c_sp3orb"
        print(f"{self.bin_panda}/sp3orb {self.ac}{t.gwk()}{t.gwkd()}.sp3 {self.ac}{t_post1.gwk()}{t_post1.gwkd()}.sp3 {self.ac}{t_post2.gwk()}{t_post2.gwkd()}.sp3 -ctrl cf_net > tmp/c_sp3orb")
        # else:
            # cmd_sp3orb_p=f"{self.bin_panda}/sp3orb {self.ac}{t.gwk()}{t.gwkd()}.sp3 -ctrl cf_net > tmp/c_sp3orb"
        return cmd_sp3orb_p

    def cmd_sp3orb_pk(self,t):
        cmd_sp3orb_pk=f"{self.bin_panda}/sp3orb kin_{t.year():04}{t.doy():03}_{self.leosat} -ctrl cf_net > tmp/c_sp3{self.rec}"
        return cmd_sp3orb_pk

    def cmd_Gspp(self,obs,t):
        cmd_Gspp=f"{self.bin_panda}/Gspp {obs} G brdm{t.doy():03}0.{t.str_yr()}p > tmp/c_spp"
        return cmd_Gspp

    def cmd_findkin(self,work_dir,kin):
        cmd_findkin=f"{self.bin_panda}/findkin {work_dir} {kin} > temp_line"
        return cmd_findkin

    def cmd_jday(self,doy,year):
        cmd_jday=f"{self.bin_panda}/jday {doy} {year} > Julian"
        return cmd_jday

    def cmd_oi_p(self):
        cmd_oi_p=f"{self.bin_panda}/oi cf_net ics_{t.year():04}{t.doy():03}_{self.leosat} > tmp/c_preoi"
        return cmd_oi_p
    
    def cmd_oi_pf(self,t):
        cmd_oi_pf=f"{self.bin_panda}/oi cf_net ics_{t.year():04}{t.doy():03}_{self.leosat} > tmp/c_oi_fix"
        print (cmd_oi_pf)
        return cmd_oi_pf
        
    def cmd_extkin(self,pos):
        cmd_extkin=f"{self.bin_panda}/extkin {pos} -ctrl cf_net > tmp/c_extkin"
        return cmd_extkin

    def cmd_lsq_p(self):
        cmd_lsq_p=f"{self.bin_panda}/lsq cf_net -outneq yes -ambcon no > tmp/c_lsq_kin_1"
        return cmd_lsq_p

    def cmd_lsq_pf(self):
        cmd_lsq_pf=f"{self.bin_panda}/lsq cf_net -outneq yes -ambcon no > tmp/c_lsq_fix"
        return cmd_lsq_pf

    def cmd_extclk(self,t):
        cmd_extclk=f"/{self.bin_panda}/extclk res_{t.year():04}{t.doy():03} -out rec_{t.year():04}{t.doy():03} -type AR > tmp/c_extclk_AR_1"
        return cmd_extclk

    def cmd_extkin2(self,leo,t,num):
        cmd_extkin2=f"{self.bin_panda}/extkin res_{t.year():04}{t.doy():03} -ctrl cf_net -vel > {leo}_{t.doy():03}_kin{num}"
        return cmd_extkin2

    def cmd_edtres(self,t):
        cmd_edtres=f"{self.bin_panda}/edtres res_{t.year():04}{t.doy():03} -sum sum_{t.year():04}{t.doy():03} -jump 100 -bad 100 -nshort 600 > tmp/c_edtres_1"
        return cmd_edtres
    
    def cmd_edtres2(self,t):
        cmd_edtres2=f"{self.bin_panda}/edtres res_{t.year():04}{t.doy():03} -sum sum_{t.year():04}{t.doy():03} -jump 80 -bad 80 -nshort 600 > tmp/c_edtres_2"
        return cmd_edtres2

    def cmd_orbfit(self,t,circle):
        t_post=t+1
        if circle == 0:
            cmd_orbfit=f"{self.bin_panda}/orbfit orb_{t.year():04}{t.doy():03}_{self.leosat} -sp3 {self.rec}{t_post.doy():03}0.sp3 -ctrl cf_orbdif -nofit -trans STRD > save_panda/orbfit_kin"
        else:
            cmd_orbfit=f"{self.bin_panda}/orbfit orb_{t.year():04}{t.doy():03}_{self.leosat} -sp3 {self.rec}{t_post.doy():03}0.sp3 -ctrl cf_orbdif -nofit -trans STRD > save_panda/orbfit_{circle}"
        print (cmd_orbfit)
        return cmd_orbfit

    def cmd_orbsp3(self,t):
        cmd_orbsp3=f"{self.bin_panda}/orb2sp3 orb_{t.year():04}{t.doy():03}_{self.leosat} -sp3 orb_{t.year():04}{t.doy():03}_{self.leosat}_sgg -ctrl cf_net -intv 10"
        return cmd_orbsp3

    def cmd_ambfix(self):
        cmd_ambfix=f"{self.bin_panda}/ambfix cf_net > tmp/c_ambfix"
        return cmd_ambfix

if __name__ == "__main__":
    t=gnss_time(2017,6)
    command=cmd_leo()
    pre=command.cmd_presrif(t)
    print (pre)
    #print (command.cmd_Gspp('grac2220.19o',t))
    #print (command.cmd_extkin2('grace-c',t,1))

    
