#-*- coding:utf-8 -*-

import logging
import pod_app.pod_config as cfg
import ast
from utils.gnss_file import *
from utils.xml_parse import *
from utils.file_operation import read_sitelist,sat_sys

logger = logging.getLogger(__name__)

def edit_sp3orb(xml_file):

    logger.info(f"Editing {xml_file}")

    grt_xml = great_xml(xml_file)

    beg_t= cfg.GlobalPodCfg.beg_day()
    time_length = cfg.GlobalPodCfg.time_length()
    
    grt_xml.set_gen_beg(beg_t)
    grt_xml.set_gen_end(beg_t+time_length-1)
    _,sys_list = sat_sys(cfg.GlobalPodCfg.sp3orb_sat_sys())
    grt_xml.set_gen_sys(sys_list)

    if cfg.GlobalPodCfg.sp3orb_sp3_file():
        grt_xml.set_node_text(["inputs","sp3"]," ".join(cfg.GlobalPodCfg.sp3orb_sp3_file()))
    else:
        grt_xml.set_input_sp3(sp3_file(beg_t,cfg.GlobalPodCfg,cfg.GlobalPodCfg.sp3orb_sp3_ac(),time_length))

    grt_xml.set_output_ics(beg_t,prefix_dir=cfg.GlobalPodCfg.pdu_dir(),postfix="_"+cfg.GlobalPodCfg.sp3orb_sat_sys())
    grt_xml.set_output_orb(beg_t,prefix_dir=cfg.GlobalPodCfg.pdu_dir(),postfix="_"+cfg.GlobalPodCfg.sp3orb_sat_sys())
    grt_xml.set_output_applog(cfg.GlobalPodCfg.log_dir()+"/LOGRT.log")

    grt_xml.write()

def edit_xml(t,fname):
    if not os.path.exists(fname):
        logger.error(f"Don't give {fname}")
        exit(1)
    grt_xml = great_xml(fname)
    
    time_length = cfg.GlobalPodCfg.time_length()
    _,sys_list = sat_sys(cfg.GlobalPodCfg.sat_sys())

    tree = et.parse(fname)
    root = tree.getroot()
    gnss_t=t+time_length-1
    if"orbsp3.xml" in fname:
        grt_xml.set_input_orb(t)
        grt_xml.set_output_sp3(t)
        grt_xml.set_input_erp(cfg.GlobalPodCfg.sys_dir())

    if "slr.xml" in fname:
        grt_xml.set_gen_beg(t)
        grt_xml.set_gen_end(t+time_length-1)
        grt_xml.set_gen_sys(sys_list)
        grt_xml.set_input_slr([f for f in os.listdir(cfg.GlobalPodCfg.work_dir()+'/slr')])
        grt_xml.set_input_orb(t)
        grt_xml.set_input_ics(t)
        grt_xml.set_output_slr(t)
    grt_xml.write() 
    logger.info(f"Edit {fname} has finished!")

def edit_all_xml(self):
    self.edit_xml("preedit.xml")
    self.edit_xml("oi.xml")
    self.edit_xml("orbfit.xml")
    self.edit_xml("pod.xml")
    self.edit_xml("pod_1.xml")
    self.edit_xml("editres_1.xml")
    self.edit_xml("editres_2.xml")
    self.edit_xml("pod_fix.xml")
    self.edit_xml("ambfix.xml")
    self.edit_xml("slr.xml")
    self.edit_xml("orbdif.xml")
    self.edit_xml("orbsp3.xml")
    '''this is for generate 30s clk product'''
    self.edit_pce("pce.xml")
    self.edit_clkdif('clkdif.xml')
    logger.info("Edit all xml files has finished!")

def edit_pce(t,site_list,gnss_files,fname):
    if not os.path.exists(fname):
        logger.error(f"Don't give {fname}")
        exit(1)

    time_length = cfg.GlobalPodCfg.time_length()
    _,sys_list = sat_sys(cfg.GlobalPodCfg.sat_sys())
    
    grt_xml = great_xml(fname)
    grt_xml.set_gen_beg(t)
    grt_xml.set_gen_end(t+time_length-1)
    grt_xml.set_gen_sys(sys_list)
    grt_xml.set_gen_rec(site_list)
    
    grt_xml.set_input_dcb(gnss_files["dcb"])
    grt_xml.set_input_rno_by_site(cfg.GlobalPodCfg.obs_dir,site_list,t,time_length)
    grt_xml.set_input_nav(gnss_files["nav"])
    #grt_xml.set_input_sp3(self.gnss_files["sp3"])
    pdu_dir = cfg.GlobalPodCfg.pdu_dir()
    grt_xml.set_node_text(["inputs","sp3"]," ".join([os.path.join(pdu_dir[:-8],(t-1+i).str_yeardoy(),grt_sp3_rap_name(t-1+i)) for i in range(3)]))

    sys_dir = cfg.GlobalPodCfg.sys_dir()
    grt_xml.set_input_jpl(sys_dir)
    grt_xml.set_input_satpar(sys_dir)
    grt_xml.set_input_pannel(sys_dir)
    grt_xml.set_input_atx(sys_dir)
    grt_xml.set_input_blq(sys_dir)
    grt_xml.set_input_erp(sys_dir)
    grt_xml.set_input_snx(gnss_files["snx"])

    grt_xml.write() 
    '''change reference clk to YEL2 when there is no obs and log for ALGO'''
    ref_clk = 'YEL2'
    #if not os.path.exists(f'ALGO{self.t.doy():03}0.{self.t.str_yr()}o') or not os.path.exists(f'ALGO{self.t.doy():03}0.{self.t.str_yr()}o.log'):
    #    ref_str = 'ref_clk="ALGO"'
    #    os.system(f"sed -i 's#ALGO#ref_clk="YEL2"#' ")
    logger.info(f"Edit {fname} has finished!")

def edit_clkdif(xml_file):
    if not os.path.exists(xml_file):
        logger.error(f"Don't give {xml_file}")
        exit(1)

    beg_t = cfg.GlobalPodCfg.beg_day()
    end_hour = cfg.GlobalPodCfg.end_hour()
    time_length = cfg.GlobalPodCfg.time_length()
    _,sys_list = sat_sys(cfg.GlobalPodCfg.clkdif_sat_sys())

    grt_xml = great_xml(xml_file)

    # General setting
    if cfg.GlobalPodCfg.clkdif_convergence_time()> 0:
        estimate_t = copy.copy(beg_t)
        estimate_t.add_seconds(cfg.GlobalPodCfg.clkdif_convergence_time())
        grt_xml.set_gen_beg(estimate_t)
    else:
        grt_xml.set_gen_beg(beg_t)
    grt_xml.set_gen_end(beg_t+time_length-1,end_hour)
    grt_xml.set_gen_sys(sys_list)
    grt_xml.set_gen_interval(cfg.GlobalPodCfg.interval())
    grt_xml.set_node_text(["gen","refsat"],cfg.GlobalPodCfg.clkdif_ref_sat())

    # Input setting
    grt_xml.set_node_text(["inputs","rinexc_prd"],cfg.GlobalPodCfg.clkdif_clk_file())
    if cfg.GlobalPodCfg.clkdif_ref_file():
        grt_xml.set_node_text(["inputs","rinexc_ref"],(" ".join(cfg.GlobalPodCfg.clkdif_ref_file())))
    else:
        grt_xml.set_node_text(["inputs","rinexc_ref"]," ".join(clk_file(beg_t-1,cfg.GlobalPodCfg,cfg.GlobalPodCfg.clkdif_ref_ac(),time_length=time_length+2).get_abspath_filelist()))

    # Output setting
    grt_xml.set_node_text(["outputs","log"],f"{cfg.GlobalPodCfg.log_dir()}/LOGRT.log")
    grt_xml.set_node_text(["outputs","clkdif"],f"{cfg.GlobalPodCfg.pdu_dir()}/clkdif_{beg_t.str_yeardoy()}_GRT")

    grt_xml.write()

    logger.info(f"Edit {xml_file} has finished!")        

def edit_antenna(fname,src_file='preedit.xml'):
    '''get antenna and receiver info from IGS_network file'''
    sys_dir = cfg.GlobalPodCfg.sys_dir()
    site2 = read_sitelist(sys_dir+'/site_list')
    site = []
    for ss in site2:
        site.append(ss.upper())

    ant = []
    rec = []
    ant_info = []
    sites = []
    with open(sys_dir+'/IGS_network') as f:
        lines = f.readlines()
        for line in lines:
            if line.strip()[0:4] in site:
                sites.append(line.strip()[0:4])
                info = (line.strip()).split(' ')
                if len(info) == 6: 
                    rec.append(f"{info[1]} {info[2]} {info[3]}")
                    ant_info.append(f'ant="{info[4]:<16}{info[5]}" rec="{info[1]} {info[2]} {info[3]}"')
                    ant.append(f"{info[4]}      info{5}")
                if len(info) == 5:
                    rec.append(f"{info[1]} {info[2]}")
                    ant.append(f"{info[3]}      {info[4]}")
                    ant_info.append(f'ant="{info[3]:<16}{info[4]}" rec="{info[1]} {info[2]}"')

    '''get receiver info from preedit.xml'''
    strr = ''
    with open(src_file,'r') as foo:
        for line in foo.readlines():
            if 'rec id' in line:
                strr+=f"{line.strip()}\n"
    f = open('igs_xyz','w+')
    f.write(strr)
    f.close()

    res = []
    with open('igs_xyz') as f:
        lines = f.readlines()
        for line in lines:
            if line.strip()[9:13] in sites:
                res.append(f"{line.strip()[:-3]} {ant_info[sites.index(line.strip()[9:13])]}/>")
            else:
                res.append(f'{line.strip()[:-3]} ant="UNKNOWN" rec="UNKNOWN"/>')
    receiver_info = ''
    for rr in res:
        receiver_info+=rr+'\n'

    '''write to pce.xml'''
    tree = et.parse(fname)
    root = tree.getroot()
    receiver = root.find('receiver')
    receiver.text = '\n' + receiver_info
    tree.write(fname)        
    os.system(f"sed -i 's#&gt;#>#g' {fname}")
    os.system(f"sed -i 's#&lt;#<#g' {fname}")
    os.remove('igs_xyz')
    logger.info(f"Add receiver info to {fname} finished!")



def edit_orbdif(xml_file):

    if not os.path.exists(xml_file):
        logger.error(f"Don't exist {xml_file}")
        exit(1)
    
    logger.info(f"Editing {xml_file}")

    beg_t = cfg.GlobalPodCfg.beg_day()
    beg_hour = cfg.GlobalPodCfg.beg_hour()
    beg_t.set_hour(beg_hour)

    time_length = cfg.GlobalPodCfg.time_length()

    convergence_time = cfg.GlobalPodCfg.convergence_time()

    estimate_t = copy.copy(beg_t)
    estimate_t.add_seconds(convergence_time)
    only_convergence = cfg.GlobalPodCfg.only_convergence()

    grt_xml = great_xml(xml_file)

    # general setting
    if only_convergence:
        grt_xml.set_gen_beg(estimate_t,estimate_t.hour(),estimate_t.minute())
    else:
        grt_xml.set_gen_beg(beg_t,beg_t.hour())

    end_t = beg_t + time_length - 1
    end_hour = cfg.GlobalPodCfg.end_hour()
    end_t.set_hour(end_hour)

    grt_xml.set_gen_end(end_t,end_hour=end_t.hour())
    grt_xml.set_gen_interval(cfg.GlobalPodCfg.interval())
    _,sys_list = sat_sys(cfg.GlobalPodCfg.orbdif_satsys())
    grt_xml.set_gen_sys(sys_list)

    # orbdif settting
    grt_xml.set_node_text(["orbdif","trans"],cfg.GlobalPodCfg.trans())
    grt_xml.set_node_text(["orbdif","estimate_beg"],estimate_t.str_ymdhms())
    grt_xml.set_node_text(["orbdif","rm_limit"],cfg.GlobalPodCfg.rm_limit())
    grt_xml.set_node_text(["orbdif","compare_vel"],cfg.GlobalPodCfg.compare_vel())

    grt_xml.add_node_text(["orbdif","excsat"],cfg.GlobalPodCfg.excsat())


    # inputs
    grt_xml.set_node_text(["inputs","orb"],(" ".join(cfg.GlobalPodCfg.orb_file())))
    if cfg.GlobalPodCfg.sp3_file():
        grt_xml.set_node_text(["inputs","sp3"],(" ".join(cfg.GlobalPodCfg.sp3_file())))
    else:
        grt_xml.set_input_sp3(sp3_file(beg_t-1,cfg.GlobalPodCfg,cfg.GlobalPodCfg.sp3_ac(),time_length+2))

    postfix = cfg.GlobalPodCfg.orbdif_output_file()
    # outputs
    if only_convergence:
        postfix+="_convergence"
    else:
        postfix+=""
    grt_xml.set_output_orbdif(beg_t,'GRT',postfix=postfix,prefix_dir=cfg.GlobalPodCfg.pdu_dir())
    grt_xml.set_output_applog(f"{cfg.GlobalPodCfg.log_dir()}/LOGRT.log")

    grt_xml.write()
    logger.info(f"Edit {xml_file} has finished!")
   
def edit_srifpod_combine(xml_file):
    if not os.path.exists(xml_file):
        logger.error(f"Don't give {xml_file}")
        exit(1)


    logger.info(f"Editing {xml_file}")

    beg_t = cfg.GlobalPodCfg.beg_day()
    time_length = cfg.GlobalPodCfg.time_length()
    beg_hour = cfg.GlobalPodCfg.beg_hour()
    end_hour = cfg.GlobalPodCfg.end_hour()

    grt_xml =great_xml(xml_file)

    # set general info
    grt_xml.set_gen_beg(beg_t,beg_hour)
    grt_xml.set_gen_end(beg_t+time_length-1,end_hour)
    site_list = read_sitelist(cfg.GlobalPodCfg.site_list_file())
    # gnss sites
    grt_xml.set_gen_rec(site_list)
    grt_xml.set_all_node_attribute(["gen","rec"],"proc_int",cfg.GlobalPodCfg.interval())    
    # Leo sites
    if cfg.GlobalPodCfg.leo_kinematic():
        grt_xml.add_node(["gen","rec"],\
                         {"mode":"K","type":"leo","proc_int":f"{cfg.GlobalPodCfg.interval()}"},\
                            cfg.GlobalPodCfg.rec_leo())
    else:
        grt_xml.add_node(["gen","rec"],\
                         {"mode":"D","type":"leo","proc_int":f"{cfg.GlobalPodCfg.interval()}"},\
                            cfg.GlobalPodCfg.rec_leo())
    _,sys_list = sat_sys(cfg.GlobalPodCfg.sat_sys())
    grt_xml.set_gen_sys(sys_list)
    grt_xml.set_gen_interval(cfg.GlobalPodCfg.interval())
    
    # Process part
    for key in cfg.GlobalPodCfg.cf["process"]:
        grt_xml.set_node_attribute(["process"],key,cfg.GlobalPodCfg.cf["process"][key])

    # Force model part
    # GNSS force_model
    def judge_GNSS(ID):
        if len(ID) <=3:
            return True
        else:
            return False

    update_orb_interval = cfg.GlobalPodCfg.cf["GNSS_force_model"]["update_orb_interval"]
    grt_xml.set_force_model_attribute(judge_GNSS,"integrator",{
        "step_in":f"{min(60,int(update_orb_interval))}",
        "step_out":update_orb_interval,
        "rt_update_interval": cfg.GlobalPodCfg.cf["GNSS_force_model"]["update_oi_interval"],
        "init_time": cfg.GlobalPodCfg.cf["GNSS_force_model"]["init_oi_interval"],
    })
    grt_xml.set_force_model_attribute(judge_GNSS,"rt_update_noise",{
        "pv":cfg.GlobalPodCfg.cf["GNSS_force_model"]["rndwk_sat_vel"],
        "srp":cfg.GlobalPodCfg.cf["GNSS_force_model"]["rndwk_ecom"]
    })
    grt_xml.set_force_model_attribute(judge_GNSS,"maneuver_inflate",{
        "pv": cfg.GlobalPodCfg.cf["GNSS_force_model"]["maneuver_inflate_pv"],
        "srp": cfg.GlobalPodCfg.cf["GNSS_force_model"]["maneuver_inflate_srp"]
    })
    grt_xml.set_force_model_text(judge_GNSS,"eclipse_ratio",cfg.GlobalPodCfg.cf["GNSS_force_model"]["eclipse_ratio"])

    def judge_LEO(ID):
        if len(ID) > 3:
            return True
        else:
            return False
    # LEO force_model
    update_orb_interval = cfg.GlobalPodCfg.cf["LEO_force_model"]["update_orb_interval"]
    grt_xml.set_force_model_attribute(judge_LEO,"integrator",{
        "step_in":f"{min(5,int(update_orb_interval))}",
        "step_out":update_orb_interval,
        "rt_update_interval": cfg.GlobalPodCfg.cf["LEO_force_model"]["update_oi_interval"],
        "init_time": cfg.GlobalPodCfg.cf["LEO_force_model"]["init_oi_interval"],
    })
    grt_xml.set_force_model_attribute(judge_LEO,"rt_update_noise",{
        "pv":cfg.GlobalPodCfg.cf["LEO_force_model"]["rndwk_sat_vel"],
        "srp":cfg.GlobalPodCfg.cf["LEO_force_model"]["rndwk_ecom"],
        "drag":cfg.GlobalPodCfg.cf["LEO_force_model"]["rndwk_drag"],
        "emp": cfg.GlobalPodCfg.cf["LEO_force_model"]["rndwk_emp"],
    })
    grt_xml.set_force_model_text(judge_LEO,"eclipse_ratio",cfg.GlobalPodCfg.cf["LEO_force_model"]["eclipse_ratio"])

    # Special for SWARM-C
    for k,v in ast.literal_eval(cfg.GlobalPodCfg.cf["LEO_force_model"]["specific_vel"]).items():
        def judge_C(ID):
            return ID == k
        grt_xml.set_force_model_attribute(judge_C,"rt_update_noise",{
            "pv":v,
        })

        

    # Ambfix part
    if cfg.GlobalPodCfg.cf["process"]["ambfix"] == "true":
        grt_xml.set_ambiguity_fix_dd_mode(cfg.GlobalPodCfg.fix_dd_mode()) 
        grt_xml.set_ambiguity_min_common_time(cfg.GlobalPodCfg.min_common_time())
        grt_xml.set_node_text(["ambiguity","widelane_interval"],min(int(cfg.GlobalPodCfg.interval()),30))
        grt_xml.set_node_text(["ambiguity","baseline_use_leo"],cfg.GlobalPodCfg.baseline_use_leo())

    # Inputs Rinexo files
    second_length = 172800
    if cfg.GlobalPodCfg.read_ofile_mode() == "REALTIME":
        grt_xml.set_process_read_ofile_mode("REALTIME", \
            os.path.join(cfg.GlobalPodCfg.data_info["obs_dir"],"-YYYY-","-DDD-","-SITE--DDD-0.-YY-o"))
        grt_xml.set_node_text(["inputs","rnn"],os.path.join(cfg.GlobalPodCfg.data_info["nav_dir"],"-YYYY-","-DDD-","brdm-DDD-0.-YY-p"))
        grt_xml.set_node_text(["inputs","rno"],os.path.join(cfg.GlobalPodCfg.data_info["obs_dir"],"-YYYY-","-DDD-","-SITE--DDD-0.-YY-o"))
    else:
        grt_xml.set_process_read_ofile_mode("READALL", second_length, cfg.GlobalPodCfg.read_ofile_mode())
        grt_xml.set_input_rno_by_site(cfg.GlobalPodCfg.obs_dir, site_list, beg_t,time_length)
        grt_xml.set_input_nav(nav_file(beg_t-1,cfg.GlobalPodCfg,time_length+2))

    # Inputs
    grt_xml.set_node_text(["inputs","ics"],cfg.GlobalPodCfg.gnss_ics())
    grt_xml.set_node_text(["inputs","icsleo"],cfg.GlobalPodCfg.leo_ics())
    grt_xml.set_input_snx(snx_file(beg_t-1,cfg.GlobalPodCfg,time_length+2))
    grt_xml.set_input_dcb(dcb_file(beg_t-1,cfg.GlobalPodCfg,time_length+2))

    # Outputs
    grt_xml.set_output_sp3(beg_t,prefix_dir=f"{cfg.GlobalPodCfg.pdu_dir()}")
    grt_xml.set_output_orb(beg_t,prefix_dir=f"{cfg.GlobalPodCfg.pdu_dir()}")
    grt_xml.set_output_applog(f"{cfg.GlobalPodCfg.log_dir()}/LOGRT.log")

    # change turobedit config
    grt_xml.set_turboedit_lite_mode("true")

    grt_xml.write()
    logger.info(f"Edit {xml_file} has finished!")


def edit_srifpod_leo(xml_file):

    logger.info(f"Editing {xml_file}")

    grt_xml = great_xml(xml_file)
    # update gen
    time_length = cfg.GlobalPodCfg.time_length()
    end_hour = cfg.GlobalPodCfg.end_hour()
    beg_t = cfg.GlobalPodCfg.beg_day()
    grt_xml.set_gen_beg(beg_t)
    grt_xml.set_gen_end(beg_t+time_length-1,end_hour)
    
    if cfg.GlobalPodCfg.leo_kinematic():
        grt_xml.set_node_attribute(["gen","rec"],"mode","K")
    else:
        grt_xml.set_node_attribute(["gen","rec"],"mode","D")
    grt_xml.set_node_attribute(["gen","rec"],"type","leo")
    grt_xml.set_node_attribute(["gen","rec"],"proc_int",cfg.GlobalPodCfg.interval())
    grt_xml.set_node_text(["gen","rec"],cfg.GlobalPodCfg.rec_leo())
    _,sys_list = sat_sys(cfg.GlobalPodCfg.sat_sys())
    grt_xml.set_gen_sys(sys_list)
    grt_xml.set_gen_interval(cfg.GlobalPodCfg.interval())

    # update process
    for key in cfg.GlobalPodCfg.cf["process"]:
        grt_xml.set_node_attribute(["process"],key,cfg.GlobalPodCfg.cf["process"][key])

    # force model
    update_orb_interval = cfg.GlobalPodCfg.cf["force_model"]["update_orb_interval"]
    grt_xml.set_all_node_attribute(["force_model","spacecraft","integrator"],"step_in",min(5,int(update_orb_interval)))
    grt_xml.set_all_node_attribute(["force_model","spacecraft","integrator"],"step_out",update_orb_interval)
    grt_xml.set_all_node_attribute(["force_model","spacecraft","integrator"],"rt_update_interval",cfg.GlobalPodCfg.cf["force_model"]["update_oi_interval"])
    grt_xml.set_all_node_attribute(["force_model","spacecraft","rt_update_noise"],"pv",cfg.GlobalPodCfg.cf["force_model"]["rndwk_sat_vel"])
    grt_xml.set_all_node_attribute(["force_model","spacecraft","rt_update_noise"],"srp",cfg.GlobalPodCfg.cf["force_model"]["rndwk_ecom"])
    grt_xml.set_all_node_attribute(["force_model","spacecraft","rt_update_noise"],"drag",cfg.GlobalPodCfg.cf["force_model"]["rndwk_drag"])
    grt_xml.set_all_node_attribute(["force_model","spacecraft","rt_update_noise"],"emp",cfg.GlobalPodCfg.cf["force_model"]["rndwk_emp"])
    grt_xml.set_all_node_text(["force_model","spacecraft","eclipse_ratio"],cfg.GlobalPodCfg.cf["force_model"]["eclipse_ratio"])


    # update input file
    grt_xml.set_input_sp3(sp3_file(beg_t-1,cfg.GlobalPodCfg,cfg.GlobalPodCfg.ac_list()[0],time_length+2))
    grt_xml.set_input_clk(clk_file(beg_t-1,cfg.GlobalPodCfg,cfg.GlobalPodCfg.ac_list()[0],time_length=time_length+2))
    grt_xml.set_input_dcb(dcb_file(beg_t-1,cfg.GlobalPodCfg,time_length=time_length+2))

    # update inputs rinexo/ics file
    grt_xml.set_input_rno_by_site(cfg.GlobalPodCfg.obs_dir,[cfg.GlobalPodCfg.rec_leo()],beg_t,time_length)
    grt_xml.set_node_text(["inputs","icsleo"],cfg.GlobalPodCfg.leo_ics())



    grt_xml.set_output_orb(beg_t,prefix_dir=f"{cfg.GlobalPodCfg.pdu_dir()}")
    grt_xml.set_output_sp3(beg_t,prefix_dir=f"{cfg.GlobalPodCfg.pdu_dir()}")
    grt_xml.set_output_applog(f"{cfg.GlobalPodCfg.log_dir()}/LOGRT.log")
    
    grt_xml.write()
    


def edit_srifpod(xml_file):
    if not os.path.exists(xml_file):
        logger.error(f"Don't give {xml_file}")
        exit(1)


    logger.info(f"Editing {xml_file}")

    beg_t = cfg.GlobalPodCfg.beg_day()
    time_length = cfg.GlobalPodCfg.time_length()
    end_hour = cfg.GlobalPodCfg.end_hour()

    grt_xml =great_xml(xml_file)

    # set general info
    grt_xml.set_gen_beg(beg_t)
    grt_xml.set_gen_end(beg_t+time_length-1,end_hour)
    site_list = read_sitelist(cfg.GlobalPodCfg.site_list_file())
    grt_xml.set_gen_rec(site_list)
    grt_xml.set_node_attribute(["gen","rec"],"proc_int",cfg.GlobalPodCfg.interval())
    grt_xml.set_gen_interval(cfg.GlobalPodCfg.interval())
    _,sys_list = sat_sys(cfg.GlobalPodCfg.sat_sys())
    grt_xml.set_gen_sys(sys_list)
    
    # Process part
    for key in cfg.GlobalPodCfg.cf["process"]:
        grt_xml.set_node_attribute(["process"],key,cfg.GlobalPodCfg.cf["process"][key])

    # Force model part
    update_orb_interval = cfg.GlobalPodCfg.cf["force_model"]["update_orb_interval"]
    grt_xml.set_all_node_attribute(["force_model","spacecraft","integrator"],"step_in",min(60,int(update_orb_interval)))
    grt_xml.set_all_node_attribute(["force_model","spacecraft","integrator"],"step_out",update_orb_interval)
    grt_xml.set_all_node_attribute(["force_model","spacecraft","integrator"],"rt_update_interval",cfg.GlobalPodCfg.cf["force_model"]["update_oi_interval"])
    grt_xml.set_all_node_attribute(["force_model","spacecraft","rt_update_noise"],"pv",cfg.GlobalPodCfg.cf["force_model"]["rndwk_sat_vel"])
    grt_xml.set_all_node_attribute(["force_model","spacecraft","rt_update_noise"],"srp",cfg.GlobalPodCfg.cf["force_model"]["rndwk_ecom"])
    grt_xml.set_all_node_text(["force_model","spacecraft","eclipse_ratio"],cfg.GlobalPodCfg.cf["force_model"]["eclipse_ratio"])
    
    # Ambfix part
    if cfg.GlobalPodCfg.cf["process"]["ambfix"] == "true":
        grt_xml.set_ambiguity_fix_dd_mode(cfg.GlobalPodCfg.fix_dd_mode()) 
        grt_xml.set_node_text(["ambiguity","widelane_interval"],min(int(cfg.GlobalPodCfg.interval()),30))

    # Inputs Rinexo files
    second_length = 172800
    if cfg.GlobalPodCfg.read_ofile_mode() == "REALTIME":
        grt_xml.set_process_read_ofile_mode("REALTIME", \
            os.path.join(cfg.GlobalPodCfg.data_info["obs_dir"],"-YYYY-","-DDD-","-SITE--DDD-0.-YY-o"))
        grt_xml.set_node_text(["inputs","rnn"],os.path.join(cfg.GlobalPodCfg.data_info["nav_dir"],"-YYYY-","-DDD-","brdm-DDD-0.-YY-p"))
        grt_xml.set_node_text(["inputs","rno"],os.path.join(cfg.GlobalPodCfg.data_info["obs_dir"],"-YYYY-","-DDD-","-SITE--DDD-0.-YY-o"))
    else:
        grt_xml.set_process_read_ofile_mode("READALL", second_length, cfg.GlobalPodCfg.read_ofile_mode())
        grt_xml.set_input_rno_by_site(cfg.GlobalPodCfg.obs_dir, site_list, beg_t,time_length)
        grt_xml.set_input_nav(nav_file(beg_t-1,cfg.GlobalPodCfg,time_length+2))

    # Inputs
    grt_xml.set_node_text(["inputs","ics"],cfg.GlobalPodCfg.gnss_ics())
    grt_xml.set_input_snx(snx_file(beg_t-1,cfg.GlobalPodCfg,time_length+2))
    grt_xml.set_input_dcb(dcb_file(beg_t-1,cfg.GlobalPodCfg,time_length+2))

    # Outputs
    grt_xml.set_output_sp3(beg_t,prefix_dir=f"{cfg.GlobalPodCfg.pdu_dir()}")
    grt_xml.set_output_orb(beg_t,prefix_dir=f"{cfg.GlobalPodCfg.pdu_dir()}")
    grt_xml.set_output_applog(f"{cfg.GlobalPodCfg.log_dir()}/LOGRT.log")

    # change turobedit config
    grt_xml.set_turboedit_lite_mode("true")

    grt_xml.write()
    logger.info(f"Edit {xml_file} has finished!")

def edit_base_xml(xmlfile):
    """
    edit xml only according to the 'ini' configure file
    """
    if not os.path.exists(xmlfile):
        logger.error(f"Don't give {xmlfile}")
        exit(1)

    grt_xml = great_xml(xmlfile)

    time_length = cfg.GlobalPodCfg.time_length()

    _,sys_list = sat_sys(cfg.GlobalPodCfg.sat_sys())
    grt_xml.set_gen_sys(sys_list)

    grt_xml.set_gen_interval(cfg.GlobalPodCfg.interval())


    ### Process part
    grt_xml.set_process_num_thread(cfg.GlobalPodCfg.num_thread())
    grt_xml.set_process_cmb_equ_multi_thread(cfg.GlobalPodCfg.cmb_equ_multi_thread())
    grt_xml.set_process_matrix_remove(cfg.GlobalPodCfg.matrix_remove())
    grt_xml.set_process_ref_clk("TWTF")
    
    ### OrbitIntegration part
    # Set orbit integration force model
    if cfg.GlobalPodCfg.interval()==300:
        grt_xml.set_all_node_attribute(["force_model","spacecraft","integrator"],"step_in",60)
        grt_xml.set_all_node_attribute(["force_model","spacecraft","integrator"],"step_out",300)
    else:
        grt_xml.set_all_node_attribute(["force_model","spacecraft","integrator"],"step_in",cfg.GlobalPodCfg.interval())
        grt_xml.set_all_node_attribute(["force_model","spacecraft","integrator"],"step_out",cfg.GlobalPodCfg.interval())

    ### Input part
    ###### system part(not related to time)
    sys_dir = cfg.GlobalPodCfg.sys_dir()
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

    grt_xml.write()
    logger.info(f"Edit {xmlfile} has finished!")

def edit_gnspod(process,site_list,cfname,gnss_files,result_dir,input_postfix,output_postfix):

    if not site_list:
        site_list = site_list
    if not os.path.exists(cfname):
        logger.error(f"Don't give {cfname}")
        exit(1)

    grt_xml = great_xml(cfname)

    time_length = cfg.GlobalPodCfg.time_length()

    beg_t = cfg.GlobalPodCfg.beg_day()
    beg_t.set_hour(cfg.GlobalPodCfg.beg_hour())
    
    end_t = copy.deepcopy(beg_t)
    end_t.add(time_length)

    ### GEN part
    grt_xml.set_gen_beg(beg_t,beg_t.hour())
    grt_xml.set_gen_end(end_t,end_t.hour())
    grt_xml.set_gen_rec(site_list)

    _,sys_list = sat_sys(cfg.GlobalPodCfg.sat_sys())
    if 'clock' in process or 'repair' in process:
        grt_xml.set_gen_sys()
    else:
        grt_xml.set_gen_sys(sys_list)

    if 'ambfix' in process or 'clockrepair' in process:
        grt_xml.set_gen_interval(30)
    else:
        grt_xml.set_gen_interval(300)

    #if 'ambfix' in process:
    #    grt_xml.set_node_text(["process","read_ofile_mode"],"REALTIME")
    #else:
    grt_xml.set_node_text(["process","read_ofile_mode"],"READALL")

    # Process part
    for key in cfg.GlobalPodCfg.cf["process"]:
        grt_xml.set_node_attribute(["process"],key,cfg.GlobalPodCfg.cf["process"][key])
    
    ### Editres part
    if "pod_float" in output_postfix and int(output_postfix[-1]) > 1:
        grt_xml.set_editres_jump(80)
        grt_xml.set_editres_bad(80)
    else:
        grt_xml.set_editres_jump(40)
        grt_xml.set_editres_bad(40)

    # Set orbit integration force model
    if cfg.GlobalPodCfg.interval()==300:
        grt_xml.set_all_node_attribute(["force_model","spacecraft","integrator"],"step_in",60)
        grt_xml.set_all_node_attribute(["force_model","spacecraft","integrator"],"step_out",300)
    else:
        grt_xml.set_all_node_attribute(["force_model","spacecraft","integrator"],"step_in",cfg.GlobalPodCfg.interval())
        grt_xml.set_all_node_attribute(["force_model","spacecraft","integrator"],"step_out",cfg.GlobalPodCfg.interval())


    ### Output part
    grt_xml.set_output_applog(os.path.join(cfg.GlobalPodCfg.log_dir(),"LOGRT.app_log"))

    grt_xml.set_output_ics(beg_t,prefix_dir=result_dir,postfix=output_postfix)
    grt_xml.set_output_cas(beg_t,prefix_dir=result_dir,postfix=output_postfix)
    grt_xml.set_output_car(beg_t,prefix_dir=result_dir,postfix=output_postfix)
    grt_xml.set_output_rcv(beg_t,prefix_dir=result_dir,postfix=output_postfix)
    grt_xml.set_output_orb(beg_t,prefix_dir=result_dir,postfix=output_postfix)
    grt_xml.set_output_con(beg_t,prefix_dir=result_dir,postfix=output_postfix)
    grt_xml.set_output_orbfit(beg_t,prefix_dir=result_dir,postfix=output_postfix)
    grt_xml.set_output_obsdir(cfg.GlobalPodCfg.obs_dir(beg_t))

    ### Input part
    ###### system part(not related to time)
    # Note: Now this settings part is set preivously in template xml file
    #sys_dir = cfg.GlobalPodCfg.sys_dir()
    #grt_xml.set_input_jpl(sys_dir)
    #grt_xml.set_input_satpar(sys_dir)
    #grt_xml.set_input_pannel(sys_dir)
    #grt_xml.set_input_atx(sys_dir,"igs20.atx")
    #grt_xml.set_input_receiver(sys_dir)
    #grt_xml.set_input_egm(sys_dir)
    #grt_xml.set_input_lep(sys_dir)
    #grt_xml.set_input_otd(sys_dir)
    #grt_xml.set_input_blq(sys_dir)
    #grt_xml.set_input_erp(sys_dir)

    ###### nav obs sp3 dcb snx ics orb....(related to time)
    #### TODO:snx dcb must process multi day
    grt_xml.set_input_snx(gnss_files["snx"])
    grt_xml.set_input_dcb(gnss_files["dcb"])
    grt_xml.set_input_nav(gnss_files["nav"])

    # special time length for daily post observation file
    obsfile_length =  int(end_t.mjd - beg_t.mjd + 1)
    grt_xml.set_input_rno_by_site(cfg.GlobalPodCfg.obs_dir,site_list,beg_t,obsfile_length)
    grt_xml.set_input_flg([])
    if not 'clockrepair' in process and input_postfix != "":
        logFiles = [os.path.join(cfg.GlobalPodCfg.logtb_dir(),f) for f in os.listdir(cfg.GlobalPodCfg.logtb_dir()) if input_postfix in f]
        grt_xml.set_input_flg(logFiles)

    grt_xml.set_input_ics(beg_t,prefix_dir=result_dir,postfix=input_postfix)
    grt_xml.set_input_cas(beg_t,prefix_dir=result_dir,postfix=input_postfix)
    grt_xml.set_input_car(beg_t,prefix_dir=result_dir,postfix=input_postfix)
    grt_xml.set_input_recover(beg_t,prefix_dir=result_dir,postfix=input_postfix)
    grt_xml.set_input_orb(beg_t,prefix_dir=result_dir,postfix=input_postfix)
    grt_xml.set_input_con(beg_t,prefix_dir=result_dir,postfix=input_postfix)

    grt_xml.write()
    logger.info(f"Edit {cfname} has finished!")
