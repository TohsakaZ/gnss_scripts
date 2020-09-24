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
 # current day
 my $doy = $yday + 1;   
 my $mjd = yeardoy2mjd($year, $doy);
 my $gwk=0;
 my $gwkd=0;
 ($gwk,$gwkd)= mjd2gwkd($mjd-28);
 
 my $current_dir = getcwd();
 
 for(my $ihour=0; $ihour<=2; $ihour++) {
 	 my $phour = $hour - $ihour;
 	 my $pmjd = $mjd;
 	 if($phour < 0) {
 	 	 $phour = $phour + 24;
 	 	 $pmjd= $pmjd - 1;
 	 }
 	 my ($pyear, $pdoy) = mjd2yeardoy($pmjd);
 	 my $cdoy = sprintf("%03d",$pdoy);
 	 my $chour = sprintf("%02d",$phour);
 	 
	 my $igsobs = "$current_dir/../../gnss_data/obs_hour/zip/$pyear/$cdoy/$chour/igs";
	 my $mgxobs = "$current_dir/../../gnss_data/obs_hour/zip/$pyear/$cdoy/$chour/mgex";
	 my $allnav = "$current_dir/../../gnss_data/nav_hour/zip/$pyear/$cdoy/$chour/all";
	 my $stenav = "$current_dir/../../gnss_data/nav_hour/zip/$pyear/$cdoy/$chour/site";
	 if(! -d $igsobs) {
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
	 
	 my @hour_id_basket = ("a","b","c","d","e","f","g","h","i","j","k","l","m","n","o","p","q","r","s","t","u","v","w","x");
	 my $hour_id = $hour_id_basket[$phour];
	 
 	 my $tmpdir = "$current_dir/../../software/ftpdowns/ftpserver/$pyear/$cdoy/$chour";
	 if (-d $tmpdir) {
	 	 my @allfiles=glob "$tmpdir"."/*";
	 	 foreach my $file (@allfiles) {
	 	 	
	 	 	 	my $typeid = 0;
	 	 	  ### $typeid == 11  MGEX Daily OBS   00_01H_30S_MO.crx.gz
	 	 	  ### $typeid == 12  IGS Daily OBS    0.19d.Z
	 	 	  ## MIX OBS FILES IN LONG FORMAT
	 	 		my $ext = $pyear.$cdoy.$chour."00_01H_30S_MO.crx.gz";
	 	 		if($file =~ /$ext/) {
	 	 			$typeid=11;
	 	 		}
	 	 		## OBS FILES IN SHORT FORMAT
	 	 		$ext = $cdoy.$hour_id.".".$cyr."d.Z";
	 	 		if($file =~ /$ext/) {
	 	 			$typeid=12;
	 	 		}
	 	 		
	 	 		
	 	 		### $typeid == 21  MIX/GPS/GLO/GAL/BDS/QZS/SBS/IRNSS NAV    ALL 
	 	 	  ### $typeid == 22  MIX/GPS/GLO/GAL/BDS/QZS/SBS/IRNSS NAV    SITES
	 	 	  ## MIX NAV FILES IN LONG FORMAT
	 	 		$ext = $pyear.$cdoy.$chour."00_01H_MN.rnx.gz";
	 	 		if($file =~ /$ext/) {
	 	 			$typeid=20;
	 	 		}
	 	 		## MIX NAV FILES IN SHORT FORMAT
	 	 		$ext = $cdoy.$hour_id.".".$cyr."p.Z";
	 	 		if($file =~ /$ext/) {
	 	 			$typeid=20;
	 	 		}
	 	 	  ## GPS NAV FILES IN LONG FORMAT
	 	 		$ext = $pyear.$cdoy.$chour."00_01H_GN.rnx.gz";
	 	 		if($file =~ /$ext/) {
	 	 			$typeid=20;
	 	 		}
	 	 		## GPS NAV FILES IN SHORT FORMAT
	 	 		$ext = $cdoy.$hour_id.".".$cyr."n.Z";
	 	 		if($file =~ /$ext/) {
	 	 			$typeid=20;
	 	 		}
	 	 	  ## GLO NAV FILES IN LONG FORMAT
	 	 		$ext = $pyear.$cdoy.$chour."00_01H_RN.rnx.gz";
	 	 		if($file =~ /$ext/) {
	 	 			$typeid=20;
	 	 		}
	 	 		## GLO NAV FILES IN SHORT FORMAT
	 	 		$ext = $cdoy.$hour_id.".".$cyr."g.Z";
	 	 		if($file =~ /$ext/) {
	 	 			$typeid=20;
	 	 		}
	 	 	  ## GAL NAV FILES IN LONG FORMAT
	 	 		$ext = $pyear.$cdoy.$chour."00_01H_EN.rnx.gz";
	 	 		if($file =~ /$ext/) {
	 	 			$typeid=20;
	 	 		}
	 	 		## GAL NAV FILES IN SHORT FORMAT
	 	 		$ext = $cdoy.$hour_id.".".$cyr."l.Z";
	 	 		if($file =~ /$ext/) {
	 	 			$typeid=20;
	 	 		}
	 	 		## GAL NAV FILES IN SHORT FORMAT
	 	 		$ext = $cdoy.$hour_id.".".$cyr."e.Z";
	 	 		if($file =~ /$ext/) {
	 	 			$typeid=20;
	 	 		}
	 	 	  ## BDS NAV FILES IN LONG FORMAT
	 	 		$ext = $pyear.$cdoy.$chour."00_01H_CN.rnx.gz";
	 	 		if($file =~ /$ext/) {
	 	 			$typeid=20;
	 	 		}
	 	 		## BDS NAV FILES IN SHORT FORMAT
	 	 		$ext = $cdoy.$hour_id.".".$cyr."f.Z";
	 	 		if($file =~ /$ext/) {
	 	 			$typeid=20;
	 	 		}
	 	 	  ## QZS NAV FILES IN LONG FORMAT
	 	 		$ext = $pyear.$cdoy.$chour."00_01H_JN.rnx.gz";
	 	 		if($file =~ /$ext/) {
	 	 			$typeid=20;
	 	 		}
	 	 		## QZS NAV FILES IN SHORT FORMAT
	 	 		$ext = $cdoy.$hour_id.".".$cyr."q.Z";
	 	 		if($file =~ /$ext/) {
	 	 			$typeid=20;
	 	 		}
	 	 		## SBS NAV FILES IN LONG FORMAT
	 	 		$ext = $pyear.$cdoy.$chour."00_01H_SN.rnx.gz";
	 	 		if($file =~ /$ext/) {
	 	 			$typeid=20;
	 	 		}
	 	 		## SBS NAV FILES IN SHORT FORMAT
	 	 		$ext = $cdoy.$hour_id.".".$cyr."h.Z";
	 	 		if($file =~ /$ext/) {
	 	 			$typeid=20;
	 	 		}
	 	 		## IRS NAV FILES IN LONG FORMAT
	 	 		$ext = $pyear.$cdoy.$chour."00_01H_IN.rnx.gz";
	 	 		if($file =~ /$ext/) {
	 	 			$typeid=20;
	 	 		}
	 	 		## IRS NAV FILES IN SHORT FORMAT
	 	 		$ext = $cdoy.$hour_id.".".$cyr."i.Z";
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
	 	 			system("cp $file $mgxobs/") if(! -e "$mgxobs/$file");
	 	 		}
	 	 		if($typeid == 12) {
	 	 			system("cp $file $igsobs/") if(! -e "$igsobs/$file");
	 	 		}
	 	 		if($typeid == 20) {
	 	 			if($file =~ /BRDC/ or $file =~ /brdc/ or $file =~ /brdm/) {
	 	 				system("cp $file $allnav/") if(! -e "$allnav/$file");
	 	 			}
	 	 			else {
	 	 				system("cp $file $stenav/") if(! -e "$stenav/$file");
	 	 			}
	 	 		}
	 	 }
	 }
 }