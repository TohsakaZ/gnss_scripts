#-*- coding-f:utf-8 -*-

import os
from ultra_pod_app.ultra_pod_config import igu_config

class cmd():
    def __init__(self,utc):
        self.t=utc.t
        self.hour=utc.hour
        igu_cf=igu_config(utc)
        data,proj,config=igu_cf.read_config()
        self.bin_dir=proj['bin_great']

    def cmd_preedit(self,fname):
        cmd_preedit = f"{self.bin_dir}/great_preedit -x {fname} 2>&1"
        return cmd_preedit

    def cmd_oi(self,fname):
        cmd_oi = f"{self.bin_dir}/great_oi -x {fname} 2>&1"
        return cmd_oi

    def cmd_orbfit(self,fname):
        cmd_orbfit = f"{self.bin_dir}/great_orbfit -x {fname} 2>&1"
        #cmd_orbfit = f"/home/iGMAS/software/pod/bin/great/merge_ppp/build/Bin/great_orbfit -x {fname}"
        return cmd_orbfit

    def cmd_pod(self,fname):
        cmd_pod = f"{self.bin_dir}/great_podlsq -x {fname} -brdm "
        return cmd_pod

    def cmd_pod_1(self,fname):
        cmd_pod_1 = f"{self.bin_dir}/great_podlsq -x {fname} "
        return cmd_pod_1

    def cmd_pod_fix(self,fname):
        cmd_pod_fix=f"{self.bin_dir}/great_podlsq -x {fname} -ambfix"
        return cmd_pod_fix

    def cmd_editres(self,fname):
        cmd_editres_1 = f"{self.bin_dir}/great_editres -x {fname} 2>&1"
        return cmd_editres_1

    def cmd_editres_2(self):
        cmd_editres_2 = f"{self.bin_dir}/great_editres -x editres_2.xml 2>&1"
        return cmd_editres_2

    def cmd_orbdif(self,fname):
        cmd_orbdif=f"{self.bin_dir}/great_orbdif -x {fname} 2>&1"
        return cmd_orbdif

    def cmd_ambfix(self,fname):
        cmd_ambfix=f"{self.bin_dir}/great_ambfixDd  -x {fname} 2>&1"
        return cmd_ambfix

    def cmd_slr(self,fname):
        cmd_slr=f"{self.bin_dir}/great_slr -x great-slr.xml"
        cmd_slr=f"/home/iGMAS/software/slr2/build/Bin/great_slr -x {fname} 2>&1"
        return cmd_slr

    def cmd_turboedit(self,tb_file,thread=-1):
        if thread == -1:
            cmd_turboedit=f"{self.bin_dir}/great_turboedit -x turboedit12.xml"
        else:
            cmd_turboedit=f"{self.bin_dir}/great_turboedit -x {tb_file[:-4]}_{thread}.xml"
        return cmd_turboedit

    def cmd_orbsp3(self,fname):
        cmd_orbsp3=f"{self.bin_dir}/great_orbsp3 -x {fname}"
        cmd_orbsp3 = '/home/iGMAS/software/merge_navpod_merge_ppp/build/Bin/great_orbsp3 -x orbsp3.xml'
        return cmd_orbsp3