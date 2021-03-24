#-*- coding:utf-8 -*-

import sys
import requests
import os
import time
import paramiko
import ftplib
import threading
import logging
import concurrent.futures
import traceback
from functools import wraps
from concurrent.futures import ThreadPoolExecutor, wait, ALL_COMPLETED

from .import FTP,HTTP
from tqdm import tqdm
from utils.file_operation import uncompressfile,movefile


logger = logging.getLogger("main.transport")

def upload(filelist,host,username,password,dst_dir):
    transport = paramiko.Transport((host,22))
    transport.connect(username=username,password=password)

    sftp = paramiko.SFTPClient.from_transport(transport)

    for f in filelist:
        if not os.path.exists(f):
            logger.error(f"Can't Find Src file:{f}")
            continue 
        try:
            try:
                sftp.put(f,dst_dir+"/"+f)
                logger.info(f"Upload {f} Sucess!")
            except FileNotFoundError as e:
                try:
                    sftp.mkdir(dst_dir)
                except FileNotFoundError:
                    sftp.mkdir(dst_dir[:dst_dir.rfind("/")])
                    sftp.mkdir(dst_dir)
                sftp.put(f,dst_dir+"/"+f)
                logger.info(f"Upload {f} Sucess!")
        except Exception:
            logger.error(traceback.format_exc())
            logger.error(f"Upload {f} Fail!!!!")


class multi_download:

    def __init__(self,download_list,method,max_thread_num=5):
        self.mutex = threading.Lock()
        self.error_info = []
        self.dir_mutex = threading.Lock()
        self.download_list = download_list
        self.method = method
        self.max_thread_num = max_thread_num
        if (self.method == FTP):
            self.download_func = ftp_download
        elif (self.method == HTTP):
            self.download_func = http_download 
        else:
            raise RuntimeError("Multi-Download method only have ftp or http!")

    def __add_error_info(self,error_info):
        self.mutex.acquire()
        self.error_info.append(error_info)
        self.mutex.release()
    
    def __make_dirs(self,save_path):
        self.dir_mutex.acquire()
        if not os.path.exists(save_path):
            os.makedirs(save_path)
        self.dir_mutex.release()
        

    def __single_download(self,idx,domain,path,zip_f,save_path,src_f):

        logger.debug(f"download infomation:files {zip_f} dir {path} domain {domain} save_path {save_path}")

        self.__make_dirs(save_path)

        logger.debug("make dirs end")
        
        if not self.download_func(domain,path,zip_f,save_path):
            self.__add_error_info(idx)
            return
        
        if zip_f.find(".Z") != -1 or zip_f.find(".gz") != -1 or zip_f.find(".tgz") != -1:
            if zip_f.find(".ZIP") == -1 and zip_f.find(".tgz") == -1:
                
                try:
                    uncompressfile(f"{save_path}/{zip_f}",delete_zip=True)
                    point_idx = zip_f.rfind(".")
                    if zip_f[:point_idx] != src_f :
                        movefile(f"{save_path}/{zip_f[:point_idx]}",f"{save_path}/{src_f}")
                except RuntimeError:
                    logger.exception()
                    self.__add_error_info(idx)
                    return 
            else:
                uncompressfile(f"{save_path}/{zip_f}",delete_zip=True)
                self.editLeoFile(zip_f,save_path,src_f)
                
                if zip_f.find(".tgz") == -1:
                    os.system(f"rm {save_path}/*.DBL")
                    os.system(f"rm {save_path}/*.HDR")
                    os.system(f"rm {save_path}/*.rnx")
                    os.system(f"rm {save_path}/*.EFI")
                    os.system(f"rm {save_path}/*.EEF")
                    os.system(f"rm {save_path}/*cdf*")
                else:
                    os.system(f"rm {save_path}/*.rnx")
                    os.system(f"rm {save_path}/*.txt")
                    os.system(f"rm {save_path}/*.rpt")
        return
    
    def editLeoFile(self,zip_f,save_path,src_f,cdfdir='/home/iGMAS/software/pod/bin/cdf36_4-dist/bin'):
        point_idx = zip_f.rfind(".")
        idx = zip_f.find('.')
        
        if 'sw' in zip_f[0:2].lower():
            obsName = zip_f[:point_idx] + '.rnx'
            sp3Name = zip_f[:point_idx] + '.sp3'
            attName = zip_f[:idx] + '_MDR_SAT_AT.cdf'
        
            if os.path.exists(f"{save_path}/{obsName}"):
                movefile(f"{save_path}/{obsName}",f"{save_path}/{src_f}")
                os.system(f'sed -i "s/SWARM POD  /SWARM-{src_f[3:4].upper()} ANT/g" {save_path}/{src_f}')
            
            if os.path.exists(f"{save_path}/{sp3Name}"):
                movefile(f"{save_path}/{sp3Name}",f"{save_path}/{src_f}")
                os.system(f'sed -i "s/M  cc GPS ccc cccc cccc cccc cccc ccccc ccccc ccccc ccccc/L SWARM-{src_f[3:4].upper()}/" {save_path}/{src_f}')
                os.system(f"sed -i '/VL.*/d' {save_path}/{src_f}")
            
            if os.path.exists(f"{save_path}/{attName}"):
                attfiletmp = attName + '_tmp'
                os.system(f"{cdfdir}/cdfexport {save_path}/{attName} -batch text -text {save_path}/{attfiletmp} -initial horizontal")
                os.system(f"{cdfdir}/convatt -i {save_path}/{attfiletmp} -o {save_path}/{src_f} -t SWARM-{src_f[-1:].upper()}")

        elif 'gr' in src_f[0:2].lower():
            convdir = '/home/iGMAS/software/pod/bin'
            obsName_C = f"GPS1B_{zip_f[11:21]}_C_04.rnx"
            sp3Name_C = f"GNV1B_{zip_f[11:21]}_C_04.txt"
            attName_C = f"SCA1B_{zip_f[11:21]}_C_04.txt"
            obsName_D = f"GPS1B_{zip_f[11:21]}_D_04.rnx"
            sp3Name_D = f"GNV1B_{zip_f[11:21]}_D_04.txt"
            attName_D = f"SCA1B_{zip_f[11:21]}_D_04.txt"
            
            os.system(f"{convdir}/convgnv_w -i {save_path}/{sp3Name_C} -o {save_path}/{src_f[:-4]}.sp3 -t GRACE-C")
            os.system(f"{convdir}/convatt_w -i {save_path}/{attName_C} -o {save_path}/att_{src_f[-3:-1]}{src_f[4:7]}_grace-c -t GRACE-C")
            os.system(f"{convdir}/convgnv_w -i {save_path}/{sp3Name_D} -o {save_path}/{src_f[0:3]}d{src_f[4:7]}.sp3 -t GRACE-D")
            os.system(f"{convdir}/convatt_w -i {save_path}/{attName_D} -o {save_path}/att_{src_f[-3:-1]}{src_f[4:7]}_grace-d -t GRACE-D")
            
            movefile(f"{save_path}/{obsName_C}",f"{save_path}/{src_f}")
            movefile(f"{save_path}/{obsName_D}",f"{save_path}/{src_f[0:3]}d{src_f[4:]}")
            os.system(f"sed -i 's/RECNUM              RECTYPE             RECVERS             REC #/GRACE-C             BLACKJACK           UNDEF               REC #/' {save_path}/{src_f}")
            os.system(f"sed -i 's/ANTNUM              ANTTYPE                                 ANT #/GRACE-C             GRACLEOANNTE                            ANT #/' {save_path}/{src_f}")
            os.system(f"sed -i 's/RECNUM              RECTYPE             RECVERS             REC #/GRACE-D             BLACKJACK           UNDEF               REC #/' {save_path}/{src_f[0:3]}d{src_f[4:]}")
            os.system(f"sed -i 's/ANTNUM              ANTTYPE                                 ANT #/GRACE-D             GRACLEOANNTE                            ANT #/' {save_path}/{src_f[0:3]}d{src_f[4:]}")
        
    def start(self):
        thread_num =min(len(self.download_list),self.max_thread_num) 
        logger.info(f"Multi_download begin! All Tasks number is {len(self.download_list)} Thread number is {thread_num} Download Method is {self.method}")
        #for idx,info in enumerate(self.download_list):
        #    self.__single_download(idx,info[0],info[1],info[2],info[3],info[4])
        with ThreadPoolExecutor(max_workers=thread_num) as pool: 
            all_task = [ pool.submit(self.__single_download,idx,info[0],info[1],info[2],info[3],info[4]) for idx,info in enumerate(self.download_list)]
            futures = concurrent.futures.as_completed(all_task)
            for future in tqdm(futures,total=len(all_task),desc=f"Multi-Download"):
                pass
        logger.info("All download is completed!")
        

def repeat_download(num =3):
    def decorated(func):
        @wraps(func)
        def wrapped(*args,**kwargs):
            try:
                for i in range(num):
                    if func(*args,**kwargs):
                        return True
                    else:
                        if i == num:
                            return False
                        else:
                            logging.warning(f"Repeat Download num:{i}")
                            continue
            except FileNotFoundError as e:
                logger.error(str(e))
                return False
        return wrapped
    return decorated


               
@repeat_download(num = 3)
def ftp_download(domain,path,file_name,save_path):

    if not os.path.exists(save_path):
        os.makedirs(save_path)

    if os.path.exists(f"{save_path}/{file_name}"):
        #Add Compare local size and remote size
        with ftplib.FTP(domain,timeout=30) as myftp:
            myftp.login()
            myftp.cwd(path)
            remote_size = myftp.size(file_name)
            local_size = os.path.getsize(f"{save_path}/{file_name}")
            if local_size != remote_size:
                logger.debug(f"{file_name}: local is different with remote.ReDownload!")
            else:
                logger.debug(f"download {file_name} Success[exists]!")
                return True

    time_beg = time.time()
    logger.debug(f"begin download file {file_name}...")
    try:
        with ftplib.FTP(domain,timeout=30) as myftp:
            logger.debug(myftp.login())
            logger.debug(path)
            logger.debug(myftp.cwd(path))
            if file_name not in myftp.nlst():
                raise FileNotFoundError(f"{file_name} Not exist on the server!")
            try:
                with open(f"{save_path}/{file_name}","wb") as myfile:
                    #TODO:here is wrong
                    #run(myftp.retrbinary("RETR "+file_name,myfile.write),timeout = 60)
                    myftp.retrbinary("RETR "+file_name,myfile.write)
                    time_end = time.time()
                    logger.debug(f"download {file_name} Success! Spend: {time_end-time_beg:.3f}s ")
                return True
            except ftplib.all_errors as e:
                print(e)
                logger.warning(f" Download {file_name} Fail!")
                os.remove(f"{save_path}/{file_name}")
                return False
    except FileNotFoundError as e :
        raise e
    except ftplib.all_errors as e:
        logger.error(e)
        logger.error(f"Can't Connect Download {file_name} Fail!")
        return False


@repeat_download(num=3)
def http_download(domain,path,file_name,save_path):
    url = domain+"/"+path+"/"+file_name
    time_beg = time.time()
    try:
        logger.debug(f"begin download file {file_name}...")
        r = requests.get(url,stream=True,timeout=900)
        if r.status_code == 404:
            raise FileNotFoundError(f"File Not found!{file_name} not exist on Sever")
        r.raise_for_status()
    except requests.exceptions.RequestException as e:
        logger.error(e)
        logger.error(f"Can't Connect Download {file_name} Fail!")
        return False
    else:
        with open(save_path+"/"+file_name, 'wb') as fd:
            for chunk in r.iter_content(chunk_size=5000):
                fd.write(chunk)
        time_end = time.time()
        logger.debug(f"download {file_name} Success! Spend: {time_end-time_beg:.3f}s ")
        return True

if __name__ == "__main__":
    from .import CDDIS_HTTP_DOMAIN
    logging.basicConfig(level=logging.DEBUG)
    try:
        r = requests.get("https://cddis.nasa.gov/archive//gps/data/daily/2020/110/20d/*?list")
        r.raise_for_status()
        file_list = [ item.split()[0].strip() for item in r.text.split("\n") if item and "#" not in item] 
        print(file_list)
    except requests.HTTPError as e:
        logger.error(e)
    
