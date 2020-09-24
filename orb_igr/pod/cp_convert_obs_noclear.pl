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
 
 if ($#ARGV+1==0) {
 		usage();
 		exit;
 }
 
 my $year=0;
 my $doy =0;
 my $site_list ="";
 my $src_dir = "";
 my $dst_dir = "";
 
 GetOptions (
		"year=i" => \$year,
		"doy=i" => \$doy,
		"list=s" => \$site_list,
		"src=s" => \$src_dir,
		"dst=s" => \$dst_dir,
   	 );
   	 
  if ($year == 0 or $doy == 0) {
  	print "Invalid parameters -year or -doy\n";
  	exit;
	}
	
 	if ("x".$site_list."x" eq  "xx") {
 		print "Invalid parameters -list\n";
 		exit;
 	}
 	
 	my $cdoy = sprintf("%03d",$doy);
 	my $cyr = substr($year, 2,2);
 	
 	my $dst_path =  $dst_dir."/".$year;
 	mkdir($dst_path) if(! -d $dst_path );
 	$dst_path =  $dst_path."/".$cdoy;
 	mkdir($dst_path) if(! -d $dst_path );
 	my $obs_mgex_path = $src_dir."/".$year."/".$cdoy."/mgex";
 	my $obs_igs_path = $src_dir."/".$year."/".$cdoy."/igs";
 	
 	## clear existing -SSSS--DDD-0.-YY-o file;
 	my $cmd_clear = "rm $dst_path/*.$cyr"."o*";
 	#system($cmd_clear);
 	
 	my @sites = read_sitelist($site_list);
 	for(my $isite=0;$isite<$#sites+1;$isite++) {
 		my $csite_lc = lc($sites[$isite]); # lc for dst name
 		my $csite_uc = uc($csite_lc);      # uc for optional
 		my $dst_file = $csite_lc.$cdoy."0.".$cyr."o";
 		
 		print "$csite_lc\t$csite_lc\t$dst_file\n";
 		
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
 					my $name = $tmp_file;
					$name =~ /^(.*)\.\w+$/;
					$name = $1;
 					my $cmd_crx2rnx = "/home/software/GNSS_software/bin/crx2rnx $dst_path/$name";
 					system("$cmd_crx2rnx");
 					system("rm $dst_path/$name");
 					
 					if (length($name)>20) {
 						my $long_rnx_name = substr($name,0,length($name)-4).".rnx";
 						print"$long_rnx_name\n";
 						my $cmd_cp_short = "mv $dst_path/$long_rnx_name $dst_path/$dst_file";
 						system($cmd_cp_short);
 					}
 					last;
 				}
 			}
 		}
 		
 		if (! -e "$dst_path/$dst_file") {
 			foreach $tmp_file(@files_igs) {
 				if (lc(substr($tmp_file,0,4)) eq $csite_lc) {
 					my $cmd_cp_igs = "cp $obs_igs_path/$tmp_file $dst_path/";
 					system($cmd_cp_igs);
 					my $cmd_gzip = "gzip -d $dst_path/$tmp_file";
 					system("$cmd_gzip");
 					my $name = $tmp_file;
					$name =~ /^(.*)\.\w+$/;
					$name = $1;
 					my $cmd_crx2rnx = "/home/software/GNSS_software/bin/crx2rnx $dst_path/$name";
 					system("$cmd_crx2rnx");
 					system("rm $dst_path/$name");
 					
 					if (length($name)>20) {
 						my $long_rnx_name = substr($name,0,length($name)-4).".rnx";
 						my $cmd_cp_short = "mv $dst_path/$long_rnx_name $dst_path/$dst_file";
 					}
 					last;
 				}
 			}
 		}
 		
 	}