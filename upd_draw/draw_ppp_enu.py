#-*-coding:utf-8-*-

import os
import sys
import math
import jinja2
import numpy as np
import matplotlib
import matplotlib.pyplot as plt
import scienceplots
import argparse

from gnss_time import gnss_time
from utils import xyz2enu


parser = argparse.ArgumentParser()
parser.add_argument("year",type=int,help="begin of year")
parser.add_argument("doy",type=int,help="begin of doy")
parser.add_argument("length",type=int,help="length of day")
parser.add_argument("xyz_file",help="directory of the ppp xyz file")
parser.add_argument("snx_file",help="directory of the snxfile")
parser.add_argument("save_name",help="name of save figure")
parser.add_argument("--compare",action="store_true",default=False,help="draw enu compare")
parser.add_argument("--only_statistics",action="store_true",default=False,help="only get statistics data")
parser.add_argument("--site_list",type=str,default="")
parser.add_argument("--erase_sites",type=float,default=0.0,help="Erase sites: units(cm)")

def read_enufile(filename,ref,isExit=True):
    """
    Return: 
    epoch_list: Unit(hour)
    x_list: Unit(meter)
    y_list: Unit(meter)
    z_list: Unit(meter)
    """
    epoch_list=[]
    x_list=[]
    y_list=[]
    z_list=[]
    if not os.path.exists(filename):
        if isExit:
            print(filename,"is not exist!")
            exit(0)
        else:
            return epoch_list,x_list,y_list,z_list

    print("Read",filename)
    with open(filename,"r") as myfile:
        for line in myfile:
            line  = line.split() 
            if len(line) != 7:
                continue
            epoch_list.append(float(line[2])/3600.0)
            xyz =[float(line[i]) for i in range(3,6)]
            enu = xyz2enu(xyz,ref)
            x_list.append(enu[0])
            y_list.append(enu[1])
            z_list.append(enu[2])
    return epoch_list,x_list,y_list,z_list

def draw_enu(epoch,crd,save_file_name):
    col = 1 
    row = 3
    label_s=['E','N','U']
    # using sharex and shrey
    with plt.style.context(['science','no-latex','scatter','grid']):
        # figsize(8,8)
        fig,ax_list= plt.subplots(row,col,sharex=True,sharey=True,figsize=(col*4,row*2),constrained_layout=True)
        #fig.subplots_adjust(hspace=0.1)
        for r_i in range(row):
            for c_i in range(col):
                i = r_i*col+c_i
                ax = ax_list[i]
                ax.plot(epoch,crd[i],marker='o',ms=1,label=label_s[i])
                ax.autoscale(tight=True)
                #ax.set_xlim([0,24])
                ax.set_ylim([-0.5,0.5])
                #ax.set_xticks(np.linspace(0,18,4))
                ax.set_yticks(np.linspace(-0.4,0.4,5))
                ax.set_ylabel(f"{label_s[i]} [m]")
                #ax.legend()
        #fig.text(0.45,0.03,"Time(h)")
        #fig.text(0,0.45,"PIFCB(m)",rotation="vertical")
        fig.savefig(save_file_name,dpi=300)

#def draw_one_compare(epoch,crd_list,tail_list)

def draw_enu_compare(epoch_list,crd_list,tail_list,save_file_name,site_list):
    col = 2
    row = 3
    label_s=['Eeast','North','Up']
    # using sharex and shrey
    with plt.style.context(['science','no-latex','scatter','grid']):
        # figsize(8,8)
        matplotlib.rc('font',family='sans-serif',size=10)
        fig,ax_list= plt.subplots(row,col,sharex=True,sharey=True,figsize=(5.07,row*1.2))
        fig.subplots_adjust(hspace=0.0,wspace=0.0)
        for r_i in range(row):
            for c_i in range(col):
                i = r_i*col+c_i
                print(i)
                ax = ax_list[r_i,c_i]
                for epoch,crd,tail in zip(epoch_list[c_i],crd_list[c_i],tail_list):
                    ax.plot(epoch,crd[r_i],marker='o',ms=1)
                ax.autoscale(tight=True)
                ax.set_xlim([0,24])
                ax.set_ylim([-0.18,0.18])
                ax.set_xticks(np.linspace(0,18,4))
                ax.set_yticks(np.linspace(-0.1,0.1,3))
                if c_i ==0 :
                    ax.set_ylabel(label_s[r_i]+" (m)")
                #ax.legend()
        ax_list[0,0].legend(tail_list,ncol=len(tail_list),title=site_list[0],columnspacing=0.0,borderpad=0.0,handletextpad=0.0,handlelength=0.8,edgecolor="white",markerscale=3.0,loc="lower center",bbox_to_anchor=(0.5,1))
        ax_list[0,1].legend(tail_list,ncol=len(tail_list),title=site_list[1],columnspacing=0.0,borderpad=0.0,handletextpad=0.0,handlelength=0.8,edgecolor="white",markerscale=3.0,loc="lower center",bbox_to_anchor=(0.5,1))
        #ax_list[2,0].set_xlabel(f"{site_list[0]} UTC(h)")
        #ax_list[2,1].set_xlabel(f"{site_list[1]} UTC(h)")
        fig.text(0.43,0.01,"Time (hour)")
        #fig.text(0,0.45,"PIFCB(m)",rotation="vertical")
        fig.savefig(save_file_name,dpi=600)

def get_convergece_bar(time_list):
    max_time = math.ceil(max(time_list))
    time_list.sort()
    x_list = []
    y_list = []
    diff = 2
    cnt_time = diff
    cnt_total = 0
    x_list.append(cnt_time)
    for item in time_list:
        if  item > cnt_time:
            y_list.append(cnt_total)
            cnt_time += diff
            x_list.append(cnt_time)
            cnt_total =1
        else:
            cnt_total+=1
    y_list.append(cnt_total)
    return x_list,y_list
    
def get_convergence_percentage(clist,limit):
    for idx in range(clist.shape[0]):
        if clist[idx] > limit:
            return idx / float(clist.shape[0])

def draw_convergence_statistic(convergence,save_file_name):
    # using sharex and shrey
    label_list = ["UC12-PPP","UC123_NO-PPP","UC123-PPP"]
    with plt.style.context(['science','no-latex','grid']):
        matplotlib.rc('font',family='sans-serif',size=10)
        fig,ax_list = plt.subplots(1,3,figsize=(5.078,1.5),sharey=True)
        fig.subplots_adjust(wspace=0)
        for i in range(3):
            ax = ax_list[i]
            x_list,y_list = get_convergece_bar(convergence[i])
            mean = np.average(convergence[i])
            ratio_20 = get_convergence_percentage(convergence[i],20)
            ax.set_ylim(0,25)
            ax.set_yticks(np.linspace(0,20,5))
            ax.set_xlim(0,60)
            ax.set_xticks(np.linspace(20,60,3))
            ax.bar(x_list,y_list,label=label_list[i],width=1.8)
            if i == 1:
                ax.text(8,27,label_list[i])
            else:
                ax.text(15,27,label_list[i])
            ax.text(2,21,f"Mean:{mean:.2f}min")
            ax.text(2,17,f"Within 20:{ratio_20*100:.1f}%")
        ax_list[0].set_ylabel("Percentages (%)")
        ax_list[1].set_xlabel("Convergence time (minute)")
        fig.savefig(save_file_name,dpi=600)
    exit(0)

def read_sitelist(site_list_file):
    site_list = []
    with open(site_list_file,"r") as myfile:
        for line in myfile:
            site_list.append(line.strip().upper())
    site_list.sort()
    return site_list

def read_snx_refcrd(site_list,snx_file):
    ref_crd = {}
    with open(snx_file,"r") as myfile:
        for line in myfile:
            if line.find("ESTIMATE") == -1:
                continue
            break
        for line in myfile:
            if line.find("-SOLUTION/ESTIMATE")!=-1:
                break
            line = line.split()
            if line[2] in site_list:
                ref_crd.setdefault(line[2],[]).append(float(line[8]))
    return ref_crd

def cal_rms(a):
    ans = 0 
    for item in a:
        ans += item**2
    return math.sqrt(ans/len(a))
        

def cal_diff(x,y,z):
    return math.sqrt(x**2+y**2+z**2)

def get_convergence_accuracy(epoch,crd):
    cnt = 0
    beg = 0
    for i in range(len(epoch)):
        #if  cal_diff(crd[0][i],crd[1][i],crd[2][i]) < 0.2:
        if crd[2][i] < 0.05 :
            cnt+=1
        else:
            cnt = 0
        if cnt == 10:
            beg = i
            break
    rms = []
    for item in crd:
        rms.append(cal_rms(item[beg:]))
    return epoch[beg],rms

        
def add_cr(results_c,results_r,epoch,crd):
    """
    Outputs:
    results_c (Unit:hour): store the result of convergence time 
    results_r (Unit:meter): store the result of accuarcy [x,y,z]
    """
    c,r = get_convergence_accuracy(epoch,crd)
    results_c.append(c)
    results_r.append(r)


def main():
    site_list = read_sitelist("/home/zhenghongjie/work/upd_sysdata/site_list_ppp")
    site_list += read_sitelist("/home/zhenghongjie/work/upd_sysdata/site_list_ppp_new")
    ref_crd = read_snx_refcrd(site_list,"/home/zhenghongjie/work/gnss_data/snx/2021/igs21P2139.snx")
    site_list_orig = site_list
    site_list = []
    for site in site_list_orig:
        if site not in ref_crd.keys():
            print(site,"Not found")
        else:
            site_list.append(site)
    site_list.remove("LMMF") 
    #site_list.remove("CRO1")
    #exit(0)
    #site_list = ["BRST","HKSL"]
    #for doy in range(5,8):
    #    print(doy)
    #    os.chdir(f"/home/zhenghongjie/work/project/ppp_ifcb/2021{doy:03}/G_double_float")
    #    os.system("cp *enu ~/work/gnss_product/ifcb/")
    #    os.chdir(f"/home/zhenghongjie/work/project/ppp_ifcb/2021{doy:03}/G_triple_float")
    #    os.system("cp *enu ~/work/gnss_product/ifcb/")
    #    os.system("cp *enu_zero ~/work/gnss_product/ifcb/")
    #exit(0)
    convergence=[[],[],[]]
    rms = [[],[],[]] 
    with open("ppp_convergence_7_20stations.txt","r") as myfile:
        cnt = 0
        for line in myfile:
            line = [float(item) for item in line.split()]
            if len(line) <2:
                cnt+=1
                continue
            convergence[cnt] = convergence[cnt] + line
    draw_convergence_statistic(np.array([convergence[0],convergence[1],convergence[2]])*60.0,"ppp_convergence_statistic_7day_20sites.jpg")
    exit(0)
    for doy in range(1,7):
        print(doy)
        for i in range(math.floor(len(site_list)/2.0)):
            site1 = site_list[2*i]
            epoch11,*crd1 = read_enufile(f"../{site1}_2021{doy:03}_G_triple_float.enu",ref_crd[site1])
            epoch12,*crd2 = read_enufile(f"../{site1}_2021{doy:03}_G_triple_float.enu_zero",ref_crd[site1])
            epoch13,*crd3 = read_enufile(f"../{site1}_2021{doy:03}_G_double_float.enu",ref_crd[site1])
            add_cr(convergence[0],rms[0],epoch11,crd1)
            add_cr(convergence[1],rms[1],epoch12,crd2)
            add_cr(convergence[2],rms[2],epoch13,crd3)

            site2 = site_list[2*i+1]
            epoch21,*crd4 = read_enufile(f"../{site2}_2021{doy:03}_G_triple_float.enu",ref_crd[site2])
            epoch22,*crd5 = read_enufile(f"../{site2}_2021{doy:03}_G_triple_float.enu_zero",ref_crd[site2])
            epoch23,*crd6 = read_enufile(f"../{site2}_2021{doy:03}_G_double_float.enu",ref_crd[site2])
            add_cr(convergence[0],rms[0],epoch21,crd4)
            add_cr(convergence[1],rms[1],epoch22,crd5)
            add_cr(convergence[2],rms[2],epoch23,crd6)

            print(site1,site2) 
            #draw_enu(epoch,crd,"HKWS_ENU_zero.jpg")
            #draw_enu_compare([[epoch13,epoch12,epoch11],[epoch23,epoch22,epoch21]],[[crd3,crd2,crd1],[crd6,crd5,crd4]],["UC12","UC123_NO","UC123"],f"ppp_draw_result/{site1}_{site2}_ENU_COMPARE_2021{doy:03}.jpg",[site1,site2])
            sys.stdout.flush()
    
    print(np.array(convergence))
    convergence = np.average(np.array(convergence),axis=1) * 60.0
    print(convergence)
    print(np.array(rms))
    rms = np.average(np.array(rms),axis=1)*100
    print(rms)

if __name__=="__main__":
    args = parser.parse_args()

    # use site_listfile or xyz_file[:4] as sites
    site_list =[]
    if args.site_list:
        site_list = read_sitelist(args.site_list)
    else:
        site_list.append(args.xyz_file[args.xyz_file.rfind('/')+1:][:4])
    ref_crd = read_snx_refcrd(site_list,args.snx_file)
    # remove site that have no snx crd
    site_list_orig = site_list
    site_list = []
    for site in site_list_orig:
        if site not in ref_crd.keys():
            print(site,"Not found")
        else:
            site_list.append(site)

    if len(site_list) == 0:
        print("No site have snx crd! Exit")
        exit(0)
    else:
        print("Site Num:",len(site_list))
    
    # results
    sites = []
    convergence=[]
    rms = []

    # get all day all site enu results
    total_num=0
    skip_num =0
    erase_num =0
    beg_t = gnss_time(args.year,args.doy)
    for i in range(args.length):
        t = beg_t + i
        for site in site_list:
            total_num+=1
            xyz_file = jinja2.Template(args.xyz_file).render(timelabel=t.str_yeardoy(),site=site)
            if not os.path.exists(xyz_file):
                skip_num+=1
                print("Skip site:",site,"for no enu file",xyz_file)
                continue
            epoch,*crd = read_enufile(xyz_file,ref_crd[site])
            add_cr(convergence,rms,epoch,crd)
            if args.erase_sites>0 and rms[-1][-1]*100.0 > args.erase_sites:
                rms=rms[:-1] 
                convergence=convergence[:-1]
                erase_num +=1
                continue
            sites.append(site)

            # draw compare enu
            if args.compare:
                site2= next(site_list,"")
                if site2:
                    xyz_file = jinja2.Template(args.xyz_file).render(timelabel=t.str_yeardoy(),site=site2)
                    epoch_2,*crd_2 = read_enufile(xyz_file)
                    sites.apend(site)
                    add_cr(convergence,rms,epoch_2,crd_2)

                    if args.only_statistics:
                        continue

                    save_name = jinja2.Template(args.save_name).render(timelabel=t.str_yeardoy(),site1=site,site2=site2)
                    print("draw",site,site2)
                    draw_enu_compare([[epoch],[epoch_2]],[[crd],[crd_2]],["",""],save_name,[site,site2])

            # draw singe enu
            else:
                if args.only_statistics:
                    continue

                save_name = jinja2.Template(args.save_name).render(timelabel=t.str_yeardoy(),site=site)
                print("draw",site)
                draw_enu(epoch,crd,save_name)
                
            sys.stdout.flush()
 

    # get convergence time and convergence accuracy
    #print(np.array(convergence))

    print(f"Total Num: {total_num} Skip Num: {skip_num} Erase Num: {erase_num}")

    print("Convergence Time Statistics Results: [Time] Units(Minutes)")
    convergence=np.array(convergence)*60.0
    for i,site in enumerate(sites):
        print(site,f"{convergence[i]:6.1f}")
    convergence = np.average(convergence)
    print("Mean:",convergence)

    print("Accuracy Statistics Results: [E N U] Units(cm)")
    rms = np.array(rms)*100.0
    for i,site in enumerate(sites):
        print(site," ".join([f"{item:6.1f}" for item in rms[i]]))
    rms = np.average(rms,axis=0)
    print("Mean:",rms)
