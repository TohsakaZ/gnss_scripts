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
 my $current_dir = getcwd();

 my $zipobs  = "/home/yuanyongqiang/projects/orb_igr/obs/zip";
 my $mixobs  = "/home/yuanyongqiang/projects/orb_igr/obs/mix/daily";
 my $merged  = "/home/yuanyongqiang/projects/orb_igr/obs/mix/3d";
 my $zipnav  = "/home/yuanyongqiang/projects/orb_igr/nav/zip";
 my $mixnav  = "/home/yuanyongqiang/projects/orb_igr/nav/mix/daily";
 my $wrkdir  = " ";
 my $pdudir  = "/home/yuanyongqiang/projects/orb_igr/pdu";
 my $dcbdata = "/home/yuanyongqiang/projects/orb_igr/dcb";
 my $snxdata = "/home/yuanyongqiang/projects/orb_igr/snx";
 my $sysdata = "/home/yuanyongqiang/projects/orb_igr/sys_data";
 my $list    = $sysdata."/site_list";
 my $bin     = "/data_new01/yuanyongqiang/programs/test_igmas/bin";
 my $quality = "/home/yuanyongqiang/projects/orb_igr/quality";
 
 my $year = $year0 + 1900;
 my $cyr = substr($year,2,2);
 my $doy = $yday + 1 - 1;           ## previous day
 $doy = $doy - 2;                   ## for 3-days POD arcs
 my $cdoy = sprintf("%03d",$doy);
 my $mjd = yeardoy2mjd($year, $doy);
 my $gwk=0;
 my $gwkd=0;
 ($gwk,$gwkd)= mjd2gwkd($mjd);
 if($doy % 2 == 1) {
 		$wrkdir  = "/home/yuanyongqiang/projects/orb_igr/work";
 }
 else {
 		$wrkdir  = "/home/yuanyongqiang/projects/orb_igr/work2";
 }
 
####### CLEAR WRK AND CP SYSTEM FILES #######
 system("rm -rf $wrkdir/*");
 system("cp $sysdata/* $wrkdir/");
 system("cp $dcbdata/* $wrkdir/");
 system("cp $snxdata/* $wrkdir/");
 chdir($wrkdir);
 #system("rm $wrkdir/file_table");
 #system("mv $wrkdir/file_table_supp $wrkdir/file_table");
 system("perl ./split_list.pl -list $wrkdir/site_list -nt 10");
 
####### PREPARE 3D OBS and NAV #######
 ### PREPARE daily OBS and NAV
 for(my $iday=0; $iday<3; $iday++) {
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
    system("perl ./split_list.pl -list $wrkdir/navlist_zip -nt 10");
		system("csh ./sh_unzip_nav $year $xdoy $zipnav/$year/$cxdoy/site $wrkdir/nav/$cxdoy");
		system("rm $wrkdir/navlist_zip*");
		system("ls $wrkdir/nav/$cxdoy/* > $wrkdir/navlist");
		my $brdm_nav_daily = "brdmsite_".sprintf("%02d",$iday+1);
		my $cmd_mergenav = "$bin/check_rnxnav -listfile $wrkdir/navlist -time $year $xdoy 0 24 -ver 3.03 -out $wrkdir/$brdm_nav_daily > ./check_rnxnav.log";
    system("$cmd_mergenav");
    
		my $brdmnav     = "brdm$cxdoy"."0.$cyr"."p";
		my $brdmnav_zip = "brdm$cxdoy"."0.$cyr"."p.Z";
		system("cp $zipnav/$year/$cxdoy/all/$brdmnav_zip $wrkdir/nav/$cxdoy/");
		system("gunzip $wrkdir/nav/$cxdoy/$brdmnav_zip");
		system("ls $wrkdir/nav/$cxdoy/brdm* > $wrkdir/brdlist");
		$brdm_nav_daily = "brdmbrdm_".sprintf("%02d",$iday+1);
		$cmd_mergenav = "$bin/check_rnxnav -listfile $wrkdir/brdlist -time $year $xdoy 0 24 -ver 3.03 -out $wrkdir/$brdm_nav_daily > ./check_rnxnav.log";
    system("$cmd_mergenav");
 }
 ### MERGE 3D OBS
 chdir($wrkdir);
 if(! -d "$wrkdir/3d") {
 	system("mkdir $wrkdir/3d");
 }
 system("rm $wrkdir/3d/$year/$cdoy/*");
 my $cmd_mergeobs = "csh ./sh_merge $year $doy $wrkdir/daily $wrkdir/3d";
 system("$cmd_mergeobs");
 ### MERGE 3D NAV
 chdir($wrkdir);
 my $brdm_nav = "brdm$cdoy"."0.$cyr"."p";
 if(-e "$wrkdir/brdmsite_01" and -e "$wrkdir/brdmsite_02" and -e "$wrkdir/brdmsite_03") {
 	 system("cat $wrkdir/brdmsite_01 $wrkdir/brdmsite_02 $wrkdir/brdmsite_03 > $wrkdir/$brdm_nav");
 }
 if(! -e "$wrkdir/$brdm_nav") {
 	 if(-e "$wrkdir/brdmbrdm_01" and -e "$wrkdir/brdmbrdm_02" and -e "$wrkdir/brdmbrdm_03") {
 	 		system("cat $wrkdir/brdmbrdm_01 $wrkdir/brdmbrdm_02 $wrkdir/brdmbrdm_03 > $wrkdir/$brdm_nav");
   }
 }


####### PRE #######
 chdir("$wrkdir");
 mkdir("$wrkdir/tmp");
 my $cmd_presrif = "$bin/presrif cf -time $year $doy 00 00 259200 -intv 300 -list site_list -snx ftp -rnxo -copy -orb brd+fit -clk brd -tb -bin $bin/ -sysids GRECJ  -scan > tmp/c_presrif";
 my $cmd_oi = "$bin/oi cf_net ics_$year$cdoy";
 my $cmd_orbfit = "$bin/orbfit orb_$year$cdoy -sp3 brd".$gwk.$gwkd."_00.sp3 -ctrl cf_net -ics ics_$year$cdoy";
 system($cmd_presrif);
 system($cmd_oi." > tmp/c_oi_1");
 system($cmd_orbfit." > brd_org_1.txt");
 system($cmd_oi." > tmp/c_oi_2");
 #system("csh $wrkdir/sh_filter_brd $wrkdir/brd_org_1.txt $wrkdir/cf");
 system("perl ./filter_brd.pl -ctrl $wrkdir/cf -fit $wrkdir/brd_org_1.txt -nav $wrkdir/$brdm_nav");
 system($cmd_presrif);
 system($cmd_oi." > tmp/c_oi_3");
 system($cmd_orbfit." > brd_org_2.txt");
 system($cmd_oi." > tmp/c_oi_4");
 
 
 ####### Turboedit #######
 system("mkdir -p $wrkdir/log") if (! -d "$wrkdir/log");
 system("mkdir -p $wrkdir/log_tb") if (! -d "$wrkdir/log_tb");
 system("perl -pi -e 's/-time/-namb 6  -time/g' $wrkdir/sh_tb_01");
 system("perl -pi -e 's/-time/-namb 6  -time/g' $wrkdir/sh_tb_02");
 system("perl -pi -e 's/-time/-namb 6  -time/g' $wrkdir/sh_tb_03");
 system("perl -pi -e 's/-time/-namb 6  -time/g' $wrkdir/sh_tb_04");
 system("perl -pi -e 's/-time/-namb 6  -time/g' $wrkdir/sh_tb_05");
 system("perl -pi -e 's/-time/-namb 6  -time/g' $wrkdir/sh_tb_06");
 system("perl -pi -e 's/-time/-namb 6  -time/g' $wrkdir/sh_tb_07");
 system("perl -pi -e 's/-time/-namb 6  -time/g' $wrkdir/sh_tb_08");
 system("perl -pi -e 's/-time/-namb 6  -time/g' $wrkdir/sh_tb_09");
 system("perl -pi -e 's/-time/-namb 6  -time/g' $wrkdir/sh_tb_10");
 my $cmd_tb = "csh ./sh_tb";
 system("chmod 777 $wrkdir/sh_tb");
 system($cmd_tb);
 
 
 ####### Check log files #######
 system("cp  $wrkdir/log/*  $wrkdir/log_tb/");
 system("perl $wrkdir/filter_log.pl -year $year -doy $doy -obs $wrkdir/3d/$year/$cdoy/ -list $wrkdir/site_list");


####### LSQ ITER #######
 my $cmd_lsq = "$bin/lsq cf_net -ambcon ";
 my $cmd_extclk_as = "$bin/extclk res_$year$cdoy -out clk_$year$cdoy -type AS";
 my $cmd_extclk_ar = "$bin/extclk res_$year$cdoy -out rec_$year$cdoy -type AR";
 
 my $error_occured = 1;
 while($error_occured == 1)
 {
   system("rm $wrkdir/log/*");
   system("cp $wrkdir/log_tb/*  $wrkdir/log/");
   system($cmd_presrif);
   system($cmd_oi." > tmp/c_oi_3");
   system($cmd_orbfit." > brd_org_2.txt");
   system($cmd_oi." > tmp/c_oi_4");
   
   ## set ref clock
   my $cmd_set_ref_clk = "perl $wrkdir/set_reference_clock.pl -cf $wrkdir/cf_net";
   system($cmd_set_ref_clk);
   
   system($cmd_lsq." no > tmp/c_lsq_1");
   system($cmd_oi." > tmp/c_oi_5");
   system($cmd_extclk_as." > tmp/c_extclk_as_1");
   system($cmd_extclk_ar." > tmp/c_extclk_ar_1");
   system("$bin/edtres res_$year$cdoy -jump 80 -bad 80 -nshort 600 -sum sum_$year$cdoy > tmp/c_edtres_1");
   $error_occured = filter_res("$wrkdir/res_$year$cdoy", "$wrkdir/tmp/c_edtres_1", "$wrkdir/cf", "$wrkdir/site_list");
 }
 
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
 if(! -d "$pdudir/$gwk") {
 		system("mkdir $pdudir/$gwk");
 }
 system("cp -f orb_$year$cdoy"."_* $pdudir/$gwk/");
 system("cp -f par_$year$cdoy"."_* $pdudir/$gwk/");
 system("cp -f clk_$year$cdoy* $pdudir/$gwk/");
 system("cp -f sgg* $pdudir/$gwk/");

### OVERLAPPING COMPARISON
 my $gwk_cpr=0;
 my $gwkd_cpr=0;
 ($gwk_cpr,$gwkd_cpr)= mjd2gwkd($mjd-1);
 my $sgg_fix = "sgg$gwk_cpr$gwkd_cpr".".sp3_fix";
 my $cmd_cpr = "$bin/orbfit orb_$year$cdoy"."_fix -sp3 $pdudir/$gwk_cpr/$sgg_fix -ctrl cf_net -nofit -trans STRD -exs CERJ > $quality/overlap_$year$cdoy"."_2days_fixg";
 system($cmd_cpr);
 ($gwk_cpr,$gwkd_cpr)= mjd2gwkd($mjd-2);
 $sgg_fix = "sgg$gwk_cpr$gwkd_cpr".".sp3_fix";
 $cmd_cpr = "$bin/orbfit orb_$year$cdoy"."_fix -sp3 $pdudir/$gwk_cpr/$sgg_fix -ctrl cf_net -nofit -trans STRD -exs CERJ > $quality/overlap_$year$cdoy"."_1days_fixg";
 system($cmd_cpr);
### SLR VALIDATION
 my $cmd_slr = "$bin/slromc cf_net > tmp/c_slromc"; 
 system($cmd_slr);
 system("cp $wrkdir/_slr $quality/slr_$year$cdoy");


sub filter_res {
 my ($res, $c_edtres, $cf, $site_list) = @_;
 my $ext_satlist  = "SAT:";
 my $ext_sitelist = "STA:";
 my @satlist = ();
 my $nsats = 0;
 my @stalist = ();
 my $nstas = 0;
 my $error_occured = 0;
 open (my $FIDRES, "<", $res) or die ;
 while (<$FIDRES>) {
 		my $line = $_;
 		if(substr($line,0,1) eq " ") {
 			last;
 		}
 		else {
 			if($line =~ /$ext_satlist/) {
 				my $t_nsat = int((length($line) - 1 - 3) / 4);
 				for(my $ix = 1; $ix <= $t_nsat; $ix ++) {
 					push @satlist, substr($line, $ix*4+1, 3);
 					$nsats = $nsats + 1;
 				}
 			}
 			if($line =~ /$ext_sitelist/) {
 				my $t_nsta = int((length($line) - 1 - 3) / 5);
 				for(my $iy = 1; $iy <= $t_nsta; $iy ++) {
 					push @stalist, substr($line, $iy*5, 4);
 					$nstas = $nstas + 1;
 				}
 			}
 		}
 }
 close $FIDRES;
 
 #print @satlist;
 #print @stalist;
 
 my $line1 = " \n";
 my $line2 = " \n";
 my $line3 = " \n";
 open (my $FID, "<", $c_edtres) or die ;
 while (<$FID>) {
 	 $line1 = $line2;
 	 $line2 = $line3;
 	 $line3 = $_;
 	 my $ext_ERROR = "ERROR: read data";
 	 if($line1 =~ /$ext_ERROR/) {
 	 	 my $epoch = substr($line2, 5, 7);
 	 	 my $isite = substr($line2,13, 4);
 	 	 my $isat  = substr($line2,18, 4);
 	 	 my $csite = $stalist[$isite-1];
 	 	 my $csite_lc = lc($csite);
 	 	 my $csat  = $satlist[$isat-1];
 	 	 $error_occured = 1;
 	 	 print "ERROR RES: SITE = $csite, SAT = $csat\n";
 	 	 my $cmd_del = "sed -i '/$csite/d' $cf";
 	 	 system("$cmd_del");
 	 	 $cmd_del = "sed -i '/$csat/d' $cf";
 	 	 system("$cmd_del");
 	 	 $cmd_del = "sed -i '/$csite_lc/d' $site_list";
 	 	 system("$cmd_del");
 	 }
 }
 close $FID;
 
 return $error_occured;
}