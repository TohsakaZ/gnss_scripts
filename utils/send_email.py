#!/usr/local/bin/python3
#-*- coding:utf-8 -*-

import smtplib
from email import encoders
from email.header import Header
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email.utils import parseaddr,formataddr

from .decorator import repeat_decorator

#define the smtp relative info
smtp_addr = "smtp.qq.com"
smtp_port = 25
smtp_user = "hj.zheng_gnss@qq.com"
smtp_password = "pvxwtboghignbgdb"
# destination address [list]
dest_addr= ["524836851@qq.com"]

def _format_addr(s):
    name,addr = parseaddr(s)
    return formataddr((Header(name,'utf-8').encode(),addr))

def get_overlap_result(overlapfile):
    # Get all Sats in orbfit result text
    csats = []
    indc = []
    unit_line = ""
    sat_line= ""
    indc_line = ""
    with open(overlapfile,"r") as myfile:
        for templine in myfile:
            if templine.find(" Unit weight sigma0") != -1:
                unit_line = templine
                sat_line = myfile.readline()
                indc_line = myfile.readline()
                break

    return unit_line+"\n"+sat_line+"\n"+indc_line

    unit_weight = unit_line[21:32]
    csats = sat_line.split()[2:]
    bad_sats = []
    for num in range(len(csats)):
        beg = 8 + num*4
        end = beg+4
        temp_indc = indc_line[beg:end]
        indc.append(temp_indc)
        if temp_indc=="****":
            bad_sats.append(csats[num])

    msg = ""
    


def send_pod_report(time, overlap2day_file, overlap1day_file):
    # define message text
    html_text = '<html><body> \
    <h1> Pod Overlap two day </h1> ' +\
    f'<p> {get_overlap_result(overlap2day_file)} </p>' +\
    '<h1> Pod Overlap one day </h1>' +\
    f'<p> {get_overlap_result(overlap1day_file)} </p>' +\
    '</body></html>'
    msg = MIMEMultipart()
    msg["From"] = _format_addr(f"iGMAS_Pod <{smtp_user}>")
    msg["To"] = _format_addr(f"ZhengHJ <{dest_addr[0]}>")
    msg["Subject"] = Header(f"Daily Pod Report:{time.year} {time.month} {time.day} doy {time.doy:03}", 'utf-8').encode()
    msg.attach(MIMEText(html_text,"html","utf-8"))

    server = smtplib.SMTP(smtp_addr, 25)
    #server.set_debuglevel(1)
    server.login(smtp_user,smtp_password)
    server.sendmail(smtp_user,dest_addr,msg.as_string())



@repeat_decorator(num=3)
def send_upd_report(time, upd_png_wl,upd_png_nl):
    # define message text
    html_text = '<html><body>\
    <h1>WL</h1>' 
    for i in range(len(upd_png_wl)):
        html_text+=f'<p><img src="cid:{i}"></p>'
    html_text+= '<h1>NL</h1>'
    for i in range(len(upd_png_nl)):
        html_text+=f'<p><img src="cid:{len(upd_png_wl)+i}"></p>'
    html_text+=  '</body></html>'
    msg = MIMEMultipart()
    msg["From"] = _format_addr(f"iGMAS_UPD <{smtp_user}>")
    msg["To"] = _format_addr(f"ZhengHJ <{dest_addr[0]}>")
    msg.attach(MIMEText(html_text,"html","utf-8"))
    upd_png = []
    upd_png.extend(upd_png_wl)
    upd_png.extend(upd_png_nl)
    for i in range(len(upd_png)):
        with open(upd_png[i], 'rb') as mypng:
            mime = MIMEBase("image", "png", filename=upd_png[i])
            mime.add_header("Content-Disposition", "attatchment", filename=upd_png[i])
            mime.add_header("Content-ID", f"<{i}>")
            mime.add_header("X-Attatchment-Id",str(i))
            mime.set_payload(mypng.read())
            encoders.encode_base64(mime)    
            msg.attach(mime)

    msg["Subject"] = Header(f"Daily UPD Report:{time.year} {time.month} {time.day} doy {time.doy:03}", 'utf-8').encode()

    # send email
    server = smtplib.SMTP(smtp_addr, 25)
    #server.set_debuglevel(1)
    server.login(smtp_user,smtp_password)

    upd_dest_addr = dest_addr.copy()
    #HXJ
    #upd_dest_addr.append("278785020@qq.com")
    #Yuanyongqiang
    #upd_dest_addr.append("1269644775@qq.com")
    server.sendmail(smtp_user,upd_dest_addr,msg.as_string())

def send_error_email(error_msg):
    # define message text
    msg = MIMEText(error_msg,'plain','utf-8')
    msg["From"] = _format_addr(f"iGMAS_Prodcut <{smtp_user}>")
    msg["To"] = _format_addr(f"ZhengHJ <{dest_addr[0]}>")
    msg["Subject"] = Header("ERROR!! CHECK THE PROBLEM!!", 'utf-8').encode()

    server = smtplib.SMTP(smtp_addr, 25)
    #server.set_debuglevel(1)
    server.login(smtp_user,smtp_password)
    server.sendmail(smtp_user,dest_addr,msg.as_string())



def send_test():
    # define message text
    html_text = '<html><body><h1>Hello</h1>' + '<p>send by <a href="http://www.python.org">Python</a>...</p>'+'<p><img src="cid:0"></p>' +'</body></html>'
    msg = MIMEText("hello! world!",'plain','utf-8')
    msg = MIMEText(html_text,"html",'utf-8')
    msg = MIMEMultipart()
    msg["From"] = _format_addr(f"iGMAS_Pod <{smtp_user}>")
    msg["To"] = _format_addr(f"ZhengHJ <{dest_addr[0]}>")
    msg.attach(MIMEText(html_text,"html","utf-8"))
    with open("/Users/zhenghj/Desktop/Code/GNSS-Draw/wl_UPD_19_day_G.png", 'rb') as mypng:
        mime = MIMEBase("image", "png", filename="test.png")
        mime.add_header("Content-Disposition", "attatchment", filename="test.png")
        mime.add_header("Content-ID", "<0>")
        mime.add_header("X-Attatchment-Id","0")
        mime.set_payload(mypng.read())
        encoders.encode_base64(mime)    
        msg.attach(mime)

    msg["Subject"] = Header("Daily Pod Report:2019 8 11 doy 213", 'utf-8').encode()


    server = smtplib.SMTP(smtp_addr, 25)
    server.set_debuglevel(1)
    server.login(smtp_user,smtp_password)
    server.sendmail(smtp_user,dest_addr,msg.as_string())


if __name__ == "__main__":
    send_test() 
