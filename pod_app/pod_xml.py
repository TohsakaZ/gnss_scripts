#-*- coding:utf-8 -*-

import logging
import pod_app.pod_config as cfg
from utils.gnss_file import *
from utils.xml_parse import *
from utils.file_operation import read_sitelist,sat_sys

logger = logging.getLogger("main.pod_xml")

def edit_sp3orb(t,fname,sp3file,orbfile):
    
    grt_xml = great_xml(fname)

    grt_xml.set_gen_beg(t)
    grt_xml.set_gen_end(t)

    grt_xml.set_node_text(["inputs","sp3"],sp3file)
    grt_xml.set_node_text(["outputs","orb"],orbfile)

    grt_xml.set_input_erp(cfg.GlobalPodCfg.sys_dir())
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
        grt_xml.set_input_slr([f for f in os.listdir(cfg.GlobalPodCfg.work_dir(t)+'/slr')])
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
    pdu_dir = cfg.GlobalPodCfg.pdu_dir(t)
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

def edit_clkdif(t,xml_file,sampling,refsat,ac="cod",input_clk_file=None,output_clk_file=None):
    if not os.path.exists(xml_file):
        logger.error(f"Don't give {xml_file}")
        exit(1)

    time_length = cfg.GlobalPodCfg.time_length()
    _,sys_list = sat_sys(cfg.GlobalPodCfg.sat_sys())
    grt_xml = great_xml(xml_file)
    grt_xml.set_gen_beg(t+1,t.hour)
    grt_xml.set_gen_end(t+time_length-1,end_hour=cfg.GlobalPodCfg.end_hour())
    grt_xml.set_gen_sys(sys_list)
    grt_xml.set_gen_interval(sampling)
    grt_xml.set_node_text(["gen","refsat"],refsat)
    if not input_clk_file:
        grt_xml.set_input_rinexc_prd(t)
    else:
        grt_xml.set_node_text(["inputs","rinexc_prd"],input_clk_file)

    grt_xml.set_input_rinexc_ref(clk_file(t-1,cfg.GlobalPodCfg,ac,time_length=time_length+2))

    if not output_clk_file:
        output_clk_file = "clkdif_$(date)"
    grt_xml.set_node_text(["outputs","clkdif"],output_clk_file)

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

def edit_orbdif_leo(xml_file):
    if not os.path.exists(xml_file):
        logger.error(f"Don't exist {xml_file}")
        exit(1)

    grt_xml = great_xml(xml_file)

    beg_t = cfg.GlobalPodCfg.beg_day()
    grt_xml.set_gen_beg(beg_t)
    time_length = cfg.GlobalPodCfg.time_length()
    grt_xml.set_gen_end(beg_t+time_length-1)
    grt_xml.set_gen_sys(["LEO"])
    grt_xml.set_gen_interval(cfg.GlobalPodCfg.interval())

    grt_xml.set_node_text(["inputs","sp3"]," ".join(cfg.GlobalPodCfg.leo_sp3()))
    grt_xml.set_input_orb(beg_t)

    grt_xml.set_output_orbdif(beg_t,"GRT","_LEO")

    grt_xml.write()

def edit_orbdif(t,xml_file,ac="cod",is_series=False):
    if not os.path.exists(xml_file):
        logger.error(f"Don't give {xml_file}")
        exit(1)
    
    time_length = cfg.GlobalPodCfg.time_length()
    grt_xml = great_xml(xml_file)
    grt_xml.set_input_sp3(sp3_file(t-1,cfg.GlobalPodCfg,ac,time_length+2))
    if is_series:
        grt_xml.set_gen_beg(t)
    else:
        grt_xml.set_gen_beg(t+1)
    grt_xml.set_gen_end(t+time_length-1)
    grt_xml.set_gen_interval(300)
    grt_xml.set_input_ics(t)
    grt_xml.set_input_orb(t)

    grt_xml.set_node_text(["orbdif","excsys"], "QZS")
    grt_xml.set_node_text(["orbdif","excsat"], "G04 G14 G18 C06 C07 C08 C09 C10 C13 C16 \
                                                C38 C39 C40 C41 C42 C43 C44 C45 C46 C47")
    t_text = f"{(t+1).str_ymd()} 00:00:00"

    grt_xml.set_node_text(["orbdif","estimate_beg"],t_text)

    if is_series:
        postfix="_series"
    else:
        postfix=""
    grt_xml.set_output_orbdif(t, ac,postfix=postfix)

    grt_xml.write()
    logger.info(f"Edit {xml_file} has finished!")
   

def edit_srifpod_leo(xml_file):
    grt_xml = great_xml(xml_file)
    # update gen
    time_length = cfg.GlobalPodCfg.time_length()
    end_hour = cfg.GlobalPodCfg.end_hour()
    beg_t = cfg.GlobalPodCfg.beg_day()
    grt_xml.set_gen_beg(beg_t)
    grt_xml.set_gen_end(beg_t+time_length-1,end_hour)
    grt_xml.set_node_attribute(["gen","rec"],"mode","D")
    grt_xml.set_node_attribute(["gen","rec"],"type","leo")
    grt_xml.set_node_text(["gen","rec"],cfg.GlobalPodCfg.rec_leo())
    _,sys_list = sat_sys(cfg.GlobalPodCfg.sat_sys())
    grt_xml.set_gen_sys(sys_list)
    grt_xml.set_gen_interval(cfg.GlobalPodCfg.interval())

    # update process
    for key in cfg.GlobalPodCfg.cf["process"]:
        grt_xml.set_node_attribute(["process"],key,cfg.GlobalPodCfg.cf["process"][key])

    # update input file
    grt_xml.set_input_sp3(sp3_file(beg_t-1,cfg.GlobalPodCfg,cfg.GlobalPodCfg.ac_list()[0],time_length+2))
    grt_xml.set_input_clk(clk_file(beg_t-1,cfg.GlobalPodCfg,cfg.GlobalPodCfg.ac_list()[0],time_length=time_length+2))
    grt_xml.set_input_dcb(dcb_file(beg_t-1,cfg.GlobalPodCfg,time_length=time_length+2))

    # update inputs rinexo/ics file
    grt_xml.set_node_text(["inputs","rno"]," ".join(cfg.GlobalPodCfg.leo_files()))
    grt_xml.set_node_text(["inputs","icsleo"],cfg.GlobalPodCfg.leo_ics())

    # Set step_out/interval/update_orb_interval
    update_orb_interval = cfg.GlobalPodCfg.cf["process"]["update_orb_interval"]
    grt_xml.set_all_node_attribute(["force_model","spacecraft","integrator"],"step_in",min(5,int(update_orb_interval)))
    grt_xml.set_all_node_attribute(["force_model","spacecraft","integrator"],"step_out",update_orb_interval)

    grt_xml.set_output_orb(beg_t)
    grt_xml.set_output_sp3(beg_t)
    
    grt_xml.write()
    


def edit_srifpod(t,site_list,xml_file):
    if not os.path.exists(xml_file):
        logger.error(f"Don't give {xml_file}")
        exit(1)

    time_length = cfg.GlobalPodCfg.time_length()
    end_hour = cfg.GlobalPodCfg.end_hour()
    grt_xml =great_xml(xml_file)
    # change site_list 
    grt_xml.set_gen_beg(t)
    grt_xml.set_gen_end(t+time_length-1,end_hour)
    grt_xml.set_gen_rec(site_list)
    grt_xml.set_gen_interval(cfg.GlobalPodCfg.interval())
    
    grt_xml.set_node_text(["outputs","sp3"],f"grt{t.str_yeardoy()}.sp3")
    # change LSQ->flt  addd FLT config
    grt_xml.set_process_lsq_mode("FLT")
    grt_xml.set_process_rndwk_sat_vel(cfg.GlobalPodCfg.rndwk_sat_vel())
    grt_xml.set_process_rndwk_ecom(cfg.GlobalPodCfg.rndwk_ecom())
    grt_xml.set_process_eclipse_ratio(cfg.GlobalPodCfg.eclipse_ratio())
    grt_xml.set_process_update_orb_interval(cfg.GlobalPodCfg.interval())
    grt_xml.set_process_update_oi_interval(86400)
    grt_xml.set_process_max_res_norm(3.0)
    grt_xml.set_process_max_detect_ratio(cfg.GlobalPodCfg.max_detect_ratio())
    grt_xml.set_process_num_thread(cfg.GlobalPodCfg.num_thread())
    grt_xml.set_process_ref_clk("TWTF")
    grt_xml.set_process_sig_ref_clk(1)
    grt_xml.set_process_flt_qc(cfg.GlobalPodCfg.flt_qc())
    grt_xml.set_process_qr_solver(cfg.GlobalPodCfg.qr_solver())

    second_length = 172800
    if cfg.GlobalPodCfg.read_ofile_mode() >0:
        grt_xml.set_process_read_ofile_mode("REALTIME", second_length, min(30,int(cfg.GlobalPodCfg.interval())), \
            os.path.join(cfg.GlobalPodCfg.data_info["obs_dir"],"-YYYY-","-DDD-","-SITE--DDD-0.-YY-o"))
    else:
        grt_xml.set_process_read_ofile_mode("READALL", second_length, cfg.GlobalPodCfg.read_ofile_mode())
        grt_xml.set_input_rno_by_site(cfg.GlobalPodCfg.obs_dir, site_list, t,time_length)

    # Set orbit integration force model
    if cfg.GlobalPodCfg.interval()==300:
        grt_xml.set_all_node_attribute(["force_model","spacecraft","integrator"],"step_in",60)
        grt_xml.set_all_node_attribute(["force_model","spacecraft","integrator"],"step_out",300)
    else:
        grt_xml.set_all_node_attribute(["force_model","spacecraft","integrator"],"step_in",cfg.GlobalPodCfg.interval())
        grt_xml.set_all_node_attribute(["force_model","spacecraft","integrator"],"step_out",cfg.GlobalPodCfg.interval())

    # change Real-Time Process

    grt_xml.set_node_text(["inputs","ics"],f"result/{grt_ics_name(t)}_0")
    grt_xml.set_node_text(["inputs","orb"],f"result/{grt_orb_name(t)}_0")

    # change ambiguity config

    if cfg.GlobalPodCfg.fix_dd_mode()=="none":
        grt_xml.set_process_ambfix("false")
        grt_xml.set_ambiguity_fix_dd_mode("IND")
    else:
        grt_xml.set_process_ambfix("true")
        grt_xml.set_ambiguity_fix_dd_mode(cfg.GlobalPodCfg.fix_dd_mode())
    grt_xml.set_node_text(["ambiguity","widelane_interval"],min(int(cfg.GlobalPodCfg.interval()),30))

    # change turobedit config
    grt_xml.set_turboedit_lite_mode(cfg.GlobalPodCfg.lite_tb())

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

def edit_gnspod(process,t,site_list,cfname,gnss_files,prepare_type,loop=0):

    if not site_list:
        site_list = site_list
    if not os.path.exists(cfname):
        logger.error(f"Don't give {cfname}")
        exit(1)

    grt_xml = great_xml(cfname)

    time_length = cfg.GlobalPodCfg.time_length()
    if prepare_type=="srif":
        time_length=1
    ### GEN part
    grt_xml.set_gen_beg(t)
    grt_xml.set_gen_end(t+time_length-1)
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

    if 'ambfix' in process:
        grt_xml.set_node_text(["process","read_ofile_mode"],"REALTIME")
    else:
        grt_xml.set_node_text(["process","read_ofile_mode"],"READALL")

    
    ### Process part
    grt_xml.set_process_num_thread(cfg.GlobalPodCfg.num_thread())
    grt_xml.set_process_cmb_equ_multi_thread(cfg.GlobalPodCfg.cmb_equ_multi_thread())
    grt_xml.set_process_matrix_remove(cfg.GlobalPodCfg.matrix_remove())
    grt_xml.set_process_ref_clk("G01")
    grt_xml.set_process_sig_ref_clk(0.03)
    
    ### Editres part
    if 'editres' in process and loop == 2:
        grt_xml.set_editres_jump(40)
        grt_xml.set_editres_bad(40)
    else:
        grt_xml.set_editres_jump(80)
        grt_xml.set_editres_bad(80)

    # Set orbit integration force model
    if cfg.GlobalPodCfg.interval()==300:
        grt_xml.set_all_node_attribute(["force_model","spacecraft","integrator"],"step_in",60)
        grt_xml.set_all_node_attribute(["force_model","spacecraft","integrator"],"step_out",300)
    else:
        grt_xml.set_all_node_attribute(["force_model","spacecraft","integrator"],"step_in",cfg.GlobalPodCfg.interval())
        grt_xml.set_all_node_attribute(["force_model","spacecraft","integrator"],"step_out",cfg.GlobalPodCfg.interval())


    ### Output part
    grt_xml.set_output_ics(t)
    grt_xml.set_output_cas(t)
    grt_xml.set_output_car(t)
    grt_xml.set_output_rcv(t)
    grt_xml.set_output_orb(t)
    grt_xml.set_output_con(t)
    grt_xml.set_output_obsdir(cfg.GlobalPodCfg.obs_dir(t))

    ### Input part
    ###### system part(not related to time)
    sys_dir = cfg.GlobalPodCfg.sys_dir()
    grt_xml.set_input_jpl(sys_dir)
    grt_xml.set_input_satpar(sys_dir)
    grt_xml.set_input_pannel(sys_dir)
    grt_xml.set_input_atx(sys_dir,"igs20.atx")
    grt_xml.set_input_receiver(sys_dir)
    grt_xml.set_input_egm(sys_dir)
    grt_xml.set_input_lep(sys_dir)
    grt_xml.set_input_otd(sys_dir)
    grt_xml.set_input_blq(sys_dir)
    grt_xml.set_input_erp(sys_dir)

    ###### nav obs sp3 dcb snx ics orb....(related to time)
    grt_xml.set_input_nav(gnss_files["nav"])
    grt_xml.set_input_ics(t)
    grt_xml.set_input_cas(t)
    grt_xml.set_input_car(t)
    grt_xml.set_input_recover(t)
    grt_xml.set_input_orb(t)
    grt_xml.set_input_con(t)

    #### TODO:snx dcb must process multi day
    grt_xml.set_input_snx(gnss_files["snx"])
    grt_xml.set_input_dcb(gnss_files["dcb"])

    grt_xml.set_input_rno_by_site(cfg.GlobalPodCfg.obs_dir,site_list,t,time_length)
    grt_xml.set_input_flg([])
    if not 'clockrepair' in process:
        logFiles = [f for f in os.listdir(cfg.GlobalPodCfg.work_dir(t)+'/log')]
        grt_xml.set_input_flg(logFiles)

    grt_xml.write()
    logger.info(f"Edit {cfname} has finished!")
