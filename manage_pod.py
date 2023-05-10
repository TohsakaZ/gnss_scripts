#-*- coding:utf-8 -*-

import sys
import argparse
import logging


mainlogger = logging.getLogger("main")
stream_handler = logging.StreamHandler()
brief_formatter = logging.Formatter(fmt="%(asctime)s -- [%(levelname)5s] -- %(message)s")
stream_handler.setFormatter(brief_formatter)
stream_handler.setLevel(logging.INFO)
#mainlogger.addHandler(stream_handler)

streamlogger = logging.getLogger("stream")
streamlogger.setLevel(logging.DEBUG)
streamlogger.addHandler(stream_handler)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("year",help="year",type=int)
    parser.add_argument("doy",help="doy",type=int)
    parser.add_argument("count",help="days calculate",type=int)
    parser.add_argument("pod_type",choices=['scheduler','tool','clock_repair','prepare_tb',"prepare_ics","srif"],help="make the pod application type")
    parser.add_argument("config_file",help="config file path")
    args = parser.parse_args()

    year=args.year
    doy=args.doy
    count=args.count
    pod_type=args.pod_type
    config_file=args.config_file

    from pod_app.pod_tool import pod_tool
    from pod_app.scheduler_pod import scheduler_main

    if pod_type == "scheduler":
        scheduler_main(config_file)
    else:
        streamlogger.info(f"Pod Task: {pod_type} {year} {doy} {count}. ConfigFile: {config_file}")
        pod_tool(year,doy,count,'tool',config_file,pod_type)
        streamlogger.info(f"Pod Task: {config_file} Finish!")
        

    


