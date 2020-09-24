#!/home/software/perl-5.24.0/bin/perl
 use strict;
 use warnings;
 use Net::FTP;
 use Getopt::Long;
 use File::Copy;
 use File::Slurp qw/read_file/;
 use File::Path qw( make_path );
 use FTP_igs;
 use Libcom;
 use Data::Dumper;
 use File::Basename;
 use Class::Struct;
 use Time;

#use threads;

 if ($#ARGV+1==0) {
 		usage();
 		
 		exit;
 }
 
 my $year=0;
 my $doy=0;
 my $count=1;
 my $site_list="";
 my $save_dir="";
 
 GetOptions (
		"year=i" => \$year,
		"doy=i" => \$doy,
		"count=i" => \$count,
		"list=s" => \$site_list,
		"save=s" => \$save_dir,
   	 );
   	 
 if ($year==0 or $doy==0) {
 		print "Invalid parameters -year or -doy\n";
 		exit;
 }
 
 if ("x".$save_dir."x" eq  "xx") {
 		print "Invalid parameters -save\n";
 		exit;
 }
 
 print "$year\n";
 print "$doy\n";
 print "$count\n";
 print "$site_list\n";
 print "$save_dir\n";
 
 my $cyr = substr($year,2,2);
 
 if ("x".$site_list."x" eq  "xx") {
 		print "No specific sitelist, download all obs aviable on FTP.\n";
 		
 		for(my $icount=0;$icount<abs($count);$icount++) {
	 		my $my_doy=$doy+($count/abs($count))*$icount;
	 		my $cdoy=$my_doy;
	 		if ($my_doy<10){
	 			$cdoy= "00".$cdoy;
	 		}
	 		else {
		 			if ($my_doy<100){
		 				$cdoy= "0".$cdoy;
		 			}
		 		}
	 		
	 		my $save_path = $save_dir."/".$year;
	 		mkdir($save_path) if(! -d $save_path );
	 		$save_path =  $save_path."/".$cdoy;
	 		mkdir($save_path) if(! -d $save_path );
	 		
	 		my $save_path_igs =  $save_path."/igs";
	 		my $save_path_mgex =  $save_path."/mgex";
	 		mkdir($save_path_igs) if(! -d $save_path_igs );
	 		mkdir($save_path_mgex) if(! -d $save_path_mgex );
			
	 		my $ftp = Net::FTP->new("igs.ensg.ign.fr",Timeout => 30)    or die "Can't connect: $@\n";  
			$ftp->login("anonymous", "yyq_whusgg")    or die "Could not log in.\n";
			$ftp->binary;  # Very important, ZIP files must be downloaded in BINARY format.
	 		
	 		my $data_dir = "/pub/igs/data/$year/$cdoy";
	 		
	 		my $tmp;
	 		
	 		$ftp->cwd($data_dir);
	 		my @data_list = $ftp->ls();
	 		
	 		for $tmp(@data_list) {
	 			
	 			print "$tmp\n";
	 			
	 			my $ext_mgex = $year.$cdoy."0000_01D_MN.rnx.gz";
	 			if($tmp =~ /$ext_mgex/) {
	 				if (! -e "$save_path_mgex/$tmp") {
		 				$ftp->get($tmp, "$save_path_mgex/$tmp");
		 			}
 	 			}
# 	 			my $ext_igs = $cdoy."0.".$cyr."d.Z";
#	 			if($tmp =~ /$ext_igs/) {
#	 				if (! -e "$save_path_igs/$tmp") {
#		 					$ftp->get($tmp, "$save_path_igs/$tmp");
#		 				}
# 	 			}
#	 			if ($tmp =~ m/\w{9}_\w{1}_\d{11}_01D_30S_MO.crx.gz/) {
#		 			if (! -e "$save_path_mgex/$tmp") {
#		 				$ftp->get($tmp, "$save_path_mgex/$tmp");
#		 			}
#		 		}
#		 		else {
#		 			if ($tmp =~ m/\w{4}\d{3}\w{1}\.\d{2}d.Z/) {
#		 				if (! -e "$save_path_igs/$tmp") {
#		 					$ftp->get($tmp, "$save_path_igs/$tmp");
#		 				}
#		 			}
#	 			}
	 		}
		  $ftp->quit;
	 }
 }
 else
 {
	 	my @sites = read_sitelist($site_list);
	 
 		for(my $icount=0;$icount<abs($count);$icount++) {
	 		my $my_doy=$doy+($count/abs($count))*$icount;
 			my $cdoy=$my_doy;
 			if ($my_doy<10){
 				$cdoy= "00".$cdoy;
 			}
 			else {
	 			if ($my_doy<100){
	 				$cdoy= "0".$cdoy;
	 			}
	 		}
	 		
	 		my $save_path = $save_dir."/".$year;
	 		mkdir($save_path) if(! -d $save_path );
	 		$save_path =  $save_path."/".$cdoy;
	 		mkdir($save_path) if(! -d $save_path );
	 		
	 		my $save_path_igs =  $save_path."/igs";
	 		my $save_path_mgex =  $save_path."/mgex";
	 		mkdir($save_path_igs) if(! -d $save_path_igs );
	 		mkdir($save_path_mgex) if(! -d $save_path_mgex );
			
	 		my $ftp = Net::FTP->new("igs.ensg.ign.fr",Timeout => 30)    or die "Can't connect: $@\n";  
			$ftp->login("anonymous", "yyq_whusgg")    or die "Could not log in.\n";
			$ftp->binary;  # Very important, ZIP files must be downloaded in BINARY format.
	 		
	 		my $data_dir = "/pub/igs/data/campaign/mgex/daily/rinex3/$year/$cdoy";
	 		my $tmp;
	 		
	 		$ftp->cwd($data_dir);
	 		my @data_list = $ftp->ls();
	 		
	 		for(my $isite=0;$isite<$#sites+1;$isite++) {
	 			my $site_name = $sites[$isite];
	 			for $tmp(@data_list) {
	 				if (lc(substr($tmp,0,4)) eq lc($site_name)) {
	 					if ($tmp =~ m/\w{9}_\w{1}_\d{11}_01D_30S_MO.crx.gz/) {
		 					if (! -e "$save_path_mgex/$tmp") {
		 						$ftp->get($tmp, "$save_path_mgex/$tmp");
		 					}
		 				}
		 				else {
		 					if ($tmp =~ m/\w{4}\d{3}\w{1}\.\d{2}d/) {
		 						if (! -e "$save_path_igs/$tmp") {
		 							$ftp->get($tmp, "$save_path_igs/$tmp");
		 						}
		 					}
	 					}
	 				}
	 			}
		  }
	 $ftp->quit;
	 }
 }
	
	sub usage {
	 print <<TEXT;

 $0 to get GNSS observation *.d data from related igsIGN ftp-site
	
 Usage: $0
	 -year integer set_year (necessary);
	 -doy integer set_doy (necessary);
	 -count days counting from doy, can be both postive and negative. (optional, default 1);
	 -list given site_list file (optional, default to download all available file);
	 -save set_save_path (necessary).
TEXT
	 exit(1);
 }
 