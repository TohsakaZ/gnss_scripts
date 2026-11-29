#-*- coding:utf-8 -*-

import sys
import requests
import os
import re
import time
import paramiko
import ftplib
import threading
import logging
import concurrent.futures
import traceback
from contextlib import ExitStack, nullcontext
from contextvars import ContextVar
from functools import partial, wraps
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, wait, ALL_COMPLETED

from .import FTP,HTTP
from .progress import iter_progress
from utils.file_operation import uncompressfile,movefile


logger = logging.getLogger(__name__)
_download_errors = ContextVar("download_errors", default=None)


def _report_download_error(message, *args, level=logging.ERROR):
    errors = _download_errors.get()
    if errors is None:
        logger.log(level, message, *args)
    else:
        errors.append(message % args if args else message)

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
                    if _download_errors.get() is None:
                        logging.warning(f"Repeat Download num:{i}")
            except FileNotFoundError as e:
                _report_download_error("%s", e)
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

    def __make_dirs(self,save_path):
        with self.dir_mutex:
            try:
                os.makedirs(save_path,exist_ok=True)
            except OSError as e:
                _report_download_error("Could not create directory %s: %s", save_path, e)
                return False
            return True

    
    def __single_download(self, domain, path, zip_f, save_path, src_f):
        logger.debug(
            "Download file %s from %s%s to %s", zip_f, domain, path, save_path,
        )
        if not self.__make_dirs(save_path) or not self.download_func(domain, path, zip_f, save_path):
            return False

        if self.uncompress_flag:
            uncompressfile(os.path.join(save_path, zip_f), delete_zip=True)
            extracted_name, extension = os.path.splitext(zip_f)
            extracted_path = os.path.join(save_path, extracted_name)
            if extension in (".gz", ".Z", ".ZIP") and not os.path.isfile(extracted_path):
                _report_download_error("Extraction did not produce %s", extracted_path)
                return False
            if extracted_name != src_f:
                movefile(extracted_path, f"{save_path}/{src_f}")
        return True

    def __download_result(self, *info):
        errors = []
        token = _download_errors.set(errors)
        try:
            return self.__single_download(*info), errors
        except (Exception, SystemExit) as error:
            _report_download_error("%s: %s", type(error).__name__, error)
            return False, errors
        finally:
            _download_errors.reset(token)

    def start(self):
        task_count = len(self.download_list)
        thread_num = min(task_count, self.max_thread_num)
        self.error_info.clear()
        failures = {}
        logger.info(
            "Multi_download begin! All Tasks number is %d Thread number is %d Download Method is %s",
            task_count, thread_num, self.method,
        )
        with self.http_sessions, ThreadPoolExecutor(max_workers=thread_num) as pool:
            tasks = {
                pool.submit(self.__download_result, *info): index
                for index, info in enumerate(self.download_list)
            }
            futures = concurrent.futures.as_completed(tasks)
            for future in iter_progress(futures, total=task_count, desc="Multi-Download", logger=logger):
                succeeded, errors = future.result()
                if not succeeded:
                    failures[tasks[future]] = errors

        self.error_info.extend(sorted(failures))
        failed_count = len(self.error_info)
        logger.info(
            "Multi-download finished: total=%d, succeeded=%d, failed=%d",
            task_count, task_count - failed_count, failed_count,
        )
        for index in self.error_info:
            details = " | ".join(dict.fromkeys(failures[index])) or "No error details available"
            logger.error("%s failed: %s", self.download_list[index][2], details)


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
                _report_download_error("FTP transfer failed for %s: %s", file_name, e, level=logging.WARNING)
                os.remove(f"{save_path}/{file_name}")
                return False
    except FileNotFoundError as e :
        raise e
    except ftplib.all_errors as e:
        _report_download_error("FTP connection failed for %s: %s", file_name, e)
        return False


def http_download(domain, path, file_name, save_path, session=requests):
    url = domain + "/" + path + "/" + file_name
    file_path = os.path.join(save_path, file_name)
    part_path = file_path + ".part"
    succeeded = _http_download(url, file_name, file_path, part_path, session)
    if not succeeded:
        Path(part_path).unlink(missing_ok=True)
    return succeeded


@repeat_download(num=3)
def _http_download(url, file_name, file_path, part_path, session):
    offset = os.path.getsize(part_path) if os.path.exists(part_path) else 0
    headers = {"Accept-Encoding": "identity"}
    if offset:
        headers["Range"] = f"bytes={offset}-"

    time_beg = time.time()
    logger.debug(f"begin download file {file_name}...")
    try:
        with ExitStack() as response_stack:
            response = response_stack.enter_context(session.get(url, headers=headers, stream=True, timeout=300))
            if offset and response.status_code in (400, 416, 501):
                response.close()
                del headers["Range"]
                offset = 0
                response = response_stack.enter_context(session.get(url, headers=headers, stream=True, timeout=300))

            if response.status_code == 404:
                raise FileNotFoundError(f"File not found on server: {url}")
            response.raise_for_status()

            mode = "wb"
            expected_size = None
            if response.status_code == 206:
                content_range = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)", response.headers.get("Content-Range", ""))
                if content_range is None or int(content_range[1]) != offset:
                    _report_download_error("Unexpected Content-Range for %s", file_name)
                    return False
                mode = "ab"
                expected_size = int(content_range[3])

            with open(part_path, mode) as fd:
                for chunk in response.iter_content(chunk_size=5000):
                    fd.write(chunk)
    except requests.exceptions.RequestException as e:
        _report_download_error("HTTP request failed for %s: %s", file_name, e)
        return False

    if expected_size is not None and os.path.getsize(part_path) != expected_size:
        _report_download_error("Incomplete response for %s", file_name, level=logging.WARNING)
        return False

    os.replace(part_path, file_path)
    logger.debug(f"download {file_name} Success! Spend: {time.time()-time_beg:.3f}s ")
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
    
