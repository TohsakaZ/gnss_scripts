#!/usr/bin/perl
#
## purpose : updating poleut1 file.
##
#

 use strict;
 use warnings;
 use File::Copy;
 use File::Path qw( make_path );
 use Env;

 use Cwd;
 
 my $workdir = $ARGV[0];
 my $panda   = $ARGV[1];
 
 my ($sec,$min,$hour,$day,$mon,$year0,$wday,$yday,$isdst) = localtime();
 my $year = $year0 + 1900;

             chdir($workdir);
     
             my $file_orig = $workdir."poleut1";
             my $file_new = $workdir."poleut1_new";
             my $file_merged = $workdir."poleut1_merged";
             my $finalsdata = $workdir."finals2000A.data";
             my @data = ();
             my $mjd_start = 0;
             my $mjd_end = 0;
             my $mjd_endnew = 0;
             my $cmd = $panda."conveop finals2000A.data -out poleut1_new -year ".$year;
             my $status = 0; 
 
             # create poleut1_new
             unlink($finalsdata) if ( -e $finalsdata );
             $status = system( "wget ftp://cddis.gsfc.nasa.gov/pub/products/iers/finals2000A.data" );
             $status = system($cmd);           
             
             if (! -e $finalsdata) { print "Error: Download failed. \n";  exit;}
             if (! -e $file_orig) { print "Error: There is no poleut1 file. \n";  exit;}
             if (! -e $file_new) { print "Error: There is something wrong with conveop. \n"; exit;}
 
             
             open (my $INPFILE, "<", $file_orig) or die ;
             open (my $OUTFILE, "> $file_merged") or die ;
             
             while (my $line = <$INPFILE>) {
                 if ($line =~ m/^% Start&End%Interval =\s+(\d+)\s+(\d+)/) {
                      $mjd_start = $1;
                      $mjd_end = $2+1;
                      my $inp_data = 0;
                      open (my $NEWFILE, "<", $file_new) or die ;
                      while (my $line_new = <$NEWFILE>) {
                         if ($line_new =~ m/^% Start&End%Interval =\s+\d+\s+(\d+)/) { $mjd_endnew = $1; }
                         elsif ($line_new =~ m/^ $mjd_end/) { $inp_data = 1; push @data, $line_new; }
                         elsif ($inp_data) { push @data, $line_new; }
                      }
                      close($NEWFILE);
                      my $sign = "%";
                      printf $OUTFILE "%s Start&End%sInterval = %8d%8d   1.00\n", $sign, $sign, $mjd_start, $mjd_endnew;
                 }
                 elsif ($line =~ m/^%% Bulletin A file :/) { print $OUTFILE "%% Bulletin A file : finals2000A.data\n"; }
                 elsif ($line =~ m/^%% Input EOP  file :/) { print $OUTFILE "%% Input EOP  file : \n"; }
                 elsif ($line =~ m/^-pole&ut1/)  {}  #{ print $OUTFILE "-pole&ut1\n"; next; }#
                 else{ print $OUTFILE $line; }  
             }
             close($INPFILE);
             foreach my $tmp(@data) {
                 print $OUTFILE "$tmp";
             }
             close($OUTFILE);
         
             #  update
             unlink($file_orig);   unlink($file_new);
             rename $file_merged, $file_orig;
