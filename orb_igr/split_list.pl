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
 my $nthreads;
 GetOptions (
		"list=s" => \$list,
		"nt=i" => \$nthreads,
   	 );
 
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