#-*- coding:utf-8 -*-
import math
import numpy as np

def read_orbdif_acr(filename):
	#print("read file: ",filename)
	sat_list =[]
	results = {}
	with open(filename,"r") as myfile:
		for line in myfile:
			line = line.split()
			if line[0] == "SAT":
				sat_list = line[1:]
				continue
			elif line[0] == "FITRMS(ACR)":
				for i,sat in enumerate(sat_list):
					sat_result = results.setdefault(sat,[])
					sat_result.append(float(line[1+i*3]))
					sat_result.append(float(line[2+i*3]))
					sat_result.append(float(line[3+i*3]))
					sat_result.append(math.sqrt(sat_result[0]**2 + sat_result[1]**2 + sat_result[2]**2))
	return results


class orbdif_result:

	def __init__(self,orbfile):
		self.sat_result = read_orbdif_acr(orbfile)

	def get_sat_results(self):
		return self.sat_result

	# sys: (A,C,R,1D) average
	def get_sys_results(self):
		result = {}
		for k,v in self.sat_result.items():
			result.setdefault(k[0],[[],[],[],[]])	
			for i in range(4):
				result[k[0]][i].append(v[i])

		for k,v in result.items():
			for i in range(4):
				result[k][i] =  np.mean(v[i])

		return result