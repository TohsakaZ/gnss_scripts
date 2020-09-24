#!/home/software/perl-5.24.0/bin/perl
## 
#  Usage   : Clear Downloaded Obs and nav files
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

 ## GET UTC TIME
 my ($sec,$min,$hour,$day,$mon,$year0,$wday,$yday,$isdst) = gmtime();
 my $year = $year0 + 1900;
 my $cyr = substr($year,2,2);
 # previous day   $yday + 1 -> current time;  $yday -> previous day for igr processing
 my $doy = $yday + 1 - 1;
 my $mjd = yeardoy2mjd($year, $doy);
 
 ## Get Current Directory
 my $current_dir = getcwd();
 
# my @clear_year = ();
# my @clear_doy  = ();
 ## remove 7 days ago with a buffer of 7 days.
 # Omit ../ftpdowns/dat/daily since we set CacheTimeout = 3 in FtpDaily.Conf
 # Omit ../ftpdowns/ftpserver/$pyear/$pdoy since it is cleared in sort_downloaded_files.pl
 for(my $iday = 7; $iday<=14; $iday++ ) {
 		my ($pyear, $pdoy) = mjd2yeardoy($mjd-$iday);
 		my $zipobsdir = $current_dir."/../obs/zip/$pyear/".sprintf("%03d",$pdoy);
 		if(-d $zipobsdir) {
# 			push @clear_year,$pyear;
# 			push @clear_doy ,$pdoy;
 			system("rm -r $zipobsdir");
 		}
 		my $zipnavdir = $current_dir."/../nav/zip/$pyear/".sprintf("%03d",$pdoy);
 		if(-d $zipnavdir) {
 			system("rm -r $zipnavdir");
 		}
 		my $mix_daily = $current_dir."/../obs/mix/daily/$pyear/".sprintf("%03d",$pdoy);
 		if(-d $mix_daily {
 			system("rm -r $mix_daily");
 		}
 		my $mix_3d = $current_dir."/../obs/mix/3d/$pyear/".sprintf("%03d",$pdoy);
 		if(-d $mix_3d {
 			system("rm -r $mix_3d");
 		}
 		$mix_daily = $current_dir."/../nav/mix/daily/$pyear/".sprintf("%03d",$pdoy);
 		if(-d $mix_daily {
 			system("rm -r $mix_daily");
 		}
 		$mix_3d = $current_dir."/../nav/mix/3d/$pyear/".sprintf("%03d",$pdoy);
 		if(-d $mix_3d {
 			system("rm -r $mix_3d");
 		}
 }