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
 
 my $ftp_site ="igs.gnsswhu.cn";
 my $ftp_usr ="anonymous";
 my $ftp_pwd ="yyq_whusgg";
 my $ftp = Net::FTP->new($ftp_site,Timeout => 30)    or die "Can't connect: $@\n";  
 $ftp->login($ftp_usr, $ftp_pwd)    or die "Could not log in.\n";
 $ftp->binary;

 for(my $icount=0;$icount<abs($count);$icount++) {
 		my $my_doy=$doy+($count/abs($count))*$icount;
 		my $mjd = yeardoy2mjd($year, $my_doy);
 		my $gwk=0;
		my $gwkd=0;
 		($gwk,$gwkd)= mjd2gwkd($mjd);
 		print "  $my_doy  $mjd  $gwk  $gwkd\n";

		my $gwk_dir_mgex ="/pub/gnss/products/mgex/$gwk";
		
		my $save_path ="$save_dir/$gwk";
		mkdir($save_path) if (! -d $save_path);
		
	  my $dddddoy = sprintf("%03d",$my_doy);
	  my $cod_orb = "COD0MGXFIN_$year$dddddoy"."0000_01D_05M_ORB.SP3.gz";
    my $whu_orb = "wum".$gwk.$gwkd.".sp3.Z";
    my $gbm_orb = "gbm".$gwk.$gwkd.".sp3.Z";
    
 		print "  $cod_orb  $whu_orb  $gbm_orb\n";
    
		$ftp->cwd($gwk_dir_mgex);
		if (! -e "$save_path/$cod_orb") {
			$ftp->get("$cod_orb", "$save_path/$cod_orb");
		}
		$ftp->cwd($gwk_dir_mgex);
		if (! -e "$save_path/$whu_orb") {
			$ftp->get("$whu_orb", "$save_path/$whu_orb");
		}
		$ftp->cwd($gwk_dir_mgex);
		if (! -e "$save_path/$gbm_orb") {
			$ftp->get("$gbm_orb", "$save_path/$gbm_orb");
		}
		
		$ftp->quit;
 }
	 		
	 		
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
 