#!/home/software/perl-5.24.0/bin/perl
 use strict;
 use warnings;
 use Getopt::Long;
 use File::Copy;
 # use File::Slurp qw/read_file/;
 use File::Path qw( make_path );
 use Data::Dumper;
 use File::Basename;
 use Class::Struct;
 use Cwd;
 use FTP_igs;
 use Libcom;
 use Time;

#use threads;
 my $year=0;
 my $doy=0;
 my $hour = 0;
 my $sess = 0;
 my $site_list="";
 my $hourly="";
 my $daily = "";
 my $prn = "G01-32,C01-37"; # default take all the obs
 
 GetOptions (
		"year=i" => \$year,
		"doy=i" => \$doy,
		"hour=i" => \$hour,
		"sess=i" => \$sess,
		"list=s" => \$site_list,
		"hourly=s" => \$hourly,
		"daily=s" => \$daily,
		"prn=s" => \$prn,
   	 );
 my $cdoy = sprintf("%03d",$doy);
 my $cyr = substr($year,2,2);
 
 my $mjd = yeardoy2mjd($year, $doy);
 
 my @sites = read_sitelist($site_list);
 for(my $isite=0;$isite<$#sites+1;$isite++) {
		my $site_name = lc($sites[$isite]);
		my $finp = "";
		my $nobs = 0;
		
		for(my $ihour=0; $ihour < $sess; $ihour++) {
			my $thour = $ihour + $hour;
			my $tmjd = $mjd;
			if($thour>23) {
				$thour -= 24;
				$tmjd += 1;
			}
			my ($tyear, $tdoy) = mjd2yeardoy($tmjd);
			my $ctyr = substr($tyear,2,2);
			my $tcdoy = sprintf("%03d",$tdoy);
			my $tchour = sprintf("%02d",$thour);
			my @hour_id_basket = ("a","b","c","d","e","f","g","h","i","j","k","l","m","n","o","p","q","r","s","t","u","v","w","x");
	    my $hour_id = $hour_id_basket[$thour];
			my $file = "$hourly/$site_name$tcdoy"."$hour_id.$ctyr"."o";
		  if(-e "$file") { $finp = $finp." $file ";  $nobs++; }
		}
		my $fout =  "$daily/$site_name$cdoy"."0.$cyr"."o";
		if($nobs>=1) {
			 my $merge_cmd = "/home/zhenghongjie/software/GNSS_software/bin/gfzrnx -vo 3 -finp $finp -fout $fout -f -q -prn $prn";
			 print "$site_name\n";
			 system($merge_cmd);
		}
		
 }
