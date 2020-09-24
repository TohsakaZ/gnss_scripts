#!/home/software/perl-5.24.0/bin/perl -w
##
## propuse : ftp to get data of all types from IGS related ftpsite
##
## created : Maorong Ge
##
 package FTP_igs;
#use 5.16.0;
 use strict;
 use warnings;

 use Net::FTP;
 use Getopt::Long;
 use File::Copy;
#use File::Slurp qw/read_file/;
 use File::Path qw( make_path );
 use File::Basename;
 use Class::Struct;
 use Time;
 use Libcom;

 struct FtpSite => { 
	 sip   => '$', suser => '$', 
	 spwd  => '$', sdir  => '$', 
	 sfile => '$', sglob => '$', 
 };

 require Exporter;
 our @ISA       = qw(Exporter);
 our @EXPORT_OK = qw (ftp_getfiles ftp_getarg ftp_getsitelist);
 our @EXPORT    = @EXPORT_OK;

#use Array::Utils qw(:all);

#BEGIN { print "@INC\n"; }
 
##
## command line arguments
## input  :: none
## output :: 
 sub ftp_getarg {

	 my $slist = "tmp_list_remote";
	 my @itstart = ();
	 my $year0 = 0;
	 my $doy0  = 0;
	 my $hh0   = 0;
	 my $nses  =24;
	 my $target0 = ".";   # curent directory
	 my $ctype  = "";
	 my $ftp    = "cddis";
	 my $help   = 0;

#    print "\n";
	 usage() if (! GetOptions (
		"tstart=i{1,}" => \@itstart,
		"slist=s" => \$slist,
		"target=s" => \$target0,
		"nses=i" => \$nses,
		"type=s" => \$ctype,
		"ftp=s" => \$ftp,
	    "help"  => \$help,
   	 ) );

	 if(length($ctype) == 0 || $itstart[0]==0) {
	    print " Unknown start-time or unknown data type \n";
		usage() ;
	 }

	 if ($ftp ne "cddis" and $ftp ne "mgex" and $ftp ne "code" and $ftp ne "gfz" and $ftp ne "whu") {
		 print " Unknown ftp site (cddis/mgex/code/gfz/whu) \n";
		 usage();
	 }

#    usage() if (@ARGV == 0);

	 if(substr($ctype,0,3) ne 'rnx')  {
		 $slist = "";
	 }

	 if($#itstart+1 ==1) {
		my $hrate=$itstart[0];

		($year0,$doy0,$hh0)=get_systime('gmt');

		$hh0=int(int($hh0*24/$hrate)*$hrate+0.01);
	 } else {		
	   $year0 = $itstart[0];
	   $doy0  = $itstart[1];
	   $hh0   = ($#itstart == 1) ? 0:$itstart[2];
     }

	 return ($year0,$doy0,$hh0,$nses,$target0,$slist,$ctype,$ftp);
 }						

 sub usage {
	 print <<TEXT;

 $0 to get GNSS data and products from related ftp-site 
    usually -tstart and -type must be given

 Usage: $0
	 -tstart year doy hour of the start time
	 -slist file with a list of stations for which data are requested
	 -nses number of sessions/days are downloaded
	    minus means backwards
	 -target directory where the data to be stored
	 -type data type:
	    for rinex data: rnx#_%, # can be d/o/n/g for RINEX 2.xx and p/l/e for 3.xx
	                            % can be d/h/r for daily/hourly/highrate 
	    for igs products : sp3_f/r/u  clk_f clk_f_30s clk_f_05s snx_f erp_f erp_u
	    for code ftpsite : eph_f/r/u clk_f clk_f_30s clk_f_05s snx_f erp_f erp_u
	                       dcb_p1c1 dcb_p1p2 dcb_p2c2
	 -ftp  ftpsite name: cddis code mgex (cddis for mgex)
	 -help					   

TEXT
	 exit(1);
 }

 sub ftp_getsitelist {
	 my ($year0,$day0,$hh0,$nses0,$slist,$ctype,$ftpname) = @_;
	 my $ftpsite = new FtpSite;
	 
	 $ftpsite=set_ftpsite($ftpname, $ctype);

# print " output $ftpsite->{sdir}, $ftpsite->{sfile}, $ftpsite->{sglob}\n";

	 my @remote_files;

	 my $nses = ($nses0 > 0) ? $nses0 : -$nses0;
	 my $cdir = ($nses0 > 0) ? "+" : "-";
#
## ftp connetion and login
	 my $ftp = Net::FTP->new($ftpsite->sip) 
        or die "Could not connect to ",$ftpsite->sip,": $!";

	$ftp->login($ftpsite->suser, $ftpsite->spwd) 
        or die "Could not login to", $ftpsite->sip, " with user ", $ftpsite->user,": $!";
#
# get hourly data for a 24-hour processing with the given last hour
 
	my ($mjd0) = conv_date("yyyyddd", "mjd",$year0,$day0);

	my $ii = 0;
    my ($mjd, $hh) = ftp_session(" ",$ctype,$mjd0,$hh0,0,$ftpname);

	while ($ii < $nses) {
		my $ftp_dir = $ftpsite->{sdir};
		my $global  = $ftpsite->{sglob};
		$ftp_dir=replace_string($mjd,$hh,$ftp_dir);
		$global =replace_string($mjd,$hh,$global );

		$ftp->cwd($ftp_dir) 
			or die "Could not change remote working " . 
			"directory to $ftp_dir on ", $ftpsite->sip;
			
		foreach ($ftp->dir($global)) {
			my $site = substr((split /\s+/, $_) [8],0,4);
			next if(length ($site) == 0);
			next if(grep(/^$site/i, @remote_files) != 0);
			@remote_files = (@remote_files, $site);
		}	
		($mjd, $hh) = ftp_session($cdir,$ctype, $mjd, $hh,0,$ftpname);
		$ii++;
	}
	$ftp->quit(); 
	
	open(my $fh, ">$slist")  or die " cannot open file :\n";
	foreach (@remote_files) {
		print $fh "$_\n";
	}
	close($fh);

	return 1;
 }


 sub set_ftpsite {
	 my ($ftp,$ctype) = @_;

	 my $ftpsite = new FtpSite;

	 my $sdir="";
	 my $sfile ="";
	 my $xfile ="";

	 $ftpsite->spwd ( 'maor@gfz-potsdam.de');
	 $ftpsite->suser( 'anonymous');
	 if($ftp eq 'code')  {
		 $ftpsite->sip  ( 'ftp.unibe.ch');
		 $sdir = '/aiub/CODE/-YYYY-/';
		 ($sfile,$xfile) = ftp_filename($ctype, $ftp);
	 } elsif ($ftp eq 'usno') {
		 $ftpsite->sip  ('maia.usno.navy.mil');
	     if(substr($ctype,0,11) eq 'finals2000A') {
		     $sdir = '/ser7/';
		 } 
		 ($sfile,$xfile) = ftp_filename($ctype, $ftp); 
	 } elsif ($ftp eq 'peter') { 
		 $ftpsite->sip ('ftp.lrz.de'); 
		 $sdir = '/transfer/steigenb/brdm/';
		 ($sfile,$xfile) = ftp_filename($ctype, $ftp);
	 } elsif ($ftp eq 'gfz' ) { 
		 $ftpsite->sip  ( 'ftp.gfz-potsdam.de');
		 if(substr($ctype,0,5) eq 'sp3_u') { 
			 $sdir = '/pub/GNSS/products/ultra/w-WWWW-/'; 
		 } elsif(substr($ctype,0,5) eq 'sp3_r') { 
			 $sdir = '/pub/GNSS/products/rapid/w-WWWW-/'; 
		 } elsif(substr($ctype,0,5) eq 'sp3_f') { 
			 $sdir = '/pub/GNSS/products/rapid/w-WWWW-/'; 
		 }	
		 ($sfile,$xfile) = ftp_filename($ctype, $ftp); 
	 } elsif ($ftp eq 'cddis' or  $ftp eq 'mgex') { 
		 $ftpsite->sip  ( 'cddis.gsfc.nasa.gov'); 
         if(substr($ctype,0,3) eq 'atx') {
             $ftpsite->sip  ( 'igscb.jpl.nasa.gov');
		     $sdir = "/igscb/station/general/";
		 } elsif (substr($ctype,0,3) ne 'rnx') {
		     $sdir = "/pub/gnss/products/-WWWW-/";	 
		 } else {
			 if($ftp ne 'mgex') {
				 if(substr($ctype,4,2) eq "_d") {
					 $sdir ='/pub/gnss/data/daily/-YYYY-/-DDD-/-YY-'.substr($ctype,3,1).'/';
				 } elsif (substr($ctype,3,3) eq "n_h" or substr($ctype,3,3) eq "g_h") {
					 $sdir ='/pub/gnss/data/hourly/-YYYY-/-DDD-/';
				 } elsif (substr($ctype,4,5) eq "_h") {
					 $sdir ='/pub/gnss/data/hourly/-YYYY-/-DDD-/-HH-/';
				 } elsif (substr($ctype,4,2) eq "_r") {
					 $sdir  ='/pub/gnss/data/highrate/-YYYY-/-DDD-/-YY-d/-HH-/';
				 }
			 } else {

## l galileo  q qzss  p mixed
				 if(substr($ctype,4,2) eq "_d") {
					 $sdir= '/pub/gnss/data/campaign/mgex/daily/rinex3/-YYYY-/-DDD-/-YY-'.substr($ctype,3,1).'/';
				 } elsif (substr($ctype,4,2) eq "_h") {
					 $sdir= '/pub/gnss/data/campaign/mgex/hourly/rinex3/-YYYY-/-DDD-/-HH-/';
				 } elsif (substr($ctype,4,2) eq "_r") {
					 $sdir='/pub/gnss/data/campaign/mgex/highrate/-YYYY-/-DDD-/-YY-d/-HH-/';
				 }
			 } 
		 }
		 ($sfile,$xfile) = ftp_filename($ctype, $ftp);
	 } else {
		 print "Unknown ftp site : $ftp\n";
		 exit(-1);
	 }
	 
	 $ftpsite->{sfile}=$sfile;
	 $ftpsite->{sdir} =$sdir;
	 $ftpsite->{sglob}=$xfile;

# print " sfile $sfile ", $ftpsite->{sfile}, "\n";

	 for($ftpsite->{sglob}) {
		 s/-SSSS-/????/g;
		 s/-QQ-/??/g;
		 s/-H-/?/g;
	 }
	 return $ftpsite;
 }



 sub ftp_getfiles {
	 my ($year0,$day0,$hh0,$nses0,$target0,$slist,$ctype,$ftpname,$hrate,$id_process) = @_;
	 my $ftpsite = new FtpSite;

	 $ftpsite=set_ftpsite($ftpname,$ctype);

	 my @return_files;
	 my @exist_files;
	 my @download_files;
	 my @remote_files;

     my $nses = ($nses0 > 0) ? $nses0 : -$nses0;
     my $cdir = ($nses0 > 0) ? "+" : "-";


#print "argv $year0,$day0,$hh0,$nses,$slist,$target0,$id_process \n";

# read site list
	 my @sites = read_sitelist($slist);

#print "number of sites,@sites \n";
	  
	 my $ftp = Net::FTP->new($ftpsite->sip) ;
     if(defined $ftp) {
	 } else {
		 print "Could not connect to ",$ftpsite->sip,": $!\n";
		 return (\@return_files,\@exist_files,\@download_files);
	 }	  

	$ftp->login($ftpsite->suser, $ftpsite->spwd) 
        or die "Could not login to", $ftpsite->sip, " with user ", $ftpsite->user,": $!";

	$ftp->binary;
#
# get hourly data for a 24-hour processing with the given last hour
 
	my ($mjd0) = conv_date("yyyyddd", "mjd",$year0,$day0);

	my $ii = 0;
	my ($mjd, $hh)  = ftp_session(" ",$ctype,$mjd0,$hh0,$hrate,$ftpname);

	while ($ii <= $nses) {
		my $ftp_dir=$ftpsite->{sdir};
		my $target =$target0;
		my $global =$ftpsite->{sglob};

		$ftp_dir=replace_string($mjd,$hh,$ftp_dir);
		$target =replace_string($mjd,$hh,$target );
		$global =replace_string($mjd,$hh,$global );

#	print "ftp_dir $ftp_dir\n";
#	print "target  $target\n";
#	print "global  $global\n";

		if( ! -d $target) {
			make_path $target or die "Failed to create path: $target";
			sleep(2);
		}

		$ftp->cwd($ftp_dir) 
			or die "Could not change remote working directory to $ftp_dir on ", $ftpsite->sip;
		@remote_files = $ftp->dir($global);
#
## file without any change in ftp-site

		foreach (@remote_files) {
			my @names = (split /\s+/, $_) [4,8];   # size and name
			next if (length($names[1]) == 0);
			next if ($names[0] < 10);   # too small
			my $site = lc( substr($names[1],0,4));
			my $ifound = (@sites != 0) ? grep(/^$site/i, @sites) : 1;
			next if($ifound ==  0);
			my $local_file = $target."/".$names[1];

			my $timestamp_original = $ftp->mdtm($names[1]) or die $ftp->message;
			my $timestamp_local    = (-e $local_file) ? (stat($local_file))[9] : 0 ;
			if($timestamp_original != $timestamp_local) {
				#print "ftp getting file $names[1], saved as  $local_file\n";
				#	$ftp->get($names[1],$local_file, Timeout => 120) or die $ftp->message;
				$ftp->get($names[1],$local_file) or die $ftp->message;
				utime($timestamp_local, $timestamp_original,$local_file);
        	    @download_files = ($local_file, @download_files) if (-e $local_file && ! (grep /^$local_file$/,@download_files));
			}else {
        	    @exist_files = ($local_file, @exist_files) if (-e $local_file && ! (grep /^$local_file$/,@exist_files));
			}
        	@return_files = ($local_file, @return_files) if (-e $local_file && ! (grep /^$local_file$/,@return_files));
		}
		($mjd,$hh) = ftp_session($cdir,$ctype,$mjd,$hh,$hrate,$ftpname);
		
		$ii ++;
	}
	$ftp->quit();
#print "return_file, @return_files\n";
#print "exist_file, @exist_files\n";
#print "down_file, @download_files\n";
 if($nses0 < 0) {
	 @return_files = reverse @return_files;
	 @exist_files = reverse @exist_files;
	 @download_files= reverse @download_files;
 }
 return (\@return_files,\@exist_files,\@download_files);
 }


