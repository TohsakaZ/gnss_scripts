#-*- coding:utf-8 -*- 

import os
import tempfile
import requests
import logging
import traceback
import threading
import time
import copy
import ftplib
import copy
import concurrent.futures
from functools import wraps
from concurrent.futures import ThreadPoolExecutor, wait, ALL_COMPLETED
from abc import ABC,abstractmethod

from .progress import iter_progress
from .gnss_time import gnss_time
from .file_operation import uncompressfile,copyfile,removefile,movefile,create_dir
from .config import gnss_config
from .transport import HttpSessions, multi_download
from .run import run
from .import CDDIS_DOMAIN,DCB_DOMAIN,SLR_DOMAIN,CDDIS_HTTP_DOMAIN,WHU_DOMAIN,KAI_DOMAIN,SWARM_DOMAIN,GRACE_DOMAIN,CNT_HTTP_DOMAIN
from .import HTTP,FTP

logger = logging.getLogger(__name__)

def time_length_decorator(init_func):
    def repaet_init(*args,**kwargs):
        obj = args[0]
        t_beg = obj.t
        for i in range(obj.time_length):
            init_func(*args,**kwargs)
            obj.t = obj.t+1
        obj.t = t_beg
    return repaet_init

def get_obsfilename(site,t):
    return f'{site.lower()}{t.str_doy()}0.{t.str_yr()}o'

class gnss_file(ABC):

    def __init__(self,time,config,time_length=1):
        super().__init__()
        self.t = copy.deepcopy(time) 
        self.t_beg = copy.deepcopy(time)
        self.domain = ""
        self.address = []
        self.zip_files=[]
        self.src_files=[]
        self.save_dir = [] 
        self.time_length = time_length
        self.method=HTTP #ftp or http
        self.init_filename(config)

    def get_abspath_filelist(self):
        """
        return absolute path files list 
        return: [list]
        """
        return  [os.path.join(save_d,src_f) for save_d,src_f in zip(self.save_dir,self.src_files)]

    def __eq__(self, other):
        return self.src_files == other.src_files


    @abstractmethod
    def init_filename(self,config):
        pass

    def copy2dstdir(self,dst_dir,overwrite=True,exist_ignore=True):

        #self.download()
        
        for idx,src_f in enumerate(self.src_files):
            copyfile(self.save_dir[idx] + "/" + src_f, dst_dir + "/" + src_f,overwrite=overwrite,exist_ignore=exist_ignore)

    def _download_info(self):
        return (
            f"{self.__class__.__name__} {self.t.str_year()} {self.t.str_doy()} "
            f"{self.t.str_hour()} length: {self.time_length}"
        )

    def _log_download_result(self, total, succeeded, outcome):
        log = logger.info if outcome else logger.error
        status = ": Normal End," if outcome else " Fail!"
        log(
            "Download %s%s total=%d, succeeded=%d, failed=%d",
            self._download_info(), status, total, succeeded, total - succeeded,
        )

    def download(self, thread_num=5, overwrite=False, uncompress=True, http_sessions=None, *, report_result=True):
        logger.info("Download %s", self._download_info())

        if not overwrite:
            download_idx = self.check_exist()
        else:
            download_idx = range(len(self.src_files))

        # download and uncompress gnss file
        error_info = []
 
        if download_idx:
            download_list= []
            for idx in download_idx:
                download_list.append([self.domain,self.address[idx],self.zip_files[idx],self.save_dir[idx],self.src_files[idx]])
            multidownload = multi_download(
                download_list, self.method, max_thread_num=thread_num,
                uncompress=uncompress, http_sessions=http_sessions,
            )
            multidownload.start()
            error_info = [download_idx[index] for index in multidownload.error_info]

        for i in error_info:
            logger.debug(f"Download Fail Info:files {self.zip_files[i]} dir {self.address[i]} domain {self.domain} sav_path {self.save_dir[i]}")
        outcome = not error_info
        if report_result:
            total = len(download_idx)
            self._log_download_result(total, total - len(error_info), outcome)
        return outcome
  

    def check_exist(self):
        
        not_exists_idx = []
        for idx,src_f in enumerate(self.src_files):
            if os.path.exists(f"{self.save_dir[idx]}/{src_f}"):
                logger.debug(f"Alreay have the file {self.save_dir[idx]}/{src_f} Don't need Download")
            else:
                not_exists_idx.append(idx)
                logger.debug(f"{self.save_dir[idx]}/{src_f} Don't Exist! Nedd Download!!")

        return not_exists_idx 
        
    # idx from 1
    def __delete_record(self,idx):
        self.src_files.pop(idx) 
        self.zip_files.pop(idx)
        self.address.pop(idx)


class obs_file(gnss_file):
    def __init__(self,time,site_list,config,source="mgex",time_length=1,hour=False):
        self.site_list = site_list
        self.source = source
        self.add_lock = threading.Lock()
        self.http_sessions = HttpSessions()
        self.is_hour=hour
        super().__init__(time,config,time_length)

    def __eq__(self, other):
        if self.t.year() == other.t.year() and self.t.doy() == other.t.doy():
            return True
        else:
            return False

    def init_filename(self,config):
        #self.domain = WHU_DOMAIN
        #self.method = FTP
        self.domain = CDDIS_HTTP_DOMAIN 
        self.method = HTTP
        self.obs_save_dir = config.obs_dir
        def temp_path(t):
            #if self.source == "mgex" and t.year() < 2017:
            #    return f"/gnss/data/campaign/mgex/daily/rinex3/{t.year()}/{t.str_doy()}/{t.str_yr()}d"
            if not self.is_hour:
                return f"/gps/data/daily/{t.year()}/{t.str_doy()}/{t.str_yr()}d"
            else:
                return f"/gnss/data/highrate/{t.year()}/{t.str_doy()}/" 
        self.obs_ftp_path = temp_path
        self.crx2rnxbin = config.crx2rnx_bindir()
        # for o file
        self.obsfile_list=[]
        self.listing_failures = []

        # site_list from need download
        logger.info("Get Obs Download list")
        with self.http_sessions, ThreadPoolExecutor(max_workers=min(5, self.time_length)) as pool:
            dates = [self.t + i for i in range(self.time_length)]
            tasks = {pool.submit(self.get_download_list, day): day for day in dates}
            futures = concurrent.futures.as_completed(tasks)
            for future in iter_progress(futures, total=len(tasks), desc="Get Download list", logger=logger):
                try:
                    future.result()
                except Exception as error:
                    day = tasks[future].str_yeardoy()
                    self.listing_failures.append(day)
                    logger.error("Could not build OBS download list for %s: %s", day, error)

    def copy2dstdir(self, dst_dir,overwrite=True):
        
        #self.download()

        #sites = [src[:-1]+"o" for src in self.src_files]
        sites = self.obsfile_list
        with ThreadPoolExecutor(max_workers=50) as pool:
            all_works = [pool.submit(copyfile,d+"/"+src_file,dst_dir+"/"+src_file,overwrite=overwrite) for d,src_file in sites]
            wait(all_works,return_when=ALL_COMPLETED)

        return [site[:4].lower() for d,site in sites]

    @staticmethod
    def _usable_rinex(path):
        # A failed CRX2RNX may leave an empty file or only the version line.
        if not os.path.isfile(path):
            return False
        with open(path, "rb") as stream:
            if b"OBSERVATION DATA" not in stream.readline():
                return False
            for line in stream:
                if b"END OF HEADER" in line:
                    return bool(stream.readline().strip())
        return False

    def __missing_obs_sites(self, gnsst, sites):
        if self.is_hour:
            return list(sites)

        save_dir = self.obs_save_dir(gnsst)
        address = self.obs_ftp_path(gnsst)
        missing = []
        with self.add_lock:
            for site in sites:
                site = site.lower()
                obs_pre = f"{site}{gnsst.str_doy()}0.{gnsst.str_yr()}"
                if self._usable_rinex(os.path.join(save_dir, obs_pre + "o")):
                    self.obsfile_list.append([save_dir, obs_pre + "o"])
                elif os.path.isfile(os.path.join(save_dir, obs_pre + "d")):
                    self.src_files.append(obs_pre + "d")
                    self.zip_files.append(obs_pre + "d")
                    self.address.append(address)
                    self.save_dir.append(save_dir)
                else:
                    missing.append(site)
        return missing

    def get_download_list(self, gnsst):
        if self.site_list:
            download_sites = self.__missing_obs_sites(gnsst, self.site_list)
            if not download_sites:
                return download_sites

        if self.method == FTP:
            remote_files = self.__get_site_list_from_ftp(gnsst)
        elif self.method == HTTP:
            remote_files = self.__get_site_list_from_http(gnsst)
        else:
            raise RuntimeError("OBS download method must be FTP or HTTP")

        if not self.site_list:
            sites = sorted({site.lower() for site in remote_files})
            download_sites = self.__missing_obs_sites(gnsst, sites)

        unlisted = []
        save_dir = self.obs_save_dir(gnsst)
        address = self.obs_ftp_path(gnsst)
        with self.add_lock:
            for site in download_sites:
                site_id = site.upper() if self.source == "mgex" and gnsst.year() >= 2017 else site
                if site_id not in remote_files:
                    unlisted.append(site)
                    continue
                filename = remote_files[site_id]
                src = filename if self.is_hour else f"{site}{gnsst.str_doy()}0.{gnsst.str_yr()}d"
                self.src_files.append(src)
                self.zip_files.append(filename)
                self.address.append(address)
                self.save_dir.append(save_dir)

        if unlisted and self.site_list:
            logger.warning("OBS files not listed for %s: %s", gnsst.str_yeardoy(), ", ".join(unlisted))
        return download_sites

    def download(self, thread_num=5):
        logger.info("Begin download %s", self.__class__.__name__)
        downloaded = super().download(
            thread_num=thread_num, uncompress=not self.is_hour,
            http_sessions=self.http_sessions, report_result=False,
        )

        extracted = True
        if self.is_hour:
            logger.info("Uncompress hour obs files")
            tmp_new_src_files = []
            tmp_new_save_dir = []
            for addr, src_f in zip(self.save_dir, self.src_files):
                if not os.path.isfile(os.path.join(addr, src_f)):
                    extracted = False
                    continue
                tmp_dir = f"{addr}/tmp_{src_f}"
                create_dir(tmp_dir)
                tar_single_command = f"tar -xvf {addr}/{src_f} --strip-components=7 -C {tmp_dir}"
                if os.system(tar_single_command) == 0:
                    for file in os.listdir(tmp_dir):
                        uncompressfile(f"{tmp_dir}/{file}")
                        tmp_new_src_files.append(file[:-3])
                        tmp_new_save_dir.append(addr)
                    os.system(f"mv {tmp_dir}/* {addr}/")
                else:
                    extracted = False
                os.system(f"rm -rf {tmp_dir}")
            self.src_files = tmp_new_src_files
            self.save_dir = tmp_new_save_dir

        total = len(self.src_files)
        crx_files = [
            (directory, filename)
            for directory, filename in zip(self.save_dir, self.src_files)
            if os.path.isfile(os.path.join(directory, filename))
        ]
        succeeded = 0
        if crx_files:
            logger.info("Crx2Rnx.....")
            with ThreadPoolExecutor(max_workers=50) as pool:
                tasks = {
                    pool.submit(self.__convert_crx, directory, filename): filename
                    for directory, filename in crx_files
                }
                futures = concurrent.futures.as_completed(tasks)
                for future in iter_progress(futures, total=len(tasks), desc="Crx2Rnx", logger=logger):
                    try:
                        self.obsfile_list.append(future.result())
                        succeeded += 1
                    except (Exception, SystemExit) as error:
                        logger.error("Crx2Rnx failed for %s: %s", tasks[future], error)

        outcome = downloaded and extracted and not self.listing_failures and succeeded == total
        self._log_download_result(total, succeeded, outcome)
        return outcome

    def __convert_crx(self, directory, filename):
        source = os.path.join(directory, filename)
        rnx_file = filename[:-4] + ".rnx" if filename.endswith(".crx") else filename[:-1] + "o"
        # Convert beside the destination and only publish a verified output.
        with tempfile.TemporaryDirectory(dir=directory) as staging:
            staged_source = os.path.join(staging, filename)
            os.symlink(os.path.abspath(source), staged_source)
            run(f"{self.crx2rnxbin} -f {staged_source}")
            converted = os.path.join(staging, rnx_file)
            if not self._usable_rinex(converted):
                raise RuntimeError(f"Conversion did not produce usable {rnx_file}")
            os.replace(converted, os.path.join(directory, rnx_file))
        removefile(source)
        return [directory, rnx_file]

    def __get_site_list_from_ftp(self,t):

        try:
            with ftplib.FTP(self.domain,timeout=30) as myftp:
                myftp.login()
                myftp.cwd(self.obs_ftp_path(t))
                files = []
                try:
                    files = myftp.nlst()
                except ftplib.error_perm as resp:
                    if str(resp) == "550 No files found":
                        logger.warning(f"No files in ftp server:{self.domain} directory:{self.obs_ftp_path(t)}")
                    else:
                        raise resp
                map_files = { f[:4]:f for f in files}
        except Exception:
            return {}
 
        return map_files

    def __get_site_list_from_http(self, t):
        url = self.domain + self.obs_ftp_path(t) + "/*?list"
        for attempt in range(1, 4):
            try:
                with self.http_sessions.get(url, stream=True, timeout=60) as response:
                    response.raise_for_status()
                    listing = response.text
                if listing.lstrip().startswith("<"):
                    raise requests.RequestException("Received HTML instead of an OBS file list")
                break
            except requests.RequestException as error:
                if attempt == 3:
                    raise
                logger.warning("OBS listing attempt %d failed for %s: %s", attempt, t.str_yeardoy(), error)

        files = [line.split()[0] for line in listing.splitlines() if line.strip() and "#" not in line]
        if self.is_hour:
            files = [file for file in files if file.endswith(("d.tar", "crx.tar"))]
        return {file[:4]: file for file in files}


class clk_file(gnss_file):
    def __init__(self,time,config,AC="igs",Interval="30",time_length=1):
        self.AC = AC
        self.intv = int(Interval)
        super().__init__(time,config,time_length)

    @time_length_decorator
    def init_filename(self,config):
        if self.AC == "igs":
            if  self.intv == 30:
                self.src_files.append(f"igs{self.t.gwk()}{self.t.gwkd()}.clk_30s")
            else:
                self.src_files.append(f"igs{self.t.gwk()}{self.t.gwkd()}.clk")

            self.zip_files.append(self.src_files[-1]+".Z")
            self.address.append(f"/gps/products/{self.t.gwk()}")
            self.domain = CDDIS_HTTP_DOMAIN
            self.save_dir.append(config.clk_dir(self.t))

        elif self.AC == "igr":
            self.src_files.append(f"igr{self.t.gwk()}{self.t.gwkd()}.clk")
            self.zip_files.append(self.src_files[-1]+".Z")
            self.address.append(f"/gps/products/{self.t.gwk()}")
            self.domain = CDDIS_HTTP_DOMAIN
            self.save_dir.append(config.clk_dir(self.t))

        elif self.AC == "gbm":
            if self.t.gwk() <=2037:
                self.src_files.append(f"gbm{self.t.gwk()}{self.t.gwkd()}.clk")
                self.zip_files.append(self.src_files[-1]+".Z")
            else:
                self.src_files.append(f"GFZ0MGXRAP_{self.t.str_yeardoy()}0000_01D_30S_CLK.CLK")
                self.zip_files.append(self.src_files[-1]+".gz")
            self.address.append(f"/pub/gps/products/{self.t.gwk()}")
            #self.domain = CDDIS_HTTP_DOMAIN
            self.domain = WHU_DOMAIN
            self.method = FTP
            self.save_dir.append(config.clk_dir(self.t))

        elif self.AC == "wum":
            if self.t.gwk() <=2033:
                self.src_files.append(f"wum{self.t.gwk()}{self.t.gwkd()}.clk")
                self.zip_files.append(self.src_files[-1]+".Z")
            else:
                self.src_files.append(f"WUM0MGXFIN_{self.t.str_yeardoy()}0000_01D_30S_CLK.CLK")
                self.zip_files.append(self.src_files[-1]+".gz")
            self.address.append(f"/pub/gps/products/{self.t.gwk()}")
            self.domain = WHU_DOMAIN
            self.method = FTP
            #self.domain = CDDIS_HTTP_DOMAIN
            self.save_dir.append(config.clk_dir(self.t))

        elif self.AC == "esa":
            if self.intv != 30:
                raise ValueError("ESA final clocks require a 30 s interval")
            self.src_files.append(f"ESA0OPSFIN_{self.t.str_yeardoy()}0000_01D_30S_CLK.CLK")
            self.zip_files.append(self.src_files[-1] + ".gz")
            self.address.append(f"/gps/products/{self.t.gwk()}")
            self.domain = CDDIS_HTTP_DOMAIN
            self.method = HTTP
            self.save_dir.append(config.clk_dir(self.t))

        elif self.AC == "cod":
            if self.intv==5:
                self.src_files.append(f"cod{self.t.gwk()}{self.t.gwkd()}.clk_05s")
                self.zip_files.append(self.src_files[-1]+".Z")
                self.address.append(f"/pub/gps/products/{self.t.gwk()}")
            else:
                if self.t.gwk() <= 1961:
                    self.src_files.append(f"com{self.t.gwk()}{self.t.gwkd()}.clk")
                    self.zip_files.append(self.src_files[-1]+".Z")
                else :
                    self.src_files.append(f"COD0MGXFIN_{self.t.str_yeardoy()}0000_01D_30S_CLK.CLK")
                    self.zip_files.append(self.src_files[-1]+".gz")
                self.address.append(f"/gps/products/{self.t.gwk()}")
            self.domain = CDDIS_HTTP_DOMAIN
            self.method = HTTP
            #self.domain = WHU_DOMAIN
            #self.method = FTP
            self.save_dir.append(config.clk_dir(self.t))

        elif self.AC == "grg_rap":
            self.src_files.append(f"GRG0OPSRAP_{self.t.str_yeardoy()}0000_01D_30S_CLK.CLK")
            self.zip_files.append(self.src_files[-1]+".gz")
            self.address.append(f"/gps/products/{self.t.gwk()}")
            self.domain = CDDIS_HTTP_DOMAIN
            self.method = HTTP


            #self.src_files.append(f"COD{self.t.gwk()}{self.t.gwkd()}.CLK_R")
            #self.zip_files.append(self.src_files[-1])
            #self.address.append("/CODE")
            #self.domain = DCB_DOMAIN
            #self.method = FTP
            self.save_dir.append(config.clk_dir(self.t))


        elif self.AC == "cod_rap":
            self.src_files.append(f"COD0OPSRAP_{self.t.str_yeardoy()}0000_01D_30S_CLK.CLK")
            self.zip_files.append(self.src_files[-1]+".gz")
            self.address.append(f"/gps/products/{self.t.gwk()}")
            self.domain = CDDIS_HTTP_DOMAIN
            self.method = HTTP


            #self.src_files.append(f"COD{self.t.gwk()}{self.t.gwkd()}.CLK_R")
            #self.zip_files.append(self.src_files[-1])
            #self.address.append("/CODE")
            #self.domain = DCB_DOMAIN
            #self.method = FTP
            self.save_dir.append(config.clk_dir(self.t))

        elif self.AC == "cnt":
            self.src_files.append(f"cnt{self.t.gwk()}{self.t.gwkd()}.clk")
            self.zip_files.append(self.src_files[-1]+".gz")
            self.address.append("/")
            self.domain = CNT_HTTP_DOMAIN
            self.method = HTTP
            self.save_dir.append(config.clk_dir(self.t))
        
        elif self.AC == "grm":
            self.src_files.append(f"GRG0MGXFIN_{self.t.str_yeardoy()}0000_01D_30S_CLK.CLK")
            self.zip_files.append(self.src_files[-1]+".gz")
            self.address.append(f"/pub/gps/products/mgex/{self.t.gwk()}")
            self.domain = WHU_DOMAIN
            self.method = FTP
            self.save_dir.append(config.clk_dir(self.t))

        self.src_files[-1] = f"{self.AC.lower()}{self.t.gwk():4}{self.t.gwkd()}.clk"
        
class sp3_file(gnss_file):
    def __init__(self,time,config,AC="igs",time_length=1):
        self.AC = AC
        super().__init__(time,config,time_length)

    @time_length_decorator
    def init_filename(self,config):
        if self.AC == "igs":
            self.src_files.append(f"igs{self.t.gwk()}{self.t.gwkd()}.sp3")
            self.zip_files.append(self.src_files[-1]+".Z")
            self.address.append(f"/gps/products/{self.t.gwk()}")
            self.domain = CDDIS_HTTP_DOMAIN
            self.save_dir.append(config.sp3_dir(self.t))

        elif self.AC == "igr":
            self.src_files.append(f"igr{self.t.gwk()}{self.t.gwkd()}.sp3")
            self.zip_files.append(self.src_files[-1]+".Z")
            self.address.append(f"/gps/products/{self.t.gwk()}")
            self.domain = CDDIS_HTTP_DOMAIN
            self.save_dir.append(config.sp3_dir(self.t))

        elif self.AC == "gbm":
            if self.t.gwk() <=2037:
                self.src_files.append(f"gbm{self.t.gwk()}{self.t.gwkd()}.sp3")
                self.zip_files.append(self.src_files[-1]+".Z")
            else:
                self.src_files.append(f"GFZ0MGXRAP_{self.t.str_yeardoy()}0000_01D_05M_ORB.SP3")
                self.zip_files.append(self.src_files[-1]+".gz")
            self.address.append(f"/gps/products/{self.t.gwk()}")
            self.domain = CDDIS_HTTP_DOMAIN
            self.method = HTTP
            #self.domain = WHU_DOMAIN
            #self.method = FTP
            self.save_dir.append(config.sp3_dir(self.t))

        elif self.AC == "wum":
            if self.t.gwk() <=2033:
                self.src_files.append(f"wum{self.t.gwk()}{self.t.gwkd()}.sp3")
                self.zip_files.append(self.src_files[-1]+".Z")
            elif self.t.gwk() < 2241:
                self.src_files.append(f"WUM0MGXFIN_{self.t.str_yeardoy()}0000_01D_15M_ORB.SP3")
                self.zip_files.append(self.src_files[-1]+".gz")
            else:
                self.src_files.append(f"WUM0MGXFIN_{self.t.str_yeardoy()}0000_01D_05M_ORB.SP3")
                self.zip_files.append(self.src_files[-1]+".gz")

            self.address.append(f"/gps/products/{self.t.gwk()}")
            self.domain =  CDDIS_HTTP_DOMAIN
            self.method = HTTP
            #self.domain = WHU_DOMAIN
            #self.method = FTP
            self.save_dir.append(config.sp3_dir(self.t))

        elif self.AC == "wum_ultra":
            self.src_files.append(f"WUM0MGXULT_{self.t.str_yeardoy()}{self.t.str_hour()}00_01D_05M_ORB.SP3")
            self.zip_files.append(self.src_files[-1]+".gz")
            self.domain = CDDIS_HTTP_DOMAIN
            self.method = HTTP
            self.address.append(f"/gps/products/{self.t.gwk()}/")
            self.save_dir.append(config.sp3_dir(self.t))

        elif self.AC == "cod_ultra":
            self.src_files.append(f"COD0OPSULT_{self.t.str_yeardoy()}{self.t.str_hour()}00_02D_05M_ORB.SP3")
            self.zip_files.append(self.src_files[-1]+".gz")
            self.domain = CDDIS_HTTP_DOMAIN
            self.method = HTTP
            self.address.append(f"/gps/products/{self.t.gwk()}/")
            self.save_dir.append(config.sp3_dir(self.t))

        elif self.AC == "esa_ultra":
            self.src_files.append(f"ESA0OPSULT_{self.t.str_yeardoy()}{self.t.str_hour()}00_02D_15M_ORB.SP3")
            self.zip_files.append(self.src_files[-1]+".gz")
            self.domain = CDDIS_HTTP_DOMAIN
            self.method = HTTP
            self.address.append(f"/gps/products/{self.t.gwk()}/")
            self.save_dir.append(config.sp3_dir(self.t))

        elif self.AC == "gfz_ultra":
            self.src_files.append(f"GFZ0OPSULT_{self.t.str_yeardoy()}{self.t.str_hour()}00_02D_05M_ORB.SP3")
            self.zip_files.append(self.src_files[-1]+".gz")
            self.domain = CDDIS_HTTP_DOMAIN
            self.method = HTTP
            self.address.append(f"/gps/products/{self.t.gwk()}/")
            self.save_dir.append(config.sp3_dir(self.t))


        elif self.AC == "esa":
            self.src_files.append(f"ESA0OPSFIN_{self.t.str_yeardoy()}0000_01D_05M_ORB.SP3")
            self.zip_files.append(self.src_files[-1] + ".gz")
            self.address.append(f"/gps/products/{self.t.gwk()}")
            self.domain = CDDIS_HTTP_DOMAIN
            self.method = HTTP
            self.save_dir.append(config.sp3_dir(self.t))

        elif self.AC == "cod":
            if self.t.gwk() <= 1961:
                self.src_files.append(f"com{self.t.gwk()}{self.t.gwkd()}.sp3")
                self.zip_files.append(self.src_files[-1]+".Z")
            else:
                self.src_files.append(f"COD0MGXFIN_{self.t.str_yeardoy()}0000_01D_05M_ORB.SP3")
                self.zip_files.append(self.src_files[-1]+".gz")
            self.address.append(f"/gps/products/{self.t.gwk()}")
            self.domain = CDDIS_HTTP_DOMAIN
            self.method = HTTP
            #self.domain = WHU_DOMAIN
            #self.address.append(f"/pub/gps/products/{self.t.gwk()}")
            #self.method = FTP
            self.save_dir.append(config.sp3_dir(self.t))

        elif self.AC == "grg_rap":
            # src_files zip_files address
            self.src_files.append(f"GRG0OPSRAP_{self.t.str_yeardoy()}0000_01D_05M_ORB.SP3")
            self.zip_files.append(self.src_files[-1]+".gz")
            self.address.append(f"/gps/products/{self.t.gwk()}")
            self.domain = CDDIS_HTTP_DOMAIN
            self.method = HTTP

            #self.src_files.append(f"COD{self.t.gwk()}{self.t.gwkd()}.EPH_R")
            #self.zip_files.append(self.src_files[-1])
            #self.address.append(f"/CODE")
            #self.domain = DCB_DOMAIN 
            #self.method = FTP
            self.save_dir.append(config.sp3_dir(self.t))
 
        elif self.AC == "cod_rap":
            # src_files zip_files address
            self.src_files.append(f"COD0OPSRAP_{self.t.str_yeardoy()}0000_01D_05M_ORB.SP3")
            self.zip_files.append(self.src_files[-1]+".gz")
            self.address.append(f"/gps/products/{self.t.gwk()}")
            self.domain = CDDIS_HTTP_DOMAIN
            self.method = HTTP

            #self.src_files.append(f"COD{self.t.gwk()}{self.t.gwkd()}.EPH_R")
            #self.zip_files.append(self.src_files[-1])
            #self.address.append(f"/CODE")
            #self.domain = DCB_DOMAIN 
            #self.method = FTP
            self.save_dir.append(config.sp3_dir(self.t))
        
        elif self.AC == "cnt":
            self.src_files.append(f"cnt{self.t.gwk()}{self.t.gwkd()}.sp3")
            self.zip_files.append(self.src_files[-1]+".gz")
            self.address.append(f"/")
            self.domain = CNT_HTTP_DOMAIN
            self.method = HTTP
            self.save_dir.append(config.sp3_dir(self.t))
        
        elif self.AC == "grm":
            self.src_files.append(f"GRG0MGXFIN_{self.t.str_yeardoy()}0000_01D_05M_ORB.SP3")
            self.zip_files.append(self.src_files[-1]+".gz")
            self.address.append(f"/pub/gps/products/mgex/{self.t.gwk()}")
            self.domain = WHU_DOMAIN
            self.method = FTP
            self.save_dir.append(config.sp3_dir(self.t))

        if "ultra" not in self.AC:
            self.src_files[-1] = f"{self.AC.lower()}{self.t.gwk():4}{self.t.gwkd()}.sp3"

class snx_file(gnss_file):
    def __init__(self, time, config, time_length=1, AC="igs"):
        self.AC = AC
        super().__init__(time, config, time_length)

    @time_length_decorator
    def init_filename(self, config):
        if self.AC == "esa":
            # Retain the daily filename to distinguish it from weekly IGS coordinates.
            name = f"ESA0OPSFIN_{self.t.str_yeardoy()}0000_01D_01D_SOL.SNX"
            self.src_files.append(name)
            self.zip_files.append(name + ".gz")
            self.address.append(f"/gps/products/{self.t.gwk()}")
            self.domain = CDDIS_HTTP_DOMAIN
            self.method = HTTP
            self.save_dir.append(config.snx_dir(self.t))
            return
        if self.AC != "igs":
            raise ValueError(f"Unsupported SINEX analysis center: {self.AC}")

        snx_t = self.t - self.t.gwkd()
        if snx_t.gwk() <= 2237:
            "igs22P2237.snx.Z"
            snx_zipfilename = f"igs{snx_t.str_yr()}P{snx_t.gwk()}.snx.Z"
        else:
            snx_zipfilename = f"IGS0OPSSNX_{snx_t.str_year()}{snx_t.str_doy()}0000_07D_07D_CRD.SNX.gz"

        snx_srcfilename = f"igs{self.t.str_yr()}P{self.t.gwk()}.snx"
        if snx_srcfilename in self.src_files:
            return

        self.src_files.append(snx_srcfilename)

        self.zip_files.append(snx_zipfilename)
        self.address.append(f"/gps/products/{self.t.gwk()}" )
        self.domain = CDDIS_HTTP_DOMAIN
        self.method = HTTP
        #self.domain = WHU_DOMAIN
        #self.method = FTP
        self.save_dir.append(config.snx_dir(self.t))

class dcb_triple_file(gnss_file):

    @time_length_decorator
    def init_filename(self, config):
        self.zip_files.append(f"CAS0MGXRAP_{self.t.str_yeardoy()}0000_01D_01D_DCB.BSX.gz")

        self.src_files.append(self.zip_files[-1][:-3])

        self.address.append(f"/pub/gps/products/mgex/dcb/{self.t.str_year()}")

        self.domain = WHU_DOMAIN
        self.method = FTP

        self.save_dir.append(config.dcb_dir(self.t))
    
class nav_file(gnss_file):

    @time_length_decorator
    def init_filename(self,config):
        
        self.zip_files.append(f"brdc{self.t.str_doy()}0.{self.t.str_yr()}n.gz") 
        self.src_files.append(self.zip_files[-1][:-3])
        self.address.append(f"/gps/data/daily/{self.t.year()}/brdc")
        self.save_dir.append(config.nav_dir(self.t))

        self.zip_files.append(f"brdc{self.t.str_doy()}0.{self.t.str_yr()}g.gz")
        self.src_files.append(self.zip_files[-1][:-3])
        self.address.append(f"/gps/data/daily/{self.t.year()}/brdc")
        self.save_dir.append(config.nav_dir(self.t))

        self.zip_files.append(f"BRDM00DLR_S_{self.t.str_yeardoy()}0000_01D_MN.rnx.gz")
        self.src_files.append(f"brdm{self.t.str_doy()}0.{self.t.str_yr()}p")
        self.address.append(f"/gps/data/daily/{self.t.year()}/brdc")
        self.save_dir.append(config.nav_dir(self.t))

        self.domain = CDDIS_HTTP_DOMAIN
        self.method = HTTP
       
class dcb_file(gnss_file):

    @time_length_decorator
    def init_filename(self,config):

        if f"P1C1{self.t.str_yr()}{self.t.str_month()}.DCB.Z" in self.zip_files:
            return 

        self.zip_files.append(f"P1C1{self.t.str_yr()}{self.t.str_month()}.DCB.Z")
        self.zip_files.append(f"P1P2{self.t.str_yr()}{self.t.str_month()}.DCB.Z")
        self.zip_files.append(f"P2C2{self.t.str_yr()}{self.t.str_month()}_RINEX.DCB.Z")

        self.src_files.append(self.zip_files[-3][:-2])
        self.src_files.append(self.zip_files[-2][:-2])
        self.src_files.append(f"P2C2{self.t.str_yr()}{self.t.str_month()}.DCB")

        dcb_dir = f"/CODE/{self.t.year()}"
        self.address= self.address + [dcb_dir]*3

        self.domain = DCB_DOMAIN
        self.method = FTP

        self.save_dir.append(config.dcb_dir(self.t))
        self.save_dir.append(config.dcb_dir(self.t))
        self.save_dir.append(config.dcb_dir(self.t))

class bia_file(gnss_file):
    def __init__(self,time,config,AC,time_length=1):
        self.AC = AC
        super().__init__(time,config,time_length)
    
    @time_length_decorator
    def init_filename(self,config):
        if self.AC == 'cod':
            self.src_files.append(f"cod{self.t.gwk()}{self.t.gwkd()}.osb")
            self.zip_files.append(f'COD0MGXFIN_{self.t.str_yeardoy()}00000_01D_01D_OSB.BIA.gz')
            self.address.append(f"/pub/gps/products/mgex/{self.t.gwk()}")
            self.domain = WHU_DOMAIN
            self.method = FTP
            self.save_dir.append(config.bia_dir(self.t))
        
        elif self.AC == 'grm':
            if f"P1C1{self.t.str_yr()}{self.t.str_month()}.DCB.Z" in self.zip_files:
                return 
            self.zip_files.append(f"P1C1{self.t.str_yr()}{self.t.str_month()}.DCB.Z")
            self.zip_files.append(f"P2C2{self.t.str_yr()}{self.t.str_month()}_RINEX.DCB.Z")

            self.src_files.append(self.zip_files[-2][:-2])
            self.src_files.append(f"P2C2{self.t.str_yr()}{self.t.str_month()}.DCB")

            dcb_dir = f"/CODE/{self.t.year()}"
            self.address= self.address + [dcb_dir]*3

            self.domain = DCB_DOMAIN
            self.method = FTP

            self.save_dir.append(config.dcb_dir(self.t))
            self.save_dir.append(config.dcb_dir(self.t))
        
        else:
            pass

class ion_file(gnss_file):

    @time_length_decorator
    def init_filename(self,config):
        if f"COD{self.t.gwk()}{self.t.gwkd()}.ION.Z" in self.zip_files:
            return
        
        self.domain = DCB_DOMAIN
        self.method = FTP

        self.zip_files.append(f"COD{self.t.gwk()}{self.t.gwkd()}.ION.Z")
        self.src_files.append(self.zip_files[-1][:-2])
        self.address.append(f"/CODE/{self.t.str_year()}")
        self.save_dir.append(config.ion_dir(self.t))

class leo_slr_file(gnss_file):
    def __init__(self,time,config,sat,time_length=1):
        self.sat = sat
        super().__init__(time,config,time_length)

    @time_length_decorator
    def init_filename(self,config):
        slr_sats =["gracea","graceb","gracefo1","gracefo2","swarma","swarmb","swarmc","sentinel3a","sentinel3b","jason2","jason3"]

        self.domain = SLR_DOMAIN
        self.method = FTP
        
        if self.sat in slr_sats:
            if f"{self.sat}_{self.t.year()}{self.t.str_month()}{self.t.str_day()}.npt" in self.src_files:
                pass 
            self.src_files.append(f"{self.sat}_{self.t.year()}{self.t.str_month()}{self.t.str_day()}.npt")
            self.zip_files.append(self.src_files[-1])
            self.address.append(f"/pub/slr/data/npt_crd/{self.sat}/{self.t.year()}/")
            self.save_dir.append(config.leoslr(self.t))

class slr_file(gnss_file):

    @time_length_decorator
    def init_filename(self,config):
        slr_sats =["galileo101","galileo102","galileo103","galileo104","galileo201","galileo202","galileo203","galileo204",
                 "galileo205","galileo206","galileo207","galileo208","galileo209","galileo210","galileo211","galileo212",
                 "galileo213","galileo214","galileo215","galileo216","galileo217","galileo218","galileo219","galileo220",
                 "galileo221","galileo222","qzs1","qzs2","qzs3","qzs4","beidou3m2","beidou3m3","beidou3m9","beidou3m10",
                 "compassg1","compassi3","compassi5","compassi6b","compassm3",
                 ]
        glonass_slr= [f"glonass{idx}" for idx in range(100,144)]
        glonass_slr+=["glonass41","glonass95","glonass99"]
        slr_sats+=glonass_slr

        self.domain = SLR_DOMAIN
        self.method = FTP
        
        for sat in slr_sats:
            if f"{sat}_{self.t.year()}{self.t.str_month()}.npt" in self.src_files:
                continue 
            self.src_files.append(f"{sat}_{self.t.year()}{self.t.str_month()}.npt")
            self.zip_files.append(self.src_files[-1])
            self.address.append(f"/pub/slr/data/npt_crd/{sat}/{self.t.year()}/")
            self.save_dir.append(config.slr_dir())

class upd_file(gnss_file):
    @time_length_decorator
    def init_filename(self,config):
        self.domain = SLR_DOMAIN
        self.method = FTP
        
        self.src_files.append(f"upd_test")
        self.zip_files.append(self.src_files[-1])
        self.address.append(f"")
        self.save_dir.append("")
    
class leo_file(gnss_file):

    def __init__(self,time,config,satName,fileType,time_length=1):
        self.leoInfo = leo_file_info(time,satName,fileType)
        super().__init__(time,config,time_length)
    
    @time_length_decorator
    def init_filename(self,config):
        self.src_files.append(self.leoInfo.saveFileName(self.t))
        self.zip_files.append(self.leoInfo.zipFileName(self.t))
        self.address.append(self.leoInfo.ftpPath(self.t))
        self.domain = self.leoInfo.ftpDomain()
        self.method = FTP
        self.save_dir.append(config.tmp_save_dir())

class leo_file_info:
    def __init__(self,time,satName,fileType):
        '''
        example:
        t, swaa, sp3
        t, swab, gps
        t, swac, att
        t, grac, ''
        '''
        self.sat = leo_abbr(satName)
        self.id = satName[3:].lower()
        self.fileType = fileType.lower()

    def ftpDomain(self):
        if self.sat == 'swarm':
            return SWARM_DOMAIN
        elif self.sat == 'grace':
            return GRACE_DOMAIN
        else:
            logger.info('Not support this kind satllite!')
            exit()
    
    def ftpPath(self,t):
        if self.sat == 'swarm':
            if self.fileType == 'gps':
                return f'/Level1b/Entire_mission_data/GPSx_RO/Sat_{self.id.upper()}'
            elif self.fileType == 'sp3':
                return f'/Level2daily/Entire_mission_data/POD/RD/Sat_{self.id.upper()}'
            elif self.fileType == 'att':
                return f'/Level1b/Entire_mission_data/STRxATT/Sat_{self.id.upper()}'
        elif self.sat == 'grace':
            return f'/grace-fo/Level-1B/JPL/INSTRUMENT/RL04/{t.str_year()}'

    def zipFileName(self,t):
        gnss_t = t - 1 
        if self.sat == 'swarm':
            if self.fileType == 'gps':
                return f'SW_OPER_GPS{self.id.upper()}_RO_1B_{t.str_year()}{t.str_month()}{t.str_day()}T000000_{t.str_year()}{t.str_month()}{t.str_day()}T235959_0402.ZIP'
            elif self.fileType == 'sp3':
                return f'SW_OPER_SP3{self.id.upper()}COM_2__{gnss_t.str_year()}{gnss_t.str_month()}{gnss_t.str_day()}T235942_{t.str_year()}{t.str_month()}{t.str_day()}T235942_0101.ZIP'
            elif self.fileType == 'att':
                return f'SW_OPER_STR{self.id.upper()}ATT_1B_{t.str_year()}{t.str_month()}{t.str_day()}T000000_{t.str_year()}{t.str_month()}{t.str_day()}T235959_0402.CDF.ZIP'
        elif self.sat == 'grace':
            return f'gracefo_1B_{t.str_ymd()}_RL04.ascii.noLRI.tgz'
	
    def saveFileName(self,t):
        if self.fileType == 'gps':
            return f'{self.sat[0:3].lower()}{self.id.lower()}{t.str_doy()}0.{t.str_yr()}o'
        elif self.fileType == 'sp3':
            return f'{self.sat[0:3].lower()}{self.id.lower()}{t.str_doy()}0.sp3'
        elif self.fileType == 'att':
            return f'att_{t.str_yr()}{t.str_doy()}_{self.sat}-{self.id.lower()}'
        elif self.fileType == '':
            '''
            default return obsfile
            mainly for grace file download
            '''
            return f'{self.sat[0:3].lower()}{self.id.lower()}{t.str_doy()}.{t.str_yr()}o'

def leo_abbr(satName):
    if satName[0:3].lower() == 'swa':
        return 'swarm'
    elif satName[0:3].lower() == 'gra':
        return 'grace'
    else:
        logger.info('Not support this kind satllite!')
        exit()
    
if __name__ == "__main__":
    download_test()
    
