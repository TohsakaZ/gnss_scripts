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
 use Data::Dumper;
 use File::Basename;
 use Class::Struct;
 use Cwd;
 
 my ($sec,$min,$hour,$day,$mon,$year0,$wday,$yday,$isdst) = gmtime(); 
 
 my $ipnode = "ipnode04";
 if($hour % 2 == 1) {
 	 $ipnode = "ipnode05";
 }
 else {
 	 $ipnode = "ipnode04";
 }
 
 if($hour != 0 and $hour != 3 and $hour != 6 and $hour != 9 and $hour != 12 and $hour != 15 and $hour != 18 and $hour != 21)  {
 	 print "Not the Updating hour of ultra processing. Omit.\n";
 	 exit;
 }
 
 chdir("/home/yuanyongqiang/projects/orb_igu/scripts");
 my $cmd_sbatch = "sbatch -w $ipnode ./pod_ultra_proc.pl";
 print "$cmd_sbatch\n";
 system($cmd_sbatch);
 
 