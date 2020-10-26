#-*- coding-f:utf-8 -*-

import os
import linecache
import datetime
import logging
from gnss_time import gnss_time

logging.basicConfig(level=logging.INFO)
#url='http://www.celestrak.com/SpaceData/sw19571001.txt'
bin_dir='/home/iGMAS/software/pod/bin'

def write_great(file_class,input_file):
    with open(input_file, 'r') as fp:
        lines = fp.readlines()
        first_line = lines[0]
    strr=first_line.split(' ')
    doy_beg=strr[2]
    doy_end=strr[4]

    if file_class=='geomag_kp' or file_class=='geomag_ap':
        line_new=[]
        line_new.append(f'##Header of {file_class} file\n')
        line_new.append(f"%Time       {doy_beg}  {doy_end}  0.125\n")
        line_new.append('%Parnum     1')
        line_new.append('%Parpernum  8')
        line_new.append('%Parunit    1.0')
        line_new.append('##End of header')
    elif file_class=='solar_flux_MSISE':
        line_new=[]
        line_new.append(f'##Header of {file_class} file\n')
        line_new.append(f"%Time       {doy_beg}  {doy_end}  1.0\n")
        line_new.append('%Parnum     2')
        line_new.append('%Parpernum  4')
        line_new.append('%Parunit    1.0  1.0')
        line_new.append('##End of header')

    os.system(f"sed '1,2d' {input_file} > {input_file}_great")
    for i in range(len(line_new)):
        os.system(f"sed  -i '{i+1}i\{line_new[i]}' {input_file}_great")

def update_main(file_class,input_file='/home/iGMAS/Scripts/templates/leo_sysdata/geomag_update',work_dir='/home/iGMAS/Scripts/templates/leo_sysdata'):
    os.chdir(work_dir)
    if not os.path.exists(input_file):
        logging.info(f"No {input_file}, please check!")
        exit(1)
    if file_class=='geomag':
        os.system(f"{bin_dir}/geomag {input_file} geomag_kp geomag_ap")
        write_great('geomag_kp','geomag_kp')
        write_great('geomag_ap','geomag_ap')
    elif file_class=='solar_flux':
        os.system(f"{bin_dir}/solar_flux {input_file} solar_flux solar_flux_MSISE")
        # os.remove('tmpfile')
        write_great('solar_flux_MSISE','solar_flux_MSISE')
    logging.info(f"Update {file_class} finish, file save in {work_dir}")

if __name__ == "__main__":
    #res=pd.read_html(url)
    #response = requests.get(url)
    #try :
    #    response = requests.get(url)
    #except Exception:
    #    print ('Error!')
    
    update_main('geomag')
    update_main('solar_flux')
    

    
    