#-*- coding:utf-8 -*-

import os
import logging
from utils.transport import sftp_download,sftp_upload


whu_hpc = "202.114.96.177"
remote_user = "zhaoyehao"
remote_passwd = "1msye9oJ7q"

sgg1 = "172.16.2.101"
sgg_user = "zhenghongjie"
sgg_passwd = "zhenghongjie"


sat_list = ["se3a","se3b","grac","grad","swaa","swab","swac"]


def download_leo():
    for doy in range(209,210):
        for sat in sat_list:
            obs_path = f"/scratch/zhaoyehao/RefFrameCal/data/obs/2021/{doy}"
            leo_obs= f"{sat}{doy}0.21o"
            local_obs_path = f"/home/zhenghongjie/work/gnss_data/obs_new/2021/{doy}"

            sp3_path = f"/scratch/zhaoyehao/RefFrameCal/data/leosp3/2021"
            leo_sp3 = f"{sat}{doy}0.sp3"
            local_sp3_path = f"/home/zhenghongjie/work/gnss_data/sp3/2021/{doy}"

            sftp_download(whu_hpc,remote_user,remote_passwd,leo_obs,obs_path,local_obs_path)
            sftp_download(whu_hpc,remote_user,remote_passwd,leo_sp3,sp3_path,local_sp3_path)

def upload_leo():
    for doy in range(211,217):
        for sat in sat_list:
            obs_path = f"/cache/zhenghongjie/gnss_data/obs/2021/{doy}"
            leo_obs= f"{sat}{doy}0.21o"
            local_obs_path = f"/home/zhenghongjie/work/gnss_data/obs_new/2021/{doy}"

            sp3_path = f"/cache/zhenghongjie/gnss_data/sp3/2021/{doy}"
            leo_sp3 = f"{sat}{doy}0.sp3"
            local_sp3_path = f"/home/zhenghongjie/work/gnss_data/sp3/2021/{doy}"

            sftp_upload(sgg1,sgg_user,sgg_passwd,leo_obs,obs_path,local_obs_path)
            sftp_upload(sgg1,sgg_user,sgg_passwd,leo_sp3,sp3_path,local_sp3_path)


def copy_ics(leo_sat):
    local_dir = f"/home/zhenghongjie/work/project/podflt_{leo_sat}_2021210/result/ics_2021210_L"

    remote_dir = f"/home/zhenghongjie/work/gnss_data/ics/2021/210/ics_2021210_{leo_sat}"

    os.system(f"cp {local_dir} {remote_dir}")

if __name__=="__main__":
    logging.basicConfig(level=logging.INFO) 
    #download_leo()
    upload_leo()
    #for sat in sat_list:
    #    copy_ics(sat)

        