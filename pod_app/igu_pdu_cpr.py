#-*- coding:utf-8


import os
import logging
from .igu_config import igu_config
from utils.run import run
from utils.file_operation import create_dir,copyfile
from utils.gnss_file import sp3_file
from utils.gnss_time import gnss_time


logger = logging.getLogger("main.igu_compare")

def igu_pdu_slr(t, cfg):
    logger.info(f"Begin SLR {t.str_yeardoy()}")
    create_dir(cfg.work_dir()+"/slr")
    os.chdir(cfg.work_dir()+"/slr")
    os.system("rm -rf ./*")
    os.system(f"cp {cfg.sys_dir()}/* ./")
    os.system(f"cp {cfg.eop_daily_dir()}/poleut1 ./")

    try:
        copyfile(cfg.pdu_dir(t) + f"/ics_{t.str_yeardoy()}_00", f"./ics_{t.str_yeardoy()}",exist_ignore=False)
        copyfile(cfg.pdu_dir(t) + f"/cf_net_{t.str_yeardoy()}_00",f"./cf_net",exist_ignore=False)
    except FileNotFoundError as e:
        try:
            copyfile(cfg.pdu_dir(t) + f"/ics_{t.str_yeardoy()}_01", f"./ics_{t.str_yeardoy()}",exist_ignore=False)
            copyfile(cfg.pdu_dir(t) + f"/cf_net_{t.str_yeardoy()}_01",f"./cf_net",exist_ignore=False)
        except FileNotFoundError as e:
            logger.warning(str(e))
            logger.info("SLR Finish!")
            return
    

    os.system("sed -i 's/151200/86400/' cf_net")
    quality_dir = cfg.pdu_dir(t) + "/quality"
    create_dir(quality_dir)

    slr_file= f"slr_{t.str_yeardoy()}"
    if not os.path.exists(quality_dir+f"/{slr_file}"):
        oi_command = cfg.bin_dir()+f"/oi_out cf_net ics_{t.str_yeardoy()} > tmp_oi"
        slr_command = cfg.bin_dir()+f"/slromc cf_net"
        upd_slr_command = f"perl ./upd_slr.pl -slrin _slr -slrot {quality_dir}/{slr_file} -lf tmp_oi"

        run(oi_command,log_info=True)
        run(slr_command,"tmp_slr",log_info=True)
        if not os.path.exists("_slr"):
            logger.info("SLR Fail!")
            return
        if os.path.getsize("_slr") !=0:
            run(upd_slr_command)
        else:
            logger.warning("SLR Result is empty")
    else:
        logger.info("Already have slr file")

    logger.info("SLR Finish!")


def igu_pdu_compare(t,cfg):
    logger.info(f"Begin Compare {t.str_yeardoy()} ")
    create_dir(cfg.work_dir()+"/orbfit")
    os.chdir(cfg.work_dir()+"/orbfit")
    os.system("rm -rf ./*")
    os.system(f"cp {cfg.sys_dir()}/* ./")
    os.system(f"cp {cfg.eop_daily_dir()}/poleut1 ./")

    try:
        copyfile(cfg.pdu_dir(t) + f"/orb_{t.str_yeardoy()}_00", f"./orb_{t.str_yeardoy()}",exist_ignore=False)
        copyfile(cfg.pdu_dir(t) + f"/cf_net_{t.str_yeardoy()}_00",f"./cf_net",exist_ignore=False)
    except FileNotFoundError as e:
        logger.warning(str(e))
        logger.info("Compare Finish!")
        return

    os.system("sed -i 's/151200/86400/' cf_net")
    os.system("cp cf_net cf_net_predict")
    t_end = t+1
    os.system(f"sed -i 's/{t.str_year()} {t.month():2} {t.day():2}  0  0   86400/{t_end.str_year()} {t_end.month():2} {t_end.day():2}  0  0   7200/' cf_net_predict")

    quality_dir = cfg.pdu_dir(t)+"/quality"
    create_dir(quality_dir)

    # Comparte WHU GFZ COD
    ac_list = ["wum","gbm","cod"]
    sp3_list = [sp3_file(t,cfg,AC=ac) for ac in ac_list]
    sp3_post_list = [sp3_file(t+1,cfg,AC=ac) for ac in ac_list]
    for ac, sp3_f,sp3_post_f in zip(ac_list, sp3_list,sp3_post_list):
        sp3_path = cfg.sp3_dir(t)+"/"+sp3_f.src_files[0]
        if os.path.exists(sp3_path):
            if not os.path.exists(quality_dir + "/" + f"overlap_{t.str_yeardoy()}_{ac}_observed"):
                orbfit_cmd = cfg.bin_dir()+f"/orbfit orb_{t.str_yeardoy()} -sp3 {sp3_path} -ctrl cf_net -nofit -trans STRD -exs CERJ -exc G04 > {quality_dir}/overlap_{t.str_yeardoy()}_{ac}_observed"
                run(orbfit_cmd,log_info=True)
            else:
                logger.info(f"Already Compare Observe {ac}")
        else:
            logger.info(f"Not Found {ac} sp3 file")

        sp3_post_path = cfg.sp3_dir(t+1)+"/"+sp3_post_f.src_files[0]
        if os.path.exists(sp3_post_path):
            if not os.path.exists(quality_dir + "/" + f"overlap_{t.str_yeardoy()}_{ac}_predict"):
                orbfit_cmd = cfg.bin_dir()+f"/orbfit orb_{t.str_yeardoy()} -sp3 {sp3_post_path} -ctrl cf_net_predict -nofit -trans STRD -exs CERJ -exc G04 > {quality_dir}/overlap_{t.str_yeardoy()}_{ac}_predict"
                run(orbfit_cmd,log_info=True)
            else:
                logger.info(f"Alread Compare Predict {ac}")
        else:
            logger.info(f"Not Found {ac} sp3 post file")
    logger.info("Compare Finish!")

def test_compare():
    logging.basicConfig(level=logging.INFO)
    t0 = gnss_time(2020,180)
    cfg = igu_config("/home/zhenghongjie/iGMAS/config/scheduler_igu.ini")
    igu_pdu_slr(t0,cfg)
#    for i in range(173,183):
#        t = gnss_time(2020,i)
#        igu_pdu_slr(t,cfg)

if __name__ == "__main__":
    test_compare()
