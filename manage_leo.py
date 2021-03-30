#-*- coding-f:utf-8 -*-

import os
import argparse
from leo_app.leo_tool import leo_tool
from leo_app.leo_scheduler import scheduler_main

if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument("year",help="year",type=int)
    parser.add_argument("doy",help="doy",type=int)
    parser.add_argument("count",help="days calculate",type=int)
    parser.add_argument("pod_type",choices=['scheduler','tool','prepare'],help="make the pod application type")
    parser.add_argument('--verbose', '-v', help='absolute path of config file',type=str) 
    args = parser.parse_args()

    year = args.year
    doy = args.doy
    count = args.count
    cfname = args.verbose
    pod_type = args.pod_type

    if pod_type == "scheduler":
        scheduler_main()
    elif pod_type == "tool":
        leo_tool(year,doy,count,cfname)
    elif pod_type == "prepare":
        leo_tool(year,doy,count,cfname,True)