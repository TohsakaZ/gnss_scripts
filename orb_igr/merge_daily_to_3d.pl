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
 my $site_list="";
 my $obs_dir="";
 my $d3 = "";
 my $prn = "G01-32,E01-36,J01-07,C01-37,R01-26"; # default take all the obs
 
 GetOptions (
		"year=i" => \$year,
		"doy=i" => \$doy,
		"list=s" => \$site_list,
		"daily=s" => \$obs_dir,
		"3d=s" => \$d3,
		"prn=s" => \$prn,
   	 );
 
 my $cdoy1 = sprintf("%03d",$doy);
 my $cdoy2 = sprintf("%03d",$doy+1);
 my $cdoy3 = sprintf("%03d",$doy+2);
 
 my $cyr = substr($year,2,2);
 
 my $dir1 = "$obs_dir/$year/$cdoy1";
 my $dir2 = "$obs_dir/$year/$cdoy2";
 my $dir3 = "$obs_dir/$year/$cdoy3";
 my $d3dir = "$d3/$year/$cdoy1";
 system("mkdir -p $d3dir")  if (! -d "$d3dir");
 
 my @sites = read_sitelist($site_list);
 for(my $isite=0;$isite<$#sites+1;$isite++) {
		my $site_name = lc($sites[$isite]);
		my $finp = "";
		my $nobs = 0;
		
		my $file1 = "$dir1/$site_name$cdoy1"."0.$cyr"."o";
		my $file2 = "$dir2/$site_name$cdoy2"."0.$cyr"."o";
		my $file3 = "$dir3/$site_name$cdoy3"."0.$cyr"."o";
		if(-e "$file1") { $finp = $finp." $file1 ";  $nobs++; }
		if(-e "$file2") { $finp = $finp." $file2 ";  $nobs++; }
		if(-e "$file3") { $finp = $finp." $file3 ";  $nobs++; }
		
		my $fout =  "$d3dir/$site_name$cdoy1"."0.$cyr"."o";
		
		if($nobs>=1) {
			 my $merge_cmd = "/home/software/GNSS_software/bin/gfzrnx -vo 3 -finp $finp -fout $fout -f -q -prn $prn";
			 print "$site_name\n";
			 system($merge_cmd);
		}
		
 }
