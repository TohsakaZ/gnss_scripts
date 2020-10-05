#-*- coding-f:utf-8 -*-

import os
import re
import time
import logging
from .gnss_time import gnss_time
from utils.file_operation import copyfile

logger = logging.getLogger("main.ultra_pod_process.copy_sysfile")

def update_poleut1(work_dir,bin_eop,year,update_type='daily'):
    os.chdir(work_dir)
    os.system("rm ./finals2000A*")    
    if not os.path.exists('leap_seconds'):
        logger.error("Update_poleut1: No leap_seconds file, please check!")
        exit(1)
    
    if update_type == 'daily':
        gmt = time.gmtime()
        os.system("wget ftp://ftp.iers.org/products/eop/rapid/daily/finals2000A.daily")
        os.system(f"{bin_eop}/conveop finals2000A.daily -inp poleut1_precise -out poleut11 -year {gmt.tm_year}")
    else:
        os.system("wget ftp://ftp.iers.org/products/eop/rapid/standard/finals2000A.data")
        os.system(f"{bin_eop}/conveop finals2000A.data -inp poleut1_precise -out poleut11 -year {year}")
    
    os.system("rm ./finals2000A*")    

def merge_poleut1(src_file,new_file,dst_file):
    if not os.path.exists(src_file) or not os.path.exists(new_file):
        logger.error("Update_poleut1: Lack input file, please check!")
        exit(1)
    if os.path.exists(dst_file):
        os.system(f"mv {dst_file} {dst_file}_copy")
    
    #Get begin and end time of new file
    with open(new_file,'r') as foo:
        for line in foo.readlines():
            if '% Start&End%Interval' in line:
                beg_time=int(line[26:31])
                end_time=int(line[34:39])
    
    t_time=beg_time-1
    os.system(f"sed -n '/%% conveop/,/{t_time}.00/p' {src_file} >> {dst_file}")
    os.system(f"sed -n '/{beg_time}.00/,/{end_time}.00/p' {new_file} >> {dst_file}")
    os.system(f"echo '-pole&ut1' >> {dst_file}")

    #Get begin and end time of new file
    with open(src_file,'r') as foo:
        for line in foo.readlines():
            if '% Start&End%Interval' in line:   
                beg_time_old=int(line[26:31])              
                new_line=f"% Start&End%Interval =    {beg_time_old}   {end_time}   1.00"
    
    f=open(dst_file,'r+')
    flist=f.readlines()
    flist[7]=f"{new_line}\n"
    f=open(dst_file,'w+')
    f.writelines(flist)
    f.close()
    cmd=f"sed -i '7d' {dst_file}"
    os.system(cmd)

def update_main(file_path,bin_path,year,update_type):
    update_poleut1(file_path,bin_path,year,update_type)
    merge_poleut1(f'{file_path}/poleut1',f'{file_path}/poleut11',f'{file_path}/poleut2')