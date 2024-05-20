#-*- coding:utf-8 -*-
import os
import logging
from utils.xml_parse import great_xml
from utils.gnss_file import nav_file,snx_file,dcb_file,sp3_file
from utils.merge_ultra import merge_ultra_func
from utils.file_operation import sat_sys,copyfile,create_dir,movefile

logger = logging.getLogger("main.rt_clk")

def sat_system(sys):
    """
    convert sys to system
    """
    system = "GPS"
    if (sys == "G"):
        system = "GPS"
    elif (sys == "E"):
        system = "GAL"
    elif (sys == "R" or "R" in sys):
        system = "GLO"
    elif (sys == "C"):
        system = "BDS"

    return system

def edit_rt_clk(work_dir,t,sys,cfg,site_list,xml_file,time_length=1):
    ### Base setting
    if not os.path.exists(xml_file):
        logger.error(f"Don't give {xml_file}")
        exit(1)

    grt_xml = great_xml(xml_file)

    ### GEN part
    grt_xml.set_gen_beg(t)
    grt_xml.set_gen_end(t+time_length-1)
    grt_xml.set_gen_rec(site_list)

    grt_xml.set_gen_sys( [ sat_system(item) for item in sys])
    grt_xml.set_gen_interval(30)

    grt_xml.set_node_text(["process","read_ofile_mode"],"READALL")

    ### Input part
    ###### system part(not related to time)
    sys_dir = cfg.sys_dir()
    grt_xml.set_input_jpl(sys_dir)
    grt_xml.set_input_satpar(sys_dir)
    grt_xml.set_input_pannel(sys_dir)
    grt_xml.set_input_atx(sys_dir)
    grt_xml.set_input_receiver(sys_dir)
    grt_xml.set_input_egm(sys_dir)
    grt_xml.set_input_lep(sys_dir)
    grt_xml.set_input_otd(sys_dir)
    grt_xml.set_input_blq(sys_dir)
    grt_xml.set_input_erp(sys_dir)

    ###### nav obs sp3 dcb snx ics orb....(related to time)
    grt_xml.set_input_nav(nav_file(t-1,cfg,time_length+2))
    grt_xml.set_input_snx(snx_file(t-1,cfg,time_length+2))
    grt_xml.set_input_dcb(dcb_file(t-1,cfg,time_length+2))
    grt_xml.set_input_rno_by_site(cfg.obs_dir,site_list,t,time_length)
    grt_xml.set_input_flg([])
    grt_xml.set_input_sp3(sp3_file(t-1,cfg,cfg.ac(),time_length+2))
    if cfg.use_ultra_sp3():
        ultra_list = merge_ultra_func(work_dir,cfg,t-1,1,"wum_ultra",time_length+2)
        grt_xml.set_node_text(["inputs","sp3"]," ".join(ultra_list))
    if cfg.use_rt_sp3():
        grt_xml.set_node_text(["inputs","sp3"],cfg.use_rt_sp3())
    if cfg.use_rt_orb():
        grt_xml.set_node_text(["inputs","sp3"],"")
        grt_xml.set_node_text(["inputs","orb"],cfg.use_rt_orb())

    ### Output part
    grt_xml.set_output_ics(t)
    grt_xml.set_output_cas(t)
    grt_xml.set_output_car(t)
    grt_xml.set_output_rcv(t)
    grt_xml.set_output_orb(t)
    grt_xml.set_output_con(t)
    grt_xml.set_output_obsdir(cfg.obs_dir(t))
   
    ### Process part
    grt_xml.set_process_cmb_equ_multi_thread("true")
    grt_xml.set_process_matrix_remove("false")
    grt_xml.set_process_ref_clk("TWTF")
    
    grt_xml.set_process_lsq_mode("LSQ")
    grt_xml.set_process_max_res_norm(3.0)
    grt_xml.set_process_num_thread(8)

    # change turobedit config
    grt_xml.set_turboedit_lite_mode("true")

    grt_xml.write()
    logger.info(f"Edit {xml_file} has finished!")

def clk_main(t,work_dir,sys,cfg,site_list):
    # prepare work
    create_dir(work_dir)
    os.chdir(work_dir)

    clk_file = os.path.join(work_dir,f"clk_{t.str_yeardoy()}_epo_site{len(site_list)}_{sys}")

    if os.path.exists(clk_file):
        print("Already Have", clk_file)
        return clk_file

    xml_file = "pce_rt.xml"
    copyfile(cfg.sys_dir()+f'/{xml_file}',xml_file)
    # edit clk xml 

    beg_t = t
    edit_rt_clk(work_dir,beg_t,sys,cfg,site_list,xml_file)

    # run clk 

    command = cfg.bin_dir()+f"/great_pcelsq -x {xml_file} -brdm > debug.log"
    logger.info(command)
    os.system(command)
    #clk_epo = f"./clk_{t.str_yeardoy()}_epo"
    clk_epo = f"./clk_{beg_t.str_yeardoy()}"
    if not os.path.exists(clk_epo):
        raise Exception(f"No generating rt clk file: {clk_epo}")
    movefile(clk_epo,clk_file)
    return clk_file

if __name__=="main":
    pass