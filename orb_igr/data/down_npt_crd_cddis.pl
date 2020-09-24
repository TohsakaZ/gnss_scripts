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
 my $save_path="";
 
 GetOptions (
		"year=i" => \$year,
		"doy=i" => \$doy,
		"count=i" => \$count,
		"save=s" => \$save_path,
   	 );
   	 
 if ($year==0 or $doy==0) {
 		print "Invalid parameters -year or -doy\n";
 		exit;
 }
 
 if ("x".$save_path."x" eq  "xx") {
 		print "Invalid parameters -save\n";
 		exit;
 }
 
 my $ftp_site ="cddis.gsfc.nasa.gov";
 my $ftp_usr ="anonymous";
 my $ftp_pwd ="yyq_whusgg";
 my $ftp = Net::FTP->new($ftp_site,Timeout => 30)    or die "Can't connect: $@\n";  
 $ftp->login($ftp_usr, $ftp_pwd)    or die "Could not log in.\n";
 $ftp->binary;

 for(my $icount=0;$icount<abs($count);$icount++) {
 		my $my_doy=$doy+($count/abs($count))*$icount;
 		my $month=0;
 		my $monthday =0;
 		($year, $month, $monthday)=doy2monthday($year, $my_doy);
 		my $cmonth = sprintf("%02d",$month);
 		
 		# compassg1
 		my $compassg1_dir = "/pub/slr/data/npt_crd/compassg1/$year";
		$ftp->cwd($compassg1_dir);
		my $compassg1_file = "compassg1_"."$year$cmonth".".npt";
		if (! -e "$save_path/$compassg1_file") {
			$ftp->get($compassg1_file, "$save_path/$compassg1_file");
		}
		
		# compassi3
		my $compassi3_dir = "/pub/slr/data/npt_crd/compassi3/$year";
		$ftp->cwd($compassi3_dir);
		my $compassi3_file = "compassi3_"."$year$cmonth".".npt";
		if (! -e "$save_path/$compassi3_file") {
			$ftp->get($compassi3_file, "$save_path/$compassi3_file");
		}
		
		# compassi4
		my $compassi4_dir = "/pub/slr/data/npt_crd/compassi4/$year";
		$ftp->cwd($compassi4_dir);
		my $compassi4_file = "compassi4_"."$year$cmonth".".npt";
		if (! -e "$save_path/$compassi4_file") {
			$ftp->get($compassi4_file, "$save_path/$compassi4_file");
		}
		
		# compassi5
		my $compassi5_dir = "/pub/slr/data/npt_crd/compassi5/$year";
		$ftp->cwd($compassi5_dir);
		my $compassi5_file = "compassi5_"."$year$cmonth".".npt";
		if (! -e "$save_path/$compassi5_file") {
			$ftp->get($compassi5_file, "$save_path/$compassi5_file");
		}
		
		# compassi6b
		my $compassi6b_dir = "/pub/slr/data/npt_crd/compassi6b/$year";
		$ftp->cwd($compassi6b_dir);
		my $compassi6b_file = "compassi6b_"."$year$cmonth".".npt";
		if (! -e "$save_path/$compassi6b_file") {
			$ftp->get($compassi6b_file, "$save_path/$compassi6b_file");
		}
		
		# compassis1
		my $compassis1_dir = "/pub/slr/data/npt_crd/compassis1/$year";
		$ftp->cwd($compassis1_dir);
		my $compassis1_file = "compassis1_"."$year$cmonth".".npt";
		if (! -e "$save_path/$compassis1_file") {
			$ftp->get($compassis1_file, "$save_path/$compassis1_file");
		}
		
		# compassis2
		my $compassis2_dir = "/pub/slr/data/npt_crd/compassis2/$year";
		$ftp->cwd($compassis2_dir);
		my $compassis2_file = "compassis2_"."$year$cmonth".".npt";
		if (! -e "$save_path/$compassis2_file") {
			$ftp->get($compassis2_file, "$save_path/$compassis2_file");
		}
		
		# compassm1
		my $compassm1_dir = "/pub/slr/data/npt_crd/compassm1/$year";
		$ftp->cwd($compassm1_dir);
		my $compassm1_file = "compassm1_"."$year$cmonth".".npt";
		if (! -e "$save_path/$compassm1_file") {
			$ftp->get($compassm1_file, "$save_path/$compassm1_file");
		}
		
		# compassm3
		my $compassm3_dir = "/pub/slr/data/npt_crd/compassm3/$year";
		$ftp->cwd($compassm3_dir);
		my $compassm3_file = "compassm3_"."$year$cmonth".".npt";
		if (! -e "$save_path/$compassm3_file") {
			$ftp->get($compassm3_file, "$save_path/$compassm3_file");
		}
		
		# compassms1
		my $compassms1_dir = "/pub/slr/data/npt_crd/compassms1/$year";
		$ftp->cwd($compassms1_dir);
		my $compassms1_file = "compassms1_"."$year$cmonth".".npt";
		if (! -e "$save_path/$compassms1_file") {
			$ftp->get($compassms1_file, "$save_path/$compassms1_file");
		}
		
		# compassms2
		my $compassms2_dir = "/pub/slr/data/npt_crd/compassms2/$year";
		$ftp->cwd($compassms2_dir);
		my $compassms2_file = "compassms2_"."$year$cmonth".".npt";
		if (! -e "$save_path/$compassms2_file") {
			$ftp->get($compassms2_file, "$save_path/$compassms2_file");
		}
		
		# compassms3
		my $compassms3_dir = "/pub/slr/data/npt_crd/compassms3/$year";
		$ftp->cwd($compassms3_dir);
		my $compassms3_file = "compassms3_"."$year$cmonth".".npt";
		if (! -e "$save_path/$compassms3_file") {
			$ftp->get($compassms3_file, "$save_path/$compassms3_file");
		}
 }
 $ftp->quit;
	 		
	 		
	sub usage {
	 print <<TEXT;

 $0 to get GNSS Final Products *.g *.n and *.p data from related CODE ftp-site: ftp.unibe.ch
	
 Usage: $0
	 -year integer set_year (necessary)
	 -doy integer set_doy (necessary)
	 -count days counting from doy, can be both postive and negative. (optional, default 1)
	 -save set_save_path (necessary)
TEXT
	 exit(1);
 }
 