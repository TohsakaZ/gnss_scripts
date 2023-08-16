import math
import numpy as np
from scipy.stats import chi2
import pandas as pd
percents =[0.0027]

#data1={}
#with open("/home/zhenghongjie/work/project/pod_SRIF_E/2021126/debug.log","r") as myfile:
#	for line in myfile:
#		if line.split()[0] == "E01":
#			sats_data = line.split()
#			for i in range(int(len(sats_data)/2)):
#				data1.setdefault(sats_data[2*i],[]).append(int(sats_data[2*i+1]))
#	for k,v in data1.items():
#		print(k,np.mean(v))
#
#exit(0)

#a = np.array([71,43,53,30,64,26,96,56,26,53,27,29,46,88,40,54,33,40,46,50,31,24,26,43,48,30,15,30,28])
#a = np.array([29,42,24,43,31,55,17,26,25,59,54,73,49,68,45,71,43,42,27,27,67,18,20,30,39,26,51,18])
#print(np.mean(a),np.mean(a)*math.sqrt(3))
#a = np.array([56,57,49,53,64,40,38,45,64,66,73,31,81,26,73,42,58,64,60,56,56,67,66])
#print(np.mean(a),np.mean(a)*math.sqrt(3))
#a = np.array([51,48,48,37,36,42,45,37,75,72,59,45,66,72,83,65,57,49,74,60,63,58,47,52])
#print(np.mean(a),np.mean(a)*math.sqrt(3))
#exit(0)

table = np.array([chi2.isf(percents,df=i) for i in range(1,3001)])
for i in range(100):
	print(f"{float(table[i]):.6e}",end=', ')
	if i % 10 == 9:
		print("")
