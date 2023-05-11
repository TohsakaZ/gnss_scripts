#-*- coding:utf-8 -*-

import os

def draw_series_func(day,sys,noise_vel,noise_ecom):
    draw_command = f"python draw_series.py 2021 {day} 1 \
        /home/zhenghongjie/work/gnss_product/srif_new_multi/orbdif_2021{day}_COD_litetb_30_ambfix_multi_15day_QcOpti3_{sys}_noise_{noise_vel}_{noise_ecom}_site125_ambfixnew_series \
        /home/zhenghongjie/work/draw_result/series_2021{day}_15day_{sys}_ambfix_QcOpti3_{noise_vel}_{noise_ecom}.png"
    os.system(draw_command)

def draw_float_series_func(day,sys,noise_vel,noise_ecom):
    draw_command = f"python draw_series.py 2021 {day} 1 \
        /home/zhenghongjie/work/gnss_product/srif_new_multi/orbdif_2021{day}_COD_litetb_30_float_multi_15day_QcOpti3_{sys}_noise_{noise_vel}_{noise_ecom}_site125_series \
        /home/zhenghongjie/work/draw_result/series_2021{day}_15day_{sys}_float_QcOpti3_{noise_vel}_{noise_ecom}.png"
    os.system(draw_command)

def draw_coeff_ambfix_series_func(day,sys,noise_vel,noise_ecom,ecom_coeff):
    draw_command = f"python draw_series.py 2021 {day} 1 \
        /home/zhenghongjie/work/gnss_product/srif_new_multi/orbdif_2021{day}_COD_litetb_30_ambfix_multi_15day_QcOpti3_{sys}_noise_{noise_vel}_{noise_ecom}_{ecom_coeff}_eclipse_2.0_site125_ambfixnew_series \
        /home/zhenghongjie/work/draw_result/series_2021{day}_15day_{sys}_ambfix_QcOpti3_{noise_vel}_{noise_ecom}_{ecom_coeff}.png"
    os.system(draw_command)

def draw_coeff_float_series_func(day,sys,noise_vel,noise_ecom,ecom_coeff):
    draw_command = f"python draw_series.py 2021 {day} 1 \
        /home/zhenghongjie/work/gnss_product/srif_new_multi/orbdif_2021{day}_COD_litetb_30_float_multi_15day_QcOpti3_{sys}_noise_{noise_vel}_{noise_ecom}_{ecom_coeff}_eclipse_4.0_site125_series \
        /home/zhenghongjie/work/draw_result/series_2021{day}_15day_{sys}_float_QcOpti3_{noise_vel}_{noise_ecom}_{ecom_coeff}.png --part"
    os.system(draw_command)

def draw_eclipse_series_func(day,sys,ratio):
    draw_command = f"python draw_series.py 2021 {day} 1 \
        /home/zhenghongjie/work/gnss_product/srif_new_multi/orbdif_2021{day}_COD_litetb_30_float_multi_15day_QcOpti3_{sys}_noise_11_-6_2_eclipse_{ratio}_site125_series \
        /home/zhenghongjie/work/draw_result/series_2021{day}_15day_{sys}_float_QcOpti3_11_-6_2_eclipse_{ratio}.png"
    os.system(draw_command)

def draw_bar_func(day,sys,noise_vel,noise_ecom):
    draw_command = f"python draw_bar.py 2021 {day} 1 \
        /home/zhenghongjie/work/gnss_product/srif_new_multi/orbdif_2021{day}_COD_litetb_30_ambfix_multi_15day_QcOpti3_{sys}_noise_{noise_vel}_{noise_ecom}_site125_ambfixnew \
        /home/zhenghongjie/work/draw_result/bar_2021{day}_15day_{sys}_ambfix_QcOpti3_{noise_vel}_{noise_ecom}.png"
    os.system(draw_command)

def draw_float_bar_func(day,sys,noise_vel,noise_ecom):
    draw_command = f"python draw_bar.py 2021 {day} 1 \
        /home/zhenghongjie/work/gnss_product/srif_new_multi/orbdif_2021{day}_COD_litetb_30_float_multi_15day_QcOpti3_{sys}_noise_{noise_vel}_{noise_ecom}_site125 \
        /home/zhenghongjie/work/draw_result/bar_2021{day}_15day_{sys}_float_QcOpti3_{noise_vel}_{noise_ecom}.png"
    os.system(draw_command)

def draw_coeff_ambfix_bar_func(day,sys,noise_vel,noise_ecom,ecom_coeff):
    draw_command = f"python draw_bar.py 2021 {day} 1 \
        /home/zhenghongjie/work/gnss_product/srif_new_multi/orbdif_2021{day}_COD_litetb_30_ambfix_multi_15day_QcOpti3_{sys}_noise_{noise_vel}_{noise_ecom}_{ecom_coeff}_eclipse_2.0_site125_ambfixnew \
        /home/zhenghongjie/work/draw_result/bar_2021{day}_15day_{sys}_float_QcOpti3_{noise_vel}_{noise_ecom}_{ecom_coeff}.png"
    os.system(draw_command)

def draw_coeff_float_bar_func(day,sys,noise_vel,noise_ecom,ecom_coeff):
    draw_command = f"python draw_bar.py 2021 {day} 1 \
        /home/zhenghongjie/work/gnss_product/srif_new_multi/orbdif_2021{day}_COD_litetb_30_float_multi_15day_QcOpti3_{sys}_noise_{noise_vel}_{noise_ecom}_{ecom_coeff}_eclipse_4.0_site125 \
        /home/zhenghongjie/work/draw_result/bar_2021{day}_15day_{sys}_float_QcOpti3_{noise_vel}_{noise_ecom}_{ecom_coeff}.png"
    os.system(draw_command)

def draw_eclipse_bar_func(day,sys,ratio):
    draw_command = f"python draw_bar.py 2021 {day} 1 \
        /home/zhenghongjie/work/gnss_product/srif_new_multi/orbdif_2021{day}_COD_litetb_30_float_multi_15day_QcOpti3_{sys}_noise_11_-6_2_eclipse_{ratio}_site125 \
        /home/zhenghongjie/work/draw_result/bar_2021{day}_15day_{sys}_float_QcOpti3_11_-6_2_eclipse_{ratio}.png"
    os.system(draw_command)

#for noise_vel in (10,12):
#    for noise_ecom in (10,11,12):
#        draw_series_func(208,"E",noise_vel,noise_ecom)

#for noise_ecom in (-1,-2,-3,-4,-5,-6,-7,-8,-9,10,11):
    #draw_series_func(208,"E",11,noise_ecom)
    #draw_bar_func(204,"G",11,noise_ecom)
    #draw_float_series_func(210,"C",11,noise_ecom)
    #draw_float_bar_func(210,"C",11,noise_ecom)

#for sys in ("G","E","C"):
    #for noise_ecom in (-6,):
    #for ecom_coeff in (2,3,4,5,6):
        #draw_coeff_ambfix_series_func(210,sys,11,-6,ecom_coeff)
        #draw_coeff_ambfix_bar_func(210,sys,11,-6,ecom_coeff)
        #draw_coeff_float_bar_func(210,"R",11,noise_ecom,ecom_coeff)
        #draw_coeff_float_series_func(210,"R",11,noise_ecom,ecom_coeff)

for ratio in (2,3,4,5,6,7,8,9,10,20):
    #draw_eclipse_series_func(210,"R",ratio)
    draw_eclipse_bar_func(210,"R",ratio)