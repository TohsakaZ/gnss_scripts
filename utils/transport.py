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
from contextlib import ExitStack, nullcontext
from functools import partial, wraps
from concurrent.futures import ThreadPoolExecutor, wait, ALL_COMPLETED

from .import FTP,HTTP
from .progress import iter_progress
from utils.file_operation import uncompressfile,movefile


logger = logging.getLogger(__name__)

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

def sftp_upload(host,username,passwd,file,remote_dir,local_dir):
    transport = paramiko.Transport((host,22))
    transport.connect(username=username,password=passwd)

    sftp = paramiko.SFTPClient.from_transport(transport)

    try:

        sftp.put(local_dir+"/"+file,remote_dir+"/"+file)

        logger.info(f"Upload {file} success!")
    except Exception:
        logger.error(traceback.format_exc())
        logger.error(f"Upload {file} fail!")

def sftp_download(host,username,passwd,file,remote_dir,local_dir):
    transport = paramiko.Transport((host,22))
    transport.connect(username=username,password=passwd)

    sftp = paramiko.SFTPClient.from_transport(transport)

    
    os.makedirs(local_dir,exist_ok=True)

    try:
        sftp.get(remote_dir+"/"+file,local_dir+"/"+file)
        logger.info(f"Download {file} success!")
    except Exception:
        logger.error(traceback.format_exc())
        logger.error(f"Download {file} fail!")
    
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

class HttpSessions:
    """Share the first request's cookies across worker-local sessions."""

    def __init__(self):
        self._lock = threading.Lock()
        self._local = threading.local()
        self._sessions = []
        self._cookies = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        for session in self._sessions:
            session.close()
        self._sessions.clear()
        self._local = threading.local()

    def get(self, url, **kwargs):
        session = getattr(self._local, "session", None)
        if session is None or self._cookies is None:
            with self._lock:
                if session is None:
                    session = requests.Session()
                    self._local.session = session
                    self._sessions.append(session)
                if self._cookies is None:
                    response = session.get(url, **kwargs)
                    self._cookies = session.cookies.copy()
                    return response
                session.cookies.update(self._cookies)
        return session.get(url, **kwargs)


class multi_download:

    def __init__(self, download_list, method, max_thread_num=5, uncompress=True, http_sessions=None):
        self.mutex = threading.Lock()
        self.error_info = []
        self.dir_mutex = threading.Lock()
        self.download_list = download_list
        self.method = method
        self.max_thread_num = max_thread_num
        self.uncompress_flag = uncompress
        self.http_sessions = nullcontext()
        if (self.method == FTP):
            self.download_func = ftp_download
        elif (self.method == HTTP):
            self.http_sessions = http_sessions or HttpSessions()
            self.download_func = partial(http_download, session=self.http_sessions)
        else:
            raise RuntimeError("Multi-Download method only have ftp or http!")

    def __add_error_info(self,error_info):
        self.mutex.acquire()
        self.error_info.append(error_info)
        self.mutex.release()
    
    def __make_dirs(self,save_path):
        with self.dir_mutex:
            try:
                os.makedirs(save_path,exist_ok=True)
            except OSError as e:
                print(e)
                return False
            return True

    
    def __single_download(self,idx,domain,path,zip_f,save_path,src_f):

        logger.debug(f"download infomation:files {zip_f} dir {path} domain {domain} save_path {save_path}")

        if not self.__make_dirs(save_path):
            return

        logger.debug("make dirs end")
        
        if not self.download_func(domain,path,zip_f,save_path):
            self.__add_error_info(idx)
            logger.debug("Download Error")
            return

        if not self.uncompress_flag:
            return 

        logger.debug("uncompress file")

        try:
            uncompressfile(f"{save_path}/{zip_f}",delete_zip=True)
            point_idx = zip_f.rfind(".")
            if zip_f[:point_idx] != src_f :
                movefile(f"{save_path}/{zip_f[:point_idx]}",f"{save_path}/{src_f}")
        except RuntimeError:
            logger.exception()
            self.__add_error_info(idx)
            return 

        return
        
    def start(self):
        thread_num =min(len(self.download_list),self.max_thread_num) 
        logger.info(f"Multi_download begin! All Tasks number is {len(self.download_list)} Thread number is {thread_num} Download Method is {self.method}")
        #for idx,info in enumerate(self.download_list):
        #    self.__single_download(idx,info[0],info[1],info[2],info[3],info[4])
        with self.http_sessions, ThreadPoolExecutor(max_workers=thread_num) as pool:
            all_task = [ pool.submit(self.__single_download,idx,info[0],info[1],info[2],info[3],info[4]) for idx,info in enumerate(self.download_list)]
            futures = concurrent.futures.as_completed(all_task)
            for future in iter_progress(futures, total=len(all_task), desc="Multi-Download", logger=logger):
                pass
        logger.info("All download is completed!")
        




               
@repeat_download(num = 3)
def ftp_download(domain,path,file_name,save_path,user=None,passwd=None):

    if not os.path.exists(save_path):
        os.makedirs(save_path)

    if os.path.exists(f"{save_path}/{file_name}"):
        #Add Compare local size and remote size
        with ftplib.FTP(domain,timeout=30) as myftp:
            if domain == "swarm-diss.eo.esa.int":
                myftp.login('swarm0741','aphystio23')
            else:
                if user is None or passwd is None:
                    myftp.login()
                else:
                    myftp.login(user,passwd)
            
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
            if user is None or passwd is None:
                logger.debug(myftp.login())
            else:
                logger.debug(myftp.login(user,passwd))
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
def http_download(domain,path,file_name,save_path,session=requests):
    url = domain+"/"+path+"/"+file_name
    time_beg = time.time()
    with ExitStack() as response_stack:
        try:
            logger.debug(f"begin download file {file_name}...")
            r = response_stack.enter_context(session.get(url, stream=True, timeout=900))
            if r.status_code == 404:
                raise FileNotFoundError(f"File Not found!{file_name} not exist on Sever download path:{url}")
            r.raise_for_status()
        except requests.exceptions.RequestException as e:
            logger.error(e)
            logger.error(f"Can't Connect Download {file_name} Fail!")
            return False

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
    
