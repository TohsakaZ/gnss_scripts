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
 use Data::Dumper;
 use File::Basename;
 use Class::Struct;
 use Cwd;
 use FTP_igs;
 use Libcom;
 use Time;
 use Pod_qc;
 
 chdir("/home/zhenghongjie/iGMAS/Scripts/orb_igr");
 
 ## GET UTC TIME
 my ($sec,$min,$hour,$day,$mon,$year0,$wday,$yday,$isdst) = gmtime(); 
 
 ## Get Current Directory
 my $current_dir = getcwd();

 my $zipobs  = "/home/zhenghongjie/iGMAS/gnss_data/obs_daily/zip";
 my $mixobs  = "/home/zhenghongjie/iGMAS/gnss_data/obs_daily/mix/daily";
 my $merged  = "/home/zhenghongjie/iGMAS/gnss_data/obs_daily/mix/3d";
 my $zipnav  = "/home/zhenghongjie/iGMAS/gnss_data/nav_daily/zip";
 my $mixnav  = "/home/zhenghongjie/iGMAS/gnss_data/nav_daily/mix/daily";
 my $wrkdir  = " ";
 my $pdudir  = "/home/zhenghongjie/iGMAS/gnss_product/orb_igr";
 my $dcbdata = "/home/zhenghongjie/iGMAS/gnss_data/dcb";
 my $snxdata = "/home/zhenghongjie/iGMAS/gnss_data/snx";
 my $sysdata = "/home/zhenghongjie/iGMAS/igr_sysdata";
 my $list    = $sysdata."/site_list";
 my $bin     = "/home/zhenghongjie/iGMAS/software/orb_igu/bin";
 my $gfzrnx  = "/home/zhenghongjie/software/GNSS_software/bin/gfzrnx";
 my $quality = "/home/zhenghongjie/iGMAS/gnss_product/orb_igr/quality";
 my $eop     = "/home/zhenghongjie/iGMAS/gnss_data/eop_daily/poleut1";
 
 my $year = $year0 + 1900;
 my $cyr = substr($year,2,2);
 my $doy = $yday + 1 - 1 ;           ## previous day
# $doy = $doy - 2;                   ## for 3-days POD arcs
 my $cdoy = sprintf("%03d",$doy);
 my $mjd = yeardoy2mjd($year, $doy);
 my $gwk=0;
 my $gwkd=0;
 ($gwk,$gwkd)= mjd2gwkd($mjd);
 my ($not_used, $month, $monthday) = doy2monthday($year, $doy);
 my $cmonth = sprintf("%02d",$month);
 if($doy % 2 == 1) {
 		$wrkdir  = "/home/zhenghongjie/iGMAS/project/orb_igr/work";
 }
 else {
 		$wrkdir  = "/home/zhenghongjie/iGMAS/project/orb_igr/work2";
 }

 if (!-e $wrkdir){
	 system("mkdir $wrkdir");
 }

 
####### CLEAR WRK AND CP SYSTEM FILES #######
 system("rm -rf $wrkdir/*");
 system("cp $sysdata/* $wrkdir/");
 system("cp $eop $wrkdir/");
 #system("cp $dcbdata/* $wrkdir/");
 my $dcb_p1c1_used = "$wrkdir/P1C1$cyr$cmonth".".DCB";
 my $dcb_p1p2_used = "$wrkdir/P1P2$cyr$cmonth".".DCB";
 my $dcb_p2c2_used = "$wrkdir/P2C2$cyr$cmonth".".DCB";
 for(my $idcb=0; $idcb<=2; $idcb++) {
 	 my $tyear = $year;
 	 my $tmonth = $month - $idcb;
 	 if($tmonth <= 0) {
 	 	 $tmonth += 12;
 	 	 $tyear -= 1;
 	 }
 	 my $tcyr = substr($tyear,2,2);
 	 my $tcmonth = sprintf("%02d",$tmonth);
 	 my $dcb_p1c1 = "$dcbdata/$tyear/$tcmonth/P1C1$tcyr$tcmonth".".DCB";
 	 my $dcb_p1p2 = "$dcbdata/$tyear/$tcmonth/P1P2$tcyr$tcmonth".".DCB";
 	 my $dcb_p2c2 = "$dcbdata/$tyear/$tcmonth/P2C2$tcyr$tcmonth".".DCB";
 	 
 	 if(-e "$dcb_p1c1" and -e "$dcb_p1p2" and -e "$dcb_p2c2") {
 	 	 system("cp $dcb_p1c1 $dcb_p1c1_used");
 	 	 system("cp $dcb_p1p2 $dcb_p1p2_used");
 	 	 system("cp $dcb_p2c2 $dcb_p2c2_used");
 	 	 last;
 	 }
 }
 my $pre_year = $year -1;
 my @allsnx_pre = glob "$snxdata"."/$pre_year/*.snx";
 my @allsnx = glob "$snxdata"."/$year/*.snx";
 push(@allsnx,@allsnx_pre);

 my $closest_snx = "";
 my $closest_week = 0;
 foreach my $tmpsnx (@allsnx) {
 	 my $tmp_week = substr($tmpsnx,-8,4);
 	 if(($gwk-$closest_week) > ($gwk-$tmp_week)) { 
 	 	 $closest_week = $tmp_week;
 	 	 $closest_snx = $tmpsnx;
 	 }
 }
 for(my $snxyr = $cyr-1; $snxyr<=$cyr+1; $snxyr++) {
 	 for(my $snxweek = $gwk-5; $snxweek <= $gwk-3; $snxweek++) {
 	 	 my $dstsnsx = "$wrkdir/igs$snxyr"."P$snxweek".".snx";
 	 	 system("cp $closest_snx $dstsnsx");
 	 }
 }

my ($sec_temp,$min_temp,$hour_temp,$day_temp,$mon_temp,$year0_temp,$wday_temp,$yday_temp,$isdst_temp) = gmtime(); 
print "BEGIN PRE TIME is $year0_temp $mon_temp $day_temp $hour_temp $min_temp $sec_temp\n";
 
 chdir($wrkdir);
 #system("rm $wrkdir/file_table");
 #system("mv $wrkdir/file_table_supp $wrkdir/file_table");
 #system("perl ./split_list.pl -list $wrkdir/site_list -nt 10");
 split_list("$wrkdir/site_list",10);
 
####### PREPARE 3D OBS and NAV #######
 ### PREPARE daily OBS and NAV
 #for(my $iday=0; $iday<3; $iday++) {
 for(my $iday=0; $iday<1; $iday++) {
 		my $xdoy = $doy+$iday;
 		my $cxdoy = sprintf("%03d",$xdoy);
    chdir($wrkdir);
    if(! -d "$wrkdir/daily") {
    	system("mkdir $wrkdir/daily");
    }
 		my $cmd_unzip = "csh ./sh_cp_convert $year $xdoy $zipobs $wrkdir/daily";
 		print "Running: unzip and convert observations for DOY $cxdoy\n";
 		system("$cmd_unzip");
 		print "Normal End: unzip and convert\n";
 		
    chdir($wrkdir);
    if(! -d "$wrkdir/nav") {
    	system("mkdir $wrkdir/nav");
    }
    if(! -d "$wrkdir/nav/$cxdoy") {
    	system("mkdir $wrkdir/nav/$cxdoy");
    }
    system("rm $wrkdir/nav/$cxdoy/*");
    chdir("$zipnav/$year/$cxdoy/site");
		system("ls  > $wrkdir/navlist_zip");
    chdir($wrkdir);
    #system("perl ./split_list.pl -list $wrkdir/navlist_zip -nt 10");
    split_list("$wrkdir/navlist_zip",10);
		system("csh ./sh_unzip_nav $year $xdoy $zipnav/$year/$cxdoy/site $wrkdir/nav/$cxdoy");
		system("rm $wrkdir/navlist_zip*");
		system("ls $wrkdir/nav/$cxdoy/* > $wrkdir/navlist");
		my $brdm_nav_daily = "brdmsite_".sprintf("%02d",$iday+1);
		my $cmd_mergenav = "$bin/check_rnxnav -listfile $wrkdir/navlist -time $year $xdoy 0 24 -ver 3.03 -out $wrkdir/$brdm_nav_daily > ./check_rnxnav.log";
    system("$cmd_mergenav");
    my $grep_maneuver =  "grep 'possible manoever for satellite' $wrkdir/check_rnxnav.log >> $pdudir/maneuver.log";
    system($grep_maneuver);
    
		my $brdmnav     = "brdm$cxdoy"."0.$cyr"."p";
		my $brdmnav_zip = "brdm$cxdoy"."0.$cyr"."p.Z";
		system("cp $zipnav/$year/$cxdoy/all/$brdmnav_zip $wrkdir/nav/$cxdoy/");
		system("gunzip $wrkdir/nav/$cxdoy/$brdmnav_zip");
		system("ls $wrkdir/nav/$cxdoy/brdm* > $wrkdir/brdlist");
		$brdm_nav_daily = "brdmbrdm_".sprintf("%02d",$iday+1);
		$cmd_mergenav = "$bin/check_rnxnav -listfile $wrkdir/brdlist -time $year $xdoy 0 24 -ver 3.03 -out $wrkdir/$brdm_nav_daily > ./check_rnxnav.log";
    system("$cmd_mergenav");
    system($grep_maneuver);
 }
 ### MERGE 3D OBS
# chdir($wrkdir);
# if(! -d "$wrkdir/3d") {
# 	system("mkdir $wrkdir/3d");
# }
# system("rm $wrkdir/3d/$year/$cdoy/*");
# my $cmd_mergeobs = "csh ./sh_merge $year $doy $wrkdir/daily $wrkdir/3d";
# system("$cmd_mergeobs");

# ### MERGE 3D NAV
# chdir($wrkdir);
# my $brdm_nav = "brdm$cdoy"."0.$cyr"."p";
# if(-e "$wrkdir/brdmsite_01" and -e "$wrkdir/brdmsite_02" and -e "$wrkdir/brdmsite_03") {
# 	 system("cat $wrkdir/brdmsite_01 $wrkdir/brdmsite_02 $wrkdir/brdmsite_03 > $wrkdir/$brdm_nav");
# }
# if(! -e "$wrkdir/$brdm_nav") {
# 	 if(-e "$wrkdir/brdmbrdm_01" and -e "$wrkdir/brdmbrdm_02" and -e "$wrkdir/brdmbrdm_03") {
# 	 		system("cat $wrkdir/brdmbrdm_01 $wrkdir/brdmbrdm_02 $wrkdir/brdmbrdm_03 > $wrkdir/$brdm_nav");
#   }
# }
($sec_temp,$min_temp,$hour_temp,$day_temp,$mon_temp,$year0_temp,$wday_temp,$yday_temp,$isdst_temp) = gmtime(); 
print "MERGE NAV END TIME is $year0_temp $mon_temp $day_temp $hour_temp $min_temp $sec_temp\n";

 chdir($wrkdir);
 if(! -d "$wrkdir/3d/$year/$cdoy") {
 	system("mkdir -p $wrkdir/3d/$year/$cdoy");
 }
 system("rm $wrkdir/3d/$year/$cdoy/*");
# system("cp $wrkdir/daily/$year/$cdoy/* $wrkdir/3d/$year/$cdoy/");
# delete RINEX V2.X AND GLONASS PRN > 26
dlt_glonass("$wrkdir/daily/$year/$cdoy/"," $wrkdir/3d/$year/$cdoy/","$wrkdir/site_list","$gfzrnx");

 chdir($wrkdir);
 my $brdm_nav = "brdm$cdoy"."0.$cyr"."p";
 if(-e "$wrkdir/brdmsite_01") {
 	 system("cat $wrkdir/brdmsite_01 > $wrkdir/$brdm_nav");
 }
 if(! -e "$wrkdir/$brdm_nav") {
 		if(-e "$wrkdir/brdmbrdm_01") {
 			system("cat $wrkdir/brdmbrdm_01 > $wrkdir/$brdm_nav");
 		}
 }
 system("sed -i '/R27/,+3d' $wrkdir/$brdm_nav");
 system("sed -i '/R28/,+3d' $wrkdir/$brdm_nav");
 system("sed -i '/R29/,+3d' $wrkdir/$brdm_nav");
 system("sed -i '/R30/,+3d' $wrkdir/$brdm_nav");
 
 ####### Check GLONASS FID
 chdir("$wrkdir");
 #my $cmd_check_glonass_fid = "perl ./check_fid_glonass.pl -satinfo $wrkdir/sat_parameters_new -nav $wrkdir/$brdm_nav -year $year -doy $doy -obs $wrkdir/3d/$year/$cdoy/";
 #system($cmd_check_glonass_fid);
 check_fid_glonass("$wrkdir/sat_parameters_new","$wrkdir/$brdm_nav",$year,$doy,"$wrkdir/3d/$year/$cdoy/");
 check_rnxo_crude("$wrkdir/3d/$year/$cdoy/","$wrkdir/site_list","$wrkdir/RECEIVER.txt",$year,$doy);
 
####### PRE #######
 chdir("$wrkdir");
 mkdir("$wrkdir/tmp");
 #my $cmd_presrif = "$bin/presrif cf -time $year $doy 00 00 259200 -intv 300 -list site_list -snx ftp -rnxo -copy -orb brd+fit -clk brd -tb -bin $bin/ -sysids GRECJ  -scan > tmp/c_presrif";
 my $cmd_presrif = "$bin/presrif cf -time $year $doy 00 00 86400 -intv 300 -list site_list -snx ftp -rnxo -copy -orb brd+fit -clk brd -tb -bin $bin/ -sysids GRECJ  -scan > tmp/c_presrif";
 my $cmd_oi = "$bin/oi cf_net ics_$year$cdoy";
 my $cmd_orbfit = "$bin/orbfit orb_$year$cdoy -sp3 brd".$gwk.$gwkd."_00.sp3 -ctrl cf_net -ics ics_$year$cdoy";
 system($cmd_presrif);
 system($cmd_oi." > tmp/c_oi_1");
 system($cmd_orbfit." > brd_org_1.txt");
 system($cmd_oi." > tmp/c_oi_2");
 #system("csh $wrkdir/sh_filter_brd $wrkdir/brd_org_1.txt $wrkdir/cf");
 #system("perl ./filter_brd.pl -ctrl $wrkdir/cf -fit $wrkdir/brd_org_1.txt -nav $wrkdir/$brdm_nav");
 filter_brd("$wrkdir/cf","$wrkdir/brd_org_1.txt","$wrkdir/$brdm_nav");
 system($cmd_presrif);
 system($cmd_oi." > tmp/c_oi_3");
 system($cmd_orbfit." > brd_org_2.txt");
 system($cmd_oi." > tmp/c_oi_4");
 
 
 ####### Turboedit #######
 system("mkdir -p $wrkdir/log") if (! -d "$wrkdir/log");
 system("mkdir -p $wrkdir/log_tb") if (! -d "$wrkdir/log_tb");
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
 my $cmd_tb = "csh ./sh_tb";
 system("chmod 777 $wrkdir/sh_tb");
 system($cmd_tb);
 
($sec_temp,$min_temp,$hour_temp,$day_temp,$mon_temp,$year0_temp,$wday_temp,$yday_temp,$isdst_temp) = gmtime(); 
print "TB END TIME is $year0_temp $mon_temp $day_temp $hour_temp $min_temp $sec_temp\n";


 ####### Check log files #######
 system("cp  $wrkdir/log/*  $wrkdir/log_tb/");
 #system("perl $wrkdir/filter_log.pl -year $year -doy $doy -obs $wrkdir/3d/$year/$cdoy/ -list $wrkdir/site_list");
 filter_log($year,$doy,"$wrkdir/3d/$year/$cdoy/","$wrkdir/site_list");


####### LSQ ITER #######
 my $cmd_lsq = "$bin/lsq cf_net -ambcon ";
 my $cmd_extclk_as = "$bin/extclk res_$year$cdoy -out clk_$year$cdoy -type AS";
 my $cmd_extclk_ar = "$bin/extclk res_$year$cdoy -out rec_$year$cdoy -type AR";
 
 my $error_occured = 1;
 my $nsites_removed = 0;
 my $nsats_removed  = 0;
 while($error_occured == 1 or $nsites_removed > 0 or $nsats_removed > 0)
 {
   system("rm $wrkdir/log/*");
   system("cp $wrkdir/log_tb/*  $wrkdir/log/");
   system("rm $wrkdir/orb_*");
   system("rm $wrkdir/ics_*");
   system("rm $wrkdir/par_*");
   system("rm $wrkdir/clk_*");
   system("rm $wrkdir/rec_*");
   system($cmd_presrif);
   system($cmd_oi." > tmp/c_oi_3");
   system($cmd_orbfit." > brd_org_2.txt");
   system($cmd_oi." > tmp/c_oi_4");
   
   ## set ref clock
   my $cmd_set_ref_clk = "perl $wrkdir/set_reference_clock.pl -cf $wrkdir/cf_net";
   #system($cmd_set_ref_clk);
   #set_reference_clock("$wrkdir/cf_net");
   set_reference_clock("$wrkdir/cf_net","$wrkdir/log/");
   
   system($cmd_lsq." no > tmp/c_lsq_1");
   system($cmd_oi." > tmp/c_oi_5");
   system($cmd_extclk_as." > tmp/c_extclk_as_1");
   system($cmd_extclk_ar." > tmp/c_extclk_ar_1");
   system("$bin/edtres res_$year$cdoy -jump 80 -bad 80 -nshort 600 -sum sum_$year$cdoy > tmp/c_edtres_1");
   $error_occured = filter_res("$wrkdir/res_$year$cdoy", "$wrkdir/tmp/c_edtres_1", "$wrkdir/tmp/c_extclk_ar_1", "$wrkdir/tmp/c_extclk_as_1", "$wrkdir/cf", "$wrkdir/site_list");
   ($nsites_removed,$nsats_removed) = filter_res_elaborate("$wrkdir/res_$year$cdoy", "$wrkdir/cf", "$wrkdir/site_list", 10, 100, 0);
 }
($sec_temp,$min_temp,$hour_temp,$day_temp,$mon_temp,$year0_temp,$wday_temp,$yday_temp,$isdst_temp) = gmtime(); 
print "LSQ#1 END TIME is $year0_temp $mon_temp $day_temp $hour_temp $min_temp $sec_temp\n";


 
 system($cmd_lsq." no > tmp/c_lsq_2");
 system($cmd_oi." > tmp/c_oi_6");
 system($cmd_extclk_as." > tmp/c_extclk_as_2");
 system($cmd_extclk_ar." > tmp/c_extclk_ar_2");
 system("$bin/edtres res_$year$cdoy -jump 40 -bad 40 -nshort 600 -sum sum_$year$cdoy > tmp/c_edtres_2");
($sec_temp,$min_temp,$hour_temp,$day_temp,$mon_temp,$year0_temp,$wday_temp,$yday_temp,$isdst_temp) = gmtime(); 
print "LSQ#2 END TIME is $year0_temp $mon_temp $day_temp $hour_temp $min_temp $sec_temp\n";


 
 system($cmd_lsq." no > tmp/c_lsq_3");
 system($cmd_oi." > tmp/c_oi_7");
 system($cmd_extclk_as." > tmp/c_extclk_as_3");
 system($cmd_extclk_ar." > tmp/c_extclk_ar_3");
 system("cp -f orb_$year$cdoy orb_$year$cdoy"."_float");
 system("cp -f par_$year$cdoy par_$year$cdoy"."_float");
 system("$bin/orb2sp3 orb_$year$cdoy -sp3 sgg".$gwk.$gwkd.".sp3_float -ctrl cf_net -intv 300");
($sec_temp,$min_temp,$hour_temp,$day_temp,$mon_temp,$year0_temp,$wday_temp,$yday_temp,$isdst_temp) = gmtime(); 
print "LSQ#3 END TIME is $year0_temp $mon_temp $day_temp $hour_temp $min_temp $sec_temp\n";


	
 system("$bin/ambfix cf_net > tmp/c_ambfix");
 system($cmd_lsq." yes > tmp/c_lsq_4");
 system($cmd_oi." > tmp/c_oi_8");
 system($cmd_extclk_as." > tmp/c_extclk_as_4");
 system($cmd_extclk_ar." > tmp/c_extclk_ar_4");
 system("cp -f orb_$year$cdoy orb_$year$cdoy"."_fix");
 system("cp -f par_$year$cdoy par_$year$cdoy"."_fix");
 system("$bin/orb2sp3 orb_$year$cdoy -sp3 sgg".$gwk.$gwkd.".sp3_fix -ctrl cf_net -intv 300");


####### COPY PDU #######
 if(! -d "$pdudir/$gwk") {
 		system("mkdir $pdudir/$gwk");
 }
 system("cp -f orb_$year$cdoy"."_* $pdudir/$gwk/");
 system("cp -f par_$year$cdoy"."_* $pdudir/$gwk/");
 system("cp -f clk_$year$cdoy* $pdudir/$gwk/");
 system("cp -f sgg* $pdudir/$gwk/");
 ## brdm file
 system("cp -f $wrkdir/$brdm_nav $pdudir/$gwk/");
 ## PANDA processing files
 system("cp -f $wrkdir/cf_net $pdudir/$gwk/cf_net_$year$cdoy");
 system("cp -f $wrkdir/ics_* $pdudir/$gwk/");
 system("cp -f $wrkdir/par_* $pdudir/$gwk/");
 system("cp -f $wrkdir/rec_* $pdudir/$gwk/");

($sec_temp,$min_temp,$hour_temp,$day_temp,$mon_temp,$year0_temp,$wday_temp,$yday_temp,$isdst_temp) = gmtime(); 
print "LSQ END TIME is $year0_temp $mon_temp $day_temp $hour_temp $min_temp $sec_temp\n";


### OVERLAPPING COMPARISON
 my $gwk_cpr=0;
 my $gwkd_cpr=0;
 ($gwk_cpr,$gwkd_cpr)= mjd2gwkd($mjd-1);
 my $sgg_fix = "sgg$gwk_cpr$gwkd_cpr".".sp3_fix";
 my $cmd_cpr = "$bin/orbfit orb_$year$cdoy"."_fix -sp3 $pdudir/$gwk_cpr/$sgg_fix -ctrl cf_net -nofit -trans STRD -exs CERJ -exc G04 > $quality/dbd/overlap_$year$cdoy"."_dbd_fixg";
 system($cmd_cpr);
 
### Compare with other products
 for(my $ixcompared = 0; $ixcompared <= 14; $ixcompared ++ ) {
 	 my ($gwk_prod,$gwkd_prod)= mjd2gwkd($mjd-$ixcompared);
 	 my ($yearprod, $doyprod) =mjd2yeardoy($mjd-$ixcompared);
 	 my $cdoyprod = sprintf("%03d",$doyprod);
 	 chdir("$wrkdir");
     my $code = "/home/zhenghongjie/iGMAS/gnss_data/sp3/$year/$cdoy/cod$gwk_prod"."$gwkd_prod".".sp3";
     my $gfz  = "/home/zhenghongjie/iGMAS/gnss_data/sp3/$year/$cdoy/gbm$gwk_prod"."$gwkd_prod".".sp3";
     my $wum  = "/home/zhenghongjie/iGMAS/gnss_data/sp3/$year/$cdoy/wum$gwk_prod"."$gwkd_prod".".sp3";
	 print($code);
	 print($gfz);
	 print($wum);

 	 my $orbprod = "$pdudir/$gwk_prod/orb_$yearprod$cdoyprod"."_fix";
 	 my $cf_net_prod  = "$pdudir/$gwk_prod/cf_net_$yearprod$cdoyprod";
 	 my $codecpr = "$quality/code/orbcpr_$yearprod$cdoyprod"."_fixg";
 	 my $gfzcpr   = "$quality/gfz/orbcpr_$yearprod$cdoyprod"."_fixg";
 	 my $wumcpr   = "$quality/wum/orbcpr_$yearprod$cdoyprod"."_fixg";
 	 if(-e $orbprod) {
 	 	 if(-e $cf_net_prod) {
 	 	 	 if(-e $code) {
 	 	 	 	 if(! -e $codecpr) {
 	 	 	 	 	 my $cmd_cpr_code = "$bin/orbfit $orbprod -sp3 $code -ctrl $cf_net_prod -nofit -trans STRD -exs CERJ -exc G04 > $codecpr";
 	 	 	 	 	 system($cmd_cpr_code);
 	 	 	 	 }
 	 	 	 }
 	 	 	 if(-e $gfz) {
 	 	 	 	 if(! -e $gfzcpr) {
 	 	 	 	 	 my $cmd_cpr_gfz = "$bin/orbfit $orbprod -sp3 $gfz -ctrl $cf_net_prod -nofit -trans STRD -exs CERJ -exc G04 > $gfzcpr";
 	 	 	 	 	 system($cmd_cpr_gfz);
 	 	 	 	 }
 	 	 	 }
 	 	 	 if(-e $wum) {
 	 	 	 	 if(! -e $wumcpr) {
 	 	 	 	 	 my $cmd_cpr_wum = "$bin/orbfit $orbprod -sp3 $wum -ctrl $cf_net_prod -nofit -trans STRD -exs CERJ -exc G04 > $wumcpr";
 	 	 	 	 	 system($cmd_cpr_wum);
 	 	 	 	 }
 	 	 	 }
 	 	 }
 	 }
 }

# ($gwk_cpr,$gwkd_cpr)= mjd2gwkd($mjd-2);
# $sgg_fix = "sgg$gwk_cpr$gwkd_cpr".".sp3_fix";
# $cmd_cpr = "$bin/orbfit orb_$year$cdoy"."_fix -sp3 $pdudir/$gwk_cpr/$sgg_fix -ctrl cf_net -nofit -trans STRD -exs CERJ > $quality/overlap_$year$cdoy"."_1days_fixg";
# system($cmd_cpr);
### SLR VALIDATION
 system("cp -r /home/zhenghongjie/iGMAS/gnss_data/SLR /home/zhenghongjie/iGMAS/project/");
 chdir("$wrkdir");
 my $cmd_slr = "$bin/slromc cf_net > tmp/c_slromc"; 
 system($cmd_slr);
 #system("cp $wrkdir/_slr $quality/slr_$year$cdoy");
 my $cmd_oi_out = "$bin/oi_out cf_net ics_$year$cdoy > tmp/c_oi_9";
 system($cmd_oi_out);
 #my $cmd_updslr = "perl $wrkdir/upd_slr.pl -slrin $wrkdir/_slr -slrot $quality/slr_$year$cdoy -lf $wrkdir/tmp/c_oi_9";
 #system($cmd_updslr);
 upd_slr("$wrkdir/_slr","$quality/slr/slr_$year$cdoy","$wrkdir/tmp/c_oi_9");
