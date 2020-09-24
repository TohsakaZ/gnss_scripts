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
 my $save_dir="";
 
 GetOptions (
		"year=i" => \$year,
		"doy=i" => \$doy,
		"count=i" => \$count,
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
 print "$save_dir\n";
 
 my $cyr = substr($year,2,2);
 
 
 		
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
	 		
	 	my $ftp = Net::FTP->new("igs.gnsswhu.cn",Timeout => 30)    or die "Can't connect: $@\n";  
		$ftp->login("anonymous", "yyq_whusgg")    or die "Could not log in.\n";
		$ftp->binary;  # Very important, ZIP files must be downloaded in BINARY format.
	 		
	 	my $brdg_dir = "/pub/gps/data/daily/$year/$cdoy/$cyr"."n";
	 	my $brdr_dir = "/pub/gps/data/daily/$year/$cdoy/$cyr"."g";
	 	my $brdm_dir = "/pub/gnss/mgex/daily/rinex3/$year/$cdoy/$cyr"."p";
	 	my $brdg_file = "brdc$cdoy"."0.$cyr"."n.Z";
	 	my $brdr_file = "brdc$cdoy"."0.$cyr"."g.Z";
	 	my $brdm_file = "brdm$cdoy"."0.$cyr"."p.Z";
	 	
	 	if (! -e "$save_path/".substr($brdg_file,0,12)) {
		 	$ftp->cwd($brdg_dir);
		 	$ftp->get($brdg_file, "$save_path/$brdg_file");
		 	system("gzip -d -f $save_path/$brdg_file");
		}
		if (! -e "$save_path/".substr($brdr_file,0,12)) {
		 	$ftp->cwd($brdr_dir);
		 	$ftp->get($brdr_file, "$save_path/$brdr_file");
		 	system("gzip -d -f $save_path/$brdr_file");
		}
		if (! -e "$save_path/".substr($brdm_file,0,12)) {
		 	$ftp->cwd($brdm_dir);
		 	$ftp->get($brdm_file, "$save_path/$brdm_file");
		 	system("gzip -d -f $save_path/$brdm_file");
		}
		
	 	$ftp->quit;
 }
	 		
	sub usage {
	 print <<TEXT;

 $0 to get GNSS navigation *.g *.n and *.p data from related igswhu ftp-site
	
 Usage: $0
	 -year integer set_year (necessary)
	 -doy integer set_doy (necessary)
	 -count days counting from doy, can be both postive and negative. (optional, default 1)
	 -save set_save_path (necessary)
TEXT
	 exit(1);
 }
 