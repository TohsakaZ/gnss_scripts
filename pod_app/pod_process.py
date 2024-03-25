#-*- coding-f:utf-8 -*-

from functools import partial
import os
import logging
import xml.etree.ElementTree as et #读取xml文件
import pod_app.pod_command as cmd
import pod_app.pod_config as cfg
import pod_app.pod_xml as podxml
from concurrent.futures import ThreadPoolExecutor
from pod_app.panda_log import tb_main
from pod_app.quality_control import filter_pod
from utils.file_operation import read_sitelist,copyfile,movefile,removefile,uncompressfile,create_dir,sat_sys
from utils.gnss_file import dcb_file,snx_file,slr_file,sp3_file,nav_file,obs_file,clk_file,get_obsfilename
from utils.file_operation import read_sitelist,copyfile,removefile,uncompressfile,movefile
from utils.gnss_file import dcb_file,snx_file,slr_file,sp3_file,nav_file,obs_file,clk_file
from utils.monitor import monitor_main
from utils.run import run
from utils.xml_parse import *


logger = logging.getLogger("main.pod_process")


class gnss_pod():
    def __init__(self,time,pod_type,prepare_type):
        self.t=time
        self.pod_type=pod_type
        self.prepare_type = prepare_type

        # Get Config Settings
        self.sys_dir = cfg.GlobalPodCfg.sys_dir()
        self.bin_dir = cfg.GlobalPodCfg.bin_dir()
        self.logtb_dir = cfg.GlobalPodCfg.logtb_dir(self.t)
        self.slr_dir = cfg.GlobalPodCfg.slr_dir()

        self.satsys = cfg.GlobalPodCfg.sat_sys()
        self.time_length = cfg.GlobalPodCfg.time_length()
        self.ac = cfg.GlobalPodCfg.ac_list()
        self.amb_mode=cfg.GlobalPodCfg.amb_mode()
        self.num_thread=cfg.GlobalPodCfg.num_thread()
        self.cmb_equ_multi_thread=cfg.GlobalPodCfg.cmb_equ_multi_thread()
        self.matrix_remove=cfg.GlobalPodCfg.matrix_remove()

        self.syschar,self.syslist=sat_sys(self.satsys)
        self.site_list=read_sitelist(os.path.join(self.sys_dir,cfg.GlobalPodCfg.site_list_file()))
        self.work_dir = cfg.GlobalPodCfg.work_dir(self.t)
        self.pdu_dir= cfg.GlobalPodCfg.pdu_dir(self.t)

        self.xmldir = self.work_dir + '/xml'
        self.applogdir = self.work_dir + '/app_log'
        self.backup_dir=self.work_dir+'/result'       

        #input gnss files
        self.gnss_files = {
            "dcb": dcb_file(self.t, cfg.GlobalPodCfg,self.time_length),
            "clk": clk_file(self.t, cfg.GlobalPodCfg,'gbm',time_length=self.time_length),
            "nav": nav_file(self.t-1,cfg.GlobalPodCfg,self.time_length+2),
            "snx": snx_file(self.t, cfg.GlobalPodCfg),
            "obs":obs_file(self.t,self.site_list,cfg.GlobalPodCfg,"mgex",self.time_length),
            "slr":slr_file(self.t,cfg.GlobalPodCfg)
        }

        if pod_type == "scheduler":
            self.gnss_files["dcb"] = dcb_file(self.t-31,cfg.GlobalPodCfg,self.time_length)
            self.gnss_files["snx"] = snx_file(self.t-31,cfg.GlobalPodCfg)

        for ac in cfg.GlobalPodCfg.ac_list():
            self.gnss_files['sp3_'+ac] = sp3_file(self.t-1,cfg.GlobalPodCfg,ac,self.time_length+2)
            if pod_type == "scheduler":
                self.gnss_files['sp3_early_'+ac] = sp3_file(self.t-16,cfg.GlobalPodCfg,ac,3)

        # define paitl function
        self.edit_gnspod_xml = partial(podxml.edit_gnspod,t=self.t,site_list=self.site_list,\
                                    cfname=os.path.join(self.xmldir,"gns_pod.xml"),gnss_files=self.gnss_files,prepare_type=self.prepare_type)
        def cmd_gnspod(process,para=''):
            return cmd.cmd_gnspod(os.path.join(self.xmldir,"gns_pod.xml"),process,para)
        self.cmd_gnspod = cmd_gnspod

    def copy_log_file(self):
        log_tbdir=self.work_dir+'/log_tb'
        create_dir(log_tbdir)

        if cfg.GlobalPodCfg.lite_tb() !="true":
            logFiles = [f for f in os.listdir(self.logtb_dir) if os.path.splitext(f)[1]=='.log' and f[:4] in self.site_list]
            for f in logFiles:
                copyfile(self.logtb_dir+ '/' + f, log_tbdir+'/'+f)
        os.system("cp -rf log_tb log")     
        logger.info("Copy log files has finished!")  

    def copy_slr_file(self):
        slr_File=[]
        if not os.path.exists('slr'):
            os.makedirs('slr')
        for i in range(len(self.syslist)):
                if self.syslist[i] =='GAL':
                    for j in range(26):
                        slr_File.append(self.gnss_files['slr'].src_files[j])
                elif self.syslist[i]=='BDS':
                    for k in range(34,39):
                        slr_File.append(self.gnss_files['slr'].src_files[k])
        for m in range(len(slr_File)):
            copyfile(self.slr_dir+'/'+slr_File[m],f'slr/{slr_File[m]}')
        logger.info("Copy slr files has finished!")


    def run_great(self,cmd):
        run(cmd,log_info=True)
        return

    def quality_control(self,FP,filter_type,new_version=False):
        '''
        :FP: class filter
        :type: brd or res
        '''
        if filter_type == 'res':
            re_count = 1
            res_ref = ['nan','nan','nan','nan','nan','nan','nan','nan']
            res = ['nan','nan','nan','nan','nan','nan','nan','nan']
            res[0],res[1],res[2],res[3],res[4],res[5],res[6],res[7] = FP.filter_res(re_count,grt_recover_name(self.t))
            copyfile(grt_recover_name(self.t),self.backup_dir+'/'+grt_recover_name(self.t)+"_0")
            while res != res_ref and re_count <= 4:
                if res[1] != 'nan':
                    for sta in res[1]:
                        sta = sta.lower()
                        if sta in self.site_list:
                            self.site_list.remove(sta)
                logger.info(f"re_process the {re_count} time for quality control!")
                copyfile(self.backup_dir+'/'+grt_orb_name(self.t)+"_0",grt_orb_name(self.t))
                copyfile(self.backup_dir+'/'+grt_ics_name(self.t)+"_0",grt_ics_name(self.t))
                removefile(grt_clk_name(self.t))
                removefile(grt_rec_name(self.t))

                self.run_great(self.cmd_gnspod("great_podlsq","brdm"))

                res[0],res[1],res[2],res[3],res[4],res[5],res[6],res[7] = FP.filter_res(re_count,grt_recover_name(self.t))
                copyfile(grt_recover_name(self.t),self.backup_dir+'/'+grt_recover_name(self.t)+f"_qc_{re_count}")
                re_count = re_count + 1

        elif filter_type == 'brd':
            copyfile(f'orbfit{self.t.year():04}{self.t.doy():03}',f'{self.backup_dir}/orbfit_0')
            bad_orbfit = FP.filter_brd()
            re_count = 1
            if len(bad_orbfit) != 0:
                self.run_great(self.cmd_gnspod("great_preedit"))
                self.run_great(self.cmd_gnspod("great_oi"))
                self.run_great(self.cmd_gnspod("great_orbfit"))


    def run_pod_float(self):
        FP=filter_pod(self.t)

        self.run_great(cmd.cmd_preedit(),"preedit")
        self.run_great(cmd.cmd_oi(),"oi")
        self.run_great(cmd.cmd_orbfit(),"orbfit")
        self.edit_pod('preedit.xml')
        self.edit_antenna('pce.xml')
        '''quality control for orbfit'''
        self.quality_control(FP,'brd')
        self.run_great(cmd.cmd_oi(),"oi")
        self.backup_applog()

        self.run_great(cmd.cmd_pod(),"podlsq (the first loop)")
        '''quality control for res'''
        self.quality_control(FP,'res')
        self.run_great(cmd.cmd_editres_1(),"editres (the first loop)")
        self.run_great(cmd.cmd_oi(),"oi (the first loop)")
        if self.pod_type == 'tool':
            self.run_great(cmd.cmd_orbdif(),"orbdif")
        monitor_main(self.t,f'ics_{self.t.str_yeardoy()}',self.obs_dir,self.gnss_files['snx'].src_files[0],self.site_list,f'grt{self.t.str_yeardoy()}.con','backup')
        self.backup_applog(1)
        
        self.run_great(cmd.cmd_pod_1(),"podlsq (the second loop)")
        self.run_great(cmd.cmd_editres_2(),"editres (the second loop)")
        self.run_great(cmd.cmd_oi(),"oi(the second loop)")
        if self.pod_type == 'tool':
            self.run_great(cmd.cmd_orbdif(),"orbdif")
        self.backup_applog(2)
        
        self.run_great(cmd.cmd_pod_1(),"podlsq (the third loop)")
        self.run_great(cmd.cmd_oi(),"oi (the third loop)")
        if self.pod_type == 'tool':
            self.run_great(cmd.cmd_orbdif(),"orbdif")
        self.backup_applog(3)
        
    def run_pod_fix(self):
        self.run_pod_float()

        self.run_great(cmd.cmd_ambfix(),"ambfix")
        self.run_great(cmd.cmd_pod_fix(),"podlsq_fix")
        self.run_great(cmd.cmd_oi(),"oi")
        for i,f in enumerate(self.gnss_files['snx'].src_files):
                if os.path.exists(self.gnss_files['snx'].save_dir[i]+'/'+f):
                    snxFile = self.gnss_files['snx'].save_dir[i]+'/'+f
        monitor_main(self.t,f'ics_{self.t.str_yeardoy()}',self.obs_dir,snxFile,self.site_list,f'grt{self.t.str_yeardoy()}.con','backup')
        self.run_great(cmd.cmd_orbsp3(),"orb2sp3")
        if 'E' in self.satsys or 'C' in self.satsys:
            self.run_great(cmd.cmd_slr(),"slr")
        if self.pod_type == 'tool':
            self.dif_orb()
            self.dif_clk(intv=300)   
        self.backup_applog(4)

        '''generate 30s clk file'''
        os.system('mv log_tb log_tb_post')
        os.system('cp -rf log log_tb')
        self.run_great(cmd.cmd_pcelsq(),"pcelsq")
        if self.pod_type == 'tool':
            self.dif_clk(intv=30)   

    def backup_applog(self,loop=0):
        backup_dir=self.backup_dir
        logfile_dir=self.applogdir
        if not os.path.exists(backup_dir):
            os.makedirs(backup_dir)
        if not os.path.exists(logfile_dir):
            os.makedirs(logfile_dir)

        applogFiles=['great_preedit.app_log','great_oi.app_log','great_orbfit.app_log','great_orbdif.app_log',
                     'great_podlsq.app_log','great_editres.app_log','great_ambfixDd.app_log','orbsp3.log',
                     'slr.log']
        if loop == 0:
            movefile(applogFiles[0],logfile_dir+'/'+applogFiles[0])
            movefile(applogFiles[1],logfile_dir+'/'+applogFiles[1])
            movefile(applogFiles[2],logfile_dir+'/'+applogFiles[2])
        else:
            movefile(applogFiles[1],f"{logfile_dir}/{applogFiles[1]}{loop}")
            movefile(applogFiles[3],f"{logfile_dir}/{applogFiles[3]}{loop}")
            movefile(applogFiles[4],f"{logfile_dir}/{applogFiles[4]}{loop}")
            if loop != 4:
                movefile(applogFiles[5],f"{logfile_dir}/{applogFiles[5]}{loop}")
            if loop == 4:
                movefile(applogFiles[6],logfile_dir+'/'+applogFiles[6])
                movefile(applogFiles[7],logfile_dir+'/'+applogFiles[7])
                movefile(applogFiles[8],logfile_dir+'/'+applogFiles[8])
                        
        '''copy processing files to backup dir'''
        copyfile(grt_ics_name(self.t),backup_dir+"/"+grt_ics_name(self.t)+f"_{loop}")
        copyfile(grt_orb_name(self.t),backup_dir+"/"+grt_orb_name(self.t)+f"_{loop}")
        if loop != 0:
            copyfile(grt_clk_name(self.t),backup_dir+"/"+grt_clk_name(self.t)+f"_{loop}")
            copyfile(grt_rec_name(self.t),backup_dir+"/"+grt_rec_name(self.t)+f"_{loop}")
            copyfile(grt_recover_name(self.t),backup_dir+"/"+grt_recover_name(self.t)+f"_{loop}")
            for sp3_ac in self.ac:
                copyfile(grt_orbdif_name(self.t,sp3_ac),backup_dir+"/"+grt_orbdif_name(self.t,sp3_ac)+f"_{loop}")

        if loop == 1:
            copyfile(f'{backup_dir}/statistic_{self.t.year():04}{self.t.doy():03}',f'{self.pdu_dir}/statistic_{self.t.year():04}{self.t.doy():03}')
        if loop == 4:
            copyfile(f"slr_{self.t.year():04}{self.t.doy():03}",f"{backup_dir}/slr_{self.t.year():04}{self.t.doy():03}")
            copyfile(f"GRT0MGXRAP_{self.t.year():04}{self.t.doy():03}0000_01D_05M_ORB.SP3",f"{backup_dir}/GRT0MGXRAP_{self.t.year():04}{self.t.doy():03}0000_01D_05M_ORB.SP3")
            copyfile(f"clk_{self.t.year():04}{self.t.doy():03}",f"{backup_dir}/GRT0MGXRAP_{self.t.year():04}{self.t.doy():03}0000_01D_05M_CLK.CLK")
            '''copy slr, sp3, clk to pdu_dir'''
            copyfile(f'{backup_dir}/statistic_{self.t.year():04}{self.t.doy():03}',f'{self.pdu_dir}/statistic_{self.t.year():04}{self.t.doy():03}')
            copyfile(f"{backup_dir}/slr_{self.t.year():04}{self.t.doy():03}",f"{self.pdu_dir}/slr_{self.t.year():04}{self.t.doy():03}")
            copyfile(f"{backup_dir}/GRT0MGXRAP_{self.t.year():04}{self.t.doy():03}0000_01D_05M_ORB.SP3",f"{self.pdu_dir}/GRT0MGXRAP_{self.t.year():04}{self.t.doy():03}0000_01D_05M_ORB.SP3")

    def dif_orb(self):
        if not os.path.exists('xml'):
            fname = 'orbdif.xml'
        else:
            fname = 'xml/gns_pod.xml'
        
        if not os.path.exists(fname):
            logger.error(f"No {fname}, please check!")
        else:
            '''edit orbdif.xml'''
            for sp3_ac in self.ac:
                grt_xml = great_xml(fname)
                grt_xml.set_input_sp3(self.gnss_files["sp3_"+sp3_ac])
                grt_xml.set_output_orbdif(self.t,sp3_ac)
                grt_xml.write()
                run(cmd.cmd_gnspod(fname,'great_orbdif'),is_exit=False,log_info=True)
                
    def edit_pod(self,src_file):
        strr=''
        with open(src_file,'r') as foo:
            for line in foo.readlines():
                if 'rec id' in line:
                    strr+=f"{line.strip()}\n"

        fname=['pod.xml','pod_1.xml','pod_fix.xml']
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

    def dif_clk(self,intv=30):
        ### clkdif to get the precision
        if os.path.exists('xml'):
            self.edit_clkdif(f"xml/clkdif.xml",intv)
            self.run_great(cmd.cmd_clkdif("xml/clkdif.xml"),"clkdif")
        else:
            self.edit_clkdif(f"clkdif.xml",intv)
            self.run_great(cmd.cmd_clkdif(),"clkdif")
            
        movefile('great_clkdif.app_log','INFO/great_clkdif.app_log')
        ### copy clk product and clkdif to pdu_dir
        if intv == 30:
            movefile('clk-lsq.log','INFO/clk-lsq.log')
            copyfile(f"clk_{self.t.year():04}{self.t.doy():03}_30s",f"backup/GRT0MGXRAP_{self.t.year():04}{self.t.doy():03}0000_01D_30S_CLK.CLK")
            copyfile(f'backup/GRT0MGXRAP_{self.t.year():04}{self.t.doy():03}0000_01D_30S_CLK.CLK',f"{self.pdu_dir}/GRT0MGXRAP_{self.t.year():04}{self.t.doy():03}0000_01D_30S_CLK.CLK")
            movefile(f"clkdif_{self.t.year():04}{self.t.doy():03}",f"backup/clkdif_{self.t.year():04}{self.t.doy():03}_30s")
            copyfile(f"backup/clkdif_{self.t.year():04}{self.t.doy():03}_30s",f"{self.pdu_dir}/clkdif_{self.t.year():04}{self.t.doy():03}_30s")
        elif intv == 300:
            movefile(f"clkdif_{self.t.year():04}{self.t.doy():03}",f"backup/clkdif_{self.t.year():04}{self.t.doy():03}_5m")
            copyfile(f"backup/clkdif_{self.t.year():04}{self.t.doy():03}_5m",f"{self.pdu_dir}/clkdif_{self.t.year():04}{self.t.doy():03}_5m")
            copyfile(f"clk_{self.t.year():04}{self.t.doy():03}",f"backup/GRT0MGXRAP_{self.t.year():04}{self.t.doy():03}0000_01D_05M_CLK.CLK")
            copyfile(f"backup/GRT0MGXRAP_{self.t.year():04}{self.t.doy():03}0000_01D_05M_CLK.CLK",f"{self.pdu_dir}/GRT0MGXRAP_{self.t.year():04}{self.t.doy():03}0000_01D_05M_CLK.CLK")

    def download_gnssfiles(self):
        ### download all file  thread num = 10
        logger.info(f"Begin download data of {self.t.str_ymd()}......")
        for k,v in self.gnss_files.items():
            v.download(thread_num=10)
        logger.info("Download data finished!")
        
    def prepare_data(self):

        # Create project relative directory
        create_dir(self.pdu_dir)
        create_dir(self.work_dir)
        create_dir(self.xmldir)
        create_dir(self.applogdir)
        create_dir(self.backup_dir)

        os.chdir(self.work_dir)
        # prepare data: clock repair and turboedit
                
        copyfile(self.sys_dir+'/gns_pod.xml',self.xmldir+'/gns_pod.xml')
        copyfile(self.sys_dir+'/turboedit12.xml',f'{self.xmldir}/turboedit12.xml')

        logger.info('Begin repair clock......')
        if self.time_length == 1 or self.prepare_type=="clock_repair":
            sites_no_clockpair=[]
            for site in self.site_list:
                if os.path.exists(os.path.join(cfg.GlobalPodCfg.obs_dir(self.t),get_obsfilename(site,self.t))) and \
                      not os.path.exists(os.path.join(cfg.GlobalPodCfg.obs_dir(self.t),get_obsfilename(site,self.t)+".orig")):
                    copyfile(os.path.join(cfg.GlobalPodCfg.obs_dir(self.t),get_obsfilename(site,self.t)),os.path.join(cfg.GlobalPodCfg.obs_dir(self.t),get_obsfilename(site,self.t)+".orig"))
                    sites_no_clockpair.append(site)
            if sites_no_clockpair:
                podxml.edit_gnspod('clockrepair',self.t,sites_no_clockpair,f"{self.xmldir}/gns_pod.xml",self.gnss_files,"None")
                self.run_great(self.cmd_gnspod('great_clockrepair'))
        else:
            logger.info(f"Skipp for repari clock for time length {self.time_length} > 0")

        if self.prepare_type == "clock_repair":
            return
        
        if cfg.GlobalPodCfg.lite_tb() !="true":
            tb_main(self.t,f'{self.xmldir}/turboedit12.xml',self.site_list)
        else:
            logger.info("Skipp for log  tb for lite_tb option is true")

        # copy file, only need to copy log file and slr file
        os.chdir(self.work_dir)
        self.copy_log_file()
        self.copy_slr_file()
        logger.info("Prepare_data: Prepare data has finished!")

        # edit xml file, only need to edit gns_pod.xml, pce.xml, orbsp3.xml, slr.xml, clkdif.xml
        os.chdir(self.work_dir)
        self.edit_gnspod_xml("")
        copyfile(self.sys_dir+'/slr.xml',f'{self.xmldir}/slr.xml')
        copyfile(self.sys_dir+'/orbsp3.xml',f'{self.xmldir}/orbsp3.xml')
        copyfile(self.sys_dir+'/pce.xml',f'{self.xmldir}/pce.xml')
        copyfile(self.sys_dir+'/clkdif.xml',f'{self.xmldir}/clkdif.xml')
        podxml.edit_xml(self.t,f"{self.xmldir}/slr.xml")
        podxml.edit_xml(self.t,f"{self.xmldir}/orbsp3.xml")
        podxml.edit_pce(self.t,self.site_list,self.gnss_files,f"{self.xmldir}/pce.xml")
        podxml.edit_clkdif(self.t,f"{self.xmldir}/clkdif.xml",300,"G01")
        logger.info("Prepare_data: Edit all xml files has finished!")

    def clear_work_data(self):
        logger.info("Clear the work_dir......")
        if os.path.exists(self.work_dir):
            os.system(f"rm -rf {self.work_dir}/* ")
        return

    def srif_process(self):
        os.chdir(self.work_dir)
        t  = self.t


        #site_list = read_sitelist(cfg.GlobalPodCfg.sys_dir()+"/site_list_srif_110")
        site_list = self.site_list
        podxml.edit_srifpod(t,site_list,"xml/gns_pod.xml")
        os.system("cp xml/gns_pod.xml xml/gns_oi.xml")
        podxml.edit_orbdif(t, "xml/gns_oi.xml")

        save_dir = cfg.GlobalPodCfg.pdu_dir(self.t)

        #copy GCE ics file
        #ics_result = f"/home/zhenghongjie/work/project/pod_GEC_LSQ_3d/{self.t.str_yeardoy()}/result"
        #copyfile(os.path.join(ics_result,f"{grt_ics_name(t)}_0"), f"result/{grt_ics_name(t)}_0")
        #copyfile(os.path.join(ics_result,f"{grt_orb_name(t)}_0"), f"result/{grt_orb_name(t)}_0")

        # setting no quality file
        #if cfg.GlobalPodCfg.lite_tb() !="true":
        #    self.logtb_dir = f"/home/zhenghongjie/work/project/pod_GEC_LSQ_3d/{self.t.str_yeardoy()}/log_tb"
        #    self.copy_log_file()

        # run multi-thread test
        #for i in [1,2,4,6,8]:
        #for i in range(1,2):
        #    cfg.GlobalPodCfg.project_info["num_thread"]=str(i)
        #    for k in range(1,11):
        #        podxml.edit_srifpod(t,site_list[:k*10],"xml/gns_pod.xml")
        #        run(cmd.cmd_general("great_podlsq","xml/gns_pod.xml",["brdm"]),log_info=True,logfile="debug.log")
        #        os.system(f"cp debug.log debug.log_QR_site{k*10}")
        #        os.system(f"cp great_podlsq.app_log great_podlsq.app_log_QR_site{k*10}")

        #    #for k in range(1,5):
        #    #    podxml.edit_srifpod(t,site_list[:25*k],"xml/gns_pod.xml")
        #    #    run(cmd.cmd_general("great_podlsq","xml/gns_pod.xml",["brdm"]),log_info=True,logfile="debug.log")
        #    #    os.system(f"cp great_podlsq.app_log great_podlsq.app_log_thread{i}_site{25*k}")
        #exit(0) 
        sys = cfg.GlobalPodCfg.sat_sys()
        fix_mode = cfg.GlobalPodCfg.fix_dd_mode()
        noise_ecom = cfg.GlobalPodCfg.rndwk_ecom()[-2:]
        ecom_coeff = cfg.GlobalPodCfg.rndwk_ecom()[0]
        eclipse_ratio = cfg.GlobalPodCfg.eclipse_ratio()
        noise_sat_vel = cfg.GlobalPodCfg.rndwk_sat_vel()[-2:]
        length = cfg.GlobalPodCfg.time_length()
        sites_num = len(site_list)

        # run pod_float orbdif
        if fix_mode.lower() == "none":
            postfloat = f"litetb_30_float_multi_{length}day_QcOpti3_{sys}_noise_{noise_sat_vel}_{noise_ecom}_{ecom_coeff}_eclipse_{eclipse_ratio}_site{sites_num}"
            #postfloat = "litetb_30_float_QcOpti_"+sys
            #postfloat = "litetb_30_float_QcOpti3_"+sys
            podxml.edit_srifpod(t,site_list,"xml/gns_pod.xml")
            run(cmd.cmd_general("great_podlsq","xml/gns_pod.xml",["brdm"]),log_info=True,logfile="debug.log")
            os.system(f"cp orb_{t.str_yeardoy()} {save_dir}/orb_{t.str_yeardoy()}_{postfloat}")
            os.system(f"cp clk_{t.str_yeardoy()}_epo {save_dir}/clk_{t.str_yeardoy()}_{postfloat}")
            for ac in self.ac:
                podxml.edit_orbdif(t, "xml/gns_oi.xml",ac)
                run(cmd.cmd_general("great_orbdif", "xml/gns_oi.xml"),log_info=True)
                os.system(f"cp {grt_orbdif_name(t,ac)} {save_dir}/{grt_orbdif_name(t,ac)}_{postfloat}")

                podxml.edit_orbdif(t, "xml/gns_oi.xml",ac,True)
                run(cmd.cmd_general("great_orbdif", "xml/gns_oi.xml"),log_info=True)
                os.system(f"cp {grt_orbdif_name(t,ac)} {save_dir}/{grt_orbdif_name(t,ac)}_{postfloat}_series")
            return

        # run pod ambfix ALL
        postfix= f"litetb_30_ambfix_multi_{length}day_QcOpti3_{sys}_noise_{noise_sat_vel}_{noise_ecom}_{ecom_coeff}_eclipse_{eclipse_ratio}_site{sites_num}_ambfixnew"
        #postfix = "logtbQC_fix_all_300s_C"
        #postfix = "litetb_QC_fix_all_300s_GC"
        #postfix = "logtbQC_fix_all_30s_"+sys
        #postfix = "logtbQC_fix_all_30s_QcOpti_fixWLOpti_"+sys
        #cfg.GlobalPodCfg.project_info["lite_tb"]="false"
        #cfg.GlobalPodCfg.project_info["fix_dd_mode"]="ALL"
        podxml.edit_srifpod(t,site_list,"xml/gns_pod.xml")
        run(cmd.cmd_general("great_podlsq","xml/gns_pod.xml",["brdm","ambfix"]),log_info=True,logfile="debug.log")
        os.system(f"cp orb_{t.str_yeardoy()} {save_dir}/orb_{t.str_yeardoy()}_{postfix}")
        os.system(f"cp 'debug.log' {save_dir}/fixrate_{t.str_yeardoy()}_{postfix}")
        for ac in self.ac:
            podxml.edit_orbdif(t, "xml/gns_oi.xml",ac)
            run(cmd.cmd_general("great_orbdif", "xml/gns_oi.xml"),log_info=True)
            os.system(f"cp {grt_orbdif_name(t,ac)} {save_dir}/{grt_orbdif_name(t,ac)}_{postfix}")

            podxml.edit_orbdif(t, "xml/gns_oi.xml",ac,True)
            run(cmd.cmd_general("great_orbdif", "xml/gns_oi.xml"),log_info=True)
            os.system(f"cp {grt_orbdif_name(t,ac)} {save_dir}/{grt_orbdif_name(t,ac)}_{postfix}_series")

        return
        # Second Ambfix IND
        #postfix = "logtbQC_fix_ind_30s_1E6"+sys
        #postfix = "logtbQC_fix_ind_30s_QcOpti_fixWLOpti_"+sys
        #cfg.GlobalPodCfg.project_info["fix_dd_mode"]="IND"
        #podxml.edit_srifpod(t,site_list,"xml/gns_pod.xml")
        #run(cmd.cmd_general("great_podlsq","xml/gns_pod.xml",["brdm","ambfix"]),log_info=True,logfile="debug.log")
        #os.system(f"cp orb_{t.str_yeardoy()} {save_dir}/orb_{t.str_yeardoy()}_{postfix}")
        #os.system(f"cp 'debug.log' {save_dir}/fixrate_{t.str_yeardoy()}_{postfix}")
        #for ac in self.ac:
        #    podxml.edit_orbdif(t, "xml/gns_oi.xml",ac)
        #    run(cmd.cmd_general("great_orbdif", "xml/gns_oi.xml"),log_info=True)
        #    os.system(f"cp {grt_orbdif_name(t,ac)} {save_dir}/{grt_orbdif_name(t,ac)}_{postfix}")

    def prepare_ics(self):
        os.chdir(self.work_dir)

        # run pod process
        FP = filter_pod(self.t)
        logger.info("*"*10+"POD ICS INIT"+"*"*10)
        self.run_great(self.cmd_gnspod("great_preedit"))
        self.run_great(self.cmd_gnspod("great_oi"))
        self.run_great(self.cmd_gnspod("great_orbfit"))
        self.quality_control(FP,'brd',True)
        podxml.edit_antenna('xml/pce.xml','xml/gns_pod.xml')
        self.run_great(self.cmd_gnspod("great_oi"))
        self.backup_applog(0)



    def main_process(self):

        logger.info(f"Processing the day {self.t.str_year()} {self.t.str_doy()}......")
        ######### DEBUG
        #os.chdir(self.work_dir)
        #FP = filter_pod(self.t)
        #self.quality_control(FP,'res',True)
        ######### DEBUG

        if self.prepare_type == "srif" and os.path.exists(self.work_dir+"/"+grt_ics_name(self.t)):
            self.prepare_data()
            self.srif_process()
            return

        self.clear_work_data()

        self.prepare_data()

        if self.prepare_type in ("prepare_tb","clock_repair"):
            logger.info(f"Prepare type: {self.prepare_type}, normal end!")
            return

        os.chdir(self.work_dir)

        # run pod process
        FP = filter_pod(self.t)
        logger.info("*"*10+"POD ICS INIT"+"*"*10)
        self.run_great(self.cmd_gnspod("great_preedit"))
        self.run_great(self.cmd_gnspod("great_oi"))
        self.run_great(self.cmd_gnspod("great_orbfit"))
        self.quality_control(FP,'brd',True)
        podxml.edit_antenna('xml/pce.xml','xml/gns_pod.xml')
        self.run_great(self.cmd_gnspod("great_oi"))
        self.backup_applog(0)

        if self.prepare_type == "prepare_ics":
            logger.info(f"Prepare type: {self.prepare_type}, process finish.")
            return

        if self.prepare_type == "srif":
            self.srif_process()
            return
        
        logger.info("*"*10+"POD Float First Iter"+"*"*10)
        self.run_great(self.cmd_gnspod("great_podlsq","brdm"))
        self.quality_control(FP,'res',True)
        self.run_great(self.cmd_gnspod("great_editres"))
        self.run_great(self.cmd_gnspod("great_oi"))
        if self.pod_type == 'tool':
            self.dif_orb()
        self.backup_applog(1)

        logger.info("*"*10+"POD Float Second Iter"+"*"*10)
        self.run_great(self.cmd_gnspod("great_podlsq"))
        self.edit_gnspod_xml("editres",loop=2)
        self.run_great(self.cmd_gnspod("great_editres"))
        self.run_great(self.cmd_gnspod("great_oi"))
        if self.pod_type == 'tool':
            self.dif_orb()
        self.backup_applog(2)

        logger.info("*"*10+"POD Float Third Iter"+"*"*10)
        self.run_great(self.cmd_gnspod("great_podlsq"))
        self.run_great(self.cmd_gnspod("great_oi"))
        if self.pod_type == 'tool':
            self.dif_orb()
        self.backup_applog(3)

        if self.amb_mode==0:
            return 

        logger.info("*"*10+"POD Amb Fix"+"*"*10)
        self.edit_gnspod_xml('ambfix')
        self.run_great(self.cmd_gnspod("great_ambfixDd"))
        #monitor_main(self.t,f'ics_{self.t.str_yeardoy()}',self.obs_dir,snxFile,self.site_list,grt_con_name(self.t),self.backup_dir)

        self.edit_gnspod_xml('')
        self.run_great(self.cmd_gnspod("great_podlsq","ambfix"))
        self.run_great(self.cmd_gnspod("great_oi"))
        if self.pod_type == 'tool':
            self.dif_orb()

        #self.run_great(self.cmd_gnspod("xml/orbsp3.xml",'great_orbsp3'),'orbsp3')
        #if 'E' in self.satsys or 'C' in self.satsys:
        #    self.run_great(self.cmd_gnspod("xml/slr.xml","great_slr"),"slr")
       
        self.backup_applog(4)

if __name__ == "__main__":
    pass