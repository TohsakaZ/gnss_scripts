#-*- coding-f:utf-8 -*-

import pod_app.pod_config as cfg


def cmd_preedit():
    cmd_preedit = f"{cfg.GlobalPodCfg.bin_dir()}/great_preedit -x preedit.xml 2>&1"
    return cmd_preedit

def cmd_oi():
    cmd_oi = f"{cfg.GlobalPodCfg.bin_dir()}/great_oi -x oi.xml 2>&1"
    return cmd_oi

def cmd_orbfit():
    cmd_orbfit = f"{cfg.GlobalPodCfg.bin_dir()}/great_orbfit -x orbfit.xml 2>&1"
    return cmd_orbfit

def cmd_pod():
    cmd_pod = f"{cfg.GlobalPodCfg.bin_dir()}/great_podlsq -x pod.xml -brdm "
    return cmd_pod

def cmd_pod_1():
    cmd_pod_1 = f"{cfg.GlobalPodCfg.bin_dir()}/great_podlsq -x pod_1.xml "
    return cmd_pod_1

def cmd_pod_fix():
    cmd_pod_fix=f"{cfg.GlobalPodCfg.bin_dir()}/great_podlsq -x pod_fix.xml -ambfix"
    return cmd_pod_fix

def cmd_editres_1():
    cmd_editres_1 = f"{cfg.GlobalPodCfg.bin_dir()}/great_editres -x editres_1.xml 2>&1"
    return cmd_editres_1

def cmd_editres_2():
    cmd_editres_2 = f"{cfg.GlobalPodCfg.bin_dir()}/great_editres -x editres_2.xml 2>&1"
    return cmd_editres_2

def cmd_orbdif():
    cmd_orbdif=f"{cfg.GlobalPodCfg.bin_dir()}/great_orbdif -x orbdif.xml 2>&1"
    return cmd_orbdif

def cmd_ambfix():
    cmd_ambfix=f"{cfg.GlobalPodCfg.bin_dir()}/great_ambfixDd  -x ambfix.xml"
    return cmd_ambfix

def cmd_crx2rnx(crxfile_path):
    cmd_crx2rnx=f"{cfg.GlobalPodCfg.crx2rnx_bindir()} {crxfile_path}"
    return cmd_crx2rnx

def cmd_slr(fname='slr.xml'):
    cmd_slr = f"{cfg.GlobalPodCfg.bin_dir()}/great_slr -x slr.xml"
    cmd_slr = f"/home/iGMAS/software/slr2/build/Bin/great_slr -x {fname}"
    return cmd_slr

def cmd_turboedit(tb_file,max_thread=-1):
    if max_thread == -1:
        cmd_turboedit=f"{cfg.GlobalPodCfg.bin_dir()}/great_turboedit -x turboedit12.xml"
    else:
        cmd_turboedit=f"{cfg.GlobalPodCfg.bin_dir()}/great_turboedit -x {tb_file}_{max_thread}.xml"
    return cmd_turboedit

def cmd_orbsp3(fname='orbsp3.xml'):
    cmd_orbsp3=f"{cfg.GlobalPodCfg.bin_dir()}/great_orbsp3 -x orbsp3.xml"
    cmd_orbsp3 = f'/home/iGMAS/software/merge_navpod_merge_ppp/build/Bin/great_orbsp3 -x {fname}'
    return cmd_orbsp3

def cmd_pcelsq(fname='pce.xml'):
    cmd_pcelsq = f"/home/iGMAS/software/merge_navpod_merge_ppp2/build/Bin/great_pcelsq -x {fname}"
    return cmd_pcelsq

def cmd_clkdif(fname='clkdif.xml'):
    cmd_clkdif = f"/home/iGMAS/software/merge_navpod_merge_ppp/build/Bin/great_clkdif -x {fname}"
    return cmd_clkdif

def cmd_clockrepair(fname):
    cmd_clockrepair = f"{cfg.GlobalPodCfg.bin_dir()}/great_clockrepair -x {fname}"
    return cmd_clockrepair
    
def cmd_gnspod(xmlfile,process,para=''):
    if para != '':
        cmd_gnspod = f"{cfg.GlobalPodCfg.bin_dir()}/{process} -x {xmlfile} -{para}"
    else:
        cmd_gnspod = f"{cfg.GlobalPodCfg.bin_dir()}/{process} -x {xmlfile}"
    return cmd_gnspod


def cmd_general(process,xmlfile,paralist=[]):
    paralist = ["-"+item for item in paralist]
    str_para = " ".join(paralist)
    return f"{cfg.GlobalPodCfg.bin_dir()}/{process} -x {xmlfile}  {str_para}"