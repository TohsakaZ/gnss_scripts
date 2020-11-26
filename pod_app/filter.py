#-*- coding-f:utf-8 -*-

import os
import sys
import logging
import linecache
import operator
import pandas as pd
from  collections import Counter
from pod_app.pod_config import read_config
from utils.gnss_time import gnss_time
from utils.file_operation import removefile

logger = logging.getLogger("main.pod_process")
dir,info=read_config()

class one_epoch():
    def __init__(self):
        self.epoch=''
        self.count=0
        self.lc=[]
        self.pc=[]
        self.sat=[]
        self.sta=[]
        
class filter_pod():
    def __init__(self, *args):
        try:
            args = [tar for tar in args]
        except Exception as e:
            raise ValueError("Input arugments error!")
        self.t=''
        self.work_dir=''
        self.log_dir=''
        self.obs_dir=''
        self.syschar=''
        
        if len(args) == 2:
            self.t=args[0]
            self.work_dir=args[1]['project']
            self.log_dir=f"{args[1]['log']}/{self.t.year():04}/{self.t.doy():03}"
            self.obs_dir=f"{args[1]['obs']}/{self.t.year():04}/{self.t.doy():03}"  
            self.hour=0
            self.end_hour=23
        elif len(args) == 4:
            self.t=args[0]
            self.log_dir=args[1]
            self.obs_dir=args[2]
            self.work_dir=args[3]
            self.hour=0
            self.end_hour=23
        elif len(args) == 5:
            self.t=args[0]
            self.log_dir=args[1]
            self.obs_dir=args[2]
            self.work_dir=args[3]
            self.hour=args[4]
            self.end_hour=self.hour-1
        elif len(args) == 6:
            self.t=args[0]
            self.log_dir=args[1]
            self.obs_dir=args[2]
            self.work_dir=args[3]
            self.hour=args[4]
            self.end_hour=args[5]
        else:
            raise ValueError("Wrong input number, input 2 or 4 arguments!")
    
    def filter_res(self,loop):
        resFile=f"{self.work_dir}/backup/recover_{loop}"
        if not os.path.exists(resFile):
            resFile = f"{self.work_dir}/recover"
        SAT=[]
        SITE=[]
        pc_res=[]
        lc_res=[]
        EPOCH=[]
        
        with open(resFile,'r') as foo:
            for line in foo.readlines():
                if 'RES' in line:
                    EPOCH.append(line[11:30])
                    SITE.append(line[39:43])
                    SAT.append(line[48:51])
                    if line[57:59]=='PC':
                        if not '*' in line[83:89]:
                            pc_res.append(float(line[83:89]))
                        else:
                            pc_res.append(100000000.0)
                    elif line[57:59]=='LC':
                        if not '*' in line[83:89]:
                            lc_res.append(float(line[83:89]))
                        else:
                            lc_res.append(100000000.0)
        sat=[]
        site=[]
        epoch=[] 
        for i in range(len(EPOCH)-1):
            if SAT[i+1]== SAT[i] and SITE[i+1]==SITE[i]:
                if i%2==0:
                    epoch.append(EPOCH[i])
                    sat.append(SAT[i])
                    site.append(SITE[i])
        set(epoch)
        COUNT=[]
        lei=[]
        if self.hour == 0:
            epoch_list=pd.date_range(f'{self.t.year():04}-{self.t.month():02}-{self.t.day():02} 00:00:00', f'{self.t.year():04}-{self.t.month():02}-{self.t.day():02} {self.end_hour:02}:55:00', freq= '5min')
        else:
            gnss_t=self.t+1
            epoch_list=pd.date_range(f'{self.t.year():04}-{self.t.month():02}-{self.t.day():02} {self.hour:02}:00:00', f'{gnss_t.year():04}-{gnss_t.month():02}-{gnss_t.day():02} {self.end_hour:02}:55:00', freq= '5min')
        for i in range(len(epoch_list)):
            COUNT.append(epoch.count(str(epoch_list[i])))
            lei.append(one_epoch())
            lei[i].epoch=str(epoch_list[i])

        count_index_start,count_index_end=sum_index(COUNT)

        for i in range(len(epoch_list)):
            for j in range(count_index_start[i],count_index_end[i]):
                lei[i].lc.append(lc_res[j])
                lei[i].pc.append(pc_res[j])
                lei[i].sat.append(sat[j])
                lei[i].sta.append(site[j])
        
        pc_thres = 10
        lc_thres = 0.3
        big_sat_pc=[]
        big_sta_pc=[]
        big_sat_lc=[]
        big_sta_lc=[]

        bad_sat_pc=[]
        bad_sta_pc=[]
        bad_sat_lc=[]
        bad_sta_lc=[]
        for i in range(len(epoch_list)):
            this_epoch,max_lc,max_pc,index_max_lc,index_max_pc=find_max_res(lei[i])
            if max_pc != 0 and max_lc != 0:
                bad_sat_pc.append(lei[i].sat[index_max_pc])
                bad_sta_pc.append(lei[i].sta[index_max_pc])
                bad_sat_lc.append(lei[i].sat[index_max_lc])
                bad_sta_lc.append(lei[i].sta[index_max_lc])
                #print (this_epoch,lei[i].sat[index_max_lc],lei[i].sta[index_max_lc],max_lc)
                #print (this_epoch,lei[i].sat[index_max_pc],lei[i].sta[index_max_pc],max_pc)
            
            if max_lc >= lc_thres:
                that_epoch,big_sat,big_sta=find_over_thres(lei[i],'lc',lc_thres,pc_thres)
                big_sat_lc = big_sat_lc + big_sat
                big_sta_lc = big_sta_lc + big_sta
                #print (that_epoch,big_sat,big_sta) 
            if max_pc >= pc_thres:
                that_epoch,big_sat,big_sta=find_over_thres(lei[i],'pc',lc_thres,pc_thres)
                big_sat_pc = big_sat_pc + big_sat
                big_sta_pc = big_sta_pc + big_sta
                #print (that_epoch,big_sat,big_sta)     
        #print (big_sat_lc,big_sta_lc)  
        #print (len(big_sat_lc),len(big_sta_lc))   
        #print (big_sat_pc,big_sta_pc)
        #print (len(big_sat_pc),len(big_sta_pc))

        '''find satellite or sation whose lc or pc bigger than given threshold by frequency'''
        #remove_sat_pc = find_freq_ove_thres(big_sta_pc)
        #remove_sta_pc = find_freq_ove_thres(big_sta_lc)
        #remove_sat_lc = find_freq_ove_thres(big_sat_pc)
        #remove_sta_lc = find_freq_ove_thres(big_sat_lc)
        remove_sat_pc,remove_sta_pc,remove_sat_lc,remove_sta_lc = find_max_freq(big_sta_pc,big_sta_lc,big_sat_pc,big_sat_lc,thres=True)
        #find_max_freq(bad_sta_pc,bad_sta_lc,bad_sat_pc,bad_sat_lc)

        #for i in range(288):
        #    this_epoch,max_lc,max_pc,index_max_lc,index_max_pc=find_max_res(lei[i])
        #    if max_sat_pc == lei[i].sat[index_max_pc]:
        #        print ('pc for sat : ',this_epoch,lei[i].sat[index_max_pc],lei[i].sta[index_max_pc],max_pc)
        #    if max_sat_lc == lei[i].sat[index_max_lc]:
        #        print ('lc for sat : ',this_epoch,lei[i].sat[index_max_lc],lei[i].sta[index_max_lc],max_lc)
        #    if max_sta_pc == lei[i].sta[index_max_pc]:
        #        print ('pc for sta : ',this_epoch,lei[i].sat[index_max_pc],lei[i].sta[index_max_pc],max_pc)
        #    if max_sta_lc == lei[i].sta[index_max_lc]:
        #        print ('lc for sta : ',this_epoch,lei[i].sat[index_max_lc],lei[i].sta[index_max_lc],max_lc)

        #find_max_cons(bad_sta_pc,'sat')
        #find_max_cons(bad_sta_lc,'sta')
        #find_max_cons(bad_sat_pc,'sat')
        #find_max_cons(bad_sat_lc,'sat')
        '''find satellite or sation whose lc or pc bigger than given threshold by consecutive'''
        con_sta_pc = find_max_cons(big_sta_pc,'sat')
        con_sta_lc = find_max_cons(big_sta_lc,'sta')
        con_sat_pc = find_max_cons(big_sat_pc,'sat')
        con_sat_lc = find_max_cons(big_sat_lc,'sat')
        return remove_sat_pc,remove_sta_pc,remove_sat_lc,remove_sta_lc,con_sta_pc,con_sta_lc,con_sat_pc,con_sat_lc

    def filter_brd(self):
        orbfit_file=f"{self.work_dir}/orbfit{self.t.year():04}{self.t.doy():03}"
        if os.path.exists(orbfit_file):
            orbfitFile=orbfit_file
        elif os.path.exists(orbfit_file[:-7]):
            orbfitFile=f"{self.work_dir}/orbfit"
        else:
            orbfitFile=f"{self.work_dir}/orbdif{self.t.year():04}{self.t.doy():03}"
        
        tmp=f"{self.work_dir}/orbfit_rms"
        if os.path.exists(tmp):
            os.system(f'rm {tmp}')

        os.system(f"tail -n 2 {orbfitFile} > {tmp}")
        line1 = linecache.getline(tmp,1)
        line2 = linecache.getline(tmp,2)
        
        str1=line1.split(' ')
        str2=line2.split(' ')
        sat=[]  
        rms=[]
        badsat=[]

        strr1=[]
        strr2=[]
        for strr in str1:
            if strr != '' and strr != '\n':
                strr1.append(strr.replace("\n",""))
        for strr in str2:
            if strr != '' and strr != '\n':
                strr2.append(strr.replace("\n",""))       

        for i in range(1,len(strr2)):
            if strr1 != '' and len(strr2[i]) < 5:
                sat.append(strr1[i])
            else:
                badsat.append(strr1[i+1])
            if strr2 != '' and len(strr2[i]) < 5:
                rms.append(strr2[i])
        logger.info (f"Filter_brd: badsat: {badsat} in orbfit!")
        for ss in badsat:
            remove_sat(ss)
        removefile(tmp)
        return badsat
            
    def filter_log(self,pod_pro='great',max_thread=4):
        #delete bad log files and obs files
        if os.path.exists(self.log_dir):
            os.chdir(self.log_dir)
            logFiles = [f for f in os.listdir(self.log_dir) if os.path.splitext(f)[1]=='.log']
            log_Files = []
            target_str='GOOD'
            count=0

            if os.path.exists(f'{self.log_dir}/tmp'):
                removefile(f'{self.log_dir}/tmp')

            if pod_pro == 'panda':
                log_Files = [f for f in os.listdir(self.log_dir) if os.path.splitext(f)[1]==f'.{self.t.str_yr()}o_log']
                if len(logFiles)>=70:        
                    for i in range(len(log_Files)):
                        os.system(f"grep '{target_str}' {self.log_dir}/{log_Files[i]} > {self.log_dir}/tmp")
                        with open(f'{self.log_dir}/tmp','r') as foo:
                            for line in foo.readlines():
                                if not target_str in line:
                                    removefile(f"{self.log_dir}/{logFiles[i]}")
                                    removefile(f"{self.log_dir}/{log_Files[i]}")
                                    logger.info (f"Filter_log: Remove bad log file {logFiles[i]}!")
                                else:
                                    count=count+1
                    logger.info(f"Filter_log: {count} valid obs and log files!")
                    logger.info(f"Filter_log: {len(log_Files)-count} sites are delete!")
                    removefile(f"{self.log_dir}/tmp")
                else:
                    os.system(f"rm -r {self.log_dir}")
            else:
                good_sta=[]
                all_sta=[]
                for f in logFiles:
                    all_sta.append(f[0:4])

                for i in range(max_thread):
                    log_Files.append(f"great_turboedit.app.log_{i}") 

                for i in range(max_thread):
                    os.system(f"grep '{target_str}' {self.log_dir}/{log_Files[i]} >> {self.log_dir}/tmp")
                with open(f'{self.log_dir}/tmp','r') as foo:
                    for line in foo.readlines():
                        if target_str in line:
                            good_sta.append(line[58:62].lower())
                            count = count+1
            
                for sta in all_sta:
                    if not sta in good_sta:
                        count=count-1
                        removefile(f"{self.log_dir}/{sta}{self.t.doy():03}0.{self.t.str_yr()}o.log")
                        logger.info (f"Filter_log: Remove bad log file {sta}{self.t.doy():03}0.{self.t.str_yr()}o.log!")
                logger.info(f"Filter_log: {count} valid obs and log files!")
                logger.info(f"Filter_log: {len(logFiles)-count} sites are delete!")
                removefile(f"{self.log_dir}/tmp")
        else:
            logger.error(f"No log files for {self.t.year():04} {self.t.doy():03}!")

    def filter_obs(self):    
        #delete sites without log files
        if os.path.exists(self.obs_dir):
            obsFiles=[f for f in os.listdir(self.obs_dir) if os.path.splitext(f)[1]==f'.{self.t.str_yr()}o']
            logFiles=[]

            for i in range(len(obsFiles)):
                logFiles.append(f"{obsFiles[i]}.log")
                if not os.path.exists(f"{self.log_dir}/{logFiles[i]}"):
                    logger.info(f"Filter_obs: remove {obsFiles[i]} for no log files!")
                    removefile(f"{self.obs_dir}/{obsFiles[i]}")
                #if not os.path.exists(f"{self.obs_dir}/{obsFiles[i]}.orig"):
                #    '''this is for delete obs file trimcor failed'''
                #    removefile(f"{self.obs_dir}/{obsFiles[i]}")
        else:
            logger.error(f"Filter_obs: no obs files for {self.t.year():04} {self.t.doy():03}!")
    
    def filter_clockrepair(self):
        '''delete obs files for clock repair failed'''
        logFile = self.obs_dir + '/great_clockrepair.app_log'
        count = 0
        if os.path.exists(self.obs_dir) and os.path.exists(logFile):
            with open(logFile) as f:
                lines = f.readlines()
                for i in range(len(lines)):
                    if 'Run Turboedit at' in lines[i]:
                        if 'normal end' in lines[i+2] or 'normal end' in lines[i+3]:
                            pass
                        else:
                            obsFiles = f'{lines[i][-5:-1].lower()}{self.t.doy():03}0.{self.t.str_yr()}o'
                            remove_sat(f"{self.obs_dir}/{obsFiles}")
                            count = count + 1
            logger.info(f"Filter_clockrepair: remove {count} obs files for clock repair failed!")
        else:
            logger.error(f"Filter_clockrepair: no obs files for {self.t.year():04} {self.t.doy():03} or no great_clockrepair.app_log file!")

    def filter_rms(self,loop):
        '''mainly use for post process'''
        des_dir=f'{self.work_dir}/backup'
        fname=f'{des_dir}/orbdif_{loop}'
        if loop == 3:
            fname=f'{des_dir}/orbdif_float'

        tmp=f"{des_dir}/rms_{loop}"
        if os.path.exists(tmp):
            os.system(f'rm {tmp}')
        if os.path.exists(fname):
            os.system(f"tail -n 7 {fname} > {tmp}")
            os.system(f"sed  -i 's/[ ][ ]*/ /g' {tmp}")

            line6 = linecache.getline(tmp,6)
            line7 = linecache.getline(tmp,7)
            str1=line6.split(' ')
            str2=line7.split(' ')

            sat=[]  
            rms=[]
            for i in range(1,len(str2)):
                strr2=str2[i].replace('\n','')
                strr1=str1[i].replace('\n','')
                sat.append(strr1)
                rms.append(int(strr2))
    
            #filter by rms
            badrms=[]
            badsat=[]
            if loop==1:
                for i in range(1,len(sat)):
                    if rms[i]>=3*rms[0]:
                        badrms.append(rms[i])
                        badsat.append(sat[i])
                    elif rms[i]>=130 and 'G' in sat[i] :
                        badrms.append(rms[i])
                        badsat.append(sat[i])
                    elif rms[i]>=150 and 'E' in sat[i] :
                        badrms.append(rms[i])
                        badsat.append(sat[i])
            elif loop==2:
                for i in range(1,len(sat)):
                    if rms[i]>=2*rms[0]:
                        badrms.append(rms[i])
                        badsat.append(sat[i])
                    elif rms[i]>=100 and 'G' in sat[i] :
                        badrms.append(rms[i])
                        badsat.append(sat[i])
                    elif rms[i]>=100 and 'E' in sat[i] :
                        badrms.append(rms[i])
                        badsat.append(sat[i])
                    elif rms[i]>=110 and 'R' in sat[i] :
                        badrms.append(rms[i])
                        badsat.append(sat[i])
            elif loop==3:
                for i in range(1,len(sat)):
                    if rms[i]>=100:
                        badrms.append(rms[i])
                        badsat.append(sat[i])
            logger.info(f"Filter_rms: this is the {loop}st loop: {badsat} {badrms}")
        else:
            badrms=[]
            badsat=[]
            logger.info("Filter_rms: no orbdif file!")
        return badsat,badrms
    
    def delete_bad_sat(self,loop):
        if loop == 1:
            badsat1,badrms1=self.filter_rms(1)      
            for i in range(len(badsat1)):
                remove_sat(badsat1[i])    
                logger.info(f"Filter_rms: Delete bad satellite (rms) {badsat1[i]} of {badrms1[i]} in the 1st loop")
        elif loop == 2:
            #badsat1,badrms1=self.filter_rms(1)
            badsat2,badrms2=self.filter_rms(2)
            #BADRMS=badrms1+badrms2
            #BADSAT=badsat1+badsat2
            for i in range(len(badsat2)):
                remove_sat(badsat2[i])
                logger.info(f"Filter_rms: Delete bad satellite (rms) {badsat2[i]} of {badrms2[i]} in the 2nd loop")
        elif loop == 3:
            badsat3,badrms3=self.filter_rms(3)
            for i in range(len(badsat3)):
                remove_sat(badsat3[i])
                logger.info(f"Filter_rms: Delete bad satellite (rms) {badsat3[i]} of {badrms3[i]} in the 3rd loop")

    def get_rinex_version(self):
        if os.path.exists(self.obs_dir):
            obsFiles=[f for f in os.listdir(self.obs_dir) if os.path.splitext(f)[1]==f'.{self.t.str_yr()}o']
            for i in range(len(obsFiles)):
                the_line = linecache.getline(f"{self.obs_dir}/{obsFiles[i]}", 1)
                ver_rnxo=float(the_line[5:9])
                if ver_rnxo < 3.0:
                    logger.info(f"Translate {obsFiles[i]} of {ver_rnxo} to 3.0.....")
                    os.system(f"{dir['bin_pod']}/gfzrnx_lx -vo 3 -finp {self.obs_dir}/{obsFiles[i]} -fout {self.obs_dir}/{obsFiles[i]}_new")
                    removefile(f"{self.obs_dir}/{obsFiles[i]}")
                    os.system(f"mv {self.obs_dir}/{obsFiles[i]}_new {self.obs_dir}/{obsFiles[i]}")
        else:
            logger.error(f"No obs files for {self.t.year():04} {self.t.doy():03}!")

def remove_sat(sat):
    if sat =='C12' or sat == 'C22':
        if not os.path.exists('xml'):
            sysFiles = ['preedit.xml','oi.xml','orbfit.xml','orbdif.xml','pod.xml','pod_1.xml','pod_fix.xml','ambfix.xml','gns_pod.xml']
            for f in sysFiles:
                os.system(f"sed -i 's\{sat} \   \g' {f}")
                logger.info(f"remove {sat} in {f}!")
            #os.system(f"sed -i 's\{sat} \   \g' preedit.xml")
            #os.system(f"sed -i 's\{sat} \   \g' orbfit.xml")
            #os.system(f"sed -i 's\{sat} \   \g' pod_fix.xml")
            #os.system(f"sed -i 's\{sat} \   \g' ambfix.xml")
            #os.system(f"sed -i 's\{sat} \   \g' pod_1.xml")
            #os.system(f"sed -i 's\{sat} \   \g' oi.xml")
            #os.system(f"sed -i 's\{sat} \   \g' pod.xml")
            #os.system(f"sed -i 's\{sat} \   \g' orbdif.xml")
            #os.system(f"sed -i 's\{sat} \   \g' gns_pod.xml")
        else:
            os.system(f"sed -i 's\{sat} \   \g' xml/preedit.xml")
            os.system(f"sed -i 's\{sat} \   \g' xml/oi.xml")
            os.system(f"sed -i 's\{sat} \   \g' xml/orbfit.xml")
            os.system(f"sed -i 's\{sat} \   \g' xml/pod_fix.xml")
            os.system(f"sed -i 's\{sat} \   \g' xml/ambfix.xml")
            os.system(f"sed -i 's\{sat} \   \g' xml/pod_1.xml")
            os.system(f"sed -i 's\{sat} \   \g' xml/pod.xml")
            os.system(f"sed -i 's\{sat} \   \g' xml/orbdif.xml")       
            os.system(f"sed -i 's\{sat} \   \g' xml/gns_pod.xml")      
    elif sat != 'G08':
        if not os.path.exists('xml'):
            sysFiles = ['preedit.xml','oi.xml','orbfit.xml','orbdif.xml','pod.xml','pod_1.xml','pod_fix.xml','ambfix.xml','gns_pod.xml']
            for f in sysFiles:
                os.system(f"sed -i 's\{sat} \   \g' {f}")
                logger.info(f"remove {sat} in {f}!")
            #os.system(f"sed -i 's\{sat}\   \g' preedit.xml")
            #os.system(f"sed -i 's\{sat}\   \g' oi.xml")
            #os.system(f"sed -i 's\{sat}\   \g' orbfit.xml")
            #os.system(f"sed -i 's\{sat}\   \g' pod_fix.xml")
            #os.system(f"sed -i 's\{sat}\   \g' ambfix.xml")
            #os.system(f"sed -i 's\{sat}\   \g' pod_1.xml")
            #os.system(f"sed -i 's\{sat}\   \g' pod.xml")
            #os.system(f"sed -i 's\{sat}\   \g' oi.xml")
            #os.system(f"sed -i 's\{sat}\   \g' orbdif.xml")
            #os.system(f"sed -i 's\{sat}\   \g' gns_pod.xml")
        else:
            os.system(f"sed -i 's\{sat}\   \g' xml/preedit.xml")
            os.system(f"sed -i 's\{sat}\   \g' xml/oi.xml")
            os.system(f"sed -i 's\{sat}\   \g' xml/orbfit.xml")
            os.system(f"sed -i 's\{sat}\   \g' xml/pod_fix.xml")
            os.system(f"sed -i 's\{sat}\   \g' xml/ambfix.xml")
            os.system(f"sed -i 's\{sat}\   \g' xml/pod_1.xml")
            os.system(f"sed -i 's\{sat}\   \g' xml/pod.xml")
            os.system(f"sed -i 's\{sat}\   \g' xml/oi.xml")
            os.system(f"sed -i 's\{sat}\   \g' xml/orbdif.xml")    
            os.system(f"sed -i 's\{sat}\   \g' xml/gns_pod.xml")       

def remove_sta(sta):
    if not os.path.exists('xml'):
        sysFiles = ['preedit.xml','oi.xml','orbfit.xml','orbdif.xml','pod.xml','pod_1.xml','pod_fix.xml','ambfix.xml','gns_pod.xml']
        for f in sysFiles:
            os.system(f"sed -i 's\{sta.upper()} \   \g' {f}")
            os.system(f"sed -i '/{sta.lower()}/d' {f}")
            logger.info(f"remove {sta} in {f}!")
        #os.system(f"sed -i 's\{sta.upper()} \   \g' preedit.xml")
        #os.system(f"sed -i 's\{sta.upper()} \   \g' oi.xml")
        #os.system(f"sed -i 's\{sta.upper()} \   \g' orbfit.xml")
        #os.system(f"sed -i 's\{sta.upper()} \   \g' pod_fix.xml")
        #os.system(f"sed -i 's\{sta.upper()} \   \g' ambfix.xml")
        #os.system(f"sed -i 's\{sta.upper()} \   \g' pod_1.xml")
        #os.system(f"sed -i 's\{sta.upper()} \   \g' pod.xml")
        #os.system(f"sed -i 's\{sta.upper()} \   \g' pce.xml")
        #os.system(f"sed -i 's\{sta.upper()} \   \g' gns_pod.xml")

        #os.system(f"sed -i '/{sta.lower()}/d' preedit.xml")
        #os.system(f"sed -i '/{sta.lower()}/d' oi.xml")
        #os.system(f"sed -i '/{sta.lower()}/d' orbfit.xml")
        #os.system(f"sed -i '/{sta.upper()}/d' pod_fix.xml")
        #os.system(f"sed -i '/{sta.upper()}/d' ambfix.xml")
        #os.system(f"sed -i '/{sta.upper()}/d' pod_1.xml")
        #os.system(f"sed -i '/{sta.lower()}/d' ambfix.xml")
        #os.system(f"sed -i '/{sta.lower()}/d' pod.xml")
        #os.system(f"sed -i '/{sta.lower()}/d' pce.xml")
        #os.system(f"sed -i '/{sta.lower()}/d' editres_1.xml")
        #os.system(f"sed -i '/{sta.lower()}/d' editres_2.xml")
        #os.system(f"sed -i '/{sta.lower()}/d' gns_pod.xml")
    else:
        os.system(f"sed -i 's\{sta.upper()} \   \g' xml/preedit.xml")
        os.system(f"sed -i 's\{sta.upper()} \   \g' xml/oi.xml")
        os.system(f"sed -i 's\{sta.upper()} \   \g' xml/orbfit.xml")
        os.system(f"sed -i 's\{sta.upper()} \   \g' xml/pod_fix.xml")
        os.system(f"sed -i 's\{sta.upper()} \   \g' xml/ambfix.xml")
        os.system(f"sed -i 's\{sta.upper()} \   \g' xml/pod_1.xml")
        os.system(f"sed -i 's\{sta.upper()} \   \g' xml/pod.xml")
        os.system(f"sed -i 's\{sta.upper()} \   \g' xml/pce.xml")
        os.system(f"sed -i 's\{sta.upper()} \   \g' xml/gns_pod.xml")

        os.system(f"sed -i '/{sta.upper()}/d' xml/preedit.xml")
        os.system(f"sed -i '/{sta.upper()}/d' xml/oi.xml")
        os.system(f"sed -i '/{sta.upper()}/d' xml/orbfit.xml")
        os.system(f"sed -i '/{sta.upper()}/d' xml/pod_fix.xml")
        os.system(f"sed -i '/{sta.upper()}/d' xml/ambfix.xml")
        os.system(f"sed -i '/{sta.upper()}/d' xml/pod_1.xml")
        os.system(f"sed -i '/{sta.lower()}/d' xml/ambfix.xml")
        os.system(f"sed -i '/{sta.lower()}/d' xml/pod.xml")
        os.system(f"sed -i '/{sta.lower()}/d' xml/pce.xml")     
        os.system(f"sed -i '/{sta.lower()}/d' xml/editres_1.xml")    
        os.system(f"sed -i '/{sta.lower()}/d' xml/editres_2.xml") 
        os.system(f"sed -i '/{sta.lower()}/d' xml/gns_pod.xml")  

def find_max_res(epoch_res):
    if len(epoch_res.lc) != 0 and len(epoch_res.pc) != 0:
        max_lc=max(epoch_res.lc)
        index_max_lc=epoch_res.lc.index(max_lc)
        max_pc=max(epoch_res.pc) 
        index_max_pc=epoch_res.pc.index(max_pc)
        return epoch_res.epoch,max_lc,max_pc,index_max_lc,index_max_pc
    else:
        return epoch_res.epoch,0,0,0,0

def sort_lis(lis):
    a = dict(Counter(lis))
    sort_lis = sorted(a.items(), key=operator.itemgetter(1),reverse=True)
    return sort_lis

def find_freq_ove_thres(lis):
    remove_list = []
    ### by change the freq_thres to change the weight
    freq_thres = 20
    lis_sort = sort_lis(lis)
    for i in range(len(lis_sort)):
        if lis_sort[i][1] > freq_thres:
            remove_sat(lis_sort[i][0])
            remove_list.append(lis_sort[i][0])
            logger.info (f'Filter_res: find_freq_ove_thres: remove {lis_sort[i][0]} for lc {lis_sort[i][1]} times!')
    return remove_list
    
def find_max_freq(bad_sta_pc,bad_sta_lc,bad_sat_pc,bad_sat_lc,thres=False):
    if len(bad_sta_pc) != 0:
        max_sta_pc = max(bad_sta_pc,key=bad_sta_pc.count)
    else:
        max_sta_pc = 'nan'
    if len(bad_sta_lc) != 0:
        max_sta_lc = max(bad_sta_lc,key=bad_sta_lc.count)
    else:
        max_sta_lc = 'nan'
    if len(bad_sat_pc) != 0:
        max_sat_pc = max(bad_sat_pc,key=bad_sat_pc.count)
    else:
        max_sat_pc = 'nan'
    if len(bad_sat_lc) != 0:
        max_sat_lc = max(bad_sat_lc,key=bad_sat_lc.count)
    else:
        max_sat_lc = 'nan'
    set(bad_sat_pc)
    set(bad_sat_lc)
    set(bad_sta_pc)
    set(bad_sta_lc)
    #logger.info (f'Filter_res: find_max_freq: pc for satllite: {max_sat_pc} , {bad_sat_pc.count(max_sat_pc)} times!')
    #logger.info (f'Filter_res: find_max_freq: pc for station : {max_sta_pc}, {bad_sta_pc.count(max_sta_pc)} times!')
    #logger.info (f'Filter_res: find_max_freq: lc for satllite: {max_sat_lc} , {bad_sat_lc.count(max_sat_lc)} times!')
    #logger.info (f'Filter_res: find_max_freq: lc for station : {max_sta_lc}, {bad_sta_lc.count(max_sta_lc)} times!')
    if thres:
        freq = 20
        logger.info ('Filter_res: find_max_freq for threshold......')
    else:
        freq = 30
        logger.info ('Filter_res: find_max_freq for frequency......')
    
    remove_sat_pc = 'nan'
    remove_sat_lc = 'nan'
    remove_sta_pc = 'nan'
    remove_sta_lc = 'nan'

    if bad_sat_pc.count(max_sat_pc) >= freq:
        remove_sat_pc = max_sat_pc
        remove_sat(remove_sat_pc)
        logger.info (f'Filter_res: find_max_freq: remove satllite: {remove_sat_pc} for pc {bad_sat_pc.count(remove_sat_pc)} times!')
    if bad_sat_lc.count(max_sat_lc) >= freq:
        remove_sat_lc = max_sat_lc
        remove_sat(remove_sat_lc)
        logger.info (f'Filter_res: find_max_freq: remove satllite: {remove_sat_lc} for lc {bad_sat_lc.count(remove_sat_lc)} times!')
    if bad_sta_lc.count(max_sta_lc) >= freq:     
        remove_sta_lc = max_sta_lc
        remove_sta(remove_sta_lc)
        logger.info (f'Filter_res: find_max_freq: remove station: {remove_sta_lc} for lc {bad_sta_lc.count(remove_sta_lc)} times!')
    if bad_sta_pc.count(max_sta_pc) >= freq:  
        remove_sta_pc = max_sta_pc
        remove_sta(remove_sta_pc)
        logger.info (f'Filter_res: find_max_freq: remove station: {remove_sta_pc} for pc {bad_sta_pc.count(remove_sta_pc)} times!')
    
    return remove_sat_pc,remove_sta_pc,remove_sat_lc,remove_sta_lc

def sum_index(count):
    count_end=[]
    count_start=[]
    for i in range(len(count)):
        count_end.append(0)
        count_start.append(0)
    for i in range(len(count)):
        if i==0:
            count_end[0]=count[0]
            count_start[0]=0
        else:
            count_end[i]=count_end[i-1]+count[i]
            count_start[i]=count_end[i-1]
    return count_start,count_end

def find_max_cons(bad_sta_pc,tar_type):
    dict1={}
    if len(bad_sta_pc) > 0:
        for i in set(bad_sta_pc):
            dict1[i]=1

        for i in range(len(bad_sta_pc)):
            count = 1
            for j in range(i+1,len(bad_sta_pc)):
                if bad_sta_pc[i] == bad_sta_pc[j]:
                    count += 1
                    if dict1.get(bad_sta_pc[i]) <= count:
                        dict1[bad_sta_pc[i]]=count
                else:
                    break

        value=max(dict1, key=dict1.get)
        num=dict1[value]
        #logger.info(f"Filter_res: find_max_consecutive: {value} presents consecutively {num} times!")
        if num >= 20:
            if tar_type == 'sat':
                remove_sat(value)
            else:
                remove_sta(value)
            logger.info(f"Filter_res: find_max_consecutive: remove {value} for res too big consecutively {num} times!")
            return value
        else:
            return 'nan'
    else:
        return 'nan'

def find_over_thres(epoch_res,tar_type,lc_thres=0.3,pc_thres=10):
    big_sat_epoch = []
    big_sta_epoch = []

    if tar_type == 'pc':
        selected = [x for x in epoch_res.pc if x > pc_thres] 
    elif tar_type == 'lc':
        selected = [x for x in epoch_res.lc if x > lc_thres] 
    if len(selected) > 0:
        for ss in selected:
            if tar_type == 'lc':
                index_max=epoch_res.lc.index(ss)
            elif tar_type == 'pc':
                index_max=epoch_res.pc.index(ss)
            big_sat = epoch_res.sat[index_max]
            big_sta = epoch_res.sta[index_max]
            big_sat_epoch.append(big_sat)
            big_sta_epoch.append(big_sta)
            #logger.info(f"Filter_res: find_over_thres_{tar_type}: {epoch_res.epoch} {big_sat} for res bigger than given threshold!")
            #logger.info(f"Filter_res: find_over_thres_{tar_type}: {epoch_res.epoch} {big_sta}  for res bigger than given threshold!")         
    else:
        pass
        #logger.info(f"Filter_res: find_over_thres_{tar_type}: {epoch_res.epoch} This is a good epoch!")
    return epoch_res.epoch,big_sat_epoch,big_sta_epoch