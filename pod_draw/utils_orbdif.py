#-*- coding:utf-8 -*-
import os
import math
import copy
import numpy as np

def rms(value_list):
	ans = 0.0
	for v in value_list:
		ans+= v**2
	ans = math.sqrt(ans/len(value_list))
	return ans

def rms_with_iter(value_list):
	orignal_len = len(value_list)
	erase_len = 0
	copy_y = copy.copy(value_list)
	iter_bool =True
	while iter_bool:
		item_list = []
		std = np.std(copy_y)
		mean = np.mean(copy_y)
		for item in copy_y :
			if abs(item-mean) > 3*std:
				erase_len+=1
				continue
			else:
				item_list.append(item)
		std_new = np.std(item_list)
		if std_new < std:
			copy_y = item_list
		else:
			iter_bool = False
	#print(f"rms_iter: totoal: {orignal_len} erase: {erase_len} ratio: {erase_len / float(orignal_len) * 100.0:.2f}%")
	return rms(copy_y)

def find_bias(value_list):
	bias_list=[]
	copy_y = copy.copy(value_list)
	std = np.std(copy_y)
	mean = np.mean(copy_y)
	for i,item in enumerate(copy_y):
		if abs(item-mean) > 3*std:
			bias_list.append(i)
	return bias_list

def read_orbdif_acr_series_mjd(filename,mjd,result):
	with open(filename,"r") as myfile:
		for line in myfile:
			line = line.split()
			if line[0] == "SAT":
				sat_list = line[1:]	
				continue
			elif line[0] == "ACR":
				if int(line[1])<mjd:
					continue
				elif int(line[1])>mjd:
					break
				sod = int(line[2])	
				for i,sat in enumerate(sat_list):
					sat_result =result.setdefault(sat,{}).setdefault(sod,{})
					sat_result["A"]= int(line[3+3*i])
					sat_result["C"]= int(line[3+3*i+1])
					sat_result["R"]= int(line[3+3*i+2])
					sat_result["3D"]= math.sqrt(sat_result["A"]**2+sat_result["C"]**2+sat_result["R"]**2)

def read_orbdif_acr_series(filename,result):
	with open(filename,"r") as myfile:
		for line in myfile:
			if "sigma0" in line:
				sigma_v = float(line.split()[4])
	if  abs(sigma_v) > 1000:
		return
	with open(filename,"r") as myfile:
		for line in myfile:
			line = line.split()
			if line[0] == "SAT":
				sat_list = line[1:]	
				continue
			elif line[0] == "ACR":
				for i,sat in enumerate(sat_list):
					sat_result =result.setdefault(sat,{})
					sat_result.setdefault("A",[]).append(int(line[3+3*i]))
					sat_result.setdefault("C",[]).append(int(line[3+3*i+1]))
					sat_result.setdefault("R",[]).append(int(line[3+3*i+2]))
					sat_result.setdefault("3D",[]).append(math.sqrt(sat_result["A"][-1]**2+sat_result["C"][-1]**2+sat_result["R"][-1]**2))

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

	def __init__(self,orbfile,multi=False,erase_sats=[]):
		self.erase_sats = erase_sats
		if not multi:
			self.sat_result = read_orbdif_acr(orbfile)
		else:
			self.sat_result = {}
			for orb_f in orbfile:
				if not os.path.exists(orb_f):
					print(f"Not exist {orb_f}")
					continue
				read_orbdif_acr_series(orb_f,self.sat_result)
			for sat in list(self.sat_result.keys()):
				v  = self.sat_result[sat]
				self.sat_result[sat] = [rms_with_iter(v["A"]),rms_with_iter(v["C"]),rms_with_iter(v["R"]),rms_with_iter(v["3D"])]
		for sat in list(self.sat_result.keys()):
			if sat in self.erase_sats:
				#print("erase",sat)
				self.sat_result.pop(sat)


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