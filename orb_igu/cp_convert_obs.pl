#!/home/software/perl-5.24.0/bin/perl
 use strict;
 use warnings;
 use Net::FTP;
 use Getopt::Long;
 use File::Copy;
 #use File::Slurp qw/read_file/;
 use File::Path qw( make_path );
 use FTP_igs;
 use Libcom;
 use Data::Dumper;
 use File::Basename;
 use Class::Struct;
 use Time;
 
 if ($#ARGV+1==0) {
 		usage();
 		exit;
 }
 
 my $year=0;
 my $doy =0;
 my $hour =0;
 my $nhour = 0;
 my $site_list ="";
 my $src_dir = "";
 my $dst_dir = "";
 my $clear = 0;
 
 GetOptions (
		"year=i" => \$year,
		"doy=i" => \$doy,
		"hour=i" => \$hour,		
		"nhour=i" => \$nhour,		
		"list=s" => \$site_list,
		"src=s" => \$src_dir,
		"dst=s" => \$dst_dir,
		"clear=i" => \$clear,
   	 );
   	 
  if ($year == 0 or $doy == 0) {
  	print "Invalid parameters -year or -doy\n";
  	exit;
	}
	
 	if ("x".$site_list."x" eq  "xx") {
 		print "Invalid parameters -list\n";
 		exit;
 	}

my $mjd = yeardoy2mjd($year, $doy);
for(my $ihour = 0; $ihour < $nhour; $ihour ++ ) {
	my $thour = $hour + $ihour;
	my $tmjd = $mjd;
	while ($thour >= 24) {
		$thour -= 24;
		$tmjd += 1;
	}
	my ($tyear, $tdoy) = mjd2yeardoy($tmjd);
 	my $cdoy = sprintf("%03d",$tdoy);
 	my $chour = sprintf("%02d",$thour);
 	my $cyr = substr($tyear, 2,2);
 	
 	my @hour_id_basket = ("a","b","c","d","e","f","g","h","i","j","k","l","m","n","o","p","q","r","s","t","u","v","w","x");
	my $hour_id = $hour_id_basket[$thour];
 	
# 	my $dst_path =  $dst_dir."/".$year;
# 	mkdir($dst_path) if(! -d $dst_path );
# 	$dst_path =  $dst_path."/".$cdoy;
# 	mkdir($dst_path) if(! -d $dst_path );
# 	$dst_path =  $dst_path."/".$chour;
# 	mkdir($dst_path) if(! -d $dst_path );
  my $dst_path =  $dst_dir;
 	
 	my $obs_mgex_path = "$src_dir/$tyear/$cdoy/$chour/mgex";
 	my $obs_igs_path = "$src_dir/$tyear/$cdoy/$chour/igs";
 	
 	## clear existing -SSSS--DDD-0.-YY-o file;
 	my $cmd_clear = "rm $dst_path/*.$cyr"."o*";
 	if($clear == 1) {
 		system($cmd_clear);
  }
 	
 	my @sites = read_sitelist($site_list);
 	for(my $isite=0;$isite<$#sites+1;$isite++) {
 		my $csite_lc = lc($sites[$isite]); # lc for dst name
 		my $csite_uc = uc($csite_lc);      # uc for optional
 		my $dst_file = $csite_lc.$cdoy."$hour_id.".$cyr."o";
 		
 		#print "$csite_lc\t$csite_lc\t$dst_file\n";
 		
 		chdir("$obs_mgex_path");
 		my @files_mgex=glob "*";
 		chdir("$obs_igs_path");
 		my @files_igs=glob"*";
 		
 		my $tmp_file="";
 		if (! -e "$dst_path/$dst_file") {
 			foreach $tmp_file(@files_mgex) {
 				if (lc(substr($tmp_file,0,4)) eq $csite_lc) {
 					my $cmd_cp_mgex = "cp $obs_mgex_path/$tmp_file $dst_path/";
 					system($cmd_cp_mgex);
 					my $cmd_gzip = "gzip -d $dst_path/$tmp_file";
 					system("$cmd_gzip");
 					if(-e "$dst_path/$tmp_file") {
 						system("rm $dst_path/$tmp_file");
 						next;
 				  }
 					my $name = $tmp_file;
					$name =~ /^(.*)\.\w+$/;
					$name = $1;
 					my $cmd_crx2rnx = "/home/zhenghongjie/software/GNSS_software/bin/crx2rnx $dst_path/$name";
 					system("$cmd_crx2rnx");
 					system("rm $dst_path/$name");
 					
 					if (length($name)>20) {
 						my $long_rnx_name = substr($name,0,length($name)-4).".rnx";
 						#print"$long_rnx_name\n";
 						my $cmd_cp_short = "mv $dst_path/$long_rnx_name $dst_path/$dst_file";
 						system($cmd_cp_short);
 					}
 					last;
 				}
 			}
 		}
 		
# 		if (! -e "$dst_path/$dst_file") {
# 			foreach $tmp_file(@files_igs) {
# 				if (lc(substr($tmp_file,0,4)) eq $csite_lc) {
# 					my $cmd_cp_igs = "cp $obs_igs_path/$tmp_file $dst_path/";
# 					system($cmd_cp_igs);
# 					my $cmd_gzip = "gzip -d $dst_path/$tmp_file";
# 					system("$cmd_gzip");
# 					my $name = $tmp_file;
#					$name =~ /^(.*)\.\w+$/;
#					$name = $1;
# 					my $cmd_crx2rnx = "/home/yuanyongqiang/projects/orb_igu/bin_backup/crx2rnx $dst_path/$name";
# 					system("$cmd_crx2rnx");
# 					system("rm $dst_path/$name");
# 					
# 					if (length($name)>20) {
# 						my $long_rnx_name = substr($name,0,length($name)-4).".rnx";
# 						my $cmd_cp_short = "mv $dst_path/$long_rnx_name $dst_path/$dst_file";
# 					}
# 					last;
# 				}
# 			}
# 		}
 		
 	}
}