#-*- coding:utf-8 -*-

import os
import xml.etree.ElementTree as et
from .gnss_file import get_obsfilename

    
def grt_orbdif_name(t,ac):
    """
    example: 
        t: 2020 001
        ac: cod
        orbdif.text: orbdif_2020001_COD
    """
    return f"orbdif_{t.str_yeardoy()}_{ac.upper()}"

def grt_orbfit_name(t):
    return f"orbfit_{t.str_yeardoy()}"

def grt_ics_name(t):
    return f"ics_{t.str_yeardoy()}"

def grt_orb_name(t):
    return f"orb_{t.str_yeardoy()}"

def grt_clk_name(t):
    return f"clk_{t.str_yeardoy()}"

def grt_rec_name(t):
    return f"rec_{t.str_yeardoy()}"

def grt_con_name(t):
    return f"grt_{t.str_yeardoy()}.con"

def grt_recover_name(t):
    return f"recover_{t.str_yeardoy()}"

def grt_sp3_rap_name(t):
    return f"GRT0MGXRAP_{t.str_year()}{t.str_doy()}0000_01D_05M_ORB.SP3"

def grt_slr_name(t):
    return f"slr_{t.str_yeardoy()}"

class great_xml:
    
    def __init__(self,xml_file):
        self.orig_xml_file=xml_file
        self.tree = et.parse(xml_file)
        self.root = self.tree.getroot()

    def write(self,output_xmlfie=""):
        """
        output_xmlfile: [str] default is original xml file
        """
        if output_xmlfie:
            self.tree.write(output_xmlfie)
        else:
            self.tree.write(self.orig_xml_file)

    def add_node(self,node_list,attrib,text):
        pass
        father = self.root
        for n in node_list[:-1]:
            if father.find(n) is None:
                father.append(et.Element(n))
            father = father.find(n)
        new_node = et.Element(node_list[-1],attrib=attrib)
        new_node.tail='\n'+"    "*len(node_list)
        new_node.text = f" {text} "
        father.append(new_node)

    def add_node_text(self,node_list,text):
        father = self.root 
        for n in node_list:
            if father.find(n) is None:
                father.append(et.Element(n))
            father = father.find(n)

        father.text += f" {text} "
        
    def set_node_text(self,node_list,text):
        father = self.root 
        for n in node_list:
            if father.find(n) is None:
                father.append(et.Element(n))
            father = father.find(n)

        father.text = f" {text} "

    def set_all_node_text(self,node_list,text):
        father_list = [self.root]
        for n in node_list:
            temp_list=[]
            for father in father_list:
                if not father.findall(n):
                    father.append(et.Element(n))
                temp_list += father.findall(n)
            father_list = temp_list

        for father in father_list:
            father.text=f" {text} "

    def set_node_attribute(self,node_list,k,v):
        father = self.root
        for n in node_list:
            if father.find(n) is None:
                father.append(et.Element(n))
            father = father.find(n)

        father.attrib[str(k)]=str(v)

    def set_all_node_attribute(self,node_list,k,v):
        father_list = [self.root]
        for n in node_list:
            temp_list=[]
            for father in father_list:
                if not father.findall(n):
                    father.append(et.Element(n))
                temp_list += father.findall(n)
            father_list = temp_list

        for father in father_list:
            father.attrib[str(k)]=str(v)

    def set_force_model_attribute(self,ID_judge_func,tag_name,attri):
        father = self.root
        for force_model in father.findall("force_model"):
            for spacecraft in force_model.findall("spacecraft"):
                if ID_judge_func(spacecraft.attrib["ID"]):
                    child_node = spacecraft.find(tag_name)
                    for k,v in attri.items():
                        child_node.attrib[k] = v

    def set_force_model_text(self,ID_judeg_func,tag_name,text):
        father = self.root
        for force_model in father.findall("force_model"):
            for spacecraft in force_model.findall("spacecraft"):
                if ID_judeg_func(spacecraft.attrib["ID"]):
                    child_node = spacecraft.find(tag_name)
                    child_node.text = f" {text} "

    def output_orbdif_name(self,t,ac):
        """
        example: 
            t: 2020 001
            ac: cod
            orbdif.text: orbdif_2020001_COD
        """
        return 
 
    def set_output_orbdif(self,t,ac,postfix="",prefix_dir=""):
        """
        example: 
            t: 2020 001
            ac: cod
            orbdif.text: orbdif_2020001_COD
        """
        self.set_node_text(["outputs","dif"],os.path.join(prefix_dir,grt_orbdif_name(t,ac)+postfix))

    def set_output_orbfit(self,t,postfix="",prefix_dir=""):
        self.set_node_text(["outputs","fit"],os.path.join(prefix_dir,grt_orbfit_name(t)+postfix))


    def set_output_ics(self,t,prefix_dir="",postfix=""):
        self.set_node_text(["outputs","ics"],os.path.join(prefix_dir,grt_ics_name(t)+postfix))

    def set_output_cas(self,t,prefix_dir="",postfix=""):
        self.set_node_text(["outputs","cas"],os.path.join(prefix_dir,grt_clk_name(t)+postfix))

    def set_output_car(self,t,prefix_dir="",postfix=""):
        self.set_node_text(["outputs","car"],os.path.join(prefix_dir,grt_rec_name(t)+postfix))

    def set_output_rcv(self,t,prefix_dir="",postfix=""):
        self.set_node_text(["outputs","rcv"],os.path.join(prefix_dir,grt_recover_name(t)+postfix))

    def set_output_orb(self,t,prefix_dir="",postfix=""):
        self.set_node_text(["outputs","orb"],os.path.join(prefix_dir,grt_orb_name(t)+postfix))

    def set_output_con(self,t,prefix_dir="",postfix=""):
        self.set_node_text(["outputs","con"],os.path.join(prefix_dir,grt_con_name(t)+postfix))

    def set_output_sp3(self,t,prefix_dir="",postfix=""):
        self.set_node_text(["outputs","sp3"],os.path.join(prefix_dir,grt_sp3_rap_name(t)+postfix))

    def set_output_slr(self,t,prefix_dir="",postfix=""):
        self.set_node_text(["outputs","RESULT"],os.path.join(prefix_dir,grt_slr_name(t)+postfix))

    def set_output_obsdir(self,path):
        self.set_node_text(["outputs","obs_dir"],path) 

    def set_output_ambflagdir(self,path):
        self.set_node_text(["outputs","ambflag_dir"],path)

    def set_output_applog(self,filename):
        self.set_node_text(["outputs","log"],filename)

    def set_input_jpl(self,sys_path,jpl_name="jpleph_de405"):
        self.set_node_text(["inputs","jpl"],os.path.join(sys_path,jpl_name))

    def set_input_satpar(self,sys_path,satpar_name="sat_parameters_new"):
        self.set_node_text(["inputs","sat"],os.path.join(sys_path,satpar_name))

    def set_input_pannel(self,sys_path,satpar_name="sat_pannels"):
        self.set_node_text(["inputs","pannel"],os.path.join(sys_path,satpar_name))

    def set_input_atx(self,sys_path,atx_name="igs_absolute_14.atx"):
        self.set_node_text(["inputs","atx"],os.path.join(sys_path,atx_name))

    def set_input_receiver(self,sys_path,receiver_name="RECEIVER.txt"):
        self.set_node_text(["inputs","rec"],os.path.join(sys_path,receiver_name))

    def set_input_egm(self,sys_path,egem_name="EGM"):
        self.set_node_text(["inputs","egm"],os.path.join(sys_path,egem_name))

    def set_input_lep(self,sys_path,lep_name="leap_seconds"):
        self.set_node_text(["inputs","lep"],os.path.join(sys_path,lep_name))

    def set_input_otd(self,sys_path,otd_name="ocean_tide"):
        self.set_node_text(["inputs","otd"],os.path.join(sys_path,otd_name))
    
    def set_input_blq(self,sys_path,blq_name="oceanload"):
        self.set_node_text(["inputs","blq"],os.path.join(sys_path,blq_name))

    def set_input_erp(self,sys_path,erp_name="poleut1"):
        self.set_node_text(["inputs","erp"],os.path.join(sys_path,erp_name))
        
    def set_input_sp3(self,sp3_f):
        sp3_text = " ".join(sp3_f.get_abspath_filelist())
        self.set_node_text(["inputs","sp3"],sp3_text)

    def set_input_clk(self,clk_f):
        self.set_node_text(["inputs","cas"]," ".join(clk_f.get_abspath_filelist()))

    def set_input_nav(self,nav_f):
        nav_text = f"\n{'       '*2}".join(nav_f.get_abspath_filelist())
        self.set_node_text(["inputs","rnn"],nav_text)

    def set_input_ics(self,t,prefix_dir="",postfix=""):
        self.set_node_text(["inputs","ics"],os.path.join(prefix_dir,grt_ics_name(t)+postfix))

    def set_input_orb(self,t,prefix_dir="",postfix=""):
        self.set_node_text(["inputs","orb"],os.path.join(prefix_dir,grt_orb_name(t)+postfix))

    def set_input_cas(self,t,prefix_dir="",postfix=""):
        self.set_node_text(["inputs","cas"],os.path.join(prefix_dir,grt_clk_name(t)+postfix))

    def set_input_car(self,t,prefix_dir="",postfix=""):
        self.set_node_text(["inputs","car"],os.path.join(prefix_dir,grt_rec_name(t)+postfix))

    def set_input_recover(self,t,prefix_dir="",postfix=""):
        self.set_node_text(["inputs","rcv"],os.path.join(prefix_dir,grt_recover_name(t)+postfix))

    def set_input_con(self,t,prefix_dir="",postfix=""):
        self.set_node_text(["inputs","con"],os.path.join(prefix_dir,grt_con_name(t)+postfix))

    def set_input_snx(self,snx_f):
        self.set_node_text(["inputs","snx"]," ".join(snx_f.get_abspath_filelist()))

    def set_input_dcb(self,dcb_f):
        self.set_node_text(["inputs","dcb"]," ".join(dcb_f.get_abspath_filelist()))

    def set_input_rno_by_site(self,obs_dir_func,site_list,t,time_length=1):
        self.set_node_text(["inputs","rno"],f"\n{'      '*2}".join([ os.path.join(obs_dir_func(t+i),get_obsfilename(site,t+i)) for i in range(time_length) for site in site_list ]))

    def set_input_rno_by_sitedir(self,obs_dir_func,site_list,t,time_length=1):
        obsf_list=[]
        # Check the existed obsevation file list 
        for i in range(time_length):
            now = t+i
            obs_dir = obs_dir_func(now)
            file_list = os.listdir(obs_dir)
            site_ofile_table={}
            for f in file_list:
                if f[-1]=="o" or f[-3:]=="rnx":
                    site_ofile_table.setdefault(f[:4].upper(),[]).append(os.path.join(obs_dir,f))
            for site in site_list:
                if site_ofile_table.get(site.upper(),None):
                    obsf_list+=site_ofile_table[site.upper()]
        self.set_node_text(["inputs","rno"],f"\n{'  '*2}".join(obsf_list))

    def set_input_rno_by_obsf(self,obs_f):
        self.set_node_text(["inputs","rno"]," ".join(obs_f.get_abspath_filelist()))

    def set_input_flg(self,logfiles):
        self.set_node_text(["inputs","flg"],"\n".join(logfiles))

    def set_input_slr(self,nptfiles):
        self.set_node_text(["inputs","NPT"],"\n".join(["./slr/"+slrf for slrf in nptfiles]))

    def set_input_rinexc_prd(self,t):
        self.set_node_text(["inputs","rinexc_prd"],grt_clk_name(t))

    def set_input_rinexc_ref(self,clk_f):
        self.set_node_text(["inputs",'rinexc_ref']," ".join(clk_f.get_abspath_filelist()))

    def set_gen_beg(self,t,beg_hour=0,beg_minute=0):
        t_text = f"{t.str_ymd()} {beg_hour:02}:{beg_minute:02}:00"
        self.set_node_text(["gen","beg"],t_text)

    def set_gen_end(self,t,end_hour=0,end_minute=0):
        t_text = f"{t.str_ymd()} {(end_hour):02}:{end_minute:02}:00"
        self.set_node_text(["gen","end"],t_text)

    def set_gen_sys(self,syslist=["GPS","GAL","BDS","GLO"]):
        """
        syslist:[list]
            default is GREC four system
        """
        self.set_node_text(["gen","sys"]," ".join(syslist))
        

    def set_gen_rec(self,site_list):
        rec_text = ' '
        for i,site in enumerate(site_list):
            rec_text+= site.upper()+" "
            if (i+1)%10 == 0:
                rec_text+='\n'
        self.set_node_text(["gen","rec"],rec_text)

    def set_gen_interval(self,interval):
        self.set_node_text(["gen","int"],str(interval))
        
    def set_editres_jump(self,value):
        self.set_node_text(["editres","jump_elisp"],str(value))

    def set_editres_bad(self,value):
        self.set_node_text(["editres","bad_elisp"],str(value))

    def set_ambiguity_fix_dd_mode(self,value):
        self.set_node_text(["ambiguity","fix_dd_mode"],str(value))

    def set_ambiguity_min_common_time(self,value):
        self.set_node_text(["ambiguity","min_common_time"],str(value))

    def set_process_ambfix(self,value):
        self.set_node_attribute(["process"],"ambfix",value)

    def set_process_num_thread(self,value):
        self.set_node_attribute(["process"],"num_threads",value)

    def set_process_cmb_equ_multi_thread(self,value):
        self.set_node_attribute(["process"],"cmb_equ_multi_thread",value)

    def set_process_matrix_remove(self,value):
        self.set_node_attribute(["process"],"matrix_remove",value)
    
    def set_process_lsq_mode(self,value):
        self.set_node_attribute(["process"],"lsq_mode",value)

    def set_process_max_res_norm(self,value):
        self.set_node_attribute(["process"], "max_res_norm", value)        

    def set_process_max_detect_ratio(self,value):
        self.set_node_attribute(["process"], "max_detect_ratio", value)        

    def set_process_rndwk_sat_vel(self,value):
        self.set_node_attribute(["process"], "rndwk_sat_vel", value)

    def set_process_rndwk_ecom(self,value):
        self.set_node_attribute(["process"], "rndwk_ecom", value)

    def set_process_eclipse_ratio(self,value):
        self.set_node_attribute(["process"], "eclipse_ratio", value)

    def set_process_update_orb_interval(self,value):
        self.set_node_attribute(["process"], "update_orb_interval", value)

    def set_process_update_oi_interval(self,value):
        self.set_node_attribute(["process"], "update_oi_interval", value)

    def set_process_ref_clk(self,value):
        self.set_node_attribute(["process"], "ref_clk", value)

    def set_process_sig_ref_clk(self,value):
        self.set_node_attribute(["process"], "sig_ref_clk", value)

    def set_process_flt_qc(self,value):
        self.set_node_attribute(["process"], "isQC", value)

    def set_process_qr_solver(self,value):
        self.set_node_attribute(["process"],"qr_solver",value)

    def set_process_read_ofile_mode(self,mode,obs_dir="./"):
        self.set_node_text(["process","read_ofile_mode"],mode)
        self.set_node_attribute(["process","read_ofile_mode"],"obs_dir",obs_dir)

    def set_turboedit_lite_mode(self,value):
        self.set_node_attribute(["turboedit"],"lite_mode",value)




        
