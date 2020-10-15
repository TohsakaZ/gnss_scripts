#-*- coding-f:utf-8 -*-
# usage: used for copy and unzip nav file


import os
import logging
import threading
from concurrent.futures import ThreadPoolExecutor,wait,ALL_COMPLETED

from .file_operation import copyfile,uncompressfile

logger = logging.getLogger("main.cp_unzip_nav")

def copy_unzip(navzip_list,src_path,dst_path):

    for navzip_file in navzip_list:
        index = navzip_file.rfind(".")
        navfile = navzip_file[:index] 
        if (os.path.exists(f"{dst_path}/{navfile}")):
            logger.info(f"Already have the {navfile}")
            continue

        copyfile(f"{src_path}/{navzip_file}",f"{dst_path}/{navzip_file}")

        uncompressfile(f"{dst_path}/{navzip_file}",delete_zip=True)




def cp_unzip_nav(time,src,dst,dst_time=True):
    """
    time: [gnss_time]
    navzip_list: nav zip file list 
    src: [str] source file directory(include "sites" && "all" directory)
    dst: [str] destination file directory
    return : site_list
    """

    src_path = src+"/site"
    if dst_time:
        dst_path = f"{dst}/{time.year():04}/{time.doy():03}"
    else:
        dst_path = dst

    if not os.path.exists(dst_path):
        os.makedirs(dst_path)

    navzip_list = [f for f in os.listdir(src_path) if os.path.isfile(src_path+f"/{f}") and '01H_MN.rnx.gz' in f]


    with ThreadPoolExecutor(max_workers=50) as pools:
        all_works = [ pools.submit(copy_unzip,[zipfile],src_path,dst_path) for zipfile in navzip_list]
        wait(all_works,return_when=ALL_COMPLETED)

    return


        

    

