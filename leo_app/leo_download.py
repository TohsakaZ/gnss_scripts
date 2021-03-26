#-*- coding-f:utf-8 -*-

import os
import logging
import time
from utils.file_operation import copyfile,create_dir,movefile
from utils.gnss_file import dcb_file,clk_file,sp3_file,nav_file,obs_file,leo_file,leo_slr_file
from leo_app.leo_config import leo_config
import concurrent.futures
from concurrent.futures import ProcessPoolExecutor,wait,ALL_COMPLETED

logger = logging.getLogger("main.download")

class leo_download:
    def __init__(self,t,cfname,sat):
        '''
        sat should be abbreviation, for example: swaa/grac
        '''
        self.t = t
        self.sat = sat
        self.config = leo_config(cfname,sat)
        self.slrname = self.config.satslr()
        self.leolong = self.config.satlong()

    def download_gnss(self):
        '''
        download gnss sp3, nav, dcb, clk for 1 day
        ''' 
        ac = self.config.ac()

        gnss_files = {"nav": nav_file(self.t, self.config),                  
                      "sp3": sp3_file(self.t, self.config, ac),
                      "clk": clk_file(self.t, self.config, ac)}

        gnss_files['nav'].download()
        gnss_files['sp3'].download()
        gnss_files['clk'].download()

        logger.info("Download dcb clk nav sp3 files Finished!")

    def download_leo(self):
        '''
        download swarm/grace files for 1 day
        '''

        leo_files = {"leo_sp3": leo_file(self.t, self.config, self.sat, 'sp3'),
                     "leo_att": leo_file(self.t, self.config, self.sat, 'att'),
                     "leo_gps": leo_file(self.t, self.config, self.sat, 'gps'),
                     "leo_slr": leo_slr_file(self.t, self.config, self.slrname)}

        leo_files["leo_sp3"].download()
        
        if 'sw' in self.sat:
            leo_files["leo_att"].download()
            leo_files["leo_gps"].download()
            
        leo_files["leo_slr"].download()

        self.conv_sp3(leo_files["leo_sp3"])
        self.conv_att(leo_files["leo_att"])
        self.conv_obs(leo_files["leo_gps"])

        att_panda2gnut(self.config.tmp_save_dir() + '/' + leo_files['leo_att'].src_files[0],self.leolong)

        copyfile(self.config.tmp_save_dir() + '/' + leo_files['leo_sp3'].src_files[0], self.config.leosp3(self.t) + '/' + leo_files['leo_sp3'].src_files[0])            
        copyfile(self.config.tmp_save_dir() + '/' + leo_files['leo_att'].src_files[0], self.config.leoatt(self.t) + '/' + leo_files['leo_att'].src_files[0])
        copyfile(self.config.tmp_save_dir() + '/' + leo_files['leo_gps'].src_files[0], self.config.leoobs(self.t) + '/' + leo_files['leo_gps'].src_files[0])

        logger.info(f"Download leoatt leoobs leosp3 Files  of {self.t.str_ymd()} Finished!")

    def conv_sp3(self,sp3File,convdir = '/home/iGMAS/software/pod/bin'):
        if 'sw' in self.sat:
            point_idx = sp3File.zip_files[0].rfind(".")
            sp3Name = sp3File.zip_files[0][:point_idx] + '.sp3'

            if os.path.exists(f"{self.config.tmp_save_dir()}/{sp3Name}"):
                movefile(f"{self.config.tmp_save_dir()}/{sp3Name}",f"{self.config.tmp_save_dir()}/{sp3File.src_files[0]}")
                os.system(f'sed -i "s/M  cc GPS ccc cccc cccc cccc cccc ccccc ccccc ccccc ccccc/L SWARM-{self.sat[3:4].upper()}/" {self.config.tmp_save_dir()}/{sp3File.src_files[0]}')
                os.system(f"sed -i '/VL.*/d' {self.config.tmp_save_dir()}/{sp3File.src_files[0]}")
        elif 'gr' in self.sat:
            sp3Name = f"GNV1B_{self.t.str_ymd()}_{self.sat[3:4].upper()}_04.txt"
            os.system(f"{convdir}/convgnv_w -i {self.config.tmp_save_dir()}/{sp3Name} -o {self.config.tmp_save_dir()}/{sp3File.src_files[0]} -t GRACE-{self.sat[3:4].upper()}")

    def conv_att(self,attFile,cdfdir='/home/iGMAS/software/pod/bin/cdf36_4-dist/bin',convdir = '/home/iGMAS/software/pod/bin'):
        if 'sw' in self.sat:
            idx = attFile.zip_files[0].find('.')
            attName = attFile.zip_files[0][:idx] + '_MDR_SAT_AT.cdf'

            if os.path.exists(f"{self.config.tmp_save_dir()}/{attName}"):
                attfiletmp = attName + '_tmp'
                os.system(f"{cdfdir}/cdfexport {self.config.tmp_save_dir()}/{attName} -batch text -text {self.config.tmp_save_dir()}/{attfiletmp} -initial horizontal")
                os.system(f"{cdfdir}/convatt -i {self.config.tmp_save_dir()}/{attfiletmp} -o {self.config.tmp_save_dir()}/{attFile.src_files[0]} -t SWARM-{self.sat[3:4].upper()}")

        elif 'gr' in self.sat:
            attName = f"SCA1B_{self.t.str_ymd()}_{self.sat[3:4].upper()}_04.txt"
            os.system(f"{convdir}/convatt_w -i {self.config.tmp_save_dir()}/{attName} -o {self.config.tmp_save_dir()}/{attFile.src_files[0]} -t GRACE-{self.sat[3:4].upper()}")

    def conv_obs(self,obsFile):
        if 'sw' in self.sat:
            point_idx = obsFile.zip_files[0].rfind(".")
            obsName = obsFile.zip_files[0][:point_idx] + '.rnx'

            if os.path.exists(f"{self.config.tmp_save_dir()}/{obsName}"):
                movefile(f"{self.config.tmp_save_dir()}/{obsName}",f"{self.config.tmp_save_dir()}/{obsFile.src_files[0]}")
                os.system(f'sed -i "s/SWARM POD  /SWARM-{self.sat[3:4].upper()} ANT/g" {self.config.tmp_save_dir()}/{obsFile.src_files[0]}')
        elif 'gr' in self.sat:
            obsName = f"GPS1B_{self.t.str_ymd()}_{self.sat[3:4].upper()}_04.rnx"
            movefile(f"{self.config.tmp_save_dir()}/{obsName}",f"{self.config.tmp_save_dir()}/{obsFile.src_files[0]}")
            os.system(f"sed -i 's/RECNUM              RECTYPE             RECVERS             REC #/GRACE-{self.sat[3:4].upper()}             BLACKJACK           UNDEF               REC #/' {self.config.tmp_save_dir()}/{obsFile.src_files[0]}")
            os.system(f"sed -i 's/ANTNUM              ANTTYPE                                 ANT #/GRACE-{self.sat[3:4].upper()}             GRACLEOANNTE                            ANT #/' {self.config.tmp_save_dir()}/{obsFile.src_files[0]}")
    
def download_tool(t,cfname):
    config = leo_config(cfname,'')
    create_dir(config.pdu_dir(t))
    create_dir(config.journal_dir(t))
    create_dir(config.leosp3(t))
    create_dir(config.leoatt(t))
    create_dir(config.leoobs(t))

    sat_list = ['swaa','swab','swac','grac','grad']
    for ss in sat_list:
        logger.info(f"Begin download {ss} of {t.str_ymd()}......")
        leoDownload = leo_download(t,cfname,ss)
        leoDownload.download_leo()  
        leoDownload.download_gnss()

def prepare_main(t,cfname,count):   
    time_list = []
    for i in range(count):
        time_list.append(t+i)

    max_thread = count
    with ProcessPoolExecutor(max_workers=max_thread) as pool:    
        all_works = [pool.submit(download_tool,time_list[i],cfname) for i in range(max_thread)]
        for future in concurrent.futures.as_completed(all_works):
            try:
                res = future.result()
            except Exception as e:
                normal_end = False
                logger.exception("Download Thread Process fail! ")
    
    config = leo_config(cfname,'')
    os.system(f"rm {config.tmp_save_dir()}/*.DBL")
    os.system(f"rm {config.tmp_save_dir()}/*.HDR")
    os.system(f"rm {config.tmp_save_dir()}/*.rnx")
    os.system(f"rm {config.tmp_save_dir()}/*.EFI")
    os.system(f"rm {config.tmp_save_dir()}/*.EEF")
    os.system(f"rm {config.tmp_save_dir()}/*cdf*")
    os.system(f"rm {config.tmp_save_dir()}/*.txt")
    os.system(f"rm {config.tmp_save_dir()}/*.rpt")

def att_panda2gnut(att_filename,satname):
    att_header=[
    "%% Header of attitude data for LEO satellite\n",
    "% Satellite      SWARM-A\n",
    "% Start time     57754      0.0\n",
    "% End time       57756  86399.0\n",
    "% Time interval  1\n",
    "%% End of Header \n"
    ]

    txt=[]
    counttime = 0
    countint1 = 0
    countint2 = 0
    counthead = 0
    startflag = "%% Start"
    with open(att_filename,"r") as att_f:
            for temp_line in att_f:    
                    if(counttime == 0):
                            if(temp_line[3:8] == "Header"):
                                    return "is ok"                
                    counttime = counttime + 1
                    if(counthead == counttime - 1 ):
                        countint2 = 0
                    else:
                        countint2 = 1

                    if(startflag in temp_line):
                        time_beg = temp_line[28:]                           
                    if(temp_line[0] == " " and countint1 == 0):
                        timeintv1 = temp_line
                        countint1 = countint1 + 1
                        countint2 = 1
                        counthead = counttime
                    if(temp_line[0] == " " and countint2 == 0):
                        timeintv2 = temp_line
                        countint2 = 1
                    txt.append(temp_line)
    txt = txt[counthead:]
    #sat num
    att_header[0] =  "%% Header of attitude data for LEO satellite\n"
    att_header[1] = ["% Satellite     " + satname.upper() + "\n"]
    mjd_beg = time_beg.split()[0]
    sec_beg = time_beg.split()[1]
    mjd_end = time_beg.split()[2]
    sec_end = time_beg.split()[3]

    intv1 = timeintv1.split()[1]
    intv2 = timeintv2.split()[1]
    intv =float(intv2)-float(intv1)

    att_header[2]=["% Start time   "+str(mjd_beg) + "   " + str(sec_beg) + "    \n"]
    att_header[3]=["% End time     "+str(mjd_end) + "   " + str(sec_end) + "    \n"]
    att_header[4]=["% Time interval "+str(intv)+"  \n"]
    att_header[5]=["%% End of Header \n" ] 

    txt[0:0] = att_header[:] 
    with open(att_filename,"w",newline="\n") as att_f:
            for temp_line in txt:
                    att_f.writelines(temp_line)
    
if __name__ == "__main__":
    pass