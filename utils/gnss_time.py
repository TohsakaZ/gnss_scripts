#-*- coding:utf-8 -*-
import time
import math
import unittest
import copy


monthdays = [0, 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def leapyear(year):
    if (year % 4 == 0):
        return 1
    if (year % 400 == 0):
        return 1
    if (year % 100 == 0):
        return 0
    return 0


def doy2ymd(year, doy):
    day = doy
    mon = 0
    for i in range(13):
        monthday = monthdays[i]
        if (i == 2 and leapyear(year) == 1):
            monthday += 1
        if day > monthday:
            day -= monthday
        else:
            mon = i
            break

    return year,mon,day


def ymd2doy(year, mon, day):
    doy = day
    for i in range(1, mon):
        doy += monthdays[i]
    if (mon > 2):
        doy += leapyear(year)
    return year,doy


def ymd2mjd(year, mon, day):
    mjd = 0.0
    if (mon <= 2):
        mon += 12
        year -= 1
    mjd = 365.25 * year - 365.25 * year % 1.0 - 679006.0
    mjd += math.floor(30.6001 * (mon + 1)) + 2.0 - math.floor(
        year / 100.0) + math.floor(year / 400) + day
    return mjd


def ydoy2mjd(year, doy):
    year, month, day = doy2ymd(year, doy)
    return ymd2mjd(year, month, day)


def ymd2gpsweek(year, mon, day):

    mjd = 0.0
    if (mon <= 2):
        mon += 12
        year -= 1
    mjd = 365.25 * year - 365.25 * year % 1.0 - 679006.0
    mjd += math.floor(30.6001 * (mon + 1)) + 2.0 - math.floor(
        year / 100.0) + math.floor(year / 400) + day
    week = int((mjd - 44244.0) / 7.0)
    day = math.floor(mjd - 44244.0 - week * 7.0)
    return week, day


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

def mjd2ydoy(mjd):
    year,month,day = mjd2ymd(mjd)
    return ymd2doy(year,month,day)


def mjd2gpsweek(mjd):
    week = int((mjd - 44244.0) / 7.0)
    day = math.floor(mjd - 44244.0 - week * 7.0)
    return week, day


class gnss_time:
    def __init__(self, *args):
        try:
            args = [int(num) for num in args]
        except Exception as e:
            raise ValueError("gnss time input arugments must represent number")
        self.mjd = 0
        if len(args) == 0:
            gmt = time.gmtime()
        elif len(args) == 1:
            self.mjd = float(args[0])
            self.mjd = ydoy2mjd(gmt.tm_year, gmt.tm_yday)
        elif len(args) == 2:
            self.mjd = ydoy2mjd(args[0], args[1])
        elif len(args) == 3:
            self.mjd = ymd2mjd(args[0], args[1], args[2])
        else:
            raise ValueError("gnss_time must be empty[now] or ydoy or ymd!!")

        #defalut hour=0 TODO:set input args about hour
        self.hour = 0

    def __eq__(self, other):
        return self.mjd == other.mjd
    
    def __lt__(self, other):
        return self.mjd < other.mjd

    def __le__(self, other):
        return self.mjd <= other.mjd

    def __add__(self,days):
        other = copy.copy(self) 
        other.add(days)
        return other

    def __sub__(self, days):
        other = copy.copy(self)
        other.add(-days)
        return other

    def add(self,days):
        self.mjd += days

    def set_hour(self,hour):
        self.hour = int(hour)

    def year(self):
        return mjd2ymd(self.mjd)[0]

    def month(self):
        return mjd2ymd(self.mjd)[1]

    def day(self):
        return mjd2ymd(self.mjd)[2]

    def gwk(self):
        return mjd2gpsweek(self.mjd)[0]

    def gwkd(self):
        return mjd2gpsweek(self.mjd)[1]

    def doy(self):
        return mjd2ydoy(self.mjd)[1]

    def str_yr(self):
        return self.str_year()[-2:]

    def str_year(self):
        return f"{self.year():04}"

    def str_month(self):
        return f"{self.month():02}"

    def str_day(self):
        return f"{self.day():02}"

    def str_hour(self):
        return f"{self.hour:02}"

    def str_doy(self):
        return f"{self.doy():03}"

    def str_yeardoy(self):
        return f"{self.str_year()}{self.str_doy()}"

    def str_ymd(self):
        return f"{self.str_year()}-{self.str_month()}-{self.str_day()}"

class utc_time(gnss_time):
    def __init__(self,year,doy,hour): 
        self.inp_hour = hour
        super().__init__(year,doy)

    def sub(self):
        other = copy.copy(self)
        other.hour_sub()
        if int(self.inp_hour) == 0:
            other.add(-1)
        return other

    def hour(self):
        return self.inp_hour
    
    def str_hour(self):
        return f"{self.inp_hour:02}"
    
    def even_hour(self):
        hour = int(self.inp_hour/2)*2
        return hour
    
    def odd_hour(self):
        if self.inp_hour%2 == 1:
            odd_hour = self.inp_hour
        elif self.inp_hour == 0:
            odd_hour = 23
        else:
            odd_hour = self.inp_hour - 1
        return odd_hour
    
    def hour_sub(self):    
        '''only for subtract 1 hour'''
        if int(self.inp_hour) == 0:
            self.inp_hour = 23 
        else:
            self.inp_hour = self.inp_hour - 1

    def hour_add(self):
        '''only for add 1 hour'''
        if self.inp_hour == 23:
            self.inp_hour = 0 
        else:
            self.inp_hour = self.inp_hour + 1

    def str_yeardoyhour(self):
        return f"{self.str_year()}{self.str_doy()}{self.inp_hour:02}"

    def str_ymdh(self):
        return f"{self.str_year()}-{self.str_month()}-{self.str_day()}-{self.inp_hour:02}"
        
class TestGnssTimeMethod(unittest.TestCase):

    def test_mjd_ydoy(self):
        for year in range(1990,2050):
            for doy in range(1,366):
                t = gnss_time(year,doy)
                self.assertEqual(year,t.year())
                self.assertEqual(doy,t.doy())

    def test_mjd_ymd(self):
        for year in range(1990,2050):
            for month in range(1,13):
                for day in range(1,monthdays[month]+1):
                    t = gnss_time(year,month,day)
                    self.assertEqual((year,month,day),(t.year(),t.month(),t.day()))
                    #self.assertEqual(year,t.year())
                    #self.assertEqual(month,t.month())
                    #self.assertEqual(day,t.day())

    def test_str_ymd(self):
        for year in range(1990,2050):
            for doy in range(1,366):
                t = gnss_time(year,doy)
                self.assertEqual(f"{year:04}{doy:03}",t.str_yeardoy())
                self.assertEqual(f"{str(year)[-2:]}",t.str_yr())

    def test_add_one_month(self):
        for year in range(1990,2050):
            for month in range(1,13):
                t1 = gnss_time(year,month,15)
                t2 = t1
                t1.add(30)
                if month == 12:
                    self.assertEqual(year+1,t1.year())
                    self.assertEqual(1,t1.month())
                else:
                    self.assertEqual(month+1,t1.month())

                t2 = gnss_time(year,month,15)
                t2.add(-30)
                if month == 1:
                    self.assertEqual(year-1,t2.year())
                    self.assertEqual(12,t2.month())
                else:
                    self.assertEqual(month-1,t2.month())

                
                

def debug_test():
    t =gnss_time(1990,1,15)
    t.add(-30)
    print(t.year())
    print(t.month())


if __name__ == "__main__":
    #debug_test()
    unittest.main()