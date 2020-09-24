#-*- coding:utf-8 -*-

import sys
import argparse
from pod_app.pod_daily import pod_daily
from pod_app.scheduler_pod import scheduler_main,scheduler_igu,scheduler_igu_compare,scheduler_igu_upload,scheduler_igr

if __name__ == "__main__":
    sys.path.append("/home/qywang3/workfs/iGMAS/Scripts")

    parser = argparse.ArgumentParser()

    parser.add_argument("-year",help="year",type=int)
    parser.add_argument("-doy",help="doy",type=int)
    parser.add_argument("-count",help="days calculate",type=int)
    parser.add_argument("pod_type",choices=['scheduler','daily',"igr","igu","igu_cpr","igu_upload"],help="make the pod application type")
    args = parser.parse_args()

    pod_type=args.pod_type

    if pod_type == "scheduler":
        scheduler_main()
    elif pod_type == "daily":
        year=args.year
        doy=args.doy
        count=args.count
        pod_daily(year,doy,count,'daily')
    elif pod_type == "igu":
        scheduler_igu()
    elif pod_type == "igr":
        scheduler_igr()
    elif pod_type == "igu_cpr":
        scheduler_igu_compare()
    elif pod_type == "igu_upload":
        scheduler_igu_upload()


    


