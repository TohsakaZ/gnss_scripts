#-*- coding-f:utf-8 -*-

import os
import sys
import logging
import logging.config

from .upd_control import upd_ctl_pool
from .upd_config import upd_config
from .ppp_main import ppp_config,ppp_ctl_pool
from .ifcb_main import ifcb_ctl_pool

logger = logging.getLogger("tool")
logger.setLevel(logging.INFO)
sh = logging.StreamHandler(sys.stdout)
sh.setLevel(logging.INFO)
sh.setFormatter(logging.Formatter(fmt="%(asctime)s - %(levelname)s: %(message)s "))
file_handler = logging.FileHandler("ppp.log", "w")
file_handler.setLevel(logging.INFO)
file_handler.setFormatter(logging.Formatter(fmt="%(asctime)s - %(levelname)s: %(message)s "))
logger.addHandler(sh)
#logger.addHandler(file_handler)


def tool_main(configurefile):
    
    if not os.path.exists(configurefile):
        logger.error(f"missing configure file:{configurefile}")
        exit(1)
    upd_cfg = upd_config(configurefile)
    pool = upd_ctl_pool(upd_cfg)
    pool.logger = logger
    pool.start()
    pool.merge_pdu()

def tool_ifcb(configurefile):
    if not os.path.exists(configurefile):
        logger.error(f"missing configure file:{configurefile}")
        exit(1)
    cfg = upd_config(configurefile)
    pool = ifcb_ctl_pool(cfg)
    pool.logger = logger
    pool.start()

def tool_ppp(configurefile):

    if not os.path.exists(configurefile):
        logger.error(f"missing configure file:{configurefile}")
        exit(1)

    logging.basicConfig(handlers=[file_handler],level=logging.INFO)
    ppp_cfg = ppp_config(configurefile)
    pool = ppp_ctl_pool(ppp_cfg)
    pool.logger = logger
    pool.start()
    
    
if __name__ == "__main__":
    upd_daily()
