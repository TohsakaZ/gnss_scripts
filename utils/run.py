#-*- coding:utf-8 -*-
import logging
import time
import unittest
import subprocess as sub


logger = logging.getLogger(__name__)


def run(cmd,logfile ="",timeout=7*24*60*60,repeat_Maxiter=1,log_info=False,ipnode="",is_exit=True,debug_print=False,*,cwd=None):
    """Run a system command using popen 

    """
    command_simple=cmd.split()[0]
    command_simple=command_simple[command_simple.rfind("/")+1:]
    command_list = cmd.split()
    command_list[0] = command_simple
    command_simple = " ".join(command_list)

    if logfile:
        cmd = cmd + " > "+logfile + " 2>&1"
    if ipnode:
        cmd = f"srun {cmd}"
    
    logger_func = logger.debug
    if log_info:
        logger_func = logger.info

    if debug_print:
        logger_func(cmd)
        return


    logger_func("Begin carry on command: "+command_simple)

    time_beg = time.time()
    ### Repeat Only when timeout(May be network or cycle 
    for i  in range(1,repeat_Maxiter+1):
        try:
            res = sub.Popen(cmd, shell=True, stdout=sub.PIPE, stderr=sub.PIPE, cwd=cwd)
            running_result = res.communicate(timeout = timeout)
            break
        except KeyboardInterrupt:
            res.kill()
            exit(1)
        except sub.TimeoutExpired as e:
            res.kill()
            if  i < repeat_Maxiter:
                logger.warning(f"Time Out!! {i} Repeat Carry on "+command_simple)
                continue
            logger.error(f"Time out!! command is {cmd}")
            if is_exit:
                exit(1)
    
    if res.returncode !=0:
        wrong_info = "Run wrong in cmd: "+cmd+"\n"
        wrong_info += "Detail Error Infomation" + 30*"="+"\n"
        wrong_info += "stderr context:\n" 
        wrong_info+= running_result[0].decode(errors="ignore")+"\n"
        wrong_info += "stdout context:\n" 
        wrong_info += running_result[1].decode(errors="ignore")+"\n"
        wrong_info += 50*"="
        logger.error(wrong_info)
        if is_exit:
            exit(1)

    time_end = time.time()
    logger_func("Normal end! Totally spends {time:.3f} s".format(time=time_end-time_beg))

class TestRunMethod(unittest.TestCase):
    
    def test_info(self):
        with self.assertLogs('utils',logging.DEBUG) as cm:
            run("echo 'hello world'",log_info=True)
        self.assertEqual(cm.output[0],"INFO:utils:begin carry on echo 'hello world'")

    def test_debug(self):
        with self.assertLogs('utils',logging.DEBUG) as cm:
            run("echo 'hello world'")
        self.assertEqual(cm.output[0],"DEBUG:utils:begin carry on echo 'hello world'")
    
    def test_error(self):
        with self.assertLogs('utils',logging.ERROR) as cm:
            try:
                run("echo 'hello world!")
            except Exception:
                logger.error("",exc_info=True,stack_info=True)
        self.assertEqual(cm.output[0][:12],'ERROR:utils:')
        self.assertEqual(cm.output[0].count("DETAIL INFORMATION"+30*"=") , 2)

def test():
    try:
        run("xxx")
    except Exception as e:
        logger.exception("")
        raise e

if __name__ == "__main__":
    test()
    #unittest.main()
   
