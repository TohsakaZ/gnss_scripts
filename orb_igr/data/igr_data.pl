#!/home/software/perl-5.24.0/bin/perl 
 use Cwd;
 
 my $current_dir = getcwd();
 my $zip_obs_dir = "$current_dir/../../obs/zip";
 my $unzip_obs_dir = "$current_dir/../../obs/mix";
 my $nav_dir = "$current_dir/../../nav";
 my $dcb_dir = "$current_dir/../../dcb";
 my $snx_dir = "$current_dir/../../dcb";
 
 my $system_perl = "$current_dir";
 
 my $site_list = "$current_dir/../../sys_data/site_list";
 
 while (1) {
		my ($sec,$min,$hour,$day,$mon,$year,$wday,$yday,$isdst) = localtime();
		
		#if ($hour > 4 and  $hour < 6) {
		if ($hour > 4 and  $hour < 6) {
		
			my $year_eph = $year + 1900;
			my $doy_eph = $yday + 1 - 2; 
			my $cdoy = sprintf("%03d",$doy_eph);
			
			my $cmd_download_obs = "perl -I $system_perl $current_dir/down_rnxd_d_cddis.pl -year $year_eph -doy $doy_eph -save $zip_obs_dir -list $site_list";
			my $cmd_download_obs_ign = "perl -I $system_perl $current_dir/down_rnxd_d_ign.pl -year $year_eph -doy $doy_eph -save $zip_obs_dir -list $site_list";
			my $cmd_download_nav = "perl -I $system_perl $current_dir/down_rnxn_d_cddis.pl -year $year_eph -doy $doy_eph -save $nav_dir";
			my $cmd_download_dcb = "perl -I $system_perl $current_dir/down_dcb_code.pl -year $year_eph -doy $doy_eph -save $dcb_dir -count -30 ";
			my $cmd_download_snx = "perl -I $system_perl $current_dir/down_snxbfmonth_cddis.pl -year $year_eph -doy $doy_eph -save $snx_dir";
			
			my $doy_clear = $doy_eph - 5;
			my $cmd_clear_obs = "perl -I $system_perl $current_dir/clear_igr_obs.pl -year $year_eph -doy $doy_clear -count -10  -zip $zip_obs_dir -unzip $unzip_obs_dir";
			
			print"Running $cmd_download_obs\n";
			system($cmd_download_obs);
			
			print"Running $cmd_download_obs_ign\n";
			system($cmd_download_obs_ign);
			
			print"Running $cmd_download_nav\n";
			system($cmd_download_nav);
			
			print"Running $cmd_download_dcb\n";
			system($cmd_download_dcb);
			
			print"$cmd_download_snx\n";
			system($cmd_download_snx);
			
			print "$cmd_clear_obs\n";
			system($cmd_clear_obs);
			
			sleep 2700

		}
		else {
			sleep 2700
		}
 }
 