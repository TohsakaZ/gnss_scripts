#-*- coding:utf-8 -*-


def convert_ifcb(filename):
    line_list=[]
    with open(filename) as myfile:
        for line in myfile:
            if len(line.split()) == 4:
                line = line[:16]+" 0.000"+line[22:]
            line_list.append(line)
    with open("ifcb_zero","w") as myfile:
        myfile.writelines(line_list)


if __name__ == "__main__":
    convert_ifcb("../ifcb_2021001_GCE")
                