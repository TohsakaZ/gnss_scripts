#-*- coding:utf-8 -*-

import argparse
from download_app.scheduler_download import scheduler_ftpdowns,scheduler_update_daily,scheduler_ftpdowns_daily
from download_app.download_tool import main

parser = argparse.ArgumentParser(description ="Starting Download application like scheduler or tool or ftpdowns")
parser.add_argument("type",choices=['scheduler','tool','ftpdowns','ftpdowns_daily'],
                    help="make the download application type")
parser.add_argument('-c','--configurefile',help="configure file for dwonload tool [default:default.ini]")

args = parser.parse_args()

if __name__ == "__main__":
    if args.type == "tool":
        if main(args.configurefile) is False:
            raise SystemExit(1)
    elif args.type == "ftpdowns":
        scheduler_ftpdowns()
    elif args.type == "scheduler":
        scheduler_update_daily(args.configurefile)
    elif args.type == "ftpdowns_daily":
        scheduler_ftpdowns_daily()
