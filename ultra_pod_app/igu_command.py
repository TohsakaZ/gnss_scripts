#-*- coding-f:utf-8 -*-

import os

class igu_cmd():
    def __init__(self,bin_dir):
        self.bin_dir = bin_dir

    def cmd_preedit(self,fname):
        cmd_preedit = f"{self.bin_dir}/great_preedit -x {fname} 2>&1"
        return cmd_preedit

    def cmd_oi(self,fname):
        cmd_oi = f"{self.bin_dir}/great_oi -x {fname} 2>&1"
        return cmd_oi

    def cmd_orbfit(self,fname):
        cmd_orbfit = f"{self.bin_dir}/great_orbfit -x {fname} 2>&1"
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

    def cmd_editres_2(self,fname):
        cmd_editres_2 = f"{self.bin_dir}/great_editres -x {fname} 2>&1"
        return cmd_editres_2

    def cmd_orbdif(self,fname):
        cmd_orbdif=f"{self.bin_dir}/great_orbdif -x {fname} 2>&1"
        return cmd_orbdif

    def cmd_ambfix(self,fname):
        cmd_ambfix=f"{self.bin_dir}/great_ambfixDd  -x {fname} 2>&1"
        return cmd_ambfix

    def cmd_slr(self,fname):
        cmd_slr=f"{self.bin_dir}/great_slr -x {fname}"
        cmd_slr=f"/home/iGMAS/software/slr2/build/Bin/great_slr -x {fname} 2>&1"
        return cmd_slr

    def cmd_turboedit(self,fname):
        cmd_turboedit = f"{self.bin_dir}/great_turboedit -x {fname}"
        return cmd_turboedit

    def cmd_orbsp3(self,fname):
        cmd_orbsp3=f"{self.bin_dir}/great_orbsp3 -x {fname}"
        cmd_orbsp3 = f'/home/iGMAS/software/merge_navpod_merge_ppp/build/Bin/great_orbsp3 -x {fname}'
        return cmd_orbsp3

    def cmd_clockrepair(self,fname):
        cmd_clockrepair = f"{self.bin_dir}/great_clockrepair -x {fname}"
        return cmd_clockrepair
    
    def cmd_gnspod(self,xmlfile,process,para=''):
        if para:
            cmd_gnspod = f"{self.bin_dir}/great_{process} -x {xmlfile} -{para} 2>&1"
        else:
            cmd_gnspod = f"{self.bin_dir}/great_{process} -x {xmlfile} 2>&1"
        return cmd_gnspod