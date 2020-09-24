#!/home/software/perl-5.24.0/bin/perl -w
#
## propuse : basic perl functions for automatic proessing
##
## created : Maorong Ge
#
 package Libcom;
 use 5.12.3;
 use strict;
 use warnings;
 use English;

 use Net::FTP;
 use Getopt::Long;
 use File::Copy;
#use File::Slurp qw/read_file/;
 use File::Path qw( make_path );
 use File::Basename;
 use Time;

 require Exporter;
 our @ISA       = qw(Exporter);
 our @EXPORT_OK = qw (replace_string array_diff read_sitelist ftp_session 
                 ftp_filename get_prog_pid copy_basic_files get_filename 
				 job_file_extension capture_ctrl_c);
 our @EXPORT    = @EXPORT_OK;
#
#use Array::Utils qw(:all);

#BEGIN { print "@INC\n"; }

##
## get site-list from a file 
## input  :: file name
## output :: list of sites
 sub read_sitelist {
     my ($slist) = (@_);
     my @sites;
     if ($slist !~ /^\s*$/) {
         open(my $fh, "<$slist") or die "\n\nFailed to open file: $! $slist\n";
         while(<$fh>) {
             chomp;
			 if( /^\s(\w{4})$/ || /^\s(\w{4})\s/  || /^(\w{4})$/ || /^(\w{4})\s+/)  { 
				 push @sites, $1; 
#			 print $_."* *".$1," ", $slist,"\n";
			 }
         }
         close $fh;
     }
     return (@sites);
 }

 
 sub replace_string {
	 my ($mjd, $hh, $string,@keywords) = @_;
	 
	 my ($year, $doy) = conv_date("mjd","yyyyddd", $mjd);
	 my ($gwk, $gwkd) = conv_date("mjd","wwwwd", $mjd);
	 my ($mm        ) = (conv_date("yyyyddd", "yyyymmdd",$year,$doy))[1];
	 
	 $hh = sprintf("%02d",$hh);
	 my $yy = substr($year, 2, 2);

	 my $char = chr (ord("a")+$hh*1);
	 
	 for($string) {
		 s/-YYYY-/$year/g;
		 s/-DDD-/$doy/g;
		 s/-HH-/$hh/g;
		 s/-YY-/$yy/g;
		 s/-WWWWD-/$gwk$gwkd/g;
		 s/-WWWW-/$gwk/g;
		 s/-D-/$gwkd/g;
		 s/-MM-/$mm/g;
		 s/-H-/$char/g;
	 }

	 foreach my $keyword (@keywords) {
		 my ($key,$value) = split(/=/,$keyword);

		 $string =~ s/$key/$value/g;
	 }
	 return ($string);
 } 


 sub ftp_session {
	 my ($cmode,$ctype, $mjd, $hh,$dh,$ftpname) = @_;
     my $ifactor = 0;
	 if($cmode eq "+") {
		 $ifactor = 1;
	 } elsif ($cmode eq "-") {
		 $ifactor = -1;
	 }

	 if($dh ne 0) {
		 $hh=$hh+$ifactor*$dh;
	 } else {


	 my $c1 = substr($ctype,0,3);
	 if(($ctype eq "rnxn_h" or $ctype eq "rnxg_h") and $ftpname eq "cddis") {
		 $mjd=$mjd+$ifactor*1;
	 } elsif ($ctype eq "rnxp_h" and $ftpname eq "peter") {
		 $mjd=$mjd+$ifactor*1;
	
	 } elsif($c1 eq 'rnx') {
		 my $c2 = substr($ctype,5,1);
		 if($c2 eq "d") { 
			 $mjd=$mjd+$ifactor*1; 
		 } elsif ($c2 eq "h") { 
			 $hh=$hh+$ifactor*1; 
		 } elsif ($c2 eq "r") { 
			 $hh=$hh+$ifactor*1; 
		 } else { 
			 print "undefined data type $ctype \n"; 
		 }
	 } elsif($c1 eq "dcb") {
		 my($year,$month) = conv_date("mjd","yyyymmdd",$mjd);
		 $month = $month+$ifactor;
		 if($month*1 >  12) {
			 $month--;
			 $year++; 
		 } elsif ($month*1 <= 0) {
			 $month++;
			 $year--;
		 }
		 print "$mjd, $month,$year\n";
		 ($mjd) = conv_date("yyyymmdd","mjd",$year,$month,15);

	 } elsif($c1 eq "atx") {
		 
	 } else {
		 my $c2 = substr($ctype,4,1);
		 if($c2 eq 'u') {
			 $hh= $hh+$ifactor*6;
		 } else {
			 $mjd=$mjd+$ifactor*1;
		 }
	 }
 }
     if($hh >= 24) {
	     $mjd++; 
	     $hh = $hh - 24; 
	 } elsif ($hh < 0) {
	     $mjd --;
	     $hh=$hh+24;
	 }	 
	 return ($mjd, $hh);
 }


#sub array_diff(\@\@) {
 sub array_diff {
	 my %e = map {$_=>1} @{$_[1]};
#all strings only in the 1st array + all files only in 2
#       return @{[ ( grep { !delete $e{$_} } @{ $_[0] } ), keys %e ] };

	 return grep { !delete $e{$_} } @{ $_[0]};
}


 sub ftp_filename {
	 my ($ctype,$ftp) = @_;

	 my %hash;

     $ftp = 'cddis' if(length ($ftp) == 0); 
	 if($ftp eq 'code')  { 
		 %hash = ( 
			 'eph_f' => 'COD-WWWW--D-.EPH.Z',         'clk_f' => 'COD-WWWW--D-.CLK.Z', 
			 'erp_f' => 'COD-WWWW--D-.ERP.Z',         'clk_f_30s'  =>'COD-WWWW--D-.CLK_30S.Z', 
			 'clk_f_05s'  =>'COD-WWWW--D-.CLK_05S.Z', 'snx_f'      => 'COD-WWWW-7.SNX.Z', 
			 'ion_f'      => 'COD-WWWW--D-.ION.Z',    'dcb_p1c1' =>'P1C1-YY--MM-.DCB.Z', 
			 'dcb_p1p2' =>'P1P2-YY--MM-.DCB.Z',       'dcb_p2c2' =>'P2C2-YY--MM-_RINEX.DCB.Z', 
			 'eph_u'    => 'COD.EPH_U.Z',             'erp_u'    => 'COD.ERP_U.Z',
		 ); 
	 } elsif ($ftp eq 'usno') { 
		 %hash = ( 
			 'finals2000A' => 'finals2000A.data',     'finals2000B' => 'finals2000B.data',
		 ); 
	 } elsif ($ftp eq 'peter') { 
		 %hash = ( 
			 'rnxp_h' => 'brdm-DDD-z.-YY-p.Z',         'rnxx_h' => 'brdm-DDD-z.-YY-x.Z',  
		 ); 
	 } elsif ($ftp eq 'gfz') { 
		 %hash = ( 
			 'sp3_f'    => 'gfz-WWWW--D-.sp3.Z',       'clk_f'    => 'gfz-WWWW--D-.clk.Z', 
			 'clk_f_30s'=> 'gfz-WWWW--D-.clk.Z',       'clk_f_05s'=> 'gfz-WWWW--D-.clk.Z', 
			 'snx_f'    => 'gfz-WWWW--D-.rnx.Z',       'erp_f'    => 'gfr-WWWW--D-.erp.Z', 
			 'sp3_r'    => 'gfr-WWWW--D-.sp3.Z',       'clk_r'    => 'gfr-WWWW--D-.clk.Z', 
			 'sp3_u'    => 'gfu-WWWW--D-_-HH-.sp3.Z',  'erp_u'    => 'gfu-WWWW--D-_-HH-.erp.Z',
		 ); 
	 } elsif ($ftp eq 'cddis' or  $ftp eq 'mgex') { 
		 my %hash1; 
		 my %hash2; 
		 %hash1 = ( 
			 'sp3_f'    => 'igs-WWWW--D-.sp3.Z',       'clk_f'    => 'igs-WWWW--D-.clk.Z', 
			 'clk_f_30s'=> 'igs-WWWW--D-.clk_30s.Z',   'clk_f_05s'=> 'igs-WWWW--D-.clk_05s.Z', 
			 'sp3_r'    => 'igr-WWWW--D-.sp3.Z',       'clk_r'    => 'igr-WWWW--D-.clk.Z',	   
			 'erp_f'    => 'igs-WWWW--D-.erp.Z',       'sp3_u'    => 'igu-WWWW--D-_-HH-.sp3.Z', 
			 'erp_u'    => 'igu-WWWW--D-_-HH-.erp.Z',  'snx_f'    => 'igs-YY-P-WWWW-.snx.Z', 
			 'atx'      => 'igs08.atx'
		 ); 
		 
		 if($ftp ne 'mgex') { 
			 %hash2 = ( 
				 'rnxd_d'=> '-SITE--DDD-0.-YY-d.Z',       'rnxo_d'=> '-SITE--DDD-0.-YY-o.Z', 
				 'rnxn_d'=> 'brdc-DDD-0.-YY-n.Z',         'rnxg_d'=> 'brdc-DDD-0.-YY-g.Z', 

				 'rnxd_h'=> '-SITE--DDD--H-.-YY-d.Z',     'rnxn_h'=> 'hour-DDD-0.-YY-n.Z', 
				 'rnxg_h'=> 'hour-DDD-0.-YY-g.Z',         
				 'rnxd_r'=> '-SITE--DDD--H--QQ-.-YY-d.Z', 'rnxn_r'=> '-SITE--DDD--H--QQ-.-YY-n.Z', 
				 'rnxg_r'=> '-SITE--DDD--H--QQ-.-YY-g.Z',

				 'rnxO_h'=> '-SITE9-_R_-YYYY--DDD--HH--MI-_01H_30S_MO.rnx.gz',     
				 'rnxD_h'=> '-SITE9-_R_-YYYY--DDD--HH--MI-_01H_30S_MO.crx.gz',     
				 'rnxN_h'=> '-SITE9-_R_-YYYY--DDD--HH--MI-_01H_GN.rnx.gz',     
				 'rnxR_h'=> '-SITE9-_R_-YYYY--DDD--HH--MI-_01H_RN.rnx.gz',     
				 'rnxE_h'=> '-SITE9-_R_-YYYY--DDD--HH--MI-_01H_EN.rnx.gz',     
				 'rnxC_h'=> '-SITE9-_R_-YYYY--DDD--HH--MI-_01H_CN.rnx.gz',     
				 'rnxM_h'=> '-SITE9-_R_-YYYY--DDD--HH--MI-_01H_MN.rnx.gz',     
			 ); 
#
## l galileo  q qzss  p mixed
		 } else { 
			 %hash2 = ( 
				 'rnxd_d'=> '-SITE--DDD-0.-YY-d.Z',      'rnxo_d'=> '-SITE--DDD-0.-YY-o.Z', 
				 'rnxn_d'=> '-SITE--DDD-0.-YY-n.Z',      'rnxg_d'=> '-SITE--DDD-0.-YY-g.Z', 
				 'rnxp_d'=> 'brdm-DDD-0.-YY-p.Z',        'rnxl_d'=> '-SITE--DDD-0.-YY-l.Z', 
				 'rnxq_d'=> '-SITE--DDD-0.-YY-q.Z',      'rnxd_h'=> '-SITE--DDD--H-.-YY-d.Z', 
				 'rnxn_h'=> '-SITE--DDD--H-.-YY-n.Z',    'rnxg_h'=> '-SITE--DDD--H-.-YY-g.Z', 
				 'rnxl_h'=> '-SITE--DDD--H-.-YY-l.Z',    'rnxf_h'=> '-SITE--DDD--H-.-YY-f.Z', 
				 'rnxq_h'=> '-SITE--DDD--H-.-YY-q.Z',    'rnxh_h'=> '-SITE--DDD--H-.-YY-h.Z', 
				 'rnxd_r'=> '-SITE--DDD-H--QQ-.-YY-d.Z', 'rnxn_r'=> '-SITE--DDD-H--QQ-.-YY-n.Z', 
				 'rnxg_r'=> '-SITE--DDD-H--QQ-.-YY-g.Z', 'rnxp_r'=> '-SITE--DDD-H--QQ-.-YY-p.Z', 
				 'rnxl_r'=> '-SITE--DDD-H--QQ-.-YY-l.Z', 'rnxq_r'=> '-SITE--DDD-H--QQ-.-YY-q.Z',
			 ); 
		 } 
		 %hash = (%hash1,%hash2); 
	 } else { 
		 print "Unknown ftp site : $ftp\n";
		 exit(-1); 
	 } 
	 
	 my $sfile = ""; 
	 my $xfile = ""; 
	 
	 if (exists $hash{$ctype} ) { 
		 $sfile = $hash{$ctype} ; 
		 $xfile = $sfile; 
		 
		 for($xfile) { 
			 s/-SITE9-/?????????/g;
			 s/-SITE-/????/g; 
			 s/-QQ-/??/g; 
			 s/-H-/?/g; 
			 s/-MI-/00/g; 
		 } 
	 
	 } else { 
		 print " data type not found $ctype, $ftp \n"; 
		 exit(); 
	 } 
	 
	 return ($sfile, $xfile); 
 }

 sub get_prog_pid {
     my ($name0) = @_;

     my $pid = 0;
     my @ps = `ps x -o pid,etime,args`;
     foreach (@ps) {
        s/^\s+//g;
        my ($id, $name) = (split /\s+/,$_) [0,2];
        next if($name ne $name0);
        
        $pid = $id if($id ne 0);
     }  
     return ($pid);
 }   


 sub copy_basic_files{ 
     my ($srcdir) = @_; 
     copy($srcdir."/cf",        "./") if(! -e "cf"); 
     copy($srcdir."/file_table","./") if(! -e "file_table"); 
     copy($srcdir."/site_list", "./") if(! -e "site_list");
     if(! -e "cf" || ! -e "file_table" || ! -e "site_list") {
         print " one of the basic files is neither in local nor in source $srcdir.\n";
         print "    cf, file_table, site_list \n";
         return (1);
     }   
	 sleep(2);
     return (0);
 } 

 #
 ## read file-table and get the file name for the given symbolic name
 ## if date time are not given it returns the name with "variables"
 ##  Maorong Ge, 19-04-2016, added
 #
 sub get_filename { 
	 my ($symbol,$fltab,$mjd,$hh,@keywords) = @_;
	 state %PRO_RAW ;
	 state %SRC_RAW ;
	 state %PRO_REP;
	 state %SRC_REP;

	 if(defined $fltab and -e  $fltab) { 
		 %PRO_RAW = ();
		 %PRO_REP = ();
		 %SRC_RAW = ();
		 %SRC_REP = ();
		 open(FH, "<", $fltab) or die "***ERROR cannot open file-table *$fltab* \n";
		 my $itype = 0;
		 while (<FH>) { 
			 chomp;
			 $itype = 1 if( m/^\+Processing/);
			 $itype = 2 if( m/^\+Source/);
			 $itype = 3 if( m/^\+System/);
			 next if (! m/^\s/);
			 s/\!(.*)?//s;
			 s/^\s+//s;
			 s/^\s+$//s;
		     my ($var1, $var2) = split /\s+/;
			 next if(! defined $var2 or $var2 eq "");
			 if($itype eq 1) { 
				 $PRO_RAW{$var1} = $var2; 
			 } elsif ($itype eq 2) { 
				 $SRC_RAW{$var1} = $var2;
			 } 
		 }
		 close FH;

		 if(defined $mjd and defined $hh) { 
			 foreach my $key (keys %PRO_RAW) { 
				 my $filename = replace_string($mjd,$hh,$PRO_RAW{$key},@keywords); 
#			 	print "\n $filename\n";
				 $PRO_REP{$key} = $filename; 
#			 print "\n ***$PRO_REP{$key}\n";
			 } 
			 
			 foreach my $key (keys %SRC_RAW) { 
				 my $filename = replace_string($mjd,$hh,$SRC_RAW{$key},@keywords); 
				 $SRC_REP{$key} = $filename; 
			 } 
		 } 
	 }

# foreach my $key (keys %PRO_REP) {
#	 print " xx ", $key, $PRO_REP{$key}, "\n";
# }

	 if((! defined $fltab or ! -e $fltab) and defined $mjd and defined $hh ) { 
		 my ($tt,$ss)  = split /:/, $symbol; 
		 if($tt =~ m/^SRC/) { 
			 foreach my $key (keys %SRC_RAW) { 
				 if( $key eq $ss) { 
					 my $line = $SRC_RAW{$key};
					 $line = replace_string($mjd,$hh,$line,@keywords);
					 return ($line); 
				 } 
			 } 
		 } else { 
			 foreach my $key (keys %PRO_RAW) { 
				 if( $key eq $ss) { 
					 my $line = $PRO_RAW{$key}; 
					 $line = replace_string($mjd,$hh,$line,@keywords);
					 return ($line); 
				 }   
			 } 
		 } 
	 } else { 
		 my ($tt,$ss)  = split /:/, $symbol; 
		 if($tt =~ m/^SRC/) { 
			 foreach my $key (keys %SRC_REP) { 
				 if( $key eq $ss) { 
					 return ($SRC_REP{$key}); 
				 }   
			 }   
		 } else { 
			 foreach my $key (keys %PRO_REP) { 
				 if( $key eq $ss) { 
					 return ($PRO_REP{$key}); 
				 }   
			 }   
		 }  
	 } 
	 return ("");
 }
		

 sub job_file_extension { 
	 my ($year, $doy,$hh,$mm,$sec) = @_;
	 my $string = (sprintf("%04d%03d_%02d%02d%02d",$year,$doy,$hh,$mm,$sec));

	 return ($string);

 }

 sub capture_ctrl_c {

	 my $pid0 = $PID;

	 my @pid_all =($pid0);

	 print " input $pid0 \n";
	 `pgrep -P $pid0`;
	 my (@pid_local) = (`pgrep -P $pid0`);
	 print " pgrep @pid_local\n";

print " all @pid_all \n";
	 my @pid_new = (); 

	 my $pid;
	 while (1==1) { 
		 foreach $pid (@pid_local) { 
			 @pid_new = (@pid_new, `pgrep -P $pid`); 
		 } 
		 last if(scalar @pid_new == 0); 
		 @pid_all = (@pid_all, @pid_new); 
		 @pid_local = @pid_new; 
	 }
print " I am here :",join("\n",@pid_all),"\n";
	 foreach $pid (@pid_all) {
		 kill '-KILL', $pid;
	 }

	 exit(-1);

 }







