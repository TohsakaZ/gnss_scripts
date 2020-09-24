#-*- coding-f:utf-8 -*-

import os
from pod_app.pod import read_config


class cmd():
    def __init__(self,fname):
        self.fname=fname
        dir,info=read_config(self.fname)
        self.bin_dir=dir['bin_great']
        self.crx2rnx_dir='/home/qywang3/project/iGMAS/software/pod/crx2rnx'

    def cmd_preedit(self):
        cmd_preedit = f"{self.bin_dir}/great_preedit -x preedit.xml 2>&1"
        return cmd_preedit

    def cmd_oi(self):
        cmd_oi = f"{self.bin_dir}/great_oi -x oi.xml 2>&1"
        return cmd_oi

    def cmd_orbfit(self):
        cmd_orbfit = f"{self.bin_dir}/great_orbfit -x orbfit.xml 2>&1"
        return cmd_orbfit

    def cmd_pod(self):
        cmd_pod = f"{self.bin_dir}/great_podlsq -x pod.xml 2>&1"
        return cmd_pod

    def cmd_pod_1(self):
        cmd_pod_1 = f"{self.bin_dir}/great_podlsq -x pod_1.xml 2>&1"
        return cmd_pod_1

    def cmd_pod_fix(self):
        cmd_pod_fix=f"{self.bin_dir}/great_podlsq -x pod_fix.xml 2>&1"
        return cmd_pod_fix

    def cmd_editres_1(self):
        cmd_editres_1 = f"{self.bin_dir}/great_editres -x editres_1.xml 2>&1"
        return cmd_editres_1

    def cmd_editres_2(self):
        cmd_editres_2 = f"{self.bin_dir}/great_editres -x editres_2.xml 2>&1"
        return cmd_editres_2

    def cmd_orbdif(self):
        cmd_orbdif=f"{self.bin_dir}/great_orbdif -x orbdif.xml 2>&1"
        return cmd_orbdif

    def cmd_ambfix(self):
        cmd_ambfix=f"{self.bin_dir}/great_ambfixDd  -x ambfix.xml"
        return cmd_ambfix

    def cmd_crx2rnx(self,crxfile_path):
        cmd_crx2rnx=f"{self.crx2rnx_dir} {crxfile_path}"
        return cmd_crx2rnx

    def cmd_download(self):
        cmd_download="python /home/qywang3/workfs/iGMAS/Scripts/manage_download.py /home/qywang3/project/iGMAS/gnss_data/download_cs.ini"
        return cmd_download

    def cmd_slr(self):
        cmd_slr=f"{self.bin_dir}/great_slr -x gnut-slr.xml"
        return cmd_slr




