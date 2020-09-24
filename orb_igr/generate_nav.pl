#!/home/software/perl-5.24.0/bin/perl
## 
#  Usage   : generate rnx nav files
#  Created : Yuan Yongqiang 2019/06/21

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
 use POSIX;
 
 ## GET ARGS
 my $year = 0;       # year 
 my $doy = 0;        # doy
 my $hour = 0;       # hour
 my $session = 0;    # in hours
 my $zipdir = "";    # 
 my $mixdir = "";    # 
 my $pdudir = "";    # 
 GetOptions (
		"year=i" => \$year,
		"doy=i" => \$doy,
		"hour=i" => \$hour,
		"session=i" => \$session,
		"zip=s" => \$zipdir,
		"mix=s" => \$mixdir,
		"pdu=s" => \$pdudir,
   	 );
 
 my $ndays = POSIX::ceil($session/24);
 
 for(my $iday = 0; $iday<$ndays; $iday++) {
 		my $cyr  = substr($year,2,2);
 		my $cdoy = sprintf("%03d",$doy+$iday);
 		
 		my $zipdir_ext = $zipdir."/$year/$cdoy/site";
 		my $mixdir_ext = $mixdir."/$year/$cdoy";
 		if(! -d $mixdir_ext) {
 			system("mkdir -p $mixdir_ext");
 		}
 		system("rm -rf $mixdir_ext/*");
 		
 		my @allfiles=glob "$zipdir_ext"."/*";
 		foreach my $file (@allfiles) {
 			system("cp $file $mixdir_ext/");
 			my $file_cut = substr($file,length($zipdir_ext)+1,length($file) - 1 - length($zipdir_ext));
 			#print "$file_cut\n";
 			system("gunzip $mixdir_ext/$file_cut");
 			if(-e "$mixdir_ext/$file_cut") {
 			system("rm $mixdir_ext/$file_cut");
 			}
 		}
 }