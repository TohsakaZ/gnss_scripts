#-*- coding-f :utf-8 -*-
# used for check log file and res file

import logging
import os
import re
import subprocess as sub

from .file_operation import copyfile,removefile,read_sitelist
from .run import run

logger = logging.getLogger("main.filter")


def filter_brd(fit_file,ctrl_file,nav_file,work_dir):
    """
    fit_file:orbfit result file
    ctril_file : cf file
    nav_file : brd nav file 
    """

    os.chdir(work_dir)
    copyfile(ctrl_file,ctrl_file+"_save")
    copyfile(nav_file,nav_file+"_save")

    # Get all Sats in orbfit result text
    csats = []
    indc = []
    unit_line = ""
    sat_line= ""
    indc_line = ""
    with open(fit_file,"r") as myfile:
        for templine in myfile:
            if templine.find(" Unit weight sigma0") != -1:
                unit_line = templine
                sat_line = myfile.readline()
                indc_line = myfile.readline()
                break
        else:
            logger.error(f"fit_file format is Wrong! Please Check the file {fit_file}")
            raise RuntimeError("fit_file is Wrong!")

    unit_weight = unit_line[21:32]
    csats = sat_line.split()[2:]
    bad_sats = []
    for num in range(len(csats)):
        beg = 8 + num*4
        end = beg+4
        temp_indc = indc_line[beg:end]
        indc.append(temp_indc)
        if temp_indc=="****":
            bad_sats.append(csats[num])

    # Print out  
    logger.info(f"Total      : {len(csats)}")
    logger.info(f"Unit Weight: {unit_weight}\n")
    logger.info("PRN")
    logger.info("   ")
    logger.info("INDC")
    logger.info("")


    # Delete in cf and nav file 
    for num in range(len(csats)):
        logger.info(csats[num])
        logger.info(indc[num])

    logger.info("Total removed:")

    for num in range(len(bad_sats)):
        logger.info(bad_sats[num])
        cmd_del_nav = f"sed -i '/{bad_sats[num]}/,+7d' {nav_file}"
        cmd_del_cf = f"sed -i '/{bad_sats[num]}/d' {ctrl_file}"
        run(cmd_del_nav)
        run(cmd_del_cf)

def filter_res(resfile,reslogfile,site_list,ctrl_file):
    ## read res file get satlist sitelist
    
    sats = [ ]
    sites = []
    with open(resfile,"r") as myfile:
        for templine in myfile:
            if templine.find("SAT:") != -1 :
                templine = templine.split()
                sats += templine[1:]
                continue
            if templine.find("STA:") != -1:
                templine = templine.split()
                sites += templine[1:]
                continue
            if templine.find("PXSTA") != -1:
                break
    
    ## read res log file get the bad site and bad sat
    error_info = "ERROR: read data"
    error_flag = False
    with open(reslogfile,"r") as myfile:
        for templine in myfile:
            if templine.find(error_info) != -1:
                templine = myfile.readline()
                isite = int(templine[13:13+4])
                isat = int(templine[18:18+4])
                site_name = sites[isite-1]
                site_lc = site_name.lower()
                sat_name = sats[isat-1]
                error_flag = True
                logger.info(f"ERROR RES : SITE = {site_name} , SAT = {sat_name}")
                cmd_del_cf_site = f"sed -i '/{site_name}/d' {ctrl_file}"
                run(cmd_del_cf_site)
                cmd_del_cf_sat = f"sed -i '/{sat_name}/d' {ctrl_file}"
                run(cmd_del_cf_sat)
                cmd_del_sitelist = f"sed -i '/{site_lc}/d' {site_list}"
                run(cmd_del_sitelist)

    return error_flag 

def filter_log(time,obs_dir,site_list):

    if not os.path.exists(obs_dir):
        logger.error("obs dir is wrong!")
        raise RuntimeError(f"obs_dir {obs_dir} is not exists!")

    pattern = f"^....{time.doy:03}0\.{time.yr:02}o_log$"
    files = [f for f in os.listdir(obs_dir) if os.path.isfile(obs_dir+"/"+f)]
    logger.debug(f"obs dir have files number: {len(files)}")
    obslog_files = [f for f in files if re.search(pattern,f)]
    logger.info(f"total have obs logfile: {len(obslog_files)}")

    goodsites = set() 
    badsites = set() 
    for logfile in obslog_files:
        logger.debug(f"check the logfile:{logfile}")
        site_name = logfile[:4]
        site_name =site_name.lower()
        goodinfo = f"SUMTB1    {site_name} GOOD"
        sed_cmd = sub.Popen(f"sed -n '/{goodinfo}/p' {obs_dir}/{logfile}",shell=True,stdout=sub.PIPE,stderr=sub.PIPE)
        sed_cmd.wait()
        result = sed_cmd.stdout.read().decode()
        logger.debug(f"sed result is : {result}")
        if result != "":
            goodsites.add(site_name)
        else:
            badsites.add(site_name)

    logger.info(f"Stations with valid log-file:{len(goodsites)} \n {' '.join(goodsites)}")
    logger.info(f"Bad Stations that has been deleted by TurboEdit {len(badsites)} \n {' '.join(badsites)}")

    for badsite in badsites:
        cmd_del_sitelist = f"sed -i '/{badsite}/d' {site_list}"
        run(cmd_del_sitelist)

        rmofile = obs_dir+f"/{badsite}{time.doy:03}0.{time.yr:02}o"
        rmorigfile = obs_dir+f"/{badsite}{time.doy:03}0.{time.yr:02}o.orig"
        rmlogfile = obs_dir+f"/{badsite}{time.doy:03}0.{time.yr:02}o_log"

        removefile(rmofile)
        removefile(rmorigfile)
        removefile(rmlogfile)



        
    
    


    



