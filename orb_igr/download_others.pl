#!/home/software/perl-5.24.0/bin/perl
## 
#  Usage   : download DCB, SINEX files; UPDATE EOP FILES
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
 
 my $current_dir = getcwd();
 
 my $year = $year0 + 1900;
 my $cyr = substr($year,2,2);
 # previous day   $yday + 1 -> current time;  $yday -> previous day for igr processing
 my $doy = $yday + 1 - 1;   
 #$doy = $doy - 2;
 my ($tyear,$tmonth,$tday) = doy2monthday($year, $doy);
 
 
#### DCB files
 my $dcb_dir = "$current_dir/../dcb";
 #my $dcb_dir = "/home/yuanyongqiang/projects/orb_igr/dcb";
 #system("rm $dcb_dir/*");
 my $igr_year =  $tyear;
 my $igr_month = $tmonth;
 my $p1c1_dcb_igr = "P1C1".substr($igr_year,2,2).sprintf("%02d",$igr_month).".DCB";
 my $p1p2_dcb_igr = "P1P2".substr($igr_year,2,2).sprintf("%02d",$igr_month).".DCB";
 my $p2c2_dcb_igr = "P2C2".substr($igr_year,2,2).sprintf("%02d",$igr_month).".DCB";
 
 my $actual_year =  $tyear;
 my $actual_year2=  $tyear;
 my $actual_month = $tmonth - 1;
 my $actual_month2= $tmonth - 2;
 if($actual_month <= 0 ) {	
 		$actual_month = $actual_month + 12;
 		$actual_year = $actual_year - 1;
 }
 if($actual_month2<= 0 ) {	
 		$actual_month2= $actual_month2+ 12;
 		$actual_year2= $actual_year2- 1;
 }
 my $p1c1_dcb_act = "P1C1".substr($actual_year,2,2).sprintf("%02d",$actual_month).".DCB";
 my $p1p2_dcb_act = "P1P2".substr($actual_year,2,2).sprintf("%02d",$actual_month).".DCB";
 my $p2c2_dcb_act = "P2C2".substr($actual_year,2,2).sprintf("%02d",$actual_month)."_RINEX.DCB";
 my $p1c1_dcb_act2= "P1C1".substr($actual_year2,2,2).sprintf("%02d",$actual_month2).".DCB";
 my $p1p2_dcb_act2= "P1P2".substr($actual_year2,2,2).sprintf("%02d",$actual_month2).".DCB";
 my $p2c2_dcb_act2= "P2C2".substr($actual_year2,2,2).sprintf("%02d",$actual_month2)."_RINEX.DCB";
 
 my $ftp_site ="ftp.aiub.unibe.ch";
 my $ftp_user = "anonymous";
 my $ftp_pswd = "yyq_whusgg";
 my $ftp = Net::FTP->new($ftp_site,Timeout => 30)    or die "Can't connect: $@\n";
 $ftp->login($ftp_user, $ftp_pswd)    or die "Could not log in.\n";
 $ftp->binary;  # Very important, ZIP files must be downloaded in BINARY format.
 
 my $which_month = 0;
 
 my $code_dir ="/CODE/$actual_year";
 $ftp->cwd($code_dir);
 my $file_mode="*.DCB.Z";
 my @items=$ftp->ls($file_mode);
 my $p1c1_ok = 0;
 my $p1p2_ok = 0;
 my $p2c2_ok = 0;
 foreach my $item (@items) {
 		if($item =~ /$p1c1_dcb_act/) {
 			next if(-e "$dcb_dir/$p1c1_dcb_igr");
 			$ftp->get($item, "$dcb_dir/$item");
 			$p1c1_ok = 1;
 		}
 		if($item =~ /$p1p2_dcb_act/) {
 			next if(-e "$dcb_dir/$p1p2_dcb_igr");
 			$ftp->get($item, "$dcb_dir/$item");
 			$p1p2_ok = 1;
 		}
 		if($item =~ /$p2c2_dcb_act/) {
 			next if(-e "$dcb_dir/$p2c2_dcb_igr");
 			$ftp->get($item, "$dcb_dir/$item");
 			$p2c2_ok = 1;
 		}
 }
 
 if($p1c1_ok == 1 and $p1p2_ok == 1 and $p2c2_ok == 1) {
 		$which_month = 1;
 }
 else {
 		#system("rm $dcb_dir/*");
 		$code_dir ="/CODE/$actual_year2";
 		$ftp->cwd($code_dir);
 		@items=$ftp->ls($file_mode);
 		$p1c1_ok = 0;
 		$p1p2_ok = 0;
 	  $p2c2_ok = 0;
 		foreach my $jtem (@items) {
	 		if($jtem =~ /$p1c1_dcb_act2/) {
	 			next if(-e "$dcb_dir/$p1c1_dcb_igr");
	 			$ftp->get($jtem, "$dcb_dir/$jtem");
	 			$p1c1_ok = 1;
	 		}
	 		if($jtem =~ /$p1p2_dcb_act2/) {
	 			next if(-e "$dcb_dir/$p1p2_dcb_igr");
	 			$ftp->get($jtem, "$dcb_dir/$jtem");
	 			$p1p2_ok = 1;
	 		}
	 		if($jtem =~ /$p2c2_dcb_act2/) {
	 			next if(-e "$dcb_dir/$p2c2_dcb_igr");
	 			$ftp->get($jtem, "$dcb_dir/$jtem");
	 			$p2c2_ok = 1;
	 		}
    }
    if($p1c1_ok == 1 and $p1p2_ok == 1 and $p2c2_ok == 1) {
 			$which_month = 2;
 		}
 }
 
 if($which_month==0) {
 		print("FATAL ERROR: NO DCBs ARE DOWNLOADED!\n");
 }
 else {
 		if($which_month==1) {
 			printf("Normal End. DCBs DOWNLOADED: $p1c1_dcb_act $p1p2_dcb_act $p2c2_dcb_act\n");
 			if(-e "$dcb_dir/$p1c1_dcb_act") { system("mv $dcb_dir/$p1c1_dcb_act  $dcb_dir/$p1c1_dcb_act"."_tmp"); }
 			system("gunzip $dcb_dir/$p1c1_dcb_act".".Z");
 			if(-e "$dcb_dir/$p1p2_dcb_act") { system("mv $dcb_dir/$p1p2_dcb_act  $dcb_dir/$p1p2_dcb_act"."_tmp"); }
 			system("gunzip $dcb_dir/$p1p2_dcb_act".".Z");
 			if(-e "$dcb_dir/$p2c2_dcb_act") { system("mv $dcb_dir/$p2c2_dcb_act  $dcb_dir/$p2c2_dcb_act"."_tmp"); }
 			system("gunzip $dcb_dir/$p2c2_dcb_act".".Z");
 			system("mv $dcb_dir/$p1c1_dcb_act $dcb_dir/$p1c1_dcb_igr");
 			if(-e "$dcb_dir/$p1c1_dcb_act"."_tmp") { system("mv $dcb_dir/$p1c1_dcb_act"."_tmp $dcb_dir/$p1c1_dcb_act"); }
 			system("mv $dcb_dir/$p1p2_dcb_act $dcb_dir/$p1p2_dcb_igr");
 			if(-e "$dcb_dir/$p1p2_dcb_act"."_tmp") { system("mv $dcb_dir/$p1p2_dcb_act"."_tmp $dcb_dir/$p1p2_dcb_act"); }
 			system("mv $dcb_dir/$p2c2_dcb_act $dcb_dir/$p2c2_dcb_igr");
 			if(-e "$dcb_dir/$p2c2_dcb_act"."_tmp") { system("mv $dcb_dir/$p2c2_dcb_act"."_tmp $dcb_dir/$p2c2_dcb_act"); }
 		}
 		else {
 			printf("Normal End. DCBS DOWNLOADED: $p1c1_dcb_act2 $p1p2_dcb_act2 $p2c2_dcb_act2\n");
 			if(-e "$dcb_dir/$p1c1_dcb_act2") { system("mv $dcb_dir/$p1c1_dcb_act2  $dcb_dir/$p1c1_dcb_act2"."_tmp"); }
 			system("gunzip $dcb_dir/$p1c1_dcb_act2".".Z");
 			if(-e "$dcb_dir/$p1p2_dcb_act2") { system("mv $dcb_dir/$p1p2_dcb_act2  $dcb_dir/$p1p2_dcb_act2"."_tmp"); }
 			system("gunzip $dcb_dir/$p1p2_dcb_act2".".Z");
 			if(-e "$dcb_dir/$p2c2_dcb_act2") { system("mv $dcb_dir/$p2c2_dcb_act2  $dcb_dir/$p2c2_dcb_act2"."_tmp"); }
 			system("gunzip $dcb_dir/$p2c2_dcb_act2".".Z");
 			system("mv $dcb_dir/$p1c1_dcb_act2 $dcb_dir/$p1c1_dcb_igr");
 			if(-e "$dcb_dir/$p1c1_dcb_act2"."_tmp") { system("mv $dcb_dir/$p1c1_dcb_act2"."_tmp $dcb_dir/$p1c1_dcb_act2"); }
 			system("mv $dcb_dir/$p1p2_dcb_act2 $dcb_dir/$p1p2_dcb_igr");
 			if(-e "$dcb_dir/$p1p2_dcb_act2"."_tmp") { system("mv $dcb_dir/$p1p2_dcb_act2"."_tmp $dcb_dir/$p1p2_dcb_act2"); }
 			system("mv $dcb_dir/$p2c2_dcb_act2 $dcb_dir/$p2c2_dcb_igr");
 			if(-e "$dcb_dir/$p2c2_dcb_act2"."_tmp") { system("mv $dcb_dir/$p2c2_dcb_act2"."_tmp $dcb_dir/$p2c2_dcb_act2"); }
 		}
 }
 $ftp->quit;
 
 

#### SNX files
 my $snx_dir = "$current_dir/../snx";
 #system("rm $snx_dir/*");
 
 my $ndownfiles = 0;
 my @lists_year = ();
 my @lists_gwk = ();
 
 my $mjd = yeardoy2mjd($year, $doy);
 my ($gwk,$gwkd)= mjd2gwkd($mjd);
 my $bf_month_gwk1=$gwk-3;
 my $bf_month_gwk2=$gwk-4;
 my $bf_month_gwk3=$gwk-5;
 my $year_bef = $year;
 my $year_nex = $year;
 if($doy < 40) {
 		$year_bef = $year_bef-1;
 }
 if($doy > 320) {
 		$year_nex = $year_nex+1;
 }
 for(my $iyear = $year_bef; $iyear<=$year_nex; $iyear++) {
 		$ndownfiles = $ndownfiles +3;
 		push @lists_year, $iyear;
 		push @lists_year, $iyear;
 		push @lists_year, $iyear; 
 		push @lists_gwk, $bf_month_gwk1;
 		push @lists_gwk, $bf_month_gwk2;
 		push @lists_gwk, $bf_month_gwk3;
 }
 my $snxftp_site ="igs.ensg.ign.fr";
 my $snxftp = Net::FTP->new($snxftp_site,Timeout => 30)    or die "Can't connect: $@\n";  
 $snxftp->login($ftp_user, $ftp_pswd)    or die "Could not log in.\n";
 $snxftp->binary;  # Very important, ZIP files must be downloaded in BINARY format.
 for(my $idown =1; $idown <=$ndownfiles; $idown++) {
 		my $gwk_dir = "/pub/igs/products/".sprintf("%04d",$lists_gwk[$idown-1]);
 		print("$gwk_dir\n");
 		my $localname = "igs".substr($lists_year[$idown-1],2,2)."P".sprintf("%04d",$lists_gwk[$idown-1]).".snx.Z";
 		my $localname_unzip = substr($localname,0,14);
 		print("$localname\n");
 		$snxftp->cwd($gwk_dir);
 		$file_mode = "*.snx.Z";
 		@items = ();
 		@items=$snxftp->ls($file_mode);
 		foreach my $stem (@items) {
 			if($stem =~ /$localname/) {
 				next if(-e "$snx_dir/$localname_unzip");
 				print("Downloading: $stem\n");
 				$snxftp->get($stem, "$snx_dir/$stem");
 				system("gunzip $snx_dir/$stem");
 			}
 		}
 }
 $snxftp->quit;
 

### PROD : CODE\GFZ\WUM SP3 FILES  
 my $prod_dir = "$current_dir/../prod";
 my $prodftp_site ="igs.ensg.ign.fr";
 my $prodftp = Net::FTP->new($prodftp_site,Timeout => 30)    or die "Can't connect: $@\n";  
 $prodftp->login($ftp_user, $ftp_pswd)    or die "Could not log in.\n";
 $prodftp->binary;  # Very important, ZIP files must be downloaded in BINARY format.
 ## 14 days ago to now
 for(my $ixdoy = 0;  $ixdoy <= 14; $ixdoy ++) {
   my ($pgwk,$pgwkd)= mjd2gwkd($mjd - $ixdoy);
   
   my $proddir = "/pub/igs/products/mgex/$pgwk";
   $prodftp->cwd($proddir);
 	 my $prod_mode = "*_ORB.SP3.gz";
 	 my $ext_wum = "WUM0MGXFIN_".$year.sprintf("%03d",$doy-$ixdoy)."0000";
 	 my $ext_gfz = "GFZ0MGXRAP_".$year.sprintf("%03d",$doy-$ixdoy)."0000";
 	 my $ext_cod = "COD0MGXFIN_".$year.sprintf("%03d",$doy-$ixdoy)."0000";
 	 my @prod_items = $prodftp->ls($prod_mode);
 	 my $local_prod = "";
 	 foreach my $prod_item (@prod_items) {
 	 	 #print "$prod_item\n";
 	 	 if($prod_item =~ /$ext_wum/) {
 	 	 	 $local_prod = $prod_dir."/wum/$pgwk";
 	 	 	 mkdir($local_prod) if(! -d $local_prod);
 	 	 	 my $local_unzipped = substr($prod_item,0,length($prod_item)-3);
 	 	 	 print "$local_unzipped\n";
 	 	 	 if(! -e "$local_prod/$local_unzipped") {
 	 	 	 	 $prodftp->get($prod_item, "$local_prod/$prod_item");
 	 	 	 	 system("gunzip $local_prod/$prod_item");
 	 	 	 }
 	 	 }
 	 	 if($prod_item =~ /$ext_gfz/) {
 	 	 	 $local_prod = $prod_dir."/gfz/$pgwk";
 	 	 	 mkdir($local_prod) if(! -d $local_prod);
 	 	 	 my $local_unzipped = substr($prod_item,0,length($prod_item)-3);
 	 	 	 if(! -e "$local_prod/$local_unzipped") {
 	 	 	 	 $prodftp->get($prod_item, "$local_prod/$prod_item");
 	 	 	 	 system("gunzip $local_prod/$prod_item");
 	 	 	 }
 	 	 }
 	 	 if($prod_item =~ /$ext_cod/) {
 	 	 	 $local_prod = $prod_dir."/code/$pgwk";
 	 	 	 mkdir($local_prod) if(! -d $local_prod);
 	 	 	 my $local_unzipped = substr($prod_item,0,length($prod_item)-3);
 	 	 	 if(! -e "$local_prod/$local_unzipped") {
 	 	 	 	 $prodftp->get($prod_item, "$local_prod/$prod_item");
 	 	 	 	 system("gunzip $local_prod/$prod_item");
 	 	 	 }
 	 	 }
 	 }
 }
 $prodftp->quit;
 