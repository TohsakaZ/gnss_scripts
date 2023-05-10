
#-*- coding:utf-8 -*-

import numpy as np
import matplotlib.pyplot as plt


def read_debug_log(input_name):
    rows=[]
    cols=[]
    Eigen=[]
    FLASH_QR_inc=[]
    FLASH_QR2_inc=[]
    FLASH_QR2U_inc=[]
    with open(input_name,"r") as input_file:
        for line in input_file:
            eigen_list=[]
            QR_list=[]
            QR2_list=[]
            QR2U_list=[]
            while True:
                line = input_file.readline()
                if line =="":
                    break
                if "Eigen" in line:
                    line = line.split()
                    m,n = int(line[-2]),int(line[-1])
                    line=input_file.readline()
                    eigen_list.append(float(line.split()[0]))
                    continue
                elif "QR inc" in line:
                    line =input_file.readline()
                    QR_list.append(float(line.split()[0]))
                elif "QR2 inc" in line:
                    line=input_file.readline()
                    QR2_list.append(float(line.split()[0]))
                elif "Chol" in line:
                    line=input_file.readline()
                    line=input_file.readline()
                    QR2U_list.append(float(line.split()[0]))
                elif "QR2U_inc" in line:
                    line=input_file.readline()
                    QR2U_list[-1]+=float(line.split()[0])
                elif "Test" in line:
                    break
            rows.append(m)
            cols.append(n)
            Eigen.append(np.mean(eigen_list))
            FLASH_QR_inc.append(min(QR_list))
            FLASH_QR2_inc.append(min(QR2_list))
            FLASH_QR2U_inc.append(min(QR2U_list))
    return rows,cols,Eigen,FLASH_QR_inc,FLASH_QR2_inc,FLASH_QR2U_inc

def draw_scatter(x_list,label_list,y_list,save_filename):
	y_limit = 150
	with plt.style.context(['science','no-latex','grid']):
		#fig,ax= plt.subplots(1,1,sharex=True,figsize=(2,1))
		fig,ax = plt.subplots(2,1,sharex=True,figsize=(3,2))
		fig.subplots_adjust(hspace=0.2)
		#ylabel_list=["Along(cm)","Cross(cm)","Radial(cm)"]
		#ax[0].set_ylim(0,y_limit)
		#ax[0].set_yticks(np.linspace(0,y_limit,4))
		#ax[0].set_yticklabels([int(i) for i in np.linspace(0,y_limit,4)])
		ax[0].scatter(x_list,y_list[0],lw=0.1,s=10,label=label_list[0])
		ax[0].set_ylabel("Time (sec)")
		ax[0].legend(ncol=1,edgecolor="white",columnspacing=0,borderpad=0,handletextpad=0,handlelength=1.0,loc='center left',bbox_to_anchor=(1.05,0.5))

		#label_list= x_list

		#ax[1].set_ylim(0,y_limit)
		#ax[1].set_yticks(np.linspace(0,y_limit,4))
		#ax[1].set_yticklabels([int(i) for i in np.linspace(0,y_limit,4)])
		for label,y in zip(label_list[1:],y_list[1:]):
			ax[1].scatter(x_list,y,lw=0.01,s=10,label=label)
			ax[1].set_ylabel("Time (sec)")
		#ax[1].legend(title="ratio",loc='lower left',bbox_to_anchor=(1.20,0.0))
		ax[1].legend(ncol=1,edgecolor="white",columnspacing=0,borderpad=0,handletextpad=0,handlelength=1.0,loc='center left',bbox_to_anchor=(1.05,0.5))
		#ax.set_xticks(x_list)
		#ax.set_xticklabels(label_list)

		#ax.autoscale(tight=True)
		ax[1].set_xlabel("Parameter Number")

		fig.savefig(save_filename,dpi=300)

def main():
    m_list,n_list,*k_list=read_debug_log("/cache/zhenghongjie/software/matrix_test/debug.log")
    draw_scatter(n_list,["Eigen","FLASH QR","FLASH QR2","FLASH QR2U"],k_list,"SRIF_QR.png")

if __name__=="__main__":
    main()
