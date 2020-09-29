#-*- coding-f:utf-8 -*-

import os
from pod_app.pod_config import read_config


class cmd():
    def __init__(self,fname):
        self.fname=fname
        dir,info=read_config(self.fname)
        self.bin_dir=dir['bin_great']
        self.crx2rnx_dir=dir['bin_pod']

    def cmd_preedit(self):
        cmd_preedit = f"{self.bin_dir}/great_preedit -x preedit.xml 2>&1"
        #cmd_preedit="/home/zhenghongjie/iGMAS/software/pod/bin/great/merge_ppp/build/Bin/great_preedit -x preedit.xml 2>&1"
        return cmd_preedit

    def cmd_oi(self):
        cmd_oi = f"{self.bin_dir}/great_oi -x oi.xml 2>&1"
        #cmd_oi="/home/zhenghongjie/iGMAS/software/pod/bin/great/merge_ppp/build/Bin/great_oi -x oi.xml 2>&1"
        return cmd_oi

    def cmd_orbfit(self):
        cmd_orbfit = f"{self.bin_dir}/great_orbfit -x orbfit.xml 2>&1"
        #cmd_orbfit="/home/zhenghongjie/iGMAS/software/pod/bin/great/merge_ppp/build/Bin/great_orbfit -x orbfit.xml 2>&1"
        return cmd_orbfit

    def cmd_pod(self):
        cmd_pod = f"{self.bin_dir}/great_podlsq -x pod.xml -brdm "
        #cmd_pod='/home/zhenghongjie/iGMAS/software/great/build/Bin/great_podlsq -x pod.xml 2>&1'
        return cmd_pod

    def cmd_pod_1(self):
        cmd_pod_1 = f"{self.bin_dir}/great_podlsq -x pod_1.xml "
        #cmd_pod_1='/home/zhenghongjie/iGMAS/software/great/build/Bin/great_podlsq -x pod_1.xml 2>&1'
        return cmd_pod_1

    def cmd_pod_fix(self):
        cmd_pod_fix=f"{self.bin_dir}/great_podlsq -x pod_fix.xml -ambfix"
        #cmd_pod_fix='/home/zhenghongjie/iGMAS/software/great/build/Bin/great_podlsq -x pod_fix.xml 2>&1'
        return cmd_pod_fix

    def cmd_editres_1(self):
        cmd_editres_1 = f"{self.bin_dir}/great_editres -x editres_1.xml 2>&1"
        #cmd_editres_1 = "/home/zhenghongjie/iGMAS/software/merge_pod_all/build/Bin/great_editres -x editres_1.xml"
        return cmd_editres_1

    def cmd_editres_2(self):
        cmd_editres_2 = f"{self.bin_dir}/great_editres -x editres_2.xml 2>&1"
        #cmd_editres_2 = "/home/zhenghongjie/iGMAS/software/merge_pod_all/build/Bin/great_editres -x editres_2.xml"
        return cmd_editres_2

    def cmd_orbdif(self):
        cmd_orbdif=f"{self.bin_dir}/great_orbdif -x orbdif.xml 2>&1"
        #cmd_orbdif="/home/zhenghongjie/iGMAS/software/merge_pod_all/build/Bin/great_orbdif -x orbdif.xml 2>&1"
        return cmd_orbdif

    def cmd_ambfix(self):
        cmd_ambfix=f"{self.bin_dir}/great_ambfixDd  -x ambfix.xml"
        #cmd_ambfix="/home/zhenghongjie/iGMAS/software/pod/bin/great/merge_ppp/build/Bin/great_ambfixDd  -x ambfix.xml"
        return cmd_ambfix

    def cmd_crx2rnx(self,crxfile_path):
        cmd_crx2rnx=f"{self.crx2rnx_dir} {crxfile_path}"
        return cmd_crx2rnx

    def cmd_slr(self):
        cmd_slr=f"{self.bin_dir}/great_slr -x great-slr.xml"
        cmd_slr="/home/zhenghongjie/iGMAS/software/slr2/build/Bin/great_slr -x great-slr.xml"
        return cmd_slr

    def cmd_turboedit(self,tb_file,max_thread=-1):
        if max_thread == -1:
            cmd_turboedit=f"{self.bin_dir}/great_turboedit -x turboedit12.xml"
            #cmd_turboedit="/home/zhenghongjie/iGMAS/software/great_pod/build/Bin/great_turboedit -x turboedit12.xml > info"
            #cmd_turboedit="/home/zhenghongjie/iGMAS/software/pod/bin/great/merge_ppp/build/Bin/great_turboedit -x turboedit12.xml"
        else:
            cmd_turboedit=f"{self.bin_dir}/great_turboedit -x {tb_file}_{max_thread}.xml"
            #cmd_turboedit=f"/home/zhenghongjie/iGMAS/software/great_pod/build/Bin/great_turboedit -x {tb_file}_{max_thread}.xml > info"
            #cmd_turboedit=f"/home/zhenghongjie/iGMAS/software/pod/bin/great/merge_ppp/build/Bin/great_turboedit -x {tb_file}_{max_thread}.xml "
        return cmd_turboedit

    def cmd_orbsp3(self):
        cmd_orbsp3=f"{self.bin_dir}/great_orbsp3 -x orbsp3.xml"
        #cmd_orbsp3="/home/zhenghongjie/iGMAS/software/great_pod/build/Bin/great_orbsp3 -x orbsp3.xml"
        return cmd_orbsp3

