#-*- coding-f:utf-8 -*-

import os
import argparse
from leo_app.leo_tool import leo_tool
from leo_app.scheduler_leo_great import scheduler_main

if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument("year",help="year",type=int)
    parser.add_argument("doy",help="doy",type=int)
    parser.add_argument("count",help="days calculate",type=int)
    parser.add_argument("pod_type",choices=['scheduler','tool'],help="make the pod application type")
    # parser.add_argument("sat",help="type of satellite")
    args = parser.parse_args()

    year=args.year
    doy=args.doy
    count=args.count
    pod_type=args.pod_type
    # sat=args.sat
    if pod_type == "scheduler":
        scheduler_main()
    elif pod_type == "tool":
        # parser.add_argument("sat",help="type of satellite")
        # sat=args.sat
        leo_tool(year,doy,count,'grace-c')
