#-*- coding:utf-8 -*-

import configparser

import jinja2
from utils.config import basic_project_config
from utils.config import decorator_config
from utils.gnss_time import gnss_time


class upd_config(basic_project_config):

    #@decorator_config:
    #def work_dir(self, gnsst):
    #    return self.project_info["work_dir"].format(t=gnsst)
    @decorator_config
    def work_dir(self,gnsst):
        return jinja2.Template(super().work_dir()).render(t=gnsst)

    @decorator_config
    def time_beg(self):
        time_args = self.project_info["time_beg"].split()
        return gnss_time(*time_args)

    @decorator_config
    def time_length(self):
        time_length = int(self.project_info.get("time_length",1))
        return time_length

    @decorator_config
    def satsys(self):
        sys = self.project_info.get("satsys","G C E R")
        sys = sys.split()
        if "R" in  sys:
           sys.remove("R")
           sys.append("R_TRIMBLE")
           sys.append("R_LEICA")
           sys.append("R_JAVAD")
        return sys

    @decorator_config
    def bds_band(self):
        bds_band = self.project_info.get("bds_band","2 7 6")
        return bds_band.split()

    @decorator_config
    def lsq_mode(self):
        return self.project_info["lsq_mode"]

    @decorator_config
    def num_threads(self):
        return self.project_info["num_threads"]

    @decorator_config
    def matrix_remove(self):
        return self.project_info["matrix_remove"]

    @decorator_config
    def cmb_equ_multi_thread(self):
        return self.project_info["cmb_equ_multi_thread"]

    @decorator_config
    def realtime_tb(self):
        return self.project_info["realtime_tb"]

    @decorator_config
    def site_list_name(self):
        site_list = self.project_info.get("site_list","site_list")
        return site_list

    @decorator_config
    def ac(self):
        return self.project_info.get("ac","cod")

    @decorator_config
    def clk_interval(self):
        return int(self.project_info.get("clk_interval","30"))



    @decorator_config
    def log_dir(self,gnsst):
        return jinja2.Template(self.project_info.get("log_dir","./")).render(t=gnsst)
        return self.project_info.get("log_dir")

    @decorator_config
    def parallel_num(self):
        return int(self.project_info.get("parallel_num",1))

    @decorator_config
    def sys_dir(self):
        return self.project_info["sys_dir"]

    @decorator_config
    def pdu_dir(self,gnsst):
        return jinja2.Template(self.project_info["product_dir"]).render(t=gnsst)

    @decorator_config
    def bin_dir(self):
        return self.project_info["bin_dir"]

    @decorator_config
    def srun_option(self):
        use_srun =  self.project_info.get("srun_option","false")
        if use_srun == "true":
            return True
        else:
            return False

    @decorator_config
    def IFCB_option(self):
        option = self.project_info.get("IFCB_option","false")
        if option == "true":
            return True
        else:
            return False

    @decorator_config
    def EWL_option(self):
        option = self.project_info.get("EWL_option","false")
        if option == "true":
            return True
        else:
            return False
    
    @decorator_config
    def WL_option(self):
        option = self.project_info.get("WL_option","true")
        if option == "true":
            return True
        else:
            return False

    @decorator_config
    def NL_option(self):
        option = self.project_info.get("NL_option", "true")
        if option == "true":
            return True
        else:
            return False


    @decorator_config
    def tb_bindir(self):
        return self.project_info["tb_bindir"]

    @decorator_config
    def obs_comb(self):
        return self.project_info.get("obs_comb","IF")

    @staticmethod
    def write_example():
        cf = configparser.ConfigParser()
        main_dir = "# fiil with dir"
        cf["data"] = {
                "obs_dir": main_dir,
                "nav_dir": main_dir,
                "dcb_dir": main_dir,
                "sp3_dir": main_dir,
                "clk_dir": main_dir,
                "snx_dir": main_dir,
                "crx2rnx_bindir":main_dir 
            }
        cf["project"]= {
                "time_beg": "2018 001",
                "time_length": 1,
                "ac": "cod # gbm or cod_rap",
                "satsys": "GCER",
                "parallel_num": 6,
                "log_dir": main_dir,
                "work_dir": main_dir,
                "sys_dir" :main_dir,
                "product_dir": main_dir,
                "bin_dir" : main_dir,
                "obs_comb":"IF"
        }
        with open("exzmaple.ini","w") as myfile:
            cf.write(myfile)


if __name__ == "__main__":
    upd_config.write_example()
    pass

