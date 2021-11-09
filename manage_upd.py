#-*- coding:utf-8 -*-

import argparse
from sys import argv

from upd_app.scheduler_upd import scheduler_main
from upd_app.tool_upd import tool_main,tool_ppp,tool_ifcb

parser = argparse.ArgumentParser(description ="Starting UPD application like scheduler_upd or upd_daily")
parser.add_argument("type",choices=['scheduler','tool','tool_ppp','ifcb','clk'],
                    help="make the upd application type")
parser.add_argument('-c','--configurefile',help="configure file for upd tool [default:default.ini]")

args = parser.parse_args()

if __name__ == "__main__":
    if args.type == "scheduler":
        scheduler_main()
    elif args.type == "tool":
        tool_main(args.configurefile)
    elif args.type == "tool_ppp":
        tool_ppp(args.configurefile)
    elif args.type == "ifcb":
        tool_ifcb(args.configurefile)
