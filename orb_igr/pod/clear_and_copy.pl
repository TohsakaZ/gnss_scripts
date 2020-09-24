#!/home/software/perl-5.24.0/bin/perl
 use strict;
 use warnings;
 use Net::FTP;
 use Getopt::Long;
 use File::Copy;
 use File::Slurp qw/read_file/;
 use File::Path qw( make_path );
 use Data::Dumper;
 use File::Basename;
 use Class::Struct;
 use Cwd;
 
 my $current_dir = getcwd();
 my $workdir = $current_dir."/../../work";
 
 #clear log files
 my $log_dir = $workdir."/log";
 my @log_files = glob $log_dir."/*";
 unlink @log_files;
 
 #clear tmp files
 my $tmp_dir = $workdir."/tmp";
 my @tmp_files = glob $tmp_dir."/*";
 unlink @tmp_files;
 
 #clear brd_orig, dcb, nav, snx files
 system("rm $workdir/*.sp3");
 system("rm $workdir/brd_orig.txt");
 system("rm $workdir/*.DCB");
 system("rm $workdir/*.snx");
 system("rm $workdir/brd*.*p*");
 system("rm $workdir/brd*.*n*");
 system("rm $workdir/brd*.*g*");
 
 #clear c_sh_tb, sh_tb, sh_orbfit
 system("rm $workdir/c_sh_tb_*");
 system("rm $workdir/sh_tb_*");
 system("rm $workdir/sh_tb");
 system("rm $workdir/sh_orbfit");
 
 #clear ambinp
 system("rm $workdir/ambinp_*");
 system("rm $workdir/ambcon_*");
  
 #clear cf_net, cf_ppp
 system("rm $workdir/cf_*");
 system("rm $workdir/cf");
 
 #clear clk, rec, res, ics, orb, par, yaw
 system("rm $workdir/clk_*");
 system("rm $workdir/rec_*");
 system("rm $workdir/res_*");
 system("rm $workdir/ics_*");
 system("rm $workdir/orb_*");
 system("rm $workdir/par_*");
 system("rm $workdir/yaw_*");
 
 #clear sum
 system("rm $workdir/sum_*");
 
 #clear site_list and cf
 system("rm $workdir/cf");
 system("rm $workdir/site_list");
 
 #copy site_list and cf
 my $sys_data = $current_dir."/../../sys_data";
 system("cp $sys_data/cf $workdir/cf");
 system("cp $sys_data/site_list $workdir/site_list");

 