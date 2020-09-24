# -*- coding-f:utf-8 -*-


class cmd_panda_pod():

    def __init__(self,bin,time):
        self.time = time
        self.bin = bin

        self.intv = 300

        self.ics_file = f"ics_{time.yeardoy}"
        self.orb_file = f"orb_{time.yeardoy}"
        self.clk_file = f"clk_{time.yeardoy}"
        self.rec_file = f"rec_{time.yeardoy}"
        self.res_file = f"res_{time.yeardoy}"
        self.sum_file = f"sum_{time.yeardoy}"
        self.par_file = f"par_{time.yeardoy}"
        self.sggsp3_file =f"sggsp3_{time.yeardoy}"
        self.sggsp3_fixfile=self.sggsp3_file+"_fix"
        self.brdsp3_file =f"brd{time.gwk}{time.gwkd}_00.sp3"
        self.orbfit_file = "orbfit"

    def cmd_prepare(self,session=86400,intv=300,snx="ftp",site_list="site_list",sysids="G"):
        cmd = self.bin+"/presrif cf -time {t.year} {t.doy:03} 00 00 {session} -intv {intv} \
            -list {site_list} -snx {snx} -rnxo -copy -orb brd+fit -clk brd -tb -bin {bin_dir}/ -sysids {sysids} -scan ".\
            format(t=self.time,bin_dir = self.bin,site_list=site_list,snx=snx,session=session,intv=intv,sysids=sysids)

        self.intv =intv 
        return cmd 

    def cmd_lsq(self,amb_type=False):
        ambcon = "no"
        if (amb_type):
            ambcon = "yes"
        cmd = self.bin+"/lsq cf_net -ambcon {0}".format(ambcon)
        return cmd

    def ambfix(self):
        return f"{self.bin}/ambfix cf_net "


    def cmd_oi(self):
        cmd = self.bin+f"/oi cf_net {self.ics_file}"
        return cmd

    def cmd_extclk(self,type):
        clk_type = "AS"
        clk_file = self.clk_file 
        if (type == "AR"):
            clk_type = "AR"
            clk_file = self.rec_file 
        cmd = self.bin+f"/extclk {self.res_file} -out {clk_file} -type {clk_type}"
        return cmd

    def cmd_orb2sp3(self):
        return f"{self.bin}/orb2sp3 {self.orb_file} -sp3 {self.sggsp3_file} -ctrl cf_net -intv {self.intv}"

    def cmd_orbfit(self,precision_analysis=False,sp3file=""):
        if not precision_analysis:
            cmd = self.bin+f"/orbfit {self.orb_file} -sp3 {self.brdsp3_file} -ctrl cf_net -ics {self.ics_file} "
        else:
            if not sp3file:
                raise RuntimeError("Don't give the sp3file in orbfit command!")
            cmd = self.bin+f"/orbfit {self.orb_file} -sp3 {sp3file} -ctrl cf_net -nofit -trans STRD -exs CERJ"
        return cmd

    def cmd_posedit(self,threshold=80):
        cmd = self.bin+f"/edtres {self.res_file} -jump {threshold} -bad {threshold} -nshort 600 -sum {self.sum_file} "
        return cmd

    def cmd_crx2rnx(self,crxfile_path):
        cmd = f"{self.bin}/crx2rnx {crxfile_path}"
        return cmd

    def cmd_check_brdnav(self,brdnav_file):
        cmd = self.bin+f"/check_brdnav {brdnav_file}"
        return cmd

    def cmd_check_rnxnav(self,navlist,output_file):
        """
        navlist:nav list file path
        output_file:out put file path
        """
        cmd = self.bin+f"/check_rnxnav -listfile {navlist} -time {self.time.year} {self.time.doy:03} 0 24 -ver 3.03 -out {output_file} "
        return cmd

    def cmd_slr(self):
        """
        SLR VALIDATION
        """
        cmd = self.bin+f"/slromc cf_net"
        return cmd

