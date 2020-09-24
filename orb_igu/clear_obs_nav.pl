#!/home/software/perl-5.24.0/bin/perl
## 
#  Usage   : Clear Downloaded Obs and nav files
#  Created : Yuan Yongqiang 2019/11/21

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
 my $year = $year0 + 1900;
 my $cyr = substr($year,2,2);
 # previous day   $yday + 1 -> current time;  $yday -> previous day for igr processing
 my $doy = $yday + 1;
 #print "$doy\n";
 #print "$hour\n";
 #exit;
 my $mjd = yeardoy2mjd($year, $doy);
 
 ## Get Current Directory
 my $current_dir = getcwd();
 
 for(my $iday = 7; $iday<=14; $iday++ ) {
 		my ($pyear, $pdoy) = mjd2yeardoy($mjd-$iday);
 		my $cpdoy = sprintf("%03d",$pdoy);
    for(my $ihour =0; $ihour<=23; $ihour++)  {
    	my $chour = sprintf("%02d",$ihour);
 		  my $zipobsdir = $current_dir."/../../gnss_data/obs_hour/zip/$pyear/$cpdoy/$chour";
 		  my $zipnavdir = $current_dir."/../../gnss_data/nav_hour/zip/$pyear/$cpdoy/$chour";
 		  my $tmpdir    = $current_dir."/../../software/ftpdowns/ftpserver/$pyear/$cpdoy/$chour";
 		  if(-d $zipobsdir) {
 		  	system("rm -r $zipobsdir");
 		  }
 		  if(-d $zipnavdir) {
 		  	system("rm -r $zipnavdir");
 		  }
 		  if(-d $tmpdir) {
 		  	system("rm -r $tmpdir");
 		  }
    }
 }
 
 my $ache = 3;
 my $keep = 28;
 my $mixobs = $current_dir."/../../gnss_data/obs_hour/mix/";
 my $mixnav = $current_dir."/../../gnss_data/nav_hour/mix/";
 chdir($current_dir);
 for(my $ihour=$keep; $ihour<=$keep+$ache; $ihour++) {
 	 my $thour = $hour - $ihour;
 	 my $tmjd  = $mjd;
 	 while ($thour < 0) {
		 $thour += 24;
		 $tmjd -= 1;
	 }
	 my ($tyear, $tdoy) = mjd2yeardoy($tmjd);
	 my $ctdoy = sprintf("%03d",$tdoy);
	 my $chour = sprintf("%02d",$thour);
	 my $ctyr = substr($tyear,2,2);
	 my @hour_id_basket = ("a","b","c","d","e","f","g","h","i","j","k","l","m","n","o","p","q","r","s","t","u","v","w","x");
	 my $hour_id = $hour_id_basket[$thour];
	 my $ext_obs_del = "*$ctdoy$hour_id"."."."$ctyr"."o";
	 system("rm $mixobs/$ext_obs_del");
	 
	 my $ext_nav_del = "*$tyear$ctdoy$chour"."00_01H_MN.rnx";
	 print"$ext_nav_del\n";
	 system("rm $mixnav/$ext_nav_del");
 }
 
 my $zip_obs = $current_dir."/../../gnss_data/obs_hour/zip/";
 my $list =    $current_dir."/../../igu_sysdata/site_list";
 for(my $jhour=0; $jhour<$ache; $jhour++) {
 	 my $bhour = $hour - $jhour;
 	 my $bmjd  = $mjd;
 	 while ($bhour < 0) {
		 $bhour += 24;
		 $bmjd -= 1;
   }
   my ($byear, $bdoy) = mjd2yeardoy($bmjd);
   my $bcdoy = sprintf("%03d",$bdoy);
   my $cbhour = sprintf("%02d",$bhour);
   chdir($current_dir);
   my $cmd_get_obs = "perl ./cp_convert_obs.pl -year $byear -doy $bdoy -hour $bhour -nhour 1 -list $list -clear 0 -src $zip_obs -dst $mixobs";
   system($cmd_get_obs);
   
   my $zip_nav = $current_dir."/../../gnss_data/nav_hour/zip/$byear/$bcdoy/$cbhour/site";
   my @all_zipnav = glob "$zip_nav/*01H_MN.rnx.gz";
   foreach my $tmp_zipnav (@all_zipnav) {
   	 my $dst_name = substr($tmp_zipnav,-37,34);
   	 my $src_name = substr($tmp_zipnav,-37,37);
   	 if(! -e "$mixnav/$dst_name") {
	   	 system("cp $tmp_zipnav $mixnav/");
	   	 system("gunzip $mixnav/$src_name");
	   	 if(-e "$mixnav/$src_name") {
	     	 system("rm $mixnav/$src_name");
	     }
     }
   }
 }
 