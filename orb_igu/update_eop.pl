#!/home/software/perl-5.24.0/bin/perl
## 
#  Usage   : Update EOP file Poleut1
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
 
 my $current_dir = getcwd();
 my $eopdir = "$current_dir/../eop";
 chdir($eopdir);
 
 ## GET UTC TIME
 my ($sec,$min,$hour,$day,$mon,$year0,$wday,$yday,$isdst) = gmtime(); 
 my $year = $year0 + 1900;
 my $cyr = substr($year,2,2);
 # previous day   $yday + 1 -> current time;  $yday -> previous day for igr processing
 my $doy = $yday + 1 - 1;
 
# my $nyears = 1;
# my @years = ();
# push @years,$year;
# ## in case of the end of year, must provide a longer EOP file
# if($doy>360) {
# 	 push @years,$year+1;
# 	 $nyears = $nyears +1;
# }
 
# my $ftp_site ="cddis.gsfc.nasa.gov";
# my $ftp_user = "anonymous";
# my $ftp_pswd = "yyq_whusgg";
# my $ftp = Net::FTP->new($ftp_site,Timeout => 600)    or die "Can't connect: $@\n";
# $ftp->login($ftp_user, $ftp_pswd)    or die "Could not log in.\n";
# $ftp->binary;  # Very important, ZIP files must be downloaded in BINARY format.
# my $iers_dir ="/pub/products/iers";
# $ftp->cwd($iers_dir);
# 
# system("rm ./finals2000A.data");
# $ftp->get("finals2000A.data", "./finals2000A.data");
# $ftp->quit;

 ### Update leap_seconds file
 system("rm ./finals2000A*");
 #system("wget ftp://ftp.iers.org/products/eop/rapid/standard/finals2000A.data");
 system("wget ftp://cddis.gsfc.nasa.gov/pub/products/iers/finals2000A.daily");
 
 my $finaleop = "poleut1";
 system("/data_new01/yuanyongqiang/programs/test_igmas/bin/conveop finals2000A.daily -inp poleut1_precise -out $finaleop -year $year");
 system("cp ./poleut1 ../sys_data/poleut1");
 
# my $tmpeop_org = "poleut1";
# my $tmpeop_new = "";
# for(my $iyear=1;$iyear<=$nyears;$iyear++) {
# 		my $outeop = "poleut1_".sprintf("%04d",$years[$iyear-1]);
# 		#system("../bin_pod/conveop  finals2000A.data -inp poleut1 -out $outeop -year $years[$iyear-1]");
# 		system("../bin_pod/conveop finals2000A.daily -inp poleut1 -out $outeop -year $years[$iyear-1]");
#    $tmpeop_new = "poleut1_new_".sprintf("%04d",$years[$iyear-1]);
# 		UPDATE_EOP($tmpeop_org,$outeop,$tmpeop_new);
# 		$tmpeop_org = $tmpeop_new;
# }
# system("mv poleut1 poleut1_old");
# system("mv $tmpeop_new poleut1");
# 
# system("cp ./poleut1 ../sys_data/poleut1");
# 
 
 sub UPDATE_EOP {
 		my ($origeop,$neweop,$upodatedeop) = @_;
 		my $fidorig;
 		my $fidnew;
 		my $fidupodated;
 		open($fidorig, "< $origeop") or die " cannot open file $origeop, $!";
 		open($fidnew, "< $neweop") or die " cannot open file $neweop, $!";
 		open($fidupodated, "> $upodatedeop") or die " cannot open file $upodatedeop, $!";
 		
 		my $orgbeg = 0;
 		my $orgend = 0;
 		my $newbeg = 0;
 		my $newend = 0;
 		my $updbeg = 0;
 		my $updend = 0;
 		my $hd_pattern = "% Start&End%Interval";
 		
 		## firstly read new file mjds info.
 		while(<$fidnew>){
   		my $newhd = "$_";
   		if($newhd =~ /$hd_pattern/) {
   			$newbeg = substr($newhd,26,5);
   			$newend = substr($newhd,34,5);
   			$updend = $newend;
   			last;
   	  }
    }
    close $fidnew;
    
    ## write a new file accroding to org file
 		while(<$fidorig>){
   		my $orghd = "$_";
   		if(substr($orghd,0,1) ne " ") { # Header
   			if($orghd =~ /$hd_pattern/) { # mjd beg and end
	   			$orgbeg = substr($orghd,26,5);
	   			$orgend = substr($orghd,34,5);
	   			$updbeg = $orgbeg; 
	   			my $mjdout = "% Start&End%Interval =    ".$updbeg."   ".$updend."   1.00\n";
   	  		print $fidupodated "$mjdout";
   	  	}
   	  	else {
   	  		 if(substr($orghd,0,1) ne "-") {
   	  		 		print $fidupodated "$orghd";
   	  		 }
   	  	}
   		}
   		else {     # Records
   			if(substr($orghd,1,5) < $newbeg) {
   				print $fidupodated "$orghd";
   			}
   		}
    }
    close $fidorig;
    
    open($fidnew, "< $neweop") or die " cannot open file $neweop, $!";
    while(<$fidnew>){
   		my $newrec = "$_";
   		if(substr($newrec,0,1) ne " ") { # Header
   			;
   	  }
   	  else {
   	  	if(substr($newrec,1,5) >= $newbeg) { 
   	  		print $fidupodated "$newrec";
   	  	}
   	  }
    }
    close $fidnew;
    
    print $fidupodated "-pole&ut1\n";
    close $fidupodated;
 }