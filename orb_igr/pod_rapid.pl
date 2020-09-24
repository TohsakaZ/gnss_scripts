#!/home/software/perl-5.24.0/bin/perl
## 
#  Usage   : Rapid POD Processing
#  Created : Yuan Yongqiang 2019/04/27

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
 
 chdir("/home/yuanyongqiang/projects/orb_igr/scripts");
 
 ## GET UTC TIME
 my ($sec,$min,$hour,$day,$mon,$year0,$wday,$yday,$isdst) = gmtime(); 
 
 ## Get Current Directory
# my $current_dir = getcwd();
# 
# my $ftpdir = "$current_dir/../ftpdowns/bin";
# print "Entering Directory: $ftpdir\n";
# chdir($ftpdir);
# print "Current Directory: $ftpdir\n";
# print "Running: FtpDaily\n";
# system("./FtpDaily");
# print "Normal End: FtpDaily\n";
# 
# print "Entering Directory: $current_dir\n";
# chdir($current_dir);
# print "Current Directory: $current_dir\n";
# print "Running: sort_downloaded_files.pl\n";
# system("perl ./sort_downloaded_files.pl");
# print "Normal End: sort_downloaded_files.pl\n";
# 
# print "Running: download_others.pl\n";
# system("perl ./download_others.pl");
# print "Normal End: download_others.pl\n";
# 
# print "Running: update_eop.pl\n";
# #system("perl ./update_eop.pl");
# print "Normal End: update_eop.pl\n";
 
##  for test 
 my $current_dir = getcwd();
 chdir($current_dir);
##  for test
 
 my $zipobs  = "/home/yuanyongqiang/projects/orb_igr/obs/zip";
 my $mixobs  = "/home/yuanyongqiang/projects/orb_igr/obs/mix/daily";
 my $merged  = "/home/yuanyongqiang/projects/orb_igr/obs/mix/3d";
 my $zipnav  = "/home/yuanyongqiang/projects/orb_igr/nav/zip";
 my $mixnav  = "/home/yuanyongqiang/projects/orb_igr/nav/mix/daily";
 my $wrkdir  = "/home/yuanyongqiang/projects/orb_igr/work";
 my $pdudir  = "/home/yuanyongqiang/projects/orb_igr/pdu";
 my $dcbdata = "/home/yuanyongqiang/projects/orb_igr/dcb";
 my $snxdata = "/home/yuanyongqiang/projects/orb_igr/snx";
 my $sysdata = "/home/yuanyongqiang/projects/orb_igr/sys_data";
 my $list    = $sysdata."/site_list";
 my $bin     = "/data_new01/yuanyongqiang/programs/test_igmas/bin";
 
 my $year = $year0 + 1900;
 my $cyr = substr($year,2,2);
 ## previous day
 my $doy = $yday + 1 - 1; 
 ## for 3-days POD arcs
 $doy = $doy - 2;
 my $cdoy = sprintf("%03d",$doy);
 my $mjd = yeardoy2mjd($year, $doy);
 my $gwk=0;
 my $gwkd=0;
 ($gwk,$gwkd)= mjd2gwkd($mjd);

####### CLEAR WRK #######
 #system("rm -rf $wrkdir/*");

 
####### PREPARE 3D OBS and NAV #######
 ### PREPARE daily OBS and NAV
 for(my $iday=0; $iday<3; $iday++) {
# 		my $xdoy = $doy+$iday;
# 		my $cxdoy = sprintf("%03d",$xdoy);
# 		chdir($current_dir);
# 		my $cmd_unzip = "perl ./cp_convert_obs.pl -year $year -doy $xdoy -src $zipobs -dst $mixobs -list $list";
# 		#print "$cmd_unzip\n";
# 		print "Running: unzip and convert observations for DOY $cxdoy\n";
# 		system("$cmd_unzip");
# 		print "Normal End: unzip and convert\n";
# 		
# 		chdir($current_dir);
# 		my $cmd_unzipnav = "perl ./generate_nav.pl -year $year -doy $xdoy -hour 0 -session 24 -zip $zipnav -mix $mixnav -pdu $wrkdir";
# 		#print "Running: unzip nav.\n";
# 		system("$cmd_unzipnav");
# 		print "$cmd_unzipnav\n";
# 		print "Normal End: unzip nav\n";
#		chdir("$mixnav/$year");
#		system("ls ./$cxdoy/* >> ./navlist");
 }
 ### MERGE 3D OBS
# chdir($current_dir);
# my $cmd_mergeobs = "perl ./merge_daily_to_3d.pl -year $year -doy $doy -daily $mixobs -3d $merged -list $list";
# print "Running: merge daily obs to 3d.\n";
# system("$cmd_mergeobs");
# print "Normal End: merge daily obs to 3d.\n";
  ### MERGE 3D NAV
  $doy = 173;
  $cdoy = sprintf("%03d",$doy);
 $mjd = yeardoy2mjd($year, $doy);
 ($gwk,$gwkd)= mjd2gwkd($mjd);

# chdir("$mixnav/$year");
# my $cmd_mergenav = "$bin/check_rnxnav -listfile ./navlist -time $year $doy 0 72 -ver 3.03 -out $wrkdir/brdm$cdoy"."0.$cyr"."p > ./check_rnxnav.log";
# system("$cmd_mergenav");
# system("rm ./navlist");

####### CP SYSTEM FILES #######
# system("cp $sysdata/* $wrkdir/");
# system("cp $dcbdata/* $wrkdir/");
# system("cp $snxdata/* $wrkdir/");


####### PRE #######
 chdir("$wrkdir");
# mkdir("$wrkdir/tmp");
 my $cmd_presrif = "$bin/presrif cf -time $year $doy 00 00 259200 -intv 300 -list site_list -snx ftp -rnxo -copy -orb brd+fit -clk brd -tb -bin $bin/ -sysids GRECJ  -scan > tmp/c_presrif";
 my $cmd_oi = "$bin/oi cf_net ics_$year$cdoy";
 my $cmd_orbfit = "$bin/orbfit orb_$year$cdoy -sp3 brd".$gwk.$gwkd."_00.sp3 -ctrl cf_net -ics ics_$year$cdoy";
# system($cmd_presrif);
# system($cmd_oi." > tmp/c_oi_1");
# system($cmd_orbfit." > brd_org_1.txt");
# system($cmd_oi." > tmp/c_oi_2");
# system("csh $wrkdir/sh_filter_brd $wrkdir/brd_org_1.txt $wrkdir/cf");
# system($cmd_presrif);
# system($cmd_oi." > tmp/c_oi_3");
# system($cmd_orbfit." > brd_org_2.txt");
# system($cmd_oi." > tmp/c_oi_4");
 
 ####### Turboedit #######
# system("mkdir -p $wrkdir/log") if (! -d "$wrkdir/log");
# system("mkdir -p $wrkdir/log_tb") if (! -d "$wrkdir/log_tb");
# system("perl -pi -e 's/-time/-namb 6  -time/g' $wrkdir/sh_tb_01");
# system("perl -pi -e 's/-time/-namb 6  -time/g' $wrkdir/sh_tb_02");
# system("perl -pi -e 's/-time/-namb 6  -time/g' $wrkdir/sh_tb_03");
# system("perl -pi -e 's/-time/-namb 6  -time/g' $wrkdir/sh_tb_04");
# system("perl -pi -e 's/-time/-namb 6  -time/g' $wrkdir/sh_tb_05");
# system("perl -pi -e 's/-time/-namb 6  -time/g' $wrkdir/sh_tb_06");
# system("perl -pi -e 's/-time/-namb 6  -time/g' $wrkdir/sh_tb_07");
# system("perl -pi -e 's/-time/-namb 6  -time/g' $wrkdir/sh_tb_08");
# system("perl -pi -e 's/-time/-namb 6  -time/g' $wrkdir/sh_tb_09");
# system("perl -pi -e 's/-time/-namb 6  -time/g' $wrkdir/sh_tb_10");
# my $cmd_tb = "csh ./sh_tb";
# system("chmod 777 $wrkdir/sh_tb");
# system($cmd_tb);
# exit;
# system("cp  $wrkdir/log/*  $wrkdir/log_tb/");
# system("perl $wrkdir/filter_log.pl -year $year -doy $doy -obs $merged/$year/$cdoy/ -list $wrkdir/site_list -cf $wrkdir/cf");
# 
# system($cmd_presrif);
# system($cmd_oi." > tmp/c_oi_3");
# system($cmd_orbfit." > brd_org_2.txt");
# system($cmd_oi." > tmp/c_oi_4");
 
####### LSQ ITER #######
 my $cmd_lsq = "$bin/lsq cf_net -ambcon ";
 my $cmd_extclk_as = "$bin/extclk res_$year$cdoy -out clk_$year$cdoy -type AS";
 my $cmd_extclk_ar = "$bin/extclk res_$year$cdoy -out rec_$year$cdoy -type AR";
 system($cmd_lsq." no > tmp/c_lsq_1");
 system($cmd_oi." > tmp/c_oi_5");
 system($cmd_extclk_as." > tmp/c_extclk_as_1");
 system($cmd_extclk_ar." > tmp/c_extclk_ar_1");
 system("$bin/edtres res_$year$cdoy -jump 80 -bad 80 -nshort 600 -sum sum_$year$cdoy > tmp/c_edtres_1");
 exit;
 system($cmd_lsq." no > tmp/c_lsq_2");
 system($cmd_oi." > tmp/c_oi_6");
 system($cmd_extclk_as." > tmp/c_extclk_as_2");
 system($cmd_extclk_ar." > tmp/c_extclk_ar_2");
 system("$bin/edtres res_$year$cdoy -jump 40 -bad 40 -nshort 600 -sum sum_$year$cdoy > tmp/c_edtres_2");
 
 system($cmd_lsq." no > tmp/c_lsq_3");
 system($cmd_oi." > tmp/c_oi_7");
 system($cmd_extclk_as." > tmp/c_extclk_as_3");
 system($cmd_extclk_ar." > tmp/c_extclk_ar_3");
 system("cp -f orb_$year$cdoy orb_$year$cdoy"."_float");
 system("cp -f par_$year$cdoy par_$year$cdoy"."_float");
 system("$bin/orb2sp3 orb_$year$cdoy -sp3 sgg".$gwk.$gwkd.".sp3_float -ctrl cf_net -intv 300");
	
 system("$bin/ambfix cf_net > tmp/c_ambfix");
 system($cmd_lsq." yes > tmp/c_lsq_4");
 system($cmd_oi." > tmp/c_oi_8");
 system($cmd_extclk_as." > tmp/c_extclk_as_4");
 system($cmd_extclk_ar." > tmp/c_extclk_ar_4");
 system("cp -f orb_$year$cdoy orb_$year$cdoy"."_fix");
 system("cp -f par_$year$cdoy par_$year$cdoy"."_fix");
 system("$bin/orb2sp3 orb_$year$cdoy -sp3 sgg".$gwk.$gwkd.".sp3_fix -ctrl cf_net -intv 300");


####### COPY PDU #######
 system("cp -f orb_$year$cdoy"."_* $pdudir/");
 system("cp -f par_$year$cdoy"."_* $pdudir/");
 system("cp -f clk_$year$cdoy* $pdudir/");
 system("cp -f sgg* $pdudir/");
