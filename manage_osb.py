#-*- coding:utf-8 -*-

import argparse
from sys import argv

from osb_app.obs_scheduler import scheduler_main

parser = argparse.ArgumentParser(description ="Starting OSB application like scheduler_upd or upd_daily")
parser.add_argument("type",choices=['scheduler'],
                    help="make the upd application type")
parser.add_argument('-c','--configurefile',help="configure file for upd tool [default:default.ini]")

args = parser.parse_args()

if __name__ == "__main__":
    if args.type == "scheduler":
        scheduler_main()
