#-*- coding-f:utf-8 -*-

import os
import argparse
from leo_app.leo_tool import leo_tool
from leo_app.scheduler_leo import scheduler_main

if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument("year",help="year",type=int)
    parser.add_argument("doy",help="doy",type=int)
    parser.add_argument("count",help="days calculate",type=int)
    parser.add_argument("pod_type",choices=['scheduler','tool'],help="make the pod application type")
    args = parser.parse_args()

    year=args.year
    doy=args.doy
    count=args.count
    pod_type=args.pod_type
    if pod_type == "scheduler":
        scheduler_main()
    elif pod_type == "tool":
        leo_tool(year,doy,count,'grace-c')