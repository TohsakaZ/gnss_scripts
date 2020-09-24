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
 
 my $ftp_site ="cddis.gsfc.nasa.gov";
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

		my $gwk_dir = "/pub/gps/products/$gwk";
		my $gwk_dir_mgex ="/pub/gps/products/mgex/$gwk";
		
		my $save_path ="$save_dir/$gwk";
		mkdir($save_path) if (! -d $save_path);
		
		my $igs_orb ="igs".$gwk.$gwkd.".sp3";
		my $igs_clk = "igs".$gwk.$gwkd.".clk";
	  my $igs_clk_30s = "igs".$gwk.$gwkd.".clk_30s";
	  
	  my $cod_orb = "com".$gwk.$gwkd.".sp3";
    my $cod_clk = "com".$gwk.$gwkd.".clk";
    
    my $whu_orb = "wum".$gwk.$gwkd.".sp3";
    my $whu_clk = "wum".$gwk.$gwkd.".clk";
    
    my $gbm_orb = "gbm".$gwk.$gwkd.".sp3";
    my $gbm_clk = "gbm".$gwk.$gwkd.".clk";
    
    my $gfm_orb = "gfm".$gwk.$gwkd.".sp3";
    my $gfm_clk = "gfm".$gwk.$gwkd.".clk";
    
    $ftp->cwd($gwk_dir);
    
		if (! -e "$save_path/$igs_orb") {
			$ftp->get("$igs_orb".".Z", "$save_path/$igs_orb".".Z");
			if (-e "$save_path/$igs_orb".".Z") {
				system("gzip -d -f $save_path/$igs_orb".".Z");
			}
		}
		if (! -e "$save_path/$igs_clk") {
			$ftp->get("$igs_clk".".Z", "$save_path/$igs_clk".".Z");
			if (-e "$save_path/$igs_clk".".Z") {
				system("gzip -d -f $save_path/$igs_clk".".Z");
			}
		}
		if (! -e "$save_path/$igs_clk_30s") {
			$ftp->get("$igs_clk_30s".".Z", "$save_path/$igs_clk_30s".".Z");
			if (-e "$save_path/$igs_clk_30s".".Z") {
				system("gzip -d -f $save_path/$igs_clk_30s".".Z");
			}
		}
		
		$ftp->cwd($gwk_dir_mgex);
		if (! -e "$save_path/$cod_orb") {
			$ftp->get("$cod_orb".".Z", "$save_path/$cod_orb".".Z");
			if (-e "$save_path/$cod_orb".".Z") {
				system("gzip -d -f $save_path/$cod_orb".".Z");
			}
		}
		if (! -e "$save_path/$cod_clk") {
			$ftp->get("$cod_clk".".Z", "$save_path/$cod_clk".".Z");
			if (-e "$save_path/$cod_clk".".Z") {
				system("gzip -d -f $save_path/$cod_clk".".Z");
			}
		}
		if (! -e "$save_path/$whu_orb") {
			$ftp->get("$whu_orb".".Z", "$save_path/$whu_orb".".Z");
			if (-e "$save_path/$whu_orb".".Z") {
				system("gzip -d -f $save_path/$whu_orb".".Z");
			}
		}
		if (! -e "$save_path/$whu_clk") {
			$ftp->get("$whu_clk".".Z", "$save_path/$whu_clk".".Z");
			if (-e "$save_path/$whu_clk".".Z") {
				system("gzip -d -f $save_path/$whu_clk".".Z");
			}
		}
		if (! -e "$save_path/$gbm_orb") {
			$ftp->get("$gbm_orb".".Z", "$save_path/$gbm_orb".".Z");
			if (-e "$save_path/$gbm_orb".".Z") {
				system("gzip -d -f $save_path/$gbm_orb".".Z");
			}
		}
		if (! -e "$save_path/$gbm_clk") {
			$ftp->get("$gbm_clk".".Z", "$save_path/$gbm_clk".".Z");
			if (-e "$save_path/$gbm_clk".".Z") {
				system("gzip -d -f $save_path/$gbm_clk".".Z");
			}
		}
		if (! -e "$save_path/$gfm_orb") {
			$ftp->get("$gfm_orb".".Z", "$save_path/$gfm_orb".".Z");
			if (-e "$save_path/$gfm_orb".".Z") {
				system("gzip -d -f $save_path/$gfm_orb".".Z");
			}
		}
		if (! -e "$save_path/$gfm_clk") {
			$ftp->get("$gfm_clk".".Z", "$save_path/$gfm_clk".".Z");
			if (-e "$save_path/$gfm_clk".".Z") {
				system("gzip -d -f $save_path/$gfm_clk".".Z");
			}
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
 