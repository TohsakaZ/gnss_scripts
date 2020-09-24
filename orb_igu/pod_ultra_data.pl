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
 
#while (1) {
 	
 chdir("/home/zhenghongjie/iGMAS/Scripts/orb_igu");
 
 ## GET UTC TIME
 my ($sec,$min,$hour,$day,$mon,$year0,$wday,$yday,$isdst) = gmtime(); 
 
 my $year = $year0 + 1900;
 my $cyr = substr($year,2,2);
 my $doy = $yday + 1 ;           ## current day
 #print "$doy\n";
 #print "$hour\n";
 #exit;
 
 my $cdoy = sprintf("%03d",$doy);
 my $mjd = yeardoy2mjd($year, $doy);
 my $gwk=0;
 my $gwkd=0;
 ($gwk,$gwkd)= mjd2gwkd($mjd);
 
 ## Get Current Directory
 my $current_dir = getcwd();
 
 my $ftpdir = "$current_dir/../../software/ftpdowns/bin";
 my $ultra_data_log = "$current_dir/../../log/pod_ultra_data.log";
 #print "Entering Directory: $ftpdir\n";
 #chdir($ftpdir);
 #print "Current Directory: $ftpdir\n";
 #print "Running: FtpHourly\n";
 #system("./FtpHourly > $ultra_data_log");
 #print "Normal End: FtpHourly\n";
 
 print "Entering Directory: $current_dir\n";
 chdir($current_dir);
 print "Current Directory: $current_dir\n";
 print "Running: sort_downloaded_files.pl\n";
 system("perl ./sort_downloaded_files.pl");
 print "Normal End: sort_downloaded_files.pl\n";
 
 print "Entering Directory: $current_dir\n";
 chdir($current_dir);
 print "Current Directory: $current_dir\n";
 print "Running: clear_obs_nav.pl\n";
 system("perl ./clear_obs_nav.pl");
 print "Normal End: clear_obs_nav.pl\n";
 
#}