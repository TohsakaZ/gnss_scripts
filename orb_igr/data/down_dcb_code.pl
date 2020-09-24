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
 
 print "$year\n";
 print "$doy\n";
 print "$count\n";
 print "$save_dir\n";
 
 my $save_dir_last_letter= (substr($save_dir,length($save_dir)-1,1));
 if ("x".$save_dir_last_letter."x" eq  "x/x") {
 			$save_dir =substr($save_dir,0,length($save_dir)-1);
 }
 my $save_path= $save_dir."/$year";
 mkdir($save_path) if (! -d $save_path);
 
 my $cyr = substr($year,2,2);
 	
 my $ftp_site ="ftp.aiub.unibe.ch";
 my $ftp_user = "anonymous";
 my $ftp_pswd = "yyq_whusgg";
 my $ftp = Net::FTP->new($ftp_site,Timeout => 30)    or die "Can't connect: $@\n";
 $ftp->login($ftp_user, $ftp_pswd)    or die "Could not log in.\n";
 $ftp->binary;  # Very important, ZIP files must be downloaded in BINARY format.
 
 for(my $icount=0;$icount<abs($count);$icount++) {
 		my $my_doy=$doy+($count/abs($count))*$icount;
		my $cdoy=$my_doy;
		my $month=0;
		my $monthday =0;
		($year, $month, $monthday)=doy2monthday($year, $my_doy);
		#print "$year\n$month\n$monthday\n";
		
		my $code_dir ="/aiub/CODE/$year";
		$ftp->cwd($code_dir);
		my $p1c1 = "P1C1".$cyr.$month.".DCB.Z";
		my $p1c1_uncp  = "P1C1".$cyr.$month.".DCB";
		my $p1p2 = "P1P2".$cyr.$month.".DCB.Z";
		my $p1p2_uncp  = "P1P2".$cyr.$month.".DCB";
		my $p2c2 = "P2C2".$cyr.$month."_RINEX.DCB.Z";
		my $p2c2_uncp  = "P2C2".$cyr.$month."_RINEX.DCB";
		my $p2c2_rename  = "P2C2".$cyr.$month.".DCB";
		#print "$p1c1\n$p1c1_uncp\n$p1p2\n$p1p2_uncp\n$p2c2\n$p2c2_uncp\n$p2c2_rename\n";
		if (! -e "$save_path/$p1c1_uncp") {
			$ftp->get($p1c1, "$save_path/$p1c1");
			system("gzip -d -f $save_path/$p1c1");
	  }
	  if (! -e "$save_path/$p1p2_uncp") {
			$ftp->get($p1p2, "$save_path/$p1p2");
			system("gzip -d -f $save_path/$p1p2");
	  }
		if (! -e "$save_path/$p2c2_rename") {
			$ftp->get($p2c2, "$save_path/$p2c2");
			system("gzip -d -f $save_path/$p2c2");
			#copy("$save_path/$p2c2_uncp","$save_path/$p2c2_rename") or warn "could not copy files :$!";
			system("mv $save_path/$p2c2_uncp $save_path/$p2c2_rename");
	  }
 }
 $ftp->quit;
	 		
	 		
	sub usage {
	 print <<TEXT;

 $0 to get GNSS DCB *.dcb files from related CODE ftp-site: ftp.unibe.ch
	
 Usage: $0
	 -year integer set_year (necessary)
	 -doy integer set_doy (necessary)
	 -count days counting from doy, can be both postive and negative. (optional, default 1)
	 -save set_save_path (necessary)
TEXT
	 exit(1);
 }
 