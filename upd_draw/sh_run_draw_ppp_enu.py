######
# For recording command of running draw ppp_enu
import os
import scienceplots


beg_year= 2021
beg_doy = 211
length = 1

proj_label="cnes"
sys="GREC"

xyz_file_template = "/cache/zhenghongjie/project/ppp_"+proj_label+"_orb/{{timelabel}}_"+proj_label+"/"+sys+"_double_float/{{site}}_{{timelabel}}_"+sys+"_double_float.enu"
snx_file = "/cache/zhenghongjie/project/ppp_cnes_orb/2021211_cnes/G_double_float/igs21P2168.snx"
enu_figfile_save_name = "./ppp_enu_temp/{{site}}_{{timelabel}}_GREC_"+proj_label+"_lsqclk_float.png"

#site_list_file="/home/zhenghongjie/work/upd_sysdata/site_list_srif_draw_GEC"
site_list_file="/home/zhenghongjie/work/upd_sysdata/site_list_srif_sampling5_draw"

only_data=True

if only_data:
    data_option = "--only_statistics"
else:
    data_option = ""


draw_command = f"python draw_ppp_enu.py {beg_year} {beg_doy} {length} \
      {xyz_file_template} {snx_file} {enu_figfile_save_name} \
      --site_list {site_list_file} {data_option} \
      --erase_sites 0"

print(draw_command)
os.system(draw_command)
