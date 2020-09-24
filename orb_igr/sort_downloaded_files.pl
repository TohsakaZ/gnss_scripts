#!/home/software/perl-5.24.0/bin/perl
## 
#  Usage   : sort downloaded files
#  Created : Yuan Yongqiang 2019/04/26

 use strict;
 use warnings;
 use Net::FTP;
 use Getopt::Long;
 use File::Copy;
 use File::Path qw( make_path );
 use FTP_igs;
 use Libcom;
 use Data::Dumper;
 use File::Basename;
 use Class::Struct;
 use Time;
 use Cwd;
 
 ## GET UTC TIME
 my ($sec,$min,$hour,$day,$mon,$year0,$wday,$yday,$isdst) = gmtime(); 
 
 ## For output
 printf("SEC  = $sec\n");
 printf("MIN  = $min\n");
 printf("HOUR = $hour\n");
 printf("DAY  = $day\n");
 printf("MON  = $mon\n");
 printf("YEAR0= $year0\n");
 printf("WDAY = $wday\n");
 printf("YDAY = $yday\n");
 
 my $year = $year0 + 1900;
 my $cyr = substr($year,2,2);
 # previous day
 my $doy = $yday + 1 - 1;   
 my $cdoy = sprintf("%03d",$doy);
 my $mjd = yeardoy2mjd($year, $doy);
 my $gwk=0;
 my $gwkd=0;
 ($gwk,$gwkd)= mjd2gwkd($mjd-28);
 
 my $current_dir = getcwd();
 my $tmpdir = "/home/zhenghongjie/iGMAS/software/ftpdowns/ftpserver/$year/$cdoy";
 my $igsobs = "/home/zhenghongjie/iGMAS/gnss_data/obs_daily/zip/$year/$cdoy/igs";
 my $mgxobs = "/home/zhenghongjie/iGMAS/gnss_data/obs_daily/zip/$year/$cdoy/mgex";
 my $allnav = "/home/zhenghongjie/iGMAS/gnss_data/nav_daily/zip/$year/$cdoy/all";
 my $stenav = "/home/zhenghongjie/iGMAS/gnss_data/nav_daily/zip/$year/$cdoy/site";
 if(! -d $igsobs) {
	 	print $igsobs;
 		system("mkdir -p $igsobs");
 }
 if(! -d $mgxobs) {
 		system("mkdir -p $mgxobs");
 }
 if(! -d $allnav) {
 		system("mkdir -p $allnav");
 }
 if(! -d $stenav) {
 		system("mkdir -p $stenav");
 }
 
 if (-d $tmpdir) {
 	 my @allfiles=glob "$tmpdir"."/*";
 	 foreach my $file (@allfiles) {
 	 	  
 	 	  my $typeid = 0;
 	 	  
 	 	  ### $typeid == 11  MGEX Daily OBS   0000_01D_30S_MO.crx.gz
 	 	  ### $typeid == 12  IGS Daily OBS    0.19d.Z
 	 	  ## MIX OBS FILES IN LONG FORMAT
 	 		my $ext = $year.$cdoy."0000_01D_30S_MO.crx.gz";
 	 		if($file =~ /$ext/) {
 	 			$typeid=11;
 	 		}
 	 		## OBS FILES IN SHORT FORMAT
 	 		$ext = $cdoy."0.".$cyr."d.Z";
 	 		if($file =~ /$ext/) {
 	 			$typeid=12;
 	 		}
 	 		
 	 		
 	 		### $typeid == 21  MIX/GPS/GLO/GAL/BDS/QZS/SBS/IRNSS NAV    ALL 
 	 	  ### $typeid == 22  MIX/GPS/GLO/GAL/BDS/QZS/SBS/IRNSS NAV    SITES
 	 	  ## MIX NAV FILES IN LONG FORMAT
 	 		$ext = $year.$cdoy."0000_01D_MN.rnx.gz";
 	 		if($file =~ /$ext/) {
 	 			$typeid=20;
 	 		}
 	 		## MIX NAV FILES IN SHORT FORMAT
 	 		$ext = $cdoy."0.".$cyr."p.Z";
 	 		if($file =~ /$ext/) {
 	 			$typeid=20;
 	 		}
 	 	  ## GPS NAV FILES IN LONG FORMAT
 	 		$ext = $year.$cdoy."0000_01D_GN.rnx.gz";
 	 		if($file =~ /$ext/) {
 	 			$typeid=20;
 	 		}
 	 		## GPS NAV FILES IN SHORT FORMAT
 	 		$ext = $cdoy."0.".$cyr."n.Z";
 	 		if($file =~ /$ext/) {
 	 			$typeid=20;
 	 		}
 	 	  ## GLO NAV FILES IN LONG FORMAT
 	 		$ext = $year.$cdoy."0000_01D_RN.rnx.gz";
 	 		if($file =~ /$ext/) {
 	 			$typeid=20;
 	 		}
 	 		## GLO NAV FILES IN SHORT FORMAT
 	 		$ext = $cdoy."0.".$cyr."g.Z";
 	 		if($file =~ /$ext/) {
 	 			$typeid=20;
 	 		}
 	 	  ## GAL NAV FILES IN LONG FORMAT
 	 		$ext = $year.$cdoy."0000_01D_EN.rnx.gz";
 	 		if($file =~ /$ext/) {
 	 			$typeid=20;
 	 		}
 	 		## GAL NAV FILES IN SHORT FORMAT
 	 		$ext = $cdoy."0.".$cyr."l.Z";
 	 		if($file =~ /$ext/) {
 	 			$typeid=20;
 	 		}
 	 		## GAL NAV FILES IN SHORT FORMAT
 	 		$ext = $cdoy."0.".$cyr."e.Z";
 	 		if($file =~ /$ext/) {
 	 			$typeid=20;
 	 		}
 	 	  ## BDS NAV FILES IN LONG FORMAT
 	 		$ext = $year.$cdoy."0000_01D_CN.rnx.gz";
 	 		if($file =~ /$ext/) {
 	 			$typeid=20;
 	 		}
 	 		## BDS NAV FILES IN SHORT FORMAT
 	 		$ext = $cdoy."0.".$cyr."f.Z";
 	 		if($file =~ /$ext/) {
 	 			$typeid=20;
 	 		}
 	 	  ## QZS NAV FILES IN LONG FORMAT
 	 		$ext = $year.$cdoy."0000_01D_JN.rnx.gz";
 	 		if($file =~ /$ext/) {
 	 			$typeid=20;
 	 		}
 	 		## QZS NAV FILES IN SHORT FORMAT
 	 		$ext = $cdoy."0.".$cyr."q.Z";
 	 		if($file =~ /$ext/) {
 	 			$typeid=20;
 	 		}
 	 		## SBS NAV FILES IN LONG FORMAT
 	 		$ext = $year.$cdoy."0000_01D_SN.rnx.gz";
 	 		if($file =~ /$ext/) {
 	 			$typeid=20;
 	 		}
 	 		## SBS NAV FILES IN SHORT FORMAT
 	 		$ext = $cdoy."0.".$cyr."h.Z";
 	 		if($file =~ /$ext/) {
 	 			$typeid=20;
 	 		}
 	 		## IRS NAV FILES IN LONG FORMAT
 	 		$ext = $year.$cdoy."0000_01D_IN.rnx.gz";
 	 		if($file =~ /$ext/) {
 	 			$typeid=20;
 	 		}
 	 		## IRS NAV FILES IN SHORT FORMAT
 	 		$ext = $cdoy."0.".$cyr."i.Z";
 	 		if($file =~ /$ext/) {
 	 			$typeid=20;
 	 		}
 	 		
 	 		
 	 		### $typeid == 0  SUMMARY DATA   .crx.sum.gz
 	 	  ### $typeid == 0  SUMMARY DATA   .19s.Z
 	 		## OBS SUMMARY FILES IN LONG FORMAT
 	 		$ext = ".crx.sum.gz";
 	 		if($file =~ /$ext/) {
 	 			$typeid=0;
 	 		}
 	 		$ext = ".19s.Z";
 	 		if($file =~ /$ext/) {
 	 			$typeid=0;
 	 		}
 	 		### $typeid == 0  METEOROLOGICAL DATA   _MM.rnx.gz
 	 	  ### $typeid == 0  METEOROLOGICAL DATA   .19m.Z
 	 		## METEOROLOGICAL DATA
 	 		$ext = "_MM.rnx.gz";
 	 		if($file =~ /$ext/) {
 	 			$typeid=0;
 	 		}
 	 		$ext = ".19m.Z";
 	 		if($file =~ /$ext/) {
 	 			$typeid=0;
 	 		}
 	 		
 	 		
 	 		if($typeid == 11) {
 	 			system("mv $file $mgxobs/");
 	 		}
 	 		if($typeid == 12) {
 	 			system("mv $file $igsobs/");
 	 		}
 	 		if($typeid == 20) {
 	 			if($file =~ /BRDC/ or $file =~ /brdc/ or $file =~ /brdm/) {
 	 				system("mv $file $allnav/");
 	 			}
 	 			else {
 	 				system("mv $file $stenav/");
 	 			}
 	 		}
 	 }
 }
 
 ## REmove ???????
#$tmpdir = "$current_dir/../ftpdowns/ftpserver/$year";
#system("rm -r $tmpdir");
 
