#-*- coding:utf-8 -*-

import os
import logging
import pod_app.pod_config as cfg
from utils.gnss_time import gnss_time

brief_formatter = logging.Formatter(fmt="%(asctime)s -- [%(levelname)s] -- %(message)s")

simple_formatter = logging.Formatter(fmt="%(asctime)s -- %(name)s -- [%(levelname)s] - %(message)s")

detail_formatter = logging.Formatter(fmt="%(asctime)s -- %(levelname)s -- [%(name)s -%(filename)s - %(lineno)d - %(funcName)s] %(message)s")


def set_pod_log():
	t = cfg.GlobalPodCfg.beg_day()
	log_dir=cfg.GlobalPodCfg.log_dir(t)
	if not os.path.exists(log_dir):
	    os.makedirs(log_dir)

	log_file = f"{log_dir}/pod_{t.str_yeardoy()}_{cfg.GlobalPodCfg.sat_sys()}.log"
	main_logger = logging.getLogger("main")
	main_logger.setLevel(logging.DEBUG)
	main_logger.handlers.clear()

	debugfile_handler = logging.FileHandler(log_file+"_debug",mode="w")
	debugfile_handler.setLevel(logging.DEBUG)
	debugfile_handler.setFormatter(detail_formatter)

	infofile_handler = logging.FileHandler(log_file+"_info",mode="w")
	infofile_handler.setLevel(logging.INFO)
	infofile_handler.setFormatter(brief_formatter)

	errorfile_handler = logging.FileHandler(log_file+"_error",mode="w")
	errorfile_handler.setLevel(logging.ERROR)
	errorfile_handler.setFormatter(detail_formatter)
	
	stream_handler = logging.StreamHandler()
	stream_handler.setLevel(logging.INFO)
	stream_handler.setFormatter(brief_formatter)

	main_logger.addHandler(debugfile_handler)
	main_logger.addHandler(infofile_handler)
	main_logger.addHandler(errorfile_handler)
	main_logger.addHandler(stream_handler)

