#-*- coding:utf-8 -*-

import sys
import argparse
from pod_app.pod_tool import pod_tool
from pod_app.scheduler_pod import scheduler_main

if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument("year",help="year",type=int)
    parser.add_argument("doy",help="doy",type=int)
    parser.add_argument("count",help="days calculate",type=int)
    parser.add_argument("pod_type",choices=['scheduler','tool','prepare'],help="make the pod application type")
    parser.add_argument('--verbose', '-v', help='absolute path of config file',type=str) 
    args = parser.parse_args()

    year=args.year
    doy=args.doy
    count=args.count
    pod_type=args.pod_type
    config_file=args.verbose

    if pod_type == "scheduler":
        scheduler_main()
    elif pod_type == "tool":
        pod_tool(year,doy,count,'tool')
    elif pod_type == "prepare":
        pod_tool(year,doy,count,'tool',True)

    


