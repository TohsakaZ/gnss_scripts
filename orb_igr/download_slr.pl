#!/home/software/perl-5.24.0/bin/perl
## 
#  Usage   : download SLR files;
#  Created : Yuan Yongqiang 2019/07/03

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

#### SLR files
 my @slr_sats = ("galileo101","galileo102","galileo103","galileo104","galileo201","galileo202","galileo203","galileo204",
                 "galileo205","galileo206","galileo207","galileo208","galileo209","galileo210","galileo211","galileo212",
                 "galileo213","galileo214","galileo215","galileo216","galileo217","galileo218","galileo219","galileo220",
                 "galileo221","galileo222","qzs1","qzs2","qzs3","qzs4","beidou3m2","beidou3m3","beidou3m9","beidou3m10",
                 "compassg1","compassi3","compassi5","compassi6b","compassm3");
 #my $nslr = 39;
 my $nslr = $#slr_sats + 1;
 my $slr_dir = "$current_dir/../../SLR";
 my $slrftp_site ="edc.dgfi.tum.de";
 my $ftp_user = "anonymous";
 my $ftp_pswd = "yyq_whusgg";
 my $slrftp = Net::FTP->new($slrftp_site,Timeout => 30)    or die "Can't connect: $@\n";  
 $slrftp->login($ftp_user, $ftp_pswd)    or die "Could not log in.\n";
 $slrftp->binary;  # Very important, ZIP files must be downloaded in BINARY format.
 for(my $isat=1; $isat<=$nslr; $isat++) {
 		my $cname = $slr_sats[$isat-1];
 		my $lfirst = 1;
 		for(my $iday=0; $iday<=2; $iday++) {
	 		my $xdoy = $doy + $iday;
	 		my ($slryear,$slrmonth,$slrday) = doy2monthday($year, $xdoy);
	 		my $slr_remote ="/pub/slr/data/npt_crd/$cname/$slryear";
 			$slrftp->cwd($slr_remote);
 			my $request = $cname."_".$slryear.sprintf("%02d",$slrmonth).".npt";
 			if(! -e "$slr_dir/$request") {
 				$slrftp->get($request, "$slr_dir/$request");
 				$lfirst = 0;
 			}
 			else {
 				  my $remote_size = $slrftp->size($request);
		 			print "remote_size = $remote_size   ";
		 			my @local_args = stat("$slr_dir/$request");
		 			my $local_size = $local_args[7];
		 			print "Local_size = $local_size\n";
		 			if($local_size == $remote_size) {
		 				;
		 			}
		 			else {
	 					system("rm $slr_dir/$request");
	 					$slrftp->get($request, "$slr_dir/$request");
 				  }
 			}
 	  }
 }
 $slrftp->quit;