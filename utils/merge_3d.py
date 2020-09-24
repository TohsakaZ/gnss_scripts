#-*- coding-f:utf-8 -*-


import os
import logging
import threading

from .file_operation import read_sitelist,removefile
from .run import run


logger = logging.getLogger("merge_3d")


#def merge_3d_obs(beg_time,site_list,obs_dir,3dobs_dir,prn="G01-32,E01-36,J01-07,C01-37,R01-26"):
def merge_3d_obs(beg_time,site_list,obs_dir,obs_3d_dir,prn="G01-32,E01-36,J01-07,C01-37,R01-26"):
    """
    usage: used to merge 3 days obs file 
    return :site_list
    """

    t = beg_time
    dir1 = obs_dir+f"/{t.year}/{t.doy:03}"
    dir2 = obs_dir+f"/{t.year}/{t.doy+1:03}"
    dir3 = obs_dir+f"/{t.year}/{t.doy+2:03}"

    output_3d = obs_3d_dir+f"/{t.year}/{t.doy:03}"
    if not os.path.exists(output_3d):
        os.makedirs(output_3d)


    sites = read_sitelist(site_list)
    new_site_list = []
    for site in sites:
        site_name = site.lower()
        logger.debug(site_name)

        files =[ ]
        files.append( f"{dir1}/{site_name}{t.doy:03}0.{t.yr:02}o")
        files.append(f"{dir2}/{site_name}{t.doy+1:03}0.{t.yr:02}o")
        files.append(f"{dir3}/{site_name}{t.doy+2:03}0.{t.yr:02}o")

        files = [ f for f in files if os.path.exists(f)]
        file_input = " ".join(files)
        file_output = f"{output_3d}/{site_name}{t.doy:03}0.{t.yr:02}o"
        if os.path.exists(file_output):
            continue
        
        if len(files)>1:
            cmd_merge = f"/home/software/GNSS_software/bin/gfzrnx -vo 3 -finp {file_input} -fout {file_output} -f -q -prn {prn}"
            try:
                run(cmd_merge,ipnode="ipnode03")
            except RuntimeError:
                logger.error(f"merge 3d obs of {site_name} site fail!")
                removefile(file_output)
                continue
            new_site_list.append(site_name)

    return 


def merge_3d_nav(src_dir,brdmfiles,outputfile):
    """
    src_dir:merge file source file path
    brdmfiles:brdm files list
    outputfile: final ouput file name
    """
    merge_cmd = "cat "
    # try merge 3d all sites nav file 
    for navfile in brdmfiles:
        if not os.path.exists(src_dir+"/"+navfile):
            logger.error(navfile+" is not exist in "+ src_dir)
            break
        merge_cmd += f" {src_dir}/{navfile}"
    else:
        logger.debug("begin merge brdm sites file")
        run(merge_cmd,src_dir+"/"+outputfile)
        return True

    return False

