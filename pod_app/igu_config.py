#-*- coding:utf-8 -*-


import jinja2
from utils.config import basic_project_config
from utils.config import decorator_config

class igu_config(basic_project_config):
    
    @decorator_config
    def pdu_dir(self, gnsst):
        return jinja2.Template(self.project_info["product_dir"]).render(t=gnsst)

    @decorator_config
    def sys_dir(self):
        return self.project_info["sys_dir"]

    @decorator_config
    def bin_dir(self):
        return self.project_info["bin_dir"]
