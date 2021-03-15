#-*- coding-f:utf-8 -*-

import os
import sys
import argparse
from ultra_pod_app.igu_tool import igu_main
from ultra_pod_app.igu_scheduler import scheduler_main

if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument("year",help="year",type=int)
    parser.add_argument("doy",help="doy",type=int)
    parser.add_argument("hour",help="hour",type=int)
    parser.add_argument("pod_type",choices=['scheduler','tool','prepare'],help="make the pod application type") 
    args = parser.parse_args()

    year = args.year
    doy = args.doy
    hour = args.hour
    pod_type = args.pod_type

    if pod_type == "scheduler":
        '''run scheduler'''
        scheduler_main()
    elif pod_type == "tool":
        '''run tool: given time'''
        igu_main(year,doy,hour,'/home/iGMAS/igu_sysdata/igu_config.ini')
    elif pod_type == "prepare":
        '''run tool: given time'''
        igu_main(year,doy,hour,'/home/iGMAS/igu_sysdata/igu_config.ini','prepare')
