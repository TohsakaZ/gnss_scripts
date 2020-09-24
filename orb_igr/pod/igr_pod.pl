#!/home/software/perl-5.24.0/bin/perl
 use strict;
 use warnings;
 use Net::FTP;
 use Getopt::Long;
 use File::Copy;
 use File::Slurp qw/read_file/;
 use File::Path qw( make_path );
 use FTP_igs;
 use Libcom;
 use Data::Dumper;
 use File::Basename;
 use Class::Struct;
 use Time;
 use Cwd;

#use threads;

 my $current_dir = getcwd();
 my $work_dir = $current_dir."/../../work";
 
 my $bin = "/home/yuanyongqiang/projects/orb_igr/igr_exe/bin/";
 
 while (1) {
		my ($sec,$min,$hour,$day,$mon,$year0,$wday,$yday,$isdst) = localtime();
		
		#if ($hour > 6 and  $hour < 8) {
		if ($hour > 6 and  $hour < 8) {
			chdir "$current_dir";
			my $cmd_clear_and_cp = "perl $current_dir/clear_and_copy.pl";
			system($cmd_clear_and_cp);
			
			my $year = $year0 + 1900;
			my $cyr = substr($year,2,2);
			my $doy = $yday + 1 - 2; 
			my $cdoy = sprintf("%03d",$doy);
			
			my $nav_dir = $current_dir."/../../nav/$year/$cdoy";
 			system("cp $nav_dir/brd*.* $work_dir/");
 			
		  my $brdm_file = "brdm$cdoy"."0.$cyr"."p";
      if (-e "$work_dir/".substr($brdm_file,0,12)) {
				system("sed -i '/I01/,\$d' $work_dir/".substr($brdm_file,0,12));
				system("sed -i '/I02/,\$d' $work_dir/".substr($brdm_file,0,12));
				system("sed -i '/I03/,\$d' $work_dir/".substr($brdm_file,0,12));
				system("sed -i '/I04/,\$d' $work_dir/".substr($brdm_file,0,12));
				system("sed -i '/I05/,\$d' $work_dir/".substr($brdm_file,0,12));
				system("sed -i '/I06/,\$d' $work_dir/".substr($brdm_file,0,12));
				
				# yqyuan, to delete R14 in brdm files temporarily. 20171014.
				system("sed -i '/R14/,+3d' $work_dir/".substr($brdm_file,0,12));
 			}
 			
 			my $system_perl = $current_dir;
 			my $src = $current_dir."/../../obs/zip";
 			my $dst = $current_dir."/../../obs/mix";
 			my $site_list = "$work_dir/site_list";
 			my $cmd_cp_convert = "perl -I $system_perl $current_dir/cp_convert_obs.pl -year $year -doy $doy -src $src -dst $dst -list $site_list";
 			system($cmd_cp_convert);
 			
			my $year_a = $year+1;
 			my $year_b = $year-1;
 			my $cyr_a =substr($year+1,2,2);
 			my $cyr_b =substr($year-1,2,2);
 			
 			my $year_md=0;
 			my $month_md=0;
 			my $monthday_md=0;
 			($year_md,$month_md,$monthday_md)=doy2monthday($year, $doy);
 			my $month_bf =$month_md-1;
		  if ( $month_bf < 1 ) {
			 	$month_bf = 12;
		  }
		  my $c_month_bf = sprintf("%02d",$month_bf);
		  my $mjd = yeardoy2mjd($year, $doy);
		  my $gwk=0;
		  my $gwkd=0;
		  ($gwk,$gwkd)= mjd2gwkd($mjd);
		  my $bf_month_gwk = $gwk-4;
      
      chdir "$work_dir";
      
      my $obs_dir = $current_dir."/../../obs/mix";
      my $cmd_check_rnxo = "perl -I $system_perl $work_dir/check_rnxo.pl -year $year -doy $doy -obs $obs_dir -list $work_dir/site_list -work $work_dir";
			#system($cmd_check_rnxo);
			
      my $cmd_presrif = $bin."presrif cf -time $year $doy 00 00 86400 -intv 300 -list site_list -snx ftp -rnxo -copy -orb brd+fit -clk brd -tb -bin $bin -sysids GRECJ -scan > tmp/c_presrif";
  		system($cmd_presrif);
  		
 		  my $cmd_oi = $bin."oi cf_net ics_$year$cdoy";
  	  my $cmd_orbfit = $bin."orbfit orb_$year$cdoy -sp3 brd".$gwk.$gwkd."_00.sp3 -ctrl cf_net -ics ics_$year$cdoy";
      system($cmd_oi." > tmp/c_oi_1");
      system($cmd_orbfit." > brd_orig.txt");
      system($cmd_oi." > tmp/c_oi_2");
  
	    my $cmd_tb = "csh ./sh_tb";
      system("chmod 777 $work_dir/sh_tb");
      system($cmd_tb);
     
 		  $obs_dir = $current_dir."/../../obs/mix";
 		  #system("csh $work_dir/sh_filter_log $work_dir/site_list $obs_dir/$year/$cdoy $year $doy");
  	  #system("csh $work_dir/sh_filter_brd $work_dir/brd_orig.txt $work_dir/cf");
  	  system("perl $work_dir/filter_log.pl -year $year -doy $doy -obs $obs_dir/$year/$cdoy/ -list $work_dir/site_list");
  	  system("perl $work_dir/filter_sat.pl -ctrl $work_dir/cf -dif $work_dir/brd_orig.txt");
  
  		system($cmd_presrif);
  		system($cmd_oi." > tmp/c_oi_3");
  		system($cmd_orbfit." > brd_orig.txt");
  		system($cmd_oi." > tmp/c_oi_4");
  
  		my $cmd_lsq = $bin."lsq cf_net -ambcon ";
  		my $cmd_extclk_as = $bin."extclk res_$year$cdoy -out clk_$year$cdoy -type AS";
  		my $cmd_extclk_ar = $bin."extclk res_$year$cdoy -out rec_$year$cdoy -type AR";
  		system($cmd_lsq." no > tmp/c_lsq_1");
  		system($cmd_oi." > tmp/c_oi_5");
 		 	system($cmd_extclk_as." > tmp/c_extclk_as_1");
 			system($cmd_extclk_ar." > tmp/c_extclk_ar_1");
 			system($bin."edtres res_$year$cdoy -jump 80 -bad 80 -nshort 600 -sum sum_$year$cdoy"." > tmp/c_edtres_1");
  
      system($cmd_lsq." no > tmp/c_lsq_2");
  		system($cmd_oi." > tmp/c_oi_6");
  		system($cmd_extclk_as." > tmp/c_extclk_as_2");
  		system($cmd_extclk_ar." > tmp/c_extclk_ar_2");
  		system($bin."edtres res_$year$cdoy -jump 40 -bad 40 -nshort 600 -sum sum_$year$cdoy"." > tmp/c_edtres_2");
  
  		system($cmd_lsq." no > tmp/c_lsq_3");
  		system($cmd_oi." > tmp/c_oi_7");
  		system($cmd_extclk_as." > tmp/c_extclk_as_3");
  		system($cmd_extclk_ar." > tmp/c_extclk_ar_3");
			system($bin."orb2sp3 orb_$year$cdoy -sp3 sgr".$gwk.$gwkd.".sp3_float -ctrl cf_net -intv 300 > tmp/c_orb2sp3_float");
			system("cp $work_dir/clk_$year$cdoy  $work_dir/sgr".$gwk.$gwkd.".clk_float");
			system("cp $work_dir/orb_$year$cdoy  $work_dir/orb_$year$cdoy"."_float");
	
			system($bin."ambfix cf_net > tmp/c_ambfix");
			system($cmd_lsq." yes > tmp/c_lsq_4");
 			system($cmd_oi." > tmp/c_oi_8");
			system($bin."orb2sp3 orb_$year$cdoy -sp3 sgr".$gwk.$gwkd.".sp3_fix -ctrl cf_net -intv 300 > tmp/c_orb2sp3_fix");
			system($cmd_extclk_as." > tmp/c_extclk_as_4");
  		system($cmd_extclk_ar." > tmp/c_extclk_ar_4");
			system("cp $work_dir/clk_$year$cdoy  $work_dir/sgr".$gwk.$gwkd.".clk_fix");
			system("cp $work_dir/orb_$year$cdoy  $work_dir/orb_$year$cdoy"."_fix");
			
			my $pdu_dir = $current_dir."/../../pdu/$gwk";
			mkdir($pdu_dir) if(! -d "$pdu_dir");
			system("mv $work_dir/sgr".$gwk.$gwkd.".sp3_float  $pdu_dir/");
			system("mv $work_dir/sgr".$gwk.$gwkd.".sp3_fix  $pdu_dir/");
			system("mv $work_dir/sgr".$gwk.$gwkd.".clk_float  $pdu_dir/");
			system("mv $work_dir/sgr".$gwk.$gwkd.".clk_fix  $pdu_dir/");
			system("mv $work_dir/sgr".$gwk.$gwkd.".clk_fix  $pdu_dir/");
			system("mv $work_dir/orb_$year$cdoy"."_float  $pdu_dir/");
			system("mv $work_dir/orb_$year$cdoy"."_fix  $pdu_dir/");
			
			sleep 3600
		}
		else {
			sleep 2700
		}
 }
