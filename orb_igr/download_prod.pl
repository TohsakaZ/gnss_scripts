#!/home/software/perl-5.24.0/bin/perl
## 
#  Usage   : download DCB, SINEX files; UPDATE EOP FILES
#  Created : Yuan Yongqiang 2019/04/26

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
 my ($sec,$min,$hour,$day,$mon,$year0,$wday,$yday,$isdst) = gmtime(); 
 
 ## For output
 printf("SEC  = $sec\n");
 printf("MIN  = $min\n");
 printf("HOUR = $hour\n");
 printf("DAY  = $day\n");
 printf("MON  = $mon\n");
 printf("YEAR0= $year0\n");
 printf("WDAY = $wday\n");
 printf("YDAY = $yday\n");
 
 my $current_dir = getcwd();
 
 my $year = $year0 + 1900;
 my $cyr = substr($year,2,2);
 # previous day   $yday + 1 -> current time;  $yday -> previous day for igr processing
 my $doy = $yday + 1 - 1;   
 #$doy = $doy - 2;
 my ($tyear,$tmonth,$tday) = doy2monthday($year, $doy);
 
 
 my $ftp_user = "anonymous";
 my $ftp_pswd = "yyq_whusgg";
 my $mjd = yeardoy2mjd($year, $doy);

### PROD : CODE\GFZ\WUM SP3 FILES  
 my $prod_dir = "$current_dir/../prod";
 my $prodftp_site ="igs.ensg.ign.fr";
 my $prodftp = Net::FTP->new($prodftp_site,Timeout => 30)    or die "Can't connect: $@\n";  
 $prodftp->login($ftp_user, $ftp_pswd)    or die "Could not log in.\n";
 $prodftp->binary;  # Very important, ZIP files must be downloaded in BINARY format.
 ## 14 days ago to now
 for(my $ixdoy = 0;  $ixdoy <= 125; $ixdoy ++) {
   my ($pgwk,$pgwkd)= mjd2gwkd($mjd - $ixdoy);
   
   my $proddir = "/pub/igs/products/mgex/$pgwk";
   $prodftp->cwd($proddir);
 	 my $prod_mode = "*_ORB.SP3.gz";
 	 my ($tmp_year, $tmp_doy) = mjd2yeardoy($mjd - $ixdoy);
 	 my $ext_wum = "WUM0MGXFIN_".$tmp_year.sprintf("%03d",$tmp_doy)."0000";
 	 my $ext_gfz = "GFZ0MGXRAP_".$tmp_year.sprintf("%03d",$tmp_doy)."0000";
 	 my $ext_cod = "COD0MGXFIN_".$tmp_year.sprintf("%03d",$tmp_doy)."0000";
 	 my @prod_items = $prodftp->ls($prod_mode);
 	 my $local_prod = "";
 	 foreach my $prod_item (@prod_items) {
 	 	 #print "$prod_item\n";
 	 	 if($prod_item =~ /$ext_wum/) {
 	 	 	 $local_prod = $prod_dir."/wum/$pgwk";
 	 	 	 mkdir($local_prod) if(! -d $local_prod);
 	 	 	 my $local_unzipped = substr($prod_item,0,length($prod_item)-3);
 	 	 	 print "$local_unzipped\n";
 	 	 	 if(! -e "$local_prod/$local_unzipped") {
 	 	 	 	 $prodftp->get($prod_item, "$local_prod/$prod_item");
 	 	 	 	 system("gunzip $local_prod/$prod_item");
 	 	 	 }
 	 	 }
 	 	 if($prod_item =~ /$ext_gfz/) {
 	 	 	 $local_prod = $prod_dir."/gfz/$pgwk";
 	 	 	 mkdir($local_prod) if(! -d $local_prod);
 	 	 	 my $local_unzipped = substr($prod_item,0,length($prod_item)-3);
 	 	 	 if(! -e "$local_prod/$local_unzipped") {
 	 	 	 	 $prodftp->get($prod_item, "$local_prod/$prod_item");
 	 	 	 	 system("gunzip $local_prod/$prod_item");
 	 	 	 }
 	 	 }
 	 	 if($prod_item =~ /$ext_cod/) {
 	 	 	 $local_prod = $prod_dir."/code/$pgwk";
 	 	 	 mkdir($local_prod) if(! -d $local_prod);
 	 	 	 my $local_unzipped = substr($prod_item,0,length($prod_item)-3);
 	 	 	 if(! -e "$local_prod/$local_unzipped") {
 	 	 	 	 $prodftp->get($prod_item, "$local_prod/$prod_item");
 	 	 	 	 system("gunzip $local_prod/$prod_item");
 	 	 	 }
 	 	 }
 	 }
 }
 $prodftp->quit;
 