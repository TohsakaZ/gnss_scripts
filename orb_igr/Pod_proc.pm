#!/home/software/perl-5.24.0/bin/perl

 package Pod_proc;
 
 use strict;
 use warnings;
 use Net::FTP;
 use Getopt::Long;
 use File::Copy;
 use File::Path qw( make_path );
 use Data::Dumper;
 use File::Basename;
 use Class::Struct;
 use FTP_igs;
 use Libcom;
 use Time;
 use POSIX;
 use Scalar::Util qw(looks_like_number);
 use threads;

 require Exporter;
 our @ISA       = qw(Exporter);
 our @EXPORT_OK = qw ( split_list cp_convert_obs exc_bds 
                     );
 our @EXPORT    = @EXPORT_OK;

sub split_list {
 my ($list,$nthreads) = @_;
 
 my @lists = ();
 my $nlists = 0;
 my $fid;
 open($fid, " < $list");
 while(<$fid>) {
 	 my $line = $_;
 	 push @lists, $line;
 	 $nlists = $nlists + 1;
 }
 close $fid;
 
 my @listsps = ();
 my @fids = ();
 for(my $ithread = 1; $ithread <= $nthreads; $ithread ++) {
 		my $namesp = $list."_".sprintf("%02d",$ithread);
 		push @listsps, $namesp;
 		my $tmpfid;
 		open($tmpfid, " > $namesp");
 		push @fids, $tmpfid;
 }
 
 my $thread_count = 0;
 for(my $ilist = 1; $ilist <= $nlists; $ilist ++) {
 		$thread_count = $thread_count +1;
 		if($thread_count > $nthreads) {
 			$thread_count = $thread_count - $nthreads;
 		}
 		my $thisid   = $fids[$thread_count-1];
 		my $thislist = $lists[$ilist-1];
 		print $thisid $thislist;
 }
 for(my $jthread = 1; $jthread <= $nthreads; $jthread ++) {
 		close $fids[$jthread-1];
 }
}
 
sub cp_convert_obs {
 
 my ($pgm,$year,$doy,$site_list,$src_dir,$dst_dir,$clear) = @_;
 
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
 	if($clear == 1) {
 		system($cmd_clear);
  }
 	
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
 					my $cmd_crx2rnx = "$pgm $dst_path/$name";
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
 					my $cmd_crx2rnx = "$pgm $dst_path/$name";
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
}

sub exc_bds {
	my ($pgm,$obsdir,$site_list) = @_;
	
	my @allrinexfiles=glob "$obsdir"."*o";
	
	my @lower_v3_sites = ();
	my @lower_v2_sites = ();
	
  foreach my $rinexfile (@allrinexfiles) {
  	my $csite = substr($rinexfile,length($obsdir),4);
  	
  	my $ext_rnxv   = "RINEX VERSION / TYPE";
  	#my $rnxv = 0;
  	open my $fid_r_obs,"< $rinexfile";
  	while(<$fid_r_obs>) {
	 		my $line = $_;
	 		if($line =~ /$ext_rnxv/) {
	 			my $rnxv = substr($line,5,4);
	 			if($rnxv < 3.03) {
	 				if($rnxv < 3) {
	 					push @lower_v2_sites,$rinexfile;
	 				}
	 				else {
	 					push @lower_v3_sites,$rinexfile;
	 			  }
	 			}
	 			last;
	 		}
 	  }
 	  close($fid_r_obs);
  }
  
  foreach my $removed_site (@lower_v2_sites) {
  	## removed from site_list
  	my $cmd_sed_rm = "";
  }
  foreach my $gfzrnx_site (@lower_v3_sites) {
  	## gfzrnx to sysids GREJ
  	my $new_rnxo = $gfzrnx_site."_grej";
  	my $old_rnxo = $gfzrnx_site;
  	my $cmd_gfzrnx = "$pgm -finp $old_rnxo -fout $new_rnxo -satsys GREJ";
  	system("$cmd_gfzrnx");
  	system("rm $old_rnxo");
  	system("mv $new_rnxo $old_rnxo");
  }
  
}