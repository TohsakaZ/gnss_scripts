#!/home/software/perl-5.24.0/bin/perl
## 
#  Usage   : split list files
#  Created : Yuan Yongqiang 2019/06/28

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
 #my ($sec,$min,$hour,$day,$mon,$year0,$wday,$yday,$isdst) = gmtime(); 
 
 ## For output
 my $list;
 my $src = "";
 my $dst = "";
 GetOptions (
		"list=s" => \$list,
		"src=s" => \$src,
		"dst=s" => \$dst,
   	 );
 
 my @lists = ();
 my $fid;
 my $nlists = 0;
 open($fid, " < $list");
 while(<$fid>) {
 	 my $line = $_;
 	 push @lists, substr($line,0,length($line) - 1);
 	 $nlists = $nlists + 1;
 }
 close $fid;
 
 for(my $ilist = 1; $ilist <= $nlists; $ilist ++) {
 		my $file_zip = $lists[$ilist-1];
 		my $dst_name = substr($file_zip,-37,34);
   	my $src_name = substr($file_zip,-37,37);
 		if(! -e "$dst/$dst_name") {
 			system("cp $src/$src_name $dst/");
 		  system("gunzip $dst/$src_name");
 		  if(-e "$dst/$src_name") {
 		  	system("rm $dst/$src_name");
 		  }
 		}
 }