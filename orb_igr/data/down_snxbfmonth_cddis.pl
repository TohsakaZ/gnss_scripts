#!/home/software/perl-5.24.0/bin/perl
 use strict;
 use warnings;
 use Net::FTP;
 use Getopt::Long;
 use File::Copy;
 use File::Slurp qw/read_file/;
 use File::Path qw( make_path );
#use FTP_igs;
#use Libcom;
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
 my $doy =0;
 my $count =1;
 my $save_dir ="";
 GetOptions (
		"year=i" => \$year,
		"doy=i" => \$doy,
		"count=i" => \$count,
		"save=s" => \$save_dir,
   	 );
   	 
 if ("x".$save_dir."x" eq  "xx") {
 		print "Invalid parameters -save\n";
 		exit;
 }

 my $ftp_site ="cddis.gsfc.nasa.gov";
 my $ftp_usr ="anonymous";
 my $ftp_pwd ="yyq_whusgg";
 my $ftp = Net::FTP->new($ftp_site,Timeout => 30)    or die "Can't connect: $@\n";  
 $ftp->login($ftp_usr, $ftp_pwd)    or die "Could not log in.\n";
 $ftp->binary;  # Very important, ZIP files must be downloaded in BINARY format.

   	 
 for(my $icount=0;$icount<abs($count);$icount++) {
 		my $my_doy=$doy+($count/abs($count))*$icount;
 		my $mjd = yeardoy2mjd($year, $my_doy);
 		my $gwk=0;
		my $gwkd=0;
 		($gwk,$gwkd)= mjd2gwkd($mjd);
 		my $bf_month_gwk=$gwk-4;
 		print "  $my_doy  $mjd  $gwk  $gwkd  $bf_month_gwk\n";

		my $gwk_dir = "pub/gps/products/$bf_month_gwk";
		my $local_snx_file ="igs"."$bf_month_gwk".".snx";
		
		if (! -e "$save_dir/$local_snx_file") {
			  $ftp->cwd($gwk_dir);
		 		my $iyr;
		 		my $idoy;
		 		my $downloaded;
		    foreach $iyr (substr($year,2,2),substr($year-1,2,2),substr($year+1,2,2)) {
		 			my $remote_snx_file ="igs$iyr"."P$bf_month_gwk".".snx.Z";
		 			$downloaded=$ftp->get($remote_snx_file,"$save_dir/$remote_snx_file");
#					system ("wget -c -qr -nH --cut-dirs=5 ftp://igs.gnsswhu.cn/$gwk_dir/$remote_snx_file -P $save_dir");
		 			if ($downloaded){
		 				my $name = $remote_snx_file;
						$name =~ /^(.*)\.\w+$/;
 						$name = $1;
 						system("gzip -d $save_dir/$remote_snx_file");
 						system("mv $save_dir/$name $save_dir/$local_snx_file");
		 				goto BLOCK1
		 			}
		 		}
		 		if (! -e "$save_dir/$local_snx_file") {
		    foreach $iyr (substr($year,2,2),substr($year-1,2,2),substr($year+1,2,2)) {
		 				foreach $idoy (0,1,2,3,4,5,6) {
		 					my $remote_snx_file ="igs$iyr"."P$bf_month_gwk"."$idoy".".snx.Z";
		 					$downloaded=$ftp->get($remote_snx_file,"$save_dir/$remote_snx_file");
#							system ("wget -c -qr -nH --cut-dirs=5 ftp://igs.gnsswhu.cn/$gwk_dir/$remote_snx_file -P $save_dir");
		 					if ($downloaded){
 		 						my $name = $remote_snx_file;
 								$name =~ /^(.*)\.\w+$/;
 								$name = $1;
 								system("gzip -d $save_dir/$remote_snx_file");
 								system("mv $save_dir/$name $save_dir/$local_snx_file");
		 						goto BLOCK1
		 					}
		 				}
		 			}
		 		}
 		}
 		BLOCK1:
 		
 } 
$ftp->quit;

sub usage {
	 print <<TEXT;

 $0 to get SNX Product igs-YY-P-WWWW-.snx from related cddis ftp-site
	
 Usage: $0
	 -year integer set_year (necessary)
	 -doy integer set_doy (necessary)
	 -count days counting from doy, can be both postive and negative. (optional, default 1)
	 -save set_save_path (necessary)
TEXT
	 exit(1);
 }
 