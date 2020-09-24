#!/usr/bin/perl -w
#
## propuse : fucntions for date/time conversion
##
## created : Maorong Ge
#
 package Time;
#use 5.16.0;
 use strict;
 use warnings;
 use POSIX

 require Exporter;
 our @ISA       = qw(Exporter);
 our @EXPORT_OK = qw ( conv_date yeardoy2mjd mjd2yeardoy
                      doy2monthday monthday2doy mjd2gwkd gwkd2mjd
					  get_systime
                     );
 our @EXPORT    = @EXPORT_OK;

 sub conv_date {
	 my ($ctype, $ctype_out,@idate) = @_ ;

	 my $mjd = 0;
	 if($ctype eq "yyyyddd") {
		 $mjd = yeardoy2mjd($idate[0],$idate[1]);
	 } elsif($ctype eq "yyyymmdd") {
		 my ($iyear, $doy)=	monthday2doy(@idate);
		 $mjd = yeardoy2mjd($iyear,$doy);
	 } elsif ($ctype eq "mjd") {
		 $mjd = $idate[0];
	 } elsif ($ctype eq	"wwwwd") {
		 $mjd = gwkd2mjd($idate[0],$idate[1]);
	 } else {
		 print "Unknown input date type : $ctype \n";
		 exit();
	 }

	 my @out;
	 if($ctype_out eq "yyyyddd") {
		 @out = mjd2yeardoy($mjd);
	 } elsif ($ctype_out eq "yyyymmdd" )  {
		 my ($iyear, $doy) =mjd2yeardoy($mjd);
		 @out = doy2monthday($iyear,$doy);
	 } elsif ($ctype_out eq "mjd") {
		 @out = ($mjd);
	 } elsif ($ctype_out eq "wwwwd") {
		 @out = mjd2gwkd($mjd);
	 } else  {
		 print "Unknow output date type $ctype_out\n";
	 }
	 return (@out);
 }	 



 sub doy2monthday {
	 my @days_in_month = (31,28,31,30,31,30,31,31,30,31,30,31);

	 my ($iyear,$idoy) = @_;

	 $days_in_month[1]= ($iyear%4==0 && $iyear%100!=0 || $iyear%400 == 0) ? 29 : 28;

	 my $iday = $idoy;
	 my $imonth;
	 for($imonth=0;$imonth<12;$imonth++) {
		 if($iday <= $days_in_month[$imonth]) {
			 last;
		 }
		 $iday = $iday - $days_in_month[$imonth];
	 }

	 $imonth++;
	 return (sprintf("%04d",$iyear),sprintf("%02d",$imonth),sprintf("%02d",$iday));
 }


 sub monthday2doy {
	 my @days_in_month = (31,28,31,30,31,30,31,31,30,31,30,31);

	 my ($iyear,$imonth,$iday) = @_;

	 $days_in_month[1]= ($iyear%4==0 && $iyear%100!=0 || $iyear%400 == 0) ? 29 : 28;
	 my $idoy = $iday;
	 for(my $im=0;$im<$imonth-1;$im++) {
		 $idoy = $idoy + $days_in_month[$im];
	 }

	 return (sprintf("%04d",$iyear),sprintf("%03d",$idoy));
 }


 sub yeardoy2mjd {
	 my ($iyear, $idoy) = @_;

	 my $iyear2 = $iyear -1;


	 my $mjd;
	 {
		 use integer;
		 $mjd =  365*$iyear-678941+$iyear2/4-$iyear2/100+$iyear2/400;
	 } 
	 $mjd = $mjd + $idoy;

	 return $mjd;
 }


sub mjd2yeardoy {
     my ($mjd) = @_;

     my $iyear= int (($mjd+678940)/365.25)+1;
     my $idoy;
     do {
         $iyear --;
         #$idoy=$mjd-yeardoy2mjd($iyear,1,1)  + 1;
         $idoy=$mjd-yeardoy2mjd($iyear,1)  + 1;
     } while ($idoy <= 0);
     # Added by chen (remedy $idoy greater than 366 or 365)
    if (($iyear % 400 == 0 )|| ($iyear % 4 == 0 && $iyear % 100 != 0)) { # leap year
        if ($idoy > 366) {
            $idoy -= 366;
            $iyear ++;
        }
    }
    else{   # common year
        if ($idoy > 365) {
            $idoy -= 365;
            $iyear ++;
        }
    }
    # End
     return (sprintf("%04d",$iyear),sprintf("%03d", $idoy));
 }  

 sub mjd2gwkd {
	 my ($mjd) = @_;

	 my $gwk  = int(($mjd - 44244)/7);
	 my $gwkd = $mjd-44244 - $gwk * 7;

	 return ($gwk,$gwkd);
 }



 sub gwkd2mjd {
	 my ($gwk, $gwkd) = @_;
	 my $mjd = $gwk * 7 + $gwkd + 44244;
	 return($mjd);	
 }


 sub get_systime{
	my ($type) = @_;
    my ( $sec, $min, $hour, $mday, $mon, $year, $wday, $yday, $isdst) ;
    if($type eq "gmt") {
	  ( $sec, $min, $hour, $mday, $mon, $year, $wday, $yday, $isdst) = gmtime();
    } else {
      ( $sec, $min, $hour, $mday, $mon, $year, $wday, $yday, $isdst)=localtime()
    }  

# 	print "MDAY=", $mday, "  YDAY=",$yday;
    $yday++;
    $year=$year+1900;
	my $fday = $hour/24.0+$min/1440.0+$sec/86400.0;
	my $mjd = yeardoy2mjd($year, $yday);
#print "\nmjd  year yday $mjd $year $yday\n";
	my $string = (sprintf("%04d%03d_%02d%02d%02d",$year,$yday,$hour,$min,$sec));
	return($year, $yday, $fday,$string,$mon,$mday,$hour,$min,$sec,$mjd);
 }	

