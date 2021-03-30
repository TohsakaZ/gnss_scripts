#-*- coding-f:utf-8 -*-
import os

class leo_cmd:
    def __init__(self,bin_great):
        self.bin_dir = bin_great

    def cmd_preedit(self):
        cmd_preedit = f"{self.bin_dir}/great_preedit -x preedit.xml 2>&1"
        return cmd_preedit

    def cmd_oileo(self):
        cmd_oi = f"{self.bin_dir}/great_oi -x oi.xml -leo 2>&1"
        return cmd_oi

    def cmd_orbfitleo(self):
        cmd_orbfit = f"{self.bin_dir}/great_orbfitleo -x orbfitleo.xml 2>&1"
        return cmd_orbfit

    def cmd_pod_kin(self):
        cmd_pod = f"{self.bin_dir}/great_podlsq -x pod_kin.xml -brdm "
        return cmd_pod

    def cmd_pod_dyn(self):
        cmd_pod_1 = f"{self.bin_dir}/great_podlsq -x pod_dyn.xml "
        return cmd_pod_1

    def cmd_pod_fix(self):
        cmd_pod_fix=f"{self.bin_dir}/great_podlsq -x pod_dyn.xml -ambfix"
        return cmd_pod_fix

    def cmd_editres_1(self):
        cmd_editres_1 = f"{self.bin_dir}/great_editres -x editres_1.xml 2>&1"
        return cmd_editres_1

    def cmd_editres_2(self):
        cmd_editres_2 = f"{self.bin_dir}/great_editres -x editres_2.xml 2>&1"
        return cmd_editres_2

    def cmd_orbdifleo(self):
        cmd_orbdif=f"{self.bin_dir}/great_orbfitleo -x orbdifleo.xml 2>&1"
        return cmd_orbdif

    def cmd_ambfixD(self):
        cmd_ambfix=f"{self.bin_dir}/great_ambfixD  -x ambfix.xml"
        return cmd_ambfix

    def cmd_slr(self):
        cmd_slr = f"{self.bin_dir}/great_slr -x slr.xml"
        return cmd_slr

    def cmd_turboedit(self):
        cmd_turboedit=f"{self.bin_dir}/great_turboedit -x turboedit.xml"
        return cmd_turboedit

    def cmd_orbsp3(self):
        cmd_orbsp3=f"{self.bin_dir}/great_orbsp3 -x orbsp3.xml"
        return cmd_orbsp3

    def cmd_sp3orb(self):
        cmd_sp3orb = f"{self.bin_dir}/great_sp3orb -x sp3orb.xml"
        return cmd_sp3orb

    def cmd_leopod(self,xmlfile,process,para=''):
        if para:
            cmd_leopod = f"{self.bin_dir}/great_{process} -x {xmlfile} -{para}"
        else:
            cmd_leopod = f"{self.bin_dir}/great_{process} -x {xmlfile}"
        return cmd_leopod

if __name__ == "__main__":
    pass
