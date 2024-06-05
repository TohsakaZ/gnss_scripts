#-*- coding:utf-8 -*-

import sys
import argparse
import logging


mainlogger = logging.getLogger()
mainlogger.setLevel(logging.DEBUG)
stream_handler = logging.StreamHandler()
brief_formatter = logging.Formatter(fmt="%(asctime)s -- [%(levelname)s] -- %(message)s")
stream_handler.setFormatter(brief_formatter)
stream_handler.setLevel(logging.INFO)
mainlogger.addHandler(stream_handler)

#streamlogger = logging.getLogger("stream")
#streamlogger.setLevel(logging.DEBUG)
#streamlogger.addHandler(stream_handler)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("pod_type",choices=['scheduler','tool','clock_repair','prepare_tb',"prepare_ics","srif","srif_leo","srif_combine","orbdif","sp3orb","clkdif"],help="make the pod application type")
    parser.add_argument("config_file",help="config file path")
    parser.add_argument('--clear',action="store_true",help="Remove the exist files in the working directory")
    args = parser.parse_args()

    pod_type=args.pod_type
    config_file=args.config_file
    clear_flag =args.clear

    from pod_app.pod_tool import pod_tool
    from pod_app.scheduler_pod import scheduler_main

    if pod_type == "scheduler":
        scheduler_main(config_file)
    else:
        mainlogger.info(f"Pod Task: {pod_type}. ConfigFile: {config_file}")
        pod_tool(config_file,pod_type,clear_flag)
        mainlogger.info(f"Pod Task: {config_file} Finish!")
        

    


