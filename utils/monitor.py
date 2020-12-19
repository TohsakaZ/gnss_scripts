#-*- coding-f:utf-8 -*-

import os
import math
import logging
import linecache
from fnmatch import fnmatchcase as match

logger = logging.getLogger("main.monitor")

def get_sites_info(obsDir,xmlFile,ambFile):
    '''
    1. number of obs stations
    2. observation integrity
    3. stations of GPS/BDS/GAL/GLO respectively
    4. coordinate neu & blh
    '''
    allSite = 151
    infoSite = {
        'realSite': 0,
        'obsInt': 0,
        'fixSite': 0,
        'GPS': 0,
        'BDS': 0,
        'Galileo': 0,
        'GLONASS': 0
    }
    coorSite = {
        'sta': [],
        'coor_x': [],
        'coor_y': [],
        'coor_z': [],
        'coor_b': [],
        'coor_l': [],
        'coor_h': []
    }
    if not os.path.exists(obsDir):
        logger.error(f'No {obsDir}!')
    else:
        obsFile = [f for f in os.listdir(obsDir) if match(os.path.splitext(f)[1],'.[0-9][0-9]o')]
        infoSite['realSite'] = len(obsFile)
        infoSite['obsInt'] = int(infoSite['realSite']*100/allSite)
        tmpFile = obsDir + '/info'
        for f in obsFile:
            os.system(f'head -30 {obsDir}/{f} > {tmpFile}')
            with open(tmpFile) as f:
                lines = f.readlines()
                for line in lines:
                    if 'SYS / # / OBS TYPES' in line:
                        if 'C' in line[0]:
                            infoSite['BDS'] = infoSite['BDS'] + 1
                        if 'G' in line[0]:
                            infoSite['GPS'] = infoSite['GPS'] + 1
                        if 'E' in line[0]:
                            infoSite['Galileo'] = infoSite['Galileo'] + 1
                        if 'R' in line[0]:
                            infoSite['GLONASS'] = infoSite['GLONASS'] + 1
        os.remove(tmpFile)
    
    if not os.path.exists(xmlFile):
        logger.error(f'No {xmlFile}!')
    else:
        with open(xmlFile) as f:
            lines = f.readlines()
            for i,line in enumerate(lines):
                if '<receiver>' in line:
                    beg = i + 1
                if '</receiver>' in line:
                    end = i
        for i in range(beg,end):
            coorSite['sta'].append(lines[i].strip()[9:13])
            coorSite['coor_x'].append((lines[i].strip()[18:34]).strip())
            coorSite['coor_y'].append((lines[i].strip()[39:55]).strip())
            coorSite['coor_z'].append((lines[i].strip()[60:76]).strip())
        for i in range(len(coorSite['sta'])):
            b, l, h = enu2blh(coorSite['coor_x'][i],coorSite['coor_y'][i],coorSite['coor_z'][i])
            coorSite['coor_b'].append(b)
            coorSite['coor_l'].append(l)
            coorSite['coor_h'].append(h)
    
    if not os.path.exists(ambFile):
        logger.error(f'No {ambFile}!')
    else:
        with open(ambFile) as f:
            lines = f.readlines()
            for i in range(15):
                if '%Stations' in lines[i]:
                    infoSite['fixSite'] = line.strip()[-3:]

    return infoSite,coorSite

def get_sats_info(icsFile):
    '''
    usage: get al sites from ics file after lsq 1st
    1. all satellites
    2. removed satellites
    '''
    allSat = {
        'GPS': ['G01','G02','G03','G05','G06','G07','G08','G09','G10','G11','G12','G13','G14','G15','G16','G17','G18','G19','G20','G21','G22','G23','G24','G25','G26','G27','G28','G29','G30','G31','G32'],
        'BDS': ['C06','C07','C08','C09','C10','C11','C12','C13','C14','C16','C19','C20','C21','C22','C23','C24','C25','C26','C27','C28','C29','C30','C32','C33','C34','C35','C36','C37'],
        'GLONASS': ['R01','R02','R03','R04','R05','R06','R07','R08','R09','R10','R11','R12','R13','R14','R15','R16','R17','R18','R19','R20','R21','R22','R23', 'R24'],
        'Galileo': ['E01','E02','E03','E04','E05','E07','E08','E09','E11','E12','E13','E14','E15','E18','E19','E20','E21','E22','E24','E25','E26','E27','E30','E31','E33','E36']
        }
    realSat = {
        'len':0,
        'GPS': [],
        'BDS': [],
        'Galileo': [],
        'GLONASS': []
    }
    rmSat = {
        'GPS': [],
        'BDS': [],
        'Galileo': [],
        'GLONASS': []
    }
    if not os.path.exists(icsFile):
        logger.error(f'No {icsFile}!')
    else:
        with open(icsFile) as f:
            lines = f.readlines()
            for line in lines:
                if '%Satellite' in line:
                    satCount = line.strip()[-3:]
                if '%PRN' in line:
                    beg = line.strip().index('=') + 1
                    end = line.strip().index('+') - 1
                    count = int((end - beg)/4)
                    for i in range(count):
                        if 'C' in line.strip()[11+4*i:14+4*i]:
                            realSat['BDS'].append(line.strip()[11+4*i:14+4*i])
                        if 'G' in line.strip()[11+4*i:14+4*i]:
                            realSat['GPS'].append(line.strip()[11+4*i:14+4*i])
                        if 'E' in line.strip()[11+4*i:14+4*i]:
                            realSat['Galileo'].append(line.strip()[11+4*i:14+4*i])
                        if 'R' in line.strip()[11+4*i:14+4*i]:
                            realSat['GLONASS'].append(line.strip()[11+4*i:14+4*i])
            realSat['len'] = len(realSat['BDS']) + len(realSat['GPS']) + len(realSat['GLONASS']) + len(realSat['GLONASS'])
            rmSat['GPS'] = get_rmsat(allSat['GPS'],realSat['GPS'])
            rmSat['BDS'] = get_rmsat(allSat['BDS'],realSat['BDS'])
            rmSat['Galileo'] = get_rmsat(allSat['Galileo'],realSat['Galileo'])
            rmSat['GLONASS'] = get_rmsat(allSat['GLONASS'],realSat['GLONASS'])

    return realSat,rmSat

def get_rmsat(allSat,realSat):
    '''
    allSat  : is a list
    realSat : is a list
    '''
    rmsat = []
    if len(realSat) != len(allSat):
        for s in allSat:
            if not s in realSat:
                rmsat.append(s)
    return rmsat

def monitor_main(year,doy,icsFile,obsDir,xmlFile,ambFile,outDir):
    if not os.path.exists(outDir):
        os.makedirs(outDir)
    outFile = f'{outDir}/statistic_{year:04}{doy:03}'
    
    realSat,rmSat = get_sats_info(icsFile)
    infoSite,coorSite = get_sites_info(obsDir,xmlFile,ambFile)

    f = open(outFile,'w+')
    f.write(f"Observation integrity: {infoSite['obsInt']} %\n")
    f.write(f"Number of GNSS satellites: {realSat['len']}\n")
    str_GPS = f" GPS: {len(realSat['GPS'])}   "
    for s in realSat['GPS']:
        str_GPS = str_GPS + s + ' '
    str_GLO = f" GLO: {len(realSat['GLONASS'])}   "
    for s in realSat['GLONASS']:
        str_GLO = str_GLO + s + ' '
    str_GAL = f" GAL: {len(realSat['Galileo'])}   "
    for s in realSat['Galileo']:
        str_GAL = str_GAL + s + ' '
    str_BDS = f" BDS: {len(realSat['BDS'])}   "
    for s in realSat['BDS']:
        str_BDS = str_BDS + s + ' '
    f.write(f"{str_GPS}\n")
    f.write(f"{str_GLO}\n")
    f.write(f"{str_GAL}\n")
    f.write(f"{str_BDS}\n")
    str_rm = 'Excluded satellite(s): '
    for s in rmSat['GPS']:
        str_rm = str_rm + s + ' '
    for s in rmSat['GLONASS']:
        str_rm = str_rm + s + ' '
    for s in rmSat['Galileo']:
        str_rm = str_rm + s + ' '
    for s in rmSat['BDS']:
        str_rm = str_rm + s + ' '  
    f.write(f"{str_rm}\n")
    f.write(f"Number of ground stations: {infoSite['realSite']}\n")
    f.write(f" GPS sites: {infoSite['GPS']}\n")
    f.write(f" GLO sites: {infoSite['GLONASS']}\n")
    f.write(f" GAL sites: {infoSite['Galileo']}\n")
    f.write(f" BDS sites: {infoSite['BDS']}\n")
    f.write(f"Fixed stations: {infoSite['fixSite']}\n")
    f.write(f"Reference Clock: Satellite G08\n")
    f.write('\n')
    for i in range(len(coorSite['sta'])):
        X = float('%.4f' % float(coorSite['coor_x'][i]))
        Y = float('%.4f' % float(coorSite['coor_y'][i]))
        Z = float('%.4f' % float(coorSite['coor_z'][i]))
        B = float('%.10f' % coorSite['coor_b'][i])
        L = float('%.10f' % coorSite['coor_l'][i])
        H = float('%.4f' % coorSite['coor_h'][i])
        item1='%13s %13s %13s' % (str(X),str(Y),str(Z))
        item2 = '%14s %14s %11s' % (str(B),str(L),str(H))
        f.write(f"{coorSite['sta'][i]} GCER  SNX  {item1} 10 {item2}\n")
    f.close()
        
def enu2blh(X,Y,Z):
    '''
    e,n,u: coordinate of station
    roughly computation
    '''
    X = float(X)
    Y = float(Y)
    Z = float(Z)
    a = 6378137.0
    b = 6356752.3142
    N = 0
    e_2 = (a*a-b*b)/(a*a)
    e1_2 = (a*a-b*b)/(b*b)
    theta = math.atan(Z*a/(math.sqrt(X*X+Y*Y)*b))

    L = math.atan(abs(Y/X))
    if Y > 0 and X > 0:
        pass
    elif Y > 0 and X < 0:
        L = math.pi - L
    elif Y < 0 and X > 0:
        L = 2*math.pi-L
    elif Y < 0 and X < 0:
        L = math.pi + L
    B = 0
    B0 = math.atan(Z/math.sqrt(X*X+Y*Y))
    while abs(B-B0) > 0.000001:
        N = a/math.sqrt(1-e_2*math.sin(B0)*math.sin(B0))
        H = Z/math.sin(B0)-N*(1-e_2)
        B = math.atan(Z*(N+H)/(math.sqrt(X*X+Y*Y)*(N*(1-e_2)+H)))
        B0 = B
    
    N = a/math.sqrt(1-e_2*math.sin(B)*math.sin(B))
    H = Z/math.sin(B) - N*(1-e_2)
    B = B * 57.29578
    L = L * 57.29578
    return B,L,H

if __name__ == "__main__":
    '''example'''
    year = 2020
    doy = 301
    icsFile = '/home/iGMAS/project/POD/2020311/backup/ics_1'
    obsDir = '/home/iGMAS/gnss_data/obs/2020/311'
    xmlFile = '/home/iGMAS/project/POD/2020311/pce.xml'
    ambFile = '/home/iGMAS/project/POD/2020311/ambcon_2020311'
    outDir = '/home/iGMAS/project/POD/2020311/backup'
    monitor_main(2020,303,icsFile,obsDir,xmlFile,ambFile,outDir)