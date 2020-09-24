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
 
 chdir("/home/zhenghongjie/iGMAS/Scripts/orb_igu");
 ## Get Current Directory
 my $current_dir = getcwd();
 ## GET UTC TIME
 my ($sec,$min,$hour,$day,$mon,$year0,$wday,$yday,$isdst) = gmtime(); 
#$sec =0;
#$min = 0;
#$hour = 7;
#$day = 19;
#$mon = 6;
#$yday=170;
 my $year = $year0 + 1900;
#$year = 2020;

 my $cyr = substr($year,2,2);
 my $doy = $yday + 1;           ## current day
 my $mjd = yeardoy2mjd($year, $doy);
 
 my $pod_sess    = 24;       # in hours. MUST BE 24n when FINAL and RAPID
 my $sampling    = 300;      # in second
 my $sysids      = "GC";  # systems to be porecessed.
 my $bin      = "/home/zhenghongjie/iGMAS/software/orb_igu/bin";   # PANDA Software and supporting crx2rnx and gfzrnx
 my $wrkdir   = "";                                                    # working dir; 
 my $Ehour = 0;                                                  # working dir; 
 my $Emjd = $mjd;
 #if($hour % 2 == 1)
 #{
 #       exit;
 #}
 my $chour = sprintf("%02d",$hour);
 $wrkdir = "/home/zhenghongjie/iGMAS/project/orb_igu/work$chour";
 $Ehour =  $hour-1;
 if ($Ehour < 0)
 {
	 $Ehour = $Ehour + 24;
	 $Emjd -= 1;
 }
 #if($hour == 0) {
 #	 $wrkdir = "/home/zhenghongjie/iGMAS/project/orb_igu/work01";
 #	 $Ehour = 23;
 #	 $Emjd -= 1;
 #}
 #if($hour == 3) {
 #	 $wrkdir = "/home/zhenghongjie/iGMAS/project/orb_igu/work02";
 #	 $Ehour = 2;
 #}
 #if($hour == 6) {
 #	 $wrkdir = "/home/zhenghongjie/iGMAS/project/orb_igu/work03";
 #	 $Ehour = 5;
 #}
 #if($hour == 7){
	# $wrkdir = "/home/zhenghongjie/iGMAS/project/orb_igu/work_test";
	# $Ehour = 6;
 #}
 #if($hour == 9) {
 #	 $wrkdir = "/home/zhenghongjie/iGMAS/project/orb_igu/work04";
 #	 $Ehour = 8;
 #}
 #if($hour == 12) {
 #	 $wrkdir = "/home/zhenghongjie/iGMAS/project/orb_igu/work05";
 #	 $Ehour = 11;
 #}
 #if($hour == 15) {
 #	 $wrkdir = "/home/zhenghongjie/iGMAS/project/orb_igu/work06";
 #	 $Ehour = 14;
 #}
 #if($hour == 18) {
 #	 $wrkdir = "/home/zhenghongjie/iGMAS/project/orb_igu/work07";
 #	 $Ehour = 17;
 #}
 #if($hour == 21) {
 #	 $wrkdir = "/home/zhenghongjie/iGMAS/project/orb_igu/work08";
 #	 $Ehour = 20;
 #}
 my $Bhour = $Ehour - ($pod_sess-1);
 my $Bmjd = $Emjd;
 if($Bhour < 0) {
 	 $Bhour += 24;
 	 $Bmjd -= 1;
 }
 my ($Byear, $Bdoy) = mjd2yeardoy($Bmjd);
 my ($not_used, $Bmonth, $Bmonthday) = doy2monthday($Byear, $Bdoy);
 my $Bcyr = substr($Byear,2,2);
 my $Bcdoy= sprintf("%03d",$Bdoy);
 my $Bcmonth = sprintf("%02d",$Bmonth);
 my ($Bgwk,$Bgwkd)= mjd2gwkd($Bmjd);
 
 my $zipobs  = "/home/zhenghongjie/iGMAS/gnss_data/obs_hour/zip";
 my $mixobs  = "/home/zhenghongjie/iGMAS/gnss_data/obs_hour/mix";
 my $zipnav  = "/home/zhenghongjie/iGMAS/gnss_data/nav_hour/zip";
 my $mixnav  = "/home/zhenghongjie/iGMAS/gnss_data/nav_hour/mix";
 my $pdudir  = "/home/zhenghongjie/iGMAS/gnss_product/orb_igu";
 my $sysdata = "/home/zhenghongjie/iGMAS/igu_sysdata";
 my $list    = $sysdata."/site_list";
 my $eop     = "/home/zhenghongjie/iGMAS/gnss_data/eop_daily/poleut1";
 my $dcbdata = "/home/zhenghongjie/iGMAS/gnss_data/dcb";
 my $snxdata = "/home/zhenghongjie/iGMAS/gnss_data/snx";

 if(! -d "$wrkdir" )
 {
	 system("mkdir -vp $wrkdir");
 }
 
 ####### CLEAR WRK AND CP SYSTEM FILES #######
 system("rm -rf $wrkdir/*");
 system("cp $sysdata/* $wrkdir/");
 system("cp $eop $wrkdir/");
 my $dcb_p1c1_used = "$wrkdir/P1C1$Bcyr$Bcmonth".".DCB";
 my $dcb_p1p2_used = "$wrkdir/P1P2$Bcyr$Bcmonth".".DCB";
 my $dcb_p2c2_used = "$wrkdir/P2C2$Bcyr$Bcmonth".".DCB";
 for(my $idcb=0; $idcb<=2; $idcb++) {
 	 my $tyear = $Byear;
 	 my $tmonth = $Bmonth - $idcb;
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
 my $pre_year = $Byear -1;
 my @allsnx_pre = glob "$snxdata"."/$pre_year/*.snx";
 my @allsnx = glob "$snxdata"."/$Byear/*.snx";
 push(@allsnx,@allsnx_pre);

 my $closest_snx = "";
 my $closest_week = 0;
 foreach my $tmpsnx (@allsnx) {
 	 my $tmp_week = substr($tmpsnx,-8,4);
 	 if(($Bgwk-$closest_week) > ($Bgwk-$tmp_week)) { 
 	 	 $closest_week = $tmp_week;
 	 	 $closest_snx = $tmpsnx;
 	 }
 }
 for(my $snxyr = $Bcyr-1; $snxyr<=$Bcyr+1; $snxyr++) {
 	 for(my $snxweek = $Bgwk-5; $snxweek <= $Bgwk-3; $snxweek++) {
 	 	 my $dstsnsx = "$wrkdir/igs$snxyr"."P$snxweek".".snx";
 	 	 system("cp $closest_snx $dstsnsx");
 	 }
 }

 
######## PREPARE OBS and NAV #######

my ($sec_temp,$min_temp,$hour_temp,$day_temp,$mon_temp,$year0_temp,$wday_temp,$yday_temp,$isdst_temp) = gmtime(); 
print "BEGIN PRE TIME is $year0_temp $mon_temp $day_temp $hour_temp $min_temp $sec_temp\n";
 chdir($wrkdir);
 split_list("$wrkdir/site_list",10);
 #system("mkdir -p $wrkdir/mix");
 #system("mkdir -p $wrkdir/nav");
 for(my $ihour = $pod_sess-2; $ihour<$pod_sess; $ihour++) {
 #for(my $ihour = 23; $ihour<$pod_sess; $ihour++) {
 	 my $thour = $Bhour + $ihour;
 	 my $tmjd  = $Bmjd;
   if($thour>23) {
   	 $thour -= 24;
   	 $tmjd += 1;
   }
   my ($tyear, $tdoy) = mjd2yeardoy($tmjd);
   my $tcdoy = sprintf("%03d",$tdoy);
   my $tchour = sprintf("%02d",$thour);
   chdir($wrkdir);
   my $cmd_unzip = "csh ./sh_cp_convert $tyear $tcdoy $tchour $zipobs $mixobs/";
   system("$cmd_unzip");
   
   chdir("$zipnav/$tyear/$tcdoy/$tchour/site");
   system("ls \*01H_MN.rnx.gz > $wrkdir/navlist_zip");
   split_list("$wrkdir/navlist_zip",10);
   chdir($wrkdir);
   system("csh ./sh_unzip_nav $tyear $tcdoy $zipnav/$tyear/$tcdoy/$tchour/site $mixnav/");
 }
## merge hourly to daily
 chdir($wrkdir);
 system("mkdir -p $wrkdir/daily");
 my $cmd_merge = "csh ./sh_merge $Byear $Bdoy $Bhour $pod_sess $mixobs $wrkdir/daily";
 system($cmd_merge);

($sec_temp,$min_temp,$hour_temp,$day_temp,$mon_temp,$year0_temp,$wday_temp,$yday_temp,$isdst_temp) = gmtime(); 
print "MERGE OBS END TIME is $year0_temp $mon_temp $day_temp $hour_temp $min_temp $sec_temp\n";

## check_rnxnav to brdm
 chdir($wrkdir);
 system("ls $mixnav/* > $wrkdir/navlist");
 my $brdm_nav = "brdm$Bcdoy"."0.$Bcyr"."p";
 my $cmd_mergenav = "$bin/check_rnxnav -listfile ./navlist -time $Byear $Bdoy $Bhour $pod_sess -ver 3.03 -out $wrkdir/$brdm_nav > ./check_rnxnav.log";
 print "$Bcdoy $Bdoy $Bhour $pod_sess\n";
 system("$cmd_mergenav");

($sec_temp,$min_temp,$hour_temp,$day_temp,$mon_temp,$year0_temp,$wday_temp,$yday_temp,$isdst_temp) = gmtime(); 
print "MERGE NAV END TIME is $year0_temp $mon_temp $day_temp $hour_temp $min_temp $sec_temp\n";


######## Check GLONASS FID
 chdir("$wrkdir");
 check_fid_glonass("$wrkdir/sat_parameters_new","$wrkdir/$brdm_nav",$Byear,$Bdoy,"$wrkdir/daily/");
 check_rnxo_crude("$wrkdir/daily/","$wrkdir/site_list","$wrkdir/RECEIVER.txt",$Byear,$Bdoy);
######## PRE #######
 chdir("$wrkdir");
 mkdir("$wrkdir/tmp");
 my $Bchour = sprintf("%02d",$Bhour);
 my $sess_len = $pod_sess * 3600;
 my $cmd_presrif = "$bin/presrif cf -time $Byear $Bdoy $Bhour 00 $sess_len -intv $sampling -list site_list -snx ftp -rnxo -copy -orb brd+fit -clk brd -tb -bin $bin/ -sysids $sysids -scan > tmp/c_presrif";
 my $cmd_oi = "$bin/oi cf_net ics_$Byear$Bcdoy";
 my $cmd_orbfit = "$bin/orbfit orb_$Byear$Bcdoy -sp3 brd".$Bgwk.$Bgwkd."_$Bchour.sp3 -ctrl cf_net -ics ics_$Byear$Bcdoy";
 system($cmd_presrif);
 system($cmd_oi." > tmp/c_oi_1");
 system($cmd_orbfit." > brd_org_1.txt");
 system($cmd_oi." > tmp/c_oi_2");
 filter_brd("$wrkdir/cf","$wrkdir/brd_org_1.txt","$wrkdir/$brdm_nav");
 system($cmd_presrif);
 system($cmd_oi." > tmp/c_oi_3");
 system($cmd_orbfit." > brd_org_2.txt");
 system($cmd_oi." > tmp/c_oi_4");
# 
# 
# ####### Turboedit #######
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

 

# 
# ####### Check log files #######
 system("cp  $wrkdir/log/*  $wrkdir/log_tb/");
 filter_log($Byear,$Bdoy,"$wrkdir/daily/","$wrkdir/site_list");
#
#
######## LSQ ITER #######
 my $cmd_lsq = "$bin/lsq cf_net -ambcon ";
 my $cmd_extclk_as = "$bin/extclk res_$Byear$Bcdoy -out clk_$Byear$Bcdoy -type AS";
 my $cmd_extclk_ar = "$bin/extclk res_$Byear$Bcdoy -out rec_$Byear$Bcdoy -type AR";
# 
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
#   
#   ## set ref clock
   my $cmd_set_ref_clk = "perl $wrkdir/set_reference_clock.pl -cf $wrkdir/cf_net";
   set_reference_clock("$wrkdir/cf_net","$wrkdir/log/");
#   
   system($cmd_lsq." no > tmp/c_lsq_1");
   system($cmd_oi." > tmp/c_oi_5");
   system($cmd_extclk_as." > tmp/c_extclk_as_1");
   system($cmd_extclk_ar." > tmp/c_extclk_ar_1");
   system("$bin/edtres res_$Byear$Bcdoy -jump 80 -bad 80 -nshort 600 -sum sum_$Byear$Bcdoy > tmp/c_edtres_1");
   $error_occured = filter_res("$wrkdir/res_$Byear$Bcdoy", "$wrkdir/tmp/c_edtres_1", "$wrkdir/tmp/c_extclk_ar_1", "$wrkdir/tmp/c_extclk_as_1", "$wrkdir/cf", "$wrkdir/site_list");
   ($nsites_removed,$nsats_removed) = filter_res_elaborate("$wrkdir/res_$Byear$Bcdoy", "$wrkdir/cf", "$wrkdir/site_list", 10, 100, 0);
 }

($sec_temp,$min_temp,$hour_temp,$day_temp,$mon_temp,$year0_temp,$wday_temp,$yday_temp,$isdst_temp) = gmtime(); 
print "LSQ#1 END TIME is $year0_temp $mon_temp $day_temp $hour_temp $min_temp $sec_temp\n";


# 
 system($cmd_lsq." no > tmp/c_lsq_2");
 system($cmd_oi." > tmp/c_oi_6");
 system($cmd_extclk_as." > tmp/c_extclk_as_2");
 system($cmd_extclk_ar." > tmp/c_extclk_ar_2");
 system("$bin/edtres res_$Byear$Bcdoy -jump 40 -bad 40 -nshort 600 -sum sum_$Byear$Bcdoy > tmp/c_edtres_2");
($sec_temp,$min_temp,$hour_temp,$day_temp,$mon_temp,$year0_temp,$wday_temp,$yday_temp,$isdst_temp) = gmtime(); 
print "LSQ#2 END TIME is $year0_temp $mon_temp $day_temp $hour_temp $min_temp $sec_temp\n";


# 
 system($cmd_lsq." no > tmp/c_lsq_3");
 system($cmd_oi." > tmp/c_oi_7");
 system($cmd_extclk_as." > tmp/c_extclk_as_3");
 system($cmd_extclk_ar." > tmp/c_extclk_ar_3");
($sec_temp,$min_temp,$hour_temp,$day_temp,$mon_temp,$year0_temp,$wday_temp,$yday_temp,$isdst_temp) = gmtime(); 
print "LSQ#3 END TIME is $year0_temp $mon_temp $day_temp $hour_temp $min_temp $sec_temp\n";

 #system("cp -f orb_$Byear$Bcdoy orb_$Byear$Bcdoy"."_float");
 #system("cp -f par_$year$cdoy par_$year$cdoy"."_float");
 #system("$bin/orb2sp3 orb_$year$cdoy -sp3 sgg".$gwk.$gwkd.".sp3_float -ctrl cf_net -intv 300");
#	
 system("$bin/ambfix cf_net > tmp/c_ambfix");
 system($cmd_lsq." yes > tmp/c_lsq_4");
 system($cmd_extclk_as." > tmp/c_extclk_as_4");
 system($cmd_extclk_ar." > tmp/c_extclk_ar_4");
 
 my $pre_len = $sess_len + (18*3600);
 my $cmd_pre = "sed -i 's/$sess_len/$pre_len/' $wrkdir/cf_net";
 system($cmd_pre);
 system($cmd_oi." > tmp/c_oi_8");
 
 system("cp -f orb_$Byear$Bcdoy orb_$Byear$Bcdoy"."_$Bchour");
 system("cp -f par_$Byear$Bcdoy par_$Byear$Bcdoy"."_$Bchour");
 system("cp -f clk_$Byear$Bcdoy clk_$Byear$Bcdoy"."_$Bchour");
 system("cp -f rec_$Byear$Bcdoy rec_$Byear$Bcdoy"."_$Bchour");
 system("cp -f ics_$Byear$Bcdoy ics_$Byear$Bcdoy"."_$Bchour");
 system("$bin/orb2sp3 orb_$Byear$Bcdoy -sp3 sgg".$Bgwk.$Bgwkd."_$Bchour.sp3 -ctrl cf_net -intv 300");
#
#
######## COPY PDU #######
 if(! -d "$pdudir/$Bgwk") {
 	 system("mkdir $pdudir/$Bgwk");
 }
 chdir("$wrkdir");
 system("cp -f orb_$Byear$Bcdoy"."_$Bchour $pdudir/$Bgwk/");
 system("cp -f par_$Byear$Bcdoy"."_$Bchour $pdudir/$Bgwk/");
 system("cp -f clk_$Byear$Bcdoy"."_$Bchour $pdudir/$Bgwk/");
 system("cp -f rec_$Byear$Bcdoy"."_$Bchour $pdudir/$Bgwk/");
 system("cp -f ics_$Byear$Bcdoy"."_$Bchour $pdudir/$Bgwk/");
 system("cp -f cf_net                      $pdudir/$Bgwk/cf_net_$Byear$Bcdoy"."_$Bchour");
 system("cp -f sgg* $pdudir/$Bgwk/");

($sec_temp,$min_temp,$hour_temp,$day_temp,$mon_temp,$year0_temp,$wday_temp,$yday_temp,$isdst_temp) = gmtime(); 
print "LSQ END TIME is $year0_temp $mon_temp $day_temp $hour_temp $min_temp $sec_temp\n";



### OVERLAP
for(my $ihour = 1; $ihour<3; $ihour++) 
{
 	my $thour = $Bhour - $ihour;
 	my $tmjd  = $Bmjd;
   	if($thour<0) {
   		 $thour += 24;
   		 $tmjd -= 1;
   	}
   	my ($tyear, $tdoy) = mjd2yeardoy($tmjd);
    my ($tgwk,$tgwkd) = mjd2gwkd($tmjd);
 	my ($not_used, $tmonth, $tmonthday) = doy2monthday($tyear, $tdoy);

   	my $tcdoy = sprintf("%03d",$tdoy);
   	my $tchour = sprintf("%02d",$thour);

   	chdir($wrkdir);
   	my $sggsp3_before = "$pdudir/$tgwk/sgg".$tgwk.$tgwkd."_$tchour.sp3";
	if (-e $sggsp3_before)
	{
		if(! -d "$pdudir/$Bgwk/quality") {
 	 		system("mkdir $pdudir/$Bgwk/quality");
		}
		# OBESERVED
		my $overlap_observed_len=$pod_sess*3600 - ($ihour * 3600);
		my $pre_observed_time="sed -i 's/$pre_len/$overlap_observed_len/' cf_net";
		print $pre_observed_time."\n";
		system($pre_observed_time);
		my $overlap_observed_cmd = "$bin/orbfit orb_$Byear$Bcdoy"."_$Bchour -sp3 $sggsp3_before -ctrl cf_net -nofit -trans STRD -exs CERJ -exc G04 > $pdudir/$Bgwk/quality/overlap_$Byear$Bcdoy"."_$Bchour"."_observed";
		print $overlap_observed_cmd."\n";
		system($overlap_observed_cmd);

		my $old_cmonth=sprintf("%2d",$Bmonth);
		my $old_cday=sprintf("%2d",$Bmonthday);
		my $old_chour=sprintf("%2d",$Bhour);
		my $overlap_observed_old="$Byear $old_cmonth $old_cday $old_chour  0   $overlap_observed_len";
		my $now_mon=$mon+1;
		my $new_cmonth=sprintf("%2d",$now_mon);
		my $new_cday=sprintf("%2d",$day);
		my $new_chour=sprintf("%2d",$hour);
		my $overlap_predict_new ="$year $new_cmonth $new_cday $new_chour  0   7200";
		my $sed_cmd="sed -i 's/$overlap_observed_old/$overlap_predict_new/' cf_net";
		print $sed_cmd."\n";
		system($sed_cmd);
		my $overlap_predict_cmd = "$bin/orbfit orb_$Byear$Bcdoy"."_$Bchour -sp3 $sggsp3_before -ctrl cf_net -nofit -trans STRD -exs CERJ -exc G04 > $pdudir/$Bgwk/quality/overlap_$Byear$Bcdoy"."_$Bchour"."_predict";
		print $overlap_predict_cmd."\n";
		system($overlap_predict_cmd);
		last
	}
}


