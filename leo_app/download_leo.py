#-*- coding-f:utf-8 -*-

import os
import ftplib
import shutil
import argparse
import configparser
import logging
import time
from utils.gnss_time import gnss_time
from utils.file_operation import read_sitelist,copyfile,create_dir
from utils.config import data_config
from utils.run import run
from utils.gnss_file import dcb_file,snx_file,clk_file,sp3_file,nav_file,obs_file,slr_file
from leo_app.leo_config import read_config
from leo_app.leo import get_rec

logger = logging.getLogger("main")
cf = '/home/iGMAS/Scripts/templates/leo_sysdata/leo_config_cs.ini'
t_com = gnss_time(2020,1)
info_com = read_config(cf,t_com)

def gnss_download(t):
    ### Download gnss sp3, nav, dcb, clk for 1 day
    config = data_config(cf)    
    ac = info_com['AC']

    gnss_files = {"nav": nav_file(t, config),
                  "sp3": sp3_file(t, config, ac),
                  "dcb": dcb_file(t, config),
                  "clk": clk_file(t, config, ac)}

    gnss_files['nav'].download()
    gnss_files['sp3'].download()
    gnss_files['dcb'].download()
    gnss_files['clk'].download()

    copyfile(f'{config.nav_dir(t)}/brdm{t.str_doy()}0.{t.str_yr()}p', info_com['tmp_save_dir'] + '/' + f'brdm{t.str_doy()}0.{t.str_yr()}p')
    copyfile(f'{config.clk_dir(t)}/{ac}{t.gwk()}{t.gwkd()}.clk', info_com['tmp_save_dir'] + '/' + f'{ac}{t.gwk()}{t.gwkd()}.clk')

    logger.info("Download dcb clk nav sp3 files Finished!")

def download_swarm(t):
    ### download swarm files for 1 day
    info = read_config(cf,t)
    os.chdir(info['tmp_save_dir'])

    run(f"{info['bin_pod']}/sh_download_swarm {t.str_year()} {t.doy()} 1 {info['tmp_save_dir']} A GPS")
    run(f"{info['bin_pod']}/sh_download_swarm {t.str_year()} {t.doy()} 1 {info['tmp_save_dir']} A NAV")
    run(f"{info['bin_pod']}/sh_download_swarm {t.str_year()} {t.doy()} 1 {info['tmp_save_dir']} A ATT")

    run(f"{info['bin_pod']}/sh_download_swarm {t.str_year()} {t.doy()} 1 {info['tmp_save_dir']} B GPS")
    run(f"{info['bin_pod']}/sh_download_swarm {t.str_year()} {t.doy()} 1 {info['tmp_save_dir']} B NAV")
    run(f"{info['bin_pod']}/sh_download_swarm {t.str_year()} {t.doy()} 1 {info['tmp_save_dir']} B ATT")

    run(f"{info['bin_pod']}/sh_download_swarm {t.str_year()} {t.doy()} 1 {info['tmp_save_dir']} C GPS")
    run(f"{info['bin_pod']}/sh_download_swarm {t.str_year()} {t.doy()} 1 {info['tmp_save_dir']} C NAV")
    run(f"{info['bin_pod']}/sh_download_swarm {t.str_year()} {t.doy()} 1 {info['tmp_save_dir']} C ATT")
  
    copyfile(f'att_{t.str_yr()}{t.str_doy()}_swarm-a', info['leoatt']+'/'+f'att_{t.str_yr()}{t.str_doy()}_swarm-a')            
    copyfile(f'att_{t.str_yr()}{t.str_doy()}_swarm-b', info['leoatt']+'/'+f'att_{t.str_yr()}{t.str_doy()}_swarm-b')
    copyfile(f'att_{t.str_yr()}{t.str_doy()}_swarm-c', info['leoatt']+'/'+f'att_{t.str_yr()}{t.str_doy()}_swarm-c')

    copyfile(f'swaa{t.str_doy()}0.{t.str_yr()}o', info['leoobs']+'/'+f'swaa{t.str_doy()}0.{t.str_yr()}o')
    copyfile(f'swab{t.str_doy()}0.{t.str_yr()}o', info['leoobs']+'/'+f'swab{t.str_doy()}0.{t.str_yr()}o')
    copyfile(f'swac{t.str_doy()}0.{t.str_yr()}o', info['leoobs']+'/'+f'swac{t.str_doy()}0.{t.str_yr()}o')

    copyfile(f'swaa{t.str_doy()}0.sp3', info['leosp3']+'/'+f'swaa{t.str_doy()}0.sp3')
    copyfile(f'swab{t.str_doy()}0.sp3', info['leosp3']+'/'+f'swab{t.str_doy()}0.sp3')
    copyfile(f'swac{t.str_doy()}0.sp3', info['leosp3']+'/'+f'swac{t.str_doy()}0.sp3')

def download_grace(t):
    ### download grace files for 1 day
    info = read_config(cf,t)
    os.chdir(info['tmp_save_dir'])

    os.system(f"csh {info['bin_pod']}/sh_download_grace {t.str_year()} {t.str_doy()} 1 {info['tmp_save_dir']}")
    
    copyfile(f'att_{t.str_yr()}{t.str_doy()}_grace-c', info['leoatt']+f'/att_{t.str_yr()}{t.str_doy()}_grace-c')
    copyfile(f'att_{t.str_yr()}{t.str_doy()}_grace-d', info['leoatt']+f'/att_{t.str_yr()}{t.str_doy()}_grace-d')

    copyfile(f'grac{t.str_doy()}0.{t.str_yr()}o', info['leoobs']+f'/grac{t.str_doy()}0.{t.str_yr()}o')
    copyfile(f'grad{t.str_doy()}0.{t.str_yr()}o', info['leoobs']+f'/grad{t.str_doy()}0.{t.str_yr()}o')

    copyfile(f'grac{t.str_doy()}0.sp3', info['leosp3']+f'/grac{t.str_doy()}0.sp3')
    copyfile(f'grad{t.str_doy()}0.sp3', info['leosp3']+f'/grad{t.str_doy()}0.sp3')

def download_leo(t):
    rec = get_rec(info_com['leosat'])

    if 'grac' in rec or 'grad' in rec:
        logger.info(f"Download grace-fo of {t.str_ymd()}......")
        download_grace(t)
    
    if 'swaa' in rec or 'swab' in rec or 'swac' in rec:
        logger.info(f"Download swarm of {t.str_ymd()}......")
        download_swarm(t)

    logger.info(f"Download leoatt leoobs leosp3 Files  of {t.str_ymd()} Finished!")

def combine_clk(t):
    #combine leo clk
    info = read_config(cf,t)
    ac = info['AC']

    create_dir(f"{info['clk']}/3d")
    clk1 = f'{ac}{t.gwk()}{t.gwkd()}.clk'
    clk2 = f'{ac}{(t+1).gwk()}{(t+2).gwkd()}.clk'
    clk3 = f'{ac}{(t+2).gwk()}{(t+2).gwkd()}.clk'
    outfile = f"{info['clk']}/3d/{ac}{t.gwk()}{t.gwkd()}.clk_3day"

    if not os.path.exists(outfile):
        logger.info(f"Combining clk......")
        os.system(f'echo "     2.00           C                                       RINEX VERSION / TYPE" >> {outfile}')
        os.system(f'echo "   30.00                                                   INTERVAL" >> {outfile}')
        os.system(f'echo "     1    AS                                                # / TYPES OF DATA" >> {outfile}')
        os.system(f'echo "                                                            END OF HEADER" >> {outfile}')
        os.system(f"grep '^AS ' {clk1} >> {outfile}")
        os.system(f"grep '^AS ' {clk2} >> {outfile}")
        os.system(f"grep '^AS ' {clk3} >> {outfile}")
    else:
        logger.info('Already have combine clk file, skip combine!')

def combine_obs(t):
    #combine leo obs
    info = read_config(cf,t)
    leosys = info_com['leosat']
    rec = get_rec(leosys)
    leosat = leosys.split()
    create_dir(f"{info['leoobs']}/3d")

    for sat in rec:
        obs1 = f'{sat}{t.str_doy()}0.{t.str_yr()}o'
        obs2 = f'{sat}{(t+1).str_doy()}0.{(t+1).str_yr()}o'
        obs3 = f'{sat}{(t+2).str_doy()}0.{(t+2).str_yr()}o'
        outfile = f"{info['leoobs']}/3d/{sat}{t.str_doy()}0.{t.str_yr()}o"
        if not os.path.exists(outfile):
            logger.info(f"Combining leoobs of {sat}......")
            cmd = f"{info['bin_pod']}/gfzrnx_lx -finp {obs1} {obs2} {obs3} -fout {outfile} -smp 10 -kv"
            run(cmd)
        else:
            logger.info(f'Already have combine obs of {sat} file, skip combine!')

def combine_nav(t):
    #combine leo nav
    info = read_config(cf,t)
    create_dir(f"{info['nav']}/3d")

    nav1 = f'brdm{t.str_doy()}0.{t.str_yr()}p'
    nav2 = f'brdm{(t+1).str_doy()}0.{(t+1).str_yr()}p'
    nav3 = f'brdm{(t+2).str_doy()}0.{(t+2).str_yr()}p'
    outfile = f"{info['nav']}/3d/brdm{t.str_doy()}0.{t.str_yr()}p"

    if not os.path.exists(outfile):
        logger.info(f"Combining brdm......")
        cmd = f"{info['bin_pod']}/gfzrnx_lx -finp {nav1} {nav2} {nav3} -fout {outfile} -kv"
        run(cmd)
    else:
        logger.info('Already have combine nav file, skip combine!')

def combine_att(t):
    #combine leo att
    info = read_config(cf,t)
    leosys = info['leosat']
    leosat = leosys.split()
    create_dir(f"{info['leoatt']}/3d")

    for sat in leosat:
        att1 = f"att_{t.str_yr()}{t.str_doy()}_{sat}"
        att2 = f"att_{(t+1).str_yr()}{(t+1).str_doy()}_{sat}"
        att3 = f"att_{(t+2).str_yr()}{(t+2).str_doy()}_{sat}"
        outfile = f"{info['leoatt']}/3d/att_{t.str_yr()}{t.str_doy()}_{sat}"
        if not os.path.exists(outfile):
            logger.info(f"Combining leoatt of {sat}......")
            os.system(f'echo "%% SWARM attitude data from NASA att1b format" >> {outfile}')
            os.system(f'echo "%% Time system (GPS) ACC system (ifx) ATT system (cis)" >> {outfile}')
            os.system(f'echo "%% Start and stop time :    {t.mjd}  86400.0000000   {(t+2).mjd}  86395.0000000" >> {outfile}')
            os.system(f"grep '^[^%]' {att1} >> {outfile}")
            os.system(f"grep '^[^%]' {att2} >> {outfile}")
            os.system(f"grep '^[^%]' {att3} >> {outfile}")
        else:
            logger.info(f'Already have combine att of {sat} file, skip combine!')

def combine_3d(t):
    combine_clk(t)
    combine_nav(t)
    combine_att(t)
    combine_obs(t)

def download_main(year,doy,leo_type='scheduler'):
    ### doy is the begin day of 3 days
    if leo_type == 'scheduler':
        count = 1
    else:
        count = 3
    
    t = gnss_time(year,doy)
    
    for i in range(count):
        if i != 0:
            t.add(1)
        logger.info(f"Begin Download of {t.str_ymd()}......")
        gnss_download(t) 
        download_leo(t)  
    t = gnss_time(year,doy)
    combine_3d(t)

if __name__ == "__main__":
    pass