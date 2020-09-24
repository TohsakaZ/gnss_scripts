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
 my $doy = 0;
 my $count = 1;
 my $zip = "";
 my $unzip = "";
 GetOptions (
		"year=i" => \$year,
		"doy=i" => \$doy,
		"count=i" => \$count,
		"zip=s" => \$zip,
		"unzip=s" => \$unzip,
   	 );
 
 for(my $icount=0;$icount<abs($count);$icount++) {
 		my $my_doy=$doy+($count/abs($count))*$icount;
	 	my $cdoy=$my_doy;
	 	if ($my_doy<10){
	 		$cdoy= "00".$cdoy;
	 	}
	 	else {
			if ($my_doy<100){
		 		$cdoy= "0".$cdoy;
		 	}
		}
		 	
		if ("x".$zip."x" eq  "xx") {
			;
		}
		else {
			my $zip_path =  $zip."/".$year."/".$cdoy; 	
			my $zip_igs_path =  $zip_path."/"."igs";
			my $zip_mgex_path = $zip_path."/"."mgex";
			
			my $remove_igs_zip = 0;
			my $remove_mgex_zip = 0;
			if (-d $zip_igs_path) {
				my @files_clear_igs=glob "$zip_igs_path"."/*";
  			$remove_igs_zip = unlink @files_clear_igs;
  			rmdir $zip_igs_path;
  	 	}
  		if (-d $zip_mgex_path) {
  			my @files_clear_mgex=glob "$zip_mgex_path"."/*";
  			$remove_mgex_zip = unlink @files_clear_mgex;
  			rmdir $zip_mgex_path;
  		}
  		rmdir $zip_path;
  		
  		print "New removed  IGS: $remove_igs_zip\n";
  		print "New removed MGEX: $remove_mgex_zip\n";
		}
		
		if ("x".$unzip."x" eq  "xx") {
			;
		}
		else {
			my $unzip_path =  $unzip."/".$year."/".$cdoy;
			my $remove_mix = 0;
			if (-d $unzip_path) {
				my @files_clear_mix=glob "$unzip_path"."/*";
  			$remove_mix = unlink @files_clear_mix;
  			rmdir $unzip_path;
  	 	}
  	 	print "New removed  MIX: $remove_mix\n";
		}
		
 }
 
sub usage {
	 print <<TEXT;

 $0 to clear igr obs in both ZIP and UNZIP directories.
	
 Usage: $0
	 -year integer set_year (necessary)
	 -doy integer set_doy (necessary)
	 -count days counting from doy, can be both postive and negative. (optional, default 1)
	 -zip path of zipped files, files in zip/-YYYY-/-DDD-/igs/ and  zip/-YYYY-/-DDD-/mgex/ (optional, default DONNOT clear)
	 -unzip path of unzipped files, files in unzip/-YYYY-/-DDD-/ (optional, default DONNOT clear)
TEXT
	 exit(1);
 }
 