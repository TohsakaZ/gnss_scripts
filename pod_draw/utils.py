#-*-coding:utf-8-*-

import glv
import datetime
from math import *
from numpy import *
import numpy as np

BDS2_GEO=[f"C{i:02}" for i in range(6)]
BDS2_IGSO=[f"C{i:02}" for i in range(6,11)]+["C13","C16"]
BDS2_MEO=["C11","C12","C14"]
BDS3_MEO=[f"C{i:02}" for i in range(19,38)]
BDS3_IGSO=[f"C38","C39","C40"]
BDS3_MEO_CAST = ["C20","C21"]
BDS3_MEO_SECM = ["C29","C30"]
BDS2 = BDS2_GEO + BDS2_IGSO + BDS2_MEO
BDS3 = BDS3_MEO + BDS3_IGSO
GPS =[f"G{i:02}" for i in range(33)]

GLO = ["R19","R20","R22","R06"]
GLO_M=["R01","R02","R03","R06","R07","R08","R10","R13","R14","R15","R16","R17","R18","R19","R20","R22","R23","R27"]
GLO_M_plus=["R04","R05","R12","R21","R24"]
GLO_K=["R11","R26","R09"]

GAL_IOV=["E11","E12","E19","E20"]
GAL_FOC=["E01","E02","E03","E04","E05","E07","E08","E09","E13","E14","E15","E18","E21","E24","E25","E26","E27","E30","E31","E33","E36"]

erase_sats=[]
erase_sats+=["G04","G14","G18","G23"]
#erase_sats+=GPS
#erase_sats+=BDS2_GEO
erase_sats+=BDS2
#erase_sats+=BDS3_IGSO
#erase_sats+=BDS2_MEO
#erase_sats+=BDS2_MEO+BDS3_MEO
erase_sats+=[f"C{i:02}" for i in range(38,47)]
erase_sats+=GLO
#erase_sats+=GLO
#erase_sats+= [f"C{i:02}" for i in range(6,11)]
#erase_sats+=["C13","C16"]
#erase_sats+=["C11","C12","C14"]


monthdays = [0, 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]

def leapyear(year):
    if (year % 4 == 0):
        return 1
    if (year % 400 == 0):
        return 1
    if (year % 100 == 0):
        return 0
    return 0

def write_sitelist(site_list,filename):

    with open(filename,"w") as myfile:
        for site in site_list:
            site = site.lower()
            myfile.write(f" {site}\n")
    return 


def read_sitelist(site_list_file):
    site_list = []
    with open(site_list_file,"r") as myfile:
        for line in myfile:
            site_list.append(line.strip().upper())
    site_list.sort()
    return site_list

def read_snx_refcrd(site_list,snx_file):
    ref_crd= {}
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

def mjd2ymd(mjd):
    t1 = 1.0 + mjd - mjd % 1.0 + 2400000.0
    t4 = mjd % 1.0
    ih = int((t1 - 1867216.25) / 36524.25)
    t2 = t1 + 1 + ih - int(ih / 4)
    t3 = t2 - 1720995.0
    ih1 = int((t3 - 122.1) / 365.25)
    t1 = ih1 * 365.25 - ih1 * 365.25 % 1.0
    ih2 = int((t3 - t1) / 30.6001)
    dd = int(t3 - t1 - int(ih2 * 30.6001) + t4)
    mm = ih2 - 1
    if ih2 > 13:
        mm = ih2 - 13
    jj = ih1
    if mm <= 2:
        jj += 1

    return jj, mm, dd

def ymd2doy(year, mon, day):
    doy = day
    for i in range(1, mon):
        doy += monthdays[i]
    if (mon > 2):
        doy += leapyear(year)
    return year,doy

def blh2xyz(B,L,H):
    sB = sin(B);
    cB = cos(B);
    sL = sin(L);
    cL = cos(L);
    N = glv.a/sqrt(1-glv.e2*sB**2);
    X = (N+H)*cB*cL;
    Y = (N+H)*cB*sL;
    Z = (N*(1-glv.e2)+H)*sB;
    return array([X,Y,Z]);

def xyz2blh(X,Y,Z):
    bell = glv.a*(1.0-1.0/glv.f);                          
    ss = sqrt(X*X+Y*Y);   
    zps   = Z/ss;
    theta = atan( (Z*glv.a) / (ss*glv.b) );
    sin3  = sin(theta) * sin(theta) * sin(theta);
    cos3  = cos(theta) * cos(theta) * cos(theta);
    
    #Closed formula
    B = atan((Z + glv.ep2 * glv.b * sin3) / (ss - glv.e2 * glv.a * cos3));
    L = atan2(Y,X);
    nn = glv.a/sqrt(1.0-glv.e2*sin(B)*sin(L));
    H = ss/cos(B) - nn;

    i=0;
    while i<=100:
        nn = glv.a/sqrt(1.0-glv.e2*sin(B)*sin(B));
        hOld = H;
        phiOld = B;
        H = ss/cos(B)-nn;
        B = atan(zps/(1.0-glv.e2*nn/(nn+H)));
        if abs(phiOld-B) <= 1.0e-11 and abs(hOld-H) <= 1.0e-5:
            # always convert longitude to 0-360
            if L < 0.0 :
                L += 2 * pi;
                break;

        i+=1;


    return array([B,L,H])



def xyz2enu(XYZ=[],XYZ_Ref=[]):

    [b,l,h]=xyz2blh(XYZ[0],XYZ[1],XYZ[2])

    r=[XYZ[0]-XYZ_Ref[0], XYZ[1]-XYZ_Ref[1], XYZ[2]-XYZ_Ref[2]]


    sinPhi = sin(b)
    cosPhi = cos(b)
    sinLam = sin(l)
    cosLam = cos(l)

    N = -sinPhi * cosLam * r[0] - sinPhi * sinLam * r[1] + cosPhi * r[2]
    E = -sinLam * r[0] + cosLam * r[1]
    U = +cosPhi * cosLam * r[0] + cosPhi * sinLam * r[1] + sinPhi * r[2]

    return np.array([E,N,U])

def sow2hms(sow):
    sow = float(sow)
    sod=sow%86400
    utc_time = datetime.datetime.utcnow() 
    h=int(sod/3600.0)
    m=int((sod-h*3600.0)/60.0)
    s=float(sod-h*3600-m*60)
    return f'{utc_time.year:4d}-{utc_time.month:02d}-{utc_time.day:2d} {h:02d}:{m:02d}:{s:04.1f}'

def sow2datetime(sow):
    sow = float(sow)
    sod=sow%86400
    utc_time = datetime.datetime.utcnow() 
    h=int(sod/3600.0)
    m=int((sod-h*3600.0)/60.0)
    s=int(sod-h*3600-m*60)
    return datetime.datetime(utc_time.year,utc_time.month,utc_time.day,h,m,s)


def get_diff(item1,item2):
    enuDiff = xyz2enu(item1,item2)
    return [ f"{item:.2f}" for item in enuDiff]

def get_diff_data(Q1,Q2):
    '''
    Q1: [sow,xyz]
    Q2: [sow,xyz]
    '''
    item1 = Q1.get()
    item2 = Q2.get()
    while True:
        if int(item1[0])==int(item2[0]):
            break
        if int(item1[0]) < int(item2[0]):
            item1 = Q1.get()
        else:
            item2 = Q2.get()
    sow = item1[0]
    enuDiff= get_diff(item1[1],item2[1])
    return {"sow":sow,"diffE":enuDiff[0],"diffN":enuDiff[1],"diffU":enuDiff[2]}