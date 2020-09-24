#-*- coding:utf-8 -*-

import os
import logging

from utils.file_operation import copyfile,movefile
from utils.decorator import process_logger_decorator

logging.basicConfig(level=logging.INFO)


SCIPTES_DIR = os.getcwd()
WORK_DIR = SCIPTES_DIR+"/../"
UPDSYS_DIR = f"{SCIPTES_DIR}/templates/upd_sysdata"
CONFIG_DIR = f"{SCIPTES_DIR}/templates/config"

def create_dir(dir_name):
    dir_name = f"{WORK_DIR}/{dir_name}"
    if not os.path.exists(dir_name):
        os.makedirs(dir_name)
        logging.info(f"Create {dir_name}")

@process_logger_decorator(logging,"Update Config file")
def update_config():
    create_dir("config")
    config_file = os.listdir(CONFIG_DIR)
    for f in config_file:
        copyfile(CONFIG_DIR+"/"+f,WORK_DIR+"/config/"+f,overwrite=True)

@process_logger_decorator(logging,"Update UPD sys file")
def update_updsysdata():
    create_dir("upd_sysdata")
    sys_files = os.listdir(UPDSYS_DIR)
    for f in sys_files:
        copyfile(UPDSYS_DIR+"/"+f,WORK_DIR+"/upd_sysdata/"+f,overwrite=True)

def main():

    create_dir("config")
    create_dir("gnss_data")
    create_dir("gnss_product")
    create_dir("log")
    create_dir("project")
    create_dir("software/great")
    create_dir("software/pod")
    create_dir("sys_data")
    create_dir("upd_sysdata")

    update_config()
    update_updsysdata()

if __name__ == "__main__":
    main() 