#-*- coding:utf-8 -*-

import os
import argparse
from utils.transport import upload

parser = argparse.ArgumentParser(description ="Upload to igmas products server script")
parser.add_argument("src",metavar="source_file",help="the source file path")
parser.add_argument("dst",metavar="target_directory",help="the target path")
args = parser.parse_args()

host = "172.18.120.0"
username = "zhenghongjie"
password = "zhenghongjie"

if __name__ == "__main__":
    #print(args.src)
    #print(args.dst)
    idx = args.src.rfind("/")
    src_path = args.src[:idx]
    src_f = args.src[idx+1:]
    os.chdir(src_path)
    upload([src_f],host,username,password,args.dst)
    
    




