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
 
 my $year = 0;
 my $doy = 0;
 GetOptions (
		"year=i" => \$year,
		"doy=i" => \$doy,
   	 );
 if($year == 0 or $doy==0) {
 	 ## GET UTC TIME
 	 my ($sec,$min,$hour,$day,$mon,$year0,$wday,$yday,$isdst) = gmtime(); 
 	 $year = $year0 + 1900;
 	 # previous day   $yday + 1 -> current time;  $yday -> previous day for igr processing
   $doy = $yday + 1 - 1;   
 }
 my $cdoy = sprintf("%03d",$doy);
 ## For output
 printf("YEAR= $year\n");
 printf("CDOY= $cdoy\n");
 
 my $current_dir = getcwd();
 my $save = "$current_dir/../leo";
 
 my $ftp_site ="isdcftp.gfz-potsdam.de";
 my $ftp_user = "anonymous";
 my $ftp_pswd = "yyq_whusgg";
 my $ftp = Net::FTP->new($ftp_site,Timeout => 30)    or die "Can't connect: $@\n";  
 $ftp->login($ftp_user, $ftp_pswd)    or die "Could not log in.\n";
 $ftp->binary;  # Very important, ZIP files must be downloaded in BINARY format.
 
 my $remotedir ="/grace-fo/Level-1B/JPL/INSTRUMENT/RL04/$year";
 $ftp->cwd($remotedir);
 my ($rqyear,$month,$monthday) = doy2monthday($year, $doy);
 my $request = "gracefo_1B_".$year."-".$month."-".$monthday."_RL04.ascii.noLRI.tgz";
 if(! -e "$remotedir/$request") {
  	$ftp->get($request, "$save/$request");
 }
 $ftp->quit;
 