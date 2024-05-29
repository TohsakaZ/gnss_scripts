#-*- coding:utf-8 -*-
from functools import wraps
import os
import re
import logging
import unittest
import shutil
import warnings
import concurrent
from concurrent.futures import ThreadPoolExecutor

from .run import run
from .decorator import process_logger_decorator

logger = logging.getLogger(__name__)

def sat_sys(sys):
    syschar = ''
    syslist = []

    if 'G' in sys:
        syschar += 'G'
        syslist.append('GPS')
    if 'R' in sys:
        syschar += 'R'
        syslist.append('GLO')
    if 'E' in sys:
        syschar += 'E'
        syslist.append('GAL')
    if 'C' in sys:
        syschar += 'C'
        syslist.append('BDS')
    if 'L' in sys:
        syschar += "L" 
        syslist.append("LEO")
    return syschar, syslist


#Debug Record
def file_decorator(process,filenum):
    def decorator(func):
        @wraps(func)
        def new_func(*args,**kwargs):
            if filenum == 1:
                logger.debug(f"{process}: {args[0]}")
            elif filenum == 2:
                logger.debug(f"{process}: {args[0]} -> {args[1]}")
            func(*args,**kwargs)
        return new_func
    return decorator

def check_file_exist_ignore(file_path, exist_ignore):
    if not os.path.exists(file_path):
        error_info = f"No such source file: {file_path}"
        if exist_ignore:
            logger.warning(error_info)
            return False
        else:
            raise FileNotFoundError(error_info)
    else:
        return True

def compressfile(file_path,dst_path,delete_src=False):
    if os.path.exists(file_path):
        os.system(f'zip {dst_path} {file_path}')
        if delete_src:
            os.remove(file_path)
    else:
        logger.info(f'No {file_path}, please check!')

@file_decorator("Uncompress",1)
def uncompressfile(file_path,
                   delete_zip=False,
                   overwrite=True,
                   exist_ignore=True):
    """
    uncompress .Z or .gZ or .ZIP or .tgz file
    file_path: zip file path
    delete_zip: [Bool] delete the zip file
    """

    if check_file_exist_ignore(file_path, exist_ignore):
        idx = file_path.rfind(".")

        if file_path.find(".Z") == -1 and file_path.find(".gz") == -1 and file_path.find(".tgz") == -1:
            raise RuntimeError ("Zipfile: " + file_path + " is not standard zip file name")

        unzip_filename = file_path[:idx]
        
        if os.path.exists(unzip_filename):
            if not overwrite:
                logger.warning(
                    f"Already exist destination file: {unzip_filename}")
                return
            else:
                removefile(unzip_filename)
        
        if file_path[idx:] == '.ZIP':
            idxx = file_path.rfind('/')
            os.system(f"unzip -o {file_path} -d {file_path[:idxx]}")
            removefile(file_path) 
        elif file_path[idx:] == '.tgz':
            idxx = file_path.rfind('/')
            run(f'tar -xzvf {file_path} -C {file_path[:idxx]}')
            removefile(file_path)
        else:
            try:
                run(f"gzip -d {file_path}")
            except:
                pass

@file_decorator("Remove",1)
def removefile(srcfile, exist_ignore=True):
    if check_file_exist_ignore(srcfile, exist_ignore):
        os.remove(srcfile)

@file_decorator("Move",2)
def movefile(srcfile, dstfile, overwrite=True, exist_ignore=True):
    if check_file_exist_ignore(srcfile, exist_ignore):
        if (srcfile == dstfile):
            return
        if os.path.exists(dstfile):
            if overwrite:
                removefile(dstfile)
            else:
                logger.warning(f"Already exist destination file:{dstfile} ")
                return
        shutil.move(srcfile, dstfile)

@file_decorator("Copy",2)
def copyfile(srcfile, destfile, overwrite=True, exist_ignore=True):
    """
    srcfile: source file name(string)
    destfile: destination file name(string)
    """
    if check_file_exist_ignore(srcfile, exist_ignore):
        if (os.path.exists(destfile)):
            if not overwrite:
                logger.info(f"Already exist destination file: {destfile}")
                return 
            else:
                os.remove(destfile)
        shutil.copyfile(srcfile, destfile)

def create_dir(dir_name):
    if not os.path.exists(dir_name):
        os.makedirs(dir_name)

def read_sitelist(filename):
    """
    note:site in site_list is lower
    """
    site_list = []
    with open(filename, "r") as myfile:
        for line in myfile:
            if re.search(r"^\s(\w{4})$", line) or re.search(
                    r"^\s(\w{4})\s", line) or re.search(
                        r"^(\w{4})$", line) or re.search(r"^(\w{4})\s+", line):
                site = line.split()[0]
                site_list.append(site.lower())

    return site_list

def write_sitelist(site_list,filename):

    with open(filename,"w") as myfile:
        for site in site_list:
            site = site.lower()
            myfile.write(f" {site}\n")
    return 


@process_logger_decorator(logger,"Process tb data")
def run_tb(t,work_dir,tb_bindir,sites,tb_type="12",tb_file="log_tb",parallel_num=10):

    if tb_type != "13":
        tb_type = ""


    os.chdir(work_dir)
    if  not os.path.exists("log_tb"):
        os.makedirs("log_tb")
    ## generate tb13
    with ThreadPoolExecutor(max_workers=parallel_num) as pool:
        all_works=[]
        for site in sites:
            site = site.lower()
            obsfile = f"{site}{t.str_doy()}0.{t.str_yr()}o"
            command = f"{tb_bindir}/turboedit{tb_type}  {obsfile} "
            command += f" -time {t.mjd} 0 86130 -intv 30.0 -sys GREC -rnxn brdm{t.str_doy()}0.{t.str_yr()}p "
            command += f" -short 300  -elev 7.0  -xyz  0.0  0.0  0.0 -check_lc no -check_lwlg yes 4 -check_pc yes "
            command += f" -log log_tb/{obsfile}.log{tb_type}"
            def get_tb_sitename(command,site):
                run(command,logfile=f"log_tb/{obsfile}_log{tb_type}",ipnode="",is_exit=False)
                return site
            if os.path.exists(f"log_tb/{obsfile}.log{tb_type}"):
                continue
            all_works.append(pool.submit(get_tb_sitename,command,site))
            #all_works.append(pool.submit(run,command,logfile=f"log_tb/{obsfile}_log{tb_type}",ipnode=self.ipnode))
        
        futures = concurrent.futures.as_completed(all_works)
        for future in futures:
            try:
                rec = future.result()
                logger.info(f"{rec} tb success!")
            except Exception as e:
                logger.info(f"tb fail!",exc_info=True,stack_info=True)
                continue



def read_snxfile(snxfile, site_list):
    """
    snxfile: sinex file name
    site_list: [list] sites
    get sites crd from snx file
    return : [map] site_name:crd
    """
    crd = {}
    snx_crd = {}
    logger.info(f"read snxfile:{snxfile}")
    if os.path.exists(snxfile):
        with open(snxfile, "r", errors="ignore") as myfile:
            flag = False
            for line in myfile:
                if line.find("+SOLUTION/ESTIMATE") != -1:
                    flag = True
                    myfile.readline()
                    continue

                elif line.find("-SOLUTION/ESTIMATE") != -1:
                    break

                if flag:
                    temp = line.split()
                    idx = temp[1]
                    site = temp[2]
                    value = float(temp[8])
                    if idx.find("STA") == -1:
                        continue
                    if idx == "STAX":
                        snx_crd[site.lower()] = [value]
                    else:
                        snx_crd[site.lower()].append(value)
    for site in site_list:
        if snx_crd.get(site.lower()):
            crd[site.lower()] = snx_crd[site.lower()]
    return crd


class TestFileMethod(unittest.TestCase):
    
    def test_removefile(self):
        test_file = "xxxxxxxx"
        run(f"touch {test_file}")
        with self.assertLogs("file",logging.DEBUG) as cm:
            removefile(test_file)
        self.assertEqual(cm.output[0],f"DEBUG:file:Remove: {test_file}")

    def test_removefile_error(self):
        test_file = "xxxxxxx"
        with self.assertLogs("file",logging.WARN) as cm:
            removefile(test_file)
        self.assertEqual(cm.output[0],f"WARNING:file:No such source file: {test_file}")

    def test_copyfile(self):
        test_file = "xxxx"
        run(f"touch {test_file}")
        with self.assertLogs("file",logging.DEBUG) as cm:
            copyfile(test_file,test_file+"_copy")
        removefile(test_file)
        removefile(test_file+"copy")
        self.assertEqual(cm.output[0],f"DEBUG:file:Copy: {test_file} -> {test_file}_copy")

    def test_movefile(self):
        warnings.simplefilter("ignore",ResourceWarning)
        test_file = "XXX"
        run(f"touch {test_file}")
        with self.assertLogs("file",logging.DEBUG) as cm:
            movefile(test_file,test_file+"_copy")
        removefile(test_file+"_copy")
        self.assertLogs(f"DEBUG:file:Move: {test_file} -> {test_file}_copy")

    def test_file_noexist_exception(self):
        test_file = "test_noexist"
        with self.assertRaises(FileNotFoundError):
            removefile(test_file,exist_ignore=False)

        with self.assertRaises(FileNotFoundError):
            copyfile(test_file,test_file+"_copy",exist_ignore=False)
        
        with self.assertRaises(FileNotFoundError):
            movefile(test_file,test_file+"_copy",exist_ignore=False)


if __name__ == "__main__":
    unittest.main()
