
import os
import logging
import time
import xml.etree.ElementTree as et
from leo_app.leo_config import leo_config,leo_trans
from utils.file_operation import read_sitelist,copyfile,removefile,movefile,create_dir,compressfile
from utils.gnss_file import bia_file,sp3_file,nav_file,clk_file,leo_slr_file,leo_file,upd_file
from utils.run import run
from utils.transport import upload

logger = logging.getLogger("main")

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

class leo_pod():
    def __init__(self,time,leosat,config,cmd):
        self.t = time
        self.config = config
        self.cmd = cmd
        self.leoname = leosat

        #project
        self.satsys = self.config.satsys()
        self.leolong,self.slrname = leo_trans(self.leoname)
        self.ac = self.config.ac()
        self.amb_mode = self.config.amb_mode()
        self.upd = self.config.upd()
        self.syschar,self.syslist=sat_sys(self.satsys)

        self.sys_dir = self.config.sys_dir()
        self.bin_dir = self.config.great_dir()
        self.work_dir = self.config.work_dir(self.t)
        self.pdu_dir = self.config.pdu_dir(self.t)
        self.applog_dir = self.work_dir + '/applog'       
        self.process_dir = self.work_dir + '/info'
        self.xml_dir = self.work_dir + '/xml'
        self.log = self.work_dir + '/log'
        self.log_tb = self.work_dir + '/log_tb'
        print (self.work_dir)
        
        self.leo_files = {
            "nav": nav_file(self.t, self.config, time_length=3),
            "dcb": bia_file(self.t, self.config, self.ac, time_length=3),
            "clk": clk_file(self.t, self.config, self.ac, time_length=3),
            "sp3": sp3_file(self.t, self.config, self.ac,time_length=3),
            "upd": upd_file(self.t, self.config, time_length=3),
            "slr": leo_slr_file(self.t + 1, self.config, self.slrname),
            "leoobs": leo_file(self.t, self.config, self.leoname, 'gps', time_length=3),
            "leoatt": leo_file(self.t, self.config, self.leoname, 'att', time_length=3),
            "leosp3": leo_file(self.t+1, self.config, self.leoname, 'sp3')}

    def copy_sys_file(self):
        '''
        only copy xml files
        other sys files use absolute path
        '''
        sysFiles = [f for f in os.listdir(self.sys_dir + '/xml')]
        for f in sysFiles:
            copyfile(self.sys_dir + '/xml/' + f, self.xml_dir + '/' + f, True)
        logger.info("Copy xml files has finished!")  

    def prepare_data(self):
        create_dir(self.applog_dir)
        create_dir(self.process_dir)
        create_dir(self.work_dir)
        create_dir(self.xml_dir)
        create_dir(self.log)
        create_dir(self.log_tb)

        self.copy_sys_file()
        logger.info("Prepare data has finished!")

    def edit_beg_end(self,fname,hour,minute,sec,time_length=3):
        tree = et.parse(fname)
        root = tree.getroot()
        gen = root.find('gen')
        beg = gen.find('beg')
        end = gen.find('end')

        endtime = self.t + time_length - 1
        if 'kin' in fname or 'turb' in fname or 'nav' in fname:
            endhour = hour + 32 - 24*(time_length - 1)   
        elif 'overlap' in fname:
            endhour = hour + 4 - 24*(time_length - 1)  
        elif 'orbsp3' in fname:
            endhour = hour + 24 - 24*(time_length - 1)  
        else:
            endhour = hour + 30 - 24*(time_length - 1)

        beg.text = f"{self.t.str_ymd()} {hour:02}:{minute:02}:{sec:02}"
        end.text = f"{endtime.str_ymd()} {endhour:02}:{minute:02}:{sec:02}"
        tree.write(fname)

    def edit_ics(self,fname,inp=True):
        tree = et.parse(fname)
        root = tree.getroot()
        if 'turb' in fname:
            outputs = root.find('outputs')
            ics = outputs.find('ics')
            ics.text = f' ics_{self.t.str_yeardoy()}_gps '
        else:
            if inp:
                inputs = root.find('inputs')
                ics = inputs.find('icsleo')
                ics.text = f' ics_{self.t.str_yeardoy()}_{self.leoname} '
            else:
                outputs = root.find('outputs')
                ics = outputs.find('icsleo')
                ics.text = f' ics_{self.t.str_yeardoy()}_{self.leoname} '
        tree.write(fname)
    
    def edit_orb(self,fname,inp=True):
        tree = et.parse(fname)
        root = tree.getroot()
        if 'kin' in fname:
            if inp:
                inputs = root.find('inputs')
                orb = inputs.find('orb')
                orb.text = f' orb_{self.t.str_yeardoy()}_gnss '
            else:
                outputs = root.find('outputs')
                orb = outputs.find('orb')
                orb.text = f' orb_{self.t.str_yeardoy()}_gnss '
        else:
            if inp:
                inputs = root.find('inputs')
                orb = inputs.find('orb')
                orb.text = f' orb_{self.t.str_yeardoy()}_{self.leoname} '
                if 'dyn' in fname:
                    orb.text += f' orb_{self.t.str_yeardoy()}_gnss '
            else:  
                outputs = root.find('outputs')
                orb = outputs.find('orb')
                orb.text = f' orb_{self.t.str_yeardoy()}_{self.leoname} '
        tree.write(fname)

    def edit_rec_obs(self,fname):
        tree = et.parse(fname)
        root = tree.getroot()
        gen = root.find('gen')
        rec = gen.find('rec')
        rec.text = f' {self.leoname} '
        inputs = root.find('inputs')
        rinexo = inputs.find('rinexo')
        rinexo.text = '\n'
        for i,f in enumerate(self.leo_files['leoobs'].src_files):
            rinexo.text+=self.leo_files['leoobs'].save_dir[i]+'/'+f+"\n"
        tree.write(fname)

    def edit_nav(self,fname):
        tree = et.parse(fname)
        root = tree.getroot()
        inputs = root.find('inputs')
        rinexn = inputs.find('rinexn')
        rinexn.text = '\n'
        for i,f in enumerate(self.leo_files['nav'].src_files):
            if 'brdm' in f:
                rinexn.text += self.leo_files['nav'].save_dir[i]+'/'+f+"\n"
        tree.write(fname)

    def edit_sp3(self,fname,inp=True):
        tree = et.parse(fname)
        root = tree.getroot()
        if 'overlap' in fname:
            inputs = root.find('inputs')
            sp3 = inputs.find('sp3')
            t_before = self.t - 1
            sp3.text = f' {self.config.pdu_dir(self.t-1)}/SGG{self.leoname.upper()}{t_before.str_yeardoy()}0.SP3 '
        else:
            if inp:
                inputs = root.find('inputs')
                sp3 = inputs.find('sp3')
                sp3.text = '\n'
                for i,f in enumerate(self.leo_files['sp3'].src_files):
                    sp3.text += self.leo_files['sp3'].save_dir[i]+'/'+f+"\n"
                if 'dyn' in fname:
                    sp3.text += self.leo_files['leosp3'].save_dir[-1]+'/'+self.leo_files['leosp3'].src_files[-1]+"\n"
            else:
                outputs = root.find('outputs')
                sp3 = outputs.find('sp3')
                sp3.text = f' SGG{self.leoname.upper()}{self.t.str_yeardoy()}0.SP3 '     

        tree.write(fname)
    
    def edit_kin(self,fname,inp=True):
        tree = et.parse(fname)
        root = tree.getroot()
        if inp:
            inputs = root.find('inputs')
            sp3 = inputs.find('sp3')
            if 'sp3orb' in fname:
                sp3.text = f' kin_{self.t.str_yeardoy()}_{self.leoname} '
            else:
                sp3.text += f' kin_{self.t.str_yeardoy()}_{self.leoname}\n'
        else:
            outputs = root.find('outputs')
            sp3 = outputs.find('sp3')
            sp3.text = f' kin_{self.t.str_yeardoy()}_{self.leoname} '

        tree.write(fname)

    def edit_clk(self,fname,inp=True):
        tree = et.parse(fname)
        root = tree.getroot()
        if inp:
            inputs = root.find('inputs')
            clk = inputs.find('rinexc')
            clk.text = '\n'
            for i,f in enumerate(self.leo_files['clk'].src_files):
                clk.text += self.leo_files['clk'].save_dir[i]+'/'+f+"\n"
            clk.text += f' rec_{self.t.str_yeardoy()}\n '
        else:
            outputs = root.find('outputs')
            clk = outputs.find('recclk')
            clk.text = f' rec_{self.t.str_yeardoy()} '

        tree.write(fname)

    def edit_bias(self,fname):
        tree = et.parse(fname)
        root = tree.getroot()
        inputs = root.find('inputs')
        bias=inputs.find('biabern')
        bias.text = '\n'
        for i,f in enumerate(self.leo_files['dcb'].src_files):
            bias.text += self.leo_files['dcb'].save_dir[i]+'/'+f+"\n"
        tree.write(fname)

    def edit_att(self,fname):
        tree = et.parse(fname)
        root = tree.getroot()
        inputs = root.find('inputs')
        att = inputs.find('attitude')
        att.text = '\n'
        for i,f in enumerate(self.leo_files['leoatt'].src_files):
            att.text += self.leo_files['leoatt'].save_dir[i]+'/'+f+"\n"
        tree.write(fname)

    def edit_upd(self,fname):
        tree = et.parse(fname)
        root = tree.getroot()
        inputs = root.find('inputs')
        upd = inputs.find('upd')
        upd.text = '\n'
        for i,f in enumerate(self.leo_files['upd'].src_files):
            upd.text += self.leo_files['upd'].save_dir[i]+'/'+f+"\n"
        tree.write(fname)
    
    def edit_slr(self,fname,inp=True):
        tree = et.parse(fname)
        root = tree.getroot()
        if inp:
            inputs = root.find('inputs')
            npt = inputs.find('NPT')
            npt.text = ' '
            for i,f in enumerate(self.leo_files['slr'].src_files):
                npt.text += self.leo_files['slr'].save_dir[i]+'/'+f+" "
        else:
            outputs = root.find('outputs')
            slr = outputs.find('RESULT')
            slr.text = f' slr_{self.t.str_yeardoy()}_{self.leoname} '
        tree.write(fname)

    def edit_edires(self,fname,shortnum,jumpnum,badnum):
        tree = et.parse(fname)
        root = tree.getroot()
        editres = root.find('editres')
        short = editres.find('short_elisp')
        short.text = shortnum
        jump = editres.find('jump_elisp')
        jump.text = jumpnum
        bad = editres.find('bad_elisp')
        bad.text = badnum
        tree.write(fname)

    def edit_ambflag(self,fname):
        tree = et.parse(fname)
        root = tree.getroot()
        inputs = root.find('inputs')
        ambflag = inputs.find('ambflag')
        ambflag.text = f' ./log_tb/{self.leoname}{self.t.str_doy()}0.{self.t.str_yr()}o.log '
        tree.write(fname)

    def edit_res(self,fname):
        tree = et.parse(fname)
        root = tree.getroot()
        inputs = root.find('inputs')
        recover = inputs.find('recover')
        recover.text = f' resfile_temp_{self.t.str_yeardoy()} '
        tree.write(fname)

    def ambfix_mode(self,fname):
        tree = et.parse(fname)
        root = tree.getroot()
        ambiguity = root.find('ambiguity')
        upd_mode = ambiguity.find('upd_mode')
        if self.upd:
            self.edit_upd(self,fname)
            upd_mode.text = '    UPD    '
        elif self.ac=='cod':
            upd_mode.text = '    OSB    '
        elif self.ac=='grm':
            upd_mode.text = '    IRC    '
        tree.write(fname)
        
    def edit_ambcon(self,fname,inp=True):
        tree = et.parse(fname)
        root = tree.getroot()
        if inp:
            inputs = root.find('inputs')
            ambcon = inputs.find('ambcon')
            ambcon.text = f' ambcon_{self.t.str_yeardoy()}_{self.leoname} '
        else:
            outputs = root.find('outputs')
            ambcon = outputs.find('ambcon_leo')
            ambcon.text = f' ambcon_{self.t.str_yeardoy()}_{self.leoname} '
        tree.write(fname)

    def edit_dif(self,fname):
        tree = et.parse(fname)
        root = tree.getroot()
        outputs = root.find('outputs')
        dif = outputs.find('orbdif')
        if 'overlap' in fname:
            dif.text = f" overlap_{self.t.str_yeardoy()}_{self.leoname} "
        else:
            dif.text = f" orbfit_{self.t.str_yeardoy()}_{self.leoname} "
        tree.write(fname)

    def edit_orbdif(self,fname,strd='STRD',fit='false'):
        tree = et.parse(fname)
        root = tree.getroot()
        orbdifleo = root.find('orbdifleo')
        leo = orbdifleo.find('leo')
        tran = orbdifleo.find('trans')
        fitleo = orbdifleo.find('fit')
        leo.text = f' {self.leolong.upper()} '
        tran.text = f' {strd} '
        fitleo.text = f' {fit} '
        tree.write(fname)

    def edit_leo(self,fname):
        tree = et.parse(fname)
        root = tree.getroot()
        leo = root.find('LEO')
        sat = leo.find('sat')
        sat.text = f' {self.leolong.upper()} '
        tree.write(fname)

    def edit_sp3orbm(self,fname):
        tree = et.parse(fname)
        root = tree.getroot()
        sp3orb = root.find('sp3orb')
        sat = sp3orb.find('sat')
        sat.text = f' {self.leolong.upper()} '
        tree.write(fname)

    def edit_orbsp3m(self,fname,intvnum='10'):
        tree = et.parse(fname)
        root = tree.getroot()
        orbsp3 = root.find('orbsp3')
        sat = orbsp3.find('sat')
        sat.text = f' {self.leolong.upper()} '
        intv = orbsp3.find('intv')
        intv = f' {intvnum} '
        tree.write(fname)

    def edit_upd(self,fname):
        tree = et.parse(fname)
        root = tree.getroot()
        inputs = root.find('inputs')
        upd = inputs.find('upd')
        if self.upd:
            pass
        else:
            upd.text = f'\n'
        tree.write(fname)

    def edit_podkin(self,fname):
        if not os.path.exists(fname):
            logger.error(f"Don't give {fname}")
            exit(1)
        
        self.edit_beg_end(fname,20,0,0)
        self.edit_rec_obs(fname)
        self.edit_orb(fname)
        self.edit_att(fname)
        self.edit_bias(fname)
        self.edit_clk(fname)
        self.edit_sp3(fname)
        self.edit_kin(fname)
        self.edit_kin(fname,False)
        self.edit_clk(fname,False)
        self.edit_orb(fname,False)

    def edit_poddyn(self,fname,process=1):
        if not os.path.exists(fname):
            logger.error(f"Don't give {fname}")
            exit(1)
        
        self.edit_beg_end(fname,21,0,0)
        self.edit_rec_obs(fname)
        self.edit_ambcon(fname)
        self.edit_ambflag(fname)
        self.edit_res(fname)
        self.edit_sp3(fname)
        #self.edit_sp3(fname,False)
        self.edit_att(fname)
        self.edit_bias(fname)
        self.edit_clk(fname)
        self.edit_orb(fname)
        self.edit_ics(fname)
        self.edit_slr(fname)
        self.edit_upd(fname)
        self.edit_dif(fname)
        self.edit_ambcon(fname,False)
        self.edit_slr(fname,False)
        self.edit_ics(fname,False)
        self.edit_clk(fname,False)
        self.edit_orb(fname,False)
        self.ambfix_mode(fname)
        if process == 1:
            self.edit_edires(fname,'120','100','100')
        elif process == 2:
            self.edit_edires(fname,'120','80','80')
        elif process == 3:
            self.edit_edires(fname,'120','60','60')
        self.edit_orbdif(fname)
        self.edit_leo(fname)

    def edit_sp3orb(self,fname):
        self.edit_beg_end(fname,21,0,0)
        self.edit_kin(fname)
        self.edit_sp3orbm(fname)
        self.edit_orb(fname,False)

    def edit_turboedit(self,fname):
        self.edit_beg_end(fname,20,0,0)
        self.edit_rec_obs(fname)
        self.edit_nav(fname)
        self.edit_ics(fname)

    def edit_overlap(self,fname):
        self.edit_beg_end(fname,22,0,0,time_length=2)
        self.edit_sp3(fname)
        self.edit_orb(fname)
        self.edit_orbdif(fname,' ')
        self.edit_dif(fname)
    
    def edit_orbsp3(self,fname):
        self.edit_beg_end(fname,24,0,0)
        self.edit_orb(fname)
        self.edit_orbsp3m(fname)
        self.edit_sp3(fname,False)

    def edit_all_xml(self):
        print (self.xml_dir + '/' + 'pod-kin.xml')
        print (self.xml_dir + '/' + 'pod-dyn.xml')
        print (self.xml_dir + '/' + 'turboedit.xml')
        print (self.xml_dir + '/' + 'sp3orb.xml')
        print (self.xml_dir + '/' + 'orbsp3.xml')
        print (self.xml_dir + '/' + 'overlap.xml')
        self.edit_podkin(self.xml_dir + '/' + 'pod-kin.xml')
        self.edit_poddyn(self.xml_dir + '/' + 'pod-dyn.xml')
        self.edit_turboedit(self.xml_dir + '/' + 'turboedit.xml')
        self.edit_sp3orb(self.xml_dir + '/' + 'sp3orb.xml')
        self.edit_orbsp3(self.xml_dir + '/' + 'orbsp3.xml')
        self.edit_overlap(self.xml_dir + '/' + 'overlap.xml')
        logger.info("Edit all xml files has finished!")

    def run_great(self,cmd,fname):
        great_time_beg = time.time()
        result = run(cmd)
        if result == 0:
            logger.info(f'Run {fname} is OK!')
        else:
            logger.error(f'Run {fname} is failed!')
            exit(1)
        great_time_end = time.time()
        great_dur = great_time_end-great_time_beg
        logger.info (f"Running {fname} has used {great_dur}s")

    def run_pod_float(self):
        self.run_great(self.cmd_leopod(self.xml_dir + '/' + 'turboedit.xml','turboedit'),'turboedit')
        self.run_great(self.cmd_leopod(self.xml_dir + '/' + 'pod-kin.xml','sp3orb'),'sp3orbnav')
        for i in range(3):
            self.run_great(self.cmd_leopod(self.xml_dir + '/' + 'pod-kin.xml','podlsq'),'podkin')
        self.run_great(self.cmd_leopod(self.xml_dir + '/' + 'sp3orb.xml','sp3orb'),'sp3orb')
        self.run_great(self.cmd_leopod(self.xml_dir + '/' + 'pod-dyn.xml','oi','leo'),'oi')
        self.backup_applog(0)

        for i in range(3):      
            self.run_great(self.cmd_leopod(self.xml_dir + '/' + 'pod-dyn.xml','podlsq'),'poddyn')
            self.run_great(self.cmd_leopod(self.xml_dir + '/' + 'pod-dyn.xml','oi','leo'),'oi')
            self.run_great(self.cmd_leopod(self.xml_dir + '/' + 'pod-dyn.xml','orbfitleo'),'orbfitleo')
            self.backup_applog(i+1)

        for i in range(3):
            self.edit_poddyn(self.xml_dir + '/' + 'pod-dyn.xml',i)
            self.run_great(self.cmd_leopod(self.xml_dir + '/' + 'pod-dyn.xml','editres'),f'editres {i} loop')
            self.run_great(self.cmd_leopod(self.xml_dir + '/' + 'pod-dyn.xml','podlsq'),'poddyn')
            self.run_great(self.cmd_leopod(self.xml_dir + '/' + 'pod-dyn.xml','oi','leo'),'oi')
            self.run_great(self.cmd_leopod(self.xml_dir + '/' + 'pod-dyn.xml','orbfitleo'),'orbfitleo')
            self.backup_applog(i+4)
        self.run_great(self.cmd_leopod(self.xml_dir + '/' + 'pod-dyn.xml','slr'),'slr float')
            
    def run_pod_fix(self):
        for i in range(2):
            self.run_great(self.cmd_leopod(self.xml_dir + '/' + 'pod-dyn.xml','ambfixD'),'ambfixD')
            self.run_great(self.cmd_leopod(self.xml_dir + '/' + 'pod-dyn.xml','podlsq','ambfix'),'poddyn')
            self.run_great(self.cmd_leopod(self.xml_dir + '/' + 'pod-dyn.xml','oi','leo'),'oi')
            self.run_great(self.cmd_leopod(self.xml_dir + '/' + 'pod-dyn.xml','orbfitleo'),'orbfitleo')
            self.backup_applog(i+7)

        self.run_great(self.cmd_leopod(self.xml_dir + '/' + 'pod-dyn.xml','slr'),'slr fix')
        self.run_great(self.cmd_leopod(self.xml_dir + '/' + 'orbsp3.xml','orbsp3'),'orbsp3')
        self.run_great(self.cmd_leopod(self.xml_dir + '/' + 'overlap.xml','orbfitleo'),'overlap')

    def backup_applog(self,loop=0):
        icsFile = f'{self.work_dir}/ics_{self.t.str_yeardoy()}_{self.leoname}'
        orbFile = f'{self.work_dir}/orb_{self.t.str_yeardoy()}_{self.leoname}'
        recFile = f'{self.work_dir}/rec_{self.t.str_yeardoy()}'
        resFile = f'{self.work_dir}/resfile_temp_{self.t.str_yeardoy()}'
        difFile = f'{self.work_dir}/orbfit_{self.t.str_yeardoy()}_{self.leoname}'
        slrFile = f'{self.work_dir}/slr_{self.t.str_yeardoy()}_{self.leoname}'

        applogFiles=['great_preedit.app_log','great_oi.app_log','orbdifleo.log','orbsp3.log',
                     'great_podlsq.app_log','great_editres.app_log','ambfixD.log','slr.log']
        
        for f in applogFiles:
            movefile(self.applog_dir + '/' + f, self.applog_dir + '/' + f + '_' + loop)
                        
        '''
        copy processing files to backup dir
        '''
        copyfile(icsFile, self.process_dir + '/' + f'ics_{loop}')
        copyfile(orbFile, self.process_dir + '/' + f'orb_{loop}')
        copyfile(recFile, self.process_dir + '/' + f'rec_{loop}')
        copyfile(resFile, self.process_dir + '/' + f'res_{loop}')
        copyfile(slrFile, self.process_dir + '/' + f'slr_{loop}')
        copyfile(difFile, self.process_dir + '/' + f'orbfit_{loop}')
        
    def copy2pdu(self):
        '''copy slr, sp3, dif to pdu_dir'''
        slrFile = f'{self.work_dir}/slr_{self.t.str_yeardoy()}_{self.leoname}'
        difFile = f'{self.work_dir}/orbfit_{self.t.str_yeardoy()}_{self.leoname}'
        sp3File = f'{self.work_dir}/SGG{self.leoname.upper()}{self.t.str_yeardoy()}0.SP3'

        copyfile(slrFile, self.pdu_dir + '/' + slrFile)
        copyfile(difFile, self.pdu_dir + '/' + difFile)
        copyfile(sp3File, self.pdu_dir + '/' + sp3File)

    def upload_main(self):
        host = "172.18.120.0"
        username = "zhenghongjie"
        password = "zhenghongjie"

        slrFile = f'{self.work_dir}/slr_{self.t.str_yeardoy()}_{self.leoname}'
        difFile = f'{self.work_dir}/orbfit_{self.t.str_yeardoy()}_{self.leoname}'
        sp3File = f'{self.work_dir}/SGG{self.leoname.upper()}{self.t.str_yeardoy()}0.SP3'
        overlapFile = f'{self.work_dir}/overlap_{self.t.str_yeardoy()}_{self.leoname}'
        slrFile_hq = f'{self.work_dir}/slr_{self.t.str_yeardoy()}_{self.leoname}_hq'

        orb_dir = f"/data/iGMAS/gnss_product/products/leo_orbit/{t.gwk()}"
        slr_dir = f'/data/iGMAS/gnss_product/leo_orbit/{self.t.str_year()}'

        pdu = [sp3File + '.gz']
        slr = [slrFile,slrFile_hq]
        dif = [sp3File,overlapFile]
        
        os.chdir(self.pdu_dir)
        compressfile(sp3File, sp3File + '.gz')        
        upload(pdu,host,username,password,orb_dir)
        upload(slr,host,username,password,slr_dir)
        upload(dif,host,username,password,slr_dir) 
        logger.info(f"Upload orb of {t.str_ymdh()} finished!")
    
if __name__ == "__main__":
    pass