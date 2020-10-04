#!/bin/bash
##
## Author : Jiaqi Wu on Feb 21, 2020 @ SGG
##===============================BEGIN PROGRAM=====================================##
if [ $# -lt 2 ]; then
more << EOF

 Purpose: PANDA reduced-dynamic POD for individual LEO
 Usage:   $0 | yyyy | doy | ndays |     sat |         prod |       arc
 Example: $0 | 2017 |   1 |    1  |    swaa | grm/gbm/cod..|  24/30/48

EOF
	exit
fi

yyyy0=$1;doy0=$2
arc=30;satsys='G';count=1;sat_short='grac'
prod='grm';drag='MSISE00'
if [ $# -ge 3 ];then
	count=$3
fi
if [ $# -ge 4 ];then
    sat_long=$4
fi
if [ ! -e leo_names ];then
    echo " Cannot find leo_names"
    exit
fi
sat_short=`grep "$sat_long " leo_names | awk '{print $2}'`
if [ -z $sat_short ];then
	echo " Unkown LEO Satellite type: "$sat_short
	exit
fi
if [ $# -ge 5 ];then
    prod=$5
fi
if [ $# -ge 6 ];then
	arc=$6
fi
seslen=$[($arc + 2) * 3600]
seslen0=$[$arc * 3600]
tbeg=$[(35 - $arc / 2) % 24]
tbeg0=$[(36 - $arc / 2) % 24]
tbeg0_sod=$[$tbeg0 * 3600]
sat_long_up=`echo $sat_long | tr '[a-z]' '[A-Z]'`
sat_short_up=`echo $sat_short | tr '[a-z]' '[A-Z]'`
echo " $sat_long $sat_short Atmosphere drag: $drag"
PROJ='/home/iGMAS/gnss_data'
# TEMP='/project/zhangkeke/kkzhang/leo'
bindir='/home/iGMAS/software/PANDA/bin'
scheme=Dyn_${arc}h_${prod}
subdir='/home/iGMAS/project/leo'
if [ ! -d $subdir ];then
	mkdir -p $subdir
fi

orb_sum=$subdir/rec_orbdif
mjd0=`$bindir/mjday $doy0 $yyyy0`
for (( mjd=$mjd0;mjd<$mjd0 + $count;mjd++ ));do

	# ---------- time info --------
	yyyy=`$bindir/jd2date $mjd 0 | awk '{print $1}'`
	yy=`echo $yyyy | awk '{printf("%2.2d",$1-int($1/100)*100)}'`
	mm=`$bindir/jd2date $mjd 0 | awk '{printf "%2.2d\n",$2}'`
	dd=`$bindir/jd2date $mjd 0 | awk '{printf "%2.2d\n",$3}'`
	cdoy=`$bindir/jday $mm$dd$yyyy | cut -c1-3`
	mjds=($[$mjd - 1] $mjd $[$mjd + 1] $[$mjd + 2] $[$mjd + 3])
	for i in $(seq 0 4);do
		cdoys[$i]=`$bindir/mjday ${mjds[$i]} | cut -c1-3`
	done
	# -------- path info ----------
	obsdir="$PROJ/leoobs/$yyyy/$cdoy/3d"
	sp3dir="$PROJ/leosp3/$yyyy/$cdoy"
	attdir="$PROJ/leoatt/$yyyy/$cdoy/3day"
    proddir="$PROJ/sp3/$yyyy"
	#upddir="/home/jqwu/workfs/projects/upd_est/netupd_G_${prod}/upd_out/$yyyy"
	workdir="$subdir/$yyyy${cdoy}/$sat_long"
	if [ ! -d $workdir ];then 
		mkdir -p $workdir
	# else
		# rm -rf $workdir/*
	fi
	cd $workdir
	echo -e "\n --------------------------------------------------"
	echo " START TIME: "`date`
	echo -e "\n POD processing for Year: $yyyy, DOY: $cdoy ..."
	echo -e "\n work = "$workdir"/"
   
	# ------- copy template file ----
	mkdir tmp log orb_dif
	# if [ $drag == 'DTM94' ];then
		# cp -f $TEMP/cf_leo cf
	# else
		# cp -f $TEMP/cf_$drag cf
	# fi
	# cp $TEMP/file_table_3day file_table
	sed -i "s/-LEONAME-/$sat_short/g" file_table
	if [ -e site_list ]; then
		rm site_list
	fi
	echo " $sat_short" > site_list
	attfile=att_$yy$cdoy'_'$sat_long
	kinfile=kin_$yyyy$cdoy"_"$sat_long
	for i in $(seq 0 2);do
		leosp3[$i]=$sp3dir/$sat_short${cdoys[$i + 1]}'0.sp3'
	done
	if [ -e $attdir/$attfile ];then 
		cp -f $attdir/$attfile $attfile
	else
		echo ' no attribute file available!'
	fi
	
	# --------- settings -------------
	sed -i 's/Narrowlane decision      =.*/Narrowlane decision      = 0.15 0.10 1000.                   ! deriation, sigma in NL-cycle/' cf
	sed -i 's/Minimum common time.*/Minimum common time      = 480/1' cf
	sed -i "s/Amb.con weight.*/Amb.con weight           = 1d7/1" cf
	
	# ------- run presrif ---------  
	# $bindir/presrif cf -time $yyyy $cdoy $tbeg 00 $seslen -intv 10 -list site_list -rnxo -copy -scan -sysids $satsys -orb fin $prod -clk fin $prod -tb -bin $bindir/ > tmp/c_presrif
	$bindir/presrif cf -time $yyyy $cdoy $tbeg 00 $seslen -intv 10 -list site_list -rnxo -copy -scan -sysids $satsys -clk fin $prod -tb > tmp/c_presrif
	if [ $? -ne 0 ];then
		echo -e "\n *** ERROR($0) in presrif, please check c_presrif!"
		continue
	fi
	sed -i 's/GRAC         G.*/& GRACE-C/g' cf_net
    sed -i 's/GRAD         G.*/& GRACE-D/g' cf_net
	sed -i 's/SWAA         G.*/& SWARM-A/g' cf_net
	sed -i 's/SWAB         G.*/& SWARM-B/g' cf_net
	sed -i 's/SWAC         G.*/& SWARM-C/g' cf_net
	$bindir/sp3orb $proddir/${cdoys[1]}/grm*.sp3 $proddir/${cdoys[2]}/grm*.sp3 $proddir/${cdoys[3]}/grm*.sp3 -ctrl cf_net -orb orb_$yyyy$cdoy"_gps" > tmp/c_sp3orb
	if [ $yyyy -ge 2018 ];then
		sed -i '/R26/{s/-6/-5/g}' sat_parameters_new
	fi
	rm $workdir/P1P2*.DCB
	if [ ! -e $kinfile ];then
		obsfil=$sat_short$cdoy"0."$yy"o"
		sppname=$obsfil".pos"
		if [ ! -e $sppname ];then
			$bindir/Gspp $obsdir/$obsfil $satsys brdm${cdoy}0.${yy}p > tmp/c_spp
		fi
		$bindir/extkin $sppname -ctrl cf_net -vel > tmp/c_extkin_spp
	fi
	# -------- run turboedit ----------
    # sed -i "s/-short 300/-short 120 -namb 50/" sh_tb_01
	sed -i "s/-short 300/-short 120 -namb 50 -kin $kinfile/" sh_tb_01
	sed -i "s!turboedit!$bindir\/turboedit!" sh_tb_01
	chmod 777 sh_tb
	csh sh_tb

    # -------- Kinematic orbit determination ----------------
	echo -e "\n ==> Start Kin POD for a initial orbit ..."
	for kter in $(seq 1 2);do
		$bindir/lsq cf_net -outneq yes -ambcon no > tmp/c_lsq_k
		$bindir/extkin res_$yyyy$cdoy -ctrl cf_net -vel > tmp/c_extkin_k
		$bindir/extclk res_$yyyy$cdoy -out rec_$yyyy$cdoy -type AR > tmp/c_extclk_AR
	done
	sed -i '/Ambiguity fixing mode/{s/NO/ROUND/}' cf_net

	# -------- Dynamic orbit determination -----------------
	sed -i "s/session length =.*/session length = $yyyy  $mm  $dd  $tbeg0   0  $seslen0 [GPST] ! year mo dd hh mi session_length(sec)/g" cf_net
	sed -i 's/K1 CLK/D  CLK/' cf_net
	$bindir/sp3orb $kinfile -ctrl cf_net > tmp/c_sp3leo
	$bindir/oi cf_net ics_$yyyy$cdoy"_"$sat_long > tmp/c_preoi1
	if [ $? -ne 0 ];then
		echo -e "\n *** ERROR($0) in oi, please check c_preoi1!"
		continue
	fi
	echo -e "\n ==> Start Dyn POD with Float Solution..."
	sed -i "s/-time.*-intv/-time   $mjd    $tbeg0_sod   $seslen0   -intv/" sh_tb_01
	csh sh_tb

	for iter in $(seq 1 4);do
		$bindir/lsq cf_net -outneq yes -ambcon no > tmp/c_lsq_flt$iter
		if [ $? -ne 0 ];then
			echo -e "\n *** ERROR($0) in lsq, please check c_lsq_flt$iter !"
			continue 2
		fi
		$bindir/extclk res_$yyyy$cdoy -out rec_$yyyy$cdoy -type AR > tmp/c_extclk_AR
		$bindir/oi cf_net ics_$yyyy$cdoy"_"$sat_long > tmp/c_oi_flt$iter
		if [ -e ${leosp3[0]} ] && [ -e ${leosp3[1]} ] && [ -e ${leosp3[2]} ];then
			$bindir/orbfit orb_$yyyy$cdoy"_"$sat_long -sp3 ${leosp3[*]} -ctrl cf_net -nofit -trans STRD -out save_panda/orbfit_$yyyy${cdoy}_flt$iter > tmp/c_orbfit
		fi
		if [ $iter -eq 2 ];then
			$bindir/edtres res_$yyyy$cdoy -sum sum_$yyyy$cdoy -jump 100 -bad 100 -nshort 120 > tmp/c_edtres_1
		elif [ $iter -eq 3 ];then
			$bindir/edtres res_$yyyy$cdoy -sum sum_$yyyy$cdoy -jump 50 -bad 50 -nshort 120 > tmp/c_edtres_2
		fi
	done
	$bindir/orb2sp3 orb_$yyyy$cdoy"_"$sat_long -sp3 $sat_short${cdoys[2]}.sp3_flt -ctrl cf_net -intv 10 > tmp/c_orb2sp3
	cp res_$yyyy$cdoy res_$yyyy${cdoy}_flt
	cp orb_$yyyy${cdoy}_$sat_long orb_$yyyy${cdoy}_${sat_long}_flt
	if [ -e save_panda/orbfit_$yyyy${cdoy}_flt$iter ];then
		cp save_panda/orbfit_$yyyy${cdoy}_flt$iter save_panda/orbfit_$yyyy${cdoy}_flt
	fi
	cp ambupd_$yyyy${cdoy} ambupd_$yyyy${cdoy}_flt

	## Ambiguity fixed solution
	if [ $prod == 'grm' ] || [ $prod == 'grg' ] || [ $prod == 'gr2' ];then
		grep WL clk_$yyyy$cdoy > wl_tmp
		sh bash_derive_wlupd wl_tmp
		sed -i '/Apply IRC/{s/NO/YES/}' cf_net
		lfix=1
	else
		f_upds="upd_wl_$yyyy${cdoys[2]}_G upd_nl_$yyyy${cdoys[1]}_G upd_nl_$yyyy${cdoys[2]}_G upd_nl_$yyyy${cdoys[3]}_G"
		lfix=1
		for f_upd in $fupds;do
			if [ ! -e $upddir/$f_upd ];then
				lfix=0
				echo -e "\n Cannot find upd file $upddir/$f_upd"
				exit
			fi
		done
		if [ $lfix -eq 1 ];then
			cp $upddir/upd_wl_$yyyy${cdoys[2]}_G upd_wl
			cat $upddir/upd_nl_$yyyy${cdoys[1]}_G > upd_nl
			sed 1d $upddir/upd_nl_$yyyy${cdoys[2]}_G >> upd_nl
			sed 1d $upddir/upd_nl_$yyyy${cdoys[3]}_G >> upd_nl
		fi
	fi
	if [ $lfix -ne 0 ];then
		for iter in $(seq 1 2);do
			echo -e "\n ==> Fix Ambguity ($iter)..."
			if [ $[$iter % 2] -eq 0 ];then
			#if [ $iter -eq 2 ];then
				## checking the fixed ambiguity using residual files before and after the AR
				$bindir/ambchk res_$yyyy${cdoy}_flt res_$yyyy${cdoy} ambcon_$yyyy${cdoy} ambcon_$yyyy${cdoy}_new > tmp/c_ambchk_$iter
				mv ambcon_$yyyy${cdoy}_new ambcon_$yyyy${cdoy}
			else
				$bindir/ambfix cf_net > tmp/c_ambfix_$iter
				if [ $? -ne 0 ];then
					echo -e "\n *** ERROR($0) in ambfix, please check c_ambfix_$iter !"
					continue 2
				fi
			fi
			$bindir/lsq cf_net -outneq yes -ambcon yes > tmp/c_lsq_fix$iter
			$bindir/extclk res_$yyyy$cdoy -out rec_$yyyy$cdoy -type AR > tmp/c_extclk_AR
			$bindir/oi cf_net ics_$yyyy$cdoy"_"$sat_long > tmp/c_oi_fix$iter
			if [ -e ${leosp3[0]} ] && [ -e ${leosp3[1]} ] && [ -e ${leosp3[2]} ];then
				$bindir/orbfit orb_$yyyy$cdoy"_"$sat_long -sp3 ${leosp3[*]} -ctrl cf_net -trans STRD -nofit -out save_panda/orbfit_$yyyy${cdoy}_fix$iter > tmp/c_orbfit
			fi
			cp res_$yyyy${cdoy} res_$yyyy${cdoy}_fix$iter
			cp ambcon_$yyyy${cdoy} ambcon_$yyyy${cdoy}_$iter
			cp orb_$yyyy${cdoy}_${sat_long} orb_$yyyy${cdoy}_${sat_long}_fix$iter
		done
		mv res_$yyyy$cdoy res_$yyyy${cdoy}_ar0
		cp orb_$yyyy${cdoy}_$sat_long orb_$yyyy${cdoy}_${sat_long}_ar0
		if [ -e save_panda/orbfit_$yyyy${cdoy}_fix$iter ];then
			cp save_panda/orbfit_$yyyy${cdoy}_fix$iter save_panda/orbfit_$yyyy${cdoy}_ar0
		fi
		cp ambupd_$yyyy${cdoy} ambupd_$yyyy${cdoy}_ar0
		
		#-----------------output sp3------------------------------
		cp cf_net cf_orb2sp3
		sed -i "s/session length =.*/session length = $yyyy  $mm  ${cdoys[2]}  0   0  86400 [GPST] ! year mo dd hh mi session_length(sec)/g" cf_orb2sp3
		$bindir/orb2sp3 orb_$yyyy$cdoy"_"$sat_long -sp3 SGG$sat_long_up$yyyy${cdoys[2]}'0.sp3' -ctrl cf_orb2sp3 -intv 10 > tmp/c_orb2sp3
		sed -i '/^V/d' SGG$sat_long_up$yyyy${cdoys[2]}'0.sp3'
		sed -i "s/aV$yyyy  0/aP$yyyy  $mm_nn/" SGG$sat_long_up$yyyy${cdoys[2]}'0.sp3'
		sed -i "s/$yyyy\*\*\*/$yyyy/g" SGG$sat_long_up$yyyy${cdoys[2]}'0.sp3'
		tar -cf SGG$sat_long_up$yyyy${cdoys[2]}'0.SP3.gz' SGG$sat_long_up$yyyy${cdoys[2]}'0.sp3'
	fi
	echo " END TIME: "`date`

	#-------------------- sort results ---------------------------
	# if [ $lfix -ne 0 ];then
		# wknames='FLT AR0'
	# else
		# wknames='FLT'
	# fi
	# orb_dif=$subdir/orb_dif
	# orb_out=$subdir/orb_out
	# for wkname in $wknames;do
		# if [ ! -d $orb_dif/$wkname/$yyyy ];then
			# mkdir -p $orb_dif/$wkname/$yyyy
		# fi
		# if [ ! -d $orb_out/$wkname/$yyyy ];then
			# mkdir -p $orb_out/$wkname/$yyyy
		# fi
		# sch=`echo $wkname | tr 'A-Z' 'a-z'`
		# if [ -e orb_dif/orbdif_$yyyy${cdoy}_$sch ];then
			# cp orb_dif/orbdif_$yyyy${cdoy}_$sch $orb_dif/$wkname/$yyyy/orbdif_$yyyy${cdoy}
		# fi
		# cp $sat_short${cdoys[2]}.sp3_$sch $orb_out/$wkname/$yyyy/$sat_short${cdoys[2]}.sp3
	# done
	# ddd=`date "+%Y-%m-%d %H:%M:%S"`
	# echo -e "\n$yyyy $cdoy (${ddd})" >> $orb_sum
	# for wkname in $wknames;do
		# sch=`echo $wkname | tr 'A-Z' 'a-z'`
		# orb_result=orb_dif/orbdif_$yyyy${cdoy}_$sch
		# if [ -e $orb_result ];then
			# acr=`grep '^FITRMS' $orb_result | awk '{printf "%5d%5d%5d\n",$2,$3,$4}'`
			# rms=`grep -m 1 '^RMS' $orb_result | awk '{printf "%5d",$2}'`
			# echo "$wkname FITRMS(A_C_R_1D) $acr$rms" >> $orb_sum
		# fi
	# done
done
#
##================================END PROGRAM======================================##
