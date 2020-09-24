#!/home/software/perl-5.24.0/bin/perl

 package Pod_qc;
 
 use strict;
 use warnings;
 use Net::FTP;
 use Getopt::Long;
 use File::Copy;
 use File::Path qw( make_path );
 use Data::Dumper;
 use File::Basename;
 use Class::Struct;
 use Time;
 use POSIX;
 use Scalar::Util qw(looks_like_number);

 require Exporter;
 our @ISA       = qw(Exporter);
 our @EXPORT_OK = qw ( filter_brd filter_log set_reference_clock filter_res filter_res_elaborate 
                       cal_mean_rms_std getocc getmaxocc check_rnxo_crude read_rec_info add_rec_info
                       read_and_check_rnxo_crude check_fid_glonass add_satinfo split_list upd_slr
                       read_log_file max_min dlt_notcoded_glo get_rinex_version dlt_glonass
                     );
 our @EXPORT    = @EXPORT_OK;

## filter_brd($ctrl,$fit,$nav);
## $ctrl : cf
## $fit  : brd_orig_1.txt
## $nav  : brdm-DDD-0.-YY-p
sub filter_brd {
	
	my ($ctrl,$fit,$nav) = @_;
	
 my $ctrl_save = $ctrl."_save";
 my $nav_save  = $nav."_save";
 system("cp $ctrl $ctrl_save");
 system("cp $nav  $nav_save");
 
 my @csat = ();
 my @indc = ();
 my $nsat = 0;
 my $unit_weight = 0;
 my $nbad = 0;
 my @badsat = ();
 
 my $fid;
 open($fid, " < $fit");
 my $line1 = " ";
 my $line2 = " ";
 my $line3 = " ";
 my $line4 = " ";
 while(<$fid>) {
 	 $line1 = $line2;
 	 $line2 = $line3;
 	 $line3 = $line4;
	 $line4 = $_;
	 my $ext1 = "                SAT";
	 my $ext2 = " Unit weight sigma0";
	 my $ext3 = "PRN";
	 my $ext4 = "RMS";
 	 my $bad_ext = "\*";
 	 if($line1 =~ /$ext1/) {
 	 		if($line2 =~ /$ext2/) {
 	 			if($line3 =~ /$ext3/) {
 	 				if($line4 =~ /$ext4/) {
# 	 					print "$line1";
# 	 					print "$line2";
# 	 					print "$line3";
# 	 					print "$line4";
						$unit_weight = substr($line2, 21, 11);
 	 					# "\n" is one character
 	 					$nsat = int((length($line3) - 1 - 8) / 4);
 	 					for(my $isat=1; $isat<=$nsat;$isat++) {
 	 						push @csat, substr($line3, $isat*4+5, 3);
 	 						push @indc, substr($line4, $isat*4+4, 4);
 	 						if(substr($line4, $isat*4+4, 4) eq "****") {
 	 							$nbad = $nbad + 1;
 	 							push @badsat, substr($line3, $isat*4+5, 3);
 	 						}
 	 					}
 	 				}
 	 			}
 	 		}
 	 }
 }
 close $fid;
 
 print "Total      : $nsat\n";
 print "Unit Weight: $unit_weight\n";
 print "PRN";
 print "   ";
 print "INDC";
 print "\n";
 
 for(my $jsat=1; $jsat<=$nsat;$jsat++) {
 		print $csat[$jsat-1];
 	 	print "   ";
 	 	print $indc[$jsat-1];
 	 	print "\n";
 }
 print "Total Removed: ";
 for(my $ksat=1; $ksat<=$nbad;$ksat++) {
 	  my $this_sat = $badsat[$ksat-1];
 		print $this_sat;
 	 	print " ";
 	 	my $cmd_del = "";
 	 	my $glonass_id = "R";
 	 	if($this_sat =~ /$glonass_id/) {
 	 		$cmd_del = "sed -i '/$this_sat/,+3d' $nav";
 	 	}
 	 	else {
 	 		$cmd_del = "sed -i '/$this_sat/,+7d' $nav";
 	 	}
 	 	#print "$cmd_del\n";
 	 	system("$cmd_del");
 	 	$cmd_del = "sed -i '/$this_sat/d' $ctrl";
 	 	#print "$cmd_del\n";
 	 	system("$cmd_del");
 }
 print "\n";
}

## filter_log($year,$doy,$dirrnxo,$site_list);   	 
## $year : 2019
## $doy  : 296
## $dirrnxo: /home/yuanyongqiang/projects/orb_igr/work2/3d/2019/296/
## $site_list: site_list
sub filter_log {   	
	
	my ($year,$doy,$dirrnxo,$logdir,$site_list) = @_;
	 
 my $cdoy = sprintf("%03d",$doy);
 my $cyr = substr($year,2,2);
   	 
  if(! opendir (DIR, $dirrnxo) ) { 
	  print  "***ERROR($0): cannot open $dirrnxo \n";
	  my $status = -1;
	  goto EXIT;
  }

  my $tmp = $cdoy."0.".$cyr."o_log";

  my @sites=();
  my @badsites =();
  while (my $f = readdir(DIR)) {
     if ($f =~ m/(....)$tmp/) {
		 my $mygood = " SUMTB1    ".$1." GOOD";
		 my $ff = $dirrnxo.$f;
		 print "$ff\n";
		 my $ifound = 0;
		 open (my $INPFILE, "<", $ff) or die ;
		 while (<$INPFILE>) {
			 if ($_ =~ m/^$mygood/) { 
				 $ifound = 1 if ($_ =~ m/^$mygood/) ;
				 last;
			 }
		 }
		 close($INPFILE);
		 push @sites, $1 if($ifound eq 1);
     push @badsites, $1 if($ifound ne 1);
	 }	 
  }
  closedir(DIR);
 
 # Adde by chen (for optimization of  turboedit)
 my @uniqsites;

 foreach my $var (@sites){
    if (! grep(/$var/, @uniqsites)){
        push(@uniqsites, $var);
    }
 }
 
  my $nsites = scalar @uniqsites;
  my $nbad   = scalar @badsites;
  print "Stations with valid log-file: $nsites\n", join(" ",@uniqsites), "\n";
  print "Bad stations that has been deleted by Turboedit : $nbad\n", join(" ",@badsites),"\n";
  
  foreach my $rmsite (@badsites) {
  	system("sed -i '/$rmsite/d' $site_list");
  	my $rmofile = "$dirrnxo/$rmsite$cdoy"."0.".$cyr."o";
  	my $rmorigfile = "$dirrnxo/$rmsite$cdoy"."0.".$cyr."o.orig";
  	my $rmlogfile = "$dirrnxo/$rmsite$cdoy"."0.".$cyr."o_log";
  	my $rmcsfile  = "$logdir/$rmsite$cdoy"."0.".$cyr."o.log";
  	system("rm $rmofile");
  	system("rm $rmorigfile");
  	system("rm $rmlogfile");
  	system("rm $rmcsfile");
  }
  
EXIT:

}
 
## my $error_occured = filter_res($res, $c_edtres, $cf, $site_list);
## $res        : res_2019296
## $c_edtres   : c_edtres_1
## $cf         : cf
## $site_list  : site_list
sub filter_res {
 my ($res, $c_edtres, $c_extclk_ar, $c_extclk_as, $cf, $site_list) = @_;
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
 
 $line1 = " \n";
 $line2 = " \n";
 open ($FID, "<", $c_extclk_ar) or die ;
 while (<$FID>) {
 	 $line1 = $line2;
 	 $line2 = $_;
 	 my $ext_ERROR = "ERROR: read data";
 	 my $ext_sat_clk = "SATCLK";
 	 my $ext_rec_clk = "RECCLK";
 	 if($line1 =~ /$ext_ERROR/) {
 	 	 my $isite = substr($line2,20, 4);
 	 	 my $isat  = substr($line2,25, 4);
 	 	 if($line2 =~ /$ext_sat_clk/) {
 	 	 	 my $csat  = $satlist[$isat-1];
 	 	   $error_occured = 1;
 	 	   print "ERROR RES: SAT = $csat\n";
 	 	   my $cmd_del = "sed -i '/$csat/d' $cf";
 	 	 	 system("$cmd_del");
 	 	 }
 	 	 if($line2 =~ /$ext_rec_clk/) {
 	 	 	 my $csite = $stalist[$isite-1];
 	 	   my $csite_lc = lc($csite);
 	 	   $error_occured = 1;
 	 	   print "ERROR RES: SITE = $csite\n";
 	 	   my $cmd_del = "sed -i '/$csite/d' $cf";
 	 	   system("$cmd_del");
 	 	   $cmd_del = "sed -i '/$csite_lc/d' $site_list";
 	 	   system("$cmd_del");
 	 	 }
 	 }
 }
 close $FID;
 
 $line1 = " \n";
 $line2 = " \n";
 open ($FID, "<", $c_extclk_as) or die ;
 while (<$FID>) {
 	 $line1 = $line2;
 	 $line2 = $_;
 	 my $ext_ERROR = "ERROR: read data";
 	 my $ext_sat_clk = "SATCLK";
 	 my $ext_rec_clk = "RECCLK";
 	 if($line1 =~ /$ext_ERROR/) {
 	 	 my $isite = substr($line2,20, 4);
 	 	 my $isat  = substr($line2,25, 4);
 	 	 if($line2 =~ /$ext_sat_clk/) {
 	 	 	 my $csat  = $satlist[$isat-1];
 	 	   $error_occured = 1;
 	 	   print "ERROR RES: SAT = $csat\n";
 	 	   my $cmd_del = "sed -i '/$csat/d' $cf";
 	 	 	 system("$cmd_del");
 	 	 }
 	 	 if($line2 =~ /$ext_rec_clk/) {
 	 	 	 my $csite = $stalist[$isite-1];
 	 	   my $csite_lc = lc($csite);
 	 	   $error_occured = 1;
 	 	   print "ERROR RES: SITE = $csite\n";
 	 	   my $cmd_del = "sed -i '/$csite/d' $cf";
 	 	   system("$cmd_del");
 	 	   $cmd_del = "sed -i '/$csite_lc/d' $site_list";
 	 	   system("$cmd_del");
 	 	 }
 	 }
 }
 close $FID;
 
 return $error_occured;
}

## my ($nsites_removed,$nsats_removed) = filter_res_elaborate($res, $cf, $site_list, $pcrms_threshold, $lcrms_threshold, $sigma_threshold)
sub filter_res_elaborate {
 
 my ($res, $cf, $site_list, $pcrms_threshold, $lcrms_threshold, $sigma_threshold) = @_;
 
 if($sigma_threshold == 0) {
 	 $sigma_threshold = 5;
 }
 #my $error_occured = filter_res($res, $cf, $site_list);
 #print "$error_occured\n";
 
#sub filter_res {
 #my ($res, $cf, $site_list) = @_;
 
 my $nsites_removed = 0;
 my $nsats_removed  = 0;
 my @removed_sites  = ();
 my @removed_sats   = ();
 
 my $ext_satlist  = "SAT:";
 my $ext_sitelist = "STA:";
 my $ext_res      = "RES  ";
 my $ext_sigma    = "Sigma :";
 my @satlist = ();
 my $nsats = 0;
 my @stalist = ();
 my $nstas = 0;
 my $error_occured = 0;
 my $current_epoch = 0;
 my @mat_pcres  = ();
 my @mat_lcres  = ();
 my @mat_satids = ();
 my @mat_staids = ();
 my $nresres_thisepoch = 0;
 
 my @possilbe_pc_sites = ();
 my @possilbe_lc_sites = ();
 my @possilbe_pc_sats  = ();
 my @possilbe_lc_sats  = ();
 my @possilbe_pc_sites_epoch = ();
 my @possilbe_lc_sites_epoch = ();
 my @possilbe_pc_sats_epoch  = ();
 my @possilbe_lc_sats_epoch  = ();
 my @max_pc_sites = ();
 my @max_lc_sites = ();
 my @max_pc_sats  = ();
 my @max_lc_sats  = ();
 
 open (my $FIDRES, "<", $res) or die ;
 while (<$FIDRES>) {
 	  my $line = $_;
 	  
 	  ### Residual Header
 	  if($line =~ /$ext_sigma/) {
 	  	my $sigma = substr($line,7,11);
 	  	if($sigma < $sigma_threshold) {
 	  		last;
 	  	}
 	  	else {
 	  		if($pcrms_threshold == 0) {
 	  			if($sigma < 20) {
 	  				$pcrms_threshold = 10;
 	  		  }
 	  		  else {
 	  		  	$pcrms_threshold = $sigma/2;
 	  		  }
 	  		}
 	  		if($lcrms_threshold == 0) {
 	  			if($sigma < 20) {
 	  				$lcrms_threshold = 100;
 	  			}
 	  			else {
 	  				$lcrms_threshold = 200;
 	  			}
 	  		}
 	  		$lcrms_threshold = $lcrms_threshold/100;
 	  	}
 	  }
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
 		
 		### Residual Records
 		if($line =~ /$ext_res/) {
 			my $this_epoch = substr($line,3 ,8);
 			if($current_epoch != $this_epoch) {
 				$current_epoch = $this_epoch;
 			}
     	 ### An Epoch
			 @mat_pcres  = ();
			 @mat_lcres  = ();
			 @mat_satids = ();
			 @mat_staids = ();
			 $nresres_thisepoch = 0;
     	 while($line =~ /$ext_res/) {
		 	   my $this_site  = substr($line,11,5);
		 	   my $this_sat   = substr($line,16,5);
		 	   my $this_lcres = substr($line,40,12);
		 	   my $this_pcres = substr($line,66,12);
		 	   if(looks_like_number($this_lcres)) {
		 	   	 ;
		 	   }
		 	   else {
		 	   	 $this_lcres = 100000000.000;
		 	   }
		 	   if(looks_like_number($this_pcres)) {
		 	   	 ;
		 	   }
		 	   else {
		 	   	 $this_pcres = 100000000.000;
		 	   }
		 	   push @mat_pcres,  $this_pcres;
	 	  	 push @mat_lcres,  $this_lcres;
	 	  	 push @mat_satids, $this_sat;
	 	  	 push @mat_staids, $this_site;
	 	  	 $nresres_thisepoch ++;
	 	  	 $line = <$FIDRES>;
	 	  	 if(defined($line)) {
	 	  	 }
	 	  	 else {
	 	  	 	 $line = "XXX";
	 	  	 }
     	 }
     	 
     	 ## PC/LC residuals by sites
     	 my $most_possible_site_lc = 0;
 	  	 my $most_possible_site_pc = 0;
 	  	 my $max_site_lc_rms = 0;
 	  	 my $max_site_pc_rms = 0;
     	 for(my $isite = 1; $isite <= $nstas; $isite ++) {
 	  			my @pcres_this_site = ();
 	  			my @lcres_this_site = ();
 	  			my $nres_this_site = 0;
 	  			
 	  			for(my $ires = 0; $ires < $nresres_thisepoch; $ires ++) {
 	  				if($mat_staids[$ires] == $isite) {
 	  					push @pcres_this_site, $mat_pcres[$ires];
 	  					push @lcres_this_site, $mat_lcres[$ires];
 	  					$nres_this_site ++;
 	  				}
 	  			}
 	  			### RMS and STD of @pcres_this_site, @lcres_this_site
 	  			if($nres_this_site >= 3) {
	 	  			my ($ave_pcres_this_site,$rms_pcres_this_site,$std_pcres_this_site) = cal_mean_rms_std(@pcres_this_site); # ?
	 	  			if($rms_pcres_this_site > $pcrms_threshold ) {
	 	  				if($rms_pcres_this_site > $max_site_pc_rms) {
	 	  					$max_site_pc_rms = $rms_pcres_this_site;
	 	  					$most_possible_site_pc = $isite;
	 	  				}
	 	  			}
	 	  			my ($ave_lcres_this_site,$rms_lcres_this_site,$std_lcres_this_site) = cal_mean_rms_std(@lcres_this_site); # ?
	 	  			if($rms_lcres_this_site > $lcrms_threshold ) {
	 	  				if($rms_lcres_this_site > $max_site_lc_rms) {
	 	  					$max_site_lc_rms = $rms_lcres_this_site;
	 	  					$most_possible_site_lc = $isite;
	 	  				}
	 	  			} 
 	  		  }
 	  	 }
 	  	 if($most_possible_site_lc>0) {
 	  	 	 push @possilbe_lc_sites,$most_possible_site_lc;
 	  	 	 push @possilbe_lc_sites_epoch,$this_epoch;
 	  	 	 push @max_lc_sites,$max_site_lc_rms;
 	  	 }
 	  	 if($most_possible_site_pc>0) {
 	  	 	 push @possilbe_pc_sites,$most_possible_site_pc;
 	  	 	 push @possilbe_pc_sites_epoch,$this_epoch;;
 	  	 	 push @max_pc_sites,$max_site_pc_rms;
 	  	 }
 	  	 
 	  	 ## PC/LC residuals by sats
 	  	 my $most_possible_sat_lc = 0;
 	  	 my $most_possible_sat_pc = 0;
 	  	 my $max_sat_lc_rms = 0;
 	  	 my $max_sat_pc_rms = 0;
 	  	 for(my $isat = 1; $isat <= $nsats; $isat ++) {
 	  			my @pcres_this_sat = ();
 	  			my @lcres_this_sat = ();
 	  			my $nres_this_sat = 0;
 	  			
 	  			for(my $jres = 0; $jres < $nresres_thisepoch; $jres ++) {
 	  				if($mat_satids[$jres] == $isat) {
 	  					push @pcres_this_sat, $mat_pcres[$jres];
 	  					push @lcres_this_sat, $mat_lcres[$jres];
 	  			    $nres_this_sat ++;
 	  				}
 	  			}
 	  			### RMS and STD of @pcres_this_sat, @lcres_this_sat
 	  			if($nres_this_sat >= 3) {
	 	  			my ($ave_pcres_this_sat,$rms_pcres_this_sat,$std_pcres_this_sat) = cal_mean_rms_std(@pcres_this_sat); # ?
	 	  			if($rms_pcres_this_sat > $pcrms_threshold ) {
	 	  				if($rms_pcres_this_sat > $max_sat_pc_rms) {
	 	  					$max_sat_pc_rms = $rms_pcres_this_sat;
	 	  					$most_possible_sat_pc = $isat;
	 	  				}
	 	  			}
	 	  			my ($ave_lcres_this_sat,$rms_lcres_this_sat,$std_lcres_this_sat) = cal_mean_rms_std(@lcres_this_sat); # ?
	 	  			if($rms_lcres_this_sat > $lcrms_threshold ) {
	 	  				if($rms_lcres_this_sat > $max_sat_lc_rms) {
	 	  					$max_sat_lc_rms = $rms_lcres_this_sat;
	 	  					$most_possible_sat_lc = $isat;
	 	  				}
	 	  			}
 	  		  }
 	  	 }
 	  	 if($most_possible_sat_lc>0) {
 	  	 	 push @possilbe_lc_sats,$most_possible_sat_lc;
 	  	 	 push @possilbe_lc_sats_epoch,$this_epoch;
 	  	 	 push @max_lc_sats,$max_sat_lc_rms;
 	  	 }
 	  	 if($most_possible_sat_pc>0) {
 	  	 	 push @possilbe_pc_sats,$most_possible_sat_pc;
 	  	 	 push @possilbe_pc_sats_epoch,$this_epoch;;
 	  	 	 push @max_pc_sats,$max_sat_pc_rms;
 	  	 }
 		}
 }
 close $FIDRES;
  
# my @possilbe_pc_sites = ();
# my @possilbe_lc_sites = ();
# my @possilbe_pc_sats  = ();
# my @possilbe_lc_sats  = ();
# my @possilbe_pc_sites_epoch = ();
# my @possilbe_lc_sites_epoch = ();
# my @possilbe_pc_sats_epoch  = ();
# my @possilbe_lc_sats_epoch  = ();
# my @max_pc_sites = ();
# my @max_lc_sites = ();
# my @max_pc_sats  = ();
# my @max_lc_sats  = ();
#### First PC then LC;
#### One sat with maximum PC/LC res
#### One sites with maximun PC/LC res and one most frequent sites
# firstly PC Residuals
 
 my $max_value_ratio_threshold  = 0.10;
 my $max_frequ_ratio_threshold  = 0.30;
 my $smax_frequ_ratio_threshold = 0.15;
 
 my $ixpcres = 0; 
 my $ixlcres = 0; 
 my $max_pc_site_all = 0;
 my $max_pc_site_all_pos = 0;
 my $max_lc_site_all = 0;
 my $max_lc_site_all_pos = 0;
 my $max_pc_sat_all = 0;
 my $max_pc_sat_all_pos = 0;
 my $max_lc_sat_all = 0;
 my $max_lc_sat_all_pos = 0;
 ## maximum PC sites
 for($ixpcres=0; $ixpcres< $#max_pc_sites + 1; $ixpcres++) {
 	 if($max_pc_site_all < $max_pc_sites[$ixpcres]) {
 	 	 $max_pc_site_all = $max_pc_sites[$ixpcres];
 	 	 $max_pc_site_all_pos = $possilbe_pc_sites[$ixpcres];
 	 }
 }
 ## maximum PC sats
 for($ixpcres=0; $ixpcres< $#max_pc_sats + 1; $ixpcres++) {
 	 if($max_pc_sat_all < $max_pc_sats[$ixpcres]) {
 	 	 $max_pc_sat_all = $max_pc_sats[$ixpcres];
 	 	 $max_pc_sat_all_pos = $possilbe_pc_sats[$ixpcres];
 	 }
 }
 ## maximum LC sites
 for($ixlcres=0; $ixlcres< $#max_lc_sites + 1; $ixlcres++) {
 	 if($max_lc_site_all < $max_lc_sites[$ixlcres]) {
 	 	 $max_lc_site_all = $max_lc_sites[$ixlcres];
 	 	 $max_lc_site_all_pos = $possilbe_lc_sites[$ixlcres];
 	 }
 }
 ## maximum LC sats
 for($ixlcres=0; $ixlcres< $#max_lc_sats + 1; $ixlcres++) {
 	 if($max_lc_sat_all < $max_lc_sats[$ixlcres]) {
 	 	 $max_lc_sat_all = $max_lc_sats[$ixlcres];
 	 	 $max_lc_sat_all_pos = $possilbe_lc_sats[$ixlcres];
 	 }
 }
### if $occ >= $max_value_ratio_threshold ?
 ## maximum PC sites
 if($max_pc_site_all_pos != 0) {
 	 my ($occ,$occ_per) = getocc(@possilbe_pc_sites,$max_pc_site_all_pos);
 	 if($occ_per >= $max_value_ratio_threshold) {
	 	 if( grep { $_ eq $max_pc_site_all_pos } @removed_sites) {
	 	 	 ;
		 }
		 else {
		 	 $nsites_removed = $nsites_removed + 1; 
		 	 push @removed_sites, $max_pc_site_all_pos;
		 }
	 }
 }
 ## maximum PC sats
 if($max_pc_sat_all_pos != 0) {
 	 my ($occ,$occ_per) = getocc(@possilbe_pc_sats,$max_pc_sat_all_pos);
 	 if($occ_per >= $max_value_ratio_threshold) {
	 	 if( grep { $_ eq $max_pc_sat_all_pos } @removed_sats) {
	 	 	 ;
		 }
		 else {
		 	 $nsats_removed = $nsats_removed + 1; 
		 	 push @removed_sats, $max_pc_sat_all_pos;
		 }
	 }
 }
 ## maximum LC sites
 if($max_lc_site_all_pos != 0) {
 	 my ($occ,$occ_per) = getocc(@possilbe_lc_sites,$max_lc_site_all_pos);
 	 if($occ_per >= $max_value_ratio_threshold) {
	 	 if( grep { $_ eq $max_lc_site_all_pos } @removed_sites) {
	 	 	 ;
		 }
		 else {
		 	 $nsites_removed = $nsites_removed + 1; 
		 	 push @removed_sites, $max_lc_site_all_pos;
		 }
	 }
 }
 ## maximum LC sats
 if($max_lc_sat_all_pos != 0) {
 	 my ($occ,$occ_per) = getocc(@possilbe_lc_sats,$max_lc_sat_all_pos);
 	 if($occ_per >= $max_value_ratio_threshold) {
	 	 if( grep { $_ eq $max_lc_sat_all_pos } @removed_sats) {
	 	 	 ;
		 }
		 else {
		 	 $nsats_removed = $nsats_removed + 1; 
		 	 push @removed_sats, $max_lc_sat_all_pos;
		 }
	 }
 }
 
### Maximum frequency sites
 my ($max_occ_site_pc,$max_occ_site_pc_pos,$smax_occ_site_pc,$smax_occ_site_pc_pos) = getmaxocc(@possilbe_pc_sites);
 my ($max_occ_site_lc,$max_occ_site_lc_pos,$smax_occ_site_lc,$smax_occ_site_lc_pos) = getmaxocc(@possilbe_lc_sites);
 my ($max_occ_sat_pc, $max_occ_sat_pc_pos, $smax_occ_sat_pc, $smax_occ_sat_pc_pos)  = getmaxocc(@possilbe_pc_sats);
 my ($max_occ_sat_lc, $max_occ_sat_lc_pos, $smax_occ_sat_lc, $smax_occ_sat_lc_pos)  = getmaxocc(@possilbe_lc_sats);
 
 if($max_occ_site_pc > $max_frequ_ratio_threshold and $smax_occ_site_pc < $max_occ_site_pc/2) {
 	 if( grep { $_ eq $max_occ_site_pc_pos } @removed_sites) {
 	 	 ;
	 }
	 else {
	 	 $nsites_removed = $nsites_removed + 1; 
		 push @removed_sites, $max_occ_site_pc_pos;
	 }
 }
 if($max_occ_site_lc > $max_frequ_ratio_threshold and $smax_occ_site_lc < $max_occ_site_lc/2) {
 	 if( grep { $_ eq $max_occ_site_lc_pos } @removed_sites) {
 	 	 ;
	 }
	 else {
	 	 $nsites_removed = $nsites_removed + 1; 
		 push @removed_sites, $max_occ_site_lc_pos;
	 }
 }
 if($max_occ_sat_pc > $max_frequ_ratio_threshold and $smax_occ_sat_pc < $max_occ_sat_pc/2) {
 	 if( grep { $_ eq $max_occ_sat_pc_pos } @removed_sats) {
 	 	 ;
	 }
	 else {
	 	 $nsats_removed = $nsats_removed + 1; 
		 push @removed_sats, $max_occ_sat_pc_pos;
	 }
 }
 if($max_occ_sat_lc > $max_frequ_ratio_threshold and $smax_occ_sat_lc < $max_occ_sat_lc/2) {
 	 if( grep { $_ eq $max_occ_sat_lc_pos } @removed_sats) {
 	 	 ;
	 }
	 else {
	 	 $nsats_removed = $nsats_removed + 1; 
		 push @removed_sats, $max_occ_sat_lc_pos;
	 }
 }
 
 if($nsats_removed > 0) {
	 foreach my $ixremoved_sat (@removed_sats) {
	 	 my $this_removed_sat = $satlist[$ixremoved_sat-1];
	 	 print "Removed SAT: POS = $ixremoved_sat, PRN = $this_removed_sat\n";
	   my $cmd_del_sat = "sed -i '/$this_removed_sat/d' $cf";
	   system($cmd_del_sat);
	 }
 }
 if($nsites_removed > 0) {
	 foreach my $ixremoved_site (@removed_sites) {
	 	 my $this_removed_site = lc($stalist[$ixremoved_site-1]);
	 	 print "Removed STA: POS = $ixremoved_site, STA = $this_removed_site\n";
	 	 my $cmd_del_site = "sed -i '/$this_removed_site/d' $site_list";
	   system($cmd_del_site);
	 }
 }
 return ($nsites_removed, $nsats_removed);
}
 
sub cal_mean_rms_std {
 	 my (@series) = @_;
 	 my $nrecs = $#series + 1;
 	 #print "$nrecs\n";
 	 
 	 my $irec = 0;
 	 my $sum = 0;
 	 my $ave = 0;
 	 my $s_sum = 0;
 	 my $rms = 0;
 	 my $r_sum = 0;
 	 my $std = 0;
 	 
 	 my $max_abs = 0;
 	 my $smax_abs = 0;
 	 my $max_abs_pos = 0;
 	 my $smax_abs_pos = 0;
 	 my $cur_rec = 0;
 	 
 	 ## Max abs and Second Max abs
 	 for($irec=0; $irec<$nrecs; $irec++) {
 	 	 $cur_rec = $series[$irec];
 	 	 if($max_abs < abs($cur_rec)) {
 	 	 	 $max_abs = abs($cur_rec);
 	 	 	 $max_abs_pos = $irec;
 	 	 }
 	 }
 	 for($irec=0; $irec<$nrecs; $irec++) {
 	 	 if($irec == $max_abs_pos) {
 	 	 	 next;
 	 	 }
 	 	 $cur_rec = $series[$irec];
 	 	 if($smax_abs < abs($cur_rec)) {
 	 	 	 $smax_abs = abs($cur_rec);
 	 	 	 $smax_abs_pos = $irec;
 	 	 }
 	 }
 	 
 	 for($irec=0; $irec<$nrecs; $irec++) {
 	 	 if($irec == $max_abs_pos or $irec == $smax_abs_pos) {
 	 	 	 next;
 	 	 }
 	 	 $cur_rec = $series[$irec];
 	 	 $sum   += $cur_rec;
 	 	 $s_sum += $cur_rec**2;
 	 }
 	 $ave = $sum/$nrecs;
 	 $rms = sqrt($s_sum/$nrecs);
 	 for(my $irec=0; $irec<$nrecs; $irec++) {
 	 	 if($irec == $max_abs_pos or $irec == $smax_abs_pos) {
 	 	 	 next;
 	 	 }
 	 	 $cur_rec = $series[$irec];
 	 	 $r_sum += ($cur_rec-$ave)**2;
 	 }
 	 $std = sqrt($r_sum/$nrecs);
 	 
 	 return($ave, $rms, $std);
}
 
sub getocc {
 	 my (@series) = @_;
   
   my $target=pop(@series);
   my $nrecs = $#series + 1;
   my $occ = 0;
   my $irec = 0;
   for($irec=0; $irec<$nrecs; $irec++) {
   	 if($series[$irec] eq $target) {
   	 	 $occ ++;
   	 }
   }
   my $occ_per = $occ/$nrecs;
   return ($occ,$occ_per);
}
 
## this subroutine needs further testing 
sub getmaxocc {
  my (@series) = @_;
  my $nrecs = $#series + 1;
  
  if($nrecs==0) {
  	return (0,0,0,0);
  }
  my @allnumbers = ();
  my $nnumbers = 0;
  my $cur_rec = 0;
  
  my $irec = 0;
  for($irec=0; $irec<$nrecs; $irec++) {
 	 	 $cur_rec = $series[$irec];
 	 	 if( grep { $_ eq $cur_rec } @allnumbers) {
	      ;
	   }
	   else {
	   	 $nnumbers = $nnumbers + 1; 
		   push @allnumbers, $cur_rec;
	   }
 	}
 	
# 	for($irec=0; $irec<$nnumbers; $irec++) {
# 		my $xxx = $allnumbers[$irec];
# 		print "$xxx\n";
# 	}
 	
 	my @frequencies = ();
 	for($irec=0; $irec<$nnumbers; $irec++) {
 		push @frequencies,0;
 	}
 	for($irec=0; $irec<$nrecs; $irec++) {
 	 	 $cur_rec = $series[$irec];
 	 	 for(my $jrec=0; $jrec<$nnumbers; $jrec++) {
 	 	 	  if($cur_rec eq $allnumbers[$jrec]) {
 	 	 	  	$frequencies[$jrec] = $frequencies[$jrec] + 1;
 	 	 	  }
 	 	 }
 	}
 	
 	my $max_freqs = 0;
 	my $max_freqs_pos = 0;
 	for($irec=0; $irec<$nnumbers; $irec++) {
 		if($max_freqs < $frequencies[$irec]) {
 			$max_freqs = $frequencies[$irec];
 			$max_freqs_pos = $irec;
 		}
 	}
 	
 	my $smax_freqs = 0;
 	my $smax_freqs_pos = 0;
 	for($irec=0; $irec<$nnumbers; $irec++) {
 		if($irec == $max_freqs_pos) {
 			next;
 		}
 		else {
 			if($smax_freqs < $frequencies[$irec]) {
 				$smax_freqs = $frequencies[$irec];
 				$smax_freqs_pos = $irec;
 			}
 		}
 	}
 	
 	my $max_freqs_value = $allnumbers[$max_freqs_pos];
 	my $smax_freqs_value = $allnumbers[$smax_freqs_pos];
 	$max_freqs = $max_freqs/$nrecs;
 	$smax_freqs = $smax_freqs/$nrecs;
 	
 	return ($max_freqs,$max_freqs_value,$smax_freqs,$smax_freqs_value);
}
 
## check_rnxo_crude($obsdir,$sitelist,$receiver_info,$year,$doy);
sub check_rnxo_crude { 
	my ($obsdir,$sitelist,$receiver_info,$year,$doy) = @_;
	
 my @c_receivers = read_rec_info($receiver_info);
 my $n_recivers = pop(@c_receivers);
# for(my $isrcv = 0; $isrcv < $n_recivers; $isrcv++) {
#  	print $c_receivers[$isrcv];
#  	print "\n";
# }
# 
 
 my @allrinexfiles=glob "$obsdir"."*o";
 foreach my $rinexfile (@allrinexfiles) {
 	 my $csite = substr($rinexfile,length($obsdir),4);
 	 my ($rcv,$typesok,$sysids) = read_and_check_rnxo_crude($rinexfile,$year,$doy);
 	 #print "$csite $rcv $typesok\n";
 	 
 	 if($typesok == 0) {
 	 	 print "Crude delete: $csite\n";
 	 	 $csite = uc($csite);
 	 	 my $sed_del = "sed -i '/ $csite/d' $sitelist";
 	 	 system($sed_del);
 	 	 #print "$sed_del\n";
 	 	 $csite = lc($csite);
 	 	 $sed_del = "sed -i '/ $csite/d' $sitelist";
 	 	 system($sed_del);
 	 	 #print "$sed_del\n";
   }
   else {
   	 if( grep { $_ eq $rcv } @c_receivers) {
	     ;
	   }
	   else {
	   	 print "Added reciever type: $rcv\n";
	   	 my $added = add_rec_info($receiver_info,$rcv,"GREC");
	   }
   }
 }
}
   
sub read_rec_info {  
	my ($receiver_info) = @_;
	
  my @rcv_headers = ();
  my $n_rcv_headers = 0;
  my @rcv_records = ();
  my $n_rcv_records = 0;
  my @rcv_remarks = ();
  my $n_rcv_remarks = 0;
  my @c_receivers = ();
  my $n_recivers = 0;
  
  my $ext_remark = "REMARK";
  my $ext_eoh_rc = "RECEIVER TYPE";
  my $is_rcv_header = 1;
  my $is_rcv_remark = 0;
  open my $fid_r_rcv,"< $receiver_info";
  while(<$fid_r_rcv>) {
  	my $line = $_;
  	if($line =~ /$ext_eoh_rc/) {
  		push @rcv_headers,$line;
  		$n_rcv_headers ++;
  		$line = <$fid_r_rcv>;
  		push @rcv_headers,$line;
  		$n_rcv_headers ++;
  		$is_rcv_header = 0;
  		next;
  	}
  	if($line =~ /$ext_remark/) {
  		push @rcv_remarks,$line;
  		$n_rcv_remarks ++;
  		$is_rcv_remark = 1;
  		next;
  	}
  	if($is_rcv_header == 1) {
  		push @rcv_headers,$line;
  		$n_rcv_headers ++;
  	}
  	else {
  		if($is_rcv_remark == 1) {
  			push @rcv_remarks,$line;
  			$n_rcv_remarks ++;
  		}
  		else {
  			push @rcv_records,$line;
  			$n_rcv_records ++;
  			if(length($line)>20) {
	  			if(substr($line,0,1) ne " ") {
	  				push @c_receivers, substr($line,0,20);
	  				$n_recivers ++;
	  		  }
  		  }
  		}
  	}
  }
  close($fid_r_rcv);
#  for(my $isrcv = 0; $isrcv < $n_recivers; $isrcv++) {
#  	print $c_receivers[$isrcv];
#  	print "\n";
#  }
  
  return (@c_receivers, $n_recivers);
}

sub add_rec_info {
	my ($receiver_info,$crcv,$csysids) = @_;
	
	my $receiver_info_tmp = $receiver_info."_tmp";
	system("mv $receiver_info $receiver_info_tmp");
	
	open my $fid_r_rcv,"< $receiver_info_tmp";
	open my $fid_w_rcv,"> $receiver_info";
	
  my $ext_remark = "REMARK";
  my $isremared = 0;
  while(<$fid_r_rcv>) {
  	my $line = $_;
  	if($line =~ /$ext_remark/) {
  		$isremared = 1;
  		
  		## 
      my $added_rcv = $crcv."   2     C1    L1:     1     GRCE\n";
      print $fid_w_rcv $added_rcv;
      $added_rcv = "                             P2    L2:     1\n";
      print $fid_w_rcv $added_rcv;
      $added_rcv = "\n";
      print $fid_w_rcv $added_rcv;
  		print $fid_w_rcv $line;
  	}
  	else {
  		print $fid_w_rcv $line;
  	}
  }
  
  close($fid_r_rcv);
  close($fid_w_rcv);
  
  unlink($receiver_info_tmp);
  return 1;
}

sub read_and_check_rnxo_crude {
	my ($rinexfile,$year,$doy) = @_;
	
	
	my $month = 0;
  my $monthday = 0;
  ($year,$month,$monthday) = doy2monthday($year,$doy);
  my $cyr = substr($year,2,2);
  my $ext_recheader_2 = sprintf("%3d",$cyr).sprintf("%3d",$month).sprintf("%3d",$monthday);
  my $ext_recheader_3 = "> ".sprintf("%4d",$year).sprintf("%3d",$month).sprintf("%3d",$monthday);
 
	my $ext_obst_2 = "# / TYPES OF OBSERV";
  my $ext_obst_3 = "SYS / # / OBS TYPES";
  my $ext_rcv    = "REC # / TYPE / VERS";
  my $ext_rnxv   = "RINEX VERSION / TYPE";
  my $ext_eoh    = "END OF HEADER";
 
  my $typesok = 1;
  my $sysids = "G";
 	my $rcv = "";

	### For each rinex obs file, check osbtype lines in the header;
 	### record receiver type, satellite prns
 	open my $fid_r_obs,"< $rinexfile";
 	my $rnxv = 0;
  my $leoh = 0;
 	my $ntypes = 0;
  while(<$fid_r_obs>) {
 		my $line = $_;
 		if($line =~ /$ext_rnxv/) {
 			$rnxv = substr($line,5,4);
 			next;
 		}
 		if($line =~ /$ext_rcv/) {
 			$rcv = substr($line,20,20);
 			next;
 		}
 		if($line =~ /$ext_eoh/) {
 			$leoh = 1;
 			next;
 		}
 		if($rnxv > 0) {
 			### RINEX 2.X
 			if($rnxv<3) {
 				#my $ntypes = 0;
 				if($leoh == 0) {
 					if($line =~ /$ext_obst_2/) {
	 					$ntypes = substr($line,3,3);
	 					#print "$line";
            #print "$ntypes\n";
	 					my @ctypes = ();
	 					my $typelines = POSIX::ceil($ntypes/9);
	 					for(my $ixtypeline = 1; $ixtypeline <= $typelines; $ixtypeline ++) {
	 						if($ixtypeline > 1) {
	 							$line = <$fid_r_obs>;
	 						}
	 						if($line =~ /$ext_obst_2/) {
	 							my $ntypes_thisline = $ntypes - ($ixtypeline-1)*9;
	 							if($ntypes_thisline>9) {
	 								$ntypes_thisline = 9;
	 							}
	 							for(my $ixctype=1; $ixctype<=$ntypes_thisline; $ixctype++) {
	 								if(substr($line,6*$ixctype+4,1) ne " " and substr($line,6*$ixctype+5,1) ne " ") {
	 									push @ctypes, substr($line,6*$ixctype+4,2);
	 								}  
	 							}
	 						}
	 					}
	 					#print @ctypes;
	 					#exit;
	 					#print "$ntypes\n";
	 					#print $#ctypes+1;
	 					#exit;
	 					if($#ctypes+1 != $ntypes) {
	 						$typesok = 0;
	 						last;
	 					}
	 					else {
	 						my @supported_rnxe_2_types = ("L1","L2","L5","C1","C2","C5","P1","P2","P5","S1","S2","S5","D1","D2","D5");
	 						my $all_supported = 1;
	 						foreach my $anttype (@ctypes) {
	 							if ( grep { $_ eq $anttype } @supported_rnxe_2_types) {
	 								;
	 							}
	 							else {
	 								$all_supported = 0;
	 							}
	 						}
	 						if($all_supported == 0 ) {
	 							$typesok = 0;
	 							last;
	 						}
	 					}
	 				}
 				}
 				else {
 					if($line =~ /$ext_recheader_2/) {
	 					my $nsats_this_epoch = substr($line,29,3);
	 					#print "$nsats_this_epoch\n";
	 					#print $line;
	 					my $nsats_lines = POSIX::ceil($nsats_this_epoch/12);
	 					#print "$nsats_lines\n";
	 					#exit;
	 					for(my $ixsatline = 1; $ixsatline<=$nsats_lines; $ixsatline++) {
	 						if($ixsatline > 1) {
	 							$line = <$fid_r_obs>;
	 						}
	 						my $nsats_thisline = $nsats_this_epoch - ($ixsatline-1)*12;
	 						if($nsats_thisline>12) {
	 							$nsats_thisline = 12;
		 					}
	 						for(my $ixsat = 1; $ixsat <= $nsats_thisline; $ixsat ++) {
	 							my $ixids = substr($line,29+3*$ixsat,1);
	 							if($ixids ne " ") {
		 							if($sysids =~ /$ixids/) {
		 								;
		 							}
		 							else {
		 								$sysids = $sysids.$ixids;
		 							}
		 						}  
	 						}
	 					}
	 					my $nobsreclines = POSIX::ceil($ntypes/5)*$nsats_this_epoch;
	# 					print "HERE\n";
	# 					print $line;
	# 					print "$nobsreclines\n";
	# 					exit;
		      	for(my $ifreeread_2x = 1; $ifreeread_2x <= $nobsreclines; $ifreeread_2x ++) {
		      		$line = <$fid_r_obs>;
		      	}
	 				}
	 				else {
	 					next;
	 				}
 			  }
 			}
 			
 			### RINEX 3.X
 			else {
 				if($leoh == 0) {
 					if($line =~ /$ext_obst_3/ and substr($line,0,1) ne " ") {
 						#print "$line";
 						$ntypes = substr($line,3,3);
 						#print "$ntypes\n";
 						my @ctypes = ();
	 					my $typelines = POSIX::ceil($ntypes/13);
	 					#print "$typelines\n";
	 					for(my $ixtypeline = 1; $ixtypeline <= $typelines; $ixtypeline++) {
	 						if($ixtypeline > 1) {
	 							$line = <$fid_r_obs>;
	 						}
	 						if($line =~ /$ext_obst_3/) {
	 							my $ntypes_thisline = $ntypes - ($ixtypeline-1)*13;
	 							if($ntypes_thisline>13) {
	 								$ntypes_thisline = 13;
	 							}
	 							#print "$ntypes_thisline\n";
	 							for(my $ixctype=1; $ixctype<=$ntypes_thisline; $ixctype++) {
	 								if($ixtypeline > 1) {
		 								if(substr($line,0,1) eq " ") {
			 								if(substr($line,4*$ixctype+3,1) ne " " and substr($line,4*$ixctype+4,1) ne " " and substr($line,4*$ixctype+5,1) ne " ") {
			 									push @ctypes, substr($line,4*$ixctype+3,3);
			 								}
		 							  }
	 							  }
	 							  else {
	 							  	if(substr($line,4*$ixctype+3,1) ne " " and substr($line,4*$ixctype+4,1) ne " " and substr($line,4*$ixctype+5,1) ne " ") {
			 								push @ctypes, substr($line,4*$ixctype+3,3);
			 							}
	 							  }
	 							}
	 						}
	 					}
	 					#print "$ntypes  ";
	 					#print $#ctypes+1;
	 					#print "\n";
	 					if($#ctypes+1 != $ntypes) {
	 						$typesok = 0;
	 						last;
	 					}
 					}
 				}
 				else {
 					if($line =~ /$ext_recheader_3/) {
	 					my $nsats_this_epoch = substr($line,32,3);
	 					for(my $ixsatline = 1; $ixsatline<=$nsats_this_epoch; $ixsatline++) {
	 						$line = <$fid_r_obs>;
	 						my $ixids = substr($line,0,1);
	 						if($ixids ne " ") {
		 						if($sysids =~ /$ixids/) {
		 							;
		 						}
		 						else {
		 							$sysids = $sysids.$ixids;
		 						}
		 					}  
	 					}
	 				}
	 				else {
	 					next;
	 				}
 			  }
 			}
 		}
 	}
 	return ($rcv,$typesok,$sysids);
}
 
## check_fid_glonass($sat_info,$nav_file,$year,$doy,$rnxosrcdir);
sub check_fid_glonass { 
	
 my ($sat_info,$nav_file,$year,$doy,$rnxosrcdir) = @_;

 my @glo_fid_nav = ();
 my @glo_prn_nav = ();
 my $nsats_nav = 0;
 my $ndiscon_nav = 0;
 my @prn_discon_nav = ();
 
 ## first check GLONASS FID inside a nav file, e.g., brdm-DDD-0.-YY-p
 my @glo_prn_nav_all_file = ();   ### all GLONASS satellite PRNs in NAV file.
 my @glo_fid_nav_all_file = ();   ### all GLONASS satellite FIDs in NAV file.
 my $nsats_nav_all_file = 0;      ### all GLONASS records in NAV file.
 open (my $fidnav, "<", $nav_file) or die ;
 my $data_block = 0;
 while (<$fidnav>) {
 	  my $line = $_;
 	  my $ext_eoheader = "END OF HEADER";
 	  if($line =~ /$ext_eoheader/) {
 	  	$data_block = 1;
 	  	next;
 	  }
 	  if($data_block == 1) {
 	  	if(substr($line,0,1) eq "R") {
 	  		$nsats_nav_all_file ++;
 	  		push @glo_prn_nav_all_file, substr($line,0,3);
 	  		for(my $iread = 1; $iread <= 3; $iread ++) {
 	  			my $tmp_line = <$fidnav>;
 	  			if($iread == 2) {
 	  				my $tmp_fid_header = substr($tmp_line,61,15);
 	  				my $tmp_fid_logica = substr($tmp_line,78,2);
 	  				my $tmp_fid = $tmp_fid_header * (10 ** $tmp_fid_logica);
 	  		    push @glo_fid_nav_all_file, $tmp_fid;
 	  			}
 	  		}
 	  	}
 	  	else {
 	  		my $njread = 7;
 	  		if(substr($line,0,1) eq "S") {
 	  			$njread = 3; 
 	  		}
 	  		for(my $jread = 1; $jread <= $njread; $jread ++) {
 	  			my $xxx_line = <$fidnav>;
 	  		}
 	  	}
 	  }
 }
 close($fidnav);
 
 ### find unique PRNs
 my $tmp_prn;
 my @glo_prn_nav_tmp = ();
 my @glo_fid_nav_tmp = ();
 my $nsats_nav_tmp = 0;
 foreach $tmp_prn (@glo_prn_nav_all_file) {
 	 if ( grep { $_ eq $tmp_prn } @glo_prn_nav_tmp) {
 	 	 ;
 	 }
 	 else {
 	 	 $nsats_nav_tmp = $nsats_nav_tmp + 1; 
		 push @glo_prn_nav_tmp, $tmp_prn;
 	 }
 }
 
 ### find unique FIDs and check FID discontinuous
 for(my $isingle = 0; $isingle < $nsats_nav_tmp; $isingle ++) {
 	 my $first_fid = 99;
 	 my $this_prn = $glo_prn_nav_tmp[$isingle];
 	 for(my $itmp = 0; $itmp < $nsats_nav_all_file; $itmp ++) {
 	 	  $tmp_prn =  $glo_prn_nav_all_file[$itmp];
 	 	  if($tmp_prn eq $this_prn) {
 	 	  	if($first_fid == 99) {
 	 	  		$first_fid = $glo_fid_nav_all_file[$itmp];
 	 	  		push @glo_fid_nav_tmp, $first_fid;
 	 	  	}
 	 	  	else {
 	 	  		if($first_fid == $glo_fid_nav_all_file[$itmp]) {
 	 	  			;
 	 	  		}
 	 	  		else {
 	 	  			$ndiscon_nav = $ndiscon_nav + 1; 
		        push @prn_discon_nav, $this_prn;
		        last;
 	 	  		}
 	 	  	}
 	 	  }
 	 }
 }
 
 ### form PRNs and FIDs with continuous records
 for(my $jsingle = 0; $jsingle < $nsats_nav_tmp; $jsingle ++) {
 	 my $is_dis = 0;
 	 if($ndiscon_nav > 0) {
 	 	 for(my $idis = 0; $idis < $ndiscon_nav; $idis ++) {
 	 	 	 if($prn_discon_nav[$idis] eq $glo_prn_nav_tmp[$jsingle]) {
 	 	 	 	 $is_dis = 1;
 	 	 	 }
 	 	 }
   }
   if($is_dis == 0) {
   	 push @glo_prn_nav, $glo_prn_nav_tmp[$jsingle];
   	 push @glo_fid_nav, $glo_fid_nav_tmp[$jsingle];
   	 $nsats_nav ++;
   }
 }
 for(my $jdis = 0; $jdis < $ndiscon_nav; $jdis ++) {
 	 my $rmove_prn = $prn_discon_nav[$jdis];
 	 print "****Warning**** GLONASS FID discontinuous within in a nav file ! SAT = $rmove_prn\n";
 	 my $cmd_del = "sed -i '/$rmove_prn/,+3d' $nav_file";
 	 system("$cmd_del");
 	 #print "$cmd_del\n";
 }
 
 
 
 
# my @glo_fid_nav = ();
# my @glo_prn_nav = ();
# my $nsats_nav = 0;
 my @glo_prn_satinfo = ();
 my @glo_fid_satinfo = ();
 my $nsats_satinfo = 0;
 my $cdoy = sprintf("%03d",$doy);
 
 open (my $fid_satinfo, "<", $sat_info) or die ;
 my $ext_prnindex = "prn_indexed";
 my $ext_svnindex = "svn_indexed";
 my $isprnindex = 0;
 while (<$fid_satinfo>) {
 	  my $line = $_;
 	  if($line =~ /$ext_prnindex/) {
 	  	if($isprnindex == 0) {
 	  		$isprnindex = 1;
 	  	}
 	  	else {
 	  		$isprnindex = 0;
 	  	}
 	  }
 	  if($isprnindex == 1) {
 	  	my $ext_GLONASS = "GLONASS";
 	  	if($line =~ /$ext_GLONASS/) {
 	  		my $tbeg = substr($line,43,7) + substr($line,51,5)/86400;
 	  		my $tend = substr($line,57,7) + substr($line,65,5)/86400;
 	  		if($tend == 0) {
 	  			$tend = 9999999;
 	  		}
 	  		my $tcur = $year*1000+$doy;
 	  		if(($tcur >= $tbeg) and ($tcur < $tend)) {
 	  			push @glo_prn_satinfo, substr($line,1,3);
 	  			push @glo_fid_satinfo, substr($line,98,3);
 	  			$nsats_satinfo ++;
 	  		}
 	  	}
 	  }
 }
 close($fid_satinfo);


 ### if @glo_fid_nav != @glo_prn_satinfo (Principle: 只要出现的卫星都要在sat_parameter中，如果FID有矛盾，则从NAV中剔除)
 # 1) in nav but not in satinfo e.g. R26, add in satinfo according to nav fid
 # 2) in satinfo but not in nav, no effect
 # 3) in both satinfo and nav, but @glo_fid_nav != @glo_prn_satinfo, remove this satellite from nav, and print warining.
 
 ### in rinex observations files, but not in nav and satinfo (Principle: 只要出现的卫星都要在sat_parameter中，如果FID有矛盾，则从NAV中剔除)
 # step 1) scaning rinex files. rinex 2.X and rinex 3.X --> @glo_prn_obs
 # step 2) get prns without fid information
 # step 3) give an default value
 my @allrinexfiles=glob "$rnxosrcdir"."*o";
 my @glo_prn_obs = ();
 my $nsats_obs = 0;
 my $month = 0;
 my $monthday = 0;
 ($year,$month,$monthday) = doy2monthday($year,$doy);
 my $cyr = substr($year,2,2);
 my $ext_recheader_2 = sprintf("%3d",$cyr).sprintf("%3d",$month).sprintf("%3d",$monthday);
 my $ext_recheader_3 = "> ".sprintf("%4d",$year).sprintf("%3d",$month).sprintf("%3d",$monthday);
 		
 foreach my $rinexfile (@allrinexfiles) {
 		open my $fid_r_obs,"< $rinexfile";
 		my $rnxv = 0;
 		my $nobst_2X = 0;
 		my $ext_rnxv = "RINEX VERSION / TYPE";
 		my $ext_eoho = "END OF HEADER";
 		my $ext_obstype_2X = "# / TYPES OF OBSERV";
 		my $rnexline="";
 		my $is_data_block = 0;
 		
 		while(<$fid_r_obs>) {
 			$rnexline = $_;
      if($rnexline =~ /$ext_rnxv/) {
    		$rnxv = substr($rnexline,5,4);
    		print "$rnxv\n";
    		#exit;
    	}
    	if($rnxv < 3) {
	    	if($rnexline =~ /$ext_obstype_2X/) {
	    		$nobst_2X = substr($rnexline,0,6);
	    		my $nobstlines = POSIX::ceil($nobst_2X/9);
#	    		print "$nobst_2X\n";
#	    		print "$nobstlines\n";
#    		  exit;
	    		for(my $iobstline = 1; $iobstline < $nobstlines; $iobstline ++) {
	    			$rnexline = <$fid_r_obs>;
	    		}
	    	}
      }
      if($rnexline =~ /$ext_eoho/) {
      	$is_data_block = 1;
      	next;
      }
      if($is_data_block == 1) {
      	## first obsrec
      	my $nsats_this_epoch = 0;
      	### RINEX 2.X
      	if($rnxv < 3) {
      		#print "HERE\n";
      		#print "$rnexline";
      		if($rnexline =~ /$ext_recheader_2/) {
		      	$nsats_this_epoch = substr($rnexline,29,3);
		      	#print "$nsats_this_epoch\n";
	    		  #exit;
		      	my $nsats_lines = POSIX::ceil($nsats_this_epoch/12);
		      	for(my $isat_nsatslines=1; $isat_nsatslines<=$nsats_lines; $isat_nsatslines++) {
		      		my $nsats_thisline = 12;
		      		if($nsats_this_epoch<=12) {
		      			$nsats_thisline = $nsats_this_epoch;
		      		}
		      		if($isat_nsatslines>1) {
		      			$rnexline = <$fid_r_obs>;
		      			$nsats_thisline = $nsats_this_epoch - (12*($isat_nsatslines-1));
		      			if($nsats_thisline>12) {
		      				$nsats_thisline = 12;
		      			}
		      		}
		      		#print "$rnexline";
		      		#print "$nsats_thisline\n";
		      		for(my $isatx=1;$isatx<=$nsats_thisline;$isatx++) {
		      			my $anysat_prn = substr($rnexline,29+3*$isatx,3);
		      			if(substr($anysat_prn,1,1) eq " ") {
		      				$anysat_prn = substr($anysat_prn,0,1)."0".substr($anysat_prn,2,1);
		      			}
		      			if(substr($anysat_prn,0,1) eq "R") {
		      				if( grep { $_ eq $anysat_prn } @glo_prn_obs) {
		      					;
		      				}
		      				else {
		      					$nsats_obs = $nsats_obs + 1; 
			    					push @glo_prn_obs, $anysat_prn;
		      				}
		      			}
		      		}
		      	}
		      	my $nobsreclines = POSIX::ceil($nobst_2X/5)*$nsats_this_epoch;
		      	#print "$nobsreclines\n";
		      	for(my $ifreeread_2x = 1; $ifreeread_2x <= $nobsreclines; $ifreeread_2x ++) {
		      		$rnexline = <$fid_r_obs>;
		      	}
	        }
        }
        ### RINEX 3.X
        else {
      		if($rnexline =~ /$ext_recheader_3/) {
	        	$nsats_this_epoch = substr($rnexline,32,3);
	        	for(my $isatline_3x = 1; $isatline_3x <= $nsats_this_epoch; $isatline_3x ++) {
	        		$rnexline = <$fid_r_obs>;
	        		my $anysat_prn = substr($rnexline,0,3);
	        		if(substr($anysat_prn,1,1) eq " ") {
	        			$anysat_prn = substr($anysat_prn,0,1)."0".substr($anysat_prn,2,1);
	        		}
		      		if(substr($anysat_prn,0,1) eq "R") {
		      			if( grep { $_ eq $anysat_prn } @glo_prn_obs) {
		      				;
		      			}
		      			else {
	#	      				if($anysat_prn eq "R0L") {
	#	      					print "$rnexline";
	#	      				}
		      				$nsats_obs = $nsats_obs + 1; 
			    				push @glo_prn_obs, $anysat_prn;
		      			}
		      		}
	        	}
          }
        }
      }
 		}
 		close($fid_r_obs);
 }
 @glo_prn_obs = sort @glo_prn_obs;
# print @glo_prn_obs;
# print "\n";


# my @glo_fid_nav = ();
# my @glo_prn_nav = ();
# my $nsats_nav = 0;
# my @glo_prn_satinfo = ();
# my @glo_fid_satinfo = ();
# my $nsats_satinfo = 0;
# my @glo_prn_obs = ();
# my $nsats_obs = 0;
 my $n_remove = 0;
 my @glo_prn_remove = ();
 my $n_add = 0;
 my @glo_prn_add = ();
 my @glo_fid_add = ();
## Situations
 ### if @glo_fid_nav != @glo_prn_satinfo (Principle: 只要出现的卫星都要在sat_parameter中，如果FID有矛盾，则从NAV中剔除)
 # 1) in nav but not in satinfo e.g. R26, add in satinfo according to nav fid
 # 2) in satinfo but not in nav, no effect
 # 3) in both satinfo and nav, but @glo_fid_nav != @glo_prn_satinfo, remove this satellite from nav, and print warining.
## Codes
 my $ixsat_glo=0;
 my $iysat_glo=0;
 for($ixsat_glo=0;$ixsat_glo<$nsats_nav;$ixsat_glo++) {
 	 my $is_in_satinfo = 99;
 	 my $is_constent = 99;
 	 for($iysat_glo=0;$iysat_glo<$nsats_satinfo;$iysat_glo++) {
 	 	 if($glo_prn_nav[$ixsat_glo] eq $glo_prn_satinfo[$iysat_glo]) {
 	 	 	 $is_in_satinfo = $iysat_glo;
 	 	 }
 	 }
 	 if($is_in_satinfo == 99) { 
 	 	 # 1) in nav but not in satinfo e.g. R26, add in satinfo according to nav fid
 	 	 if( grep { $_ eq $glo_prn_nav[$ixsat_glo] } @glo_prn_add) {
 	 	 	;
 	 	 }
 	 	 else {
 	 	 	 $n_add = $n_add + 1;
 	 	   push @glo_prn_add, $glo_prn_nav[$ixsat_glo];
 	 	   push @glo_fid_add, $glo_fid_nav[$ixsat_glo];
 	 	 }
 	 }
 	 else {
	 	 my $fid_tmpx = $glo_fid_nav[$ixsat_glo];
	 	 my $fid_tmpy = $glo_fid_satinfo[$is_in_satinfo];
 	 	 if($fid_tmpx == $fid_tmpy) {
 	 	 	 ;
 	 	 }
 	 	 # 3) in both satinfo and nav, but @glo_fid_nav != @glo_prn_satinfo, remove this satellite from nav, and print warining.
 	 	 else {
 	 	 	 $n_remove = $n_remove + 1;
 	 	 	 push @glo_prn_remove, $glo_prn_nav[$ixsat_glo];
 	   }
 	 }
 }
## Steps
 ### in rinex observations files, but not in nav and satinfo (Principle: 只要出现的卫星都要在sat_parameter中，如果FID有矛盾，则从NAV中剔除)
 # step 1) scaning rinex files. rinex 2.X and rinex 3.X --> @glo_prn_obs
 # step 2) get prns without fid information
 # step 3) give an default value
## Codes
 $ixsat_glo=0;
 $iysat_glo=0;
 for($ixsat_glo=0;$ixsat_glo<$nsats_obs;$ixsat_glo++) {
 	 my $is_in_satinfo = 99;
 	 for($iysat_glo=0;$iysat_glo<$nsats_satinfo;$iysat_glo++) {
 	 	 if($glo_prn_obs[$ixsat_glo] eq $glo_prn_satinfo[$iysat_glo]) {
 	 	 	 $is_in_satinfo = $iysat_glo;
 	 	 }
 	 }
 	 if($is_in_satinfo == 99) { 
 	 	 # step 2) get prns without fid information; step 3) give an default value
 	 	 if( grep { $_ eq $glo_prn_obs[$ixsat_glo] } @glo_prn_add) {
 	 	 	;
 	 	 }
 	 	 else {
 	 	 	 if(looks_like_number(substr($glo_prn_obs[$ixsat_glo],1,2))) {
	 	 	 	 $n_add = $n_add + 1;
	 	 	   push @glo_prn_add, $glo_prn_obs[$ixsat_glo];
	 	 	   push @glo_fid_add, 0; ## FID == 0; Default;
	 	 	   #print $glo_prn_obs[$ixsat_glo];
 	 	 	 }
 	 	 	 else {
 	 	 	 	 #print "***Warning*** not a satellite ";
 	 	 	 	 #print $glo_prn_obs[$ixsat_glo];
 	 	 	 	 #print "\n";
 	 	 	 }
 	 	 }
 	 }
 }

## Remove from navigation file
 for(my $iremove = 0; $iremove < $n_remove; $iremove ++) {
 	 my $this_prn_removed = $glo_prn_remove[$iremove];
 	 print "****Warning**** GLONASS FID discontinuous between NAV and sat_parameter files ! SAT = $this_prn_removed\n";
 	 my $cmd_del = "sed -i '/$this_prn_removed/,+3d' $nav_file";
 	 system("$cmd_del");
 	 #print "$cmd_del\n";
 }
 
## Add to sat_parameter file
 if($n_add > 0) {
 	 system("cp $sat_info $sat_info"."_save");
 	 for(my $iadd = 0; $iadd < $n_add; $iadd ++) {
	 	 my $this_prn_added = $glo_prn_add[$iadd];
	 	 my $this_fid_added = $glo_fid_add[$iadd];
	 	 print "****Warning**** ADD Satellite info to sat_parameter file ! SAT = $this_prn_added; FID = $this_fid_added\n";
	 	 my $this_svn_added = "R".sprintf("%03d",860+$iadd);
	 	 my $isadded = add_satinfo($sat_info,$this_prn_added,$this_svn_added,$this_fid_added,$year,$doy);
	 }
 }
}
 
sub add_satinfo {
 	 my ($satinfo, $prn, $svn, $fid, $year, $doy) = @_;
 	 my $satinfo_tmp = $satinfo."_tmp";
 	 system("mv $satinfo $satinfo_tmp");
 	 $doy = $doy - 2;
 	 if($doy <= 0 ) {
 	 	 $doy = $doy + 365;
 	 	 $year = $year + 1;
 	 }
 	 my $tbeg = $year * 1000 + $doy;
 	 $tbeg = $tbeg.":00000";
 	 my $tend = "0000000:00000";
 	 my $cospar = "2018-099A";
 	 my $prn_index = " ".$prn."                  ".$svn."                 ".$tbeg." ".$tend." 2019-099A  1415.00   0.250   0 GLONASS-M\n";
 	 my $svn_index = " ".$svn."                 ".$prn."                  ".$tbeg." ".$tend." 2019-099A  1415.00   0.250   0 GLONASS-M\n";
 	 ## update
 	 
 	 open (my $fid_satinfo,  "<", $satinfo_tmp) or die ;
 	 open (my $fidw_satinfo, ">", $satinfo) or die ;
 	 my $ext_prnindex = "prn_indexed";
   my $ext_svnindex = "svn_indexed";
   my $isprnindex = 0;
   my $issvnindex = 0;
   my $line2 = "";
   my $line  = "";
   while (<$fid_satinfo>) {
   	 $line2 = $line;
 	   $line = $_;
 	   if($line =~ /$ext_prnindex/) {
 	   	 if($isprnindex==0) {
 	   	 	 $isprnindex = 1;
 	   	 	 print $fidw_satinfo $line;
 	   	 }
 	   	 else {
 	   	 	 $isprnindex = 0;
 	   	 	 print $fidw_satinfo $prn_index;
 	   	 	 print $fidw_satinfo $line;
 	     }
 	   }
 	   else {
	 	   if($line =~ /$ext_svnindex/) {
	 	   	 if($issvnindex==0) {
	 	   	 	 $issvnindex = 1;
	 	   	 	 print $fidw_satinfo $line;
	 	   	 }
	 	   	 else {
	 	   	 	 $issvnindex = 0;
	 	   	 	 print $fidw_satinfo $svn_index;
	 	   	 	 print $fidw_satinfo $line;
	 	     }
	 	   }
	 	   else {
	 	   	 print $fidw_satinfo $line;
	 	   }
 	   }
 	 }
 	 close($fid_satinfo);
 	 close($fidw_satinfo);
 	 
 	 system("rm $satinfo_tmp");
 	 return 1;
}

## split_list($list,$nthreads);
sub split_list { 

 my ($list,$nthreads) = @_;
	
 my @lists = ();
 my $nlists = 0;
 my $fid;
 open($fid, " < $list");
 while(<$fid>) {
 	 my $line = $_;
 	 push @lists, $line;
 	 $nlists = $nlists + 1;
 }
 close $fid;
 
 my @listsps = ();
 my @fids = ();
 for(my $ithread = 1; $ithread <= $nthreads; $ithread ++) {
 		my $namesp = $list."_".sprintf("%02d",$ithread);
 		push @listsps, $namesp;
 		my $tmpfid;
 		open($tmpfid, " > $namesp");
 		push @fids, $tmpfid;
 }
 
 my $thread_count = 0;
 for(my $ilist = 1; $ilist <= $nlists; $ilist ++) {
 		$thread_count = $thread_count +1;
 		if($thread_count > $nthreads) {
 			$thread_count = $thread_count - $nthreads;
 		}
 		my $thisid   = $fids[$thread_count-1];
 		my $thislist = $lists[$ilist-1];
 		print $thisid $thislist;
 }
 for(my $jthread = 1; $jthread <= $nthreads; $jthread ++) {
 		close $fids[$jthread-1];
 }
}

## upd_slr($slrresin,$slrresot,$oi_para);
sub upd_slr { 
	
	my ($slrresin,$slrresot,$oi_para) = @_;
	
 my @slr_recs = ();
 my $nslr_recs = 0;
 my @csats = ();
 my $nsats = 0;
 my $fid_slrin;
 open($fid_slrin, " < $slrresin");
 while(<$fid_slrin>) {
 	 my $line = $_;
 	 push @slr_recs,$line;
 	 $nslr_recs ++;
 	 my $this_sat = substr($line,35,3);
 	 if( grep { $_ eq $this_sat } @csats) {
 	 	 ;
	 }
	 else {
	 	 $nsats = $nsats + 1; 
		 push @csats, $this_sat;
	 }
 }
 close($fid_slrin);
 #print "$nslr_recs\n";
 #print "$nsats\n";
 
 my @slr_beta = ();
 my @slr_obag = ();
 my $islr_recs = 0;
 for($islr_recs = 0; $islr_recs < $nslr_recs; $islr_recs ++) {
 	 push @slr_beta,0;
 	 push @slr_obag,0;
 }
 my $fid_oip;
 my $ext_oip = "BETA&U";
 open($fid_oip, " < $oi_para");
 while(<$fid_oip>) {
 	 my $line = $_;
 	 if($line =~ /$ext_oip/) {
 	 	 my $this_sat_oip = substr($line,10,3);
 	 	 my $is_slred = 0;
 	 	 foreach my $ixsat (@csats) {
 	 	 	 if($ixsat eq $this_sat_oip) {
 	 	 	 	 $is_slred = 1;
 	 	 	 }
 	 	 }
 	 	 if($is_slred == 0) {
 	 	 	 next;
 	 	 }
 	 	 else {
 	 	 	 #print "$line\n";
 	 	 	 my $mjd  = substr($line,20,5);
 	 	 	 my $sod  = substr($line,25,10); 
 	 	 	 my $beta = substr($line,35,10);
 	 	 	 my $obag = substr($line,45,10);
 	 	 	 #print "$mjd\n";
	     $mjd = $mjd + ($sod/86400);
 	 	 	 #print "$mjd\n";
 	 	 	 #print "$beta\n";
 	 	 	 #print "$obag\n";
 	 	 	 
	     
 	 	 	 my $which_slrrec = -1;
 	 	 	 for($islr_recs = 0; $islr_recs < $nslr_recs; $islr_recs ++) {
 	 	 	 	 my $slrsat = substr($slr_recs[$islr_recs],35,3);
 	 	 	 	 if($slrsat eq substr($line,10,3)) {
				 	 my $slrmjd = substr($slr_recs[$islr_recs],7,5);
				 	 my $slrsod = substr($slr_recs[$islr_recs],12,11);
		       $slrmjd = $slrmjd + ($slrsod/86400);
		       if(abs(($mjd - $slrmjd)*86400) <= 30) {
#		       	 print "$line\n";
#		       	 print "$beta\n";
#		       	 print "$obag\n";
#		       	 print "$islr_recs\n";
#		       	 exit;
		       	 $which_slrrec = $islr_recs;
		       }
 	 	 	 	 }
       }
       if($which_slrrec>=0) {
       	 $slr_beta[$which_slrrec] = $beta;
       	 $slr_obag[$which_slrrec] = $obag;
       }
 	   }
 	 }
 }
 close($fid_oip);
 
 my $fid_slrot;
 open($fid_slrot, " > $slrresot");
 for($islr_recs = 0; $islr_recs < $nslr_recs; $islr_recs ++) {
 	 my $out_line = $slr_recs[$islr_recs];
 	 $out_line = substr($out_line,0,length($out_line)-1).sprintf("%10.2f",$slr_beta[$islr_recs]).sprintf("%10.2f",$slr_obag[$islr_recs]).substr($out_line,length($out_line)-1,1);
 	 print $fid_slrot $out_line;
 }
 close($fid_slrot);
}

## set_reference_clock($cf_net,$logdir);	 
sub set_reference_clock {
	my ($cf_net,$logdir) = @_;
#  SITE      CLOCK              By 2019.08  	 
#  ALBH      EXTERNAL H-MASER
#  ALGO      EXTERNAL H-MASER
#  AMC4      EXTERNAL H-MASER
#  BADG      EXTERNAL H-MASER CH1-80
#  BJNM      EXTERNAL HYDROGEN MASER
#  BOR1      EXTERNAL H-MASER
#  BREW      EXTERNAL H-MASER
#  CEBR      EXTERNAL H-MASER
#  CEDU      EXTERNAL H-MASER
#  CRO1      EXTERNAL H-MASER
#  DRAO      EXTERNAL H-MASER
#  GODE      EXTERNAL H-MASER
#  GODZ      EXTERNAL H-MASER
#  GOL2      EXTERNAL H-MASER
#  GOP6      EXTERNAL PASSIVE HYDROGEN MASER
#  GOPE      EXTERNAL PASSIVE HYDROGEN MASER
#  GUAO      EXTERNAL H-MASER
#  HERS      EXTERNAL H-MASER
#  HOB2      EXTERNAL H-MASER
#  HRAO      EXTERNAL H-MASER
#  IENG      EXTERNAL H-MASER
#  IRKJ      EXTERNAL H-MASER
#  IRKM      EXTERNAL H-MASER
#  IRKT      EXTERNAL H-MASER
#  ISHI      EXTERNAL H-MASER
#  KGNI      EXTERNAL H-MASER
#  KOKB      EXTERNAL H-MASER
#  KOKV      EXTERNAL H-MASER
#  KOUR      EXTERNAL H-MASER
#  KSMV      EXTERNAL H-MASER
#  MAD2      EXTERNAL H-MASER
#  MATE      EXTERNAL H-MASER
#  MDVJ      EXTERNAL H-MASER
#  MEDI      EXTERNAL H-MASER
#  MGUE      EXTERNAL H-MASER
#  MKEA      EXTERNAL H-MASER
#  NIST      EXTERNAL H-MASER
#  NLIB      EXTERNAL H-MASER
#  NOT1      EXTERNAL H-MASER
#  NOVM      EXTERNAL H-MASER
#  NRC1      EXTERNAL H-MASER
#  NRL1      EXTERNAL H-MASER
#  NYA1      EXTERNAL H-MASER
#  NYAL      EXTERNAL H-MASER
#  OHI3      EXTERNAL H-MASER
#  ONS1      EXTERNAL H-MASER
#  ONSA      EXTERNAL H-MASER
#  PARK      EXTERNAL H-MASER
#  PIE1      EXTERNAL H-MASER
#  PRDS      EXTERNAL H-MASER
#  PTBB      EXTERNAL ACTIVE H-MASER
#  RAEG      EXTERNAL H-MASER
#  ROAG      EXTERNAL H-MASER
#  SPT0      EXTERNAL H-MASER
#  STJ3      EXTERNAL OSA 3700 PH MASER   PASSIVE HYDROGEN MASER
#  SVTL      EXTERNAL H-MASER CH1-80
#  TID1      EXTERNAL H-MASER
#  TIDB      EXTERNAL H-MASER
#  TSK2      EXTERNAL H-MASER
#  TWTF      EXTERNAL STEERED H-MASER
#  USN7      EXTERNAL H-MASER
#  USN8      EXTERNAL H-MASER
#  USN9      EXTERNAL H-MASER
#  USNO      EXTERNAL STEERED H-MASER
#  USUD      EXTERNAL H-MASER
#  WARK      EXTERNAL H-MASER
#  WDC5      EXTERNAL H-MASER
#  WDC6      EXTERNAL H-MASER
#  WES2      EXTERNAL H-MASER
#  WTZ3      EXTERNAL H-MASER EFOS 39
#  WTZR      EXTERNAL H-MASER EFOS 18
#  WTZZ      EXTERNAL H-MASER EFOS 18
#  YAR2      EXTERNAL H-MASER
#  YEBE      EXTERNAL H-MASER
#  YEL2      EXTERNAL H-MASER
#  ZECK      EXTERNAL H-MASER VCH-1003M
#  ZIM3      EXTERNAL H-MASER
 my @hmaser = ("GOP6","CEBR","CRO1","HOB2","MEDI","MGUE","NOT1","PTBB","USN7","USN8","WTZR");
 #my @hmaser = ("GOP6","HOB2");
 #my @hmaser = ("TASH");
 
 my @hmaser_tmp = ();
 my @ratio_ava = ();
 
 my @logfiles=glob "$logdir/*.log";
 foreach my $thissite (@hmaser) {
 	 my $lc_thissite = lc($thissite);
 	 foreach my $logfile (@logfiles) {
 	 	 if($logfile =~ /$lc_thissite/) {
 	 	 	 my ($nobs,$robs,$namb) = read_log_file($logfile);
 	 	 	 if($nobs/($nobs+$robs) > 0.85) {
 	 	 	 	 #print "$nobs\n$robs\n$namb\n";
 	 	 	 	 push @hmaser_tmp,$thissite;
 	 	 	 	 push @ratio_ava ,$nobs;
 	 	 	 }
 	 	 }
 	 }
 }
 @hmaser = ();
 my $ncandidates = $#hmaser_tmp + 1;
 #print "$ncandidates\n";
 for(my $icadsite = 0; $icadsite < 1; $icadsite ++) {
 	 my ($max_val,$max_pos,$min_val,$min_pos) = max_min(@ratio_ava);
 	 #print "$max_val\n";
 	 #print "$max_pos\n";
 	 push @hmaser, $hmaser_tmp[$max_pos];
 	 splice @ratio_ava, $max_pos,1;
 	 splice @hmaser_tmp,$max_pos,1;
 }
 
 
 my $cf_net_save = $cf_net."_norefclk";
 system("mv $cf_net $cf_net_save");
 
 my $fidr;
 my $fidw;
 open $fidr,"< $cf_net_save";
 open $fidw,"> $cf_net";
 
 my $siteblock = 0;
 my $cbegsiteblock = "Station used";
 my $cendsiteblock = "Station used";
 my $is_set = 0;
 while(<$fidr>){
   my $line = $_;
   if($line =~ /$cbegsiteblock/) {
   		if($siteblock == 0) {
   			$siteblock = 1;
   		  print $fidw $line;
   		  next;
   		}
   		else {
   			$siteblock = 0;
   		  print $fidw $line;
   		  next;
   		}
   }
#   if($line =~ /$cendsiteblock/) {
#   		$siteblock = 0;
#   		print $fidw $line;
#   		next;
#   }
   if($siteblock == 1) {
   		my $line_site = uc(substr($line,1,4));
   		my $xfind = 0;
   		my $crefsite = "";
   		foreach my $icsite (@hmaser) {
   			if($icsite =~ /$line_site/) {
   				$xfind = 1;
   				$crefsite = $icsite;
   				last;
   			}
   		}
   		if(substr($line,0,1) eq "X") {
   			$xfind = 0;
   		}
   		if($xfind == 1 and $is_set == 0) {
   			my $line_out = substr($line,0,24)."REF     1.0   1.0  ".substr($line,43,length($line) - 43);
   			print $fidw $line_out;
   			$is_set = 1;
   		}
   		else {
   			print $fidw $line;
   		}
   }
   else
   {
   	  print $fidw $line;
   }
 }
 close $fidr;
 close $fidw;
}
 
sub read_log_file {
	my ($logfile) = @_;
	
	my $ext_eof = "End of header";
	my $ext_ava = "Available observations";
	my $ext_rmv = "New removed observations";
	my $ext_amb = "New    ambiguities";
	
	my $nobs = 0;
	my $robs = 0;
	my $namb = 0;
	
	open my $fid_r,"< $logfile";
	while(<$fid_r>) {
		my $line = $_;
		if($line =~ /$ext_eof/) {
			last;
		}
		if($line =~ /$ext_ava/) {
			$nobs = substr($line,26,12);
		}
		if($line =~ /$ext_rmv/) {
			$robs = substr($line,26,12);
		}
		if($line =~ /$ext_amb/) {
			$namb = substr($line,26,12);
		}
	}
	close($fid_r);
	
	return ($nobs,$robs,$namb);
}

sub max_min {
	my (@series) = @_;
	my $nrecs = $#series + 1;
	
	my $max_val = 0;
	my $max_pos = -1;
	my $min_val = 0;
	my $min_pos = -1;
	if($nrecs==0) {
  	return ($max_val,$max_pos,$min_val,$min_pos);
  }
  
	for(my $irec=0; $irec<$nrecs; $irec++) {
 	 	 my $cur_rec = $series[$irec];
 	 	 if($irec==0) {
 	 	 	 $max_val = $cur_rec;
 	 	 	 $max_pos = 0;
 	 	 	 $min_val = $cur_rec;
 	 	 	 $min_pos = 0;
 	 	 	 next;
 	 	 }
 	 	 if($max_val < $cur_rec) {
 	 	 	 $max_val = $cur_rec;
 	 	 	 $max_pos = $irec;
 	 	 }
 	 	 if($min_val > $cur_rec) {
 	 	 	 $min_val = $cur_rec;
 	 	 	 $min_pos = $irec;
 	 	 }
 	}
 	return ($max_val,$max_pos,$min_val,$min_pos);
}

sub dlt_notcoded_glo {
	 my ($presrif_log,$cf) = @_;
	 
	 my $not_coded_glo = 0;
	 
	 open my $fid_r,"< $presrif_log";
	 my $ext_notcoded = "ERROR: glonass satellite freqency id not defined";
	 
	 while(<$fid_r>) {
	 	 my $line = $_;
	 	 if($line =~ /$ext_notcoded/) {
	 	 	 $not_coded_glo = 1;
	 	 	 my $prn = substr($line,53,3);
	 	 	 my $cmd_del = "sed -i '/$prn/d' $cf";
	 	 	 system($cmd_del);
	 	 }
	 }
	 close($fid_r);
	 
	 return $not_coded_glo;
}


sub dlt_glonass {
	my ($srcdir, $dstdir, $sitelist, $gfzrnx) = @_;
	
	my $prn = "G01-32,R01-26,E01-36,C01-61,J01-07";
  my @allrinexfiles=glob "$srcdir"."*o";
  foreach my $rinexo (@allrinexfiles) {
  	 my $shortname = substr($rinexo,length($srcdir),12);
  	 my $csite = substr($shortname,0,4);
  	 ##print "$shortname $csite\n";
  	 my $cmd_del = "sed -i '/ $csite/d' $sitelist";
  	 
  	 my $rnxv = get_rinex_version($rinexo);
  	 if($rnxv < 3.03) {
  	 	 print "Remove LOWER Site: $csite  rinexv: $rnxv\n ";
  	 	 system($cmd_del);
  	 }
  	 else {
  	 	 my $cmd_gfzrnx = "$gfzrnx -vo 3 -finp $rinexo -fout $dstdir/$shortname -f -q -prn $prn";
  	 	 system($cmd_gfzrnx);
  	 	 #if(! -e "$dstdir/$shortname") {
  	 	 #  print "Remove FAILED Site: $csite  rinexv: $rnxv\n ";
  	 	 #  system($cmd_del);
  	 	 #}
  	 }
  }
}

sub get_rinex_version {
	 my ($rinexo) = @_;
	 
	 my $ext_rinexv = "RINEX VERSION / TYPE";
	 my $ext_eof = "END OF HEADER";
	 my $rnxv = 0.0;
	 
	 open my $fid_r,"< $rinexo";
	 while(<$fid_r>) {
		 my $line = $_;
		 if($line =~ /$ext_eof/) {
		 	 last;
		 }
		 if($line =~ /$ext_rinexv/) {
		 	 $rnxv = substr($line,5,4);
		 }
   }
	 close($fid_r);
	 return $rnxv;
}