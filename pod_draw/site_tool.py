from site_map import read_site_loc_ppp
import cartopy.crs as ccrs
from cartopy.mpl.ticker import LongitudeFormatter, LatitudeFormatter
from gnss_time import gnss_time
import obs_statistic
import utils



#site_list= utils.read_sitelist("/home/zhenghongjie/work/pod_sysdata/site_list_srif_merge_90_snx")
def obs_func(site,t):
	return f"/home/zhenghongjie/work/gnss_data/obs/{t.str_year()}/{t.str_doy()}/{site.lower()}{t.str_doy()}0.{t.str_yr()}o"

#sys_sitelist= obs_statistic.get_sys_site_list(site_list,gnss_time(2021,211),obs_func)
#print(len(site_list))
#for k,v in sys_sitelist.items():
#	print(k,len(v))
#	utils.write_sitelist(v,f"site_list_{k}")


for doy in range(210,225):
	for site_num in [90]:
		site_list= utils.read_sitelist(f"/home/zhenghongjie/work/pod_sysdata/site_list_srif_merge_{site_num}_snx")
		print(len(site_list))
		sys_sitelist= obs_statistic.get_sys_site_list(site_list,gnss_time(2021,doy),obs_func)
		for k,v in sys_sitelist.items():
			print(k,len(v))