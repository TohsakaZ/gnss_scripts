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
 
 chdir("/home/zhenghongjie/iGMAS/Scirpts/orb_igr");
 
 ## GET UTC TIME
 my ($sec,$min,$hour,$day,$mon,$year0,$wday,$yday,$isdst) = gmtime(); 
 
 my $year = $year0 + 1900;
 my $cyr = substr($year,2,2);
 my $doy = $yday + 1 - 1;           ## previous day
 my $cdoy = sprintf("%03d",$doy);
 my $mjd = yeardoy2mjd($year, $doy);
 my $gwk=0;
 my $gwkd=0;
 ($gwk,$gwkd)= mjd2gwkd($mjd);
 
 ## Get Current Directory
 my $current_dir = getcwd();
 
 my $ftpdir = "/home/zhenghongjie/iGMAS/software/ftpdowns/bin";
 print "Entering Directory: $ftpdir\n";
 chdir($ftpdir);
 print "Current Directory: $ftpdir\n";
 print "Running: FtpDaily\n";
 system("./FtpDaily");
 print "Normal End: FtpDaily\n";
 
 print "Entering Directory: $current_dir\n";
 chdir($current_dir);
 print "Current Directory: $current_dir\n";
 print "Running: sort_downloaded_files.pl\n";
 system("perl ./sort_downloaded_files.pl");
 print "Normal End: sort_downloaded_files.pl\n";
 
